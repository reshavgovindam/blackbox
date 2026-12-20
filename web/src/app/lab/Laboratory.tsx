"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import { executeAgent, type LabState } from "./actions";
import type { PolicyData } from "@/lib/blackbox/agents";
import { humanize } from "@/lib/blackbox/presentation";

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

        <small>Sandbox tools only. No real funds are accessed. Use synthetic data only; instructions may be sent to a hosted model provider.</small>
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
              {humanize(state.result.status)}
            </h2>

            <div className="result-readable">
              {state.result.results.map((item, index) => {
                const result = typeof item.result === "object" && item.result !== null
                  ? item.result as Record<string, unknown> : {};
                return (
                  <article key={index}>
                    <h3>{typeof item.tool === "string" ? humanize(item.tool) : "Tool result"}</h3>
                    <p className={item.status === "success" ? "result-success" : "result-blocked"}>
                      {typeof item.status === "string" ? humanize(item.status) : "Unavailable"}
                    </p>
                    {typeof item.reason === "string" && <p>{item.reason}</p>}
                    {typeof result.balance === "string" && typeof result.currency === "string" && (
                      <>
                        <p className="result-balance">{result.currency} {result.balance}</p>
                        {typeof result.account_id === "string" && <p>Sandbox account {result.account_id}</p>}
                      </>
                    )}
                  </article>
                );
              })}
            </div>
            <details className="result-disclosure">
              <summary>View raw tool response</summary>
              <pre className="result-data">{JSON.stringify(state.result.results, null, 2)}</pre>
            </details>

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
