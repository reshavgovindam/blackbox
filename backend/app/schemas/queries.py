from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.events import EventRecord


class TimelinePage(BaseModel):
    execution_id: UUID
    events: list[EventRecord]
    count: int
    has_more: bool
    next_cursor: int | None = None


class ExecutionSummary(BaseModel):
    execution_id: UUID
    agent_ids: list[str]
    event_count: int
    blocked_count: int
    failed_count: int
    first_recorded_at: datetime
    last_recorded_at: datetime


class ExecutionPage(BaseModel):
    executions: list[ExecutionSummary]
    count: int
    has_more: bool
    next_cursor: int | None = None
