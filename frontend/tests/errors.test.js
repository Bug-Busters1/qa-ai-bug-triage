// Regression tests for BUG-001..004. Run with: npm test  (uses Node's built-in test runner, no extra packages)
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import {
  friendlyMessage, titleHint, previewKey, PREVIEW_FIELDS, OFFLINE_MESSAGE, TITLE_MAX, ApiError,
  TEXT_MAX, ENV_MAX, REPORTER_MAX,
} from "../src/errors.js";
import { api } from "../src/api.js";

const read = (rel) => readFileSync(fileURLToPath(new URL(rel, import.meta.url)), "utf8");

// ---------- BUG-001: preview must refresh on every field the model reads ----------
test("BUG-001: changing Actual result changes the preview key", () => {
  const base = { title: "Export button does nothing", description: "Clicking export has no effect", steps: "", actual: "" };
  assert.notEqual(previewKey(base), previewKey({ ...base, actual: "The application crashes and all data is lost" }));
});

test("BUG-001: changing fields the model ignores does not re-query", () => {
  const base = { title: "abc", description: "def", expected: "", environment: "", reporter: "" };
  assert.equal(previewKey(base), previewKey({ ...base, expected: "x", environment: "Chrome", reporter: "Jana" }));
});

test("BUG-001: PREVIEW_FIELDS matches the inputs of backend ai.bug_text()", () => {
  const src = read("../../backend/app/ai.py");
  const m = src.match(/def bug_text\(([^)]*)\)/);
  assert.ok(m, "bug_text() not found in backend/app/ai.py");
  const params = m[1].split(",").map((p) => p.split("=")[0].trim()).filter(Boolean);
  assert.deepEqual(PREVIEW_FIELDS, params);
});

test("BUG-001: the preview effect in App.jsx is keyed on previewKey(f)", () => {
  const app = read("../src/App.jsx");
  assert.match(app, /const key = previewKey\(f\)/);
  assert.match(app, /\}, \[key, valid\]\);/);
});

// ---------- BUG-002: readable messages instead of raw server text ----------
test("BUG-002: a too-long title gives a plain sentence, not JSON", () => {
  const body = JSON.stringify({ detail: [{ type: "string_too_long", loc: ["body", "title"], msg: "String should have at most 200 characters", input: "x".repeat(204), ctx: { max_length: 200 } }] });
  const msg = friendlyMessage(422, body);
  assert.equal(msg, "Title must be 200 characters or fewer.");
  assert.doesNotMatch(msg, /[{}[\]]|detail|loc/);
});

test("BUG-002: several validation errors are listed once each", () => {
  const body = JSON.stringify({ detail: [
    { type: "string_too_short", loc: ["body", "title"], ctx: { min_length: 3 } },
    { type: "missing", loc: ["body", "description"] },
  ] });
  assert.equal(friendlyMessage(422, body), "Title must be at least 3 characters. Description is required.");
});

test("BUG-002: server error and unreachable server are explained", () => {
  assert.match(friendlyMessage(500, "Internal Server Error"), /^The server could not complete the request \(HTTP 500\)\. Check that the backend is running/);
  assert.equal(friendlyMessage(0), OFFLINE_MESSAGE);
});

test("BUG-002: 404 detail is kept and actionable", () => {
  assert.equal(friendlyMessage(404, JSON.stringify({ detail: "Bug not found" })), "Bug not found. Reload the page to see the current list.");
});

test("BUG-002: title hint before submit", () => {
  assert.equal(titleHint(""), "");
  assert.equal(titleHint("ab"), "Title must be at least 3 characters.");
  assert.equal(titleHint("  ab  "), "Title must be at least 3 characters.");
  assert.equal(titleHint("abc"), "");
  assert.equal(titleHint("x".repeat(TITLE_MAX)), "");
  assert.equal(titleHint("x".repeat(TITLE_MAX + 1)), "Title must be 200 characters or fewer.");
});

test("BUG-002: title input is limited to 200 characters", () => {
  assert.match(read("../src/App.jsx"), /maxLength=\{TITLE_MAX\}/);
});

// ---------- api.js: every failure becomes an ApiError with a friendly message ----------
async function withFetch(impl, fn) {
  const orig = globalThis.fetch;
  globalThis.fetch = impl;
  try { return await fn(); } finally { globalThis.fetch = orig; }
}

