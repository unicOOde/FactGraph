// HTTP transport. Owns BASE URL, auth header, error mapping.
// Endpoints and types live in their own files.

const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api";

export class ApiError extends Error {
  constructor(public status: number, public path: string, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { Accept: "application/json" },
    // credentials: "include", // enable when the real backend lands
  });
  if (!res.ok) {
    throw new ApiError(res.status, path, `GET ${path} failed: ${res.status}`);
  }
  return (await res.json()) as T;
}
