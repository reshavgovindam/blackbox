import re
import time
from dataclasses import dataclass

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_session_token
from app.models.identity import LoginSession, UserAccount, WorkspaceMember

SESSION_SECONDS = 8 * 60 * 60
TOKEN_FORMAT = re.compile(r"[A-Za-z0-9_-]{43}")


@dataclass(frozen=True)
class Principal:
    user_id: str
    email: str
    token_hash: str


async def authenticate_session(
    db: AsyncSession, token: str | None
) -> Principal:
    if token is None or TOKEN_FORMAT.fullmatch(token) is None:
        raise HTTPException(401, "Invalid or expired session")

    digest = hash_session_token(token)
    result = await db.execute(
        select(UserAccount, LoginSession)
        .join(LoginSession, LoginSession.user_id == UserAccount.user_id)
        .where(
            LoginSession.token_hash == digest,
            LoginSession.expires_at > int(time.time()),
        )
    )
    row = result.one_or_none()
    if row is None:
        raise HTTPException(401, "Invalid or expired session")
    user, session = row
    return Principal(user.user_id, user.email, session.token_hash)


async def require_workspace_role(
    db: AsyncSession,
    principal: Principal,
    workspace_id: str,
    allowed: set[str],
) -> WorkspaceMember:
    member = await db.get(
        WorkspaceMember, (principal.user_id, workspace_id)
    )
    if member is None:
        raise HTTPException(404, "Workspace not found")
    if member.role not in allowed:
        raise HTTPException(403, "Insufficient workspace permissions")
    return member
