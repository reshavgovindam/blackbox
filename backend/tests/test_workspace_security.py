import time
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.exc import IntegrityError

from app.agents.ollama import OllamaClient
from app.core.rate_limit import RateLimiter, agent_limiter, auth_limiter
from app.core.security import generate_session_token, hash_session_token
from app.models.identity import (
    ExecutionOwnership,
    LoginSession,
    UserAccount,
    Workspace,
    WorkspaceMember,
)
from app.schemas.events import EventCreate
from app.services.recorder import EventRecorder

SERVICE = {"Authorization": "Bearer test-only-service-token"}
BASE = "/api/v1"


def event():
    return EventCreate(
        execution_id=uuid4(),
        agent_id="atlas-001",
        event_type="execution_started",
        action="workspace-test",
        status="pending",
    )


@pytest_asyncio.fixture
async def scoped(api_client, session_factory, monkeypatch):
    monkeypatch.delenv("BLACKBOX_LEGACY_LOCAL", raising=False)
    monkeypatch.setenv("BLACKBOX_API_TOKEN", "test-only-service-token")
    monkeypatch.setenv("BLACKBOX_ENV", "production")
    auth_limiter.clear()
    agent_limiter.clear()

    async with session_factory() as db:
        a = Workspace(name="Alpha")
        b = Workspace(name="Beta")
        admin = UserAccount(email="alpha@example.com", password_hash="not-used")
        viewer = UserAccount(email="viewer@example.com", password_hash="not-used")
        other = UserAccount(email="beta@example.com", password_hash="not-used")
        db.add_all([a, b, admin, viewer, other])
        await db.flush()
        headers = {}
        for user, ws, role, key in [
            (admin, a, "admin", "admin"),
            (viewer, a, "viewer", "viewer"),
            (other, b, "admin", "other"),
        ]:
            token = generate_session_token()
            db.add(
                WorkspaceMember(
                    user_id=user.user_id, workspace_id=ws.workspace_id, role=role
                )
            )
            now = int(time.time())
            db.add(
                LoginSession(
                    token_hash=hash_session_token(token),
                    user_id=user.user_id,
                    created_at=now,
                    expires_at=now + 3600,
                )
            )
            headers[key] = {
                **SERVICE,
                "X-BlackBox-Session": token,
                "X-BlackBox-Workspace": ws.workspace_id,
            }
        await db.commit()
        a_id = a.workspace_id
        b_id = b.workspace_id

    async with session_factory() as db:
        owned_a = await EventRecorder(db, a_id).record(event())
        owned_b = await EventRecorder(db, b_id).record(event())
        legacy = await EventRecorder(db).record(event())

    return api_client, headers, owned_a, owned_b, legacy


async def test_scoped_list_excludes_other_and_legacy(scoped):
    client, headers, a, b, legacy = scoped
    result = await client.get(BASE + "/executions", headers=headers["admin"])
    assert result.status_code == 200
    ids = {item["execution_id"] for item in result.json()["executions"]}
    assert ids == {str(a.execution_id)}
    assert str(b.execution_id) not in ids
    assert str(legacy.execution_id) not in ids


async def test_all_execution_reads_are_scoped(scoped):
    client, headers, a, b, legacy = scoped
    for item in [b, legacy]:
        for path in [
            f"/events/{item.event_id}",
            f"/executions/{item.execution_id}/timeline",
            f"/executions/{item.execution_id}/integrity",
        ]:
            response = await client.get(BASE + path, headers=headers["admin"])
            assert response.status_code == 404
    for path in [
        f"/events/{a.event_id}",
        f"/executions/{a.execution_id}/timeline",
        f"/executions/{a.execution_id}/integrity",
    ]:
        assert (await client.get(BASE + path, headers=headers["viewer"])).status_code == 200


async def test_workspace_header_cannot_grant_access(scoped):
    client, headers, _, _, _ = scoped
    forged = {
        **headers["admin"],
        "X-BlackBox-Workspace": headers["other"]["X-BlackBox-Workspace"],
    }
    assert (await client.get(BASE + "/executions", headers=forged)).status_code == 404
    assert (await client.get(BASE + "/executions", headers=SERVICE)).status_code == 401


