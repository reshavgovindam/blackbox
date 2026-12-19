import hmac
from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from app.crypto.hashing import (
    hash_event,
    is_valid_hash,
    sha256_hex,
)
from app.schemas.events import EventRecord

CHAIN_VERSION = "blackbox-chain-v1"

CHAIN_DOMAIN = b"blackbox:chain:v1\x00"

GENESIS_HASH = "0" * 64


@dataclass(frozen=True, slots=True)
class ChainEntry:
    position: int
    event_id: UUID
    event_hash: str
    previous_hash: str
    chain_hash: str


def compute_chain_hash(
    position: int,
    event_hash: str,
    previous_hash: str,
) -> str:
    if not 1 <= position < 2**64:
        raise ValueError("Invalid chain position")

    if not is_valid_hash(event_hash):
        raise ValueError("Invalid event hash")

    if not is_valid_hash(previous_hash):
        raise ValueError("Invalid previous hash")

    payload = (
        CHAIN_DOMAIN
        + position.to_bytes(8, "big")
        + bytes.fromhex(previous_hash)
        + bytes.fromhex(event_hash)
    )

    return sha256_hex(payload)


def build_chain(
    events: Sequence[EventRecord],
) -> list[ChainEntry]:
    entries: list[ChainEntry] = []

    previous_hash = GENESIS_HASH

    if not events:
        return entries

    execution_id = events[0].execution_id
    seen_ids: set[UUID] = set()

    for position, event in enumerate(events, start=1):
        if event.execution_id != execution_id:
            raise ValueError("Mixed execution IDs")

        if event.event_id in seen_ids:
            raise ValueError("Duplicate event ID")

        seen_ids.add(event.event_id)

        event_hash = hash_event(event)

        chain_hash = compute_chain_hash(
            position,
            event_hash,
            previous_hash,
        )

        entries.append(
            ChainEntry(
                position=position,
                event_id=event.event_id,
                event_hash=event_hash,
                previous_hash=previous_hash,
                chain_hash=chain_hash,
            )
        )

        previous_hash = chain_hash

    return entries


def verify_chain(
    events: Sequence[EventRecord],
    entries: Sequence[ChainEntry],
    expected_head: str,
) -> bool:
    if not is_valid_hash(expected_head):
        return False

    if len(events) != len(entries):
        return False

    try:
        rebuilt = build_chain(events)
    except ValueError:
        return False

    if rebuilt != list(entries):
        return False

    actual_head = (
        rebuilt[-1].chain_hash
        if rebuilt
        else GENESIS_HASH
    )

    return hmac.compare_digest(
        actual_head,
        expected_head,
    )
