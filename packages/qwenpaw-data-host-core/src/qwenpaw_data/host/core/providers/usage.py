# -*- coding: utf-8 -*-
from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from agentscope.model import ChatModelBase, ChatResponse, ChatUsage

from qwenpaw_data.host.core.db.engine import get_session_factory
from qwenpaw_data.host.core.domain.model_usage import ModelUsageContext
from qwenpaw_data.host.core.repositories.model_usage import ModelUsageRepository


logger = logging.getLogger(__name__)
_Row = dict[str, Any]
_writers: dict[asyncio.AbstractEventLoop, asyncio.Queue[_Row | None]] = {}


async def _write_batch(rows: list[_Row]) -> None:
    async with get_session_factory()() as db:
        await ModelUsageRepository.insert_batch(db, rows)
        await db.commit()


async def _drain(queue: asyncio.Queue[_Row | None]) -> None:
    while (first := await queue.get()) is not None:
        rows = [first]
        stopping = False
        # Use a short collection window, never sleep with a connection held.
        if queue.empty():
            await asyncio.sleep(0.02)
        while len(rows) < 64 and not queue.empty():
            item = queue.get_nowait()
            if item is None:
                stopping = True
                break
            rows.append(item)
        for attempt in range(3):
            try:
                await _write_batch(rows)
                break
            except Exception as exc:
                if attempt == 2:
                    logger.error(
                        "Model usage batch abandoned: rows=%d error=%s",
                        len(rows),
                        type(exc).__name__,
                    )
                else:
                    await asyncio.sleep(0.05 * (2**attempt))
        if stopping:
            return


@asynccontextmanager
async def usage_writer(*, capacity: int = 1024) -> AsyncIterator[None]:
    """One best-effort usage writer per Host loop, drained before DB disposal."""
    loop = asyncio.get_running_loop()
    if loop in _writers:
        raise RuntimeError("model usage writer already running")
    queue: asyncio.Queue[_Row | None] = asyncio.Queue(maxsize=capacity)
    _writers[loop] = queue
    worker = asyncio.create_task(_drain(queue), name="model-usage-writer")
    try:
        yield
    finally:
        del _writers[loop]
        await queue.put(None)
        await worker


def attach_model_usage(
    model: ChatModelBase,
    ctx: ModelUsageContext,
    *,
    provider_id: str,
) -> ChatModelBase:
    original = model._call_api

    async def tracked(*args: Any, **kwargs: Any) -> Any:
        result = await original(*args, **kwargs)
        if hasattr(result, "__aiter__"):
            return _track_stream(result, ctx, provider_id, model.model)
        await _persist(ctx, provider_id, model.model, result.usage)
        return result

    model._call_api = tracked  # type: ignore[method-assign]
    return model


async def _track_stream(
    result: AsyncGenerator[ChatResponse, None],
    ctx: ModelUsageContext,
    provider_id: str,
    model_id: str,
) -> AsyncGenerator[ChatResponse, None]:
    seen: ChatUsage | None = None
    async for chunk in result:
        if chunk.usage is not None:
            seen = chunk.usage
        yield chunk
    await _persist(ctx, provider_id, model_id, seen)


async def _persist(
    ctx: ModelUsageContext,
    provider_id: str,
    model_id: str,
    usage: ChatUsage | None,
) -> None:
    queue = _writers.get(asyncio.get_running_loop())
    try:
        if usage is None:
            raise ValueError("model response missing usage")
        row = ModelUsageRepository.prepare(
            ctx,
            provider_id=provider_id,
            model_id=model_id,
            input_tokens=int(usage.input_tokens),
            output_tokens=int(usage.output_tokens),
            duration_ms=int(usage.time * 1000),
            cache_read_tokens=int(usage.cache_input_tokens),
            cache_creation_tokens=int(usage.cache_creation_input_tokens),
        )
    except (ValueError, TypeError, OverflowError) as exc:
        if queue is None:
            raise
        logger.warning("Invalid model usage ignored: %s", type(exc).__name__)
        return
    if queue is None:
        # Standalone callers have no Host lifecycle to await the writer.
        await _write_batch([row])
        return
    try:
        queue.put_nowait(row)
    except asyncio.QueueFull:
        logger.warning("Model usage queue full; dropped one record")
