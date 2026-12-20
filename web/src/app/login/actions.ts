"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import {
  accountForSession,
  cookieOptions,
  identityRequest,
  sessionSchema,
} from "@/lib/blackbox/identity";
import { SESSION_COOKIE, WORKSPACE_COOKIE } from "@/lib/blackbox/transport";

export type AuthState = { error?: string };

async function establishSession(email: string, password: string) {
  const response = await identityRequest("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    return response.status === 429
      ? "Too many attempts. Try again shortly."
      : "Unable to sign in with these credentials.";
  }

  const session = sessionSchema.parse(await response.json());
  const account = await accountForSession(session.session_token);
  if (!account) return "Unable to verify the new session.";

  const seconds = Math.max(0, session.expires_at - Math.floor(Date.now() / 1000));
  if (!seconds) return "The session has expired.";
  const jar = await cookies();
  jar.set(SESSION_COOKIE, session.session_token, cookieOptions(seconds));
  const workspace = account.workspaces[0];
  if (workspace) {
    jar.set(WORKSPACE_COOKIE, workspace.workspace_id, cookieOptions(seconds));
  } else {
    jar.delete(WORKSPACE_COOKIE);
  }
  return null;
}

export async function authenticate(
  _previous: AuthState, data: FormData,
): Promise<AuthState> {
  const email = data.get("email");
  const password = data.get("password");
  const mode = data.get("mode");

  if (
    typeof email !== "string" || email.length > 254 ||
    typeof password !== "string" || password.length < 12 || password.length > 128 ||
    (mode !== "login" && mode !== "register")
  ) {
    return { error: "Enter a valid email and a 12–128 character password." };
  }

  try {
    if (mode === "register") {
      if (process.env.BLACKBOX_ALLOW_REGISTRATION !== "1") {
        return { error: "Workspace registration is currently disabled." };
      }
      const name = data.get("workspace");
      if (typeof name !== "string" || !name.trim() || name.length > 128) {
        return { error: "Enter a workspace name." };
      }

      const result = await identityRequest("/api/v1/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          password,
          workspace_name: name.trim(),
        }),
      });

      if (!result.ok) {
        return { error: result.status === 429
          ? "Too many attempts. Try again shortly."
          : "Unable to create this account. If you have an account, sign in." };
      }
    }

    const error = await establishSession(email, password);
    if (error) return { error };
  } catch {
    return { error: "Identity service unavailable. Please retry." };
  }

  redirect("/");
}
