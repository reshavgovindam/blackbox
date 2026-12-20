import SiteHeader from "@/components/blackbox/SiteHeader";
import { getIntegrity, listExecutions } from "@/lib/blackbox/api";

export const dynamic = "force-dynamic";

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

      <code className="full-hash">{hash}</code>
    </>
  );
}

export default async function EvidencePage({
  searchParams,
}: {
  searchParams: Promise<{ execution?: string }>;
}) {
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
          <label htmlFor="execution-id">Execution ID</label>

          <input
            id="execution-id"
            name="execution"
            defaultValue={selected}
            list="known-executions"
            required
          />

          <datalist id="known-executions">
            {page?.executions.map((execution) => (
              <option
                key={execution.execution_id}
                value={execution.execution_id}
              >
                {execution.agent_ids.join(", ")}
              </option>
            ))}
          </datalist>

          <button className="experiment-submit">
            Verify evidence
          </button>
        </form>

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
                  {report.status}
                </h2>
              </div>

              <div>
                <small>PROTECTED EVENTS</small>
                <h2>{report.protected_events}/{report.total_events}</h2>
              </div>

              <div>
                <small>INTEGRITY ISSUES</small>
                <h2>{report.issues.length}</h2>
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
                      {issue.code}: {issue.message}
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
          </>
        ) : (
          <p role="alert">No integrity report available for this execution.</p>
        )}
      </main>
    </>
  );
}
