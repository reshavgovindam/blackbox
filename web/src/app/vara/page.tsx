import SiteHeader from "@/components/blackbox/SiteHeader";
import { getVaraState } from "@/lib/blackbox/vara";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export default async function VaraFoundry() {
  const state = await getVaraState().catch(() => null);

  return (
    <>
      <SiteHeader current="/vara" />

      <main className="specimen-page">
        <p className="section-label">
          VARA NETWORK / EVIDENCE REGISTRY
        </p>

        <h1 className="specimen-title">
          Evidence beyond <em>trust.</em>
        </h1>

        <div className="foundry-grid">
          <div className="foundry-sculpture" aria-hidden="true">
            {Array.from({ length: 9 }, (_, index) => (
              <div
                key={index}
                className="foundry-layer"
                style={{
                  transform:
                    `translateY(${index * 20 - 80}px) rotateX(58deg) rotateZ(45deg)`,
                }}
              />
            ))}
          </div>

          <section className="foundry-inspector">

            <p className="section-label">MAINNET PROGRAM STATE</p>

            {state ? (
              <>
                <h2 className="result-success">
                  Program located
                </h2>

                <div className="foundry-metrics">
                  <div>
                    <small>COMMITMENTS</small>
                    <strong>{state.total_commitments}</strong>
                  </div>

                  <div>
                    <small>AUTHORIZED PUBLISHERS</small>
                    <strong>{state.total_publishers}</strong>
                  </div>
                </div>

                <dl className="foundry-data">
                  <dt>Network</dt>
                  <dd>{state.network}</dd>

                  <dt>Program ID</dt>
                  <dd>{state.program_id}</dd>

                  <dt>Program owner</dt>
                  <dd>{state.owner}</dd>

                  <dt>Last queried</dt>
                  <dd>{state.checked_at}</dd>
                </dl>
              </>
            ) : (
              <p role="alert">
                Unable to retrieve the current Vara program state.
              </p>
            )}

            <form action="/vara">
              <button className="experiment-submit">
                Refresh mainnet state
              </button>
            </form>
          </section>
        </div>

        <section className="evidence-issues">
          <h2>Evidence publication</h2>

          <p>
            Registry inspection is read-only. Executions must be
            explicitly committed by an authorized publisher before
            independent on-chain evidence verification is available.
          </p>
        </section>
      </main>
    </>
  );
}
