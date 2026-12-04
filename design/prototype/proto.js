/* QA Assistant clickable prototype.
   Modes:  index.html                  interactive prototype (starts at Login)
           index.html?frame=<id>       one screen, no prototype chrome (used for PNG export)
           index.html?print=1          every screen, desktop and mobile, one page each (used for PDF export) */
(function () {
  "use strict";
  const D = window.QA_DATA;
  const SEV = ["Critical", "High", "Medium", "Low"];
  const PRI = ["P1", "P2", "P3", "P4"];
  const CATS = ["Functional", "API", "Security", "Performance", "UI/UX", "Compatibility", "Localization", "Deployment"];
  const STATUSES = ["Open", "Resolved", "Closed"];
  const REVIEWS = ["pending", "accepted", "edited"];
  const TEAM = { Functional: "Backend Team", API: "Backend Team", Security: "Security Team", Performance: "Backend Team", "UI/UX": "Frontend Team", Compatibility: "Frontend Team", Localization: "Frontend Team", Deployment: "DevOps Team" };
  const S2P = { Critical: "P1", High: "P2", Medium: "P3", Low: "P4" };
  const ROLES = ["QA Engineer", "QA Team Leader", "Software Developer", "Project Manager", "Admin"];
  const RESULTS = ["Pass", "Fail", "Blocked"];
  const C = {
    status: { Open: "#3b5bdb", Resolved: "#2f9e44", Closed: "#868e96" },
    severity: { Critical: "#d6336c", High: "#f76707", Medium: "#f59f00", Low: "#2f9e44" },
    priority: { P1: "#212529", P2: "#495057", P3: "#868e96", P4: "#ced4da" },
    review: { pending: "#f59f00", accepted: "#2f9e44", edited: "#1c7ed6" },
    accent: "#3b5bdb", dup: "#f76707", muted: "#dee2e6", other: "#adb5bd",
  };
  const REVIEW_LABEL = { pending: "Pending review", accepted: "Accepted as suggested", edited: "Edited by reviewer" };

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const fmtDay = (iso) => new Date(iso + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  const fmtDate = (iso) => (iso ? new Date(iso + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }) : "–");
  const initials = (n) => n.split(" ").map((p) => p[0]).join("").slice(0, 2);
  const emptyForm = () => ({ title: "", description: "", steps: "", expected: "", actual: "", environment: "", reporter: "" });
  const eff = (b, f) => (b.final && b.final[f]) || b.ai[f];

  /* ------------------------------------------------------------------ state */
  let S;
  function freshState(over) {
    return Object.assign({
      route: "#/login", authShell: true, user: clone(D.users[0]),
      bugs: clone(D.bugs), tcs: clone(D.testCases), users: clone(D.users),
      analyticsOpen: true, offline: false, days: 30,
      editing: null, edit: {}, filters: { q: "", review: "", severity: "" },
      form: emptyForm(), sug: null, sim: false, submitErr: "", busy: false, flash: "",
      menu: false, login: { email: "", password: "" }, loginErr: false, reg: { name: "", email: "", password: "", confirm: "" }, regErr: "", regDone: false,
      tcFilter: "", tcDraft: null, tcSaved: false, addBug: "", profile: null, profileSaved: false, usersSaved: false,
    }, over || {});
  }

  /* ------------------------------------------------------------- analytics */
  function counts(values, known) {
    const t = {}; values.forEach((v) => { t[v] = (t[v] || 0) + 1; });
    const rows = known.map((k) => { const n = t[k] || 0; delete t[k]; return { key: k, count: n }; });
    return rows.concat(Object.keys(t).map((k) => ({ key: k, count: t[k] })));
  }
  function compute(bugs, days) {
    const total = bugs.length;
    const reviewed = bugs.filter((b) => b.review !== "pending");
    const rc = { pending: 0, accepted: 0, edited: 0 }; bugs.forEach((b) => { rc[b.review]++; });
    const end = new Date(D.today + "T00:00:00Z");
    const series = [];
    for (let i = days - 1; i >= 0; i--) {
      const d = new Date(end.getTime() - i * 864e5).toISOString().slice(0, 10);
      series.push({ date: d, count: bugs.filter((b) => b.created === d).length });
    }
    const inWindow = series.reduce((s, p) => s + p.count, 0);
    const matrix = SEV.map((ai) => ({ ai, human: SEV.map((h) => reviewed.filter((b) => b.ai.severity === ai && b.final.severity === h).length) }));
    const agree = (f) => reviewed.filter((b) => b.ai[f] === b.final[f]).length;
    const rate = (n) => (reviewed.length ? Math.round((1000 * n) / reviewed.length) / 10 : null);
    const buckets = Array.from({ length: 10 }, (_, i) => ({ label: `${i * 10}–${i * 10 + 10}%`, min: i / 10, total: 0, pending: 0, accepted: 0, edited: 0 }));
    const confs = bugs.map((b) => b.ai.confidence);
    bugs.forEach((b) => { const k = buckets[Math.min(9, Math.floor(b.ai.confidence * 10))]; k.total++; k[b.review]++; });
    const sorted = confs.slice().sort((a, b) => a - b);
    const median = sorted.length ? (sorted.length % 2 ? sorted[(sorted.length - 1) / 2] : (sorted[sorted.length / 2 - 1] + sorted[sorted.length / 2]) / 2) : null;
    const flagged = bugs.filter((b) => b.duplicates.length);
    const scores = flagged.flatMap((b) => b.duplicates.map((d) => d.score));
    const edges = [0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0];
    const dupBuckets = edges.slice(0, -1).map((lo, i) => ({ label: `${Math.round(lo * 100)}–${Math.round(edges[i + 1] * 100)}%`, count: scores.filter((s) => s >= lo && (s < edges[i + 1] || (i === 5 && s <= 1))).length }));
    return {
      total,
      status: counts(bugs.map((b) => b.status), STATUSES),
      severity: counts(bugs.map((b) => eff(b, "severity")), SEV),
      priority: counts(bugs.map((b) => eff(b, "priority")), PRI),
      category: counts(bugs.map((b) => eff(b, "category")), CATS),
      funnel: { total, pending: rc.pending, accepted: rc.accepted, edited: rc.edited, reviewed: reviewed.length, rate: rate(rc.accepted) },
      created: { days, start: series[0].date, end: D.today, inWindow, outside: total - inWindow, series },
      agreement: { reviewed: reviewed.length, rate: rate(agree("severity")), priority: rate(agree("priority")), category: rate(agree("category")), matrix },
      confidence: { count: confs.length, average: confs.length ? confs.reduce((a, b) => a + b, 0) / confs.length : null, median, buckets },
      duplicates: { total, flagged: flagged.length, notFlagged: total - flagged.length, rate: total ? (100 * flagged.length) / total : null, links: scores.length, threshold: 0.45, buckets: dupBuckets },
    };
  }

  /* ---------------------------------------------------------------- charts */
  const card = (title, sub, span, body, action = "") =>
    `<section class="card an-card span${span}"><div class="an-head"><div><h3>${title}</h3>${sub ? `<p class="muted an-sub">${sub}</p>` : ""}</div>${action}</div>${body}</section>`;
  const empty = (t) => `<p class="an-empty">${t}</p>`;
  const legend = (items) => `<ul class="an-legend">${items.map((i) => `<li><i style="background:${i.color}"></i><span>${esc(i.label)}</span><b>${i.value}</b></li>`).join("")}</ul>`;

  function donut(rows, total, center) {
    const r = 52, c = 2 * Math.PI * r; let off = 0;
    const segs = rows.filter((x) => x.count > 0).map((x) => {
      const len = (x.count / total) * c;
      const s = `<circle cx="70" cy="70" r="${r}" fill="none" stroke="${x.color}" stroke-width="20" stroke-dasharray="${len.toFixed(2)} ${(c - len).toFixed(2)}" stroke-dashoffset="${(-off).toFixed(2)}" transform="rotate(-90 70 70)"><title>${esc(x.label || x.key)}: ${x.count}</title></circle>`;
      off += len; return s;
    }).join("");
    return `<div class="an-donut"><svg viewBox="0 0 140 140" role="img" aria-label="${esc(rows.map((x) => `${x.label || x.key}: ${x.count}`).join(", "))}"><circle cx="70" cy="70" r="${r}" fill="none" stroke="${C.muted}" stroke-width="20"/>${segs}<text x="70" y="68" text-anchor="middle" class="an-donut-num">${center.value}</text><text x="70" y="86" text-anchor="middle" class="an-donut-label">${center.label}</text></svg>${legend(rows.map((x) => ({ label: x.label || x.key, color: x.color, value: `${x.count} · ${pct(x.count, total)}%` })))}</div>`;
  }
  function bars(items, H = 170) {
    const W = 360, top = 18, bottom = 26, band = W / items.length, max = Math.max(1, ...items.map((i) => i.count)), bw = Math.min(46, band * 0.62);
    return `<svg viewBox="0 0 ${W} ${H}" class="an-svg" role="img" aria-label="${esc(items.map((i) => `${i.label || i.key} ${i.count}`).join(", "))}"><line x1="0" x2="${W}" y1="${H - bottom}" y2="${H - bottom}" class="an-axis"/>${items.map((it, i) => {
      const h = ((H - top - bottom) * it.count) / max, x = i * band + (band - bw) / 2;
      return `<rect x="${x}" y="${H - bottom - h}" width="${bw}" height="${Math.max(h, it.count ? 2 : 0)}" rx="3" fill="${it.color}"><title>${esc(it.label || it.key)}: ${it.count}</title></rect><text x="${x + bw / 2}" y="${H - bottom - h - 5}" text-anchor="middle" class="an-val">${it.count}</text><text x="${x + bw / 2}" y="${H - 8}" text-anchor="middle" class="an-tick">${esc(it.label || it.key)}</text>`;
    }).join("")}</svg>`;
  }
  function hbars(rows, total) {
    const max = Math.max(1, ...rows.map((r) => r.count));
    return `<div class="an-hbars">${rows.map((r) => `<div class="an-hrow" title="${esc(r.key)}: ${r.count} (${pct(r.count, total)}%)"><span class="an-hlabel">${esc(r.key)}</span><span class="an-track"><span style="width:${(100 * r.count) / max}%;background:${C.accent}"></span></span><b>${r.count}</b></div>`).join("")}</div>`;
  }
  function columns(series) {
    const W = 720, H = 170, left = 28, right = 6, top = 12, bottom = 24, n = series.length, max = Math.max(1, ...series.map((p) => p.count));
    const band = (W - left - right) / n, bw = Math.max(1.5, Math.min(18, band * 0.7)), cx = (i) => left + band * i + band / 2, y = (v) => top + (H - top - bottom) * (1 - v / max);
    const ticks = [...new Set([0, Math.round(max / 2), max])], li = [...new Set([0, Math.floor((n - 1) / 2), n - 1])];
    return `<svg viewBox="0 0 ${W} ${H}" class="an-svg" role="img" aria-label="Bugs created per day">${ticks.map((t) => `<line x1="${left}" x2="${W - right}" y1="${y(t)}" y2="${y(t)}" class="${t ? "an-grid-line" : "an-axis"}"/><text x="${left - 6}" y="${y(t) + 4}" text-anchor="end" class="an-tick">${t}</text>`).join("")}${series.map((p, i) => (p.count ? `<rect x="${cx(i) - bw / 2}" y="${y(p.count)}" width="${bw}" height="${y(0) - y(p.count)}" rx="2" fill="${C.accent}"><title>${fmtDay(p.date)}: ${plural(p.count, "bug")}</title></rect>` : "")).join("")}${li.map((i) => `<text x="${cx(i)}" y="${H - 6}" text-anchor="${i === 0 ? "start" : i === n - 1 ? "end" : "middle"}" class="an-tick">${fmtDay(series[i].date)}</text>`).join("")}</svg>`;
  }
  function funnel(f) {
    const st = [["Submitted", f.total, C.accent], ["Reviewed by a person", f.reviewed, "#5c7cfa"], [REVIEW_LABEL.accepted, f.accepted, C.review.accepted], [REVIEW_LABEL.edited, f.edited, C.review.edited]];
    return `<div class="an-funnel">${st.map(([l, v, c]) => `<div class="an-stage"><div class="an-stage-bar" style="width:${Math.max(pct(v, f.total), v ? 4 : 0)}%;background:${c}"></div><span class="an-stage-label">${l}</span><b>${v}<small> · ${pct(v, f.total)}%</small></b></div>`).join("")}</div><p class="muted an-note">${plural(f.pending, "bug")} still pending review.${f.rate != null ? ` Acceptance rate ${f.rate}% of reviewed bugs.` : ""}</p>`;
  }
  function matrix(a) {
    const max = Math.max(1, ...a.matrix.flatMap((r) => r.human));
    const kpi = (v, l) => `<div><b>${v == null ? "–" : v + "%"}</b><span>${l}</span></div>`;
    return `<div class="an-kpis">${kpi(a.rate, "Severity agreement")}${kpi(a.priority, "Priority agreement")}${kpi(a.category, "Category agreement")}</div><div class="table-wrap"><table class="an-matrix"><caption class="muted">Rows: AI suggested severity · Columns: reviewer's final severity</caption><thead><tr><th>AI ↓ / Human →</th>${SEV.map((s) => `<th>${s}</th>`).join("")}</tr></thead><tbody>${a.matrix.map((r) => `<tr><th>${r.ai}</th>${r.human.map((v, j) => `<td class="${SEV[j] === r.ai ? "diag" : ""}" style="${v ? `background:rgba(59,91,219,${(0.1 + (0.55 * v) / max).toFixed(2)})` : ""}">${v}</td>`).join("")}</tr>`).join("")}</tbody></table></div><p class="muted an-note">Based on ${plural(a.reviewed, "reviewed bug")}. The diagonal is where the reviewer kept the AI's severity. This measures agreement with reviewers, not AI accuracy.</p>`;
  }
  function confidence(c) {
    const W = 360, H = 170, top = 18, bottom = 26, band = W / 10, bw = band * 0.7, max = Math.max(1, ...c.buckets.map((b) => b.total)), order = ["accepted", "edited", "pending"];
    const svg = `<svg viewBox="0 0 ${W} ${H}" class="an-svg" role="img" aria-label="AI confidence distribution"><line x1="0" x2="${W}" y1="${H - bottom}" y2="${H - bottom}" class="an-axis"/>${c.buckets.map((b, i) => {
      let yc = H - bottom; const x = i * band + (band - bw) / 2;
      const rects = order.map((k) => { if (!b[k]) return ""; const h = ((H - top - bottom) * b[k]) / max; yc -= h; return `<rect x="${x}" y="${yc}" width="${bw}" height="${h}" fill="${C.review[k]}"><title>Confidence ${b.label}: ${b[k]} ${REVIEW_LABEL[k].toLowerCase()}</title></rect>`; }).join("");
      return rects + (b.total ? `<text x="${x + bw / 2}" y="${yc - 5}" text-anchor="middle" class="an-val">${b.total}</text>` : "") + `<text x="${x + bw / 2}" y="${H - 8}" text-anchor="middle" class="an-tick">${Math.round(b.min * 100)}</text>`;
    }).join("")}</svg>`;
    return `${svg}<p class="muted an-axis-caption">AI confidence, % (bucket start)</p>${legend(order.map((k) => ({ label: REVIEW_LABEL[k], color: C.review[k], value: c.buckets.reduce((s, b) => s + b[k], 0) })))}<p class="muted an-note">Average ${Math.round(c.average * 100)}% · median ${Math.round(c.median * 100)}%.</p>`;
  }
  function duplicates(d) {
    return donut([{ key: "f", label: "Flagged", count: d.flagged, color: C.dup }, { key: "n", label: "Not flagged", count: d.notFlagged, color: C.muted }], d.total, { value: `${Math.round(d.rate)}%`, label: "flagged" }) +
      (d.links ? `<p class="an-mini-title">Similarity of ${plural(d.links, "flagged match")}</p>${bars(d.buckets.map((b) => ({ key: b.label, label: b.label.replace("%", ""), count: b.count, color: C.dup })), 130)}` : empty("No duplicate matches flagged yet.")) +
      `<p class="muted an-note">Matches are recorded when a bug is created (threshold ${Math.round(d.threshold * 100)}%) and are never confirmed, so this is not a precision figure.</p>`;
  }
  function analytics() {
    const head = `<div class="an-bar"><h2>Analytics</h2><button class="secondary an-toggle" data-act="toggle-analytics" aria-expanded="${S.analyticsOpen}">${S.analyticsOpen ? "Hide charts" : "Show charts"}</button></div>`;
    if (!S.analyticsOpen) return `<div class="an">${head}</div>`;
    if (S.offline) return `<div class="an">${head}<p class="card error" role="alert">Could not load analytics. Check that the backend is running.</p></div>`;
    const a = compute(S.bugs, S.days), t = a.created, none = "No bugs yet. Charts appear once bugs are submitted.", tot = a.total;
    const col = (rows, pal) => rows.map((r) => Object.assign({}, r, { color: pal[r.key] || C.other }));
    const daysSel = `<select class="an-select" data-model="days" aria-label="Time range">${[7, 30, 90].map((d) => `<option value="${d}" ${S.days === d ? "selected" : ""}>Last ${d} days</option>`).join("")}</select>`;
    const sub = "Reviewer's value, or the AI's while pending";
    return `<div class="an">${head}<div class="an-grid">
      ${card("Bug status", "Current lifecycle status", 2, tot ? donut(col(a.status, C.status), tot, { value: tot, label: "bugs" }) : empty(none))}
      ${card("Severity", sub, 2, tot ? bars(col(a.severity, C.severity)) : empty(none))}
      ${card("Priority", sub, 2, tot ? bars(col(a.priority, C.priority)) : empty(none))}
      ${card("Bugs created over time", `Per day (UTC), ${fmtDay(t.start)} – ${fmtDay(t.end)}`, 6, t.inWindow ? `${columns(t.series)}<p class="muted an-note">${plural(t.inWindow, "bug")} in this range${t.outside ? `; ${t.outside} older not shown` : ""}.</p>` : empty(tot ? `No bugs were created in the last ${S.days} days (${tot} older).` : none), daysSel)}
      ${card("Category", sub, 2, tot ? hbars(a.category, tot) : empty(none))}
      ${card("Review funnel", "What happened to the AI suggestions", 2, tot ? funnel(a.funnel) : empty(none))}
      ${card("Duplicate detection", "Bugs flagged as possible duplicates", 2, tot ? duplicates(a.duplicates) : empty(none))}
      ${card("AI vs human agreement (severity)", "How often reviewers kept the AI's suggestion. Agreement, not accuracy.", 3, a.agreement.reviewed ? matrix(a.agreement) : empty("No reviewed bugs yet. Agreement appears after the first accept or edit."))}
      ${card("AI confidence", "Model confidence per bug, split by review outcome", 3, a.confidence.count ? confidence(a.confidence) : empty(none))}
    </div></div>`;
  }

  /* ---------------------------------------------------------------- shell */
  const badge = (cls, text) => `<span class="badge b-${cls}">${esc(text)}</span>`;
  const sevChips = (v) => `${badge(v.severity, v.severity)} ${badge("prio", v.priority)} ${badge("cat", v.category)}`;
  function header() {
    const right = S.authShell
      ? `<div class="right rel"><button class="user-chip" data-act="menu" aria-haspopup="menu" aria-expanded="${S.menu}"><span class="avatar">${initials(S.user.name)}</span>${esc(S.user.name)} <span class="role">· ${esc(S.user.role)}</span></button>${S.menu ? `<div class="menu" role="menu"><button data-act="nav:#/profile" role="menuitem">My profile</button>${S.user.role === "Admin" ? `<button data-act="nav:#/users" role="menuitem">Manage users</button>` : ""}<hr><button data-act="signout" role="menuitem">Sign out</button></div>` : ""}</div>`
      : `<span class="muted">Bug Busters1 · DEPI</span>`;
    return `<header class="app-header"><h1>QA Assistant · AI Bug Triage</h1>${right}</header>`;
  }
  function stats() {
    if (S.offline) return "";
    const b = S.bugs, rev = b.filter((x) => x.review !== "pending"), acc = rev.filter((x) => x.review === "accepted").length;
    const tile = (v, l) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`;
    return `<div class="stats">${tile(b.length, "Total bugs")}${tile(b.filter((x) => x.status === "Open").length, "Open")}${tile(b.length - rev.length, "Pending review")}${tile(b.filter((x) => eff(x, "severity") === "Critical").length, "Critical")}${tile(rev.length ? Math.round((1000 * acc) / rev.length) / 10 + "%" : "-", "AI acceptance rate")}</div>`;
  }
  function tabs(active) {
    const t = (r, l, extra = "") => `<button class="tab ${active === r ? "on" : ""}" data-act="nav:#/${r}">${l}${extra}</button>`;
    return `<nav class="tabs" aria-label="Main">${t("submit", "Submit bug")}${t("review", "Review bugs")}${S.authShell ? t("test-cases", "Test cases") : ""}</nav>`;
  }
  // Design annotation for screens that are documented but not built. Rendered as a bar above the
  // screen by renderFrame so it never covers the UI.
  const plannedTag = (txt) => { S._planned = txt; return ""; };

  /* --------------------------------------------------------------- screens */
  function homeView(tab) {
    return `${header()}${stats()}${analytics()}${tabs(tab)}${S.flash ? `<div class="flash" role="status">${esc(S.flash)}</div>` : ""}${tab === "submit" ? submitView() : reviewView()}`;
  }

  function simulate(f) {
    const text = `${f.title} ${f.title} ${f.description} ${f.steps} ${f.actual}`.toLowerCase();
    const rules = [["Security", ["injection", "xss", "plain text", "token", "session", "permission", "authorization", "csrf"]], ["Deployment", ["docker", "deploy", "pipeline", "container", "ssl", "staging", "migration"]], ["Performance", ["slow", "seconds", "timeout", "memory", "cpu", "takes"]], ["Localization", ["arabic", "translation", "locale", "right-to-left", "date format"]], ["Compatibility", ["safari", "firefox", "android", "iphone", "browser", "internet explorer"]], ["API", ["api", "endpoint", "status code", "json", "payload", "500"]], ["UI/UX", ["button", "layout", "overlap", "color", "typo", "misaligned", "cut off", "label"]]];
    let category = "Functional", hits = 0;
    for (const [cat, words] of rules) { const h = words.filter((w) => text.includes(w)).length; if (h > hits) { hits = h; category = cat; } }
    const base = { Security: "High", Deployment: "High", Performance: "Medium", Localization: "Medium", Compatibility: "Medium", API: "High", "UI/UX": "Low", Functional: "High" };
    let severity = base[category];
    if (["crash", "data loss", "corrupt", "injection", "bypass", "plain text", "charged twice", "expired"].some((w) => text.includes(w))) severity = "Critical";
    const first = (f.description.trim().split(/(?<=[.!?])\s+/)[0] || "").trim();
    const words = (s) => new Set(s.toLowerCase().match(/[a-z0-9]{3,}/g) || []);
    const mine = words(`${f.title} ${f.description}`);
    const dups = S.bugs.map((b) => { const o = words(`${b.title} ${b.description}`); const inter = [...mine].filter((w) => o.has(w)).length; return { id: b.id, title: b.title, score: Math.round((100 * inter) / Math.sqrt(mine.size * o.size || 1)) / 100 }; })
      .filter((d) => d.score >= 0.45).sort((a, b) => b.score - a.score).slice(0, 3);
    return { severity, priority: S2P[severity], category, summary: (first && !f.title.toLowerCase().includes(first.toLowerCase()) ? `${f.title.trim()}. ${first}` : f.title.trim()).slice(0, 240), assignee: TEAM[category], confidence: Math.min(0.85, 0.62 + 0.05 * hits), source: "local-ml", duplicates: dups };
  }
  function submitView() {
    const f = S.form, valid = f.title.trim().length >= 3 && f.description.trim().length >= 3, s = S.sug;
    const inp = (k, label, ph = "", req = false) => `<label>${label}${req ? ' <span class="req">*</span>' : ""}<input data-model="form.${k}" value="${esc(f[k])}" ${ph ? `placeholder="${esc(ph)}"` : ""}></label>`;
    const ta = (k, label, ph = "", req = false) => `<label>${label}${req ? ' <span class="req">*</span>' : ""}<textarea rows="3" data-model="form.${k}" ${ph ? `placeholder="${esc(ph)}"` : ""}>${esc(f[k])}</textarea></label>`;
    return `<div class="grid2"><form class="card" data-form="submit"><h2>Report a bug</h2>
      ${inp("title", "Title", "Short summary of the problem", true)}${ta("description", "Description", "What happened, and where", true)}${ta("steps", "Steps to reproduce", "1. Open … 2. Click …")}
      <div class="row">${inp("expected", "Expected result")}${inp("actual", "Actual result")}</div>
      <div class="row">${inp("environment", "Environment", "Chrome 131 / Windows 11")}${inp("reporter", "Reporter")}</div>
      ${S.submitErr ? `<p class="alert-error" role="alert">${esc(S.submitErr)}</p>` : ""}
      <button type="submit" ${!valid || S.busy ? "disabled" : ""}>${S.busy ? '<span class="spinner"></span>Submitting…' : "Submit bug"}</button>
      ${!valid ? `<span class="help">Title and description need at least 3 characters each.</span>` : ""}
    </form>
    <div class="card" aria-live="polite"><h2>AI suggestion (live)</h2>${!s ? `<p class="muted">Start typing a title and description to see the AI triage.</p>` : `
      <div class="chips">${sevChips(s)}</div>
      <p class="muted">Confidence ${Math.round(s.confidence * 100)}% · Suggested owner: ${esc(s.assignee)}</p>
      <p><b>Summary:</b> ${esc(s.summary)}</p>
      ${s.duplicates.length ? `<div class="dup"><b>Possible duplicates</b>${s.duplicates.map((d) => `<div>#${d.id} ${esc(d.title)} <span class="muted">(${Math.round(d.score * 100)}% similar)</span></div>`).join("")}</div>` : ""}
      ${S.sim ? `<p class="sim-note">Prototype: suggestion simulated with keyword rules. The app uses its trained model.</p>` : ""}`}
    </div></div>`;
  }
  function filteredBugs() {
    const { q, review, severity } = S.filters, ql = q.toLowerCase();
    return S.bugs.filter((b) => (!ql || b.title.toLowerCase().includes(ql) || b.description.toLowerCase().includes(ql)) && (!review || b.review === review) && (!severity || eff(b, "severity") === severity)).sort((a, b) => b.id - a.id);
  }
  function bugCard(b) {
    const shown = b.final.severity ? b.final : b.ai, editing = S.editing === b.id;
    const title = S.authShell ? `<a href="#/bug/${b.id}">#${b.id} ${esc(b.title)}</a>` : `#${b.id} ${esc(b.title)}`;
    const sel = (field, list) => `<select data-edit="${field}" aria-label="${field}">${list.map((v) => `<option ${S.edit[field] === v ? "selected" : ""}>${v}</option>`).join("")}</select>`;
    return `<article class="card"><div class="bughead"><h3>${title}</h3><span class="rev ${b.review}">${b.review}</span></div>
      <p class="muted">${esc(b.description)}</p>
      <div class="chips">${sevChips(shown)}${b.review === "edited" ? `<span class="muted">&nbsp;(AI said ${b.ai.severity}/${b.ai.priority}/${b.ai.category})</span>` : ""}</div>
      <p class="muted">AI summary: ${esc(b.ai.summary)} · Suggested owner: ${esc(b.ai.assignee)} · Confidence ${Math.round(b.ai.confidence * 100)}%</p>
      ${b.duplicates.length ? `<div class="dup"><b>⚠ Possible duplicate of:</b> ${b.duplicates.map((d) => `#${d.id} (${Math.round(d.score * 100)}%)`).join(", ")}</div>` : ""}
      ${b.review === "pending" && !editing ? `<div class="actions"><button data-act="accept:${b.id}">Accept AI suggestion</button><button class="secondary" data-act="edit:${b.id}">Edit</button></div>` : ""}
      ${editing ? `<div class="actions">${sel("severity", SEV)}${sel("priority", PRI)}${sel("category", CATS)}<button data-act="save:${b.id}">Save decision</button><button class="secondary" data-act="cancel">Cancel</button></div>` : ""}
      <div class="actions small">Status: <select data-status="${b.id}" aria-label="Status of bug ${b.id}">${STATUSES.map((s) => `<option ${b.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div></article>`;
  }
  function reviewView() {
    const f = S.filters;
    const filters = `<div class="filters"><input placeholder="Search bugs…" aria-label="Search bugs" data-model="filters.q" value="${esc(f.q)}"><select data-model="filters.review" aria-label="Review state"><option value="">All reviews</option>${REVIEWS.map((r) => `<option value="${r}" ${f.review === r ? "selected" : ""}>${r[0].toUpperCase() + r.slice(1)}</option>`).join("")}</select><select data-model="filters.severity" aria-label="Severity"><option value="">All severities</option>${SEV.map((s) => `<option ${f.severity === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>`;
    if (S.offline) return `${filters}<p class="alert-error" role="alert">Could not load bugs. Check that the backend is running, then reload the page.</p>`;
    const list = filteredBugs();
    const none = S.bugs.length ? `<div class="card an-empty">No bugs match “${esc(f.q || f.review || f.severity)}”. Clear the search or filters to see all ${plural(S.bugs.length, "bug")}.</div>` : `<div class="card an-empty">No bugs reported yet. Use Submit bug to report the first one.</div>`;
    return filters + (list.length ? list.map(bugCard).join("") : none);
  }

  function detailView(id) {
    const b = S.bugs.find((x) => x.id === Number(id));
    if (!b) return `${header()}${tabs("review")}<div class="card">Bug #${esc(id)} was not found.</div>`;
    const tcs = S.tcs.filter((t) => t.bugs.includes(b.id));
    const dl = (rows) => `<dl class="dl">${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v || '<span class="muted">Not provided</span>'}</dd>`).join("")}</dl>`;
    return `${plannedTag("NFR-19 bug detail")}${header()}${tabs("review")}
      <p class="crumb"><a href="#/review">Review bugs</a> / #${b.id}</p>
      <div class="card"><div class="bughead"><h2 style="margin:0">#${b.id} ${esc(b.title)}</h2><span class="rev ${b.review}">${b.review}</span></div>
        <div class="chips">${badge(b.status, b.status)} ${sevChips(b.final.severity ? b.final : b.ai)}</div>
        <p class="muted">Reported by ${esc(b.reporter)} on ${fmtDate(b.created)}</p>
        <div class="actions small">Status: <select data-status="${b.id}" aria-label="Status">${STATUSES.map((s) => `<option ${b.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div></div>
      <div class="grid2">
        <section class="card"><h3 style="margin-bottom:12px">Bug report</h3>${dl([["Description", esc(b.description)], ["Steps to reproduce", esc(b.steps)], ["Expected result", esc(b.expected)], ["Actual result", esc(b.actual)], ["Environment", esc(b.environment)]])}</section>
        <div>
          <section class="card"><h3 style="margin-bottom:12px">AI suggestion and review</h3>
            <div class="compare"><div><p class="label">AI suggested</p><div class="chips">${sevChips(b.ai)}</div><p class="muted">Confidence ${Math.round(b.ai.confidence * 100)}% · ${esc(b.ai.assignee)}</p></div>
            <div><p class="label">Final decision</p>${b.final.severity ? `<div class="chips">${sevChips(b.final)}</div><p class="muted">${b.review === "edited" ? "Edited" : "Accepted"} on ${fmtDate(b.reviewed)}</p>` : `<p class="muted">Not reviewed yet.</p>`}</div></div>
            <p style="margin-top:12px;font-size:14px"><b>AI summary:</b> ${esc(b.ai.summary)}</p>
            ${b.review === "pending" ? `<div class="actions"><button data-act="accept:${b.id}">Accept AI suggestion</button><button class="secondary" data-act="edit-detail:${b.id}">Edit</button></div>` : ""}
          </section>
          <section class="card"><h3 style="margin-bottom:8px">Possible duplicates</h3>${b.duplicates.length ? b.duplicates.map((d) => `<div class="dup">⚠ <a href="#/bug/${d.id}">#${d.id} ${esc(d.title)}</a> · ${Math.round(d.score * 100)}% similar</div>`).join("") : `<p class="muted">No similar bug was found when this bug was reported.</p>`}</section>
          <section class="card"><h3 style="margin-bottom:8px">Linked test cases</h3>${tcs.length ? tcs.map((t) => `<p style="font-size:14px"><a href="#/test-case/${t.id}">${t.id}</a> ${esc(t.title)} ${badge(t.result.replace(" ", ""), t.result)}</p>`).join("") : `<p class="muted">No test case is linked to this bug.</p>`}</section>
        </div>
      </div>`;
  }

  function loginView() {
    const l = S.login;
    return `${plannedTag("FR-AUTH-01 login")}<div class="auth"><div class="auth-card"><div class="auth-brand"><div class="logo">QA</div><h1 style="margin:0">QA Assistant</h1><p class="muted">AI bug triage · Bug Busters1</p></div>
      <form class="card" data-form="login" style="padding:24px"><h2>Sign in</h2>
        ${S.loginErr ? `<p class="alert-error" role="alert">The email or password is incorrect. Check both and try again.</p>` : ""}
        <label>Email<input type="email" autocomplete="username" data-model="login.email" value="${esc(l.email)}" placeholder="name@company.com"></label>
        <label class="${S.loginErr ? "field-error" : ""}">Password<input type="password" autocomplete="current-password" data-model="login.password" value="${esc(l.password)}"></label>
        <button type="submit" class="full">Sign in</button>
      </form><p class="auth-foot">New to the team? <a href="#/register" style="color:var(--color-primary)">Create an account</a></p></div></div>`;
  }
  function registerView() {
    const r = S.reg;
    if (S.regDone) return `${plannedTag("FR-AUTH-01 registration")}<div class="auth"><div class="auth-card"><div class="card" style="padding:24px"><h2>Account created</h2><p style="font-size:14px">Your account for <b>${esc(r.email)}</b> is ready. An administrator assigns your role, which decides the pages you can see.</p><button class="full" data-act="nav:#/login">Go to sign in</button></div></div></div>`;
    const f = (k, label, type, help) => `<label class="${S.regErr && k === "confirm" ? "field-error" : ""}">${label} <span class="req">*</span><input type="${type}" data-model="reg.${k}" value="${esc(r[k])}">${help ? `<span class="help">${help}</span>` : ""}${S.regErr && k === "confirm" ? `<span class="err">${esc(S.regErr)}</span>` : ""}</label>`;
    return `${plannedTag("FR-AUTH-01 registration")}<div class="auth"><div class="auth-card"><div class="auth-brand"><div class="logo">QA</div><h1 style="margin:0">Create your account</h1><p class="muted">QA Assistant · Bug Busters1</p></div>
      <form class="card" data-form="register" style="padding:24px">${f("name", "Full name", "text")}${f("email", "Work email", "email")}${f("password", "Password", "password", "At least 8 characters.")}${f("confirm", "Confirm password", "password")}
        <button type="submit" class="full">Create account</button><span class="help" style="text-align:center">An administrator assigns your role after sign-up (FR-AUTH-02).</span></form>
      <p class="auth-foot">Already have an account? <a href="#/login" style="color:var(--color-primary)">Sign in</a></p></div></div>`;
  }
  function profileView() {
    const p = S.profile || (S.profile = { name: S.user.name, email: S.user.email });
    return `${plannedTag("FR-AUTH-03 profile")}${header()}${tabs("")}
      <div class="grid2"><form class="card" data-form="profile"><h2>My profile</h2>
        ${S.profileSaved ? `<div class="flash" role="status">Profile saved.</div>` : ""}
        <label>Full name<input data-model="profile.name" value="${esc(p.name)}"></label>
        <label>Email<input type="email" data-model="profile.email" value="${esc(p.email)}"></label>
        <div class="row"><label>Role<input value="${esc(S.user.role)}" disabled><span class="help">Set by an administrator.</span></label><label>Team<input value="${esc(S.user.team)}" disabled></label></div>
        <button type="submit">Save profile</button></form>
      <form class="card" data-form="password"><h2>Change password</h2>
        <label>Current password<input type="password" autocomplete="current-password"></label>
        <label>New password<input type="password" autocomplete="new-password"><span class="help">At least 8 characters.</span></label>
        <label>Confirm new password<input type="password" autocomplete="new-password"></label>
        <button type="submit" class="secondary">Update password</button></form></div>`;
  }
  function testCasesView() {
    const list = S.tcs.filter((t) => !S.tcFilter || t.result === S.tcFilter);
    const n = (r) => S.tcs.filter((t) => t.result === r).length;
    return `${plannedTag("FR-TC-01..03 test cases")}${header()}${tabs("test-cases")}
      <div class="stats">${[["Test cases", S.tcs.length], ["Pass", n("Pass")], ["Fail", n("Fail")], ["Blocked", n("Blocked")], ["Not run", n("Not run")]].map(([l, v]) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`).join("")}</div>
      <div class="card"><div class="an-head"><div><h2 style="margin:0">Test cases</h2><p class="muted an-sub">Latest execution result for each case</p></div><div class="actions" style="margin:0"><select class="an-select" data-model="tcFilter" aria-label="Filter by result"><option value="">All results</option>${["Pass", "Fail", "Blocked", "Not run"].map((r) => `<option ${S.tcFilter === r ? "selected" : ""}>${r}</option>`).join("")}</select><button class="sm" data-act="tc-new">New test case</button></div></div>
      <div class="table-wrap"><table class="table stack"><thead><tr><th>ID</th><th>Title</th><th>Last result</th><th>Linked bugs</th><th>Last run</th></tr></thead><tbody>
      ${list.map((t) => `<tr><td data-label="ID"><a href="#/test-case/${t.id}">${t.id}</a></td><td data-label="Title">${esc(t.title)}</td><td data-label="Last result">${badge(t.result.replace(" ", ""), t.result)}</td><td data-label="Linked bugs">${t.bugs.length ? t.bugs.map((id) => `<a href="#/bug/${id}">#${id}</a>`).join(", ") : '<span class="muted">None</span>'}</td><td data-label="Last run" class="muted">${t.runOn ? `${fmtDate(t.runOn)} · ${esc(t.runBy)}` : "Never run"}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">No test case has this result.</td></tr>`}
      </tbody></table></div></div>`;
  }
  function testCaseView(id) {
    if (!S.tcDraft || S.tcDraft._for !== id) {
      const t = id === "new" ? { id: `TC-${String(S.tcs.length + 1).padStart(3, "0")}`, title: "", steps: "", expected: "", result: "Not run", runBy: null, runOn: null, bugs: [] } : S.tcs.find((x) => x.id === id);
      if (!t) return `${header()}${tabs("test-cases")}<div class="card">Test case ${esc(id)} was not found.</div>`;
      S.tcDraft = Object.assign(clone(t), { _for: id });
    }
    const t = S.tcDraft;
    const available = S.bugs.filter((b) => !t.bugs.includes(b.id));
    return `${plannedTag("FR-TC-01..03 test case")}${header()}${tabs("test-cases")}
      <p class="crumb"><a href="#/test-cases">Test cases</a> / ${t.id}</p>
      ${S.tcSaved ? `<div class="flash" role="status">${t.id} saved.</div>` : ""}
      <div class="grid2"><form class="card" data-form="tc"><h2>${id === "new" ? "New test case" : `${t.id} · Edit test case`}</h2>
        <label>Title <span class="req">*</span><input data-model="tcDraft.title" value="${esc(t.title)}"></label>
        <label>Test steps <span class="req">*</span><textarea rows="5" data-model="tcDraft.steps">${esc(t.steps)}</textarea></label>
        <label>Expected result <span class="req">*</span><textarea rows="3" data-model="tcDraft.expected">${esc(t.expected)}</textarea></label>
        <button type="submit">Save test case</button></form>
      <div><section class="card"><h3 style="margin-bottom:10px">Record execution result</h3>
          <div class="actions" role="radiogroup" aria-label="Result">${RESULTS.map((r) => `<button type="button" role="radio" aria-checked="${t.result === r}" class="${t.result === r ? "" : "secondary"}" data-act="tc-result:${r}">${r}</button>`).join("")}</div>
          <p class="muted" style="margin-top:10px">Last result: ${badge(t.result.replace(" ", ""), t.result)} ${t.runOn ? `on ${fmtDate(t.runOn)} by ${esc(t.runBy)}` : ""}</p></section>
        <section class="card"><h3 style="margin-bottom:10px">Linked bugs</h3>
          ${t.bugs.length ? t.bugs.map((bid) => { const b = S.bugs.find((x) => x.id === bid); return `<div class="bughead" style="align-items:center;padding:6px 0;border-bottom:1px solid #edf0f5"><span style="font-size:14px"><a href="#/bug/${bid}" style="color:var(--color-primary);font-weight:600;text-decoration:none">#${bid}</a> ${esc(b ? b.title : "")}</span><button class="link sm" data-act="tc-unlink:${bid}">Remove</button></div>`; }).join("") : `<p class="muted">No bug linked yet.</p>`}
          <div class="actions"><select data-model="addBug" aria-label="Bug to link" style="flex:1"><option value="">Choose a bug to link…</option>${available.map((b) => `<option value="${b.id}" ${String(S.addBug) === String(b.id) ? "selected" : ""}>#${b.id} ${esc(b.title)}</option>`).join("")}</select><button class="secondary" data-act="tc-link" ${S.addBug ? "" : "disabled"}>Link bug</button></div></section></div></div>`;
  }
  function usersView() {
    return `${plannedTag("Use case Manage Users · FR-AUTH-02")}${header()}${tabs("")}
      ${S.usersSaved ? `<div class="flash" role="status">Role updated. The change applies at the user's next sign-in.</div>` : ""}
      <div class="card"><div class="an-head"><div><h2 style="margin:0">Manage users</h2><p class="muted an-sub">Roles decide which pages and actions each person can use</p></div></div>
      <div class="table-wrap"><table class="table stack"><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Team</th><th>Account</th><th>Joined</th></tr></thead><tbody>
      ${S.users.map((u) => `<tr><td data-label="Name"><span style="display:inline-flex;align-items:center;gap:8px"><span class="avatar">${initials(u.name)}</span>${esc(u.name)}</span></td><td data-label="Email" class="muted">${esc(u.email)}</td><td data-label="Role"><select data-role="${u.id}" aria-label="Role of ${esc(u.name)}">${ROLES.map((r) => `<option ${u.role === r ? "selected" : ""}>${r}</option>`).join("")}</select></td><td data-label="Team">${esc(u.team)}</td><td data-label="Account"><button class="sm ${u.active ? "secondary" : ""}" data-act="toggle-user:${u.id}">${u.active ? "Deactivate" : "Activate"}</button> ${u.active ? "" : '<span class="muted" style="margin-left:6px">Inactive</span>'}</td><td data-label="Joined" class="muted">${fmtDate(u.joined)}</td></tr>`).join("")}
      </tbody></table></div></div>
      <div class="card"><h3 style="margin-bottom:10px">What each role can do</h3><div class="table-wrap"><table class="table"><tbody>${D.roles.map((r) => `<tr><td style="width:180px;font-weight:600">${r.role}</td><td>${r.does}</td></tr>`).join("")}</tbody></table></div></div>`;
  }

  function renderFrame() {
    S._planned = null;
    const html = renderPage();
    return (S._planned ? `<div class="planned">Planned screen, not built in the MVP · ${esc(S._planned)}</div>` : "") + html;
  }
  function renderPage() {
    const parts = S.route.replace(/^#\//, "").split("/"), page = parts[0] || "login", arg = parts[1];
    if (page === "login") return loginView();
    if (page === "register") return registerView();
    let body;
    if (page === "submit" || page === "review") body = homeView(page);
    else if (page === "bug") body = detailView(arg);
    else if (page === "profile") body = profileView();
    else if (page === "test-cases") body = testCasesView();
    else if (page === "test-case") body = testCaseView(arg);
    else if (page === "users") body = usersView();
    else body = homeView("review");
    return `<div class="app">${body}</div>`;
  }

  /* ---------------------------------------------------------------- frames */
  const base = { authShell: false };
  const FRAMES = [
    { id: "01-dashboard-analytics", group: "Implemented", title: "Dashboard and analytics", src: "FR-DASH-01..04 · UC View Dashboard & Reports", setup: () => freshState({ ...base, route: "#/review" }) },
    { id: "02-dashboard-empty", group: "Implemented", title: "Dashboard, no bugs yet", src: "Empty state", setup: () => freshState({ ...base, route: "#/review", bugs: [] }) },
    { id: "03-dashboard-offline", group: "Implemented", title: "Backend unreachable", src: "Error state", setup: () => freshState({ ...base, route: "#/review", offline: true }) },
    { id: "04-submit-bug", group: "Implemented", title: "Submit bug with live AI suggestion", src: "FR-BUG-01 · FR-AI-01..06 · UC Submit Bug Report", setup: () => freshState({ ...base, route: "#/submit", analyticsOpen: false, form: clone(D.submitExample.form), sug: clone(D.submitExample.suggestion) }) },
    { id: "05-submit-bug-error", group: "Implemented", title: "Submit bug, request failed", src: "Error state", setup: () => freshState({ ...base, route: "#/submit", analyticsOpen: false, form: clone(D.submitExample.form), sug: clone(D.submitExample.suggestion), submitErr: "The bug was not saved because the server did not respond. Your text is still here, so you can try again." }) },
    { id: "06-review-bugs", group: "Implemented", title: "Review bugs after submitting", src: "FR-BUG-02/03 · FR-REV-01/02 · UC Review AI Suggestions", setup: () => freshState({ ...base, route: "#/review", analyticsOpen: false, flash: "Bug #11 created. AI suggested High / P2 / Functional." }) },
    { id: "07-review-edit-decision", group: "Implemented", title: "Editing the AI suggestion", src: "FR-REV-01/02", setup: () => freshState({ ...base, route: "#/review", analyticsOpen: false, editing: 9, edit: { severity: "Critical", priority: "P1", category: "API" }, filters: { q: "", review: "pending", severity: "" } }) },
    { id: "08-review-no-results", group: "Implemented", title: "Search with no results", src: "FR-BUG-03 empty state", setup: () => freshState({ ...base, route: "#/review", analyticsOpen: false, filters: { q: "payment", review: "", severity: "" } }) },
    { id: "09-login", group: "Planned", title: "Sign in", src: "FR-AUTH-01 · UC Login · NFR-19", setup: () => freshState({ route: "#/login" }) },
    { id: "10-login-error", group: "Planned", title: "Sign in, wrong password", src: "FR-AUTH-01 error state", setup: () => freshState({ route: "#/login", loginErr: true, login: { email: "sara.adel@bugbusters.example", password: "••••••••" } }) },
    { id: "11-register", group: "Planned", title: "Create account", src: "FR-AUTH-01", setup: () => freshState({ route: "#/register", reg: { name: "Hana Ibrahim", email: "hana.ibrahim@bugbusters.example", password: "winter-quartz-42", confirm: "winter-quartz-24" }, regErr: "Passwords do not match." }) },
    { id: "12-bug-detail", group: "Planned", title: "Bug detail", src: "NFR-19 · UC Manage Bug Reports · FR-TC-03", setup: () => freshState({ route: "#/bug/2" }) },
    { id: "13-profile", group: "Planned", title: "My profile", src: "FR-AUTH-03", setup: () => freshState({ route: "#/profile" }) },
    { id: "14-test-cases", group: "Planned", title: "Test cases", src: "FR-TC-01..03", setup: () => freshState({ route: "#/test-cases" }) },
    { id: "15-test-case-edit", group: "Planned", title: "Test case, record result and link bugs", src: "FR-TC-01..03", setup: () => freshState({ route: "#/test-case/TC-001", addBug: "6" }) },
    { id: "16-manage-users", group: "Planned", title: "Manage users and roles", src: "UC Manage Users · FR-AUTH-02", setup: () => freshState({ route: "#/users", user: clone(D.users[5]), menu: false }) },
  ];
  window.QA_FRAMES = FRAMES.map(({ id, group, title, src }) => ({ id, group, title, src }));
  window.QA_KIT = { compute, donut, bars, hbars, columns, funnel, matrix, confidence, duplicates, colors: C };

  /* ------------------------------------------------------------- behaviour */
  const root = () => document.getElementById("frame");
  function render() {
    const a = document.activeElement, key = a && (a.dataset.model || a.dataset.edit), sel = a && "selectionStart" in a ? [a.selectionStart, a.selectionEnd] : null;
    root().innerHTML = renderFrame();
    if (key) {
      const el = root().querySelector(`[data-model="${key}"],[data-edit="${key}"]`);
      if (el) { el.focus(); if (sel && el.setSelectionRange) try { el.setSelectionRange(sel[0], sel[1]); } catch (e) { /* not a text field */ } }
    }
    const pick = document.getElementById("proto-screen");
    if (pick) pick.value = "";
  }
  function go(route) { S.menu = false; S.flash = route === S.route ? S.flash : ""; S.profileSaved = false; S.tcSaved = false; S.usersSaved = false; if (location.hash !== route) location.hash = route; else { S.route = route; render(); } }
  function setPath(path, value) { const ks = path.split("."); let o = S; while (ks.length > 1) o = o[ks.shift()]; o[ks[0]] = value; }
  let timer;
  function schedulePreview() {
    clearTimeout(timer);
    const f = S.form;
    if (f.title.trim().length < 3 || f.description.trim().length < 3) { S.sug = null; return; }
    timer = setTimeout(() => { S.sug = simulate(S.form); S.sim = true; render(); }, 500);
  }

  function onClick(e) {
    const el = e.target.closest("[data-act]");
    if (!el) { if (S.menu && !e.target.closest(".menu")) { S.menu = false; render(); } return; }
    const [act, arg] = el.dataset.act.split(/:(.+)/);
    const bug = (id) => S.bugs.find((b) => b.id === Number(id));
    switch (act) {
      case "nav": e.preventDefault(); go(arg); return;
      case "toggle-analytics": S.analyticsOpen = !S.analyticsOpen; break;
      case "menu": S.menu = !S.menu; break;
      case "signout": S.menu = false; S.login = { email: "", password: "" }; go("#/login"); return;
      case "accept": { const b = bug(arg); b.final = { severity: b.ai.severity, priority: b.ai.priority, category: b.ai.category }; b.review = "accepted"; b.reviewed = D.today; S.flash = ""; break; }
      case "edit": { const b = bug(arg); S.editing = b.id; S.edit = { severity: b.ai.severity, priority: b.ai.priority, category: b.ai.category }; break; }
      case "edit-detail": { const b = bug(arg); S.editing = b.id; S.edit = { severity: b.ai.severity, priority: b.ai.priority, category: b.ai.category }; S.filters = { q: "", review: "", severity: "" }; go("#/review"); return; }
      case "cancel": S.editing = null; break;
      case "save": { const b = bug(arg); b.final = Object.assign({}, S.edit); const same = b.final.severity === b.ai.severity && b.final.priority === b.ai.priority && b.final.category === b.ai.category; b.review = same ? "accepted" : "edited"; b.reviewed = D.today; S.editing = null; break; }
      case "tc-result": S.tcDraft.result = arg; S.tcDraft.runBy = S.user.name; S.tcDraft.runOn = D.today; S.tcSaved = false; break;
      case "tc-unlink": S.tcDraft.bugs = S.tcDraft.bugs.filter((b) => b !== Number(arg)); break;
      case "tc-link": if (S.addBug) { S.tcDraft.bugs.push(Number(S.addBug)); S.addBug = ""; } break;
      case "tc-new": go("#/test-case/new"); return;
      case "toggle-user": { const u = S.users.find((x) => x.id === Number(arg)); u.active = !u.active; break; }
      case "fill-example": S.form = clone(D.submitExample.form); S.sim = true; S.sug = simulate(S.form); go("#/submit"); return;
      case "reset": S = freshState({ route: S.route, user: S.user }); break;
      case "width": document.querySelector(".stage").classList.toggle("narrow"); return;
      default: return;
    }
    render();
  }
  function onInput(e) {
    const t = e.target;
    // Text fields and selects bound with data-model update on "input". Re-rendering on the "change"
    // that fires when focus leaves a field would break Tab navigation.
    if (e.type === "change" && (t.dataset.model || t.dataset.edit)) return;
    if (t.dataset.model) {
      const v = t.dataset.model === "days" ? Number(t.value) : t.value;
      setPath(t.dataset.model, v);
      if (t.dataset.model.startsWith("form.")) { S.submitErr = ""; schedulePreview(); }
      if (t.dataset.model.startsWith("login.")) S.loginErr = false;
      if (t.dataset.model.startsWith("reg.")) S.regErr = "";
      if (t.dataset.model.startsWith("profile.")) S.profileSaved = false;
      if (t.dataset.model.startsWith("tcDraft.")) S.tcSaved = false;
      render();
    } else if (t.dataset.edit) { S.edit[t.dataset.edit] = t.value; }
    else if (t.dataset.status && e.type === "change") { S.bugs.find((b) => b.id === Number(t.dataset.status)).status = t.value; render(); }
    else if (t.dataset.role && e.type === "change") { S.users.find((u) => u.id === Number(t.dataset.role)).role = t.value; S.usersSaved = true; render(); }
  }
  function onSubmit(e) {
    const form = e.target.dataset.form; if (!form) return;
    e.preventDefault();
    if (form === "login") { if (!S.login.email || !S.login.password) { S.loginErr = true; render(); return; } const u = S.users.find((x) => x.email === S.login.email.trim()); S.user = clone(u || D.users[0]); go("#/review"); return; }
    if (form === "register") { const r = S.reg; if (r.password.length < 8) { S.regErr = "Use at least 8 characters."; } else if (r.password !== r.confirm) { S.regErr = "Passwords do not match."; } else { S.regDone = true; } render(); return; }
    if (form === "profile") { S.user.name = S.profile.name; S.user.email = S.profile.email; S.profileSaved = true; render(); return; }
    if (form === "password") { S.profileSaved = true; render(); return; }
    if (form === "tc") { const t = S.tcDraft, i = S.tcs.findIndex((x) => x.id === t.id), rec = clone(t); delete rec._for; if (i >= 0) S.tcs[i] = rec; else S.tcs.push(rec); S.tcSaved = true; if (t._for === "new") { S.tcDraft._for = t.id; location.hash = `#/test-case/${t.id}`; } render(); return; }
    if (form === "submit") {
      S.busy = true; render();
      setTimeout(() => {
        const f = S.form, s = S.sug || simulate(f), id = Math.max(0, ...S.bugs.map((b) => b.id)) + 1;
        S.bugs.push(Object.assign({}, clone(f), { id, status: "Open", created: D.today, ai: { severity: s.severity, priority: s.priority, category: s.category, summary: s.summary, assignee: s.assignee, confidence: s.confidence, source: "local-ml" }, duplicates: s.duplicates, review: "pending", final: { severity: null, priority: null, category: null }, reviewed: null, reporter: f.reporter || S.user.name }));
        S.busy = false; S.form = emptyForm(); S.sug = null;
        S.flash = `Bug #${id} created. AI suggested ${s.severity} / ${s.priority} / ${s.category}.${s.duplicates.length ? " Possible duplicate found!" : ""}`;
        S.route = "#/review"; location.hash = "#/review"; render();
      }, 600);
    }
  }

  /* ----------------------------------------------------------------- boot */
  const params = new URLSearchParams(location.search);
  document.addEventListener("DOMContentLoaded", () => {
    if (!document.getElementById("frame")) return; // loaded as a library (design-system.html)
    if (params.get("print")) return printAll();
    const fid = params.get("frame");
    if (fid) {
      document.body.classList.add("frame-mode");
      const w = parseInt(params.get("w"), 10); // pins the frame width; headless browsers may enforce a wider minimum window
      if (w > 0) root().style.width = root().style.maxWidth = `${w}px`;
      const fr = FRAMES.find((f) => f.id === fid) || FRAMES[0];
      S = fr.setup(); document.title = `${fr.id} · QA Assistant`;
      root().innerHTML = renderFrame();
      return;
    }
    S = freshState({ route: location.hash || "#/login" });
    const pick = document.getElementById("proto-screen");
    pick.innerHTML = `<option value="">Jump to a screen…</option>` + ["Implemented", "Planned"].map((g) => `<optgroup label="${g === "Planned" ? "Planned (not built yet)" : "Implemented in the MVP"}">${FRAMES.filter((f) => f.group === g).map((f) => `<option value="${f.id}">${f.id.slice(0, 2)} ${f.title}</option>`).join("")}</optgroup>`).join("");
    pick.addEventListener("change", () => { const fr = FRAMES.find((f) => f.id === pick.value); if (!fr) return; S = fr.setup(); if (fr.group === "Implemented") S.authShell = true; location.hash = S.route; render(); });
    window.addEventListener("hashchange", () => { S.route = location.hash || "#/login"; S.menu = false; window.scrollTo(0, 0); render(); });
    document.addEventListener("click", onClick);
    document.addEventListener("input", onInput);
    document.addEventListener("change", onInput);
    document.addEventListener("submit", onSubmit);
    render();
  });

  function printAll() {
    document.body.classList.add("print-mode");
    const host = document.getElementById("print-host");
    const css = [];
    FRAMES.forEach((fr) => [["desktop", 1440], ["mobile", 390]].forEach(([kind, w]) => {
      S = fr.setup();
      const el = document.createElement("div");
      el.className = "frame print-frame"; el.style.width = w + "px";
      el.style.page = `p-${fr.id}-${kind}`;
      el.innerHTML = `<div class="print-label">${fr.id} · ${fr.title} · ${kind} ${w}px · ${fr.group}${fr.group === "Planned" ? " (not built yet)" : ""} · ${fr.src}</div>` + renderFrame();
      host.appendChild(el);
    }));
    // measured synchronously so the page sizes exist before a headless print starts
    host.querySelectorAll(".print-frame").forEach((el) => { css.push(`@page ${el.style.page} { size: ${el.offsetWidth}px ${Math.ceil(el.offsetHeight)}px; margin: 0; }`); });
    const st = document.createElement("style"); st.textContent = css.join("\n"); document.head.appendChild(st);
    window.QA_FRAME_SIZES = [...host.querySelectorAll(".print-frame")].map((el) => [el.style.page.replace(/^p-/, ""), el.offsetWidth, Math.ceil(el.offsetHeight)]);
  }
})();
