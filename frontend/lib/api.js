export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiError extends Error {
  constructor(message, status, details = []) {
    super(message);
    this.status = status;
    // { field: message } so forms can show errors next to inputs
    this.fields = Object.fromEntries(details.filter((d) => d.field).map((d) => [d.field, d.message]));
  }
}

async function request(path, { method = "GET", body, signal } = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      signal,
      cache: "no-store",
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Cannot reach the server. Check that the backend is running.", 0);
  }
  const payload = await response.json().catch(() => null);
  if (!response.ok || !payload?.success) {
    const { message, details } = payload?.error ?? {};
    throw new ApiError(message || `Request failed (${response.status}).`, response.status, details);
  }
  return payload;
}

export const api = {
  get: (path, options) => request(path, options),
  post: (path, body) => request(path, { method: "POST", body }),
  patch: (path, body) => request(path, { method: "PATCH", body }),
};

/** Builds "?a=1&b=2", skipping empty values. */
export function queryString(params) {
  const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v != null));
  const text = query.toString();
  return text ? `?${text}` : "";
}
