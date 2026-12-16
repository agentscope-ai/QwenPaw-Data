"""Exercise real formatters, SDK, AgentScope tools and envelope without a gateway."""

from __future__ import annotations

import asyncio
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from agentscope.agent._config import ReActConfig
from agentscope.credential import DashScopeCredential, OpenAICredential
from agentscope.message import TextBlock, UserMsg, ToolResultState
from agentscope.model import DashScopeChatModel, OpenAIChatModel
from agentscope.tool import FunctionTool, ToolChunk, Toolkit

from qwenpaw_data.host.core.agent.middleware.rollout import RolloutTraceMiddleware
from qwenpaw_data.host.core.agent.middleware.rollout_store import RolloutStore
from qwenpaw_data.host.core.agent.qwenpaw_data_agent import QwenPawDataAgent
from qwenpaw_data.host.core.runtime.envelope import Envelope

KEY = "stand-in-credential-for-test"
QUESTION = "Add two lookup results."
LONG = "12345" * 1200


async def lookup(index: int) -> ToolChunk:
    """Look up the test value."""
    if index == 1:
        await asyncio.sleep(0.01)
    return ToolChunk(
        content=[TextBlock(text=LONG if index == 1 else "2")],
        state=ToolResultState.SUCCESS,
    )


def fixture_response(number, stop="stop"):
    def event(delta, finish=None):
        return {
            "id": f"resp-{number}",
            "model": "example",
            "object": "chat.completion.chunk",
            "created": 12,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }

    if number == 1:
        stream = [
            event({"role": "assistant", "reasoning_content": "private-test-marker"}),
            event(
                {
                    "tool_calls": [
                        {
                            "index": i,
                            "type": "function",
                            "id": f"call-{i}",
                            "function": {"name": "lookup", "arguments": '{"index":'},
                        }
                        for i in (0, 1)
                    ]
                }
            ),
            event(
                {
                    "tool_calls": [
                        {"index": i, "function": {"arguments": str(i + 1) + "}"}}
                        for i in (0, 1)
                    ]
                }
            ),
            event({}, "tool_calls"),
        ]
    else:
        stream = [
            event({"role": "assistant", "content": "public "}),
            event({"content": "answer"}),
            event({}, stop),
        ]
    stream.append(
        {
            **event({}),
            "choices": [],
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 20,
                "total_tokens": 120,
            },
        }
    )
    return httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        content="".join(f"data: {json.dumps(c)}\n\n" for c in stream)
        + "data: [DONE]\n\n",
    )


async def exercise(
    monkeypatch, tmp_path, provider="openai", *, stop="stop", question=QUESTION
):
    sent = []

    def receive(request):
        sent.append(json.loads(request.content))
        return fixture_response(len(sent), stop)

    monkeypatch.setenv("QWENPAW_DATA_ROLLOUT_DIR", str(tmp_path))
    monkeypatch.setenv("QWENPAW_DATA_ROLLOUT_POLICY", "version-test")
    monkeypatch.setenv("QWENPAW_DATA_ROLLOUT_SOURCE", "student")
    cfg = SimpleNamespace(api_key=KEY, provider_id=provider)
    ctx = SimpleNamespace(
        chat_id="chat-test",
        session_id="session-test",
        user_runtime_config=SimpleNamespace(default=cfg),
    )
    cls, cred = (
        (OpenAIChatModel, OpenAICredential)
        if provider == "openai"
        else (DashScopeChatModel, DashScopeCredential)
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(receive)) as client:
        model = cls(
            model="example",
            credential=cred(api_key=KEY),
            stream=True,
            parameters=cls.Parameters(parallel_tool_calls=True),
            client_kwargs={"http_client": client},
        )
        trace = RolloutTraceMiddleware.attach(ctx, model)
        assert trace
        envelope = Envelope(AsyncMock(), session_factory=AsyncMock())
        envelope.rollout = trace
        agent = QwenPawDataAgent(
            "test",
            "Answer with the tools.",
            model,
            toolkit=Toolkit(tools=[FunctionTool(lookup, is_read_only=True)]),
            middlewares=[trace],
            react_config=ReActConfig(max_iters=3),
        )
        agent.state.summary = "compressed-history-marker"
        async for event in agent.reply_stream(UserMsg(name="user", content=question)):
            await envelope.translate_event(event)
        # A non-policy request on the same model must not replace the answer.
        async for _ in await model(
            messages=[UserMsg(name="user", content="auxiliary-marker")]
        ):
            pass
        await trace.finish("completed", question)
    assert len(sent) == 3
    return trace.store, sent


def read(path):
    return json.loads(path.read_text())


