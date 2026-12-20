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
  const params = await searchParams;

  const data = await loadHome(params.execution).catch(() => undefined);

  if (data === undefined) {
    return (
      <main className="empty-state">
        <h1>Connection interrupted.</h1>
        <p>
          BlackBox could not retrieve the execution data.
          Check that the FastAPI backend is running.
        </p>
        <Link href="/">Retry connection</Link>
      </main>
    );
  }

  if (!data) {
    return (
      <main className="empty-state">
        <h1>BlackBox</h1>
        <p>No executions recorded yet.</p>
      </main>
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
              <code>{execution.execution_id}</code>
            </div>

            <div className="integrity-summary">
              <small>CRYPTOGRAPHIC INTEGRITY</small>
              <strong className={
                integrity?.status === "consistent"
                  ? "status success"
                  : "status"
              }>
                {integrity?.status ?? "unavailable"}
              </strong>

              {integrity && (
                <span>
                  {integrity.protected_events} /{" "}
                  {integrity.total_events} events protected
                </span>
              )}
            </div>

            <Link
              className="action-link"
              href="#archive"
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
            This visualization shows the first
            {timeline.count} loaded events.
            Additional timeline pagination is required.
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

                <code>{item.execution_id}</code>

                <span>
                  {item.event_count} events ·{" "}
                  {item.blocked_count} blocked ·{" "}
                  {item.failed_count} failed
                </span>
              </Link>
            ))}
          </div>

          {page.has_more && (
            <p className="small-note">
              More executions are available.
              Full archive pagination will be added
              on the Archive page.
            </p>
          )}
        </section>
      </main>
    </>
  );

}

async function loadHome(executionId?: string) {
  const page = await listExecutions(20);

  const execution =
    page.executions.find(
      (item) => item.execution_id === executionId,
    ) ?? page.executions[0];

  if (!execution) return null;

  const [timeline, integrity] = await Promise.all([
    getTimeline(execution.execution_id, 1000),
    getIntegrity(execution.execution_id).catch(() => null),
  ]);

  return { page, execution, timeline, integrity };
}
