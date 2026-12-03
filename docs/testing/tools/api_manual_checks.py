"""Scripted execution of the API manual test cases (MT-API-*) against a RUNNING backend.

Use a disposable database only. The script creates bugs and changes their review and status.

    # terminal 1: throwaway backend
    cd backend
    set DATABASE_URL=sqlite:///C:/temp/qa_manualtest.db        (PowerShell: $env:DATABASE_URL="...")
    .venv\\Scripts\\python.exe -m uvicorn app.main:app --port 8012
    # terminal 2
    backend\\.venv\\Scripts\\python.exe docs\\testing\\tools\\api_manual_checks.py http://127.0.0.1:8012 docs\\testing\\evidence\\api-execution-log.md

Every result is computed from the live HTTP response. Nothing is hard-coded as PASS.
"""
import json
import sys
from datetime import datetime, timezone

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8012"
OUT = sys.argv[2] if len(sys.argv) > 2 else None
if "8000" in BASE:
    sys.exit("Refusing to run against port 8000: that is the demo backend. Use a disposable backend.")

c = httpx.Client(base_url=BASE, timeout=20)
rows = []


def check(tc, title, expected, ok, actual):
    rows.append((tc, title, expected, "PASS" if ok else "FAIL", actual))
    print(f"{'PASS' if ok else 'FAIL'}  {tc}  {title}  ->  {actual}")


def bug(title, description, **extra):
    return c.post("/api/bugs", json={"title": title, "description": description, **extra})


# ---- health
r = c.get("/api/health")
check("MT-API-01", "Health check", "200 {status: ok}", r.status_code == 200 and r.json() == {"status": "ok"}, f"{r.status_code} {r.text}")

start_total = c.get("/api/stats").json()["total"]

# ---- create + AI
r = bug("Checkout total ignores discount code", "The order total does not change after applying a valid discount code",
        steps="1. Add item 2. Apply code SAVE10 3. Look at total", expected="Total reduced by 10%", actual="Total unchanged",
        environment="Chrome 131 / Windows 11", reporter="QA tester")
b = r.json()
ok = (r.status_code == 201 and b["status"] == "Open" and b["review_status"] == "pending" and b["final"]["severity"] is None
      and all(b["ai"][k] for k in ("severity", "priority", "category", "summary", "assignee")) and 0 <= b["ai"]["confidence"] <= 1
      and b["environment"] == "Chrome 131 / Windows 11" and b["steps"].startswith("1."))
check("MT-API-02", "Create bug with all FR-BUG-01 fields", "201; all fields stored; AI fields filled; Open; pending",
      ok, f"{r.status_code}; id={b.get('id')} ai={b['ai']['severity']}/{b['ai']['priority']}/{b['ai']['category']} conf={b['ai']['confidence']} owner={b['ai']['assignee']} source={b['ai']['source']}")
base_id = b["id"]

for tc, payload, why in [
    ("MT-API-03", {"title": "ab", "description": "valid description"}, "title 2 chars"),
    ("MT-API-04", {"title": "   ab   ", "description": "valid description"}, "title 2 chars after trimming spaces"),
    ("MT-API-05", {"title": "x" * 201, "description": "valid description"}, "title 201 chars"),
    ("MT-API-06", {"title": "Valid title"}, "description missing"),
    ("MT-API-07", {"title": "Valid title", "description": "     "}, "description only spaces"),
]:
    r = c.post("/api/bugs", json=payload)
    check(tc, f"Reject invalid bug: {why}", "422, nothing stored", r.status_code == 422, f"{r.status_code} {r.text[:110]}")
check("MT-API-08", "Rejected requests stored nothing", f"total = {start_total + 1}",
      c.get("/api/stats").json()["total"] == start_total + 1, f"total={c.get('/api/stats').json()['total']}")

r = bug("App crashes when saving profile", "Saving the profile form crashes the application and unsaved data is lost")
b = r.json()
check("MT-API-09", "Safety rule: crash / data loss -> Critical", "Critical / P1", b["ai"]["severity"] == "Critical" and b["ai"]["priority"] == "P1",
      f"{b['ai']['severity']}/{b['ai']['priority']}/{b['ai']['category']}")
