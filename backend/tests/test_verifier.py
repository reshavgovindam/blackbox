from uuid import uuid4

import pytest
from sqlalchemy import update

from app.models.event import ExecutionEvent
from app.models.integrity import EventIntegrity
from app.schemas.events import EventCreate
from app.schemas.integrity import (
    IntegrityIssueCode,
    IntegrityStatus,
)
from app.services.recorder import EventRecorder
from app.services.verifier import IntegrityVerifier


@pytest.fixture
async def protected_execution(db_session):
    execution_id = uuid4()
    recorder = EventRecorder(db_session)

    events = []

    for index in range(3):
        event = await recorder.record(
            EventCreate(
                execution_id=execution_id,
                agent_id="security-test-agent",
                event_type="policy_evaluation",
                action=f"evaluate_request_{index}",
                status="blocked",
                metadata={"amount": 500},
            )
        )

        events.append(event)

    return execution_id, events


async def test_original_execution(
    db_session,
    protected_execution,
):
    execution_id, _ = protected_execution

    report = await IntegrityVerifier(
        db_session
    ).verify(execution_id)

    assert report.status == IntegrityStatus.CONSISTENT
    assert report.protected_events == 3
    assert report.issues == []
    assert report.chain_head is not None
    assert report.merkle_root is not None


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "success"},
        {"action": "unauthorized_action"},
        {"event_metadata": {"amount": 50}},
    ],
)
async def test_event_tampering(
    db_session,
    protected_execution,
    changes,
):
    execution_id, events = protected_execution

    await db_session.execute(
        update(ExecutionEvent)
        .where(
            ExecutionEvent.event_id
            == str(events[1].event_id)
        )
        .values(**changes)
    )

    await db_session.commit()

    report = await IntegrityVerifier(
        db_session
    ).verify(execution_id)

    assert report.status == IntegrityStatus.INCONSISTENT

    assert any(
        issue.code
        == IntegrityIssueCode.EVENT_HASH_MISMATCH
        for issue in report.issues
    )

    assert report.merkle_root is None
    assert report.chain_head is None


@pytest.mark.parametrize(
    ("changes", "expected_issue"),
    [
        (
            {"event_hash": "f" * 64},
            IntegrityIssueCode.EVENT_HASH_MISMATCH,
        ),
        (
            {"previous_hash": "f" * 64},
            IntegrityIssueCode.PREVIOUS_HASH_MISMATCH,
        ),
        (
            {"chain_hash": "f" * 64},
            IntegrityIssueCode.CHAIN_HASH_MISMATCH,
        ),
        (
            {"position": 99},
            IntegrityIssueCode.INVALID_POSITION,
        ),
        (
            {"chain_version": "unknown-version"},
            IntegrityIssueCode.UNSUPPORTED_VERSION,
        ),
        (
            {"event_hash": "z" * 64},
            IntegrityIssueCode.INVALID_HASH,
        ),
    ],
)
async def test_integrity_tampering(
    db_session,
    protected_execution,
    changes,
    expected_issue,
):
    execution_id, events = protected_execution

    await db_session.execute(
        update(EventIntegrity)
        .where(
            EventIntegrity.event_id
            == str(events[1].event_id)
        )
        .values(**changes)
    )

    await db_session.commit()

    report = await IntegrityVerifier(
        db_session
    ).verify(execution_id)

    assert report.status == IntegrityStatus.INCONSISTENT

    assert any(
        issue.code == expected_issue
        for issue in report.issues
    )

    assert report.merkle_root is None
    assert report.chain_head is None
