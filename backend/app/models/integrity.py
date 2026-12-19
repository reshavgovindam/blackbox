from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class EventIntegrity(Base):
    __tablename__ = "event_integrity"

    __table_args__ = (
        UniqueConstraint(
            "execution_id",
            "position",
            name="uq_integrity_execution_position",
        ),
        CheckConstraint(
            "position >= 1",
            name="ck_integrity_position",
        ),
        CheckConstraint(
            "length(event_hash) = 64",
            name="ck_integrity_event_hash",
        ),
        CheckConstraint(
            "length(previous_hash) = 64",
            name="ck_integrity_previous_hash",
        ),
        CheckConstraint(
            "length(chain_hash) = 64",
            name="ck_integrity_chain_hash",
        ),
    )

    event_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "execution_events.event_id",
            ondelete="RESTRICT",
        ),
        primary_key=True,
    )

    execution_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    event_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    previous_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    chain_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    chain_version: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="blackbox-chain-v1",
    )
