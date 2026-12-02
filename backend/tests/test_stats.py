"""GET /api/stats"""


def test_stats_on_empty_database(client):
    assert client.get("/api/stats").json() == {
        "total": 0, "by_status": {}, "pending_review": 0,
        "by_severity": {}, "by_category": {}, "acceptance_rate": None}


def test_stats_counts_and_status_breakdown(client, make_bug):
    ids = [make_bug(title=f"Distinct problem number {n} xyz{n}", description=f"unique text {n}").json()["id"]
           for n in range(3)]
    client.patch(f"/api/bugs/{ids[0]}/status", json={"status": "Resolved"})
    client.patch(f"/api/bugs/{ids[1]}/status", json={"status": "Closed"})
    s = client.get("/api/stats").json()
    assert s["total"] == 3
    assert s["by_status"] == {"Resolved": 1, "Closed": 1, "Open": 1}
    assert s["pending_review"] == 3 and s["acceptance_rate"] is None
    assert sum(s["by_severity"].values()) == 3 and sum(s["by_category"].values()) == 3


def test_acceptance_rate_and_human_decision_in_breakdowns(client, make_bug):
    ids = [make_bug().json()["id"] for _ in range(3)]
    client.post(f"/api/bugs/{ids[0]}/review", json={"action": "accept"})
    client.post(f"/api/bugs/{ids[1]}/review",
                json={"action": "edit", "severity": "Low", "priority": "P4", "category": "Localization"})
    s = client.get("/api/stats").json()
    assert s["pending_review"] == 1
    assert s["acceptance_rate"] == 50.0  # 1 accepted of 2 reviewed
    assert s["by_severity"].get("Low") == 1 and s["by_category"].get("Localization") == 1

