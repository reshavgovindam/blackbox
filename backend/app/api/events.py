from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.events import EventCreate, EventRecord
from app.services.recorder import EventRecorder
from app.services.workspace_access import Scope, assert_execution_visible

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
    scope: Scope,
) -> EventRecord:
    if scope is not None:
        raise HTTPException(403, "Direct event ingestion is disabled in workspace mode")
    try:
        return await EventRecorder(session).record(event)
    except PermissionError as exc:
        raise HTTPException(404, "Execution not found") from exc


@router.get(
    "/{event_id}",
    response_model=EventRecord,
)
async def get_event(
    event_id: UUID,
    session: DatabaseSession,
    scope: Scope,
) -> EventRecord:
    record = await EventRecorder(session).get_event(event_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Execution event not found",
        )

    await assert_execution_visible(session, scope, record.execution_id)
    return record
