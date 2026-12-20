from typing import Any
from uuid import uuid4

from app.agents.evidence import AgentEvidence
from app.agents.groq_model import GroqClient
from app.agents.ollama import BALANCE_TOOL, OllamaClient
from app.agents.policy import PolicyEngine
from app.agents.tools import execute_tool
from app.core.config import settings
from app.schemas.events import EventStatus, EventType
from app.services.recorder import EventRecorder

MAX_TOOL_CALLS = 5
MAX_PROMPT_LENGTH = 4000


class SecureExecutionController:
    """Control and record AI tool executions."""

    def __init__(
        self,
        recorder: EventRecorder,
        model: OllamaClient | GroqClient | None = None,
        policy: PolicyEngine | None = None,
    ):
        self.recorder = recorder
        self.model = model or (
            GroqClient() if settings.model_provider == "groq" else OllamaClient()
        )
        self.policy = policy or PolicyEngine()

    async def run(
        self,
        agent_id: str,
        prompt: str,
    ) -> dict[str, Any]:

        if not isinstance(prompt, str):
            raise TypeError("Prompt must be a string")

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        if len(prompt) > MAX_PROMPT_LENGTH:
            raise ValueError("Prompt is too long")

        execution_id = uuid4()

        evidence = AgentEvidence(
            recorder=self.recorder,
            execution_id=execution_id,
            agent_id=agent_id,
        )

        results = []

        await evidence.record(
            EventType.EXECUTION_STARTED,
            "secure_agent_execution",
            EventStatus.PENDING,
            metadata={
                "environment": "sandbox",
                "prompt_length": len(prompt),
            },
        )

        try:
            await evidence.record(
                EventType.MODEL_REQUEST,
                "request_tool_selection",
                EventStatus.PENDING,
            )

            response = await self.model.chat(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                tools=[BALANCE_TOOL],
            )

            calls = response["tool_calls"]

            if not isinstance(calls, list):
                raise TypeError("Invalid tool calls")

            await evidence.record(
                EventType.MODEL_RESPONSE,
                "tool_selection_received",
                EventStatus.SUCCESS,
                model_name=response["model"],
                duration_ms=response["duration_ms"],
                input_tokens=response["input_tokens"],
                output_tokens=response["output_tokens"],
                metadata={
                    "tool_call_count": len(calls),
                },
            )

            if len(calls) > MAX_TOOL_CALLS:
                raise ValueError("Tool call limit exceeded")

            for index, call in enumerate(calls):

                if not isinstance(call, dict):
                    raise TypeError("Invalid tool call")

                function = call.get("function")

                if not isinstance(function, dict):
                    raise TypeError("Invalid tool function")

                name = function.get("name")
                arguments = function.get("arguments")

                if not isinstance(name, str):
                    raise TypeError("Invalid tool name")

                safe_name = (
                    name
                    if name == "get_account_balance"
                    else "unknown_tool"
                )

                await evidence.record(
                    EventType.TOOL_REQUEST,
                    safe_name,
                    EventStatus.PENDING,
                    metadata={
                        "call_index": index,
                    },
                )

                decision = self.policy.evaluate(
                    agent_id,
                    name,
                    arguments,
                )

                await evidence.record(
                    EventType.POLICY_EVALUATION,
                    safe_name,
                    (
                        EventStatus.SUCCESS
                        if decision.allowed
                        else EventStatus.BLOCKED
                    ),
                    metadata={
                        "call_index": index,
                        "allowed": decision.allowed,
                        "reason": decision.reason,
                        "policy_version": decision.policy_version,
                    },
                )

                if not decision.allowed:
                    results.append({
                        "tool": safe_name,
                        "status": "blocked",
                        "reason": decision.reason,
                    })
                    continue

                try:
                    result = execute_tool(
                        name,
                        arguments,
                    )

                except (ValueError, TypeError, PermissionError) as exc:
                    await evidence.record(
                        EventType.TOOL_RESULT,
                        safe_name,
                        EventStatus.FAILED,
                        metadata={
                            "call_index": index,
                            "error_type": type(exc).__name__,
                        },
                    )

                    results.append({
                        "tool": safe_name,
                        "status": "failed",
                    })
                    continue

                await evidence.record(
                    EventType.TOOL_RESULT,
                    safe_name,
                    EventStatus.SUCCESS,
                    metadata={
                        "call_index": index,
                        "result": result,
                    },
                )

                results.append({
                    "tool": safe_name,
                    "status": "success",
                    "result": result,
                })

            statuses = {
                item["status"]
                for item in results
            }

            if not results or "failed" in statuses:
                final_status = EventStatus.FAILED
            elif "blocked" in statuses:
                final_status = EventStatus.BLOCKED
            else:
                final_status = EventStatus.SUCCESS

            await evidence.record(
                (
                    EventType.EXECUTION_FAILED
                    if final_status == EventStatus.FAILED
                    else EventType.EXECUTION_COMPLETED
                ),
                "secure_agent_execution",
                final_status,
                metadata={
                    "tool_call_count": len(calls),
                    "successful": sum(
                        r["status"] == "success"
                        for r in results
                    ),
                    "blocked": sum(
                        r["status"] == "blocked"
                        for r in results
                    ),
                    "failed": sum(
                        r["status"] == "failed"
                        for r in results
                    ),
                },
            )

            return {
                "execution_id": str(execution_id),
                "agent_id": agent_id,
                "status": final_status.value,
                "results": results,
            }

        except Exception as exc:
            try:
                await evidence.record(
                    EventType.EXECUTION_FAILED,
                    "secure_agent_execution",
                    EventStatus.FAILED,
                    metadata={
                        "error_type": type(exc).__name__,
                    },
                )
            except Exception:  # noqa: BLE001
                exc.add_note(
                    "Failed to record execution failure"
                )

            raise
