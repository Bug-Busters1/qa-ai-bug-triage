# Phase 6 UI retest log (after the defect fixes)

Executed 3 December 2026 by Jana, with Claude Code driving the browser. The values below were copied from the page and the API during the run. Nothing was reconstructed afterwards.

## Environment

| Item | Value |
|---|---|
| Test stack | Vite dev server on `http://localhost:5180` with `API_TARGET=http://127.0.0.1:8012`, proxying to a backend on `:8012` that used a throwaway SQLite file in the session's temp folder. The backend started with an empty database. |
| API stack | A separate throwaway backend on `:8013` with its own empty database, used for `tools/api_manual_checks.py`. Log: [`api-execution-log.md`](api-execution-log.md). |
| Demo stack | Not used. `backend/qa_triage.db` was not written to (see "Data safety"). |
| Browser | Chromium-based browser pane in the Claude desktop app. Default viewport 1024×768. Mobile preset 375×812. |
| Build | branch `jana/depi-work`, working tree with the Phase 6 fixes (`frontend/src/errors.js`, `api.js`, `App.jsx`, `styles.css`) |
| Input method | MT-UI-02..05 were typed with real keystrokes. Later form fills used the React value setter plus an `input` event, which runs the same `onChange` handler. Clicks were real DOM clicks. |

## Results

