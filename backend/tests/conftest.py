"""Shared fixtures for the M6 automated suite.

Every test that uses the `client` fixture runs against its own fresh SQLite file
(created in pytest's tmp_path), so results never depend on test order or on data
left behind by another test. The original tests/test_api.py is untouched.
"""
import os
import tempfile

# Must be set before app.db is imported; app.db reads DATABASE_URL at import time.
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/bootstrap.db")
os.environ.pop("LLM_API_KEY", None)  # keep the AI path local and deterministic
for _name in ("DEMO_MODE", "DEMO_SEED", "CORS_ORIGINS"):  # tests start in normal mode with default CORS
    os.environ.pop(_name, None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

LOGIN_BUG = {
    "title": "Login fails with valid credentials",
    "description": "User enters correct password but gets invalid credentials error.",
    "steps": "1. open login 2. enter valid data 3. click login",
}


@pytest.fixture
def client(tmp_path):
    """TestClient bound to an empty, per-test SQLite database."""
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def make_bug(client):
    """Factory: POST /api/bugs with sensible defaults, return the response."""
    def _make(**overrides):
        return client.post("/api/bugs", json={**LOGIN_BUG, **overrides})
    return _make