r = bug("SQL injection in login form", "Entering ' OR 1=1 -- in the username field logs in without a password")
b = r.json()
check("MT-API-10", "Security text -> Security category, Critical", "Security, Critical, Security Team",
      b["ai"]["category"] == "Security" and b["ai"]["severity"] == "Critical" and "Security" in b["ai"]["assignee"],
      f"{b['ai']['severity']}/{b['ai']['category']}/{b['ai']['assignee']}")
r = bug("Button label overlaps icon on mobile", "On small screens the button text overlaps the icon and is hard to read")
b = r.json()
check("MT-API-11", "Layout text -> UI/UX category, Frontend Team", "UI/UX, Frontend Team",
      b["ai"]["category"] == "UI/UX" and "Frontend" in b["ai"]["assignee"], f"{b['ai']['severity']}/{b['ai']['category']}/{b['ai']['assignee']}")

all_bugs = c.get("/api/bugs").json()
pmap = {"Critical": "P1", "High": "P2", "Medium": "P3", "Low": "P4"}
bad = [x["id"] for x in all_bugs if pmap[x["ai"]["severity"]] != x["ai"]["priority"]]
check("MT-API-12", "Priority follows severity for every stored bug", "Critical=P1 High=P2 Medium=P3 Low=P4", not bad, f"mismatched ids: {bad or 'none'} of {len(all_bugs)}")
bad = [x["id"] for x in all_bugs if not (x["ai"]["summary"].startswith(x["title"]) and len(x["ai"]["summary"]) <= 240)]
check("MT-API-13", "Summary starts with the title and is at most 240 chars", "true for every bug", not bad, f"failing ids: {bad or 'none'}")

before = c.get("/api/stats").json()["total"]
r = c.post("/api/triage/preview", json={"title": "Checkout total ignores discount", "description": "Applying a discount code does not change the order total"})
p = r.json()
after = c.get("/api/stats").json()["total"]
check("MT-API-14", "Preview returns AI suggestion without saving", "200; severity etc.; total unchanged",
      r.status_code == 200 and "severity" in p and before == after, f"{r.status_code} {p.get('severity')}/{p.get('category')} total {before}->{after}")
dup_ids = [d["id"] for d in p.get("duplicates", [])]
check("MT-API-15", "Preview lists the similar stored bug as a possible duplicate", f"duplicates include #{base_id}, score >= 0.45",
      base_id in dup_ids and all(d["score"] >= 0.45 for d in p["duplicates"]), f"duplicates={p.get('duplicates')}")

r = bug("Discount code not applied to checkout total", "After applying a valid discount code the checkout total stays the same")
b = r.json()
check("MT-API-16", "Created near-duplicate stores the duplicate snapshot", f"duplicates include #{base_id}",
      base_id in [d["id"] for d in b["duplicates"]] and len(b["duplicates"]) <= 3, f"id={b['id']} duplicates={b['duplicates']}")
dup_bug = b["id"]
r = bug("Dark mode colours reset after restart", "The theme preference is forgotten when the desktop app restarts")
b = r.json()
check("MT-API-17", "Unrelated bug has no duplicates", "duplicates = []", b["duplicates"] == [], f"id={b['id']} duplicates={b['duplicates']}")
unrelated = b["id"]

# ---- read, search, filters
ids = [x["id"] for x in c.get("/api/bugs").json()]
check("MT-API-18", "List is newest first", "ids descending", ids == sorted(ids, reverse=True), f"ids={ids}")
r = c.get("/api/bugs", params={"q": "DISCOUNT"}).json()
check("MT-API-19", "Search is case-insensitive on title/description", f"returns #{base_id} and #{dup_bug}",
      {base_id, dup_bug} <= {x["id"] for x in r}, f"ids={[x['id'] for x in r]}")
