import SiteHeader from "@/components/blackbox/SiteHeader";
import { getPolicies } from "@/lib/blackbox/agents";
import Laboratory from "./Laboratory";

export const dynamic = "force-dynamic";

export default async function LabPage() {
  const policies = await getPolicies().catch(() => null);

  return (
    <>
      <SiteHeader current="/lab" />

      <main className="specimen-page">
        <p className="section-label">AI EXECUTION / LABORATORY</p>

        <h1 className="specimen-title">Intelligence under <em>observation.</em></h1>

        {policies ? (
          <Laboratory policies={policies} />
        ) : (
          <p role="alert">Agent API unavailable. Check the backend server.</p>
        )}
      </main>
    </>
  );
}
