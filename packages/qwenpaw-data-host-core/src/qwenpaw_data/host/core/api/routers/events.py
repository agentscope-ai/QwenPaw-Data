# -*- coding: utf-8 -*-
from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import aclosing

from anyio import CancelScope
from anyio.lowlevel import checkpoint_if_cancelled
from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse
from starlette.types import Send

from qwenpaw_data.host.core.api.deps import get_identity
from qwenpaw_data.host.core.api.errors import map_domain_error
from qwenpaw_data.host.core.api.sse import format_sse
from qwenpaw_data.host.core.db.engine import get_session_factory
from qwenpaw_data.host.core.db.tables import ChatRow
from qwenpaw_data.host.core.domain.chat import TERMINAL
from qwenpaw_data.host.core.domain.identity import Identity
from qwenpaw_data.host.core.repositories import ChatRepository
from qwenpaw_data.host.core.repositories.chat_event import ChatEventRepository
from qwenpaw_data.host.core.settings import get_settings
from qwenpaw_data.host.core.stream.hub import get_hub
from qwenpaw_data.host.core.utils.session import access_session
from qwenpaw_data.host.core.utils.status import is_terminal_response

router = APIRouter(tags=["events"])
_REPLAY_PAGE = 256


class _EventResponse(StreamingResponse):
    body_iterator: AsyncGenerator[str, None]

    async def stream_response(self, send: Send) -> None:
        # A socket error during send leaves the generator suspended at yield.
        # Close it now so the hub can release the subscriber immediately.
        async with aclosing(self.body_iterator):
            await super().stream_response(send)


@router.get("/sessions/{session_id}/chats/{chat_id}/events")
async def chat_events(
    request: Request,
    session_id: str,
    chat_id: str,
    identity: Identity = Depends(get_identity),
    after_sequence_number: int = Query(-1, ge=-1),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    after = after_sequence_number
    if last_event_id is not None and last_event_id.strip().isdigit():
        after = max(after, int(last_event_id.strip()))

    try:
        async with get_session_factory()() as db:
            await access_session(db, identity, session_id)
            await ChatRepository(db, identity).get(chat_id, session_id=session_id)
    except Exception as exc:
        http = map_domain_error(exc)
        if http:
            raise http from exc
        raise

    async def replay(cursor: int):
        # Finish the short read and return the connection on disconnect.
        # Never shield a queue wait, heartbeat, network send or generator yield.
        with CancelScope(shield=True):
            async with get_session_factory()() as db:
                events = ChatEventRepository(db, identity)
                batch = await events.read_after(chat_id, cursor, limit=_REPLAY_PAGE)
                row = await db.get(ChatRow, chat_id)
                if row is None:
                    raise LookupError("chat not found")
                terminal = row.status in TERMINAL
                exhausted = (
                    not batch
                    and terminal
                    and cursor >= row.last_sequence_number
                    and await events.terminal_delivered(chat_id, cursor)
                )
        await checkpoint_if_cancelled()
        return batch, terminal, exhausted

    async def gen() -> AsyncGenerator[str, None]:
        cursor = after
        cfg = get_settings().stream
        clock = asyncio.get_running_loop().time
        heartbeat = clock() + cfg.sse_heartbeat_seconds
        replay_at = 0.0
        deadline: float | None = None
        hub = get_hub()
        # Subscribe first. Commits racing the snapshot can arrive twice.
        queue = hub.attach(chat_id, maxsize=cfg.sse_queue_size)
        try:
            while True:
                now = clock()
                if now >= replay_at:
                    if await request.is_disconnected():
                        return
                    batch, terminal, exhausted = await replay(cursor)
                    if exhausted:
                        return
                    if terminal and deadline is None:
                        deadline = clock() + cfg.heartbeat_ttl_seconds
                    if deadline is not None and not batch and clock() >= deadline:
                        # A terminal status alone cannot prove final delivery.
                        return
                    replay_at = clock() + cfg.sse_replay_seconds
                    if len(batch) == _REPLAY_PAGE:
                        replay_at = 0.0
                    elif deadline is not None:
                        replay_at = min(replay_at, deadline)
                elif now >= heartbeat:
                    yield ": keepalive\n\n"
                    heartbeat = clock() + cfg.sse_heartbeat_seconds
                    continue
                else:
                    try:
                        async with asyncio.timeout_at(min(heartbeat, replay_at)):
                            item = await hub.receive(queue)
                    except TimeoutError:
                        continue
                    if item is None or item.sequence_number > cursor + 1:
                        # Overflow, a late subscription or publisher shutdown.
                        # Only a durable replay can safely skip a sequence.
                        replay_at = 0.0
                        continue
                    if item.sequence_number <= cursor:
                        continue
                    batch = [item]
                    replay_at = clock() + cfg.sse_replay_seconds

                for obj in batch:
                    if await request.is_disconnected():
                        return
                    yield format_sse(obj)
                    cursor = obj.sequence_number
                    if is_terminal_response(obj):
                        return
                    heartbeat = clock() + cfg.sse_heartbeat_seconds
        finally:
            hub.detach(chat_id, queue)

    return _EventResponse(gen(), media_type="text/event-stream")
