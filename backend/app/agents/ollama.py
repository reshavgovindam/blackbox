import time

import httpx

from app.core.config import settings

BALANCE_TOOL = {
    "type": "function",
    "function": {
        "name": "get_account_balance",
        "description": "Retrieve a sandbox account balance.",
        "parameters": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                },
            },
            "required": ["account_id"],
        },
    },
}


class OllamaClient:
    def __init__(
        self,
        base_url: str = settings.ollama_url,
        model: str = settings.ollama_model,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> dict:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0,
                "num_ctx": 4096,
                "num_predict": 512,
            },
        }

        if tools:
            payload["tools"] = tools

        start = time.perf_counter()

        async with httpx.AsyncClient(
            timeout=120,
        ) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )

            response.raise_for_status()
            result = response.json()

        duration_ms = int(
            (time.perf_counter() - start) * 1000
        )

        if not isinstance(result, dict):
            raise TypeError("Invalid model response")

        if result.get("done") is not True:
            raise ValueError("Incomplete model response")

        if result.get("done_reason") != "stop":
            raise ValueError("Model did not finish normally")

        message = result.get("message")

        if not isinstance(message, dict):
            raise TypeError("Invalid model message")

        if message.get("role") != "assistant":
            raise ValueError("Unexpected model role")

        tool_calls = message.get("tool_calls", [])

        if not isinstance(tool_calls, list):
            raise TypeError("Invalid tool calls")

        return {
            "model": self.model,
            "tool_calls": tool_calls,
            "duration_ms": duration_ms,
            "input_tokens": result.get(
                "prompt_eval_count", 0
            ),
            "output_tokens": result.get(
                "eval_count", 0
            ),
        }
