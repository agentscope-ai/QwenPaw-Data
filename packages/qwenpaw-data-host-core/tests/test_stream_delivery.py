"""The live transport can fall behind or disappear without losing durable events."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import event

from qwenpaw_data.host.core.api.routers.events import chat_events
from qwenpaw_data.host.core.db.engine import (
    get_engine,
    get_session_factory,
    reset_engine,
)
from qwenpaw_data.host.core.repositories.chat_event import ChatEventRepository
from qwenpaw_data.host.core.settings import get_settings
from qwenpaw_data.host.core.stream.hub import EventHub, get_hub
from qwenpaw_data.host.core.stream.output_stream import OutputStream

from .test_output_stream_persist import _IDENTITY, _prepare_db


@pytest.fixture
async def stream():
    session_id, chat_id = await _prepare_db()
    try:
        yield OutputStream(
            get_session_factory(),
            session_id=session_id,
            chat_id=chat_id,
            identity=_IDENTITY,
            last_sequence_number=-1,
        )
    finally:
        await reset_engine()


async def _open(stream, *, last=None):
    response = await chat_events(
        SimpleNamespace(is_disconnected=AsyncMock(return_value=False)),
        stream.session_id,
        stream.chat_id,
        identity=_IDENTITY,
        after_sequence_number=-1,
        last_event_id=last,
    )
    return response.body_iterator


async def _ids(frames):
    async with asyncio.timeout(3):
        return [int(f.splitlines()[0][4:]) async for f in frames if f.startswith("id:")]


async def test_live_delta_and_terminal_do_not_require_polling(stream, monkeypatch):
    original = ChatEventRepository.read_after
    reads = []

    async def observe(self, chat_id, after, **kwargs):
        reads.append(after)
        return await original(self, chat_id, after, **kwargs)

    monkeypatch.setattr(ChatEventRepository, "read_after", observe)
    await stream.response_created()
    frames = await _open(stream)
    try:
        assert (await anext(frames)).startswith("id: 0\n")
        # The first delta is still buffered. No SELECT can see it yet.
        await stream.text_delta(msg_id="m", index=0, text="hi")
        assert '"text":"hi"' in await asyncio.wait_for(anext(frames), 1)
        await stream.response_completed()
        assert await _ids(frames) == [2]
        assert reads == [-1]
    finally:
        await frames.aclose()
    assert stream.chat_id not in get_hub()._subs


async def test_attach_before_replay_deduplicates_overlapping_event(stream, monkeypatch):
    read = ChatEventRepository.read_after
    started = asyncio.Event()
    release = asyncio.Event()

    async def pause(self, *args, **kwargs):
        started.set()
        await release.wait()
        return await read(self, *args, **kwargs)

    monkeypatch.setattr(ChatEventRepository, "read_after", pause)
    await stream.response_created()
    frames = await _open(stream, last="0")
    first = asyncio.create_task(anext(frames))
    await asyncio.wait_for(started.wait(), 2)
    await stream.response_in_progress()
    release.set()
    assert (await asyncio.wait_for(first, 2)).startswith("id: 1\n")
    await stream.response_completed()
    assert await _ids(frames) == [2]


async def test_slow_reader_recovers_durable_gap_without_blocking_writer(
    stream, monkeypatch
):
    monkeypatch.setattr(get_settings().stream, "sse_queue_size", 2)
    await stream.response_created()
    frames = await _open(stream)
    assert (await anext(frames)).startswith("id: 0\n")
    async with asyncio.timeout(3):
        for _ in range(6):
            await stream.response_in_progress()
        await stream.response_completed()
        await get_hub().close(stream.chat_id)
    assert await _ids(frames) == list(range(1, 8))


async def test_remote_publisher_and_heartbeat(stream, monkeypatch):
    monkeypatch.setattr(get_settings().stream, "sse_heartbeat_seconds", 0.03)
    monkeypatch.setattr(get_settings().stream, "sse_replay_seconds", 0.1)
    stream.hub = EventHub()
    frames = await _open(stream)
    assert await asyncio.wait_for(anext(frames), 2) == ": keepalive\n\n"
    await stream.response_completed()
    assert await _ids(frames) == [0]


async def test_cleanup_does_not_materialize_event_history(stream):
    await stream.message_start(msg_id="m", sequence=0, type="message", role="assistant")
    await stream.text_delta(msg_id="m", index=0, text="a")
    await stream.message_complete(
        msg_id="m", sequence=0, type="message", role="assistant", content=[]
    )
    statements = []

    def record(conn, cursor, statement, *args):
        if "chat_events" in statement:
            statements.append(statement.lower())

    engine = get_engine().sync_engine
    event.listen(engine, "before_cursor_execute", record)
    try:
        await stream.response_completed()
    finally:
        event.remove(engine, "before_cursor_execute", record)
    assert not any(s.startswith("select") for s in statements)
    assert sum(s.startswith("delete") for s in statements) == 1
    assert await _ids(await _open(stream)) == [2, 3]


async def test_bounded_delta_writer_drains_before_terminal(stream, monkeypatch):
    monkeypatch.setattr(get_settings().stream, "delta_flush_size", 2)
    original = ChatEventRepository.persist_batch
    started = asyncio.Event()
    release = asyncio.Event()
    batches = []

    async def blocked(self, batch):
        batches.append([record.sequence_number for record in batch])
        started.set()
        await release.wait()
        await original(self, batch)

    monkeypatch.setattr(ChatEventRepository, "persist_batch", blocked)
    child = stream.subagent_stream("tool-call")
    try:
        async with asyncio.timeout(2):
            await stream.text_delta(msg_id="m", index=0, text="a")
            await child.text_delta(msg_id="s", index=0, text="b")
            await started.wait()
            await stream.text_delta(msg_id="m", index=0, text="c")
        terminal = asyncio.create_task(stream.response_completed())
        await asyncio.sleep(0)
        assert not terminal.done()
        assert batches == [[0, 1]]
    finally:
        release.set()
    await asyncio.wait_for(terminal, 2)
    assert batches == [[0, 1], [2, 3]]
    assert await _ids(await _open(stream)) == [3]


async def test_failed_background_delta_is_retried_in_order(stream, monkeypatch):
    monkeypatch.setattr(get_settings().stream, "delta_flush_size", 1)
    original = ChatEventRepository.persist_batch
    attempts = []

    async def flaky(self, batch):
        attempts.append([record.sequence_number for record in batch])
        await original(self, batch)
        if len(attempts) == 1:
            raise RuntimeError("roll back after flush")

    monkeypatch.setattr(ChatEventRepository, "persist_batch", flaky)
    await stream.text_delta(msg_id="m", index=0, text="a")
    await stream.response_in_progress()
    assert attempts == [[0], [0, 1]]
    async with get_session_factory()() as db:
        events = await ChatEventRepository(db, _IDENTITY).read_after(stream.chat_id, -1)
    assert [e.sequence_number for e in events] == [0, 1]


async def test_failed_asgi_send_detaches_live_subscriber(stream):
    from starlette.requests import ClientDisconnect

    await stream.response_created()
    response = await chat_events(
        SimpleNamespace(is_disconnected=AsyncMock(return_value=False)),
        stream.session_id,
        stream.chat_id,
        identity=_IDENTITY,
        after_sequence_number=-1,
        last_event_id=None,
    )

    async def send(msg):
        if msg["type"] == "http.response.body":
            raise OSError("socket closed")

    with pytest.raises(ClientDisconnect):
        await response(
            {"type": "http", "asgi": {"spec_version": "2.4"}}, AsyncMock(), send
        )
    assert stream.chat_id not in get_hub()._subs


async def test_paged_resume_after_cleanup_keeps_sequence_gaps(stream, monkeypatch):
    from qwenpaw_data.host.core.api.routers import events

    monkeypatch.setattr(events, "_REPLAY_PAGE", 2)
    for i in range(5):
        await stream.text_delta(msg_id="m", index=0, text=str(i))
        await stream.response_in_progress()
    await stream.response_completed()
    assert await _ids(await _open(stream, last="1")) == [3, 5, 7, 9, 10]


async def test_cancelled_drain_can_resume_without_duplicate_insert(stream, monkeypatch):
    monkeypatch.setattr(get_settings().stream, "delta_flush_size", 1)
    original = ChatEventRepository.persist_batch
    started = asyncio.Event()
    release = asyncio.Event()

    async def blocked(self, batch):
        started.set()
        await release.wait()
        await original(self, batch)

    monkeypatch.setattr(ChatEventRepository, "persist_batch", blocked)
    await stream.text_delta(msg_id="m", index=0, text="a")
    await asyncio.wait_for(started.wait(), 2)
    waiter = asyncio.create_task(stream.flush())
    await asyncio.sleep(0)
    waiter.cancel()
    try:
        with pytest.raises(asyncio.CancelledError):
            await waiter
    finally:
        release.set()
    await stream.flush()
    async with get_session_factory()() as db:
        events = await ChatEventRepository(db, _IDENTITY).read_after(stream.chat_id, -1)
    assert [e.sequence_number for e in events] == [0]


async def test_cancelled_background_write_keeps_rows_for_retry(stream, monkeypatch):
    monkeypatch.setattr(get_settings().stream, "delta_flush_size", 1)
    original = ChatEventRepository.persist_batch

    async def interrupted(self, batch):
        await original(self, batch)
        raise asyncio.CancelledError

    with monkeypatch.context() as patch:
        patch.setattr(ChatEventRepository, "persist_batch", interrupted)
        await stream.text_delta(msg_id="m", index=0, text="a")
        with pytest.raises(asyncio.CancelledError):
            await stream.flush()
    await stream.flush()
    async with get_session_factory()() as db:
        events = await ChatEventRepository(db, _IDENTITY).read_after(stream.chat_id, -1)
    assert [e.sequence_number for e in events] == [0]
