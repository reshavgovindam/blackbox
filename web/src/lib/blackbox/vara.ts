import "server-only";

import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { join } from "node:path";
import { z } from "zod";

const execute = promisify(execFile);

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
  const { stdout } = await execute(
    process.execPath,
    [join(process.cwd(), "scripts", "vara-state.mjs")],
    {
      timeout: 45000,
      maxBuffer: 128 * 1024,
    },
  );

  const line = stdout
    .split(/\r?\n/)
    .find((value) => value.startsWith("BLACKBOX_STATE="));

  if (!line) {
    throw new Error("Blockchain response unavailable");
  }

  return stateSchema.parse(
    JSON.parse(line.slice("BLACKBOX_STATE=".length)),
  );
}
