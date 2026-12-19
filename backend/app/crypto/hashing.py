import hashlib
import hmac

from app.crypto.serialization import serialize_event
from app.schemas.events import EventRecord

HASH_ALGORITHM = "sha256"

EVENT_HASH_DOMAIN = b"blackbox:event:v1\x00"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_event(event: EventRecord) -> str:
    serialized = serialize_event(event)

    return sha256_hex(
        EVENT_HASH_DOMAIN + serialized
    )


def is_valid_hash(value: str) -> bool:
    return (
        len(value) == 64
        and all(
            character in "0123456789abcdef"
            for character in value
        )
    )


def verify_event_hash(
    event: EventRecord,
    expected_hash: str,
) -> bool:
    if not is_valid_hash(expected_hash):
        return False

    actual_hash = hash_event(event)

    return hmac.compare_digest(
        actual_hash,
        expected_hash,
    )
