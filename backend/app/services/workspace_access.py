from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access_mode import legacy_local_enabled
from app.db.session import get_db
from app.models.identity import ExecutionOwnership
from app.services.identity import authenticate_session, require_workspace_role


@dataclass(frozen=True)
class WorkspaceScope:
    workspace_id: str
    user_id: str
    role: str

    def require_operator(self) -> None:
        if self.role not in {"admin", "operator"}:
            raise HTTPException(403, "Insufficient workspace permissions")


async def resolve_scope(
    db: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str | None, Header(alias="X-BlackBox-Session")] = None,
    workspace: Annotated[str | None, Header(alias="X-BlackBox-Workspace")] = None,
) -> WorkspaceScope | None:
    if legacy_local_enabled() and token is None and workspace is None:
        return None

    principal = await authenticate_session(db, token)
    try:
        if workspace is None:
            raise ValueError
        workspace_id = str(UUID(workspace))
    except ValueError as exc:
        raise HTTPException(404, "Workspace not found") from exc

    member = await require_workspace_role(
        db, principal, workspace_id, {"admin", "operator", "viewer"}
    )
    return WorkspaceScope(workspace_id, principal.user_id, member.role)


Scope = Annotated[WorkspaceScope | None, Depends(resolve_scope)]


async def assert_execution_visible(
    db: AsyncSession,
    scope: WorkspaceScope | None,
    execution_id: UUID,
) -> None:
    owner = await db.get(ExecutionOwnership, str(execution_id))
    if scope is None:
        visible = owner is None
    else:
        visible = owner is not None and owner.workspace_id == scope.workspace_id
    if not visible:
        raise HTTPException(404, "Execution not found")
