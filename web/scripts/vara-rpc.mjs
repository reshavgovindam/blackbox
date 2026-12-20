import { GearApi } from "@gear-js/api";
import { SailsProgram } from "sails-js";
import { SailsIdlParser } from "sails-js/parser";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { asHex, compareRecord } from "./commitment-compare.mjs";

export const PROGRAM_ID = "0x26fba303e6ca71a5467330ed1c94fa19137757e61036cb11393c3071fea60354";

async function withRegistry(operation) {
  const api = await GearApi.create({ providerAddress: "wss://rpc.vara.network" });
  try {
    const network = String(await api.rpc.system.chain());
    if (network !== "Vara Network" || !await api.program.exists(PROGRAM_ID)) {
      throw new Error("Expected Vara registry unavailable");
    }
    const parser = new SailsIdlParser();
    await parser.init();
    const idl = readFileSync(join(process.cwd(), "src/lib/blackbox/blackbox.idl"), "utf8");
    const program = new SailsProgram(parser.parse(idl));
    program.setApi(api);
    program.setProgramId(PROGRAM_ID);
    return await operation(api, program.services.Blackbox.queries, network);
  } finally {
    await api.disconnect();
  }
}
export async function readRegistryState() {
  return withRegistry(async (api, queries, network) => {
    const block = (await api.rpc.chain.getFinalizedHead()).toHex();
    const [owner, commitments, publishers] = await Promise.all([
      queries.Owner().atBlock(block).call(),
      queries.TotalCommitments().atBlock(block).call(),
      queries.TotalPublishers().atBlock(block).call(),
    ]);
    return {
      network, program_id: PROGRAM_ID, exists: true, owner: String(owner),
      total_commitments: String(commitments), total_publishers: String(publishers),
      checked_at: new Date().toISOString(),
    };
  });
}
export async function readCommitment(input, requestedPublisher) {
  const execution = asHex(input.execution_id, 16);
  asHex(input.merkle_root, 32);
  asHex(input.chain_head, 32);
  if (!Number.isSafeInteger(input.event_count) || input.event_count < 1 || input.protocol_version !== 1) {
    throw new Error("Invalid commitment");
  }
  return withRegistry(async (api, queries) => {
    const block = (await api.rpc.chain.getFinalizedHead()).toHex();
    const publisher = requestedPublisher
      ? asHex(requestedPublisher, 32)
      : asHex(String(await queries.Owner().atBlock(block).call()), 32);
    const raw = await queries.GetByExecution(
      publisher, Array.from(Buffer.from(execution.slice(2), "hex")),
    ).atBlock(block).call();
    return { ...compareRecord(raw, input, publisher), publisher, program_id: PROGRAM_ID, finalized_block: block };
  });
}
