import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import require_api_token


@pytest.fixture
def secured_client(monkeypatch):
    monkeypatch.setenv(
        "BLACKBOX_API_TOKEN",
        "local-test-token",
    )

    app = FastAPI()
    app.middleware("http")(require_api_token)

    @app.get("/api/v1/test")
    async def protected_endpoint():
        return {"status": "ok"}

    @app.get("/health")
    async def health():
        return {"status": "healthy"}

    return TestClient(app)


def test_missing_token_is_rejected(secured_client):
    response = secured_client.get("/api/v1/test")
    assert response.status_code == 401


def test_invalid_token_is_rejected(secured_client):
    response = secured_client.get(
        "/api/v1/test",
        headers={"Authorization": "Bearer incorrect"},
    )
    assert response.status_code == 401


def test_valid_token_is_accepted(secured_client):
    response = secured_client.get(
        "/api/v1/test",
        headers={
            "Authorization": "Bearer local-test-token",
        },
    )
    assert response.status_code == 200


def test_health_is_available(secured_client):
    response = secured_client.get("/health")
    assert response.status_code == 200


def test_local_mode_without_token(
    secured_client,
    monkeypatch,
):
    monkeypatch.delenv(
        "BLACKBOX_API_TOKEN",
        raising=False,
    )

    monkeypatch.setenv("BLACKBOX_LEGACY_LOCAL", "1")
    monkeypatch.setenv("BLACKBOX_ENV", "development")
    response = secured_client.get("/api/v1/test")
    assert response.status_code == 200
