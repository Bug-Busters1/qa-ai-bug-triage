import React, { useEffect, useState } from "react";
import { api } from "./api.js";

// Colours follow the badges already used in the app (styles.css).
const COLORS = {
  status: { Open: "#3b5bdb", Resolved: "#2f9e44", Closed: "#868e96" },
  severity: { Critical: "#d6336c", High: "#f76707", Medium: "#f59f00", Low: "#2f9e44" },
  priority: { P1: "#212529", P2: "#495057", P3: "#868e96", P4: "#ced4da" },
  review: { pending: "#f59f00", accepted: "#2f9e44", edited: "#1c7ed6" },
  accent: "#3b5bdb",
  dup: "#f76707",
  muted: "#dee2e6",
  other: "#adb5bd",
};
const REVIEW_LABEL = { pending: "Pending review", accepted: "Accepted as suggested", edited: "Edited by reviewer" };
const pct = (part, whole) => (whole ? Math.round((100 * part) / whole) : 0);
const fmtDay = (iso) =>
  new Date(iso + "T00:00:00Z").toLocaleDateString(undefined, { month: "short", day: "numeric", timeZone: "UTC" });
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

function Card({ title, subtitle, span = 2, action, testid, children }) {
  return (
    <section className={`card an-card span${span}`} data-testid={testid}>
      <div className="an-head">
        <div>
          <h3>{title}</h3>
          {subtitle && <p className="muted an-sub">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

const Empty = ({ children }) => <p className="an-empty">{children}</p>;

function Legend({ items }) {
  return (
    <ul className="an-legend">
      {items.map((it) => (
        <li key={it.key}>
          <i style={{ background: it.color }} />
          <span>{it.label || it.key}</span>
          <b>{it.value}</b>
        </li>
      ))}
    </ul>
  );
}

function Donut({ rows, total, center }) {
  const r = 52, c = 2 * Math.PI * r;
  let offset = 0;
  return (
    <div className="an-donut">
      <svg viewBox="0 0 140 140" role="img" aria-label={rows.map((x) => `${x.key}: ${x.count}`).join(", ")}>
        <circle cx="70" cy="70" r={r} fill="none" stroke={COLORS.muted} strokeWidth="20" />
        {rows.filter((x) => x.count > 0).map((x) => {
          const len = (x.count / total) * c;
          const seg = (
            <circle key={x.key} cx="70" cy="70" r={r} fill="none" stroke={x.color} strokeWidth="20"
              strokeDasharray={`${len} ${c - len}`} strokeDashoffset={-offset} transform="rotate(-90 70 70)">
              <title>{`${x.key}: ${x.count} (${pct(x.count, total)}%)`}</title>
            </circle>
          );
          offset += len;
          return seg;
        })}
        <text x="70" y="68" textAnchor="middle" className="an-donut-num">{center.value}</text>
        <text x="70" y="86" textAnchor="middle" className="an-donut-label">{center.label}</text>
      </svg>
      <Legend items={rows.map((x) => ({ key: x.key, label: x.label, color: x.color,
        value: `${x.count} · ${pct(x.count, total)}%` }))} />
    </div>
  );
}

// Vertical bars; each item: {key, label?, count, color, title?}
function Bars({ items, height = 170, caption }) {
  const W = 360, top = 18, bottom = 26, H = height;
  const band = W / items.length;
  const max = Math.max(1, ...items.map((i) => i.count));
  const bw = Math.min(46, band * 0.62);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="an-svg" role="img"
      aria-label={(caption ? caption + ": " : "") + items.map((i) => `${i.label || i.key} ${i.count}`).join(", ")}>
      <line x1="0" x2={W} y1={H - bottom} y2={H - bottom} className="an-axis" />
      {items.map((it, idx) => {
        const h = ((H - top - bottom) * it.count) / max;
        const x = idx * band + (band - bw) / 2;
        return (
          <g key={it.key}>
            <rect x={x} y={H - bottom - h} width={bw} height={Math.max(h, it.count ? 2 : 0)} rx="3" fill={it.color}>
              <title>{it.title || `${it.label || it.key}: ${it.count}`}</title>
            </rect>
            <text x={x + bw / 2} y={H - bottom - h - 5} textAnchor="middle" className="an-val">{it.count}</text>
            <text x={x + bw / 2} y={H - 8} textAnchor="middle" className="an-tick">{it.label || it.key}</text>
          </g>
        );
      })}
    </svg>
  );
}

function HBars({ rows, total }) {
  const max = Math.max(1, ...rows.map((r) => r.count));
  return (
    <div className="an-hbars" role="list">
      {rows.map((r) => (
        <div className="an-hrow" role="listitem" key={r.key} title={`${r.key}: ${r.count} (${pct(r.count, total)}%)`}>
          <span className="an-hlabel">{r.key}</span>
          <span className="an-track"><span style={{ width: `${(100 * r.count) / max}%`, background: r.color }} /></span>
          <b>{r.count}</b>
        </div>
      ))}
    </div>
  );
}

// One column per UTC day. Daily counts are discrete, so columns rather than an interpolated line.
function TimeSeries({ series }) {
  const W = 720, H = 170, left = 28, right = 6, top = 12, bottom = 24;
  const max = Math.max(1, ...series.map((p) => p.count));
  const n = series.length;
  const band = (W - left - right) / n;
  const bw = Math.max(1.5, Math.min(18, band * 0.7));
  const cx = (i) => left + band * i + band / 2;
  const y = (v) => top + (H - top - bottom) * (1 - v / max);
  const ticks = [...new Set([0, Math.round(max / 2), max])];
  const labelIdx = [...new Set([0, Math.floor((n - 1) / 2), n - 1])];
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="an-svg" role="img"
      aria-label={`Bugs created per day from ${series[0].date} to ${series[n - 1].date}`}>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={left} x2={W - right} y1={y(t)} y2={y(t)} className={t ? "an-grid-line" : "an-axis"} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" className="an-tick">{t}</text>
        </g>
      ))}
      {series.map((p, i) => (
        <g key={p.date}>
          <title>{`${fmtDay(p.date)}: ${plural(p.count, "bug")}`}</title>
          {/* full-height hit area so zero days also show a tooltip */}
          <rect x={left + band * i} y={top} width={band} height={H - top - bottom} fill="transparent" />
          {p.count > 0 && <rect x={cx(i) - bw / 2} y={y(p.count)} width={bw} height={y(0) - y(p.count)} rx="2" fill={COLORS.accent} />}
        </g>
      ))}
      {labelIdx.map((i) => (
        <text key={i} x={cx(i)} y={H - 6} textAnchor={i === 0 ? "start" : i === n - 1 ? "end" : "middle"}
          className="an-tick">{fmtDay(series[i].date)}</text>
      ))}
    </svg>
  );
}