async def test_production_ignores_legacy_switch(scoped, monkeypatch):
    client, _, _, _, _ = scoped
    monkeypatch.setenv("BLACKBOX_LEGACY_LOCAL", "1")
    assert (await client.get(BASE + "/executions", headers=SERVICE)).status_code == 401
    monkeypatch.delenv("BLACKBOX_API_TOKEN")
    assert (await client.get(BASE + "/executions")).status_code == 401


async def test_legacy_mode_cannot_see_or_append_owned_evidence(scoped, monkeypatch):
    client, _, a, _, legacy = scoped
    monkeypatch.setenv("BLACKBOX_ENV", "development")
    monkeypatch.setenv("BLACKBOX_LEGACY_LOCAL", "1")
    response = await client.get(BASE + "/executions", headers=SERVICE)
    assert [x["execution_id"] for x in response.json()["executions"]] == [
        str(legacy.execution_id)
    ]
    assert (
        await client.get(BASE + f"/events/{a.event_id}", headers=SERVICE)
    ).status_code == 404
    forged = event().model_copy(update={"execution_id": a.execution_id})
    assert (
        await client.post(BASE + "/events", headers=SERVICE, json=forged.model_dump(mode="json"))
    ).status_code == 404


async def test_viewer_and_raw_event_writes_denied(scoped):
    client, headers, _, _, _ = scoped
    response = await client.post(
        BASE + "/agents/run",
        headers=headers["viewer"],
        json={"agent_id": "atlas-001", "prompt": "Read balance"},
    )
    assert response.status_code == 403
    response = await client.post(
        BASE + "/events",
        headers=headers["admin"],
        json=event().model_dump(mode="json"),
    )
    assert response.status_code == 403


async def test_agent_run_owned_and_verified(scoped, monkeypatch):
    client, headers, _, _, _ = scoped
    model = AsyncMock(return_value={
        "model": "test",
        "tool_calls": [{"function": {
            "name": "get_account_balance",
            "arguments": {"account_id": "ATLAS-001"},
        }}],
        "duration_ms": 1,
        "input_tokens": 1,
        "output_tokens": 1,
    })
    monkeypatch.setattr(OllamaClient, "chat", model)
    response = await client.post(
        BASE + "/agents/run",
        headers=headers["admin"],
        json={"agent_id": "atlas-001", "prompt": "Read balance"},
    )
    assert response.status_code == 200, response.text
    execution = response.json()["execution_id"]
    result = await client.get(
        BASE + f"/executions/{execution}/integrity", headers=headers["admin"]
    )
    assert result.json()["status"] == "consistent"
    assert result.json()["protected_events"] == 7
    assert (
        await client.get(
            BASE + f"/executions/{execution}/timeline", headers=headers["other"]
        )
    ).status_code == 404


async def test_owned_run_rollback_does_not_leave_claim(
    scoped, session_factory, monkeypatch
):
    _, headers, _, _, _ = scoped
    payload = event()
    monkeypatch.setattr(
        "app.services.recorder.compute_chain_hash", lambda *args: "invalid"
    )
    async with session_factory() as db:
        with pytest.raises(IntegrityError):
            await EventRecorder(
                db, headers["admin"]["X-BlackBox-Workspace"]
            ).record(payload)
    async with session_factory() as db:
        assert await db.get(ExecutionOwnership, str(payload.execution_id)) is None


async def test_legacy_record_cannot_be_claimed(scoped, session_factory):
    _, headers, _, _, legacy = scoped
    async with session_factory() as db:
        with pytest.raises(PermissionError):
            await EventRecorder(
                db, headers["admin"]["X-BlackBox-Workspace"]
            ).record(event().model_copy(update={"execution_id": legacy.execution_id}))


def test_rate_limiter_limits_each_key_and_bounds_memory():
    limiter = RateLimiter(max_keys=2)
    assert limiter.allow("alpha", 2)
    assert limiter.allow("alpha", 2)
    assert not limiter.allow("alpha", 2)
    assert limiter.allow("beta", 2)
    assert not limiter.allow("gamma", 2)


async def test_auth_rate_limit_is_enforced(scoped):
    client, _, _, _, _ = scoped
    for _ in range(12):
        response = await client.post(BASE + "/auth/login", headers=SERVICE, json={})
        assert response.status_code == 422
    assert (
        await client.post(BASE + "/auth/login", headers=SERVICE, json={})
    ).status_code == 429
