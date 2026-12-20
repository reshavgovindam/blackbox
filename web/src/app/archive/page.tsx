import SiteHeader from "@/components/blackbox/SiteHeader";
import Link from "next/link";

import { listExecutions } from "@/lib/blackbox/api";

export const dynamic = "force-dynamic";

export default async function Archive({
  searchParams,
}: {
  searchParams: Promise<{
    before?: string;
    q?: string;
  }>;
}) {
  const params = await searchParams;

  const cursor = Number(params.before);

  const before =
    Number.isSafeInteger(cursor) && cursor > 0
      ? cursor
      : undefined;

  const query =
    typeof params.q === "string"
      ? params.q.trim().slice(0, 128)
      : "";

  const page = await listExecutions(20, before)
    .catch(() => null);

  const records = page?.executions.filter((item) =>
    [
      item.execution_id,
      ...item.agent_ids,
    ].some((value) =>
      value.toLowerCase().includes(query.toLowerCase()),
    ),
  ) ?? [];

  const nextQuery = new URLSearchParams();

  if (page?.next_cursor != null) {
    nextQuery.set("before", String(page.next_cursor));
  }

  if (query) nextQuery.set("q", query);

  return (
    <>
      <SiteHeader current="/archive" />

      <main className="forensic-archive">

        <section className="catalogue-intro">

          <div>
            <p className="section-label">
              EXECUTION RECORDS
            </p>

            <h1>
              The trace<br />
              <em>archive.</em>
            </h1>
          </div>

          <div className="catalogue-description">
            <p>
              Examine the history of recorded agent
              executions, policy decisions and tool activity.
            </p>

            <span className="catalogue-count">
              {page?.count ?? "—"}
            </span>

            <small>Executions on this page</small>
          </div>

        </section>

        <form className="catalogue-search" action="/archive">
          <label htmlFor="archive-search">
            Search loaded records
          </label>

          {before && (
            <input type="hidden" name="before" value={before} />
          )}

          <input
            id="archive-search"
            name="q"
            defaultValue={query}
            placeholder="Agent name or execution ID"
            maxLength={128}
          />

          <button type="submit">Search</button>

          {query && (
            <Link href={before ? `/archive?before=${before}` : "/archive"}>
              Clear
            </Link>
          )}
        </form>

        {!page && (
          <p role="alert">
            Unable to load executions. Check the backend connection.
          </p>
        )}

        {page && records.length === 0 && (
          <p>No matching executions on this page.</p>
        )}

        <div className="catalogue-records">
          {records.map((item) => {
            const other = Math.max(
              0,
              item.event_count -
              item.blocked_count -
              item.failed_count,
            );

            return (
              <Link
                key={item.execution_id}
                href={`/?execution=${item.execution_id}`}
                prefetch={false}
                className="catalogue-record"
              >

                <div className="record-identity">
                  <span className="section-label">
                    {item.execution_id.slice(0, 8)}
                  </span>

                  <h2>{item.agent_ids.join(", ")}</h2>

                  <code>{item.execution_id}</code>
                </div>

                <div className="record-imprint">
                  <div
                    className="imprint-band"
                    aria-hidden="true"
                  >
                    {other > 0 && (
                      <span
                        className="imprint-other"
                        style={{ flexGrow: other }}
                      />
                    )}

                    {item.blocked_count > 0 && (
                      <span
                        className="imprint-blocked"
                        style={{ flexGrow: item.blocked_count }}
                      />
                    )}

                    {item.failed_count > 0 && (
                      <span
                        className="imprint-failed"
                        style={{ flexGrow: item.failed_count }}
                      />
                    )}
                  </div>

                  <div className="imprint-labels">
                    <span>{item.event_count} events</span>
                    <span>{item.blocked_count} blocked</span>
                    <span>{item.failed_count} failed</span>
                  </div>
                </div>

                <div className="record-time">
                  <small>LAST RECORDED</small>

                  <time dateTime={item.last_recorded_at}>
                    {new Date(item.last_recorded_at)
                      .toISOString()
                      .slice(0, 19)
                      .replace("T", " ")} UTC
                  </time>
                </div>

                <span className="record-open">
                  Inspect ↗
                </span>

              </Link>
            );
          })}
        </div>

        {page && (
          <footer className="catalogue-pagination">
            <Link href={query
              ? "/archive?q=" + encodeURIComponent(query)
              : "/archive"
            }>
              ← Newest records
            </Link>

            <span>
              {records.length} of {page.count} loaded records
            </span>

            {page.has_more && page.next_cursor != null ? (
              <Link href={`/archive?${nextQuery.toString()}`}>
                Older records →
              </Link>
            ) : (
              <span>No older records</span>
            )}
          </footer>
        )}

      </main>
    </>
  );
}
