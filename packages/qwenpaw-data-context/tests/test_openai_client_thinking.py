from __future__ import annotations

from types import SimpleNamespace

import pytest

from context_manager import openai_client


def _fake_client(base_url: str, captured: list) -> SimpleNamespace:
    def create(**kwargs):
        captured.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))],
            usage=None,
        )

    return SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create)),
        base_url=base_url,
    )


@pytest.mark.parametrize("base_url, expected", [
    ("https://gateway.example/v1", {"enable_thinking": False, "thinking": {"type": "disabled"}}),
    ("https://dashscope.aliyuncs.com/compatible-mode/v1", {"enable_thinking": False}),
])
def test_complete_json_disable_thinking_is_vendor_aware(monkeypatch, base_url, expected) -> None:
    captured: list = []
    monkeypatch.setattr(openai_client, "get_openai_client", lambda: _fake_client(base_url, captured))

    out = openai_client.complete_json(
        [{"role": "user", "content": "say ok"}], enable_thinking=False, max_retries=0,
    )

    assert out == {"ok": True}
    assert captured[0]["extra_body"] == expected


def test_complete_json_enable_thinking(monkeypatch) -> None:
    captured: list = []
    monkeypatch.setattr(
        openai_client, "get_openai_client", lambda: _fake_client("https://gateway.example/v1", captured),
    )

    openai_client.complete_json(
        [{"role": "user", "content": "say ok"}], enable_thinking=True, max_retries=0,
    )

    assert captured[0]["extra_body"] == {"enable_thinking": True}
