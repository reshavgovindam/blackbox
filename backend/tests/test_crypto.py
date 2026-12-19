from dataclasses import replace
from uuid import uuid4

import pytest

from app.crypto.chain import (
    GENESIS_HASH,
    build_chain,
    verify_chain,
)
from app.crypto.hashing import (
    hash_event,
    sha256_hex,
    verify_event_hash,
)
from app.crypto.merkle import (
    EMPTY_ROOT,
    MerkleTree,
    verify_proof,
)
from app.schemas.events import EventRecord, EventStatus


def make_events(count=5):
    execution_id = uuid4()

    return [
        EventRecord(
            execution_id=execution_id,
            agent_id="crypto-test-agent",
            event_type="tool_result",
            action=f"process_document_{index}",
            status="success",
            metadata={"index": index},
        )
        for index in range(count)
    ]


def test_sha256_standard_vector():
    assert sha256_hex(b"abc") == (
        "ba7816bf8f01cfea414140de5dae2223"
        "b00361a396177a9cb410ff61f20015ad"
    )


def test_deterministic_event_hash():
    event = make_events(1)[0]

    assert hash_event(event) == hash_event(event)
    assert len(hash_event(event)) == 64


def test_metadata_order_independence():
    event = make_events(1)[0]

    first = event.model_copy(
        update={"metadata": {"a": 1, "b": 2}}
    )

    second = event.model_copy(
        update={"metadata": {"b": 2, "a": 1}}
    )

    assert hash_event(first) == hash_event(second)


def test_event_hash_tampering():
    event = make_events(1)[0]
    original_hash = hash_event(event)

    modified = event.model_copy(
        update={"status": EventStatus.FAILED}
    )

    assert verify_event_hash(event, original_hash)
    assert not verify_event_hash(modified, original_hash)


def test_malformed_hash_rejection():
    event = make_events(1)[0]

    assert not verify_event_hash(event, "invalid")


def test_valid_hash_chain():
    events = make_events()
    entries = build_chain(events)

    assert entries[0].previous_hash == GENESIS_HASH

    assert verify_chain(
        events, entries, entries[-1].chain_hash
    )


def test_chain_event_deletion():
    events = make_events()
    entries = build_chain(events)

    assert not verify_chain(
        events[:-1], entries, entries[-1].chain_hash
    )


def test_chain_reordering():
    events = make_events()
    entries = build_chain(events)

    assert not verify_chain(
        list(reversed(events)),
        entries,
        entries[-1].chain_hash,
    )


def test_recomputed_chain_rejection():
    events = make_events()
    original = build_chain(events)

    modified = list(events)

    modified[0] = modified[0].model_copy(
        update={"status": EventStatus.FAILED}
    )

    rebuilt = build_chain(modified)

    assert not verify_chain(
        modified,
        rebuilt,
        original[-1].chain_hash,
    )


def test_duplicate_event_rejection():
    event = make_events(1)[0]

    with pytest.raises(ValueError):
        build_chain([event, event])


def test_mixed_execution_rejection():
    first = make_events(1)[0]
    second = make_events(1)[0]

    with pytest.raises(ValueError):
        build_chain([first, second])


def test_empty_chain():
    assert build_chain([]) == []
    assert verify_chain([], [], GENESIS_HASH)


@pytest.mark.parametrize("count", [1, 2, 3, 5, 8, 17])
def test_merkle_inclusion_proofs(count):
    hashes = [
        hash_event(event)
        for event in make_events(count)
    ]

    tree = MerkleTree(hashes)

    for index, fingerprint in enumerate(hashes):
        proof = tree.generate_proof(index)

        assert verify_proof(
            fingerprint, proof, tree.root
        )


def test_merkle_modified_event():
    events = make_events()
    hashes = [hash_event(event) for event in events]

    tree = MerkleTree(hashes)
    proof = tree.generate_proof(0)

    modified = events[0].model_copy(
        update={"status": EventStatus.FAILED}
    )

    assert not verify_proof(
        hash_event(modified), proof, tree.root
    )


def test_merkle_wrong_root():
    hashes = [
        hash_event(event)
        for event in make_events()
    ]

    tree = MerkleTree(hashes)

    assert not verify_proof(
        hashes[0],
        tree.generate_proof(0),
        "f" * 64,
    )


def test_merkle_truncated_proof():
    hashes = [
        hash_event(event)
        for event in make_events()
    ]

    tree = MerkleTree(hashes)
    proof = tree.generate_proof(0)

    truncated = replace(
        proof, steps=proof.steps[:-1]
    )

    assert not verify_proof(
        hashes[0], truncated, tree.root
    )


def test_merkle_leaf_count_binding():
    hashes = [
        hash_event(event)
        for event in make_events(3)
    ]

    first = MerkleTree(hashes)
    second = MerkleTree(hashes + [hashes[-1]])

    assert first.root != second.root


def test_merkle_reordering():
    hashes = [
        hash_event(event)
        for event in make_events()
    ]

    assert (
        MerkleTree(hashes).root
        != MerkleTree(list(reversed(hashes))).root
    )


def test_empty_merkle_tree():
    tree = MerkleTree([])

    assert tree.root == EMPTY_ROOT
