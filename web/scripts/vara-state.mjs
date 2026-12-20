import { GearApi } from "@gear-js/api";
import { SailsProgram } from "sails-js";
import { SailsIdlParser } from "sails-js/parser";
import { readFileSync } from "node:fs";

const PROGRAM_ID =
  "0xc59f99535e16ac3cacb0cff8c09e009ab869fd90530a7aa1fea90b27ea77b865";

const api = await GearApi.create({
  providerAddress: "wss://rpc.vara.network",
});

let state;

try {
  const network = String(await api.rpc.system.chain());
  const exists = await api.program.exists(PROGRAM_ID);

  if (!exists) {
    throw new Error("BlackBox program not found");
  }

  const parser = new SailsIdlParser();

  await parser.init();

  const idl = readFileSync(
    new URL("../src/lib/blackbox/blackbox.idl", import.meta.url),
    "utf8",
  );

  const program = new SailsProgram(parser.parse(idl));

  program.setApi(api);
  program.setProgramId(PROGRAM_ID);

  const queries = program.services.Blackbox.queries;

  const [owner, commitments, publishers] = await Promise.all([
    queries.Owner().call(),
    queries.TotalCommitments().call(),
    queries.TotalPublishers().call(),
  ]);

  state = {
    network,
    program_id: PROGRAM_ID,
    exists,
    owner: String(owner),
    total_commitments: String(commitments),
    total_publishers: String(publishers),
    checked_at: new Date().toISOString(),
  };

} finally {
  await api.disconnect();
}

console.log("BLACKBOX_STATE=" + JSON.stringify(state));
