# Backend tests

`test_api.py` came with the MVP. Everything else here is the M6 suite: one file per area, plus `conftest.py` for the fixtures. 37 tests in the M6 suite; `test_analytics.py` (16 tests) and `test_demo_mode.py` (55 tests) came in with the merged team branch, which brings the total to 108, all against the backend API.

| File | Covers |
|---|---|
| `conftest.py` | `client` fixture (fresh SQLite DB per test via the `get_db` override) and `make_bug` factory |
| `test_triage_preview.py` | `POST /api/triage/preview` |
| `test_duplicates.py` | duplicate detection on `POST /api/bugs` |
| `test_status.py` | `PATCH /api/bugs/{id}/status` |
| `test_stats.py` | `GET /api/stats` |
| `test_review.py` | `POST /api/bugs/{id}/review` (extra paths) |
| `test_bugs_read_and_validation.py` | `GET /api/bugs`, `GET /api/bugs/{id}`, validation/error paths |
| `test_analytics.py` | `GET /api/analytics` (chart data, range limits) and review-category validation |
| `test_demo_mode.py` | 55 tests: `DEMO_MODE` read-only guard (all write calls and routes return 403; preview and reads work), idempotent `DEMO_SEED`, CORS allow-list, field length limits |

## Running them

```bash
cd backend
pip install -r requirements-dev.txt pytest-cov   # pytest-cov is optional
pytest -v                                         # whole suite
pytest --cov=app --cov-report=term-missing -v     # with coverage
```

Leave `LLM_API_KEY` unset. The suite tests the local model, and the LLM hook is not covered.

Total: **108** backend tests.

Frontend regression tests (BUG-001..005, demo mode, field limits) live in `frontend/tests/errors.test.js`. Run them with `cd frontend && npm test` (21 tests).

Always run pytest with `DATABASE_URL` pointing to a throwaway file, or leave it to `conftest.py`. Never run it against `backend/qa_triage.db`.
