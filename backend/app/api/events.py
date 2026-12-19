from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.events import EventCreate, EventRecord
from app.services.recorder import EventRecorder

router = APIRouter(
    prefix="/api/v1/events",
    tags=["Execution Events"],
)

DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_db),
]


@router.post(
    "",
    response_model=EventRecord,
    status_code=status.HTTP_201_CREATED,
)
async def create_event(
    event: EventCreate,
    session: DatabaseSession,
) -> EventRecord:
    return await EventRecorder(session).record(event)


@router.get(
    "/{event_id}",
    response_model=EventRecord,
)
async def get_event(
    event_id: UUID,
    session: DatabaseSession,
) -> EventRecord:
    record = await EventRecorder(session).get_event(event_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Execution event not found",
        )

    return record
