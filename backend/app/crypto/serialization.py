import json
import math
from datetime import UTC
from typing import Any

from app.schemas.events import EventRecord

SERIALIZATION_VERSION = "blackbox-json-v1"


def validate_json_value(value: Any) -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Non-finite numbers are not supported")
        return

    if isinstance(value, list):
        for item in value:
            validate_json_value(item)
        return

    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("JSON object keys must be strings")

            validate_json_value(item)
        return

    raise TypeError(
        f"Unsupported JSON value: {type(value).__name__}"
    )


def canonical_json(value: Any) -> bytes:
    validate_json_value(value)

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def serialize_event(event: EventRecord) -> bytes:
    if event.recorded_at.utcoffset() is None:
        raise ValueError("Event timestamp must be timezone-aware")

    validate_json_value(event.metadata)

    payload = event.model_dump(mode="json")

    payload["recorded_at"] = (
        event.recorded_at
        .astimezone(UTC)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )

    envelope = {
        "serialization_version": SERIALIZATION_VERSION,
        "event": payload,
    }

    return canonical_json(envelope)
