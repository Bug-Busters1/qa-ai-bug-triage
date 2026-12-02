"""POST /api/bugs/{id}/review - paths not covered by the original suite."""


def review(client, bug_id, **body):
    return client.post(f"/api/bugs/{bug_id}/review", json=body)


def test_accept_copies_ai_suggestion_and_stamps_time(client, make_bug):
    b = make_bug().json()
    j = review(client, b["id"], action="accept").json()
    assert j["final"] == {"severity": b["ai"]["severity"], "priority": b["ai"]["priority"],
                          "category": b["ai"]["category"]}
    assert j["reviewed_at"] is not None


def test_edit_single_field_keeps_other_ai_values(client, make_bug):
    b = make_bug().json()
    new_sev = "Low" if b["ai"]["severity"] != "Low" else "High"
    j = review(client, b["id"], action="edit", severity=new_sev).json()
    assert j["final"]["severity"] == new_sev
    assert j["final"]["priority"] == b["ai"]["priority"]
    assert j["final"]["category"] == b["ai"]["category"]
    assert j["review_status"] == "edited"
    # an "edit" that equals the AI suggestion counts as accepted
    same = review(client, b["id"], action="edit", severity=b["ai"]["severity"]).json()
    assert same["review_status"] == "accepted"


def test_accept_after_edit_restores_ai_values(client, make_bug):
    b = make_bug().json()
    review(client, b["id"], action="edit", severity="Low", priority="P4")
    j = review(client, b["id"], action="accept").json()
    assert j["review_status"] == "accepted" and j["final"]["severity"] == b["ai"]["severity"]


def test_review_error_paths(client, make_bug):
    bug_id = make_bug().json()["id"]
    for body in [{"action": "reject"}, {"action": "edit", "severity": "Urgent"},
                 {"action": "edit", "priority": "P9"}, {}]:
        assert review(client, bug_id, **body).status_code == 422, body
    assert review(client, 999, action="accept").status_code == 404