function Funnel({ f }) {
  const stages = [
    { key: "total", label: "Submitted", value: f.total, color: COLORS.accent },
    { key: "reviewed", label: "Reviewed by a person", value: f.reviewed, color: "#5c7cfa" },
    { key: "accepted", label: REVIEW_LABEL.accepted, value: f.accepted, color: COLORS.review.accepted },
    { key: "edited", label: REVIEW_LABEL.edited, value: f.edited, color: COLORS.review.edited },
  ];
  return (
    <>
      <div className="an-funnel">
        {stages.map((s) => (
          <div key={s.key} className="an-stage" title={`${s.label}: ${s.value}`}>
            <div className="an-stage-bar" style={{ width: `${Math.max(pct(s.value, f.total), s.value ? 4 : 0)}%`, background: s.color }} />
            <span className="an-stage-label">{s.label}</span>
            <b>{s.value}<small> · {pct(s.value, f.total)}%</small></b>
          </div>
        ))}
      </div>
      <p className="muted an-note">
        {plural(f.pending, "bug")} still pending review.
        {f.acceptance_rate != null && <> Acceptance rate {f.acceptance_rate}% of reviewed bugs.</>}
      </p>
    </>
  );
}

function AgreementMatrix({ a }) {
  const max = Math.max(1, ...a.matrix.flatMap((r) => r.human));
  return (
    <>
      <div className="an-kpis">
        <div><b>{a.rate == null ? "–" : a.rate + "%"}</b><span>Severity agreement</span></div>
        <div><b>{a.field_rates.priority == null ? "–" : a.field_rates.priority + "%"}</b><span>Priority agreement</span></div>
        <div><b>{a.field_rates.category == null ? "–" : a.field_rates.category + "%"}</b><span>Category agreement</span></div>
      </div>
      <div className="an-matrix-wrap">
        <table className="an-matrix">
          <caption className="muted">Rows: AI suggested severity · Columns: reviewer's final severity</caption>
          <thead>
            <tr><th scope="col">AI ↓ / Human →</th>{a.labels.map((l) => <th scope="col" key={l}>{l}</th>)}</tr>
          </thead>
          <tbody>
            {a.matrix.map((row) => (
              <tr key={row.ai}>
                <th scope="row">{row.ai}</th>
                {row.human.map((v, j) => {
                  const diag = a.labels[j] === row.ai;
                  return (
                    <td key={j} className={diag ? "diag" : ""}
                      style={{ background: v ? `rgba(59,91,219,${0.1 + (0.55 * v) / max})` : undefined }}
                      title={`AI ${row.ai}, reviewer ${a.labels[j]}: ${v}`}>{v}</td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted an-note">
        Based on {plural(a.reviewed, "reviewed bug")}. The diagonal is where the reviewer kept the AI's severity.
        This measures agreement with reviewers, not AI accuracy.
      </p>
    </>
  );
}

function ConfidenceChart({ c }) {
  const W = 360, H = 170, top = 18, bottom = 26;
  const band = W / c.buckets.length, bw = band * 0.7;
  const max = Math.max(1, ...c.buckets.map((b) => b.total));
  const order = ["accepted", "edited", "pending"];
  return (
    <>
      <svg viewBox={`0 0 ${W} ${H}`} className="an-svg" role="img"
        aria-label={"AI confidence distribution: " + c.buckets.map((b) => `${b.label} ${b.total}`).join(", ")}>
        <line x1="0" x2={W} y1={H - bottom} y2={H - bottom} className="an-axis" />
        {c.buckets.map((b, i) => {
          let yCursor = H - bottom;
          const x = i * band + (band - bw) / 2;
          return (
            <g key={b.label}>
              {order.map((k) => {
                if (!b[k]) return null;
                const h = ((H - top - bottom) * b[k]) / max;
                yCursor -= h;
                return (
                  <rect key={k} x={x} y={yCursor} width={bw} height={h} fill={COLORS.review[k]}>
                    <title>{`Confidence ${b.label}: ${b[k]} ${REVIEW_LABEL[k].toLowerCase()}`}</title>
                  </rect>
                );
              })}
              {b.total > 0 && <text x={x + bw / 2} y={yCursor - 5} textAnchor="middle" className="an-val">{b.total}</text>}
              <text x={x + bw / 2} y={H - 8} textAnchor="middle" className="an-tick">{Math.round(b.min * 100)}</text>
            </g>
          );
        })}
      </svg>
      <p className="muted an-axis-caption">AI confidence, % (bucket start)</p>
      <Legend items={order.map((k) => ({ key: k, label: REVIEW_LABEL[k], color: COLORS.review[k],
        value: c.buckets.reduce((s, b) => s + b[k], 0) }))} />
      <p className="muted an-note">Average {Math.round(c.average * 100)}% · median {Math.round(c.median * 100)}%.</p>
    </>
  );
}

function DuplicatesOverview({ d }) {
  return (
    <>
      <Donut total={d.total} center={{ value: d.flag_rate == null ? "–" : `${Math.round(d.flag_rate)}%`, label: "flagged" }}
        rows={[
          { key: "flagged", label: "Flagged", count: d.flagged, color: COLORS.dup },
          { key: "not", label: "Not flagged", count: d.not_flagged, color: COLORS.muted },
        ]} />
      {d.links > 0 ? (
        <>
          <p className="an-mini-title">Similarity of {plural(d.links, "flagged match")}</p>
          <Bars height={130} caption="Duplicate similarity scores"
            items={d.score_buckets.map((b) => ({ key: b.label, label: b.label.replace("%", ""), count: b.count,
              color: COLORS.dup, title: `Similarity ${b.label}: ${b.count}` }))} />
        </>
      ) : <Empty>No duplicate matches flagged yet.</Empty>}
      <p className="muted an-note">
        Matches are recorded when a bug is created (threshold {Math.round(d.threshold * 100)}%) and are never confirmed,
        so this is not a precision figure.
      </p>
    </>
  );
}

const readOpen = () => { try { return localStorage.getItem("qa-analytics-open") !== "0"; } catch { return true; } };

export default function Analytics({ refreshKey }) {
  const [open, setOpen] = useState(readOpen);
  const [days, setDays] = useState(30);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    let live = true;
    api.analytics(days)
      .then((d) => { if (live) { setData(d); setError(""); } })
      .catch(() => { if (live) setError("Could not load analytics. Check that the backend is running."); });
    return () => { live = false; };
  }, [refreshKey, days, open]);

  function toggle() {
    const next = !open;
    setOpen(next);
    try { localStorage.setItem("qa-analytics-open", next ? "1" : "0"); } catch { /* storage unavailable */ }
  }

  return (
    <div className="an" data-testid="analytics">
      <div className="an-bar">
        <h2>Analytics</h2>
        <button className="secondary an-toggle" onClick={toggle} aria-expanded={open}>{open ? "Hide charts" : "Show charts"}</button>
      </div>
      {open && error && <p className="card error" role="alert">{error}</p>}
      {open && !error && !data && <p className="muted">Loading analytics…</p>}
      {open && !error && data && <Charts data={data} days={days} setDays={setDays} />}
    </div>
  );
}

function Charts({ data, days, setDays }) {
  const total = data.total;
  const noBugs = "No bugs yet. Charts appear once bugs are submitted.";
  const t = data.created_over_time;
  const withColor = (rows, palette) => rows.map((r) => ({ ...r, color: palette[r.key] || COLORS.other }));

  return (
    <div className="an-grid">
      <Card title="Bug status" subtitle="Current lifecycle status" testid="chart-status">
        {total ? <Donut rows={withColor(data.status, COLORS.status)} total={total} center={{ value: total, label: "bugs" }} />
          : <Empty>{noBugs}</Empty>}
      </Card>

      <Card title="Severity" subtitle="Reviewer's value, or the AI's while pending" testid="chart-severity">
        {total ? <Bars caption="Severity" items={withColor(data.severity, COLORS.severity)} /> : <Empty>{noBugs}</Empty>}
      </Card>

      <Card title="Priority" subtitle="Reviewer's value, or the AI's while pending" testid="chart-priority">
        {total ? <Bars caption="Priority" items={withColor(data.priority, COLORS.priority)} /> : <Empty>{noBugs}</Empty>}
      </Card>

      <Card span={6} title="Bugs created over time" testid="chart-created"
        subtitle={`Per day (UTC), ${fmtDay(t.start)} – ${fmtDay(t.end)}`}
        action={
          <select className="an-select" value={days} onChange={(e) => setDays(Number(e.target.value))} aria-label="Time range">
            <option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={90}>Last 90 days</option>
          </select>
        }>
        {t.in_window ? (
          <>
            <TimeSeries series={t.series} />
            <p className="muted an-note">
              {plural(t.in_window, "bug")} in this range
              {t.outside_window > 0 && <>; {t.outside_window} older not shown</>}.
            </p>
          </>
        ) : (
          <Empty>{total ? `No bugs were created in the last ${days} days (${total} older).` : noBugs}</Empty>
        )}
      </Card>

      <Card title="Category" subtitle="Reviewer's value, or the AI's while pending" testid="chart-category">
        {total ? <HBars rows={data.category.map((r) => ({ ...r, color: COLORS.accent }))} total={total} />
          : <Empty>{noBugs}</Empty>}
      </Card>

      <Card title="Review funnel" subtitle="What happened to the AI suggestions" testid="chart-review">
        {total ? <Funnel f={data.review_funnel} /> : <Empty>{noBugs}</Empty>}
      </Card>

      <Card title="Duplicate detection" subtitle="Bugs flagged as possible duplicates" testid="chart-duplicates">
        {total ? <DuplicatesOverview d={data.duplicates} /> : <Empty>{noBugs}</Empty>}
      </Card>

      <Card span={3} title="AI vs human agreement (severity)" testid="chart-agreement"
        subtitle="How often reviewers kept the AI's suggestion. Agreement, not accuracy.">
        {data.severity_agreement.reviewed ? <AgreementMatrix a={data.severity_agreement} />
          : <Empty>No reviewed bugs yet. Agreement appears after the first accept or edit.</Empty>}
      </Card>

      <Card span={3} title="AI confidence" subtitle="Model confidence per bug, split by review outcome" testid="chart-confidence">
        {data.confidence.count ? <ConfidenceChart c={data.confidence} /> : <Empty>{noBugs}</Empty>}
      </Card>
    </div>
  );
}
