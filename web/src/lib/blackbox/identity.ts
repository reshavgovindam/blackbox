import "server-only";
import { cache } from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { z } from "zod";
import { API_BASE, SESSION_COOKIE, WORKSPACE_COOKIE } from "./transport";

const membershipSchema = z.object({
  workspace_id: z.string().uuid(),
  name: z.string(),
  role: z.enum(["admin", "operator", "viewer"]),
});

const accountSchema = z.object({
  user_id: z.string().uuid(),
  email: z.string(),
  workspaces: z.array(membershipSchema),
});

export const sessionSchema = z.object({
  session_token: z.string().regex(/^[A-Za-z0-9_-]{43}$/),
  expires_at: z.number().int().positive(),
});

export async function identityRequest(
  path: string,
  init?: RequestInit,
  session?: string,
) {
  const token = process.env.BLACKBOX_API_TOKEN;
  if (!token) throw new Error("Backend credential not configured");
  // This path is chosen by server code, not a URL supplied by a browser.
  if (!path.startsWith("/api/v1/auth/") || path.includes("..")) {
    throw new Error("Invalid identity route");
  }
  const headers = new Headers(init?.headers);
  headers.set("Authorization", `Bearer ${token}`);
  headers.set("Accept", "application/json");
  if (session) headers.set("X-BlackBox-Session", session);

  return fetch(API_BASE + path, {
    ...init,
    headers,
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.timeout(15000),
  });
}

export async function accountForSession(token: string) {
  const response = await identityRequest("/api/v1/auth/me", {}, token);
  if (!response.ok) return null;
  return accountSchema.parse(await response.json());
}

export const getAccount = cache(async () => {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return null;
  try {
    return await accountForSession(token);
  } catch {
    return null;
  }
});

export async function requireAccount() {
  const account = await getAccount();
  if (!account) redirect("/login");
  return account;
}

export async function requireWorkspace() {
  const account = await requireAccount();
  const workspaceId = (await cookies()).get(WORKSPACE_COOKIE)?.value;
  const workspace = account.workspaces.find(
    (item) => item.workspace_id === workspaceId,
  );
  if (!workspace) redirect("/workspace");
  return { account, workspace };
}

export function cookieOptions(maxAge: number) {
  return {
    httpOnly: true,
    sameSite: "lax" as const,
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge,
  };
}
