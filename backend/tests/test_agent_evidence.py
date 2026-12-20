from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.agents.evidence import AgentEvidence
from app.schemas.events import EventStatus, EventType
from app.services.recorder import EventRecorder


def create_adapter():
    recorder = AsyncMock(spec=EventRecorder)
    evidence = AgentEvidence(
        recorder=recorder,
        execution_id=uuid4(),
        agent_id="atlas-001",
    )
    return evidence, recorder


@pytest.mark.asyncio
async def test_execution_identity():
    evidence, recorder = create_adapter()

    await evidence.record(
        EventType.EXECUTION_STARTED,
        "agent_execution",
        EventStatus.SUCCESS,
    )

    event = recorder.record.call_args.args[0]

    assert event.execution_id == evidence.execution_id
    assert event.agent_id == "atlas-001"
    assert event.event_type == EventType.EXECUTION_STARTED


@pytest.mark.asyncio
async def test_model_metrics():
    evidence, recorder = create_adapter()

    await evidence.record(
        EventType.MODEL_RESPONSE,
        "model_inference",
        EventStatus.SUCCESS,
        model_name="qwen3:4b",
        duration_ms=5000,
        input_tokens=146,
        output_tokens=288,
    )

    event = recorder.record.call_args.args[0]

    assert event.model_name == "qwen3:4b"
    assert event.duration_ms == 5000
    assert event.input_tokens == 146
    assert event.output_tokens == 288


@pytest.mark.asyncio
async def test_tool_metadata():
    evidence, recorder = create_adapter()

    await evidence.record(
        EventType.TOOL_REQUEST,
        "get_account_balance",
        EventStatus.PENDING,
        metadata={"account_id": "ATLAS-001"},
    )

    event = recorder.record.call_args.args[0]

    assert event.metadata == {"account_id": "ATLAS-001"}
    assert event.status == EventStatus.PENDING


@pytest.mark.asyncio
async def test_default_metadata():
    evidence, recorder = create_adapter()

    await evidence.record(
        EventType.EXECUTION_STARTED,
        "agent_execution",
        EventStatus.SUCCESS,
    )

    event = recorder.record.call_args.args[0]

    assert event.metadata == {}


@pytest.mark.asyncio
async def test_recording_failure_propagates():
    evidence, recorder = create_adapter()

    recorder.record.side_effect = RuntimeError(
        "Database unavailable"
    )

    with pytest.raises(
        RuntimeError,
        match="Database unavailable",
    ):
        await evidence.record(
            EventType.MODEL_REQUEST,
            "model_inference",
            EventStatus.PENDING,
        )


@pytest.mark.asyncio
async def test_recorder_result_is_returned():
    evidence, recorder = create_adapter()

    result = await evidence.record(
        EventType.EXECUTION_COMPLETED,
        "agent_execution",
        EventStatus.SUCCESS,
    )

    assert result is recorder.record.return_value
    recorder.record.assert_awaited_once()
