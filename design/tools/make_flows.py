"""Generates design/flows/user-flows.svg (inline attributes only, so Figma imports editable layers)."""
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1]
FONT = "Inter, Segoe UI, Arial, sans-serif"
STY = {
    "impl": ("#e5ebff", "#3b5bdb", ""),
    "plan": ("#f3f0ff", "#5f3dc4", 'stroke-dasharray="6 4"'),
    "end": ("#d3f9d8", "#2f9e44", ""),
    "warn": ("#fff4e6", "#f76707", ""),
    "err": ("#fff0f6", "#c2255c", ""),
}
W, BW, BH = 1480, 180, 58
X = [230 + i * 205 for i in range(6)]
out = []


def text(x, y, s, size=13, weight=400, color="#1d2433", anchor="middle"):
    out.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(s)}</text>')


def box(col, y, lines, kind="impl", x=None):
    x = X[col] if x is None else x
    fill, stroke, dash = STY[kind]
    out.append(f'<rect x="{x}" y="{y}" width="{BW}" height="{BH}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5" {dash}/>')
    start = y + BH / 2 - (len(lines) - 1) * 8 + 4
    for i, ln in enumerate(lines):
        text(x + BW / 2, start + i * 16, ln, 12.5, 600 if i == 0 else 400)
    return x, y


def diamond(col, y, lines, kind="impl"):
    x = X[col]
    cx, cy = x + BW / 2, y + BH / 2
    fill, stroke, dash = STY[kind]
    out.append(f'<polygon points="{cx},{cy - 38} {x + BW - 10},{cy} {cx},{cy + 38} {x + 10},{cy}" fill="#ffffff" stroke="{stroke}" stroke-width="1.5" {dash}/>')
    for i, ln in enumerate(lines):
        text(cx, cy - (len(lines) - 1) * 7 + 4 + i * 14, ln, 12, 600)


