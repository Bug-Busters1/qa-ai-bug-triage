# QA Assistant System & Smart AI-Powered Bug Triage (MVP)

Bug Busters1 · DEPI · 2026-2027. Working MVP of the triage core: a human reports a bug, the AI suggests severity / priority / category / summary / owner and flags duplicates, and a human accepts or edits the suggestion.

## What is implemented (vs. the FR list)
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
| FR-DASH-01/02/04 counters + acceptance-rate KPI | Done (basic counters; no charts yet) |
| FR-AUTH-*, RBAC, profile | **Not implemented** |
| FR-TC-* test cases | **Not implemented** |
| FR-DASH-03 charts | **Not implemented** (data is available at `GET /api/stats`) |

## Run it
Requirements: Python 3.10+, Node 18+.

```bash
# 1) backend (http://localhost:8000, docs at /docs)
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 2) frontend (http://localhost:5173) - in a second terminal
cd frontend
npm install
npm run dev

# 3) optional demo data (third terminal, backend running)
python scripts/seed_demo.py
```

Database: SQLite file (`backend/qa_triage.db`) by default. For PostgreSQL: `docker compose up -d db`, then `export DATABASE_URL=postgresql://qa:qa@localhost:5432/qa_triage` before starting the backend. (PostgreSQL path uses the same SQLAlchemy models; it was not run in the MVP build.)

## Tests
```bash
cd backend && pytest -q        # 10 API/AI tests, use a temporary SQLite DB
```

## API
`POST /api/bugs` · `GET /api/bugs?q=&status=&review=&severity=` · `GET /api/bugs/{id}` · `POST /api/bugs/{id}/review` (`{"action":"accept"}` or `{"action":"edit","severity":"High"}`) · `PATCH /api/bugs/{id}/status` · `POST /api/triage/preview` (suggestion without saving) · `GET /api/stats` · `GET /api/health`

## AI notes
- Works offline, no API key. The training set is ~70 hand-written examples, so accuracy is demo-level; adding real bugs to `seed_data.py` improves it.
- Safety rule: text containing crash / data loss / corruption / injection / auth bypass is always raised to Critical.
- Optional LLM hook: set `LLM_API_KEY` (and optionally `LLM_API_URL`, `LLM_MODEL`; OpenAI-compatible). If it fails, the local model is used. The hook is untested.

## Structure
```
backend/   FastAPI app (app/main.py, ai.py, models.py, db.py), tests/
frontend/  React + Vite UI (src/App.jsx)
scripts/   seed_demo.py
docs/screenshots/
```