@pytest.mark.parametrize("provider", ["openai", "dashscope"])
async def test_policy_inputs_match_wire_and_tool_outputs(
    monkeypatch, tmp_path, provider
):
    store, sent = await exercise(monkeypatch, tmp_path, provider)
    assert not store.failed
    root = store.path
    manifest = read(root / "manifest.json")
    assert manifest["status"] == "answered" and manifest["capture_complete"]
    assert not manifest["training_approved"] and manifest["model_requests"] == 2
    assert manifest["policy"] == "version-test" and manifest["source"] == "student"
    assert read(root / "answer.json") == {"text": "public answer"}
    rows = [read(p) for p in sorted((root / "model_calls").glob("*.json"))]
    assert len(rows) == len({r["request_id"] for r in rows}) == 2
    for index, row in enumerate(rows, 1):
        for k in ("messages", "tools", "model", "stream"):
            assert row["input"][k] == sent[index - 1][k]
        assert "compressed-history-marker" in json.dumps(row["input"]["messages"])
        assert row["provider_response_id"] == f"resp-{index}"
        assert row["provider_model"] == "example"
        assert row["decision_index"] == index and row["sdk_attempts"] == 1
        assert (
            row["usage"]["input_tokens"] == 100 and row["usage"]["output_tokens"] == 20
        )
        assert row["duration_ms"] >= 0 and not row["invalid_for_sft"]
    calls = rows[0]["target_assistant"]["tool_calls"]
    assert [json.loads(c["function"]["arguments"]) for c in calls] == [
        {"index": 1},
        {"index": 2},
    ]
    assert {r["call_id"]: r["output"] for r in rows[0]["tool_results"]} == {
        "call-0": LONG,
        "call-1": "2",
    }
    assert not rows[0]["step_has_tool_error"]
    assert len(manifest["sha256"]) == 4
    for name, digest in manifest["sha256"].items():
        raw = (root / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        assert (root / name).stat().st_mode & 0o077 == 0
        for marker in (KEY, "private-test-marker", "auxiliary-marker"):
            assert marker.encode() not in raw


def test_opt_in(monkeypatch):
    monkeypatch.delenv("QWENPAW_DATA_ROLLOUT_DIR", raising=False)
    assert RolloutTraceMiddleware.attach(None, None) is None


async def test_provider_truncation_is_not_a_final_answer(monkeypatch, tmp_path):
    store, _ = await exercise(monkeypatch, tmp_path, stop="length")
    assert read(store.path / "manifest.json")["status"] == "incomplete"
    assert not (store.path / "answer.json").exists()


@pytest.mark.parametrize(
    "question",
    [KEY, '{"reference_sql":"reference-marker"}', "Bearer private-test-token"],
)
async def test_reject_private_data(monkeypatch, tmp_path, question):
    store, _ = await exercise(monkeypatch, tmp_path, question=question)
    assert store.failed
    assert not list(tmp_path.rglob("*.json"))


async def test_disk_failure_isolated(monkeypatch, tmp_path):
    def full(*args):
        raise OSError("disk full")

    monkeypatch.setattr(RolloutStore, "_save", full)
    store, _ = await exercise(monkeypatch, tmp_path)
    assert store.failed and not list(tmp_path.rglob("manifest.json"))


async def test_full_queue_does_not_block_or_publish(tmp_path):
    store = RolloutStore(tmp_path, capacity=1)
    store.submit("input.json", {})
    store.submit("answer.json", {})
    assert store.failed
    await store.finish({})
    assert not list(tmp_path.rglob("manifest.json"))


async def test_host_turn_automatic_capture(
    monkeypatch, tmp_path, seed_test_preferences
):
    from qwenpaw_data.host.core.db.engine import (
        get_session_factory,
        init_db,
        reset_engine,
    )
    from qwenpaw_data.host.core.domain.session import Session
    from qwenpaw_data.host.core.repositories import ChatRepository, SessionRepository
    from qwenpaw_data.host.core.repositories.mcp import McpRepository
    from qwenpaw_data.host.core.runtime.chat_runtime import ChatRuntime
    from qwenpaw_data.host.core.settings import clear_settings
    from qwenpaw_data.host.core.stream.hub import reset_hub
    from qwenpaw_data.host.core.workspace import (
        get_workspace_manager,
        stop_workspace_manager,
    )
    from .conftest import TEST_IDENTITY

    root = tmp_path / "rollouts"
    monkeypatch.setenv("QWENPAW_DATA_ROLLOUT_DIR", str(root))
    monkeypatch.setenv("QWENPAW_DATA_ROLLOUT_SOURCE", "teacher")
    monkeypatch.setattr(McpRepository, "sync", AsyncMock(return_value=None))
    from openai.resources.chat.completions import AsyncCompletions
    from openai.types.chat import ChatCompletionChunk
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def stream():
        async def chunks():
            for line in fixture_response(2).text.splitlines():
                if line.startswith("data: {"):
                    yield ChatCompletionChunk.model_validate_json(line[6:])

        yield chunks()

    async def create(self, **kwargs):
        assert kwargs["stream"]
        return stream()

    monkeypatch.setattr(AsyncCompletions, "create", create)
    await reset_engine()
    reset_hub()
    clear_settings()
    await init_db()
    factory = get_session_factory()
    await seed_test_preferences(factory, api_key=KEY)
    async with factory() as db:
        session = Session.create(
            identity=TEST_IDENTITY, agent_id="agent-a", title="console"
        )
        sessions = SessionRepository(db, TEST_IDENTITY)
        await sessions.add(session)
        chat = session.open_chat(
            text=QUESTION, datasource_id="ds-console", has_active_chat=False
        )
        await sessions.save(session)
        await ChatRepository(db, TEST_IDENTITY).add(chat)
        await db.commit()
    await get_workspace_manager().start()
    try:
        await ChatRuntime(factory, chat.id).run(identity=TEST_IDENTITY)
        (manifest,) = root.glob("*/manifest.json")
        info = read(manifest)
        assert info["status"] == "answered" and info["model_requests"] == 1
        assert info["source"] == "teacher" and info["chat_id"] == chat.id
        assert read(manifest.parent / "input.json") == {"original_query": QUESTION}
    finally:
        await stop_workspace_manager()
        await reset_engine()
        reset_hub()
        clear_settings()


def fresh_trace(root):
    return RolloutTraceMiddleware(
        RolloutStore(root),
        chat_id="test",
        session_id="session",
        provider="openai",
        policy="p",
        source="student",
    )


async def test_request_cancel_is_preserved(tmp_path):
    trace = fresh_trace(tmp_path)

    async def cancel(**kwargs):
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await trace.on_model_call(
            SimpleNamespace(state=SimpleNamespace(cur_iter=2)), {}, cancel
        )
    await trace.finish("canceled", QUESTION)
    root = trace.store.path
    info = read(root / "manifest.json")
    assert info["status"] == "canceled" and not info["capture_complete"]
    assert read(root / "model_calls/000001.json")["invalid_for_sft"]
    assert not (root / "answer.json").exists()


@pytest.mark.parametrize("case", ["missing", "duplicate", "foreign"])
async def test_mismatched_outputs_are_not_trainable(tmp_path, case):
    trace = fresh_trace(tmp_path)
    trace.current = dict(
        decision_index=1,
        invalid_for_sft=False,
        tool_results=[],
        target_assistant={
            "role": "assistant",
            "tool_calls": [{"id": "a", "function": {"name": "lookup"}}],
        },
    )
    trace.count = 1
    for call in {"missing": [], "duplicate": ["a", "a"], "foreign": ["b"]}[case]:
        trace.tool_result(
            dict(call_id=call, name="lookup", output="demo", state="success")
        )
    await trace.finish("completed", QUESTION)
    assert not read(trace.store.path / "manifest.json")["capture_complete"]


async def test_concurrent_turns_have_independent_files(monkeypatch, tmp_path):
    runs = await asyncio.gather(
        *(exercise(monkeypatch, tmp_path, question=f"turn-{i}") for i in range(3))
    )
    assert len({store.path for store, _ in runs}) == 3
    for i, (store, _) in enumerate(runs):
        assert read(store.path / "input.json") == {"original_query": f"turn-{i}"}
        assert (
            read(store.path / "model_calls/000001.json")["input"]["messages"]
            == runs[i][1][0]["messages"]
        )


def test_capture_cannot_publish_to_agent_workspace(monkeypatch, tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (tmp_path / "alias").symlink_to(workspace, target_is_directory=True)
    monkeypatch.setenv("QWENPAW_DATA_ROLLOUT_DIR", str(tmp_path / "alias" / "trace"))
    ctx = SimpleNamespace(
        paths=SimpleNamespace(workspace=workspace),
        chat_id="c",
        session_id="s",
        user_runtime_config=SimpleNamespace(
            default=SimpleNamespace(api_key=KEY, provider_id="openai")
        ),
    )
    client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=AsyncMock()))
    )
    trace = RolloutTraceMiddleware.attach(
        ctx, SimpleNamespace(client=client, model="model")
    )
    assert trace.store.failed and not list(workspace.iterdir())
