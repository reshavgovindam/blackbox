"use server";

import { z } from "zod";
import { requireWorkspace } from "@/lib/blackbox/identity";
import { runAgent, type RunResult } from "@/lib/blackbox/agents";

export type LabState = {
  result?: RunResult;
  error?: string;
};

const inputSchema = z.object({
  agent: z.string().min(1).max(128),
  prompt: z.string().trim().min(1).max(4000),
});

export async function executeAgent(
  _previous: LabState,
  formData: FormData,
): Promise<LabState> {
  const { workspace } = await requireWorkspace();
  if (workspace.role === "viewer") return { error: "Your role cannot initiate executions." };

  const input = inputSchema.safeParse({
    agent: formData.get("agent"),
    prompt: formData.get("prompt"),
  });

  if (!input.success) {
    return { error: "Enter a valid agent and instruction." };
  }

  try {
    const result = await runAgent(
      input.data.agent,
      input.data.prompt,
    );

    return { result };

  } catch {
    return {
      error:
        "Execution unavailable. Check the API and configured model service before retrying.",
    };
  }
}