def arrow(x1, y1, x2, y2, label=None, color="#667085"):
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5" marker-end="url(#arrow)"/>')
    if label:
        text((x1 + x2) / 2 + (8 if x1 == x2 else 0), (y1 + y2) / 2 - 6, label, 11, 600, color, "start" if x1 == x2 else "middle")


def path(d, label=None, lx=0, ly=0, color="#667085"):
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.5" marker-end="url(#arrow)"/>')
    if label:
        text(lx, ly, label, 11, 600, color, "start")


def chain(y, cols):
    for a, b in zip(cols, cols[1:]):
        arrow(X[a] + BW, y + BH / 2, X[b] - 4, y + BH / 2)


def lane(y, h, title, ref, planned=False):
    out.append(f'<rect x="12" y="{y}" width="{W - 24}" height="{h}" rx="12" fill="{"#faf9ff" if planned else "#ffffff"}" stroke="#e4e8f0"/>')
    text(28, y + 30, title, 15, 700, "#1d2433", "start")
    for i, r in enumerate(ref):
        text(28, y + 52 + i * 16, r, 11.5, 400, "#667085", "start")


# ---------------- header
text(24, 40, "QA Assistant · AI Bug Triage — user flows", 22, 700, anchor="start")
text(24, 64, "Bug Busters1 · DEPI · 3 December 2026 · Boxes name the screen or action; diamonds are decisions. Blue = implemented in the MVP, purple dashed = documented but not built.", 13, 400, "#667085", "start")
lg = [("impl", "Implemented step"), ("plan", "Planned step"), ("end", "Result saved / goal reached"), ("warn", "Warning shown"), ("err", "Error state")]
for i, (k, l) in enumerate(lg):
    fill, stroke, dash = STY[k]
    out.append(f'<rect x="{24 + i * 210}" y="80" width="22" height="14" rx="3" fill="{fill}" stroke="{stroke}" {dash}/>')
    text(52 + i * 210, 92, l, 12, 400, "#344054", "start")

# ---------------- implemented
text(24, 130, "Implemented in the MVP", 13, 700, "#3b5bdb", "start")

y0 = 142  # flow 1
lane(y0, 120, "1 · Report a bug", ["UC Submit Bug Report", "FR-BUG-01 · FR-AI-01..06", "Persona: QA Engineer"])
y = y0 + 32
box(0, y, ["Submit bug tab", "Report a bug form"]); box(1, y, ["Type title and", "description (3+ chars)"]); box(2, y, ["Live AI suggestion", "after a 500 ms pause"])
box(3, y, ["Possible duplicates", "listed if 45%+ similar"], "warn"); box(4, y, ["Click Submit bug", "AI runs again, bug saved"]); box(5, y, ["Review bugs opens", "Bug #N created message"], "end")
chain(y, [0, 1, 2, 3, 4, 5])

y0 = 274  # flow 2
lane(y0, 176, "2 · Review an AI suggestion", ["UC Review AI Suggestions", "FR-REV-01 · FR-REV-02", "QA Engineer, Team Leader"])
yt, yb, ym = y0 + 18, y0 + 106, y0 + 62
box(0, ym, ["Review bugs tab", "filter: Pending"]); box(1, ym, ["Read badges, summary,", "owner, duplicates"]); diamond(2, ym, ["Agree with", "the AI?"])
box(3, yt, ["Accept AI suggestion"]); box(4, yt, ["Final = AI values", "status pill: accepted"], "end")
box(3, yb, ["Edit: choose severity,", "priority, category"]); box(4, yb, ["Save decision", "(Cancel returns)"]); box(5, yb, ["Saved as edited", "accepted if unchanged"], "end")
chain(ym, [0, 1]); arrow(X[1] + BW, ym + BH / 2, X[2] + 6, ym + BH / 2)
cx = X[2] + BW / 2
path(f"M{cx},{ym + BH / 2 - 38} L{cx},{yt + BH / 2} L{X[3] - 4},{yt + BH / 2}", "Yes", cx + 8, yt + BH / 2 - 6)
path(f"M{cx},{ym + BH / 2 + 38} L{cx},{yb + BH / 2} L{X[3] - 4},{yb + BH / 2}", "No", cx + 6, yb + BH / 2 - 10)
chain(yt, [3, 4]); chain(yb, [3, 4, 5])

y0 = 462  # flow 3
lane(y0, 110, "3 · Update bug status", ["UC Update Bug Status", "FR-BUG-02", "Persona: Developer"])
y = y0 + 28
box(0, y, ["Review bugs tab", "search or filter"]); box(1, y, ["Find the bug card"]); box(2, y, ["Status dropdown", "Open / Resolved / Closed"]); box(3, y, ["Status saved", "review decision unchanged"], "end"); box(4, y, ["Stat tiles and charts", "refresh"])
chain(y, [0, 1, 2, 3, 4])

y0 = 584  # flow 4
lane(y0, 110, "4 · Monitor quality", ["UC View Dashboard & Reports", "FR-DASH-01..04", "Persona: Project Manager"])
y = y0 + 28
box(0, y, ["Open the app"]); box(1, y, ["Stat tiles", "totals, open, pending, KPI"]); box(2, y, ["Analytics charts", "9 cards"]); box(3, y, ["Change range", "7 / 30 / 90 days"]); box(4, y, ["Read agreement and", "confidence charts"]); box(5, y, ["Hide charts", "choice remembered"])
chain(y, [0, 1, 2, 3, 4, 5])

# ---------------- planned
text(24, 730, "Documented, not built yet", 13, 700, "#5f3dc4", "start")

y0 = 742  # flow 5
lane(y0, 250, "5 · Sign in and register", ["UC Login · FR-AUTH-01 · NFR-19", "All roles"], True)
y, ye, yr = y0 + 22, y0 + 104, y0 + 178
box(0, y, ["Sign in page"], "plan"); box(1, y, ["Enter email and", "password"], "plan"); diamond(2, y, ["Valid?"], "plan"); box(3, y, ["Review bugs opens", "user shown in header"], "end")
box(3, ye, ["Error: email or", "password incorrect"], "err")
chain(y, [0, 1]); arrow(X[1] + BW, y + BH / 2, X[2] + 6, y + BH / 2); arrow(X[2] + BW - 6, y + BH / 2, X[3] - 4, y + BH / 2, "Yes")
cx = X[2] + BW / 2
path(f"M{cx},{y + BH / 2 + 38} L{cx},{ye + BH / 2} L{X[3] - 4},{ye + BH / 2}", "No", cx + 6, ye + BH / 2 - 10)
path(f"M{X[3] + BW / 2},{ye + BH} L{X[3] + BW / 2},{ye + BH + 14} L{X[1] + BW / 2},{ye + BH + 14} L{X[1] + BW / 2},{y + BH + 4}", "Retry", X[1] + BW / 2 + 8, ye + BH + 10)
box(0, yr, ["Create an account", "link on sign in"], "plan"); box(1, yr, ["Name, email,", "password, confirm"], "plan"); box(2, yr, ["Account created", "admin assigns role"], "end"); box(3, yr, ["Go to sign in"], "plan")
chain(yr, [0, 1, 2, 3])

y0 = 1004  # flow 6
lane(y0, 110, "6 · Open a bug in detail", ["NFR-19 bug detail page", "UC Manage Bug Reports", "FR-TC-03 linked tests"], True)
y = y0 + 28
box(0, y, ["Review bugs tab"], "impl"); box(1, y, ["Click the bug title"], "plan"); box(2, y, ["Bug detail page", "report, AI vs final"], "plan"); box(3, y, ["Accept, edit or", "change status"], "plan"); box(4, y, ["Open a duplicate or", "linked test case"], "plan"); box(5, y, ["Breadcrumb back", "to Review bugs"], "plan")
chain(y, [0, 1, 2, 3, 4, 5])

y0 = 1126  # flow 7
lane(y0, 110, "7 · Run a test case", ["FR-TC-01 · FR-TC-02 · FR-TC-03", "Persona: QA Engineer"], True)
y = y0 + 28
box(0, y, ["Test cases tab", "filter by result"], "plan"); box(1, y, ["Open a case or", "New test case"], "plan"); box(2, y, ["Write title, steps,", "expected result"], "plan"); box(3, y, ["Record result", "Pass / Fail / Blocked"], "plan"); box(4, y, ["Link the bug", "found by this run"], "plan"); box(5, y, ["Save test case", "confirmation shown"], "end")
chain(y, [0, 1, 2, 3, 4, 5])

y0 = 1248  # flow 8
lane(y0, 110, "8 · Manage users and roles", ["UC Manage Users", "FR-AUTH-02 · FR-AUTH-03", "Admin; profile: all roles"], True)
y = y0 + 28
box(0, y, ["User menu in header"], "plan"); box(1, y, ["Manage users", "Admin only"], "plan"); box(2, y, ["Change a role or", "deactivate an account"], "plan"); box(3, y, ["Role updated", "applies at next sign-in"], "end"); box(4, y, ["My profile", "name, email, password"], "plan"); box(5, y, ["Profile saved"], "end")
chain(y, [0, 1, 2, 3]); arrow(X[3] + BW, y + BH / 2, X[4] - 4, y + BH / 2, "or"); chain(y, [4, 5])

H = 1380
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<title>QA Assistant user flows</title>'
       '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#667085"/></marker></defs>'
       f'<rect width="{W}" height="{H}" fill="#f3f5f9"/>' + "".join(out) + "</svg>")
open(OUT, "w", encoding="utf-8").write(svg)
print("wrote", OUT, len(svg), "bytes")
