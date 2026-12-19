from uuid import uuid4

from sqlalchemy import update

from app.models.event import ExecutionEvent


async def create_event(api_client):
    execution_id = str(uuid4())

    response = await api_client.post(
        "/api/v1/events",
        json={
            "execution_id": execution_id,
            "agent_id": "verification-api-agent",
            "event_type": "policy_evaluation",
            "action": "evaluate_payment",
            "status": "blocked",
            "metadata": {"amount": 500},
        },
    )

    assert response.status_code == 201

    return execution_id, response.json()["event_id"]


async def test_integrity_endpoint(api_client):
    execution_id, _ = await create_event(api_client)

    response = await api_client.get(
        f"/api/v1/executions/{execution_id}/integrity"
    )

    assert response.status_code == 200

    report = response.json()

    assert report["status"] == "consistent"
    assert report["total_events"] == 1
    assert report["protected_events"] == 1
    assert report["unprotected_events"] == 0
    assert len(report["chain_head"]) == 64
    assert len(report["merkle_root"]) == 64
    assert report["issues"] == []


async def test_tampered_execution_endpoint(
    api_client,
    session_factory,
):
    execution_id, event_id = await create_event(
        api_client
    )

    async with session_factory() as session:
        await session.execute(
            update(ExecutionEvent)
            .where(ExecutionEvent.event_id == event_id)
            .values(status="success")
        )

        await session.commit()

    response = await api_client.get(
        f"/api/v1/executions/{execution_id}/integrity"
    )

    assert response.status_code == 200

    report = response.json()

    assert report["status"] == "inconsistent"
    assert report["merkle_root"] is None
    assert report["chain_head"] is None

    assert any(
        issue["code"] == "event_hash_mismatch"
        for issue in report["issues"]
    )


async def test_unknown_execution_endpoint(api_client):
    response = await api_client.get(
        f"/api/v1/executions/{uuid4()}/integrity"
    )

    assert response.status_code == 404


async def test_invalid_execution_id(api_client):
    response = await api_client.get(
        "/api/v1/executions/invalid-uuid/integrity"
    )

    assert response.status_code == 422
