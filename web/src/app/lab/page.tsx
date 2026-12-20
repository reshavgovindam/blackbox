import { requireWorkspace } from "@/lib/blackbox/identity";
import SiteHeader from "@/components/blackbox/SiteHeader";
import { getPolicies } from "@/lib/blackbox/agents";
import Laboratory from "./Laboratory";

export const dynamic = "force-dynamic";
export const maxDuration = 180;

export default async function LabPage() {
  const { workspace } = await requireWorkspace();
  const policies = await getPolicies().catch(() => null);

  return (
    <>
      <SiteHeader current="/lab" />

      <main className="specimen-page">
        <p className="section-label">AI EXECUTION / LABORATORY</p>

        <h1 className="specimen-title">Intelligence under <em>observation.</em></h1>

        {workspace.role === "viewer" ? (
          <p>This workspace role may inspect evidence but cannot initiate executions.</p>
        ) : policies ? (
          <Laboratory policies={policies} />
        ) : (
          <p role="alert">Agent API unavailable. Check the backend server.</p>
        )}
      </main>
    </>
  );
}
