"""The Host's usage sink is independent of model invocation and stream delivery."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from agentscope.model import ChatUsage
from sqlalchemy import select

from qwenpaw_data.host.core.db.engine import get_session_factory, init_db, reset_engine
from qwenpaw_data.host.core.db.tables import ModelUsageRow
from qwenpaw_data.host.core.domain.model_usage import (
    ModelUsageContext,
    ModelUsageSource,
)
from qwenpaw_data.host.core.providers import usage

from .conftest import TEST_IDENTITY


@pytest.fixture
async def tracked():
    await reset_engine()
    await init_db()
    ctx = ModelUsageContext(
        source=ModelUsageSource.DATA_AGENT,
        identity=TEST_IDENTITY,
        session_id="session",
        chat_id="chat",
    )
    response = SimpleNamespace(usage=ChatUsage(input_tokens=7, output_tokens=2, time=1))
    original = AsyncMock(return_value=response)
    model = SimpleNamespace(model="test", _call_api=original)
    usage.attach_model_usage(model, ctx, provider_id="fixture")
    try:
        yield model, original, response
    finally:
        await reset_engine()


async def _rows():
    async with get_session_factory()() as db:
        return (await db.scalars(select(ModelUsageRow))).all()


async def test_batch_and_drain_even_on_exit_with_exception(tracked, monkeypatch):
    model, original, response = tracked
    store = AsyncMock(wraps=usage._write_batch)
    monkeypatch.setattr(usage, "_write_batch", store)
    with pytest.raises(RuntimeError, match="shutdown"):
        async with usage.usage_writer():
            for _ in range(5):
                assert await model._call_api() is response
            raise RuntimeError("shutdown")
    rows = await _rows()
    assert len(rows) == original.await_count == 5
    assert all(r.input_tokens == 7 and r.chat_id == "chat" for r in rows)
    assert store.await_count == 1


async def test_unknown_commit_outcome_retries_same_usage_not_model(
    tracked, monkeypatch
):
    model, original, response = tracked
    store = usage._write_batch
    attempts = []

    async def uncertain(batch):
        attempts.append(batch[0]["id"])
        await store(batch)
        if len(attempts) == 1:
            raise OSError("lost ack")

    async def chunks():
        yield response
        yield SimpleNamespace(usage=None)

    original.return_value = chunks()
    monkeypatch.setattr(usage, "_write_batch", uncertain)
    async with usage.usage_writer():
        assert len([c async for c in await model._call_api()]) == 2
    assert len(attempts) == 2 and attempts[0] == attempts[1]
    assert len(await _rows()) == original.await_count == 1


async def test_database_failure_does_not_hold_response_or_kill_worker(
    tracked, monkeypatch, caplog
):
    model, original, response = tracked
    store = usage._write_batch
    started = asyncio.Event()
    release = asyncio.Event()
    attempts = 0

    async def blocked(batch):
        nonlocal attempts
        attempts += 1
        started.set()
        await release.wait()
        if attempts <= 3:
            raise OSError("synthetic")

        await store(batch)

    monkeypatch.setattr(usage, "_write_batch", blocked)
    async with usage.usage_writer():
        try:
            assert await asyncio.wait_for(model._call_api(), 1) is response
            await asyncio.wait_for(started.wait(), 1)
            assert await asyncio.wait_for(model._call_api(), 1) is response
        finally:
            release.set()
    assert attempts == 4 and original.await_count == 2
    assert len(await _rows()) == 1
    assert "usage" in caplog.text and "abandoned" in caplog.text


async def test_full_queue_is_bounded_and_observable(tracked, caplog):
    model, original, response = tracked
    async with usage.usage_writer(capacity=1):
        assert await model._call_api() is response
        assert await model._call_api() is response
    assert "queue full" in caplog.text
    assert len(await _rows()) == 1 and original.await_count == 2
