from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class IntegrityStatus(StrEnum):
    CONSISTENT = "consistent"
    INCONSISTENT = "inconsistent"
    PARTIAL = "partial"
    UNPROTECTED = "unprotected"
    NOT_FOUND = "not_found"


class IntegrityIssueCode(StrEnum):
    EVENT_HASH_MISMATCH = "event_hash_mismatch"
    PREVIOUS_HASH_MISMATCH = "previous_hash_mismatch"
    CHAIN_HASH_MISMATCH = "chain_hash_mismatch"
    INVALID_POSITION = "invalid_position"
    MISSING_INTEGRITY = "missing_integrity"
    MISSING_EVENT = "missing_event"
    EXECUTION_MISMATCH = "execution_mismatch"
    UNSUPPORTED_VERSION = "unsupported_version"
    INVALID_EVENT = "invalid_event"
    INVALID_HASH = "invalid_hash"


class IntegrityIssue(BaseModel):
    code: IntegrityIssueCode
    message: str
    event_id: UUID | None = None
    position: int | None = None


class ExecutionIntegrityReport(BaseModel):
    execution_id: UUID
    status: IntegrityStatus

    total_events: int = Field(ge=0)
    protected_events: int = Field(ge=0)
    unprotected_events: int = Field(ge=0)

    chain_head: str | None = None
    merkle_root: str | None = None
    chain_version: str | None = None

    issues: list[IntegrityIssue] = Field(
        default_factory=list
    )
