# M6 extended automated tests (Bug-Busters1)

New files for `backend/tests/` of the QA Assistant & Smart AI Bug Triage repo.
The original `tests/test_api.py` is unchanged and must stay in place.

| File | Covers |
|---|---|
| `conftest.py` | `client` fixture (fresh SQLite DB per test via `get_db` override) and `make_bug` factory |
| `test_triage_preview.py` | `POST /api/triage/preview` |
| `test_duplicates.py` | duplicate detection on `POST /api/bugs` |
| `test_status.py` | `PATCH /api/bugs/{id}/status` |
| `test_stats.py` | `GET /api/stats` |
| `test_review.py` | `POST /api/bugs/{id}/review` (extra paths) |
| `test_bugs_read_and_validation.py` | `GET /api/bugs`, `GET /api/bugs/{id}`, validation/error paths |

## Run
```bash
# copy the files from this tests/ folder into backend/tests/
cd backend
pip install -r requirements.txt pytest-cov
pytest -v                                         # whole suite
pytest --cov=app --cov-report=term-missing -v     # with coverage
```
Make sure `LLM_API_KEY` is not set (the optional LLM hook is not tested).

## Known failing tests (real defects, kept on purpose)
See the M6 report, section "Defects found". Failing tests are not marked xfail so the defects stay visible.
