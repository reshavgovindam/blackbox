export function asHex(value, bytes) {
  let hex;
  if (typeof value === "string") {
    hex = value.replace(/^0x/i, "");
  } else if (Array.isArray(value) || value instanceof Uint8Array) {
    const arr = Array.from(value);
    if (!arr.every((n) => Number.isInteger(n) && n >= 0 && n <= 255)) throw new Error("Invalid bytes");
    hex = Buffer.from(arr).toString("hex");
  } else {
    throw new Error("Unexpected byte representation");
  }
  if (!new RegExp("^[a-fA-F0-9]{" + bytes * 2 + "}$").test(hex)) throw new Error("Invalid byte length");
  return "0x" + hex.toLowerCase();
}

function field(record, snake, camel) {
  return record[snake] ?? record[camel];
}
function decimal(value) {
  if (!["string", "number", "bigint"].includes(typeof value) || !/^\d+$/.test(String(value))) throw new Error("Invalid integer");
  if (typeof value === "number" && !Number.isSafeInteger(value)) throw new Error("Unsafe integer");
  return BigInt(value).toString();
}
export function compareRecord(raw, expected, publisher) {
  if (raw === null) return { status: "not_found" };
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new Error("Unexpected chain record");
  const record = raw.some ?? raw.Some ?? raw;
  if (Object.keys(record).some((key) => key.toLowerCase() === "none")) return { status: "not_found" };
  const actual = {
    execution_id: asHex(field(record, "execution_id", "executionId"), 16),
    merkle_root: asHex(field(record, "merkle_root", "merkleRoot"), 32),
    chain_head: asHex(field(record, "chain_head", "chainHead"), 32),
    event_count: decimal(field(record, "event_count", "eventCount")),
    protocol_version: decimal(field(record, "protocol_version", "protocolVersion")),
    publisher: asHex(record.publisher, 32),
  };
  const intended = {
    execution_id: asHex(expected.execution_id, 16),
    merkle_root: asHex(expected.merkle_root, 32),
    chain_head: asHex(expected.chain_head, 32),
    event_count: decimal(expected.event_count),
    protocol_version: decimal(expected.protocol_version),
    publisher: asHex(publisher, 32),
  };
  const mismatches = Object.keys(intended).filter((key) => actual[key] !== intended[key]);
  return {
    status: mismatches.length ? "mismatch" : "match",
    commitment_id: decimal(field(record, "commitment_id", "commitmentId")),
    block_height: decimal(field(record, "block_height", "blockHeight")),
    mismatches,
  };
}
