from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, Self
from uuid import uuid4

import httpx

from blackbox_sdk.exceptions import (
    BlackBoxAPIError,
    BlackBoxConnectionError,
)


class BlackBox:
    def __init__(
        self,
        agent_id: str,
        base_url: str = "http://127.0.0.1:8000",
        timeout: float = 10.0,
        api_key: str | None = None,
    ):
        self.agent_id = agent_id

        headers = {}

        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout,
            headers=headers,
        )

    def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        try:
            response = self._client.request(
                method,
                path,
                **kwargs,
            )
            response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            raise BlackBoxAPIError(
                exc.response.status_code
            ) from exc

        except httpx.RequestError as exc:
            raise BlackBoxConnectionError(
                "Unable to reach BlackBox API"
            ) from exc

        return response.json()

    def record(
        self,
        execution_id: str,
        event_type: str,
        action: str,
        status: str,
        metadata: dict[str, Any] | None = None,
        model_name: str | None = None,
        duration_ms: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/events",
            json={
                "execution_id": execution_id,
                "agent_id": self.agent_id,
                "event_type": event_type,
                "action": action,
                "status": status,
                "metadata": metadata or {},
                "model_name": model_name,
                "duration_ms": duration_ms,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
        )

    def get_event(
        self,
        event_id: str,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/events/{event_id}",
        )

    def get_timeline(
        self,
        execution_id: str,
        limit: int = 100,
        after_sequence: int = 0,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/executions/{execution_id}/timeline",
            params={
                "limit": limit,
                "after_sequence": after_sequence,
            },
        )

    @contextmanager
    def execution(
        self,
        action: str,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator["Execution"]:
        run = Execution(
            client=self,
            execution_id=str(uuid4()),
        )

        run.record(
            event_type="execution_started",
            action=action,
            status="success",
            metadata=metadata,
        )

        try:
            yield run

        except BaseException as exc:
            try:
                run.record(
                    event_type="execution_failed",
                    action=action,
                    status="failed",
                    metadata={
                        "error_type": type(exc).__name__,
                    },
                )
            except Exception as recording_error:  # noqa: BLE001
                exc.add_note(
                    "BlackBox failure event could not be recorded: "
                    + type(recording_error).__name__
                )

            raise

        else:
            run.record(
                event_type="execution_completed",
                action=action,
                status="success",
            )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()


class Execution:
    def __init__(
        self,
        client: BlackBox,
        execution_id: str,
    ):
        self.client = client
        self.execution_id = execution_id

    def record(
        self,
        event_type: str,
        action: str,
        status: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return self.client.record(
            execution_id=self.execution_id,
            event_type=event_type,
            action=action,
            status=status,
            **kwargs,
        )
