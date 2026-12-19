from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class ExecutionEvent(Base):
    __tablename__ = "execution_events"

    __table_args__ = (
        Index(
            "ix_events_execution_sequence",
            "execution_id",
            "sequence",
        ),
        CheckConstraint(
            "duration_ms >= 0",
            name="ck_event_duration",
        ),
        CheckConstraint(
            "input_tokens >= 0",
            name="ck_event_input_tokens",
        ),
        CheckConstraint(
            "output_tokens >= 0",
            name="ck_event_output_tokens",
        ),
        {"sqlite_autoincrement": True},
    )

    sequence: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    event_id: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        nullable=False,
    )

    execution_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    agent_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        index=True,
    )

    event_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    action: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
    )

    model_name: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    duration_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    input_tokens: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    output_tokens: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSON,
        nullable=False,
        default=dict,
    )

    recorded_at: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    schema_version: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="1.0",
    )
