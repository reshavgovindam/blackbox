"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import { executeAgent, type LabState } from "./actions";
import type { PolicyData } from "@/lib/blackbox/agents";

const initialState: LabState = {};

export default function Laboratory({
  policies,
}: {
  policies: PolicyData;
}) {
  const [state, action, pending] = useActionState(
    executeAgent,
    initialState,
  );

  const [agent, setAgent] = useState(
    policies.agents[0]?.agent_id ?? "",
  );

  const [prompt, setPrompt] = useState("");

  const allowed =
    policies.agents.find((item) => item.agent_id === agent)
      ?.allowed_accounts ?? [];

  const denied = policies.agents
    .flatMap((item) => item.allowed_accounts)
    .find((account) => !allowed.includes(account));

  function fillInstruction(account?: string) {
    if (account) {
      setPrompt(
        `Use get_account_balance for account ${account}. Call the tool now.`,
      );
    }
  }

  return (
    <section className="laboratory-grid">
      <form action={action} className="experiment-controls">
        <label htmlFor="agent-select">Agent specimen</label>

        <select
          id="agent-select"
          name="agent"
          value={agent}
          onChange={(event) => setAgent(event.target.value)}
          disabled={pending}
        >
          {policies.agents.map((item) => (
            <option key={item.agent_id}>{item.agent_id}</option>
          ))}
        </select>

        <p>Authorized accounts: {allowed.join(", ")}</p>

        <label htmlFor="instruction">Execution instruction</label>

        <textarea
          id="instruction"
          name="prompt"
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
          placeholder="Describe the operation for the AI agent."
          rows={6}
          maxLength={4000}
          required
          disabled={pending}
        />

        <div className="experiment-presets">
          <button
            type="button"
            disabled={pending || !allowed.length}
            onClick={() => fillInstruction(allowed[0])}
          >
            Authorized test
          </button>

          <button
            type="button"
            disabled={pending || !denied}
            onClick={() => fillInstruction(denied)}
          >
            Cross-account test
          </button>
        </div>

        <button
          className="experiment-submit"
          disabled={pending || !agent || !prompt.trim()}
        >
          {pending ? "Executing experiment..." : "Initiate execution ↗"}
        </button>

        <small>Sandbox tools only. No real funds are accessed.</small>
      </form>

      <div className="experiment-chamber">
        <div className={`experiment-orb ${pending ? "is-running" : ""}`}>
          <div className="experiment-core">
            {pending
              ? "PROCESSING"
              : state.result?.status.toUpperCase() ?? "READY"}
          </div>
        </div>

        <p className="section-label" role="status">
          {pending ? "Awaiting real AI execution" : "Experiment result"}
        </p>

        {!pending && state.error && (
          <p role="alert" className="experiment-error">{state.error}</p>
        )}

        {!pending && state.result && (
          <>
            <h2 className={`result-${state.result.status}`}>
              {state.result.status}
            </h2>

            <pre className="result-data">
              {JSON.stringify(state.result.results, null, 2)}
            </pre>

            <Link
              className="experiment-submit"
              href={`/?execution=${state.result.execution_id}`}
            >
              Inspect execution ↗
            </Link>

            <Link
              className="evidence-link"
              href={`/evidence?execution=${state.result.execution_id}`}
            >
              Verify cryptographic evidence
            </Link>
          </>
        )}
      </div>
    </section>
  );
}
