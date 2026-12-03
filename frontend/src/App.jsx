import React, { useEffect, useState } from "react";
import { api } from "./api.js";
import { titleHint, previewKey, TITLE_MIN, TITLE_MAX, DESCRIPTION_MIN, TEXT_MAX, ENV_MAX, REPORTER_MAX } from "./errors.js";
import Analytics from "./Analytics.jsx";

const SEVERITIES = ["Critical", "High", "Medium", "Low"];
const PRIORITIES = ["P1", "P2", "P3", "P4"];
const CATEGORIES = ["Functional", "API", "Security", "Performance", "UI/UX", "Compatibility", "Localization", "Deployment"];

const Badge = ({ kind, children }) => <span className={`badge ${kind}`}>{children}</span>;

function Dashboard({ refreshKey }) {
  const [s, setS] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    let live = true;
    api.stats()
      .then((d) => { if (live) { setS(d); setErr(""); } })
      .catch((ex) => { if (live) { setS(null); setErr(`Could not load statistics. ${ex.message}`); } });
    return () => { live = false; };
  }, [refreshKey]);
  return (
    <>
      {err && <p className="card error" role="alert" data-testid="stats-error">{err}</p>}
      {s && (
        <div className="stats" data-testid="stats">
          <div className="stat"><b>{s.total}</b><span>Total bugs</span></div>
          <div className="stat"><b>{s.by_status.Open || 0}</b><span>Open</span></div>
          <div className="stat"><b>{s.pending_review}</b><span>Pending review</span></div>
          <div className="stat"><b>{s.by_severity.Critical || 0}</b><span>Critical</span></div>
          <div className="stat"><b>{s.acceptance_rate == null ? "-" : s.acceptance_rate + "%"}</b><span>AI acceptance rate</span></div>
        </div>
      )}
      <Analytics refreshKey={refreshKey} />
    </>
  );
}

