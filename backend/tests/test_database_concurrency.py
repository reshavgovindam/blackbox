import asyncio
from uuid import uuid4

from sqlalchemy import select

from app.models.integrity import EventIntegrity
from app.schemas.events import EventCreate
from app.services.recorder import EventRecorder
from app.services.verifier import IntegrityVerifier


async def test_concurrent_events_preserve_chain(session_factory):
    execution_id = uuid4()

    async def record_one(index: int) -> None:
        async with session_factory() as session:
            await EventRecorder(session).record(
                EventCreate(
                    execution_id=execution_id,
                    agent_id="test-agent",
                    event_type="tool_result",
                    action=f"synthetic-{index}",
                    status="success",
                )
            )

    await asyncio.gather(*(record_one(index) for index in range(8)))
    async with session_factory() as db:
        positions = (
            await db.scalars(
                select(EventIntegrity.position)
                .where(EventIntegrity.execution_id == str(execution_id))
                .order_by(EventIntegrity.position)
            )
        ).all()
        assert list(positions) == list(range(1, 9))
        report = await IntegrityVerifier(db).verify(execution_id)
        assert report.status == "consistent"
        assert report.protected_events == report.total_events == 8
        assert not report.issues
