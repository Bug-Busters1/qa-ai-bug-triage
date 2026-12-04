"""GET /api/analytics and the calculations in app/analytics.py, plus review-category validation."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app import analytics

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)


def fake_bug(**kw):
    """A stand-in for a Bug row, so calculations can be tested with exact dates and values."""
    base = dict(status="Open", review_status="pending",
                ai_severity="Medium", ai_priority="P3", ai_category="Functional", ai_confidence=0.5,
                final_severity=None, final_priority=None, final_category=None,
                duplicates=[], created_at=NOW)
    base.update(kw)
    return SimpleNamespace(**base)


def counts(rows):
    return {r["key"]: r["count"] for r in rows}


# ---------- endpoint ----------

def test_empty_database_gives_zeros_and_no_rates(client):
    r = client.get("/api/analytics")
    assert r.status_code == 200
    j = r.json()
    assert j["total"] == 0
    for key in ("status", "severity", "priority", "category"):
        assert all(row["count"] == 0 for row in j[key]), key
    assert j["review_funnel"] == {"total": 0, "pending": 0, "accepted": 0, "edited": 0,
                                  "reviewed": 0, "acceptance_rate": None}
    assert j["severity_agreement"]["rate"] is None and j["severity_agreement"]["reviewed"] == 0
    assert j["severity_agreement"]["field_rates"] == {"severity": None, "priority": None, "category": None}
    assert j["confidence"] == {**j["confidence"], "count": 0, "average": None, "median": None}
    assert all(b["total"] == 0 for b in j["confidence"]["buckets"])
    assert j["duplicates"]["flagged"] == 0 and j["duplicates"]["flag_rate"] is None
    series = j["created_over_time"]["series"]
    assert len(series) == 30 and all(p["count"] == 0 for p in series)


def test_fixed_key_order_so_charts_are_stable(client):
    j = client.get("/api/analytics").json()
    assert [r["key"] for r in j["status"]] == ["Open", "Resolved", "Closed"]
    assert [r["key"] for r in j["severity"]] == ["Critical", "High", "Medium", "Low"]
    assert [r["key"] for r in j["priority"]] == ["P1", "P2", "P3", "P4"]
    assert [r["key"] for r in j["category"]] == list(analytics.CATEGORIES)
    assert len(analytics.CATEGORIES) == 8


def test_endpoint_matches_stats_and_uses_human_decision(client, make_bug):
    a = make_bug(title="Problem A", description="aaa").json()
    b = make_bug(title="Problem B", description="bbb").json()
    make_bug(title="Problem C", description="ccc")
    client.post(f"/api/bugs/{a['id']}/review", json={"action": "accept"})
    client.post(f"/api/bugs/{b['id']}/review",
                json={"action": "edit", "severity": "Low", "priority": "P4", "category": "Localization"})
    client.patch(f"/api/bugs/{a['id']}/status", json={"status": "Closed"})

    j = client.get("/api/analytics").json()
    s = client.get("/api/stats").json()
    assert j["total"] == s["total"] == 3
    assert j["review_funnel"]["acceptance_rate"] == s["acceptance_rate"] == 50.0
    assert j["review_funnel"]["pending"] == s["pending_review"] == 1
    assert {k: v for k, v in counts(j["severity"]).items() if v} == s["by_severity"]
    assert {k: v for k, v in counts(j["category"]).items() if v} == s["by_category"]
    assert {k: v for k, v in counts(j["status"]).items() if v} == s["by_status"]
    assert counts(j["priority"])["P4"] >= 1
    assert j["severity_agreement"]["reviewed"] == 2
    assert j["created_over_time"]["in_window"] == 3 and j["created_over_time"]["series"][-1]["count"] == 3


def test_duplicates_from_real_detection(client, make_bug):
    make_bug(title="Checkout page shows blank screen", description="After clicking pay the checkout page is blank")
    make_bug(title="Blank screen on checkout page", description="Clicking pay leads to a blank checkout page")
    d = client.get("/api/analytics").json()["duplicates"]
    assert d["flagged"] == 1 and d["not_flagged"] == 1 and d["flag_rate"] == 50.0
    assert d["links"] == 1 == sum(b["count"] for b in d["score_buckets"])
    assert d["threshold"] == 0.45


def test_days_parameter_bounds(client):
    assert len(client.get("/api/analytics?days=7").json()["created_over_time"]["series"]) == 7
    assert len(client.get("/api/analytics?days=365").json()["created_over_time"]["series"]) == 365
    for bad in ("6", "366", "abc"):
        assert client.get(f"/api/analytics?days={bad}").status_code == 422, bad


def test_stats_response_is_unchanged(client):
    assert set(client.get("/api/stats").json()) == {
        "total", "by_status", "pending_review", "by_severity", "by_category", "acceptance_rate"}


# ---------- calculations ----------

def test_effective_values_prefer_final_over_ai():
    bugs = [fake_bug(ai_severity="High", ai_priority="P2", ai_category="API",
                     review_status="edited", final_severity="Low", final_priority="P4", final_category="UI/UX"),
            fake_bug(ai_severity="High", ai_priority="P2", ai_category="API")]
    j = analytics.compute(bugs, now=NOW)
    assert counts(j["severity"]) == {"Critical": 0, "High": 1, "Medium": 0, "Low": 1}
    assert counts(j["priority"])["P4"] == 1 and counts(j["priority"])["P2"] == 1
    assert counts(j["category"])["UI/UX"] == 1 and counts(j["category"])["API"] == 1


def test_unknown_stored_category_is_kept_not_dropped():
    bugs = [fake_bug(review_status="edited", final_category="Banana", final_severity="Medium", final_priority="P3"),
            fake_bug()]
    rows = analytics.compute(bugs, now=NOW)["category"]
    assert rows[-1] == {"key": "Banana", "count": 1}
    assert sum(r["count"] for r in rows) == 2


def test_severity_agreement_matrix_and_rates():
    bugs = [
        fake_bug(review_status="accepted", ai_severity="High", final_severity="High",
                 ai_priority="P2", final_priority="P2", ai_category="API", final_category="API"),
        fake_bug(review_status="edited", ai_severity="High", final_severity="Low",
                 ai_priority="P2", final_priority="P4", ai_category="API", final_category="API"),
        fake_bug(review_status="edited", ai_severity="Critical", final_severity="Critical",
                 ai_priority="P1", final_priority="P1", ai_category="API", final_category="Security"),
        fake_bug(ai_severity="Low"),  # pending: must not count
    ]
    a = analytics.compute(bugs, now=NOW)["severity_agreement"]
    assert a["reviewed"] == 3 and a["agreed"] == 2 and a["rate"] == 66.7
    assert a["field_rates"] == {"severity": 66.7, "priority": 66.7, "category": 66.7}
    rows = {r["ai"]: r["human"] for r in a["matrix"]}
    assert a["labels"] == ["Critical", "High", "Medium", "Low"]
    assert rows["High"] == [0, 1, 0, 1] and rows["Critical"] == [1, 0, 0, 0] and rows["Low"] == [0, 0, 0, 0]
    assert sum(sum(r) for r in rows.values()) == 3


def test_review_funnel_counts_and_acceptance_rate():
    bugs = [fake_bug(review_status="accepted"), fake_bug(review_status="accepted"),
            fake_bug(review_status="edited"), fake_bug()]
    f = analytics.compute(bugs, now=NOW)["review_funnel"]
    assert f == {"total": 4, "pending": 1, "accepted": 2, "edited": 1, "reviewed": 3, "acceptance_rate": 66.7}


def test_created_over_time_buckets_by_utc_day_and_reports_older_bugs():
    bugs = [
        fake_bug(created_at=NOW),
        fake_bug(created_at=NOW.replace(hour=0, minute=1)),
        fake_bug(created_at=(NOW - timedelta(days=1)).replace(tzinfo=None)),   # naive, as SQLite returns
        fake_bug(created_at=NOW - timedelta(days=6)),                          # first day of a 7-day window
        fake_bug(created_at=NOW - timedelta(days=7)),                          # outside it
        fake_bug(created_at=datetime(2026, 12, 3, 1, 0, tzinfo=timezone(timedelta(hours=2)))),  # 2 Dec in UTC
    ]
    t = analytics.compute(bugs, days=7, now=NOW)["created_over_time"]
    by_date = {p["date"]: p["count"] for p in t["series"]}
    assert t["start"] == "2026-11-27" and t["end"] == "2026-12-03" and len(t["series"]) == 7
    assert by_date["2026-12-03"] == 2 and by_date["2026-12-02"] == 2 and by_date["2026-11-27"] == 1
    assert t["in_window"] == 5 and t["outside_window"] == 1


def test_confidence_histogram_edges_and_review_split():
    bugs = [fake_bug(ai_confidence=0.0), fake_bug(ai_confidence=0.1, review_status="accepted"),
            fake_bug(ai_confidence=0.75, review_status="edited"), fake_bug(ai_confidence=1.0)]
    c = analytics.compute(bugs, now=NOW)["confidence"]
    totals = [b["total"] for b in c["buckets"]]
    assert len(c["buckets"]) == 10 and c["buckets"][0]["label"] == "0–10%" and c["buckets"][-1]["label"] == "90–100%"
    assert totals == [1, 1, 0, 0, 0, 0, 0, 1, 0, 1]
    assert c["buckets"][1]["accepted"] == 1 and c["buckets"][7]["edited"] == 1 and c["buckets"][9]["pending"] == 1
    assert c["count"] == 4 and c["average"] == 0.46 and c["median"] == 0.42


def test_duplicate_score_buckets():
    bugs = [fake_bug(duplicates=[{"id": 1, "title": "x", "score": 0.45}, {"id": 2, "title": "y", "score": 0.92}]),
            fake_bug(duplicates=[{"id": 1, "title": "x", "score": 0.6}]),
            fake_bug(), fake_bug()]
    d = analytics.compute(bugs, now=NOW)["duplicates"]
    assert d["flagged"] == 2 and d["not_flagged"] == 2 and d["flag_rate"] == 50.0 and d["links"] == 3
    assert {b["label"]: b["count"] for b in d["score_buckets"]} == {
        "0–50%": 1, "50–60%": 0, "60–70%": 1, "70–80%": 0, "80–90%": 0, "90–100%": 1}


# ---------- review category validation ----------

def test_review_rejects_unknown_category_and_saves_nothing(client, make_bug):
    b = make_bug().json()
    r = client.post(f"/api/bugs/{b['id']}/review", json={"action": "edit", "category": "Banana"})
    assert r.status_code == 422
    after = client.get(f"/api/bugs/{b['id']}").json()
    assert after["review_status"] == "pending" and after["final"]["category"] is None


def test_review_accepts_every_supported_category(client, make_bug):
    b = make_bug().json()
    for cat in analytics.CATEGORIES:
        r = client.post(f"/api/bugs/{b['id']}/review", json={"action": "edit", "category": cat})
        assert r.status_code == 200 and r.json()["final"]["category"] == cat, cat


def test_blank_category_still_means_not_supplied(client, make_bug):
    b = make_bug().json()
    r = client.post(f"/api/bugs/{b['id']}/review", json={"action": "edit", "severity": "Low", "category": "  "})
    assert r.status_code == 200 and r.json()["final"]["category"] == b["ai"]["category"]
    assert client.post(f"/api/bugs/{b['id']}/review", json={"action": "edit", "category": ""}).status_code == 422
