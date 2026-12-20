import "server-only";

export async function authenticatedFetch(
  input: string | URL,
  init?: RequestInit,
) {
  const headers = new Headers(init?.headers);
  const token = process.env.BLACKBOX_API_TOKEN;

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  return fetch(input, {
    ...init,
    headers,
  });
}
