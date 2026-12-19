from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.events import EventCreate, EventRecord


def valid_payload():
    return {
        "execution_id": str(uuid4()),
        "agent_id": "test-agent",
        "event_type": "tool_request",
        "action": "read_document",
        "status": "pending",
    }


def test_valid_event():
    event = EventCreate(**valid_payload())

    assert event.agent_id == "test-agent"
    assert event.metadata == {}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("agent_id", ""),
        ("agent_id", "   "),
        ("agent_id", "a" * 129),
        ("action", ""),
        ("action", "a" * 257),
        ("execution_id", "invalid-uuid"),
        ("event_type", "unknown_event"),
        ("status", "unknown_status"),
        ("duration_ms", -1),
        ("input_tokens", -1),
        ("output_tokens", -1),
        ("event_id", str(uuid4())),
        ("recorded_at", "2026-01-01T00:00:00Z"),
        ("schema_version", "999"),
    ],
)
def test_invalid_event(field, value):
    payload = valid_payload()
    payload[field] = value

    with pytest.raises(ValidationError):
        EventCreate(**payload)


def test_missing_required_field():
    payload = valid_payload()
    del payload["agent_id"]

    with pytest.raises(ValidationError):
        EventCreate(**payload)


def test_server_generated_fields():
    event = EventCreate(**valid_payload())

    first = EventRecord(**event.model_dump())
    second = EventRecord(**event.model_dump())

    assert first.event_id != second.event_id
    assert first.recorded_at.tzinfo is not None
    assert first.schema_version == "1.0"


def test_metadata_preservation():
    payload = valid_payload()
    payload["metadata"] = {
        "nested": {"allowed": False},
        "amount": 500,
    }

    event = EventCreate(**payload)

    assert event.metadata["nested"]["allowed"] is False
    assert event.metadata["amount"] == 500
