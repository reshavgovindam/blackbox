import { requireWorkspace } from "@/lib/blackbox/identity";
import SiteHeader from "@/components/blackbox/SiteHeader";
import { getPolicies } from "@/lib/blackbox/agents";

export const dynamic = "force-dynamic";

export default async function PoliciesPage() {
  await requireWorkspace();
  const policies = await getPolicies().catch(() => null);

  const accounts = [
    ...new Set(
      policies?.agents.flatMap(
        (agent) => agent.allowed_accounts
      ) ?? []
    ),
  ].sort();

  return (
    <>
      <SiteHeader current="/policies" />

      <main className="specimen-page">
        <p className="section-label">ACCESS CONTROL / POLICY ENGINE</p>

        <h1 className="specimen-title">Permission has <em>boundaries.</em></h1>

        {policies ? (
          <>
            <p>
              {policies.policy_version} · {policies.environment}
            </p>

            <div className="policy-matrix-scroll">
              <table className="policy-matrix">
                <thead>
                  <tr>
                    <th scope="col">Agent / Account</th>

                    {accounts.map((account) => (
                      <th key={account} scope="col">{account}</th>
                    ))}
                  </tr>
                </thead>

                <tbody>
                  {policies.agents.map((agent) => (
                    <tr key={agent.agent_id}>
                      <th scope="row">{agent.agent_id}</th>

                      {accounts.map((account) => {
                        const allowed =
                          agent.allowed_accounts.includes(account);

                        return (
                          <td key={account}>
                            <div className={
                              allowed ? "permission-open" : "permission-closed"
                            }>
                              <span aria-hidden="true">
                                {allowed ? "◉" : "⊘"}
                              </span>

                              {allowed ? "Authorized" : "Denied"}
                            </div>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="policy-note">
              Authorized tool: {policies.authorized_tool}.
              Rules are enforced by the backend before tool execution.
              This matrix is a read-only view of the current policy.
            </p>
          </>
        ) : (
          <p role="alert">Policy engine unavailable.</p>
        )}
      </main>
    </>
  );
}
