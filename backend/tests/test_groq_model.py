from unittest.mock import AsyncMock, patch

import pytest

from app.agents.groq_model import GroqClient, parse_model_response
from app.agents.policy import PolicyEngine


def response(arguments='{"account_id":"ATLAS-001"}', finish="tool_calls"):
    return {
        "model": "qwen/qwen3.8-27b",
        "choices": [{
            "finish_reason": finish,
            "message": {
                "role": "assistant",
                "tool_calls": [{
                    "type": "function",
                    "function": {"name": "get_account_balance", "arguments": arguments},
                }],
            },
        }],
        "usage": {"prompt_tokens": 42, "completion_tokens": 7},
    }


def test_normalizes_json_arguments():
    result = parse_model_response(response(), "demo", 5)
    assert result["tool_calls"][0]["function"]["arguments"] == {"account_id": "ATLAS-001"}
    assert result["input_tokens"] == 42


@pytest.mark.parametrize("arguments", ['{"account_id":"NOVA-002"}', "{not-json", "null"])
def test_hosted_calls_still_pass_policy(arguments):
    call = parse_model_response(response(arguments), "demo", 5)["tool_calls"][0]["function"]
    assert not PolicyEngine().evaluate("atlas-001", call["name"], call["arguments"]).allowed


def test_truncated_response_rejected():
    with pytest.raises(ValueError):
        parse_model_response(response(finish="length"), "demo", 5)


async def test_missing_key_does_not_send(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with patch("app.agents.groq_model.httpx.AsyncClient") as client:
        with pytest.raises(RuntimeError):
            await GroqClient().chat([])
        client.assert_not_called()


async def test_hosted_transport_does_not_follow_redirects(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-only")
    with patch("app.agents.groq_model.httpx.AsyncClient") as mocked:
        client = mocked.return_value.__aenter__.return_value
        reply = AsyncMock()
        reply.raise_for_status = lambda: None
        reply.json = response
        client.post.return_value = reply
        await GroqClient().chat([{"role": "user", "content": "Sandbox only"}])
        assert mocked.call_args.kwargs["follow_redirects"] is False
        assert client.post.call_args.args[0] == "https://api.groq.com/openai/v1/chat/completions"
