# Render deployment settings (read-only public demo)

Prepared 3 December 2026 on branch `jana/depi-work`. **Nothing has been deployed.** These settings are for the team to apply after the approvals listed in section 6.

## 1. What makes a public demo acceptable

| Control | Where | Behaviour |
|---|---|---|
| `DEMO_MODE=1` | `backend/app/main.py` (`demo_read_only` middleware), `backend/app/settings.py` | **Deny by default:** every `POST`, `PUT`, `PATCH` and `DELETE` returns **403**, except `POST /api/triage/preview`, which saves nothing. Write routes added later are blocked automatically. `GET` endpoints work normally. |
| `DEMO_SEED=1` | `backend/app/demo_seed.py`, run at startup | Inserts the 6 fixed demo bugs (same titles, AI results and review/status states as the team demo) only when they are missing, so it is idempotent. It skips any database that holds non-demo bugs, refuses the team DB URL `sqlite:///./qa_triage.db`, and never updates or deletes rows. |
| `CORS_ORIGINS` | `backend/app/settings.py` | An explicit allow-list. `*` and wildcard entries are refused. When unset, only `http://localhost:5173` and `http://127.0.0.1:5173` are allowed. Methods are limited to GET, POST, PATCH and OPTIONS, the only header allowed is `Content-Type`, and credentials are off. |
| Field limits | `backend/app/main.py` (`BugIn`), `frontend/src/errors.js` | Title 200, description/steps/expected/actual 5000, environment 200, reporter 100 characters. Longer input gets a 422 error, shown as e.g. "Description must be 5000 characters or fewer." |
| UI | `frontend/src/App.jsx`, `GET /api/meta` | Shows a banner: "Public demo, read-only". Submit, Accept and Edit are hidden or disabled and the Status selector is disabled. The server enforces the rule regardless of what the UI does. |
| Local AI only | `backend/app/ai.py` | With `LLM_API_KEY` unset (required for the demo), the preview uses the local TF-IDF and logistic-regression model and makes no external calls. |

## 2. Render services

### Backend: Web Service
| Setting | Value |
|---|---|
| Repository / branch | `Bug-Busters1/qa-ai-bug-triage`, `jana/depi-work` (once pushed) |
| Root Directory | `backend` |
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/health` |
| Instance type | Free (sleeps after 15 minutes idle; the first request after that takes about a minute) |

**Environment variables (backend):**

| Name | Value | Secret? |
|---|---|---|
| `PYTHON_VERSION` | `3.14.10` | no |
| `DEMO_MODE` | `1` | no |
| `DEMO_SEED` | `1` | no |
| `DATABASE_URL` | `sqlite:///./render_demo.db` | no |
| `CORS_ORIGINS` | `https://<frontend-name>.onrender.com` (the static site's exact URL, no trailing slash) | no |
| `LLM_API_KEY`, `LLM_API_URL`, `LLM_MODEL` | **do not set** | – |
| `DUP_THRESHOLD` | leave unset (default 0.45) | no |

The file `.python-version` at the repository root also says `3.14.10`. The environment variable is the setting Render documents for this, so set it as well.

### Frontend: Static Site
| Setting | Value |
|---|---|
| Root Directory | `frontend` |
| Build Command | `npm ci && npm run build` |
| Publish Directory | `dist` |
| Redirect/Rewrite rule | Source `/api/*` → Destination `https://<backend-name>.onrender.com/api/*`, Action **Rewrite** |

No frontend environment variables are needed. `API_TARGET` only affects the local Vite dev server. Optionally set `NODE_VERSION` (Vite 5 needs Node 18+). The build was verified locally on Node 26.14 only.

## 3. Data on Render
- The free plan's filesystem is temporary. `render_demo.db` is recreated empty at each restart, sleep or redeploy, and `DEMO_SEED` refills it with the same 6 bugs. Because `DEMO_MODE` blocks writes, every visitor sees the same data, and each restart brings it back to that state.
- The team database `backend/qa_triage.db` is git-ignored (`*.db`), so it is never uploaded. The seeder also refuses its URL.
- Render Postgres is **not** needed for this demo. A free Postgres database expires after 30 days, and the PostgreSQL path is untested (risk R-14).

## 4. How this was verified (3 December 2026, locally)
- **Automated:** `backend/tests/test_demo_mode.py` (55 tests):
  - every write call and every registered write route returns 403 in demo mode, and the data is unchanged afterwards
  - the preview (local model) and every GET work
  - seeding is idempotent across three app restarts, refills only missing demo bugs, skips foreign data, and refuses the team DB URL
  - the seeded bugs match the six demo bugs
  - CORS allow-list and wildcard refusal
  - every field limit is enforced at its boundary
- **Live**, on a scratch DB with `DEMO_MODE=1`, `DEMO_SEED=1` and `CORS_ORIGINS=http://localhost:5181`:
  - **10 write calls** all returned 403: `POST /api/bugs`, `POST /api/bugs/1/review` (accept), `POST /api/bugs/2/review` (edit), `PATCH /api/bugs/1/status`, `PUT /api/bugs/1`, `DELETE /api/bugs/1`, `DELETE /api/bugs`, `PATCH /api/bugs/1`, `POST /api/bugs/`, `POST /api/stats`
  - the hash of the bug list was the same before and after; the preview returned Critical/P1 from `local-ml`
  - 5 GET endpoints returned 200
  - an allowed origin got the CORS header and `https://evil.example` did not
  - after 3 server starts there were still exactly 6 bugs, with the same stats as the team demo (5 Open / 1 Resolved, 4 pending, 50%)
  - UI: banner shown, no Accept/Edit buttons, Status disabled, Submit disabled, live preview working. A forced submit showed the read-only message. Screenshot: `docs/testing/evidence/phase6/DEMO-MODE-read-only-banner.jpg`
- **Normal mode** (DEMO_MODE unset): Accept and Submit still save; all 53 original backend tests pass.
- **Not verified:**
  - Python 3.14.10 itself: tests ran on 3.15.2. Linux x86_64 wheels for 3.14 were confirmed on PyPI for numpy, scipy, scikit-learn, pydantic-core and psycopg2-binary.
  - Render's `/api/*` rewrite to another host
  - behaviour on Render itself

## 5. Remaining risks for a public demo
- **No rate limiting.** Anyone can call `POST /api/triage/preview` and the GET endpoints repeatedly. Limits cap the size of each request, but a flood could still slow the free instance or keep it awake (and the free plan's monthly hours are limited).
- **Everything shown is public.** Only the fixed demo data is served, so nothing confidential should ever be put in `demo_seed.py`.
- **No authentication** (R-01). Demo mode makes the API read-only; it does not add logins. Never deploy with `DEMO_MODE` unset.
- **Untested platform details:** see the "Not verified" list in section 4.
- **Cold starts:** about a minute after 15 idle minutes. Open the site shortly before presenting.

## 6. Steps that still need your approval
1. **Push** `jana/depi-work` to both repositories. This first needs write access for your GitHub account; the last push got a 403.
2. **Connect Render** to the Bug-Busters1 GitHub organisation. A GitHub org admin may have to approve the Render app.
3. **Create** the two Render services with the settings above. Check that `DEMO_MODE=1` is set **before** the first deploy.
4. **After the first deploy, check:**
   - `GET /api/meta` → `"demo_mode": true`
   - `POST /api/bugs` → 403
   - the dashboard shows 6 bugs
   - the browser console has no CORS errors
5. **Decide** who may share the public URL, and when to delete the services after the presentation.
