import CommitmentPanel from "@/components/blackbox/CommitmentPanel";
import EvidenceValue from "@/components/blackbox/EvidenceValue";
import { eventCount, humanize, shortIdentifier } from "@/lib/blackbox/presentation";
import { requireWorkspace } from "@/lib/blackbox/identity";
import SiteHeader from "@/components/blackbox/SiteHeader";
import { getIntegrity, listExecutions } from "@/lib/blackbox/api";

export const dynamic = "force-dynamic";
export const maxDuration = 90;

function Fingerprint({
  hash,
}: {
  hash?: string | null;
}) {
  if (!hash || !/^[a-f0-9]{64}$/i.test(hash)) {
    return <p>No fingerprint available.</p>;
  }

  const bits = hash.split("").flatMap((digit) =>
    parseInt(digit, 16).toString(2).padStart(4, "0").split("")
  );

  return (
    <>
      <div className="hash-fingerprint" aria-hidden="true">
        {bits.map((bit, index) => (
          <span
            key={index}
            className={bit === "1" ? "bit-on" : "bit-off"}
          />
        ))}
      </div>

      <EvidenceValue key={hash} value={hash} label="full hash" />
    </>
  );
}

export default async function EvidencePage({
  searchParams,
}: {
  searchParams: Promise<{ execution?: string; anchor?: string; publisher?: string }>;
}) {
  await requireWorkspace();
  const params = await searchParams;

  const page = await listExecutions(20).catch(() => null);

  const selected =
    typeof params.execution === "string"
      ? params.execution
      : page?.executions[0]?.execution_id;

  const report = selected
    ? await getIntegrity(selected).catch(() => null)
    : null;

  return (
    <>
      <SiteHeader current="/evidence" />

      <main className="specimen-page">
        <p className="section-label">CRYPTOGRAPHIC EVIDENCE</p>

        <h1 className="specimen-title">The shape of <em>proof.</em></h1>

        <form className="evidence-search" action="/evidence">
          <label htmlFor="execution-id">Select trace</label>

          <select id="execution-id" name="execution" defaultValue={selected ?? ""} required>
            <option value="" disabled>Choose an execution</option>
            {selected && !page?.executions.some((item) => item.execution_id === selected) && (
              <option value={selected}>Selected trace · {shortIdentifier(selected)}</option>
            )}
            {page?.executions.map((execution) => (
              <option key={execution.execution_id} value={execution.execution_id}>
                {execution.agent_ids.join(", ")} · {shortIdentifier(execution.execution_id)}
              </option>
            ))}
          </select>

          <button className="experiment-submit">
            Verify evidence
          </button>
        </form>

        <details className="lookup-disclosure">
          <summary>Find by full execution ID</summary>
          <form className="evidence-search" action="/evidence">
            <label htmlFor="exact-execution">Exact ID</label>
            <input id="exact-execution" name="execution" maxLength={36} required />
            <button className="experiment-submit">Find evidence</button>
          </form>
        </details>

        {report ? (
          <>
            <section className="verification-strip">
              <div>
                <small>INTEGRITY STATUS</small>
                <h2 className={
                  report.status === "consistent"
                    ? "result-success"
                    : "result-blocked"
                }>
                  {humanize(report.status)}
                </h2>
              </div>

              <div>
                <small>PROTECTED EVENTS</small>
                <h2>{report.protected_events === report.total_events && report.total_events > 0
                  ? "All protected" : `${report.protected_events} of ${report.total_events}`}</h2>
                <p className="verification-caption">{eventCount(report.total_events)} recorded</p>
              </div>

              <div>
                <small>INTEGRITY ISSUES</small>
                <h2>{report.issues.length ? `${report.issues.length} found` : "None found"}</h2>
              </div>
            </section>

            <section className="fingerprint-grid">
              <article>
                <h2>Merkle root</h2>
                <Fingerprint hash={report.merkle_root} />
              </article>

              <article>
                <h2>Chain head</h2>
                <Fingerprint hash={report.chain_head} />
              </article>
            </section>

            <section className="evidence-issues">
              <h2>Integrity findings</h2>

              {report.issues.length ? (
                <ul>
                  {report.issues.map((issue, index) => (
                    <li key={index}>
                      <details><summary>{humanize(issue.code)}</summary><p>{issue.message}</p></details>
                    </li>
                  ))}
                </ul>
              ) : (
                <p>No integrity issues reported by the backend.</p>
              )}

              <p>
                Local consistency does not establish that this execution
                has been independently anchored on Vara.
              </p>
            </section>
            <CommitmentPanel report={report} check={params.anchor === "1"}
              publisher={typeof params.publisher === "string" ? params.publisher : ""} />
          </>
        ) : (
          <p role="alert">No integrity report available for this execution.</p>
        )}
      </main>
    </>
  );
}
