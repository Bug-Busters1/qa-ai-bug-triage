"""PATCH /api/bugs/{id}/status"""


def set_status(client, bug_id, status):
    return client.patch(f"/api/bugs/{bug_id}/status", json={"status": status})


def test_full_lifecycle_is_persisted_and_leaves_review_untouched(client, make_bug):
    bug_id = make_bug().json()["id"]
    for status in ("Resolved", "Closed", "Open"):
        r = set_status(client, bug_id, status)
        assert r.status_code == 200 and r.json()["status"] == status
        assert client.get(f"/api/bugs/{bug_id}").json()["status"] == status
    j = client.get(f"/api/bugs/{bug_id}").json()
    assert j["review_status"] == "pending" and j["final"]["severity"] is None


def test_invalid_status_value_is_rejected(client, make_bug):
    bug_id = make_bug().json()["id"]
    for bad in ["Done", "open", "RESOLVED", "", None, 1]:
        assert set_status(client, bug_id, bad).status_code == 422, f"status={bad!r} was accepted"
    assert client.patch(f"/api/bugs/{bug_id}/status", json={}).status_code == 422
    assert client.get(f"/api/bugs/{bug_id}").json()["status"] == "Open"  # unchanged


def test_status_on_missing_bug_is_404(client):
    assert set_status(client, 999, "Closed").status_code == 404

