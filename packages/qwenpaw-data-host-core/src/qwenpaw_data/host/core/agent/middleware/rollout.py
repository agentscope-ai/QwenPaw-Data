"""Opt-in, main-policy decision traces, separate from SSE and usage reporting."""

from __future__ import annotations

from contextlib import asynccontextmanager
from contextvars import ContextVar
from copy import deepcopy
from datetime import datetime, timezone
from functools import wraps
import os
from pathlib import Path
import time
from typing import Any
from uuid import uuid4

from agentscope.middleware import MiddlewareBase
from agentscope.model import FinishedReason

from .rollout_store import RolloutStore


def _observe_completion(decision, completion):
    # AgentScope merges deltas but does not propagate a provider length limit.
    if getattr(completion, "id", None):
        decision["provider_response_id"] = completion.id
    if getattr(completion, "model", None):
        decision["provider_model"] = completion.model
    for choice in getattr(completion, "choices", None) or ():
        if getattr(choice, "finish_reason", None):
            decision["finish_reason"] = choice.finish_reason


@asynccontextmanager
async def _observe_stream(response, decision):
    async def chunks(stream):
        async for chunk in stream:
            _observe_completion(decision, chunk)
            yield chunk

    async with response as stream:
        yield chunks(stream)


def _public_action(response: Any) -> dict:
    text = []
    calls = []
    for block in response.content:
        if block.type == "text":
            text.append(block.text)
        elif block.type == "tool_call":
            calls.append(
                {
                    "id": block.id,
                    "type": "function",
                    "function": {"name": block.name, "arguments": block.input},
                }
            )
        elif block.type != "thinking":
            raise ValueError("unsupported assistant block")
    target: dict[str, Any] = {"role": "assistant", "content": "".join(text)}
    if calls:
        target["tool_calls"] = calls
    return target


