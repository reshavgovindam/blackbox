from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models.event import ExecutionEvent
from app.models.integrity import EventIntegrity
from app.schemas.events import EventCreate
from app.services import recorder as recorder_module
from app.services.recorder import EventRecorder
from app.services.verifier import IntegrityVerifier


async def test_atomic_recording_rollback(
    session_factory,
    monkeypatch,
):
    execution_id = uuid4()

    event = EventCreate(
        execution_id=execution_id,
        agent_id="rollback-test-agent",
        event_type="tool_result",
        action="process_document",
        status="success",
    )

    original_compute = recorder_module.compute_chain_hash

    monkeypatch.setattr(
        recorder_module,
        "compute_chain_hash",
        lambda *args: "invalid-hash",
    )

    async with session_factory() as session:
        with pytest.raises(IntegrityError):
            await EventRecorder(session).record(event)

    async with session_factory() as session:
        event_count = await session.scalar(
            select(func.count())
            .select_from(ExecutionEvent)
            .where(
                ExecutionEvent.execution_id
                == str(execution_id)
            )
        )

        integrity_count = await session.scalar(
            select(func.count())
            .select_from(EventIntegrity)
            .where(
                EventIntegrity.execution_id
                == str(execution_id)
            )
        )

        assert event_count == 0
        assert integrity_count == 0

    monkeypatch.setattr(
        recorder_module,
        "compute_chain_hash",
        original_compute,
    )

    async with session_factory() as session:
        await EventRecorder(session).record(event)

    async with session_factory() as session:
        report = await IntegrityVerifier(
            session
        ).verify(execution_id)

        assert report.status == "consistent"
        assert report.total_events == 1
        assert report.protected_events == 1
        assert report.issues == []
