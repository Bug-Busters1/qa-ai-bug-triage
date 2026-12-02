"""POST /api/triage/preview"""
SEVERITIES = {"Critical", "High", "Medium", "Low"}
PRIORITY_FOR = {"Critical": "P1", "High": "P2", "Medium": "P3", "Low": "P4"}


def preview(client, **kw):
    body = {"title": "Slow dashboard", "description": "Dashboard takes 20 seconds to load"}
    body.update(kw)
    return client.post("/api/triage/preview", json=body)


def test_preview_response_shape_and_determinism(client):
    r = preview(client)
    assert r.status_code == 200
    j = r.json()
    assert {"severity", "priority", "category", "summary", "assignee", "confidence", "source", "duplicates"} <= j.keys()
    assert j["severity"] in SEVERITIES
    assert 0.0 <= j["confidence"] <= 1.0
    assert j["source"] == "local-ml"
    assert j["duplicates"] == []  # empty database
    assert preview(client).json() == j  # same input, same output


def test_preview_priority_and_assignee_follow_rules(client):
    cases = [
        ("Slow dashboard", "Dashboard takes 20 seconds to load"),
        ("Button text cut off", "The submit button label overflows on mobile layout"),
        ("SQL injection in search box", "A quote in the search field shows a database error"),
    ]
    for title, description in cases:
        j = preview(client, title=title, description=description).json()
        assert j["priority"] == PRIORITY_FOR[j["severity"]], title
    assert j["category"] == "Security" and j["assignee"] == "Security Team"


def test_preview_reports_duplicates_without_saving(client, make_bug):
    existing = make_bug(title="Checkout page shows blank screen",
                        description="After clicking pay the checkout page is blank").json()
    r = preview(client, title="Blank screen on checkout page",
                description="Clicking pay leads to a blank checkout page")
    assert [d["id"] for d in r.json()["duplicates"]] == [existing["id"]]
    assert len(client.get("/api/bugs").json()) == 1  # nothing was saved


def test_preview_rejects_short_title(client):
    assert preview(client, title="ab").status_code == 422

