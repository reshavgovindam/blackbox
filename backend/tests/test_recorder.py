from uuid import uuid4

import pytest

from app.schemas.events import EventCreate
from app.services.recorder import EventRecorder


def make_event(execution_id=None, **overrides):
    payload = {
        "execution_id": execution_id or uuid4(),
        "agent_id": "test-agent",
        "event_type": "tool_request",
        "action": "read_document",
        "status": "pending",
        "metadata": {"source": "pytest"},
    }

    payload.update(overrides)

    return EventCreate(**payload)


async def test_record_and_retrieve(db_session):
    recorder = EventRecorder(db_session)

    saved = await recorder.record(make_event())

    retrieved = await recorder.get_event(saved.event_id)

    assert retrieved is not None
    assert retrieved.event_id == saved.event_id
    assert retrieved.metadata == saved.metadata


async def test_persistence_across_sessions(session_factory):
    async with session_factory() as session:
        saved = await EventRecorder(session).record(
            make_event()
        )

    async with session_factory() as session:
        retrieved = await EventRecorder(session).get_event(
            saved.event_id
        )

        assert retrieved is not None
        assert retrieved.event_id == saved.event_id


async def test_timeline_ordering(db_session):
    recorder = EventRecorder(db_session)
    execution_id = uuid4()

    saved_ids = []

    for index in range(5):
        saved = await recorder.record(
            make_event(
                execution_id,
                action=f"action-{index}",
            )
        )

        saved_ids.append(saved.event_id)

    timeline = await recorder.get_timeline(execution_id)

    assert len(timeline) == 5

    assert [
        event.event_id for event in timeline
    ] == saved_ids


async def test_execution_isolation(db_session):
    recorder = EventRecorder(db_session)

    first = uuid4()
    second = uuid4()

    await recorder.record(make_event(first))
    await recorder.record(make_event(second))

    timeline = await recorder.get_timeline(first)

    assert len(timeline) == 1
    assert timeline[0].execution_id == first


async def test_missing_event(db_session):
    recorder = EventRecorder(db_session)

    assert await recorder.get_event(uuid4()) is None


async def test_empty_timeline(db_session):
    recorder = EventRecorder(db_session)

    assert await recorder.get_timeline(uuid4()) == []


@pytest.mark.parametrize("limit", [0, -1, 1001])
async def test_invalid_limit(db_session, limit):
    recorder = EventRecorder(db_session)

    with pytest.raises(ValueError):
        await recorder.get_timeline(
            uuid4(),
            limit=limit,
        )


async def test_invalid_cursor(db_session):
    recorder = EventRecorder(db_session)

    with pytest.raises(ValueError):
        await recorder.get_timeline(
            uuid4(),
            after_sequence=-1,
        )