test("BUG-003/004: network failure rejects with the offline message", async () => {
  await withFetch(async () => { throw new TypeError("Failed to fetch"); }, async () => {
    await assert.rejects(api.review(9, { action: "accept" }), (e) => e instanceof ApiError && e.status === 0 && e.message === OFFLINE_MESSAGE);
  });
});

test("BUG-003/004: proxy 500 rejects with a readable message", async () => {
  await withFetch(async () => new Response("Internal Server Error", { status: 500 }), async () => {
    await assert.rejects(api.list(), (e) => e.status === 500 && /backend is running/.test(e.message));
  });
});

test("api: success still returns JSON", async () => {
  await withFetch(async () => new Response(JSON.stringify([{ id: 1 }]), { status: 200 }), async () => {
    assert.deepEqual(await api.list(), [{ id: 1 }]);
  });
});

// ---------- BUG-003 / BUG-004: UI code no longer swallows errors ----------
test("BUG-003: review and status writes are guarded and show an error", () => {
  const app = read("../src/App.jsx");
  assert.match(app, /async function run\(fn, what\)/);
  assert.match(app, /catch \(ex\) \{ setErr\(`\$\{what\} failed\. \$\{ex\.message\}`\)/);
  assert.match(app, /data-testid=\{`bug-\$\{bug\.id\}-error`\}/);
  assert.doesNotMatch(app, /onChange=\{async \(x\) => \{ await api\.setStatus/);
});

test("BUG-004: list and stats failures are not shown as empty data", () => {
  const app = read("../src/App.jsx");
  assert.match(app, /Could not load bugs\./);
  assert.match(app, /Could not load statistics\./);
  assert.match(app, /!err && bugs && bugs\.length === 0 && <p className="muted">No bugs found\.<\/p>/);
  assert.doesNotMatch(app, /\.catch\(\(\) => \{\}\)/);
});

// ---------- BUG-005: filter row must wrap on narrow screens ----------
test("BUG-005: filter row wraps and its items can shrink", () => {
  const css = read("../src/styles.css");
  assert.match(css, /\.filters\{flex-wrap:wrap\}/);
  assert.match(css, /\.filters input,\.filters select\{min-width:0\}/);
});

test("BUG-004: Retry refreshes every panel, not only the list", () => {
  assert.match(read("../src/App.jsx"), /<button className="secondary" onClick=\{onChange\}>Retry<\/button>/);
});

// ---------- DEMO_MODE (deployment readiness) ----------
test("demo: a 403 from the read-only guard is shown as the server's sentence", () => {
  const detail = "This public demo is read-only: saving, reviewing and status changes are disabled. The live AI suggestion still works.";
  assert.equal(friendlyMessage(403, JSON.stringify({ detail })), detail);
});

test("demo: UI reads /api/meta and hides write controls when demo_mode is on", () => {
  const app = read("../src/App.jsx");
  assert.match(read("../src/api.js"), /meta: \(\) => req\("\/api\/meta"\)/);
  assert.match(app, /api\.meta\(\)\.then\(\(m\) => setDemo\(!!m\.demo_mode\)\)/);
  assert.match(app, /disabled=\{!valid \|\| busy \|\| readOnly\}/);
  assert.match(app, /bug\.review_status === "pending" && !editing && !readOnly/);
  assert.match(app, /disabled=\{busy \|\| readOnly\}/);
  assert.match(app, /data-testid="demo-banner"/);
});

test("limits: frontend field limits match the backend", () => {
  const main = read("../../backend/app/main.py");
  const m = main.match(/TITLE_MAX, TEXT_MAX, ENV_MAX, REPORTER_MAX = (\d+), (\d+), (\d+), (\d+)/);
  assert.ok(m, "limits not found in backend/app/main.py");
  assert.deepEqual(m.slice(1).map(Number), [TITLE_MAX, TEXT_MAX, ENV_MAX, REPORTER_MAX]);
  const app = read("../src/App.jsx");
  for (const k of ["TEXT_MAX", "ENV_MAX", "REPORTER_MAX"]) assert.match(app, new RegExp(`maxLength=\{${k}\}`));
});

test("limits: an over-long description gets a plain sentence", () => {
  const body = JSON.stringify({ detail: [{ type: "string_too_long", loc: ["body", "description"], ctx: { max_length: 5000 } }] });
  assert.equal(friendlyMessage(422, body), "Description must be 5000 characters or fewer.");
});
