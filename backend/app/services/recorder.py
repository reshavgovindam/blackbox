from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.crypto.chain import (
    CHAIN_VERSION,
    GENESIS_HASH,
    compute_chain_hash,
)
from app.crypto.hashing import hash_event
from app.models.event import ExecutionEvent
from app.models.identity import ExecutionOwnership
from app.models.integrity import EventIntegrity
from app.schemas.events import EventCreate, EventRecord


class EventRecorder:
    def __init__(self, session: AsyncSession, workspace_id: str | None = None):
        self.session = session
        self.workspace_id = workspace_id

    async def record(self, event: EventCreate) -> EventRecord:
        record = EventRecord(**event.model_dump())

        event_hash = hash_event(record)

        payload = record.model_dump(mode="json")
        payload["event_metadata"] = payload.pop("metadata")

        try:
            dialect = self.session.get_bind().dialect.name
            if dialect == "sqlite":
                await self.session.execute(text("BEGIN IMMEDIATE"))
            elif dialect == "postgresql":
                # Serialize event writes before allocating global sequence IDs.
                # Keep ownership, event, and integrity in the same transaction.
                await self.session.execute(
                    text("LOCK TABLE execution_events IN SHARE ROW EXCLUSIVE MODE")
                )
            else:
                raise RuntimeError("Unsupported event database")

            execution_id = str(record.execution_id)
            owner = await self.session.get(ExecutionOwnership, execution_id)
            if owner is not None:
                if owner.workspace_id != self.workspace_id:
                    raise PermissionError("Execution is owned by another workspace")
            elif self.workspace_id is not None:
                legacy = await self.session.scalar(
                    select(ExecutionEvent.sequence)
                    .where(ExecutionEvent.execution_id == execution_id)
                    .limit(1)
                )
                if legacy is not None:
                    raise PermissionError("Unowned historical execution cannot be claimed")
                self.session.add(
                    ExecutionOwnership(
                        execution_id=execution_id,
                        workspace_id=self.workspace_id,
                    )
                )

            statement = (
                select(EventIntegrity)
                .where(
                    EventIntegrity.execution_id
                    == str(record.execution_id)
                )
                .order_by(EventIntegrity.position.desc())
                .limit(1)
            )

            result = await self.session.execute(statement)
            previous = result.scalar_one_or_none()

            position = (
                previous.position + 1
                if previous else 1
            )

            previous_hash = (
                previous.chain_hash
                if previous else GENESIS_HASH
            )

            chain_hash = compute_chain_hash(
                position,
                event_hash,
                previous_hash,
            )

            row = ExecutionEvent(**payload)

            self.session.add(row)
            await self.session.flush()

            integrity = EventIntegrity(
                event_id=str(record.event_id),
                execution_id=str(record.execution_id),
                position=position,
                event_hash=event_hash,
                previous_hash=previous_hash,
                chain_hash=chain_hash,
                chain_version=CHAIN_VERSION,
            )

            self.session.add(integrity)

            await self.session.commit()

        except Exception:
            await self.session.rollback()
            raise

        return record

    @staticmethod
    def to_record(row: ExecutionEvent) -> EventRecord:
        return EventRecord(
            event_id=row.event_id,
            execution_id=row.execution_id,
            agent_id=row.agent_id,
            event_type=row.event_type,
            action=row.action,
            status=row.status,
            model_name=row.model_name,
            duration_ms=row.duration_ms,
            input_tokens=row.input_tokens,
            output_tokens=row.output_tokens,
            metadata=row.event_metadata,
            recorded_at=row.recorded_at,
            schema_version=row.schema_version,
        )

    async def get_event(
        self,
        event_id: UUID,
    ) -> EventRecord | None:
        statement = select(ExecutionEvent).where(
            ExecutionEvent.event_id == str(event_id)
        )

        result = await self.session.execute(statement)
        row = result.scalar_one_or_none()

        return self.to_record(row) if row else None

    async def get_timeline(
        self,
        execution_id: UUID,
        limit: int = 100,
        after_sequence: int = 0,
    ) -> list[EventRecord]:
        if not 1 <= limit <= 1000:
            raise ValueError("Limit must be between 1 and 1000")

        if after_sequence < 0:
            raise ValueError("Invalid sequence cursor")

        statement = (
            select(ExecutionEvent)
            .where(
                ExecutionEvent.execution_id == str(execution_id),
                ExecutionEvent.sequence > after_sequence,
            )
            .order_by(ExecutionEvent.sequence.asc())
            .limit(limit)
        )

        result = await self.session.execute(statement)

        return [
            self.to_record(row)
            for row in result.scalars().all()
        ]
