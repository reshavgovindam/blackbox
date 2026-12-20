import "server-only";
import { readCommitment } from "../../../scripts/vara-rpc.mjs";
import { z } from "zod";
import { getTimeline, getIntegrity } from "./api";
import type { IntegrityReport } from "./schemas";

export const registryProgram = "0x26fba303e6ca71a5467330ed1c94fa19137757e61036cb11393c3071fea60354";

function eligible(report: IntegrityReport) {
  return report.status === "consistent" && report.total_events > 0 &&
    report.total_events === report.protected_events && report.unprotected_events === 0 &&
    report.issues.length === 0 && report.chain_version === "blackbox-chain-v1" &&
    /^[a-f0-9]{64}$/i.test(report.merkle_root ?? "") &&
    /^[a-f0-9]{64}$/i.test(report.chain_head ?? "");
}

export async function prepareCommitment(report: IntegrityReport) {
  if (!eligible(report)) return null;
  const timeline = await getTimeline(report.execution_id, 1000);
  const last = timeline.events.at(-1);
  if (timeline.has_more ||
      timeline.events.length !== report.total_events ||
      !last || !["execution_completed", "execution_failed"].includes(last.event_type) ||
      last.status === "pending") return null;
  // Reject a snapshot that changed while the timeline was checked.
  const now = await getIntegrity(report.execution_id);
  if (!eligible(now) || now.total_events !== report.total_events ||
      now.merkle_root !== report.merkle_root || now.chain_head !== report.chain_head) return null;
  return {
    execution_id: "0x" + report.execution_id.replaceAll("-", "").toLowerCase(),
    merkle_root: "0x" + report.merkle_root!.toLowerCase(),
    chain_head: "0x" + report.chain_head!.toLowerCase(),
    event_count: report.total_events,
    protocol_version: 1,
  };
}

export type CommitmentInput = NonNullable<Awaited<ReturnType<typeof prepareCommitment>>>;
const responseSchema = z.object({
  status: z.enum(["match", "mismatch", "not_found"]),
  publisher: z.string().regex(/^0x[a-f0-9]{64}$/),
  program_id: z.literal(registryProgram),
  finalized_block: z.string().regex(/^0x[a-f0-9]{64}$/i),
  commitment_id: z.string().regex(/^\d+$/).optional(),
  block_height: z.string().regex(/^\d+$/).optional(),
  mismatches: z.array(z.string()).optional(),
});

export async function verifyOnVara(input: CommitmentInput, publisher?: string) {
  if (publisher && !/^0x[a-fA-F0-9]{64}$/.test(publisher)) throw new Error("Invalid public address");
  const value = responseSchema.parse(await readCommitment(input, publisher));
  if (value.status !== "not_found" && (!value.commitment_id || !value.block_height || !value.mismatches)) {
    throw new Error("Incomplete registry response");
  }
  if (value.status === "match" && value.mismatches?.length) throw new Error("Inconsistent registry response");
  return value;
}
