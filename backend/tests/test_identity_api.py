import time

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.identity import router
from app.core.security import hash_session_token
from app.db.session import Base, get_db
from app.models.identity import LoginSession, UserAccount

SERVICE = {"Authorization": "Bearer local-identity-test-token"}
CREDS = {
    "email": "alice@example.com",
    "password": "example-password-123",
}
REGISTRATION = {**CREDS, "workspace_name": "Research"}
PREFIX = "/api/v1/auth"


@pytest_asyncio.fixture
async def identity_client(tmp_path, monkeypatch):
    monkeypatch.setenv("BLACKBOX_API_TOKEN", "local-identity-test-token")
    monkeypatch.setenv("BLACKBOX_ALLOW_REGISTRATION", "1")
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'identity.db'}"
    )
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def database():
        async with factory() as session:
            yield session

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = database
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            yield client, factory
    finally:
        await engine.dispose()


async def register_and_login(client, data=None):
    data = REGISTRATION if data is None else data
    registration = await client.post(
        PREFIX + "/register", json=data, headers=SERVICE
    )
    assert registration.status_code == 201, registration.text
    login = await client.post(
        PREFIX + "/login",
        json={key: data[key] for key in ("email", "password")},
        headers=SERVICE,
    )
    assert login.status_code == 200, login.text
    return (
        registration.json(),
        {**SERVICE, "X-BlackBox-Session": login.json()["session_token"]},
    )


@pytest.mark.asyncio
async def test_registration_is_disabled_by_default(
    identity_client, monkeypatch
):
    client, _ = identity_client
    monkeypatch.delenv("BLACKBOX_ALLOW_REGISTRATION")
    response = await client.post(
        PREFIX + "/register", json=REGISTRATION, headers=SERVICE
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_service_token_is_required(identity_client, monkeypatch):
    client, _ = identity_client
    response = await client.post(PREFIX + "/register", json=REGISTRATION)
    assert response.status_code == 401
    monkeypatch.delenv("BLACKBOX_API_TOKEN")
    response = await client.post(
        PREFIX + "/register", json=REGISTRATION, headers=SERVICE
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_registration_login_and_me(identity_client):
    client, factory = identity_client
    registration, headers = await register_and_login(client)
    response = await client.get(PREFIX + "/me", headers=headers)
    assert response.status_code == 200
    result = response.json()
    assert result["user_id"] == registration["user_id"]
    assert result["workspaces"][0]["role"] == "admin"
    assert "password_hash" not in result
    token = headers["X-BlackBox-Session"]
    async with factory() as db:
        user = await db.get(UserAccount, result["user_id"])
        assert user.password_hash.startswith("$argon2id$")
        assert user.password_hash != CREDS["password"]
        session = await db.get(LoginSession, hash_session_token(token))
        assert session is not None
        assert session.token_hash != token
        assert session.expires_at > session.created_at


@pytest.mark.asyncio
async def test_duplicate_account(identity_client):
    client, _ = identity_client
    await register_and_login(client)
    response = await client.post(
        PREFIX + "/register",
        json={**REGISTRATION, "email": "ALICE@example.com"},
        headers=SERVICE,
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_bad_credentials_and_missing_session(identity_client):
    client, _ = identity_client
    await register_and_login(client)
    wrong = await client.post(
        PREFIX + "/login",
        json={**CREDS, "password": "incorrect-password"},
        headers=SERVICE,
    )
    unknown = await client.post(
        PREFIX + "/login",
        json={**CREDS, "email": "unknown@example.com"},
        headers=SERVICE,
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    no_session = await client.get(PREFIX + "/me", headers=SERVICE)
    assert no_session.status_code == 401


@pytest.mark.asyncio
async def test_validation_does_not_echo_password(identity_client):
    client, _ = identity_client
    invalid = "short"
    response = await client.post(
        PREFIX + "/login",
        json={**CREDS, "password": invalid},
        headers=SERVICE,
    )
    assert response.status_code == 422
    assert invalid not in response.text


@pytest.mark.asyncio
async def test_logout_revokes_session(identity_client):
    client, factory = identity_client
    _, headers = await register_and_login(client)
    response = await client.post(PREFIX + "/logout", headers=headers)
    assert response.status_code == 204
    response = await client.get(PREFIX + "/me", headers=headers)
    assert response.status_code == 401
    async with factory() as db:
        assert (await db.scalars(select(LoginSession))).first() is None


@pytest.mark.asyncio
async def test_expired_session(identity_client):
    client, factory = identity_client
    _, headers = await register_and_login(client)
    async with factory() as db:
        await db.execute(
            update(LoginSession).values(expires_at=int(time.time()) - 1)
        )
        await db.commit()
    response = await client.get(PREFIX + "/me", headers=headers)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_workspace_isolation_and_admin_membership(identity_client):
    client, _ = identity_client
    alice, alice_headers = await register_and_login(client)
    _, bob_headers = await register_and_login(
        client,
        {**REGISTRATION, "email": "bob@example.com", "workspace_name": "Bob"},
    )
    workspace = PREFIX + "/workspaces/" + alice["workspace_id"]
    assert (
        await client.get(workspace, headers=alice_headers)
    ).status_code == 200
    assert (
        await client.get(workspace, headers=bob_headers)
    ).status_code == 404
    added = await client.post(
        workspace + "/members",
        json={"email": "bob@example.com", "role": "viewer"},
        headers=alice_headers,
    )
    assert added.status_code == 201
    viewer = await client.get(workspace, headers=bob_headers)
    assert viewer.json()["role"] == "viewer"
    denied = await client.post(
        workspace + "/members",
        json={"email": CREDS["email"], "role": "operator"},
        headers=bob_headers,
    )
    assert denied.status_code == 403
