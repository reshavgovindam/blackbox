from unittest.mock import AsyncMock, patch

import pytest

from app.agents.controller import SecureExecutionController
from app.agents.ollama import OllamaClient
from app.schemas.events import EventStatus, EventType
from app.services.recorder import EventRecorder


def tool_call(account="ATLAS-001", name="get_account_balance"):
    return {
        "function": {
            "name": name,
            "arguments": {"account_id": account},
        },
    }


def create_controller(calls):
    recorder = AsyncMock(spec=EventRecorder)
    model = AsyncMock(spec=OllamaClient)

    model.chat.return_value = {
        "model": "qwen3:4b",
        "tool_calls": calls,
        "duration_ms": 100,
        "input_tokens": 50,
        "output_tokens": 20,
    }

    controller = SecureExecutionController(
        recorder=recorder,
        model=model,
    )

    return controller, recorder, model


def recorded_events(recorder):
    return [
        call.args[0]
        for call in recorder.record.await_args_list
    ]


async def test_authorized_execution():
    controller, recorder, _ = create_controller(
        [tool_call()]
    )

    result = await controller.run(
        "atlas-001", "Retrieve balance"
    )

    assert result["status"] == "success"
    assert result["results"][0]["result"]["balance"] == "250.00"
    assert len(recorded_events(recorder)) == 7


async def test_unauthorized_account_never_executes():
    controller, recorder, _ = create_controller(
        [tool_call("NOVA-002")]
    )

    with patch("app.agents.controller.execute_tool") as tool:
        result = await controller.run(
            "atlas-001", "Retrieve Nova balance"
        )

        tool.assert_not_called()

    assert result["status"] == "blocked"

    events = recorded_events(recorder)

    assert any(
        event.event_type == EventType.POLICY_EVALUATION
        and event.status == EventStatus.BLOCKED
        for event in events
    )

    assert not any(
        event.event_type == EventType.TOOL_RESULT
        for event in events
    )


async def test_unknown_tool_never_executes():
    controller, _, _ = create_controller(
        [tool_call(name="transfer_money")]
    )

    with patch("app.agents.controller.execute_tool") as tool:
        result = await controller.run(
            "atlas-001", "Transfer money"
        )

        tool.assert_not_called()

    assert result["status"] == "blocked"


async def test_unknown_agent_is_blocked():
    controller, _, _ = create_controller(
        [tool_call()]
    )

    with patch("app.agents.controller.execute_tool") as tool:
        result = await controller.run(
            "unknown-agent", "Retrieve balance"
        )

        tool.assert_not_called()

    assert result["status"] == "blocked"


async def test_malformed_arguments_are_blocked():
    call = tool_call()
    call["function"]["arguments"] = {"account_id": 123}

    controller, _, _ = create_controller([call])

    with patch("app.agents.controller.execute_tool") as tool:
        result = await controller.run(
            "atlas-001", "Retrieve balance"
        )

        tool.assert_not_called()

    assert result["status"] == "blocked"


async def test_model_failure_is_recorded():
    controller, recorder, model = create_controller([])

    model.chat.side_effect = RuntimeError("Model unavailable")

    with pytest.raises(RuntimeError, match="Model unavailable"):
        await controller.run(
            "atlas-001", "Retrieve balance"
        )

    events = recorded_events(recorder)

    assert events[-1].event_type == EventType.EXECUTION_FAILED
    assert events[-1].status == EventStatus.FAILED


async def test_tool_failure_is_recorded():
    controller, recorder, _ = create_controller(
        [tool_call()]
    )

    with patch(
        "app.agents.controller.execute_tool",
        side_effect=ValueError("Sandbox unavailable"),
    ):
        result = await controller.run(
            "atlas-001", "Retrieve balance"
        )

    assert result["status"] == "failed"

    assert any(
        event.event_type == EventType.TOOL_RESULT
        and event.status == EventStatus.FAILED
        for event in recorded_events(recorder)
    )


async def test_tool_call_limit():
    controller, _, _ = create_controller(
        [tool_call() for _ in range(6)]
    )

    with patch("app.agents.controller.execute_tool") as tool:
        with pytest.raises(ValueError, match="Tool call limit"):
            await controller.run(
                "atlas-001", "Retrieve balances"
            )

        tool.assert_not_called()


async def test_evidence_failure_prevents_tool_execution():
    controller, recorder, _ = create_controller(
        [tool_call()]
    )

    async def fail_policy_recording(event):
        if event.event_type == EventType.POLICY_EVALUATION:
            raise RuntimeError("Evidence storage unavailable")

    recorder.record.side_effect = fail_policy_recording

    with patch("app.agents.controller.execute_tool") as tool:
        with pytest.raises(RuntimeError, match="Evidence storage"):
            await controller.run(
                "atlas-001", "Retrieve balance"
            )

        tool.assert_not_called()


async def test_execution_identity_is_consistent():
    controller, recorder, _ = create_controller(
        [tool_call()]
    )

    result = await controller.run(
        "atlas-001", "Retrieve balance"
    )

    events = recorded_events(recorder)

    assert all(
        str(event.execution_id) == result["execution_id"]
        for event in events
    )

    assert all(
        event.agent_id == "atlas-001"
        for event in events
    )


async def test_raw_prompt_not_recorded():
    controller, recorder, _ = create_controller(
        [tool_call()]
    )

    prompt = "PRIVATE_TEST_SECRET_123"

    await controller.run("atlas-001", prompt)

    assert all(
        prompt not in event.model_dump_json()
        for event in recorded_events(recorder)
    )


@pytest.mark.parametrize("prompt", ["", "   ", "x" * 4001])
async def test_invalid_prompt_rejected(prompt):
    controller, recorder, model = create_controller([])

    with pytest.raises(ValueError):
        await controller.run("atlas-001", prompt)

    model.chat.assert_not_awaited()
    recorder.record.assert_not_awaited()


async def test_no_tool_calls_is_not_success():
    controller, recorder, _ = create_controller([])

    result = await controller.run(
        "atlas-001", "Retrieve balance"
    )

    assert result["status"] == "failed"
    assert result["results"] == []

    events = recorded_events(recorder)

    assert events[-1].event_type == EventType.EXECUTION_FAILED
    assert events[-1].status == EventStatus.FAILED


async def test_mixed_execution_reports_blocked():
    controller, recorder, _ = create_controller(
        [
            tool_call("ATLAS-001"),
            tool_call("NOVA-002"),
        ]
    )

    result = await controller.run(
        "atlas-001", "Retrieve both balances"
    )

    assert result["status"] == "blocked"
    assert result["results"][0]["status"] == "success"
    assert result["results"][1]["status"] == "blocked"

    tool_results = [
        event for event in recorded_events(recorder)
        if event.event_type == EventType.TOOL_RESULT
    ]

    assert len(tool_results) == 1


async def test_malformed_model_response():
    controller, recorder, _ = create_controller(
        ["invalid_tool_call"]
    )

    with patch("app.agents.controller.execute_tool") as tool:
        with pytest.raises(TypeError):
            await controller.run(
                "atlas-001", "Retrieve balance"
            )

        tool.assert_not_called()

    assert (
        recorded_events(recorder)[-1].event_type
        == EventType.EXECUTION_FAILED
    )
