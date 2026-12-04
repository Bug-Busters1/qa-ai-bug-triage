"""Deployment-readiness tests: DEMO_MODE read-only guard, demo seeding, CORS allow-list, field limits.

Every test uses its own temporary SQLite database (conftest `client` fixture or tmp_path).
The team database backend/qa_triage.db is never opened.
"""
import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app import demo_seed, main, settings
from app.db import Base
from app.main import app
from app.models import Bug

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def count(client):
    return client.get("/api/stats").json()["total"]


@pytest.fixture
def seeded(client, make_bug):
    """Two bugs created in normal mode, then demo mode switched on."""
    assert make_bug().status_code == 201
    assert make_bug(title="App crashes on startup", description="Null pointer exception right after launch.").status_code == 201
    return client


@pytest.fixture
def demo(seeded, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    return seeded


# ---------------------------------------------------------------- DEMO_MODE: writes rejected
WRITE_CALLS = [
    ("POST", "/api/bugs", {"title": "New bug in demo", "description": "Should never be stored"}),
    ("POST", "/api/bugs/1/review", {"action": "accept"}),
    ("POST", "/api/bugs/1/review", {"action": "edit", "severity": "Low"}),
    ("PATCH", "/api/bugs/1/status", {"status": "Closed"}),
    ("PUT", "/api/bugs/1", {"title": "replaced"}),
    ("DELETE", "/api/bugs/1", None),
    ("DELETE", "/api/bugs", None),
    ("PATCH", "/api/bugs/1", {"title": "patched"}),
    ("POST", "/api/bugs/", {"title": "trailing slash", "description": "still blocked"}),
    ("POST", "/api/stats", {}),
    ("POST", "/api/not-a-route", {}),
]


@pytest.mark.parametrize("method,path,body", WRITE_CALLS, ids=[f"{m} {p}" for m, p, _ in WRITE_CALLS])
def test_demo_mode_rejects_every_write(demo, method, path, body):
    before = demo.get("/api/bugs").json()
    r = demo.request(method, path, json=body)
    assert r.status_code == 403
    assert "read-only" in r.json()["detail"]
    assert demo.get("/api/bugs").json() == before  # nothing changed


def test_demo_mode_blocks_every_registered_write_route(demo):
    """Deny by default: any write route in the app (including future ones) is blocked, except the preview."""
    writes = [(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods & WRITE_METHODS]
    assert writes, "expected write routes"
    for method, path in writes:
        concrete = path.replace("{bug_id}", "1")
        r = demo.request(method, concrete, json={"title": "abc", "description": "abc", "action": "accept", "status": "Closed"})
        if (method, path) == ("POST", "/api/triage/preview"):
            assert r.status_code == 200, (method, path)
        else:
            assert r.status_code == 403, (method, path)


def test_demo_mode_state_unchanged_after_attempts(demo):
    bug1 = demo.get("/api/bugs/1").json()
    demo.post("/api/bugs/1/review", json={"action": "accept"})
    demo.patch("/api/bugs/1/status", json={"status": "Closed"})
    demo.post("/api/bugs", json={"title": "Sneaky", "description": "Sneaky bug"})
    assert demo.get("/api/bugs/1").json() == bug1
    assert count(demo) == 2


# ---------------------------------------------------------------- DEMO_MODE: reads and preview still work
def test_demo_mode_preview_works_with_local_model(demo, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    r = demo.post("/api/triage/preview", json={"title": "Export button does nothing",
                                               "description": "Clicking export has no effect",
                                               "actual": "The application crashes and all data is lost"})
    assert r.status_code == 200
    body = r.json()
    assert body["severity"] == "Critical" and body["priority"] == "P1"
    assert body["source"] == "local-ml"
    assert count(demo) == 2  # preview saved nothing


def test_demo_mode_preview_still_validates(demo):
    assert demo.post("/api/triage/preview", json={"title": "ab", "description": "abc"}).status_code == 422


@pytest.mark.parametrize("path", ["/api/health", "/api/meta", "/api/bugs", "/api/bugs?q=login", "/api/bugs/1",
                                  "/api/stats", "/api/analytics?days=30"])
def test_demo_mode_reads_work(demo, path):
    assert demo.get(path).status_code == 200


def test_meta_reports_demo_mode(seeded, monkeypatch):
    assert seeded.get("/api/meta").json()["demo_mode"] is False
    monkeypatch.setenv("DEMO_MODE", "true")
    m = seeded.get("/api/meta").json()
    assert m["demo_mode"] is True and m["limits"]["description"] == 5000


@pytest.mark.parametrize("value,expected", [("1", True), ("true", True), ("YES", True), ("on", True),
                                            ("0", False), ("false", False), ("", False), ("off", False)])
def test_demo_mode_flag_values(monkeypatch, value, expected):
    monkeypatch.setenv("DEMO_MODE", value)
    assert settings.demo_mode() is expected


def test_normal_mode_writes_still_work(seeded):
    assert seeded.post("/api/bugs/1/review", json={"action": "accept"}).json()["review_status"] == "accepted"
    assert seeded.patch("/api/bugs/1/status", json={"status": "Closed"}).json()["status"] == "Closed"


# ---------------------------------------------------------------- demo seeding
@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'demo.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False)
    engine.dispose()


def test_seed_is_idempotent(session_factory):
    with session_factory() as db:
        assert demo_seed.seed(db, "sqlite:///demo.db") == 6
        assert demo_seed.seed(db, "sqlite:///demo.db") == 0
        assert demo_seed.seed(db, "sqlite:///demo.db") == 0
        assert db.scalar(select(func.count(Bug.id))) == 6


def test_seed_fills_only_missing_demo_bugs(session_factory):
    with session_factory() as db:
        demo_seed.seed(db, "sqlite:///demo.db")
        db.delete(db.get(Bug, 6))
        db.commit()
        assert demo_seed.seed(db, "sqlite:///demo.db") == 1
        titles = [b.title for b in db.scalars(select(Bug)).all()]
        assert sorted(titles) == sorted(demo_seed.DEMO_TITLES)


def test_seed_matches_the_six_demo_bugs(session_factory):
    """Same titles, AI suggestions and review/status states as the team's six demo bugs."""
    with session_factory() as db:
        demo_seed.seed(db, "sqlite:///demo.db")
        rows = {b.title: b for b in db.scalars(select(Bug)).all()}
    expected = {
        "Login fails with valid credentials": ("High", "P2", "Functional", "Open", "pending", None),
        "SQL injection in the search field": ("Critical", "P1", "Security", "Open", "pending", None),
        "Dashboard takes 20 seconds to load": ("Medium", "P3", "Performance", "Open", "edited", ("High", "P2", "Performance")),
        "Submit button text cut off on mobile": ("Low", "P4", "UI/UX", "Resolved", "pending", None),
        "App crashes on startup": ("Critical", "P1", "Functional", "Open", "pending", None),
        "Cannot login with valid credentials": ("High", "P2", "Functional", "Open", "accepted", ("High", "P2", "Functional")),
    }
    for title, (sev, prio, cat, status, review, final) in expected.items():
        b = rows[title]
        assert (b.ai_severity, b.ai_priority, b.ai_category) == (sev, prio, cat), title
        assert (b.status, b.review_status) == (status, review), title
        got_final = (b.final_severity, b.final_priority, b.final_category)
        assert got_final == (final or (None, None, None)), title
    assert [d["id"] for d in rows["Cannot login with valid credentials"].duplicates] == [1]


def test_seed_skips_database_with_other_data(session_factory):
    with session_factory() as db:
        db.add(Bug(title="Team bug", description="real data", ai_severity="Low", ai_priority="P4", ai_category="UI/UX"))
        db.commit()
        assert demo_seed.seed(db, "sqlite:///demo.db") == 0
        assert db.scalar(select(func.count(Bug.id))) == 1


def test_seed_refuses_team_database_url(session_factory):
    with session_factory() as db:
        assert demo_seed.seed(db, "sqlite:///./qa_triage.db") == 0
        assert db.scalar(select(func.count(Bug.id))) == 0


def test_startup_seeding_is_idempotent_across_restarts(session_factory, monkeypatch):
    """DEMO_SEED=1 seeds on startup; three app restarts still leave exactly six bugs."""
    monkeypatch.setenv("DEMO_SEED", "1")
    monkeypatch.setattr(main, "SessionLocal", session_factory)
    monkeypatch.setattr(main, "DATABASE_URL", "sqlite:///demo.db")
    for _ in range(3):
        with TestClient(app):
            pass
    with session_factory() as db:
        assert db.scalar(select(func.count(Bug.id))) == 6


def test_no_seeding_without_flag(session_factory, monkeypatch):
    monkeypatch.delenv("DEMO_SEED", raising=False)
    monkeypatch.setattr(main, "SessionLocal", session_factory)
    with TestClient(app):
        pass
    with session_factory() as db:
        assert db.scalar(select(func.count(Bug.id))) == 0


# ---------------------------------------------------------------- CORS allow-list
def test_cors_default_allows_only_local_dev(client):
    ok = client.options("/api/bugs", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.options("/api/bugs", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in bad.headers
    simple = client.get("/api/stats", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in simple.headers


def test_cors_headers_present_on_demo_403(demo):
    r = demo.post("/api/bugs", json={"title": "abc", "description": "abc"}, headers={"Origin": "http://localhost:5173"})
    assert r.status_code == 403
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


@pytest.mark.parametrize("raw,expected", [
    (None, ["http://localhost:5173", "http://127.0.0.1:5173"]),
    ("", ["http://localhost:5173", "http://127.0.0.1:5173"]),
    ("https://qa-demo.onrender.com", ["https://qa-demo.onrender.com"]),
    ("https://a.example/, https://b.example", ["https://a.example", "https://b.example"]),
    ("*", []),
    ("https://*.onrender.com,https://ok.example", ["https://ok.example"]),
    ("ftp://x.example,qa-demo.onrender.com", []),
])
def test_parse_origins(raw, expected):
    assert settings.parse_origins(raw) == expected


# ---------------------------------------------------------------- field limits
@pytest.mark.parametrize("field,limit", [("description", 5000), ("steps", 5000), ("expected", 5000),
                                         ("actual", 5000), ("environment", 200), ("reporter", 100)])
def test_field_length_limits(client, field, limit):
    base = {"title": "Valid title", "description": "Valid description"}
    assert client.post("/api/bugs", json={**base, field: "x" * limit}).status_code == 201
    r = client.post("/api/bugs", json={**base, field: "x" * (limit + 1)})
    assert r.status_code == 422
    item = r.json()["detail"][0]
    assert item["type"] == "string_too_long" and item["loc"] == ["body", field]
    assert item["ctx"]["max_length"] == limit


def test_preview_enforces_description_limit(client):
    r = client.post("/api/triage/preview", json={"title": "Valid title", "description": "x" * 5001})
    assert r.status_code == 422