| ID | Before (cycle 1) | Captured output after the fixes | Result |
|---|---|---|---|
| MT-UI-01 | PASS | Empty DB: tiles `0 / 0 / 0 / 0 / -`; every chart card shows "No bugs yet…"; the agreement card shows "No reviewed bugs yet…"; the list shows "No bugs found." | PASS |
| MT-UI-02 | PASS | `ab` → button disabled, help text "Title must be at least 3 characters. · 2/200", `aria-invalid="true"`; `    ab    ` → disabled, the same message (10/200); `abc` → enabled, help "3–200 characters · 3/200", panel `High P2 Functional · Confidence 36%` | PASS, now with visible feedback |
| MT-UI-03 | PASS | "Export button does nothing" / "Clicking the export button…" → panel `High P2 Functional · Confidence 53% · Backend Team` | PASS |
| MT-UI-04 | **FAIL (BUG-001)** | Actual result "The application crashes and all data is lost" typed. Right afterwards the panel shows "Updating suggestion…" over the old values. After 2 s: `Critical P1 Functional · Confidence 60%`. Screenshot `BUG-001-fixed-preview-refreshes-on-actual-result.jpg`. In a second run the duplicate score also refreshed (83% → 100%) because duplicate matching reads `actual` too. | **PASS** |
| MT-UI-05 | PASS (with mismatch) | Submit → flash `Bug #1 created. AI suggested Critical / P1 / Functional.`, which matches the panel | PASS |
| MT-UI-06 | PASS | 200-character title → `Bug #2 created. AI suggested Medium / P3 / Functional.` | PASS |
| MT-UI-07 | **FAIL (BUG-002)** | 204 characters typed → the field keeps 200 (`maxLength`), counter `200/200`. With the field limit bypassed by script (value set to 204 characters): help text "Title must be 200 characters or fewer. · 204/200", Submit disabled. With the form then force-submitted (`requestSubmit()`): the server's 422 is shown as "Your report was not saved. Title must be 200 characters or fewer." Screenshot `BUG-002-fixed-plain-title-error.jpg` | **PASS** |
| MT-UI-08 | PASS (demo stack) | Re-run on the **test** stack, not the demo DB: "Cannot login with valid credentials" → panel `High P2 Functional · 74% · Possible duplicates #7 Login fails with valid credentials (54% similar)`; flash `Bug #8 created. AI suggested High / P2 / Functional. Possible duplicate found!`; card #8 "⚠ Possible duplicate of: #7 (54%)" | PASS |
| MT-UI-09 | PASS | Edit on #5, then Cancel → UI `pending`, buttons `Accept AI suggestion / Edit`; API `pending`, final values null | PASS |
| MT-UI-10 | PASS | Edit on #5 (AI Low/P4/UI-UX), set Medium / P3, Save → card `edited`, badges "Medium P3 UI/UX (AI said Low/P4/UI/UX)"; API `edited`, final values Medium/P3/UI/UX | PASS |
| MT-UI-11 | PASS | Accept on #4 → UI `accepted`; API final values Critical/P1/Security = AI values | PASS |
| MT-UI-12 | PASS | Status of #2 → Closed → UI `Closed`; API `status: Closed`, `review_status: pending` | PASS |
| MT-UI-13 | PASS | After 10–12: `7 Total · 6 Open · 5 Pending review · 2 Critical · 50%` (1 accepted out of 2 reviewed) | PASS |
| MT-UI-14 | PASS | Search `DISCOUNT` → `bug-6, bug-3` | PASS |
| MT-UI-15 | PASS | #6 edited first (category Security → Functional, via the UI). Then search `DISCOUNT` + Edited → `bug-6` | PASS |
| MT-UI-16 | PASS | Severity Critical → UI `bug-4, bug-1`; `GET /api/bugs?severity=Critical` → `bug-4, bug-1` | PASS |
| MT-UI-17 | PASS | Search `zzqx nothing matches` → 0 cards, "No bugs found." | PASS |
| MT-UI-18 | PASS | 7 days → "Nov 27 – Dec 3", 30 days → "Nov 4 – Dec 3", 90 days → "Sep 5 – Dec 3"; each shows "7 bugs in this range." | PASS |
| MT-UI-19 | PASS | Hide charts, then reload → only "Show charts", 0 chart headings; Show charts → 9 chart headings | PASS |
| MT-UI-20 | PASS | After reload: #5 edited, #4 accepted, #6 edited, #2 Closed; tiles `7 · 6 · 4 · 2 · 33.3%` | PASS |
| MT-UI-21 | PASS at "470 px" | **Corrected.** Mobile preset: `clientWidth` 375 but `scrollWidth` 470. The "All severities" filter ended at x=471. The cycle-1 run took `innerWidth` 470 to be the viewport; that 470 was the overflow. Filed as **BUG-005** and fixed. After the fix: `innerWidth` 375, `scrollWidth` 375, no element wider than the viewport, stats grid `162.563px 162.563px` (2 columns); the Submit tab also has `scrollWidth` 375. Screenshot `BUG-005-fixed-mobile-375-filters-wrap.jpg` | **FAIL → fixed → PASS at 375 px** |
| MT-UI-22 | **FAIL (BUG-003)** | Backend stopped with the page loaded. Accept on #7 → card stays `pending`, alert "Accepting the AI suggestion failed. The server could not complete the request (HTTP 500). Check that the backend is running, then try again." Save decision on #3 → stays `pending`, still in edit mode, alert "Saving the decision failed. …". Status of #1 → Resolved → select returns to `Open`, alert "Changing the status failed. …". Console: no "Uncaught" messages. Screenshot `BUG-003-fixed-accept-failure-shown.jpg` | **PASS** (all three write paths executed) |
| MT-UI-23 | **FAIL (BUG-004)** | Backend stopped, page reloaded → alerts "Could not load statistics. …", "Could not load analytics. Check that the backend is running.", "Could not load bugs. … [Retry]". The page no longer says "No bugs found." Screenshot `BUG-004-fixed-backend-down-errors-shown.jpg` | **PASS** |
| MT-UI-24 | **FAIL (BUG-002)** | Backend stopped; "Profile photo upload fails" filled in → panel "AI suggestion unavailable. The server could not complete the request (HTTP 500). …"; Submit → "Your report was not saved. The server could not complete the request (HTTP 500). …"; form values kept. Screenshot `BUG-002-fixed-backend-down-submit-and-preview.jpg` | **PASS** |
| MT-UI-25 | PASS | Backend restarted, **Retry** clicked (no page reload) → no alerts, 7 cards, 9 chart headings, tiles `7 · 6 · 4 · 2 · 33.3%`. The actions that failed during the outage were not recorded (#7 and #3 still pending, #1 still Open). Screenshot `MT-UI-25-recovered-dashboard.jpg` | PASS |
| MT-UI-26 | PASS | "How often reviewers kept the AI's suggestion. Agreement, not accuracy." and "…This measures agreement with reviewers, not AI accuracy." | PASS |

**Totals: 26 executed, 26 PASS, 0 FAIL.**

## Found and fixed during the retest

- MT-UI-25 first run: **Retry** reloaded only the bug list, while the statistics and analytics errors stayed until a page reload. Retry now refreshes every panel. The re-run above is after that change.
- MT-UI-21: BUG-005, see above.
- Submit form: the "Your report was not saved" message stayed visible after the user edited the form. It is now cleared on any field change.

## Data safety

- Before any test, `backend/qa_triage.db` was copied and fingerprinted: 6 bugs, SHA-256 of all rows `af5a84cb…66bc62`.
- One test-backend start did not apply `DATABASE_URL`, because of quoting in the launcher, and it served the demo DB on :8012. This was noticed from the stats (6 bugs instead of 0) before any action. Only GET requests were made, and that server was stopped at once.
- After all tests the fingerprint was identical.
- The launcher was replaced by a `.cmd` wrapper, and every later run was checked to start with 0 bugs.
