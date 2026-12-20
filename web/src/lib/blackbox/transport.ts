import "server-only";
import { cookies } from "next/headers";

export const SESSION_COOKIE = "blackbox_session";
export const WORKSPACE_COOKIE = "blackbox_workspace";

export const API_BASE = (
  process.env.BLACKBOX_API_URL ?? "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function authenticatedFetch(
  input: string | URL,
  init?: RequestInit,
) {
  const target = new URL(input);
  if (target.origin !== new URL(API_BASE).origin) {
    throw new Error("Refusing to forward BlackBox credentials to another origin");
  }

  const headers = new Headers(init?.headers);
  const serviceToken = process.env.BLACKBOX_API_TOKEN;
  if (!serviceToken) throw new Error("Backend credential not configured");

  const jar = await cookies();
  headers.set("Authorization", `Bearer ${serviceToken}`);
  headers.delete("X-BlackBox-Session");
  headers.delete("X-BlackBox-Workspace");
  const session = jar.get(SESSION_COOKIE)?.value;
  const workspace = jar.get(WORKSPACE_COOKIE)?.value;
  if (session) headers.set("X-BlackBox-Session", session);
  if (workspace) headers.set("X-BlackBox-Workspace", workspace);

  return fetch(target, {
    ...init,
    headers,
    cache: "no-store",
    redirect: "error",
  });
}