class RolloutTraceMiddleware(MiddlewareBase):
    """One instance per Host turn. Record the SDK request after model formatting."""

    def __init__(
        self,
        store: RolloutStore,
        *,
        chat_id: str,
        session_id: str,
        provider: str,
        policy: str,
        source: str,
    ):
        self.store = store
        self.identity = dict(
            chat_id=chat_id,
            session_id=session_id,
            provider=provider,
            policy=policy,
            source=source,
        )
        self._active: ContextVar[dict | None] = ContextVar("decision", default=None)
        self.current: dict | None = None
        self.count = 0
        self.complete = True

    @classmethod
    def attach(cls, ctx, model) -> RolloutTraceMiddleware | None:
        root = os.environ.get("QWENPAW_DATA_ROLLOUT_DIR")
        if not root:
            return None
        config = ctx.user_runtime_config.default
        trace = cls(
            RolloutStore(Path(root), secret=config.api_key),
            chat_id=ctx.chat_id,
            session_id=ctx.session_id,
            provider=config.provider_id,
            policy=os.environ.get("QWENPAW_DATA_ROLLOUT_POLICY")
            or getattr(model, "model", "unknown"),
            source=os.environ.get("QWENPAW_DATA_ROLLOUT_SOURCE", "unassigned"),
        )
        # Each DataAgent gets its own model/client. Avoid global SDK changes.
        try:
            if not Path(root).is_absolute() or trace.identity["source"] not in {
                "student",
                "teacher",
                "unassigned",
            }:
                raise ValueError("Invalid rollout configuration")
            workspace = getattr(getattr(ctx, "paths", None), "workspace", None)
            if workspace and Path(root).resolve().is_relative_to(
                Path(workspace).resolve()
            ):
                raise ValueError(
                    "Rollout traces cannot be stored in the agent workspace"
                )
            trace._bind(model.client.chat.completions)
        except Exception as exc:
            trace.store.reject(type(exc).__name__)
        return trace

    def _bind(self, completions) -> None:
        create = completions.create

        @wraps(create)
        async def observed(*args, **kwargs):
            decision = self._active.get()
            if decision is not None and not self.store.failed:
                try:
                    # No transport headers, client configuration or credentials.
                    payload = {
                        k: v
                        for k, v in kwargs.items()
                        if k not in {"extra_headers", "extra_query", "timeout"}
                    }
                    decision["input"] = deepcopy(payload)
                    decision["sdk_attempts"] += 1
                except Exception as exc:
                    self.store.reject(type(exc).__name__)
            response = await create(*args, **kwargs)
            if decision is None or self.store.failed:
                return response
            if kwargs.get("stream"):
                return _observe_stream(response, decision)
            _observe_completion(decision, response)
            return response

        completions.create = observed

    async def on_model_call(self, agent, input_kwargs, next_handler):
        if self.store.failed:
            return await next_handler(**input_kwargs)
        self._flush_previous()
        self.count += 1
        decision = self.current = dict(
            request_id=uuid4().hex,
            decision_index=self.count,
            started_at=datetime.now(timezone.utc).isoformat(),
            iteration=agent.state.cur_iter,
            sdk_attempts=0,
            tool_results=[],
            invalid_for_sft=True,
            **self.identity,
        )
        start = time.monotonic()
        token = self._active.set(decision)
        try:
            response = await next_handler(**input_kwargs)
        except BaseException as exc:
            self._fail(decision, type(exc).__name__, start)
            raise
        finally:
            self._active.reset(token)
        if hasattr(response, "__aiter__"):
            return self._stream(response, decision, start)
        self._end(decision, response, start)
        return response

    async def _stream(self, response, decision, start):
        try:
            async for chunk in response:
                # AgentScope emits the assembled response once, after all deltas.
                if chunk.is_last:
                    self._end(decision, chunk, start)
                yield chunk
        except BaseException as exc:
            self._fail(decision, type(exc).__name__, start)
            raise
        finally:
            if "duration_ms" not in decision:
                self._fail(decision, "incomplete_stream", start)

    def _fail(self, decision, kind, start):
        decision.update(
            invalid_for_sft=True,
            failure={"error_code": kind},
            duration_ms=round((time.monotonic() - start) * 1000, 2),
        )
        self.complete = False

    def _end(self, decision, response, start):
        try:
            if not decision.get("input", {}).get("messages"):
                self.store.reject("missing formatted input")
                return
            usage = response.usage
            if usage is not None:
                decision["usage"] = dict(
                    input_tokens=usage.input_tokens,
                    cache_input_tokens=usage.cache_input_tokens,
                    output_tokens=usage.output_tokens,
                )
            target = _public_action(response)
            decision.update(
                target_assistant=target,
                agent_response_id=response.id,
                agent_finish_reason=str(response.finished_reason),
                duration_ms=round((time.monotonic() - start) * 1000, 2),
            )
            if (
                response.finished_reason != FinishedReason.COMPLETED
                or decision.get("finish_reason")
                not in {"stop", "tool_calls", "function_call"}
                or not (target["content"] or target.get("tool_calls"))
            ):
                self._fail(decision, "incomplete_response", start)
            else:
                decision["invalid_for_sft"] = False
        except Exception as exc:
            self.store.reject(type(exc).__name__)

    def tool_result(self, data: dict) -> None:
        if self.store.failed:
            return
        if self.current is None:
            self.store.reject("unbound tool result")
            return
        # The envelope has already assembled text/data blocks for this tool.
        self.current["tool_results"].append(dict(data))

    def _flush_previous(self) -> None:
        if self.current is None:
            return
        d, self.current = self.current, None
        calls = d.get("target_assistant", {}).get("tool_calls", [])
        expected = {(c["id"], c["function"]["name"]) for c in calls}
        results = d["tool_results"]
        actual = {(r.get("call_id"), r.get("name")) for r in results}
        if (
            len({c["id"] for c in calls if c["id"]}) != len(calls)
            or len(results) != len(expected)
            or actual != expected
            or d["invalid_for_sft"]
        ):
            d["invalid_for_sft"] = True
            self.complete = False
        d["step_has_tool_error"] = any(r.get("state") != "success" for r in results)
        self.store.submit(f"model_calls/{d['decision_index']:06d}.json", d)

    async def finish(self, status: str, question: str) -> None:
        """Called after the durable terminal event. Never treat a failure as a label."""
        last = (self.current or {}).get("target_assistant", {})
        self._flush_previous()
        self.store.submit("input.json", {"original_query": question})
        complete = self.complete and self.count > 0
        answered = bool(
            complete
            and status == "completed"
            and last.get("content", "").strip()
            and not last.get("tool_calls")
        )
        terminal = status
        if answered:
            terminal = "answered"
            self.store.submit("answer.json", {"text": last["content"]})
        elif status == "completed":
            terminal = "incomplete"
        await self.store.finish(
            dict(
                schema="qwenpaw-rollout-v1",
                **self.identity,
                status=terminal,
                model_requests=self.count,
                sql_queries=None,
                capture_complete=complete,
                training_approved=False,
                loss_policy="target_assistant_only",
            )
        )
