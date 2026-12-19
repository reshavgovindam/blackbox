import hmac
from collections.abc import Sequence
from dataclasses import dataclass

from app.crypto.hashing import (
    is_valid_hash,
    sha256_hex,
)

MERKLE_VERSION = "blackbox-merkle-v1"

LEAF_DOMAIN = b"blackbox:merkle:leaf:v1\x00"
NODE_DOMAIN = b"blackbox:merkle:node:v1\x00"
ROOT_DOMAIN = b"blackbox:merkle:root:v1\x00"

EMPTY_ROOT = sha256_hex(
    ROOT_DOMAIN + (0).to_bytes(8, "big")
)


@dataclass(frozen=True, slots=True)
class ProofStep:
    sibling_hash: str
    sibling_on_left: bool


@dataclass(frozen=True, slots=True)
class MerkleProof:
    leaf_index: int
    leaf_count: int
    steps: tuple[ProofStep, ...]


def hash_leaf(event_hash: str) -> str:
    if not is_valid_hash(event_hash):
        raise ValueError("Invalid event hash")

    return sha256_hex(
        LEAF_DOMAIN + bytes.fromhex(event_hash)
    )


def hash_node(
    left_hash: str,
    right_hash: str,
) -> str:
    if not is_valid_hash(left_hash):
        raise ValueError("Invalid left hash")

    if not is_valid_hash(right_hash):
        raise ValueError("Invalid right hash")

    return sha256_hex(
        NODE_DOMAIN
        + bytes.fromhex(left_hash)
        + bytes.fromhex(right_hash)
    )


def commit_root(
    tree_root: str,
    leaf_count: int,
) -> str:
    if not is_valid_hash(tree_root):
        raise ValueError("Invalid tree root")

    if not 1 <= leaf_count < 2**64:
        raise ValueError("Invalid leaf count")

    return sha256_hex(
        ROOT_DOMAIN
        + leaf_count.to_bytes(8, "big")
        + bytes.fromhex(tree_root)
    )


class MerkleTree:
    def __init__(
        self,
        event_hashes: Sequence[str],
    ):
        self.leaf_count = len(event_hashes)

        self._levels: list[list[str]] = []

        if not event_hashes:
            self.root = EMPTY_ROOT
            return

        current = [
            hash_leaf(value)
            for value in event_hashes
        ]

        self._levels.append(current)

        while len(current) > 1:
            next_level = []

            for index in range(0, len(current), 2):
                left = current[index]

                right = (
                    current[index + 1]
                    if index + 1 < len(current)
                    else left
                )

                next_level.append(
                    hash_node(left, right)
                )

            self._levels.append(next_level)

            current = next_level

        self.root = commit_root(
            current[0],
            self.leaf_count,
        )

    def generate_proof(
        self,
        leaf_index: int,
    ) -> MerkleProof:
        if not 0 <= leaf_index < self.leaf_count:
            raise ValueError("Invalid leaf index")

        index = leaf_index
        steps: list[ProofStep] = []

        for level in self._levels[:-1]:
            sibling_index = index ^ 1

            if sibling_index >= len(level):
                sibling_index = index

            steps.append(
                ProofStep(
                    sibling_hash=level[sibling_index],
                    sibling_on_left=index % 2 == 1,
                )
            )

            index //= 2

        return MerkleProof(
            leaf_index=leaf_index,
            leaf_count=self.leaf_count,
            steps=tuple(steps),
        )


def verify_proof(
    event_hash: str,
    proof: MerkleProof,
    expected_root: str,
) -> bool:
    if not is_valid_hash(event_hash):
        return False

    if not is_valid_hash(expected_root):
        return False

    if not 1 <= proof.leaf_count < 2**64:
        return False

    if not 0 <= proof.leaf_index < proof.leaf_count:
        return False

    current = hash_leaf(event_hash)

    index = proof.leaf_index
    width = proof.leaf_count

    for step in proof.steps:
        if width <= 1:
            return False

        if not is_valid_hash(step.sibling_hash):
            return False

        expected_left = index % 2 == 1

        if step.sibling_on_left != expected_left:
            return False

        if index ^ 1 >= width and step.sibling_hash != current:
            return False

        if step.sibling_on_left:
            current = hash_node(
                step.sibling_hash,
                current,
            )
        else:
            current = hash_node(
                current,
                step.sibling_hash,
            )

        index //= 2
        width = (width + 1) // 2

    if width != 1:
        return False

    actual_root = commit_root(
        current,
        proof.leaf_count,
    )

    return hmac.compare_digest(
        actual_root,
        expected_root,
    )
