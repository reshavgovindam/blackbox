"""Hosted inference adapter. The existing controller retains tool authorization."""
import json
import os
import time

import httpx

from app.core.config import settings

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


def parse_model_response(data: dict, model: str, duration_ms: int) -> dict:
    choices = data.get("choices")
    if not isinstance(choices, list) or len(choices) != 1:
        raise ValueError("Invalid model choices")
    choice = choices[0]
    if choice.get("finish_reason") not in {"stop", "tool_calls"}:
        raise ValueError("Model did not finish normally")
    message = choice.get("message")
    if not isinstance(message, dict) or message.get("role") != "assistant":
        raise ValueError("Invalid model message")
    raw_calls = message.get("tool_calls") or []
    if not isinstance(raw_calls, list):
        raise TypeError("Invalid tool calls")
    calls = []
    for call in raw_calls:
        if not isinstance(call, dict) or call.get("type") != "function":
            raise ValueError("Unsupported tool call")
        function = call.get("function")
        if not isinstance(function, dict) or not isinstance(function.get("name"), str):
            raise TypeError("Invalid tool function")
        arguments = function.get("arguments")
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except (ValueError, RecursionError):
                pass  # The existing policy will reject malformed arguments.
        calls.append({"function": {"name": function["name"], "arguments": arguments}})
    if choice.get("finish_reason") == "tool_calls" and not calls:
        raise ValueError("Missing tool calls")
    usage = data.get("usage") or {}
    if not isinstance(usage, dict):
        raise TypeError("Invalid model usage")
    for key in ("prompt_tokens", "completion_tokens"):
        if type(usage.get(key, 0)) is not int or usage.get(key, 0) < 0:
            raise TypeError("Invalid model usage")
    return {
        "model": data.get("model") if isinstance(data.get("model"), str) else model,
        "tool_calls": calls,
        "duration_ms": duration_ms,
        "input_tokens": usage.get("prompt_tokens", 0),
        "output_tokens": usage.get("completion_tokens", 0),
    }


class GroqClient:
    def __init__(self, model: str = settings.groq_model):
        self.model = model

    async def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError("Hosted model credential not configured")
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": 0,
            "max_completion_tokens": 1024,
        }
        if tools:
            payload.update(tools=tools, tool_choice="auto")
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=90, follow_redirects=False) as client:
            response = await client.post(
                GROQ_CHAT_URL,
                headers={"Authorization": f"Bearer {key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        if not isinstance(data, dict):
            raise TypeError("Invalid model response")
        return parse_model_response(data, self.model, int((time.perf_counter() - start) * 1000))
