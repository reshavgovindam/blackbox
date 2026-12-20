import { cookies } from "next/headers";
import Link from "next/link";
import { requireAccount } from "@/lib/blackbox/identity";
import { WORKSPACE_COOKIE } from "@/lib/blackbox/transport";
import { addWorkspaceMember, signOut, switchWorkspace } from "./actions";

export const dynamic = "force-dynamic";

const messages: Record<string, string> = {
  denied: "This operation is not permitted.",
  "logout-failed": "Unable to revoke your session. Please retry.",
  added: "Workspace access granted.",
  "member-failed": "Could not add this account. It must already exist and not be a member.",
};

export default async function WorkspacePage({
  searchParams,
}: { searchParams: Promise<{ status?: string }> }) {
  const account = await requireAccount();
  const selected = (await cookies()).get(WORKSPACE_COOKIE)?.value;
  const workspace = account.workspaces.find((item) => item.workspace_id === selected);
  const params = await searchParams;
  const message = params.status && Object.hasOwn(messages, params.status)
    ? messages[params.status] : null;

  return (
    <main className="identity-screen">
      <header className="identity-brand">
        <Link href="/">◈ BLACKBOX</Link>
        <form action={signOut}><button type="submit">Sign out</button></form>
      </header>
      <section className="identity-panel">
        <div>
          <p className="section-label">WORKSPACE ACCESS</p>
          <h1>Choose your <em>workspace.</em></h1>
          <p>{account.email}</p>
        </div>
        <div>
          {message && <p role="status" className="identity-message">{message}</p>}
          {account.workspaces.length ? (
            <form action={switchWorkspace} className="identity-form">
              <label>
                Workspace
                <select name="workspace" defaultValue={workspace?.workspace_id} required>
                  {account.workspaces.map((item) => (
                    <option key={item.workspace_id} value={item.workspace_id}>
                      {item.name} · {item.role}
                    </option>
                  ))}
                </select>
              </label>
              <button className="experiment-submit">Open workspace</button>
            </form>
          ) : <p>No workspaces are available to this account.</p>}
          {workspace?.role === "admin" && (
            <form action={addWorkspaceMember} className="identity-form identity-member">
              <p className="section-label">GRANT ACCESS TO {workspace.name}</p>
              <label>Existing account email
                <input type="email" name="email" required maxLength={254} />
              </label>
              <label>Role
                <select name="role"><option value="viewer">Viewer</option>
                  <option value="operator">Operator</option>
                </select>
              </label>
              <button className="experiment-submit">Grant access</button>
            </form>
          )}
        </div>
      </section>
    </main>
  );
}
