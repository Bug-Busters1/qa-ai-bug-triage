import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

c = TestClient(app)


def bug(**kw):
    d = {"title": "Login fails with valid credentials", "description": "User enters correct password but gets invalid credentials error.",
         "steps": "1. open login 2. enter valid data 3. click login"}
    d.update(kw)
    return c.post("/api/bugs", json=d)


def test_health():
    assert c.get("/api/health").json() == {"status": "ok"}


def test_create_returns_ai_suggestion():
    r = bug()
    assert r.status_code == 201
    j = r.json()
    assert j["ai"]["severity"] in ("Critical", "High", "Medium", "Low")
    assert j["ai"]["priority"].startswith("P")
    assert j["review_status"] == "pending" and j["status"] == "Open"


def test_validation():
    assert c.post("/api/bugs", json={"title": "x"}).status_code == 422


def test_security_and_crash_rules():
    j = bug(title="SQL injection in search box", description="Entering a quote in search shows database error").json()
    assert j["ai"]["category"] == "Security" and j["ai"]["severity"] == "Critical" and j["ai"]["priority"] == "P1"
    j = bug(title="App crashes on startup", description="Null pointer exception, the app crash immediately").json()
    assert j["ai"]["severity"] == "Critical"


def test_ui_category():
    j = bug(title="Button text cut off on small screens", description="The submit button label overflows on mobile layout").json()
    assert j["ai"]["category"] == "UI/UX"


def test_duplicate_detection():
    first = bug(title="Checkout page shows blank screen", description="After clicking pay the checkout page is blank").json()
    dup = bug(title="Blank screen on checkout page", description="Clicking pay leads to a blank checkout page").json()
    assert dup["duplicates"] and dup["duplicates"][0]["id"] == first["id"]
    unrelated = bug(title="Typo in footer", description="Copyright word is misspelled").json()
    assert all(d["id"] != first["id"] for d in unrelated["duplicates"])


def test_preview_does_not_save():
    before = len(c.get("/api/bugs").json())
    r = c.post("/api/triage/preview", json={"title": "Slow dashboard", "description": "Dashboard takes 20 seconds to load"})
    assert r.status_code == 200 and r.json()["category"] == "Performance"
    assert len(c.get("/api/bugs").json()) == before


def test_review_accept_and_edit():
    b = bug(title="Search returns wrong results", description="Exact match search returns unrelated rows").json()
    a = c.post(f"/api/bugs/{b['id']}/review", json={"action": "accept"}).json()
    assert a["review_status"] == "accepted" and a["final"]["severity"] == b["ai"]["severity"]
    e = c.post(f"/api/bugs/{b['id']}/review", json={"action": "edit", "severity": "Low", "priority": "P4"}).json()
    assert e["review_status"] == "edited" and e["final"]["severity"] == "Low"
    assert c.post(f"/api/bugs/{b['id']}/review", json={"action": "edit"}).status_code == 422


def test_status_filter_and_404():
    b = bug(title="Export csv empty", description="Export to csv produces an empty file").json()
    assert c.patch(f"/api/bugs/{b['id']}/status", json={"status": "Resolved"}).json()["status"] == "Resolved"
    assert any(x["id"] == b["id"] for x in c.get("/api/bugs?status=Resolved").json())
    assert c.get("/api/bugs/99999").status_code == 404
    assert c.patch(f"/api/bugs/{b['id']}/status", json={"status": "Nope"}).status_code == 422


def test_stats():
    s = c.get("/api/stats").json()
    assert s["total"] >= 1 and "by_severity" in s and "acceptance_rate" in s
