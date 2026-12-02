# Backend tests

`test_api.py` came with the MVP. Everything else here is the M6 suite: one file per area, plus `conftest.py` for the fixtures. 37 tests in total, all against the backend API.

| File | Covers |
|---|---|
| `conftest.py` | `client` fixture (fresh SQLite DB per test via the `get_db` override) and `make_bug` factory |
| `test_triage_preview.py` | `POST /api/triage/preview` |
| `test_duplicates.py` | duplicate detection on `POST /api/bugs` |
| `test_status.py` | `PATCH /api/bugs/{id}/status` |
| `test_stats.py` | `GET /api/stats` |
| `test_review.py` | `POST /api/bugs/{id}/review` (extra paths) |
| `test_bugs_read_and_validation.py` | `GET /api/bugs`, `GET /api/bugs/{id}`, validation/error paths |

## Running them

```bash
cd backend
pip install -r requirements.txt pytest-cov
pytest -v                                         # whole suite
pytest --cov=app --cov-report=term-missing -v     # with coverage
```

Leave `LLM_API_KEY` unset. The suite tests the local model, and the LLM hook is not covered.

## Two tests are red on purpose

TC-A17 and TC-A20 fail because the application is wrong, not the test: a whitespace-only title gets saved, and a `%` in the search box is read as a wildcard. They are not marked xfail, so the two defects stay visible in every run. Both are written up in the M6 report under "The two defects".
