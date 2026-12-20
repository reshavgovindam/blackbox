import "server-only";

import { readRegistryState } from "../../../scripts/vara-rpc.mjs";
import { z } from "zod";

const stateSchema = z.object({
  network: z.string(),
  program_id: z.string(),
  exists: z.boolean(),
  owner: z.string(),
  total_commitments: z.string().regex(/^\d+$/),
  total_publishers: z.string().regex(/^\d+$/),
  checked_at: z.string(),
});

export async function getVaraState() {
  return stateSchema.parse(await readRegistryState());
}