function SubmitForm({ onCreated, readOnly }) {
  const empty = { title: "", description: "", steps: "", expected: "", actual: "", environment: "", reporter: "" };
  const [f, setF] = useState(empty);
  const [sug, setSug] = useState(null);
  const [sugState, setSugState] = useState("idle"); // idle | loading | ready | error
  const [sugErr, setSugErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const set = (k) => (e) => { setF({ ...f, [k]: e.target.value }); setErr(""); };
  const hint = titleHint(f.title);
  const valid = f.title.trim().length >= TITLE_MIN && f.title.length <= TITLE_MAX && f.description.trim().length >= DESCRIPTION_MIN;
  const key = previewKey(f); // every field the backend model reads, incl. Actual result (BUG-001)

  useEffect(() => {
    if (!valid) { setSug(null); setSugState("idle"); setSugErr(""); return; }
    let live = true;
    setSugState("loading"); // the shown suggestion is now stale until the new one arrives
    const t = setTimeout(() => {
      api.preview(f)
        .then((s) => { if (live) { setSug(s); setSugState("ready"); setSugErr(""); } })
        .catch((ex) => { if (live) { setSug(null); setSugState("error"); setSugErr(ex.message); } });
    }, 500);
    return () => { live = false; clearTimeout(t); };
  }, [key, valid]);

  async function submit(e) {
    e.preventDefault(); setBusy(true); setErr("");
    try { const bug = await api.create(f); setF(empty); setSug(null); onCreated(bug); }
    catch (ex) { setErr(`Your report was not saved. ${ex.message}`); } finally { setBusy(false); }
  }

  return (
    <div className="grid2">
      <form className="card" onSubmit={submit}>
        <h2>Report a bug</h2>
        <label>Title *<input value={f.title} onChange={set("title")} placeholder="Short summary" maxLength={TITLE_MAX}
          aria-describedby="title-help" aria-invalid={hint ? "true" : undefined} /></label>
        <p id="title-help" className={hint ? "help error" : "help muted"} data-testid="title-help">
          {hint || `${TITLE_MIN}–${TITLE_MAX} characters`} · {f.title.length}/{TITLE_MAX}
        </p>
        <label>Description *<textarea rows="3" value={f.description} onChange={set("description")} maxLength={TEXT_MAX} /></label>
        <label>Steps to reproduce<textarea rows="3" value={f.steps} onChange={set("steps")} placeholder="1. ... 2. ..." maxLength={TEXT_MAX} /></label>
        <div className="row">
          <label>Expected result<input value={f.expected} onChange={set("expected")} maxLength={TEXT_MAX} /></label>
          <label>Actual result<input value={f.actual} onChange={set("actual")} maxLength={TEXT_MAX} /></label>
        </div>
        <div className="row">
          <label>Environment<input value={f.environment} onChange={set("environment")} placeholder="Chrome 120 / Windows 11" maxLength={ENV_MAX} /></label>
          <label>Reporter<input value={f.reporter} onChange={set("reporter")} maxLength={REPORTER_MAX} /></label>
        </div>
        {err && <p className="error" role="alert" data-testid="submit-error">{err}</p>}
        {readOnly && <p className="muted" data-testid="submit-readonly">Saving is disabled in this read-only demo. The AI suggestion still updates as you type.</p>}
        <button disabled={!valid || busy || readOnly}>{busy ? "Submitting..." : "Submit bug"}</button>
      </form>
      <div className="card" data-testid="live-suggestion" aria-live="polite">
        <h2>AI suggestion (live)</h2>
        {sugState === "loading" && <p className="muted" data-testid="preview-updating">Updating suggestion…</p>}
        {sugState === "error" && <p className="error" role="alert" data-testid="preview-error">AI suggestion unavailable. {sugErr}</p>}
        {!sug ? (sugState === "idle" && <p className="muted">Start typing a title and description to see the AI triage.</p>) : (
          <div className={sugState === "loading" ? "stale" : undefined}>
            <p><Badge kind={sug.severity}>{sug.severity}</Badge> <Badge kind="prio">{sug.priority}</Badge> <Badge kind="cat">{sug.category}</Badge></p>
            <p className="muted">Confidence {Math.round(sug.confidence * 100)}% · Suggested owner: {sug.assignee}</p>
            <p><b>Summary:</b> {sug.summary}</p>
            {sug.duplicates.length > 0 && (
              <div className="dup">
                <b>Possible duplicates</b>
                {sug.duplicates.map((d) => <div key={d.id}>#{d.id} {d.title} <span className="muted">({Math.round(d.score * 100)}% similar)</span></div>)}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function BugRow({ bug, onChange, readOnly }) {
  const [editing, setEditing] = useState(false);
  const [e, setE] = useState({ severity: bug.ai.severity, priority: bug.ai.priority, category: bug.ai.category });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const shown = bug.final.severity ? bug.final : bug.ai;
  // Every write is guarded: on failure the card keeps its state and says why (BUG-003).
  async function run(fn, what) {
    setBusy(true); setErr("");
    try { await fn(); return true; }
    catch (ex) { setErr(`${what} failed. ${ex.message}`); return false; }
    finally { setBusy(false); }
  }
  async function act(body) {
    const label = body.action === "accept" ? "Accepting the AI suggestion" : "Saving the decision";
    if (await run(() => api.review(bug.id, body), label)) { setEditing(false); onChange(); }
  }
  async function changeStatus(status) {
    if (await run(() => api.setStatus(bug.id, status), "Changing the status")) onChange();
  }
  return (
    <div className="card bug" data-testid={`bug-${bug.id}`}>
      <div className="bughead">
        <h3>#{bug.id} {bug.title}</h3>
        <span className={`rev ${bug.review_status}`}>{bug.review_status}</span>
      </div>
      <p className="muted">{bug.description}</p>
      <p>
        <Badge kind={shown.severity}>{shown.severity}</Badge> <Badge kind="prio">{shown.priority}</Badge> <Badge kind="cat">{shown.category}</Badge>
        {bug.review_status === "edited" && <span className="muted"> (AI said {bug.ai.severity}/{bug.ai.priority}/{bug.ai.category})</span>}
      </p>
      <p className="muted">AI summary: {bug.ai.summary} · Suggested owner: {bug.ai.assignee} · Confidence {Math.round(bug.ai.confidence * 100)}%</p>
      {bug.duplicates.length > 0 && (
        <div className="dup"><b>⚠ Possible duplicate of:</b> {bug.duplicates.map((d) => `#${d.id} (${Math.round(d.score * 100)}%)`).join(", ")}</div>
      )}
      {bug.review_status === "pending" && !editing && !readOnly && (
        <div className="actions">
          <button disabled={busy} onClick={() => act({ action: "accept" })}>{busy ? "Saving…" : "Accept AI suggestion"}</button>
          <button className="secondary" disabled={busy} onClick={() => setEditing(true)}>Edit</button>
        </div>
      )}
      {editing && (
        <div className="actions">
          <select value={e.severity} onChange={(x) => setE({ ...e, severity: x.target.value })}>{SEVERITIES.map((s) => <option key={s}>{s}</option>)}</select>
          <select value={e.priority} onChange={(x) => setE({ ...e, priority: x.target.value })}>{PRIORITIES.map((s) => <option key={s}>{s}</option>)}</select>
          <select value={e.category} onChange={(x) => setE({ ...e, category: x.target.value })}>{CATEGORIES.map((s) => <option key={s}>{s}</option>)}</select>
          <button disabled={busy} onClick={() => act({ action: "edit", ...e })}>{busy ? "Saving…" : "Save decision"}</button>
          <button className="secondary" disabled={busy} onClick={() => { setEditing(false); setErr(""); }}>Cancel</button>
        </div>
      )}
      {err && <p className="error" role="alert" data-testid={`bug-${bug.id}-error`}>{err}</p>}
      <div className="actions small">
        Status:
        <select value={bug.status} disabled={busy || readOnly} onChange={(x) => changeStatus(x.target.value)}>
          {["Open", "Resolved", "Closed"].map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
    </div>
  );
}

function BugList({ refreshKey, onChange, readOnly }) {
  const [bugs, setBugs] = useState(null); // null = not loaded yet
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");
  const [review, setReview] = useState("");
  const [severity, setSeverity] = useState("");
  // A failed load is reported as such, never as "No bugs found." (BUG-004).
  useEffect(() => {
    let live = true;
    const p = {}; if (q) p.q = q; if (review) p.review = review; if (severity) p.severity = severity;
    api.list(p)
      .then((d) => { if (live) { setBugs(d); setErr(""); } })
      .catch((ex) => { if (live) { setBugs(null); setErr(`Could not load bugs. ${ex.message}`); } });
    return () => { live = false; };
  }, [q, review, severity, refreshKey]);
  return (
    <>
      <div className="filters">
        <input placeholder="Search bugs..." value={q} onChange={(e) => setQ(e.target.value)} />
        <select value={review} onChange={(e) => setReview(e.target.value)}>
          <option value="">All reviews</option><option value="pending">Pending</option><option value="accepted">Accepted</option><option value="edited">Edited</option>
        </select>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
          <option value="">All severities</option>{SEVERITIES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
      {err && (
        <div className="card error" role="alert" data-testid="list-error">
          {err} <button className="secondary" onClick={onChange}>Retry</button>
        </div>
      )}
      {!err && bugs === null && <p className="muted">Loading bugs…</p>}
      {!err && bugs && bugs.length === 0 && <p className="muted">No bugs found.</p>}
      {!err && bugs && bugs.map((b) => <BugRow key={b.id} bug={b} onChange={onChange} readOnly={readOnly} />)}
    </>
  );
}

export default function App() {
  const [tab, setTab] = useState("review");
  const [demo, setDemo] = useState(false);
  // Read-only demo flag from the server. The server enforces it; the UI only hides controls that would fail.
  // On failure the flag stays off; the outage itself is reported by the panels below.
  useEffect(() => { api.meta().then((m) => setDemo(!!m.demo_mode)).catch(() => setDemo(false)); }, []);
  const [key, setKey] = useState(0);
  const [flash, setFlash] = useState("");
  const bump = () => setKey((k) => k + 1);
  return (
    <div className="app">
      <header><h1>QA Assistant · AI Bug Triage</h1><span className="muted">Bug Busters1 · DEPI</span></header>
      {demo && <div className="demo-banner" role="status" data-testid="demo-banner"><b>Public demo, read-only.</b> Browse the bugs and charts, and type a bug to see the live AI suggestion. Saving, reviewing and status changes are disabled.</div>}
      <Dashboard refreshKey={key} />
      <nav>
        <button className={tab === "submit" ? "tab on" : "tab"} onClick={() => setTab("submit")}>Submit bug</button>
        <button className={tab === "review" ? "tab on" : "tab"} onClick={() => setTab("review")}>Review bugs</button>
      </nav>
      {flash && <div className="flash">{flash}</div>}
      {tab === "submit"
        ? <SubmitForm readOnly={demo} onCreated={(b) => { bump(); setFlash(`Bug #${b.id} created. AI suggested ${b.ai.severity} / ${b.ai.priority} / ${b.ai.category}.` + (b.duplicates.length ? " Possible duplicate found!" : "")); setTab("review"); }} />
        : <BugList readOnly={demo} refreshKey={key} onChange={() => { setFlash(""); bump(); }} />}
    </div>
  );
}
