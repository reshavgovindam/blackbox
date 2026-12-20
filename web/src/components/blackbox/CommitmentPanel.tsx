import EvidenceValue from "./EvidenceValue";
import { prepareCommitment, registryProgram, verifyOnVara } from "@/lib/blackbox/commitment";
import type { IntegrityReport } from "@/lib/blackbox/schemas";

export default async function CommitmentPanel({
  report, check, publisher,
}: {
  report: IntegrityReport;
  check: boolean;
  publisher: string;
}) {
  const input = await prepareCommitment(report).catch(() => null);
  const validPublisher = !publisher || /^0x[a-fA-F0-9]{64}$/.test(publisher);
  const result = check && input && validPublisher
    ? await verifyOnVara(input, publisher || undefined).catch(() => null)
    : null;
  return (
    <section className="anchor-panel evidence-issues">
      <p className="section-label">VARA / INDEPENDENT VERIFICATION</p>
      <h2>{result?.status === "match" ? "Commitment matches."
        : result?.status === "mismatch" ? "Commitment differs."
        : result?.status === "not_found" ? "No commitment found."
        : "Verify beyond the local record."}</h2>
      <p>Local consistency is not an on-chain commitment. This tool prepares unsigned evidence and reads the registry; it cannot sign or broadcast transactions.</p>
      {!input ? (
        <p role="status">A completed, fully protected execution with a stable integrity report is required. This version supports up to 1,000 events per execution.</p>
      ) : (
        <>
          <EvidenceValue value={registryProgram} label="registry program ID" />
          <details className="anchor-payload">
            <summary>Prepare publication payload</summary>
            <p>Only the execution identifier, cryptographic roots, event count and protocol version are included. Publishing makes these fields public permanently. Review the payload before sharing it with a signer.</p>
            <EvidenceValue label="unsigned commitment" preview="RegisterCommitment input" value={JSON.stringify(input, null, 2)} />
          </details>
          <form className="evidence-search" action="/evidence">
            <input type="hidden" name="execution" value={report.execution_id} />
            <input type="hidden" name="anchor" value="1" />
            <label htmlFor="publisher">Publisher (optional)</label>
            <input id="publisher" name="publisher" defaultValue={publisher} maxLength={66}
              placeholder="Registry owner by default; or 0x public address" pattern="0x[0-9a-fA-F]{64}" />
            <button className="experiment-submit">Check Vara registry</button>
          </form>
          <p className="small-note">The public RPC receives the execution identifier and publisher address for this read-only lookup. No wallet or fee is required.</p>
          {check && !validPublisher && <p role="alert">Enter a 32-byte hexadecimal public address.</p>}
          {check && validPublisher && !result && <p role="alert">Registry lookup unavailable. No on-chain verification has been established.</p>}
          {result && (
            <div className="anchor-result" role="status">
              <strong className={result.status === "match" ? "result-success" : "result-blocked"}>
                {result.status === "match" ? "All commitment fields match the finalized registry record."
                  : result.status === "mismatch" ? "Local evidence differs from the finalized registry record."
                  : "No record exists for this execution and publisher at the checked finalized block."}
              </strong>
              {result.commitment_id && <p>Commitment {result.commitment_id} · Block {result.block_height}</p>}
              {result.mismatches?.length ? <p>Different fields: {result.mismatches.join(", ")}</p> : null}
              <EvidenceValue label="publisher address" value={result.publisher} />
              <EvidenceValue label="finalized block hash" value={result.finalized_block} />
              <p className="small-note">A matching commitment proves the recorded values match the registry. It does not independently establish the truth of the underlying AI activity or the trustworthiness of the publisher.</p>
            </div>
          )}
        </>
      )}
    </section>
  );
}
