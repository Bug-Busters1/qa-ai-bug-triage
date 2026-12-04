import base64
import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from backend.app import auth_testcases as at_mod
from backend.app.models import Bug


def _make_expired_token(secret: str = at_mod.SECRET_KEY) -> str:
    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8")
    ).rstrip(b"=").decode("ascii")
    payload = base64.urlsafe_b64encode(
        json.dumps(
            {
                "sub": "1",
                "email": "qa@test.local",
                "role": "qa",
                "exp": int(time.time()) - 3600,
            },
            separators=(",", ":"),
        ).encode("utf-8")
    ).rstrip(b"=").decode("ascii")
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = base64.urlsafe_b64encode(
        hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    ).rstrip(b"=").decode("ascii")
    return f"{header}.{payload}.{sig}"


@pytest.fixture(autouse=True)
def _seed_auth_and_reset_tables(client, db_session):
    """Ensure default test users exist and clean auth/test_cases rows per test."""
    db_session.execute(text("DELETE FROM refresh_tokens"))
    db_session.execute(text("DELETE FROM test_cases"))
    db_session.execute(text("DELETE FROM users"))
    db_session.commit()

    at_mod.ensure_default_test_users(db_session)
    yield

    db_session.execute(text("DELETE FROM refresh_tokens"))
    db_session.execute(text("DELETE FROM test_cases"))
    db_session.execute(text("DELETE FROM users"))
    db_session.commit()


def _login_and_get_headers(client, email: str = "qa@test.local", password: str = "Test@1234") -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    return {"Authorization": f"Bearer {data['access_token']}"}


def test_login_success_and_me(client):
    resp = client.post("/api/auth/login", json={"email": "qa@test.local", "password": "Test@1234"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "qa@test.local"
    assert body["user"]["role"] == "qa"

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me_resp.status_code == 200
    me_body = me_resp.json()
    assert me_body["email"] == "qa@test.local"
    assert me_body["role"] == "qa"


@pytest.mark.parametrize(
    "email,password",
    [
        ("qa@test.local", "WrongPassword@999"),
        ("unknown@test.local", "Test@1234"),
    ],
)
def test_login_invalid_credentials_returns_401(client, email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 401


def test_me_without_token_or_with_invalid_token_returns_401(client):
    no_auth = client.get("/api/auth/me")
    assert no_auth.status_code == 401

    bad_format = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert bad_format.status_code == 401

    expired = client.get("/api/auth/me", headers={"Authorization": f"Bearer {_make_expired_token()}"})
    assert expired.status_code == 401


def test_refresh_token_flow_and_expiration(client, db_session):
    login_resp = client.post("/api/auth/login", json={"email": "qa@test.local", "password": "Test@1234"})
    assert login_resp.status_code == 200
    tokens = login_resp.json()

    refresh_resp = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh_resp.status_code == 200
    new_access = refresh_resp.json()["access_token"]
    assert isinstance(new_access, str) and len(new_access) > 20

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me_resp.status_code == 200

    # Expire stored refresh token and verify 401
    token_hash = hashlib.sha256(tokens["refresh_token"].encode("utf-8")).hexdigest()
    record = db_session.query(at_mod.RefreshToken).filter(at_mod.RefreshToken.token_hash == token_hash).one()
    record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()

    expired_refresh = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert expired_refresh.status_code == 401


def test_test_case_crud_lifecycle_and_bug_link(client, db_session):
    headers = _login_and_get_headers(client)

    # Create a linked bug in the test database
    bug = Bug(
        title="Checkout crash on empty cart",
        description="Clicking checkout with 0 items throws 500 error",
        severity="High",
        status="Open",
    )
    db_session.add(bug)
    db_session.commit()
    db_session.refresh(bug)

    # Create test case
    create_payload = {
        "code": "TC-AUTH-101",
        "title": "Verify login token and cart checkout guard",
        "preconditions": "User has valid test account",
        "steps": "1. Login via /api/auth/login\n2. Open cart\n3. Click checkout",
        "expected_result": "Cart blocks empty checkout cleanly",
        "priority": "P1",
        "status": "Ready",
        "linked_bug_id": bug.id,
    }
    create_resp = client.post("/api/test-cases", json=create_payload, headers=headers)
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    case_id = created["id"]
    assert created["code"] == "TC-AUTH-101"
    assert created["linked_bug_id"] == bug.id
    assert created["created_by"] == "qa@test.local"

    # Duplicate code should return 409
    dup_resp = client.post("/api/test-cases", json=create_payload, headers=headers)
    assert dup_resp.status_code == 409

    # Non-existent linked_bug_id should return 404
    bad_bug_payload = {**create_payload, "code": "TC-AUTH-102", "linked_bug_id": 999999}
    bad_bug_resp = client.post("/api/test-cases", json=bad_bug_payload, headers=headers)
    assert bad_bug_resp.status_code == 404

    # List and filter by status
    list_all = client.get("/api/test-cases")
    assert list_all.status_code == 200
    assert any(item["id"] == case_id for item in list_all.json())

    list_ready = client.get("/api/test-cases", params={"status_filter": "Ready"})
    assert list_ready.status_code == 200
    assert all(item["status"] == "Ready" for item in list_ready.json())

    # Update test case status and priority
    patch_resp = client.patch(
        f"/api/test-cases/{case_id}",
        json={"status": "Passed", "priority": "P2"},
        headers=headers,
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["status"] == "Passed"
    assert updated["priority"] == "P2"

    # Patching non-existent case returns 404
    missing_patch = client.patch("/api/test-cases/999999", json={"status": "Failed"}, headers=headers)
    assert missing_patch.status_code == 404


def test_create_and_update_test_case_requires_authentication(client):
    create_resp = client.post(
        "/api/test-cases",
        json={"code": "TC-UNAUTH-01", "title": "Unauthorized create attempt"},
    )
    assert create_resp.status_code == 401

    patch_resp = client.patch("/api/test-cases/1", json={"status": "Passed"})
    assert patch_resp.status_code == 401