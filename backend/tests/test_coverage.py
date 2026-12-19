from uuid import uuid4

from sqlalchemy import delete

from app.models.event import ExecutionEvent
from app.models.integrity import EventIntegrity
from app.schemas.events import EventCreate, EventRecord
from app.schemas.integrity import IntegrityIssueCode
from app.services.recorder import EventRecorder
from app.services.verifier import IntegrityVerifier


def make_event(execution_id):
    return EventCreate(
        execution_id=execution_id,
        agent_id="coverage-test-agent",
        event_type="tool_result",
        action="process_document",
        status="success",
    )


async def insert_legacy_event(session, execution_id):
    record = EventRecord(
        **make_event(execution_id).model_dump()
    )

    payload = record.model_dump(mode="json")
    payload["event_metadata"] = payload.pop("metadata")

    session.add(ExecutionEvent(**payload))
    await session.commit()


async def test_legacy_execution(db_session):
    execution_id = uuid4()

    await insert_legacy_event(db_session, execution_id)

    report = await IntegrityVerifier(
        db_session
    ).verify(execution_id)

    assert report.status == "unprotected"
    assert report.total_events == 1
    assert report.protected_events == 0
    assert report.unprotected_events == 1
    assert report.merkle_root is None


async def test_partial_coverage(db_session):
    execution_id = uuid4()

    await insert_legacy_event(db_session, execution_id)

    await EventRecorder(db_session).record(
        make_event(execution_id)
    )

    report = await IntegrityVerifier(
        db_session
    ).verify(execution_id)

    assert report.status == "partial"
    assert report.total_events == 2
    assert report.protected_events == 1
    assert report.unprotected_events == 1

    assert any(
        issue.code == IntegrityIssueCode.MISSING_INTEGRITY
        for issue in report.issues
    )


async def test_missing_middle_evidence(db_session):
    execution_id = uuid4()
    recorder = EventRecorder(db_session)

    events = [
        await recorder.record(make_event(execution_id))
        for _ in range(3)
    ]

    await db_session.execute(
        delete(EventIntegrity).where(
            EventIntegrity.event_id
            == str(events[1].event_id)
        )
    )

    await db_session.commit()

    report = await IntegrityVerifier(
        db_session
    ).verify(execution_id)

    assert report.status == "inconsistent"
    assert report.total_events == 3
    assert report.protected_events == 2
    assert report.unprotected_events == 1
    assert report.merkle_root is None

    assert any(
        issue.code == IntegrityIssueCode.INVALID_POSITION
        for issue in report.issues
    )


async def test_missing_final_evidence(db_session):
    execution_id = uuid4()
    recorder = EventRecorder(db_session)

    events = [
        await recorder.record(make_event(execution_id))
        for _ in range(3)
    ]

    await db_session.execute(
        delete(EventIntegrity).where(
            EventIntegrity.event_id
            == str(events[-1].event_id)
        )
    )

    await db_session.commit()

    report = await IntegrityVerifier(
        db_session
    ).verify(execution_id)

    assert report.status == "partial"
    assert report.total_events == 3
    assert report.protected_events == 2
    assert report.unprotected_events == 1


async def test_unknown_execution(db_session):
    report = await IntegrityVerifier(
        db_session
    ).verify(uuid4())

    assert report.status == "not_found"
    assert report.total_events == 0
    assert report.merkle_root is None
