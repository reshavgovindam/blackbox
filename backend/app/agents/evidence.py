from typing import Any
from uuid import UUID

from app.schemas.events import (
    EventCreate,
    EventRecord,
    EventStatus,
    EventType,
)
from app.services.recorder import EventRecorder


class AgentEvidence:
    """Record AI activity using the BlackBox evidence engine."""

    def __init__(
        self,
        recorder: EventRecorder,
        execution_id: UUID,
        agent_id: str,
    ):
        self.recorder = recorder
        self.execution_id = execution_id
        self.agent_id = agent_id

    async def record(
        self,
        event_type: EventType,
        action: str,
        status: EventStatus,
        *,
        model_name: str | None = None,
        duration_ms: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> EventRecord:
        event = EventCreate(
            execution_id=self.execution_id,
            agent_id=self.agent_id,
            event_type=event_type,
            action=action,
            status=status,
            model_name=model_name,
            duration_ms=duration_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            metadata=metadata or {},
        )

        return await self.recorder.record(event)
