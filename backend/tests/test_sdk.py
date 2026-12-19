import json

import httpx
import pytest
from blackbox_sdk import (
    BlackBox,
    BlackBoxAPIError,
    BlackBoxConnectionError,
)


@pytest.fixture
def sdk():
    requests = []

    def handler(request):
        data = json.loads(request.content)

        requests.append(data)

        return httpx.Response(
            201,
            json={"accepted": True},
        )

    client = BlackBox(agent_id="sdk-test-agent")
    client._client.close()

    client._client = httpx.Client(
        base_url="http://testserver",
        transport=httpx.MockTransport(handler),
    )

    try:
        yield client, requests
    finally:
        client.close()


def test_sdk_record(sdk):
    client, requests = sdk

    client.record(
        execution_id="test-execution",
        event_type="tool_request",
        action="read_document",
        status="pending",
    )

    assert requests[0]["agent_id"] == "sdk-test-agent"
    assert requests[0]["event_type"] == "tool_request"


def test_sdk_lifecycle(sdk):
    client, requests = sdk

    with client.execution("test_task") as run:
        run.record(
            event_type="tool_result",
            action="read_document",
            status="success",
        )

    assert [
        item["event_type"] for item in requests
    ] == [
        "execution_started",
        "tool_result",
        "execution_completed",
    ]

    assert len({
        item["execution_id"] for item in requests
    }) == 1


def test_sdk_failure_recording(sdk):
    client, requests = sdk

    with pytest.raises(ValueError), client.execution("failure_test"):
        raise ValueError("Application failure")

    assert requests[-1]["event_type"] == "execution_failed"

    assert requests[-1]["metadata"]["error_type"] == (
        "ValueError"
    )


def test_sdk_api_error():
    def handler(request):
        return httpx.Response(422, json={})

    with BlackBox(agent_id="test") as client:
        client._client.close()

        client._client = httpx.Client(
            base_url="http://testserver",
            transport=httpx.MockTransport(handler),
        )

        with pytest.raises(BlackBoxAPIError) as error:
            client.get_event("invalid")

        assert error.value.status_code == 422


def test_sdk_connection_error():
    def handler(request):
        raise httpx.ConnectError(
            "Connection unavailable",
            request=request,
        )

    with BlackBox(agent_id="test") as client:
        client._client.close()

        client._client = httpx.Client(
            base_url="http://testserver",
            transport=httpx.MockTransport(handler),
        )

        with pytest.raises(BlackBoxConnectionError):
            client.get_event("test")


def test_sdk_preserves_original_error():
    def handler(request):
        data = json.loads(request.content)

        if data["event_type"] == "execution_failed":
            return httpx.Response(503, json={})

        return httpx.Response(201, json={})

    with BlackBox(agent_id="test") as client:
        client._client.close()

        client._client = httpx.Client(
            base_url="http://testserver",
            transport=httpx.MockTransport(handler),
        )

        with (
            pytest.raises(ValueError) as error,
            client.execution("failure_test"),
        ):
            raise ValueError("Original error")

        assert str(error.value) == "Original error"
        assert error.value.__notes__
