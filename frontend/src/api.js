async function req(path, opts) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) throw new Error((await r.text()) || r.statusText);
  return r.json();
}
export const api = {
  list: (params = {}) => req("/api/bugs?" + new URLSearchParams(params)),
  create: (b) => req("/api/bugs", { method: "POST", body: JSON.stringify(b) }),
  preview: (b) => req("/api/triage/preview", { method: "POST", body: JSON.stringify(b) }),
  review: (id, body) => req(`/api/bugs/${id}/review`, { method: "POST", body: JSON.stringify(body) }),
  setStatus: (id, status) => req(`/api/bugs/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) }),
  stats: () => req("/api/stats"),
};
