# Manual Test Plan

QA Assistant – AI Bug Triage System · Team Bug-Busters1 · DEPI Software Tester track
Version 1.0 · 3 December 2026 · Author: Jana

Related documents: [Test cases](MANUAL_TEST_CASES.md) · [Execution report](TEST_EXECUTION_REPORT.md) · [Bug reports](BUG_REPORTS.md) · [Traceability matrix](TRACEABILITY_MATRIX.md)

## 1. Scope

**In scope:** the build on branch `jana/depi-work`. That covers:
- the React UI: Dashboard with stat tiles and analytics, Submit bug, and Review bugs
- the FastAPI backend: 9 endpoints under `/api`
- the local AI triage model and duplicate detection
- SQLite persistence

Requirement IDs come from `Functional_Requirements_QA_System.docx` (FR-AUTH, FR-BUG, FR-AI, FR-TC, FR-DASH, FR-REV). Error-handling and usability checks reference `Non-Functional Requirements.docx` (NFR-19, NFR-30).

**Out of scope, because these features are not implemented in the build:**
- FR-AUTH-01..03: login, roles and profile
- FR-TC-01..03: test-case module
- the bug detail page listed in NFR-19

These requirements are marked *Not implemented* in the traceability matrix. No test cases were executed against them.

**Not covered by this manual cycle:**
- performance and load (NFR-01..05)
- formal accessibility audit and keyboard-only walkthrough (NFR-19)
- cross-browser testing beyond Chromium
- the PostgreSQL path
- the optional LLM hook

## 2. Objectives

1. Confirm that every implemented functional requirement behaves as documented in the real running application, not only in unit tests.
2. Exercise validation, boundary values, error paths and the backend-unavailable state.
3. Confirm that review decisions and status changes persist, and that the dashboard and analytics reflect them.
4. Record only observed results. Raise a bug report only for a defect that was reproduced.

## 3. Test environment

| Item | Value |
|---|---|
| OS | Windows 11 Home 10.0.26200 |
| Backend | Python 3.15.2, FastAPI 0.165.1, SQLAlchemy 2.1.9, scikit-learn 1.9.1, Pydantic 2.14.4, uvicorn |
| Frontend | Node 26.14.0, Vite 5.4.21, React 18 |
| Browser | Chromium-based browser pane (interactive) and Microsoft Edge 158 headless (screenshots) |
| Test data | **Disposable** SQLite file outside the repository. Backend on port 8012, Vite on port 5174 with `/api` proxied to 8012. Started empty and was filled by the tests. |
| Demo data | `backend/qa_triage.db` (6 demo bugs) on ports 8000 and 5173. **Not used for testing**, except the one approved duplicate-detection walkthrough (MT-UI-08). Never reset or reseeded. |

How to rebuild the disposable stack:

```powershell
cd backend; $env:DATABASE_URL="sqlite:///C:/temp/qa_manualtest.db"; .venv\Scripts\python.exe -m uvicorn app.main:app --port 8012
```

Then start a second Vite instance whose `/api` proxy targets port 8012.

## 4. Approach

- **UI testing (MT-UI-\*):** run interactively in the browser by typing, clicking and selecting. After each step, read the UI state and cross-check it against the API. Key states are saved as screenshots.
- **API testing (MT-API-\*):** run over real HTTP against the running disposable backend by [`tools/api_manual_checks.py`](tools/api_manual_checks.py). Each status is computed from the live response, and the script writes [`evidence/api-execution-log.md`](evidence/api-execution-log.md). The script refuses to run against port 8000.
- **Automated regression:** the existing pytest suite (`backend/tests`, 108 tests) is run as a gate, but it is not counted as manual execution.
- **Techniques used:**
  - equivalence classes and boundary values (title lengths 2, 3, 200, 201 and 204; analytics days 6, 7, 365 and 366)
  - state transitions (review: pending → accepted/edited; status: Open → Resolved/Closed)
  - negative tests (invalid enums, missing fields, unknown ids)
  - fault injection (stopping the backend)

## 5. Entry and exit criteria

**Entry:**
- the build starts
- `GET /api/health` returns 200
- the pytest suite passes
- the disposable database is empty at the start
- the demo database is untouched

**Exit:**
- every planned case for an implemented requirement has been executed or has an explicit reason for not being executed
- every failure has a bug report with reproduction steps and evidence
- the execution report and traceability matrix are up to date
- the demo database is verified unchanged at the end

## 6. Risks and assumptions

| Risk or assumption | Handling |
|---|---|
| The AI model is trained on 67 seed examples, so its outputs are not ground truth | AI cases check the documented rules (crash or data-loss text gives Critical, priority follows severity, the category-to-team mapping, the 45% duplicate threshold), not "accuracy" |
| Testing could damage the demo data | A disposable database and separate ports were used, and the demo database row states were checked before and after |
| Mobile emulation in the browser pane reported a 470 px CSS viewport, not 375 px | Recorded as tested at 470 px; 375 px is not claimed |
| Single tester, single browser family | Recorded as a known limitation |
| No authentication exists, so security tests would only confirm the documented scope | Recorded as observations (MT-API-43/44), not passes of a security requirement |
