# QA Assistant System & Smart AI-Powered Bug Triage (MVP)

Bug Busters1 · DEPI · 2026-2027

This is the working MVP of the triage core. A person files a bug, the local model suggests severity, priority, category, a summary and an owner, duplicates get flagged, and a human accepts or edits the suggestion. It runs offline with no API key.

## What is built, against the FR list

| Requirement | Status |
|---|---|
| FR-BUG-01 create bug (title, description, steps, expected/actual, environment) | Done |
| FR-BUG-02 status Open/Resolved/Closed | Done |
| FR-BUG-03 search + filters (text, review state, severity) | Done |
| FR-AI-01..03 analyse text, suggest severity/priority, category | Done (local TF-IDF + logistic regression, trained at startup on `backend/app/seed_data.py`) |
| FR-AI-04 duplicate detection | Done (TF-IDF cosine similarity, threshold 0.45, top 3) |
| FR-AI-05 summary | Basic extractive summary (title + first sentence), not an LLM summary |
| FR-AI-06 suggest assignee | Rule-based: category -> team (Backend/Frontend/Security/DevOps) |
| FR-REV-01/02/03 accept or edit, store final decision | Done; acceptance rate shown on the dashboard |
| FR-DASH-01/02/04 counters + acceptance-rate KPI | Done (counters, acceptance rate, review funnel, agreement and confidence charts). FR-DASH-04 test-result progress needs FR-TC, so it is not built |
| FR-AUTH-*, RBAC, profile | **Not implemented** |
| FR-TC-* test cases | **Not implemented** |
| FR-DASH-03 charts | Done: Analytics section on the dashboard, data from `GET /api/analytics?days=7..365` |

## Running it

You need Python 3.10+ and Node 18+ (last verified 3 Dec 2026 on Python 3.15.2 and Node 26.14).

```bash
# backend, http://localhost:8000, docs at /docs
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt                 # pinned runtime deps + pytest
uvicorn app.main:app --reload --port 8000

# frontend, http://localhost:5173, in a second terminal
cd frontend
npm install
npm run dev

# optional demo data, third terminal, backend running.
# Run it ONCE on an empty database: every run adds the same 5 bugs again.
# It posts 5 bugs through the API, so only use it on an empty database.
python scripts/seed_demo.py
```

**Presenting the demo:** the six demo bugs are seeded by the app itself, so a fresh clone needs no database file. Start the backend with `DATABASE_URL=sqlite:///./demo_session.db` and `DEMO_SEED=1`, and leave `DEMO_MODE` unset because it makes the API read-only. On Windows, `scripts/run_demo_copy.ps1 -Fresh` does the same and binds both servers to this computer only. See [docs/demo/DEMO_GUIDE.md](docs/demo/DEMO_GUIDE.md). The API has no authentication, so do not expose it publicly.

**Environment variables (backend; none are secrets):**

| Name | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./qa_triage.db` | database |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | browser origins allowed to call the API; `*` is refused |
| `DEMO_MODE` | off | `1` makes the API read-only (403 on every write except `POST /api/triage/preview`) |
| `DEMO_SEED` | off | `1` seeds the 6 fixed demo bugs at startup, idempotently; never into a DB with other data |
| `DUP_THRESHOLD` | `0.45` | duplicate similarity threshold |
| `LLM_API_KEY` / `LLM_API_URL` / `LLM_MODEL` | unset | optional LLM hook; keep unset for demos |

Python is pinned in `.python-version` (3.14.10, for Render). Runtime deps are pinned in `backend/requirements.txt` and test deps in `backend/requirements-dev.txt`. Render settings: [docs/demo/RENDER_DEPLOYMENT.md](docs/demo/RENDER_DEPLOYMENT.md).

**Testing against a throwaway backend:** start the frontend with `API_TARGET=http://127.0.0.1:8012` (PowerShell: `$env:API_TARGET="http://127.0.0.1:8012"`) to proxy `/api` there instead of `:8000`.

The database is a SQLite file at `backend/qa_triage.db` by default. For PostgreSQL, run `docker compose up -d db`, then `export DATABASE_URL=postgresql://qa:qa@localhost:5432/qa_triage` before starting the backend. Same SQLAlchemy models either way. I have not run the PostgreSQL path in this build.

## Tests

```bash
cd backend && pytest -q        # 108 tests (53 core + 55 demo-mode/CORS/limits), temporary SQLite DBs
cd frontend && npm test        # 21 frontend regression tests (Node's built-in runner, no extra packages)
cd frontend && npm run build   # production build
```

## API

`POST /api/bugs` · `GET /api/bugs?q=&status=&review=&severity=` · `GET /api/bugs/{id}` · `POST /api/bugs/{id}/review` (`{"action":"accept"}` or `{"action":"edit","severity":"High"}`) · `PATCH /api/bugs/{id}/status` · `POST /api/triage/preview` (suggestion without saving) · `GET /api/stats` · `GET /api/analytics?days=30` (chart data, 7-365) · `GET /api/health` · `GET /api/meta` (demo-mode flag and field limits)

On review, `category` must be one of the eight model categories (Functional, API, Security, Performance, UI/UX, Compatibility, Localization, Deployment); anything else returns 422.

## Notes on the AI

- It works offline, no key. The training set is 67 labelled examples, so accuracy is demo level. Adding real bugs to `seed_data.py` is what improves it.
- `backend/models/qa_triage_model.pkl` is committed (written by `backend/train_model.py`), but the app does not load it. It trains the model in memory from `seed_data.py` on first use.
- Safety rule: text containing crash / data loss / corruption / injection / auth bypass is always raised to Critical.
- Optional LLM hook: set `LLM_API_KEY` (and optionally `LLM_API_URL`, `LLM_MODEL`; OpenAI-compatible). If it fails, the local model is used. The hook is untested.

## Structure

```
backend/   FastAPI app (app/main.py, ai.py, models.py, db.py), tests/
frontend/  React + Vite UI (src/App.jsx, api.js, errors.js), tests/
scripts/   seed_demo.py (empty DB only), run_demo_copy.ps1 (demo launcher: DEMO_SEED into backend/demo_session.db)
docs/screenshots/
```
