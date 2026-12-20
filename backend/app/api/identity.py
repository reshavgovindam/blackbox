import hmac
import os
import time
from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)
from app.db.session import get_db
from app.models.identity import (
    LoginSession,
    UserAccount,
    Workspace,
    WorkspaceMember,
)
from app.services.identity import (
    SESSION_SECONDS,
    Principal,
    authenticate_session,
    require_workspace_role,
)

DUMMY_HASH = hash_password(generate_session_token())


class PrivateValidationRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                response = await original(request)
            except RequestValidationError:
                response = JSONResponse(
                    {"detail": "Invalid authentication request"},
                    status_code=422,
                )
            response.headers["Cache-Control"] = "no-store"
            return response

        return handler


async def require_service_token(request: Request) -> None:
    configured = os.getenv("BLACKBOX_API_TOKEN")
    supplied = request.headers.get("Authorization", "")
    if not configured or not hmac.compare_digest(
        supplied.encode("utf-8"), f"Bearer {configured}".encode()
    ):
        raise HTTPException(401, "Unauthorized")


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Identity"],
    dependencies=[Depends(require_service_token)],
    route_class=PrivateValidationRoute,
)

DB = Annotated[AsyncSession, Depends(get_db)]
SessionHeader = Annotated[str | None, Header(alias="X-BlackBox-Session")]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: SecretStr = Field(min_length=12, max_length=128)


class Registration(Credentials):
    workspace_name: str = Field(min_length=1, max_length=128)


class AddMember(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    role: Literal["operator", "viewer"]


async def current_principal(
    db: DB, token: SessionHeader = None
) -> Principal:
    return await authenticate_session(db, token)


Actor = Annotated[Principal, Depends(current_principal)]


@router.post("/register", status_code=201)
async def register(data: Registration, db: DB):
    if os.getenv("BLACKBOX_ALLOW_REGISTRATION") != "1":
        raise HTTPException(403, "Registration disabled")

    name = data.workspace_name.strip()
    if not name:
        raise HTTPException(422, "Invalid workspace name")
    user = UserAccount(
        email=str(data.email).casefold(),
        password_hash=await run_in_threadpool(
            hash_password, data.password.get_secret_value()
        ),
    )
    workspace = Workspace(name=name)
    db.add_all([user, workspace])
    try:
        await db.flush()
        db.add(
            WorkspaceMember(
                user_id=user.user_id,
                workspace_id=workspace.workspace_id,
                role="admin",
            )
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "Unable to register account") from exc

    return {
        "user_id": user.user_id,
        "workspace_id": workspace.workspace_id,
        "role": "admin",
    }


@router.post("/login")
async def login(data: Credentials, db: DB):
    user = await db.scalar(
        select(UserAccount).where(
            UserAccount.email == str(data.email).casefold()
        )
    )
    valid = await run_in_threadpool(
        verify_password,
        data.password.get_secret_value(),
        user.password_hash if user is not None else DUMMY_HASH,
    )
    if user is None or not valid:
        raise HTTPException(401, "Invalid credentials")

    token = generate_session_token()
    now = int(time.time())
    db.add(
        LoginSession(
            token_hash=hash_session_token(token),
            user_id=user.user_id,
            created_at=now,
            expires_at=now + SESSION_SECONDS,
        )
    )
    await db.commit()
    return {"session_token": token, "expires_at": now + SESSION_SECONDS}


@router.get("/me")
async def me(db: DB, actor: Actor):
    result = await db.execute(
        select(Workspace, WorkspaceMember)
        .join(
            WorkspaceMember,
            WorkspaceMember.workspace_id == Workspace.workspace_id,
        )
        .where(WorkspaceMember.user_id == actor.user_id)
        .order_by(Workspace.name, Workspace.workspace_id)
    )
    return {
        "user_id": actor.user_id,
        "email": actor.email,
        "workspaces": [
            {
                "workspace_id": workspace.workspace_id,
                "name": workspace.name,
                "role": member.role,
            }
            for workspace, member in result.all()
        ],
    }


@router.post("/logout", status_code=204)
async def logout(db: DB, actor: Actor) -> Response:
    await db.execute(
        delete(LoginSession).where(
            LoginSession.token_hash == actor.token_hash,
            LoginSession.user_id == actor.user_id,
        )
    )
    await db.commit()
    return Response(status_code=204)


@router.get("/workspaces/{workspace_id}")
async def workspace_info(workspace_id: str, db: DB, actor: Actor):
    member = await require_workspace_role(
        db, actor, workspace_id, {"admin", "operator", "viewer"}
    )
    workspace = await db.get(Workspace, workspace_id)
    if workspace is None:
        raise HTTPException(404, "Workspace not found")
    return {
        "workspace_id": workspace.workspace_id,
        "name": workspace.name,
        "role": member.role,
    }


@router.post("/workspaces/{workspace_id}/members", status_code=201)
async def add_member(
    workspace_id: str, data: AddMember, db: DB, actor: Actor
):
    await require_workspace_role(db, actor, workspace_id, {"admin"})
    user = await db.scalar(
        select(UserAccount).where(
            UserAccount.email == str(data.email).casefold()
        )
    )
    if user is None:
        raise HTTPException(404, "Account not found")
    existing = await db.get(
        WorkspaceMember, (user.user_id, workspace_id)
    )
    if existing is not None:
        raise HTTPException(409, "Already a workspace member")
    db.add(
        WorkspaceMember(
            user_id=user.user_id,
            workspace_id=workspace_id,
            role=data.role,
        )
    )
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "Unable to add member") from exc
    return {"user_id": user.user_id, "role": data.role}
