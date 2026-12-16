# -*- coding: utf-8 -*-
from __future__ import annotations

import asyncio
import os
from contextlib import AsyncExitStack, asynccontextmanager

from qwenpaw_data_auth import AuthConfig, bootstrap_local
from qwenpaw_data_auth.database import control_plane_dsn

from qwenpaw_data.host.core.api.auth_middleware import (
    auth_middleware,
    validate_startup_configuration,
)
from qwenpaw_data.host.core.api.errors import http_exception_handler
from qwenpaw_data.host.core.api.routers import api_router, legacy_api_router
from qwenpaw_data.host.core.channels import ChannelManager
from qwenpaw_data.host.core.cron.manager import CronManager
from qwenpaw_data.host.core.db.engine import get_session_factory, init_db, reset_engine
from qwenpaw_data.host.core.providers.usage import usage_writer
from qwenpaw_data.host.core.settings.db import validate_legacy_store_mode
from qwenpaw_data.host.core.tracing import (
    tracer_install,
    tracer_shutdown,
)
from qwenpaw_data.host.core.tracing.scores import TracerScoreFlusher
from qwenpaw_data.host.core.runtime.recovery import ChatRecovery
from qwenpaw_data.host.core.stream.hub import reset_hub
from qwenpaw_data.host.core.upgrades import warn_about_local_stores
from qwenpaw_data.host.core.workspace import (
    get_workspace_manager,
    stop_workspace_manager,
)
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from qwenpaw_data.tracing.export.score import flush_span_scores

_CORS_ORIGINS_ENV = "QWENPAW_DATA_CORS_ALLOW_ORIGINS"


def _cors_origins() -> list[str]:
    raw = (os.environ.get(_CORS_ORIGINS_ENV) or "").strip()
    if raw:
        return [origin.strip() for origin in raw.split(",") if origin.strip()]
    return ["http://127.0.0.1", "http://localhost"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_legacy_store_mode()
    validate_startup_configuration()
    # Identity schema and the local principal come first: Host tables share
    # the control-plane DB and every request is authorized against it.
    config = AuthConfig.from_env()
    if config.local_mode and not control_plane_dsn():
        await asyncio.to_thread(warn_about_local_stores, config.home)
    app.state.auth_config = await asyncio.to_thread(bootstrap_local, config)
    await reset_engine()
    async with AsyncExitStack() as cleanup:
        # Register cleanup before starting each service: initialization can fail
        # or be cancelled after allocating resources, before reaching yield.
        cleanup.push_async_callback(reset_engine)
        cleanup.callback(reset_hub)
        reset_hub()
        await init_db()
        await cleanup.enter_async_context(usage_writer())
        from qwenpaw_data.host.core.applications import applications
        for application in applications().values():
            await application.startup(app, cleanup)
        recovery = ChatRecovery(get_session_factory())
        cleanup.push_async_callback(recovery.shutdown)
        await recovery.start()
        # channel 子系统：按配置启动 enabled channel（无 enabled 则空跑）。
        channel_manager = await ChannelManager.from_config()
        cleanup.push_async_callback(channel_manager.stop_all)
        await channel_manager.start_all()
        app.state.channel_manager = channel_manager
        cleanup.push_async_callback(stop_workspace_manager)
        await get_workspace_manager().start()

        cron_manager = CronManager(get_session_factory(), channel_manager)
        cleanup.push_async_callback(cron_manager.shutdown)
        await cron_manager.start()
        cleanup.callback(tracer_shutdown)
        cleanup.push_async_callback(flush_span_scores)
        tracer_install()
        tracer_score_flusher = TracerScoreFlusher(get_session_factory())
        cleanup.push_async_callback(tracer_score_flusher.shutdown)
        tracer_score_flusher.start()
        yield


def create_app() -> FastAPI:
    app = FastAPI(title="QwenPawData Host", version="0.1.0", lifespan=lifespan)
    app.middleware("http")(auth_middleware)
    # Added after auth so CORS is outermost and 401/403 carry CORS headers.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
    )
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.include_router(api_router)
    app.include_router(legacy_api_router)
    from qwenpaw_data.host.core.applications import applications
    for application in applications().values():
        application.register(app)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