r = c.get("/api/bugs", params={"q": "100%"}).json()
check("MT-API-20", "Search treats % as a literal character", "no rows (no bug contains '100%')", r == [], f"{len(r)} rows")
r = c.get("/api/bugs", params={"q": "zzqx-no-match"}).json()
check("MT-API-21", "Search with no match", "empty list", r == [], f"{len(r)} rows")
r = c.get("/api/bugs", params={"status": "Pending"})
check("MT-API-22", "Invalid filter value rejected", "422", r.status_code == 422, f"{r.status_code}")
r = c.get(f"/api/bugs/{base_id}")
check("MT-API-23", "Get one bug", "200 with the same id", r.status_code == 200 and r.json()["id"] == base_id, f"{r.status_code}")
r = c.get("/api/bugs/999999")
check("MT-API-24", "Get missing bug", "404 Bug not found", r.status_code == 404, f"{r.status_code} {r.text}")

# ---- review
r = c.post(f"/api/bugs/{base_id}/review", json={"action": "accept"})
b = r.json()
check("MT-API-25", "Accept copies AI values to final", "accepted; final = ai; reviewed_at set",
      r.status_code == 200 and b["review_status"] == "accepted" and b["final"]["severity"] == b["ai"]["severity"]
      and b["final"]["category"] == b["ai"]["category"] and b["reviewed_at"], f"{b['review_status']} final={b['final']} reviewed_at={b['reviewed_at']}")
target_sev = "Low" if c.get(f"/api/bugs/{dup_bug}").json()["ai"]["severity"] != "Low" else "High"
r = c.post(f"/api/bugs/{dup_bug}/review", json={"action": "edit", "severity": target_sev, "priority": "P4", "category": "Functional"})
b = r.json()
check("MT-API-26", "Edit with different values -> edited", f"edited; final severity {target_sev}, P4",
      r.status_code == 200 and b["review_status"] == "edited" and b["final"]["severity"] == target_sev and b["final"]["priority"] == "P4",
      f"{b['review_status']} final={b['final']} ai={b['ai']['severity']}/{b['ai']['priority']}")
a = c.get(f"/api/bugs/{unrelated}").json()["ai"]
r = c.post(f"/api/bugs/{unrelated}/review", json={"action": "edit", "severity": a["severity"], "priority": a["priority"], "category": a["category"]})
check("MT-API-27", "Edit with unchanged values -> accepted", "accepted", r.json()["review_status"] == "accepted", r.json()["review_status"])
r = c.post(f"/api/bugs/{base_id}/review", json={"action": "edit"})
check("MT-API-28", "Edit with no fields rejected", "422", r.status_code == 422, f"{r.status_code} {r.text[:90]}")
r = c.post(f"/api/bugs/{base_id}/review", json={"action": "edit", "category": "Banana"})
check("MT-API-29", "Edit with unknown category rejected", "422 listing allowed categories", r.status_code == 422 and "Functional" in r.text, f"{r.status_code} {r.text[:120]}")
r = c.post(f"/api/bugs/{base_id}/review", json={"action": "edit", "severity": "Urgent"})
check("MT-API-30", "Edit with invalid severity rejected", "422", r.status_code == 422, f"{r.status_code}")
r = c.post(f"/api/bugs/{base_id}/review", json={"action": "edit", "severity": "Medium", "category": "  "})
check("MT-API-31", "Blank category treated as not supplied", "200; category falls back to AI value",
      r.status_code == 200 and r.json()["final"]["category"] == r.json()["ai"]["category"], f"{r.status_code} final={r.json().get('final')}")
r = c.post("/api/bugs/999999/review", json={"action": "accept"})
check("MT-API-32", "Review missing bug", "404", r.status_code == 404, f"{r.status_code}")

r = c.get("/api/bugs", params={"severity": target_sev}).json()
check("MT-API-33", "Severity filter uses the human decision", f"#{dup_bug} listed under {target_sev}", dup_bug in [x["id"] for x in r], f"ids={[x['id'] for x in r]}")
r = c.get("/api/bugs", params={"review": "edited"}).json()
check("MT-API-34", "Review filter", "only edited bugs", r and all(x["review_status"] == "edited" for x in r), f"ids={[x['id'] for x in r]}")

