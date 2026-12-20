from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.controller import SecureExecutionController
from app.agents.policy import AGENT_ACCOUNTS, POLICY_VERSION
from app.db.session import get_db
from app.services.recorder import EventRecorder

router = APIRouter(
    prefix="/api/v1/agents",
    tags=["AI Agents"],
)

DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_db),
]


class RunRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    agent_id: str = Field(
        min_length=1,
        max_length=128,
    )

    prompt: str = Field(
        min_length=1,
        max_length=4000,
    )


class RunResponse(BaseModel):
    execution_id: UUID
    agent_id: str
    status: Literal["success", "blocked", "failed"]
    results: list[dict[str, Any]]


@router.get("/policies")
async def list_policies():
    return {
        "policy_version": POLICY_VERSION,
        "authorized_tool": "get_account_balance",
        "agents": [
            {
                "agent_id": agent_id,
                "allowed_accounts": sorted(accounts),
            }
            for agent_id, accounts in sorted(
                AGENT_ACCOUNTS.items()
            )
        ],
        "environment": "sandbox",
    }


@router.post(
    "/run",
    response_model=RunResponse,
)
async def run_agent(
    request: RunRequest,
    session: DatabaseSession,
) -> RunResponse:

    if request.agent_id not in AGENT_ACCOUNTS:
        raise HTTPException(
            status_code=422,
            detail="Unknown agent",
        )

    controller = SecureExecutionController(
        EventRecorder(session)
    )

    result = await controller.run(
        agent_id=request.agent_id,
        prompt=request.prompt,
    )

    return RunResponse.model_validate(result)
