"""Private, per-turn capture. Publish a manifest only after all files have landed."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import tempfile
from typing import Any

logger = logging.getLogger(__name__)

# Reject the affected sample instead of silently changing the prefix for replay.
_PRIVATE = re.compile(
    r"""(?ix)
    \b(?:api[_-]?key|authorization|password|access_token|swanlab_api_key|
      reference_sql|reference_result|reference_answer|expected_action|expected_answer|
      gold_answer|gold_sql|gold_result|question_pair|
      query_spec|final_answer|reasoning_content|thinking_content)["']?\s*[:=]
    |\bbearer\s+[a-z0-9._~+/=-]{8,}
    |\bsk-[a-z0-9_-]{18,}
    |://[^\s/:]+:[^\s/@]+@
    |<think>
    """,
)


def _serialize(value: Any, secret: str) -> bytes:
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if (
        secret and json.dumps(secret, ensure_ascii=False)[1:-1] in raw
    ) or _PRIVATE.search(raw.replace('\\"', '"')):
        raise ValueError("private or reference data")
    return raw.encode()


def _write(path: Path, raw: bytes) -> None:
    # The parent is private and unique to this attempt, including across workers.
    tmp = path.with_suffix(".tmp")
    with os.fdopen(
        os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
    ) as f:
        f.write(raw)
    tmp.replace(path)


class RolloutStore:
    def __init__(self, root: Path, *, capacity: int = 16, secret: str = ""):
        self.root = root
        self._secret = secret
        self.path: Path | None = None
        self.failed = False
        self.queue: asyncio.Queue[tuple[str, dict] | None] = asyncio.Queue(capacity)
        self.worker: asyncio.Task | None = None
        self.hashes: dict[str, str] = {}

    def reject(self, reason: str) -> None:
        if not self.failed:
            logger.warning(
                "Incomplete rollout capture (%s). Excluding this turn.", reason
            )
        self.failed = True

    def submit(self, name: str, record: dict) -> None:
        if self.failed:
            return
        if self.worker is None:
            self.worker = asyncio.create_task(self._drain(), name="rollout-writer")
        try:
            self.queue.put_nowait((name, record))
        except asyncio.QueueFull:
            self.reject("queue full")

    def _save(self, name: str, record: dict) -> None:
        raw = _serialize(record, self._secret)
        if self.path is None:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.path = Path(tempfile.mkdtemp(prefix="episode-", dir=self.root))
            (self.path / "model_calls").mkdir(mode=0o700)
        _write(self.path / name, raw)
        self.hashes[name] = hashlib.sha256(raw).hexdigest()

    async def _drain(self) -> None:
        while (item := await self.queue.get()) is not None:
            if not self.failed:
                try:
                    await asyncio.to_thread(self._save, *item)
                except Exception as exc:
                    self.reject(type(exc).__name__)

    async def finish(self, manifest: dict) -> None:
        if self.worker is not None:
            await self.queue.put(None)
            await self.worker
        if self.failed or self.path is None:
            return
        # Incomplete directories have no manifest and must never be imported.
        try:
            await asyncio.to_thread(
                _write,
                self.path / "manifest.json",
                _serialize({**manifest, "sha256": self.hashes}, self._secret),
            )
        except Exception as exc:
            self.reject(type(exc).__name__)
