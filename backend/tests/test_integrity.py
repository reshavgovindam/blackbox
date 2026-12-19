import asyncio
from uuid import UUID, uuid4

from sqlalchemy import select

from app.crypto.chain import (
    GENESIS_HASH,
    ChainEntry,
    verify_chain,
)
from app.models.integrity import EventIntegrity
from app.schemas.events import EventCreate
from app.services.recorder import EventRecorder


async def test_concurrent_integrity_recording(
    session_factory,
):
    execution_id = uuid4()
    event_count = 20

    async def submit_event(index):
        async with session_factory() as session:
            recorder = EventRecorder(session)

            return await recorder.record(
                EventCreate(
                    execution_id=execution_id,
                    agent_id=f"agent-{index % 3}",
                    event_type="tool_result",
                    action=f"process_document_{index}",
                    status="success",
                    metadata={"index": index},
                )
            )

    saved = await asyncio.gather(
        *[
            submit_event(index)
            for index in range(event_count)
        ]
    )

    assert len(saved) == event_count

    async with session_factory() as session:
        statement = (
            select(EventIntegrity)
            .where(
                EventIntegrity.execution_id
                == str(execution_id)
            )
            .order_by(EventIntegrity.position)
        )

        result = await session.execute(statement)
        rows = list(result.scalars().all())

        assert len(rows) == event_count

        assert [row.position for row in rows] == list(
            range(1, event_count + 1)
        )

        assert rows[0].previous_hash == GENESIS_HASH

        for index in range(1, event_count):
            assert (
                rows[index].previous_hash
                == rows[index - 1].chain_hash
            )

        entries = [
            ChainEntry(
                position=row.position,
                event_id=UUID(row.event_id),
                event_hash=row.event_hash,
                previous_hash=row.previous_hash,
                chain_hash=row.chain_hash,
            )
            for row in rows
        ]

        events = await EventRecorder(
            session
        ).get_timeline(execution_id)

        assert len(events) == event_count

        assert verify_chain(
            events,
            entries,
            entries[-1].chain_hash,
        )
