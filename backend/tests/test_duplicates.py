"""Duplicate detection through POST /api/bugs (duplicates field)."""
CHECKOUT = {"title": "Checkout page shows blank screen",
            "description": "After clicking pay the checkout page is blank"}
CHECKOUT_DUP = {"title": "Blank screen on checkout page",
                "description": "Clicking pay leads to a blank checkout page"}


def test_duplicate_entry_shape_and_persistence(client, make_bug):
    first = make_bug(**CHECKOUT).json()
    assert first["duplicates"] == []  # nothing to match against
    created = make_bug(**CHECKOUT_DUP).json()
    dup = created["duplicates"][0]
    assert dup["id"] == first["id"] and dup["title"] == first["title"]
    assert 0.45 <= dup["score"] <= 1.0  # default DUP_THRESHOLD is 0.45
    assert client.get(f"/api/bugs/{created['id']}").json()["duplicates"] == created["duplicates"]


def test_unrelated_bug_is_not_flagged(make_bug):
    make_bug(**CHECKOUT)
    other = make_bug(title="Typo in footer", description="Copyright word is misspelled").json()
    assert other["duplicates"] == []


def test_duplicates_capped_at_three_and_sorted_by_score(make_bug):
    for _ in range(4):
        make_bug(**CHECKOUT)
    dups = make_bug(**CHECKOUT_DUP).json()["duplicates"]
    assert len(dups) == 3
    scores = [d["score"] for d in dups]
    assert scores == sorted(scores, reverse=True)

