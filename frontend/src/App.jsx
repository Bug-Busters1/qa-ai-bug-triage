import React, { useEffect, useState, useCallback } from "react";
import { api } from "./api.js";

const SEVERITIES = ["Critical", "High", "Medium", "Low"];
const PRIORITIES = ["P1", "P2", "P3", "P4"];
const CATEGORIES = ["Functional", "API", "Security", "Performance", "UI/UX", "Compatibility", "Localization", "Deployment"];

const Badge = ({ kind, children }) => <span className={`badge ${kind}`}>{children}</span>;

function Dashboard({ refreshKey }) {
  const [s, setS] = useState(null);
  useEffect(() => { api.stats().then(setS).catch(() => {}); }, [refreshKey]);
  if (!s) return null;
  return (
    <div className="stats" data-testid="stats">
      <div className="stat"><b>{s.total}</b><span>Total bugs</span></div>
      <div className="stat"><b>{s.by_status.Open || 0}</b><span>Open</span></div>
      <div className="stat"><b>{s.pending_review}</b><span>Pending review</span></div>
      <div className="stat"><b>{s.by_severity.Critical || 0}</b><span>Critical</span></div>
      <div className="stat"><b>{s.acceptance_rate == null ? "-" : s.acceptance_rate + "%"}</b><span>AI acceptance rate</span></div>
    </div>
  );
}

function SubmitForm({ onCreated }) {
  const empty = { title: "", description: "", steps: "", expected: "", actual: "", environment: "", reporter: "" };
  const [f, setF] = useState(empty);
  const [sug, setSug] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const valid = f.title.trim().length >= 3 && f.description.trim().length >= 3;

  useEffect(() => {
    if (!valid) { setSug(null); return; }
    const t = setTimeout(() => api.preview(f).then(setSug).catch(() => {}), 500);
    return () => clearTimeout(t);
  }, [f.title, f.description, f.steps]);

  async function submit(e) {
    e.preventDefault(); setBusy(true); setErr("");
    try { const bug = await api.create(f); setF(empty); setSug(null); onCreated(bug); }
    catch (ex) { setErr(ex.message); } finally { setBusy(false); }
  }

  return (
    <div className="grid2">
      <form className="card" onSubmit={submit}>
        <h2>Report a bug</h2>
        <label>Title *<input value={f.title} onChange={set("title")} placeholder="Short summary" /></label>
        <label>Description *<textarea rows="3" value={f.description} onChange={set("description")} /></label>
        <label>Steps to reproduce<textarea rows="3" value={f.steps} onChange={set("steps")} placeholder="1. ... 2. ..." /></label>
        <div className="row">
          <label>Expected result<input value={f.expected} onChange={set("expected")} /></label>
          <label>Actual result<input value={f.actual} onChange={set("actual")} /></label>
        </div>
        <div className="row">
          <label>Environment<input value={f.environment} onChange={set("environment")} placeholder="Chrome 120 / Windows 11" /></label>
          <label>Reporter<input value={f.reporter} onChange={set("reporter")} /></label>
        </div>
        {err && <p className="error">{err}</p>}
        <button disabled={!valid || busy}>{busy ? "Submitting..." : "Submit bug"}</button>
      </form>
      <div className="card" data-testid="live-suggestion">
        <h2>AI suggestion (live)</h2>
        {!sug ? <p className="muted">Start typing a title and description to see the AI triage.</p> : (
          <>
            <p><Badge kind={sug.severity}>{sug.severity}</Badge> <Badge kind="prio">{sug.priority}</Badge> <Badge kind="cat">{sug.category}</Badge></p>
            <p className="muted">Confidence {Math.round(sug.confidence * 100)}% · Suggested owner: {sug.assignee}</p>
            <p><b>Summary:</b> {sug.summary}</p>
            {sug.duplicates.length > 0 && (
              <div className="dup">
                <b>Possible duplicates</b>
                {sug.duplicates.map((d) => <div key={d.id}>#{d.id} {d.title} <span className="muted">({Math.round(d.score * 100)}% similar)</span></div>)}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

function BugRow({ bug, onChange }) {
  const [editing, setEditing] = useState(false);
  const [e, setE] = useState({ severity: bug.ai.severity, priority: bug.ai.priority, category: bug.ai.category });
  const shown = bug.final.severity ? bug.final : bug.ai;
  async function act(body) { await api.review(bug.id, body); setEditing(false); onChange(); }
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
      {bug.review_status === "pending" && !editing && (
        <div className="actions">
          <button onClick={() => act({ action: "accept" })}>Accept AI suggestion</button>
          <button className="secondary" onClick={() => setEditing(true)}>Edit</button>
        </div>
      )}
      {editing && (
        <div className="actions">
          <select value={e.severity} onChange={(x) => setE({ ...e, severity: x.target.value })}>{SEVERITIES.map((s) => <option key={s}>{s}</option>)}</select>
          <select value={e.priority} onChange={(x) => setE({ ...e, priority: x.target.value })}>{PRIORITIES.map((s) => <option key={s}>{s}</option>)}</select>
          <select value={e.category} onChange={(x) => setE({ ...e, category: x.target.value })}>{CATEGORIES.map((s) => <option key={s}>{s}</option>)}</select>
          <button onClick={() => act({ action: "edit", ...e })}>Save decision</button>
          <button className="secondary" onClick={() => setEditing(false)}>Cancel</button>
        </div>
      )}
      <div className="actions small">
        Status:
        <select value={bug.status} onChange={async (x) => { await api.setStatus(bug.id, x.target.value); onChange(); }}>
          {["Open", "Resolved", "Closed"].map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
    </div>
  );
}

function BugList({ refreshKey, onChange }) {
  const [bugs, setBugs] = useState([]);
  const [q, setQ] = useState("");
  const [review, setReview] = useState("");
  const [severity, setSeverity] = useState("");
  const load = useCallback(() => {
    const p = {}; if (q) p.q = q; if (review) p.review = review; if (severity) p.severity = severity;
    api.list(p).then(setBugs);
  }, [q, review, severity]);
  useEffect(() => { load(); }, [load, refreshKey]);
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
      {bugs.length === 0 && <p className="muted">No bugs found.</p>}
      {bugs.map((b) => <BugRow key={b.id} bug={b} onChange={onChange} />)}
    </>
  );
}

export default function App() {
  const [tab, setTab] = useState("review");
  const [key, setKey] = useState(0);
  const [flash, setFlash] = useState("");
  const bump = () => setKey((k) => k + 1);
  return (
    <div className="app">
      <header><h1>QA Assistant · AI Bug Triage</h1><span className="muted">Bug Busters1 · DEPI</span></header>
      <Dashboard refreshKey={key} />
      <nav>
        <button className={tab === "submit" ? "tab on" : "tab"} onClick={() => setTab("submit")}>Submit bug</button>
        <button className={tab === "review" ? "tab on" : "tab"} onClick={() => setTab("review")}>Review bugs</button>
      </nav>
      {flash && <div className="flash">{flash}</div>}
      {tab === "submit"
        ? <SubmitForm onCreated={(b) => { bump(); setFlash(`Bug #${b.id} created. AI suggested ${b.ai.severity} / ${b.ai.priority} / ${b.ai.category}.` + (b.duplicates.length ? " Possible duplicate found!" : "")); setTab("review"); }} />
        : <BugList refreshKey={key} onChange={() => { setFlash(""); bump(); }} />}
    </div>
  );
}
