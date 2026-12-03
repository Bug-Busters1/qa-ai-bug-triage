// Turns failed API calls into short messages a user can act on (BUG-002, BUG-003, BUG-004).
// Pure functions with no React or DOM, so they can be tested with `node --test`.

export const TITLE_MIN = 3;
export const TITLE_MAX = 200;
export const DESCRIPTION_MIN = 3;
// Must match the backend limits in backend/app/main.py (TEXT_MAX, ENV_MAX, REPORTER_MAX).
export const TEXT_MAX = 5000;
export const ENV_MAX = 200;
export const REPORTER_MAX = 100;

export const OFFLINE_MESSAGE = "Could not reach the server. Check that the backend is running, then try again.";

const FIELD_LABELS = {
  title: "Title", description: "Description", steps: "Steps to reproduce", expected: "Expected result",
  actual: "Actual result", environment: "Environment", reporter: "Reporter",
  action: "Action", severity: "Severity", priority: "Priority", category: "Category", status: "Status",
};

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function fieldLabel(loc) {
  const name = Array.isArray(loc) ? loc[loc.length - 1] : loc;
  return FIELD_LABELS[name] || (typeof name === "string" ? name : "A field");
}

// One FastAPI/pydantic validation item -> one plain sentence.
function describeValidation(item) {
  const label = fieldLabel(item && item.loc);
  const ctx = (item && item.ctx) || {};
  switch (item && item.type) {
    case "string_too_long": return `${label} must be ${ctx.max_length} characters or fewer.`;
    case "string_too_short": return `${label} must be at least ${ctx.min_length} characters.`;
    case "missing": return `${label} is required.`;
    case "literal_error": return `${label} must be one of: ${String(ctx.expected || "").replace(/'/g, "")}.`;
    case "value_error": return `${label}: ${String(item.msg || "").replace(/^Value error, /, "")}.`;
    default: return `${label} is not valid.`;
  }
}

// status: HTTP status (0 = the request never reached a server). bodyText: raw response body.
export function friendlyMessage(status, bodyText = "") {
  if (!status) return OFFLINE_MESSAGE;
  let detail;
  try { detail = JSON.parse(bodyText).detail; } catch { /* not JSON */ }
  if (status === 422 && Array.isArray(detail) && detail.length) {
    return [...new Set(detail.map(describeValidation))].join(" ");
  }
  if (status === 404) return typeof detail === "string" && detail ? `${detail}. Reload the page to see the current list.` : "That item no longer exists. Reload the page.";
  // The Vite dev proxy answers 500/502/503/504 with no JSON when the backend is down.
  if (status >= 500) return `The server could not complete the request (HTTP ${status}). Check that the backend is running, then try again.`;
  if (typeof detail === "string" && detail) return detail;
  return `The request failed (HTTP ${status}). Try again.`;
}

// Client-side check shown under the title field before the user submits.
export function titleHint(title) {
  const n = title.trim().length;
  if (title.length > TITLE_MAX) return `Title must be ${TITLE_MAX} characters or fewer.`;
  if (n > 0 && n < TITLE_MIN) return `Title must be at least ${TITLE_MIN} characters.`;
  return "";
}

// The fields the backend's ai.suggest() and find_duplicates() read (backend/app/ai.py: bug_text).
// The live preview must refresh whenever any of these change (BUG-001).
export const PREVIEW_FIELDS = ["title", "description", "steps", "actual"];

export function previewKey(form) {
  return JSON.stringify(PREVIEW_FIELDS.map((k) => form[k] || ""));
}
