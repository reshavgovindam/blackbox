"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import {
  cookieOptions,
  identityRequest,
  requireAccount,
  requireWorkspace,
} from "@/lib/blackbox/identity";
import { SESSION_COOKIE, WORKSPACE_COOKIE } from "@/lib/blackbox/transport";

export async function switchWorkspace(data: FormData): Promise<void> {
  const account = await requireAccount();
  const id = data.get("workspace");
  if (typeof id !== "string" ||
    !account.workspaces.some((item) => item.workspace_id === id)) {
    redirect("/workspace?status=denied");
  }
  (await cookies()).set(WORKSPACE_COOKIE, id, cookieOptions(8 * 60 * 60));
  redirect("/");
}

export async function signOut(): Promise<void> {
  const jar = await cookies();
  const token = jar.get(SESSION_COOKIE)?.value;
  let failed = false;
  if (token) {
    try {
      const result = await identityRequest("/api/v1/auth/logout", { method: "POST" }, token);
      failed = !result.ok && result.status !== 401;
    } catch {
      failed = true;
    }
  }
  if (failed) redirect("/workspace?status=logout-failed");
  jar.delete(SESSION_COOKIE);
  jar.delete(WORKSPACE_COOKIE);
  redirect("/login");
}

export async function addWorkspaceMember(data: FormData): Promise<void> {
  const { workspace } = await requireWorkspace();
  const email = data.get("email");
  const role = data.get("role");
  if (workspace.role !== "admin" || typeof email !== "string" ||
    email.length > 254 || (role !== "viewer" && role !== "operator")) {
    redirect("/workspace?status=denied");
  }
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  let success = false;
  try {
    const response = await identityRequest(
      `/api/v1/auth/workspaces/${workspace.workspace_id}/members`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, role }),
      },
      token,
    );
    success = response.status === 201;
  } catch {
    success = false;
  }
  redirect(success ? "/workspace?status=added" : "/workspace?status=member-failed");
}