# ---- status
r = c.patch(f"/api/bugs/{dup_bug}/status", json={"status": "Resolved"})
b = r.json()
check("MT-API-35", "Change status to Resolved; review untouched", "Resolved; review_status still edited",
      r.status_code == 200 and b["status"] == "Resolved" and b["review_status"] == "edited", f"{b['status']} / {b['review_status']}")
r = c.patch(f"/api/bugs/{unrelated}/status", json={"status": "Closed"})
check("MT-API-36", "Change status to Closed", "Closed", r.json()["status"] == "Closed", r.json()["status"])
r = c.get("/api/bugs", params={"status": "Closed"}).json()
check("MT-API-37", "Status filter", f"only #{unrelated}", [x["id"] for x in r] == [unrelated], f"ids={[x['id'] for x in r]}")
r = c.patch(f"/api/bugs/{dup_bug}/status", json={"status": "Done"})
check("MT-API-38", "Invalid status rejected", "422", r.status_code == 422, f"{r.status_code}")
r = c.patch("/api/bugs/999999/status", json={"status": "Closed"})
check("MT-API-39", "Status on missing bug", "404", r.status_code == 404, f"{r.status_code}")

# ---- stats and analytics
bugs_now = c.get("/api/bugs").json()
s = c.get("/api/stats").json()
reviewed = [x for x in bugs_now if x["review_status"] != "pending"]
acc = [x for x in reviewed if x["review_status"] == "accepted"]
exp_rate = round(100 * len(acc) / len(reviewed), 1) if reviewed else None
ok = (s["total"] == len(bugs_now) and s["pending_review"] == len(bugs_now) - len(reviewed) and s["acceptance_rate"] == exp_rate
      and s["by_status"].get("Closed", 0) == sum(x["status"] == "Closed" for x in bugs_now))
check("MT-API-40", "Stats match the stored bugs", f"total {len(bugs_now)}, pending {len(bugs_now) - len(reviewed)}, rate {exp_rate}",
      ok, f"total {s['total']}, pending {s['pending_review']}, rate {s['acceptance_rate']}, by_status {s['by_status']}")
a = c.get("/api/analytics").json()
ok = a["total"] == s["total"] and a["range_days"] == 30 if "range_days" in a else a["total"] == s["total"]
check("MT-API-41", "Analytics default range and totals agree with stats", "200; total equals stats total", ok,
      f"total {a['total']}; keys {sorted(a)[:12]}")
codes = {d: c.get("/api/analytics", params={"days": d}).status_code for d in (6, 7, 90, 365, 366)}
check("MT-API-42", "Analytics range limits (7..365)", "6 and 366 -> 422; 7, 90, 365 -> 200",
      codes == {6: 422, 7: 200, 90: 200, 365: 200, 366: 422}, f"{codes}")

# ---- security observations (documented scope, not defects)
r = c.options("/api/bugs", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
check("MT-API-43", "CORS policy (observation)", "documented: allow_origins='*' in MVP",
      r.headers.get("access-control-allow-origin") in ("*", "http://evil.example"), f"access-control-allow-origin: {r.headers.get('access-control-allow-origin')}")
r = c.post("/api/bugs", json={"title": "Unauthenticated write", "description": "Created with no credentials at all"})
check("MT-API-44", "Writes need no authentication (observation)", "documented: no auth in MVP (FR-AUTH not implemented)", r.status_code == 201, f"{r.status_code}")

passed = sum(1 for x in rows if x[3] == "PASS")
print(f"\n{passed}/{len(rows)} PASS")
if OUT:
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(f"# API execution log\n\nExecuted {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} against `{BASE}` "
                "(disposable database). Generated by `docs/testing/tools/api_manual_checks.py`; every status is computed from the live response.\n\n")
        f.write(f"**Result: {passed} of {len(rows)} checks passed.**\n\n| ID | Check | Expected | Status | Actual (from the response) |\n|---|---|---|---|---|\n")
        for tc, t, e, st, act in rows:
            f.write(f"| {tc} | {t} | {e} | {st} | {str(act).replace('|', '/')[:300]} |\n")
