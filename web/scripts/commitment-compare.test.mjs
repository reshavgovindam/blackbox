import test from "node:test";
import assert from "node:assert/strict";
import { asHex, compareRecord } from "./commitment-compare.mjs";
const publisher = "0x" + "11".repeat(32);
const expected = {
  execution_id: "0x" + "01".repeat(16), merkle_root: "0x" + "02".repeat(32),
  chain_head: "0x" + "03".repeat(32), event_count: 6, protocol_version: 1,
};
const record = { ...expected, publisher, commitment_id: "1", block_height: 42 };
test("missing commitment is not proof", () => assert.deepEqual(compareRecord(null, expected, publisher), {status: "not_found"}));
test("all contract fields match", () => assert.equal(compareRecord(record, expected, publisher).status, "match"));
test("tampered root is detected", () => assert.deepEqual(compareRecord({...record, merkle_root: "0x"+"ff".repeat(32)}, expected, publisher).mismatches, ["merkle_root"]));
test("different publisher is detected", () => assert.equal(compareRecord({...record, publisher: "0x"+"ff".repeat(32)}, expected, publisher).status, "mismatch"));
test("count changes detected", () => assert.equal(compareRecord({...record, event_count: 7}, expected, publisher).status, "mismatch"));
test("byte array is normalized", () => assert.equal(asHex([1,2], 2), "0x0102"));
test("malformed chain output fails closed", () => assert.throws(() => compareRecord({}, expected, publisher)));
test("camel-case returned fields supported", () => assert.equal(compareRecord({executionId: expected.execution_id, merkleRoot: expected.merkle_root, chainHead: expected.chain_head, eventCount: 6, protocolVersion: 1, publisher, commitmentId: 1, blockHeight: 42}, expected, publisher).status, "match"));
