import EvidenceValue from "@/components/blackbox/EvidenceValue";
import { eventCount, humanize, shortIdentifier } from "@/lib/blackbox/presentation";
import { requireWorkspace } from "@/lib/blackbox/identity";
import SiteHeader from "@/components/blackbox/SiteHeader";
import Link from "next/link";

import ExecutionOrbit from "@/components/blackbox/ExecutionOrbit";

import {
  listExecutions,
  getTimeline,
  getIntegrity,
} from "@/lib/blackbox/api";

export const dynamic = "force-dynamic";

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<{
    execution?: string;
  }>;
}) {
  await requireWorkspace();
  const params = await searchParams;

  const data = await loadHome(params.execution).catch(() => undefined);

  if (data === undefined) {
    return (
      <>
      <SiteHeader current="/" />
      <main className="empty-state">
        <h1>Connection interrupted.</h1>
        <p>
          BlackBox could not retrieve the execution data.
          Check that the FastAPI backend is running.
        </p>
        <Link href="/">Retry connection</Link>
      </main>
      </>
    );
  }

  if (!data) {
    return (
      <>
      <SiteHeader current="/" />
      <main className="empty-state">
        <h1>No evidence available.</h1>
        <p>No accessible execution was found in the selected workspace.</p>
        <Link href="/lab">Open laboratory</Link>
      </main>
      </>
    );
  }

  const { page, execution, timeline, integrity } = data;

  return (
    <>
      <SiteHeader current="/" />

      <main className="workspace">
        <section className="exhibition">
          <aside className="editorial">
            <p className="section-label">
              AI EXECUTION / EVIDENCE
            </p>

            <h1>
              Every<br />
              action<br />
              leaves<br />
              <em>a trace.</em>
            </h1>

            <p className="description">
              Examine what an AI agent did,
              what it was permitted to do,
              and the evidence it left behind.
            </p>

            <div className="active-run">
              <small>ACTIVE AGENT</small>
              <h3>{execution.agent_ids.join(", ")}</h3>
              <EvidenceValue value={execution.execution_id} label="execution ID" />
            </div>

            <div className="integrity-summary">
              <small>CRYPTOGRAPHIC INTEGRITY</small>
              <strong className={
                integrity?.status === "consistent"
                  ? "status success"
                  : "status"
              }>
                {humanize(integrity?.status ?? "unavailable")}
              </strong>

              {integrity && (
                <span>
                  {integrity.protected_events === integrity.total_events && integrity.total_events > 0
                    ? `All ${eventCount(integrity.total_events)} protected`
                    : `${integrity.protected_events} of ${eventCount(integrity.total_events)} protected`}
                </span>
              )}
            </div>

            <Link
              className="action-link"
              href="/archive"
            >
              Explore executions
            </Link>
          </aside>

          <ExecutionOrbit
            key={execution.execution_id}
            events={timeline.events}
          />
        </section>

        {timeline.has_more && (
          <p className="small-note">
            Showing the first {timeline.count} recorded events. More events exist in this execution.
          </p>
        )}

        <section className="trace-archive" id="archive">
          <div>
            <h2>Trace archive</h2>
            <p>
              {page.executions.length} recently loaded
              executions
            </p>
          </div>

          <div className="archive-records">
            {page.executions.map((item) => (
              <Link
                key={item.execution_id}
                href={
                  "/?execution=" + item.execution_id
                }
                prefetch={false}
                className={
                  "archive-record" +
                  (item.execution_id === execution.execution_id
                    ? " active"
                    : "")
                }
              >
                <strong>{item.agent_ids.join(", ")}</strong>

                <span className="trace-reference">Trace {shortIdentifier(item.execution_id)}</span>

                <span>
                  {eventCount(item.event_count)}
                  {item.blocked_count > 0 && ` · ${item.blocked_count} blocked`}
                  {item.failed_count > 0 && ` · ${item.failed_count} failed`}
                </span>
              </Link>
            ))}
          </div>

          {page.has_more && (
            <p className="small-note">
              <Link href="/archive">Browse the complete archive →</Link>
            </p>
          )}
        </section>
      </main>
    </>
  );

}

async function loadHome(executionId?: string) {
  const page = await listExecutions(20);

  const id = executionId ?? page.executions[0]?.execution_id;
  if (!id || !/^[0-9a-f-]{36}$/i.test(id)) return null;

  const timeline = await getTimeline(id, 1000).catch(() => null);
  if (!timeline || !timeline.events.length) return null;

  const execution = page.executions.find((item) => item.execution_id === id)
    ?? { execution_id: id, agent_ids: [...new Set(timeline.events.map((item) => item.agent_id))] };
  const integrity = await getIntegrity(id).catch(() => null);
  return { page, execution, timeline, integrity };
}
