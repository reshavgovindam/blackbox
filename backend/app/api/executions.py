from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.queries import ExecutionPage, TimelinePage
from app.services.investigator import Investigator
from app.services.workspace_access import Scope, assert_execution_visible

router = APIRouter(
    prefix="/api/v1/executions",
    tags=["Investigations"],
)

DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_db),
]


@router.get("", response_model=ExecutionPage)
async def list_executions(
    session: DatabaseSession,
    scope: Scope,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    before_sequence: Annotated[
        int | None, Query(ge=1)
    ] = None,
) -> ExecutionPage:
    return await Investigator(session).list_executions(
        limit=limit,
        before_sequence=before_sequence,
        workspace_id=scope.workspace_id if scope else None,
    )


@router.get(
    "/{execution_id}/timeline",
    response_model=TimelinePage,
)
async def get_timeline(
    execution_id: UUID,
    session: DatabaseSession,
    scope: Scope,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    after_sequence: Annotated[int, Query(ge=0)] = 0,
) -> TimelinePage:
    await assert_execution_visible(session, scope, execution_id)
    return await Investigator(session).timeline(
        execution_id=execution_id,
        limit=limit,
        after_sequence=after_sequence,
    )
