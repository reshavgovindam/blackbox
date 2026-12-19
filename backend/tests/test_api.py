from uuid import uuid4

import pytest


def payload(execution_id=None, **overrides):
    data = {
        "execution_id": str(execution_id or uuid4()),
        "agent_id": "api-test-agent",
        "event_type": "tool_request",
        "action": "read_document",
        "status": "pending",
    }

    data.update(overrides)

    return data


async def test_root(api_client):
    response = await api_client.get("/")

    assert response.status_code == 200
    assert response.json()["project"] == "BlackBox"


async def test_health(api_client):
    response = await api_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


async def test_create_event(api_client):
    response = await api_client.post(
        "/api/v1/events",
        json=payload(),
    )

    assert response.status_code == 201
    assert response.json()["event_id"]
    assert response.json()["recorded_at"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"duration_ms": -1},
        {"status": "invalid"},
        {"event_id": str(uuid4())},
        {"agent_id": ""},
    ],
)
async def test_reject_invalid_event(api_client, overrides):
    response = await api_client.post(
        "/api/v1/events",
        json=payload(**overrides),
    )

    assert response.status_code == 422


async def test_get_event(api_client):
    created = await api_client.post(
        "/api/v1/events",
        json=payload(),
    )

    event_id = created.json()["event_id"]

    response = await api_client.get(
        f"/api/v1/events/{event_id}"
    )

    assert response.status_code == 200
    assert response.json() == created.json()


async def test_missing_event(api_client):
    response = await api_client.get(
        f"/api/v1/events/{uuid4()}"
    )

    assert response.status_code == 404


async def test_invalid_event_id(api_client):
    response = await api_client.get(
        "/api/v1/events/not-a-uuid"
    )

    assert response.status_code == 422


async def test_timeline_pagination(api_client):
    execution_id = uuid4()
    expected = []

    for index in range(5):
        response = await api_client.post(
            "/api/v1/events",
            json=payload(
                execution_id,
                action=f"action-{index}",
            ),
        )

        assert response.status_code == 201
        expected.append(response.json()["event_id"])

    actual = []
    cursor = 0
    page_sizes = []

    for _ in range(3):
        response = await api_client.get(
            f"/api/v1/executions/{execution_id}/timeline",
            params={
                "limit": 2,
                "after_sequence": cursor,
            },
        )

        assert response.status_code == 200

        page = response.json()
        page_sizes.append(page["count"])

        actual.extend(
            event["event_id"]
            for event in page["events"]
        )

        if not page["has_more"]:
            assert page["next_cursor"] is None
            break

        assert page["next_cursor"] > cursor
        cursor = page["next_cursor"]

    assert actual == expected
    assert page_sizes == [2, 2, 1]


async def test_execution_summary(api_client):
    execution_id = uuid4()

    for status in ["success", "blocked", "failed"]:
        response = await api_client.post(
            "/api/v1/events",
            json=payload(
                execution_id,
                status=status,
            ),
        )

        assert response.status_code == 201

    response = await api_client.get(
        "/api/v1/executions"
    )

    assert response.status_code == 200

    summary = response.json()["executions"][0]

    assert summary["event_count"] == 3
    assert summary["blocked_count"] == 1
    assert summary["failed_count"] == 1
    assert summary["agent_ids"] == ["api-test-agent"]


async def test_execution_pagination(api_client):
    expected = []

    for _ in range(3):
        execution_id = uuid4()
        expected.append(str(execution_id))

        response = await api_client.post(
            "/api/v1/events",
            json=payload(execution_id),
        )

        assert response.status_code == 201

    first = await api_client.get(
        "/api/v1/executions",
        params={"limit": 2},
    )

    assert first.status_code == 200
    page = first.json()

    assert page["has_more"] is True

    second = await api_client.get(
        "/api/v1/executions",
        params={
            "limit": 2,
            "before_sequence": page["next_cursor"],
        },
    )

    assert second.status_code == 200

    combined = (
        page["executions"]
        + second.json()["executions"]
    )

    assert [
        item["execution_id"] for item in combined
    ] == expected[::-1]


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 1001},
        {"after_sequence": -1},
    ],
)
async def test_invalid_pagination(api_client, params):
    response = await api_client.get(
        f"/api/v1/executions/{uuid4()}/timeline",
        params=params,
    )

    assert response.status_code == 422
