"""GET /api/bugs, GET /api/bugs/{id}, and input validation on POST /api/bugs."""


# ---- GET /api/bugs/{id} -------------------------------------------------
def test_get_bug_returns_all_submitted_fields(client, make_bug):
    payload = dict(steps="s1", expected="works", actual="fails", environment="Chrome 120", reporter="sara")
    created = make_bug(**payload).json()
    got = client.get(f"/api/bugs/{created['id']}").json()
    assert got == created
    assert {k: got[k] for k in payload} == payload
    assert got["created_at"] is not None


def test_get_bug_error_paths(client):
    r = client.get("/api/bugs/12345")
    assert r.status_code == 404 and r.json() == {"detail": "Bug not found"}
    assert client.get("/api/bugs/abc").status_code == 422


# ---- GET /api/bugs (list + filters) ------------------------------------
def test_list_empty_then_newest_first(client, make_bug):
    assert client.get("/api/bugs").json() == []
    ids = [make_bug(title=f"Problem {n}", description=f"text {n}").json()["id"] for n in range(3)]
    assert [b["id"] for b in client.get("/api/bugs").json()] == ids[::-1]


def test_search_matches_title_and_description_case_insensitive(client, make_bug):
    a = make_bug(title="Invoice PDF is blank", description="Download gives empty file").json()
    b = make_bug(title="Header misaligned", description="The invoice total overlaps the logo").json()
    make_bug(title="Typo in footer", description="Copyright misspelled")
    found = {x["id"] for x in client.get("/api/bugs", params={"q": "INVOICE"}).json()}
    assert found == {a["id"], b["id"]}


def test_filters_by_review_state_and_human_severity(client, make_bug):
    a = make_bug(title="Problem A", description="aaa").json()
    b = make_bug(title="Problem B", description="bbb").json()
    client.post(f"/api/bugs/{a['id']}/review", json={"action": "accept"})
    assert [x["id"] for x in client.get("/api/bugs?review=accepted").json()] == [a["id"]]
    assert [x["id"] for x in client.get("/api/bugs?review=pending").json()] == [b["id"]]
    assert client.get("/api/bugs?review=edited").json() == []
    # human severity decision wins over the AI suggestion
    client.post(f"/api/bugs/{b['id']}/review", json={"action": "edit", "severity": "Low"})
    assert b["id"] in [x["id"] for x in client.get("/api/bugs?severity=Low").json()]
    if b["ai"]["severity"] != "Low":
        assert b["id"] not in [x["id"] for x in client.get(f"/api/bugs?severity={b['ai']['severity']}").json()]


def test_invalid_filters_and_routes(client):
    for query in ["status=Done", "severity=Urgent", "review=maybe"]:
        assert client.get(f"/api/bugs?{query}").status_code == 422, query
    assert client.get("/api/nope").status_code == 404
    assert client.delete("/api/bugs/1").status_code == 405


def test_search_treats_percent_as_literal_character(client, make_bug):
    hit = make_bug(title="Discount shows 50% instead of 5%", description="wrong rate").json()
    make_bug(title="Typo in footer", description="Copyright misspelled")
    assert [x["id"] for x in client.get("/api/bugs", params={"q": "%"}).json()] == [hit["id"]]


# ---- Validation on POST /api/bugs --------------------------------------
INVALID_PAYLOADS = [
    {},
    {"title": "valid title"},
    {"description": "valid description"},
    {"title": "ab", "description": "valid description"},
    {"title": "valid title", "description": "ab"},
    {"title": "x" * 201, "description": "valid description"},
    {"title": 123, "description": ["not", "a", "string"]},
]


def test_create_invalid_payload_is_422_and_saves_nothing(client):
    for payload in INVALID_PAYLOADS:
        assert client.post("/api/bugs", json=payload).status_code == 422, payload
    r = client.post("/api/bugs", content="{not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422
    assert client.get("/api/bugs").json() == []


def test_create_boundary_lengths_and_optional_defaults(client):
    j = client.post("/api/bugs", json={"title": "abc", "description": "abc"}).json()
    assert (j["steps"], j["expected"], j["actual"], j["environment"], j["reporter"]) == ("",) * 5
    assert client.post("/api/bugs", json={"title": "x" * 200, "description": "abc"}).status_code == 201


def test_create_rejects_whitespace_only_title(client):
    r = client.post("/api/bugs", json={"title": "     ", "description": "valid description"})
    assert r.status_code == 422

