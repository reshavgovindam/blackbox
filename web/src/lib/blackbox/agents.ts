import "server-only";
import { authenticatedFetch } from "./transport";
import { z } from "zod";

const base = (
  process.env.BLACKBOX_API_URL ??
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const policySchema = z.object({
  policy_version: z.string(),
  authorized_tool: z.string(),
  environment: z.string(),
  agents: z.array(z.object({
    agent_id: z.string(),
    allowed_accounts: z.array(z.string()),
  })),
});

const resultSchema = z.object({
  execution_id: z.string().uuid(),
  agent_id: z.string(),
  status: z.enum(["success", "blocked", "failed"]),
  results: z.array(z.record(z.string(), z.unknown())),
});

export type PolicyData = z.infer<typeof policySchema>;
export type RunResult = z.infer<typeof resultSchema>;

export async function getPolicies() {
  const response = await authenticatedFetch(`${base}/api/v1/agents/policies`, {
    cache: "no-store",
    signal: AbortSignal.timeout(15000),
  });

  if (!response.ok) {
    throw new Error("Policy service unavailable");
  }

  return policySchema.parse(await response.json());
}

export async function runAgent(agentId: string, prompt: string) {
  const response = await authenticatedFetch(`${base}/api/v1/agents/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    signal: AbortSignal.timeout(180000),
    body: JSON.stringify({ agent_id: agentId, prompt }),
  });

  if (!response.ok) {
    throw new Error("Execution request failed");
  }

  return resultSchema.parse(await response.json());
}
