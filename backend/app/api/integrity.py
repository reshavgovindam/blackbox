from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.integrity import (
    ExecutionIntegrityReport,
    IntegrityStatus,
)
from app.services.verifier import IntegrityVerifier
from app.services.workspace_access import Scope, assert_execution_visible

router = APIRouter(
    prefix="/api/v1/executions",
    tags=["Cryptographic Integrity"],
)

DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_db),
]


@router.get(
    "/{execution_id}/integrity",
    response_model=ExecutionIntegrityReport,
)
async def verify_execution(
    execution_id: UUID,
    session: DatabaseSession,
    scope: Scope,
) -> ExecutionIntegrityReport:
    await assert_execution_visible(session, scope, execution_id)
    report = await IntegrityVerifier(session).verify(
        execution_id
    )

    if report.status == IntegrityStatus.NOT_FOUND:
        raise HTTPException(
            status_code=404,
            detail="Execution not found",
        )

    return report
