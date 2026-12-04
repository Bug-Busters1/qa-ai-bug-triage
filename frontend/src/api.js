import { ApiError, friendlyMessage } from "./errors.js";

async function req(path, opts) {
  let r;
  try {
    r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
  } catch {
    throw new ApiError(friendlyMessage(0), 0); // network failure: server unreachable
  }
  if (!r.ok) {
    let body = "";
    try { body = await r.text(); } catch { /* ignore */ }
    throw new ApiError(friendlyMessage(r.status, body), r.status);
  }
  return r.json();
}
export const api = {
  list: (params = {}) => req("/api/bugs?" + new URLSearchParams(params)),
  create: (b) => req("/api/bugs", { method: "POST", body: JSON.stringify(b) }),
  preview: (b) => req("/api/triage/preview", { method: "POST", body: JSON.stringify(b) }),
  review: (id, body) => req(`/api/bugs/${id}/review`, { method: "POST", body: JSON.stringify(body) }),
  setStatus: (id, status) => req(`/api/bugs/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) }),
  stats: () => req("/api/stats"),
  meta: () => req("/api/meta"),
  analytics: (days = 30) => req(`/api/analytics?days=${days}`),
};
