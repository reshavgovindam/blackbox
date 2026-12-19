from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class EventType(StrEnum):
    EXECUTION_STARTED = "execution_started"
    MODEL_REQUEST = "model_request"
    MODEL_RESPONSE = "model_response"
    TOOL_REQUEST = "tool_request"
    TOOL_RESULT = "tool_result"
    POLICY_EVALUATION = "policy_evaluation"
    EXECUTION_COMPLETED = "execution_completed"
    EXECUTION_FAILED = "execution_failed"


class EventStatus(StrEnum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    BLOCKED = "blocked"


class EventCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )

    execution_id: UUID
    agent_id: str = Field(min_length=1, max_length=128)
    event_type: EventType
    action: str = Field(min_length=1, max_length=256)
    status: EventStatus

    model_name: str | None = Field(
        default=None, max_length=128
    )

    duration_ms: int | None = Field(
        default=None, ge=0
    )

    input_tokens: int | None = Field(
        default=None, ge=0
    )

    output_tokens: int | None = Field(
        default=None, ge=0
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )


class EventRecord(EventCreate):
    event_id: UUID = Field(default_factory=uuid4)

    recorded_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )

    schema_version: str = "1.0"
