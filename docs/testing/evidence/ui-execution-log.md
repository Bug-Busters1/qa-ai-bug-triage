# UI execution log

Executed 3 December 2026 by Jana (with Claude Code driving the browser). Values below are copied from what the page and the API returned during the run; nothing is reconstructed afterwards.

## Environment

| Item | Value |
|---|---|
| Test stack (all MT-UI cases except MT-UI-08) | Vite dev server on `http://localhost:5174` proxying `/api` to a backend on `http://127.0.0.1:8012`, using a throwaway SQLite file outside the repository. Started empty. |
| Demo stack (MT-UI-08 only) | `http://localhost:5173` → backend `:8000` → `backend/qa_triage.db`. Used once, with the owner's approval, during the demo walkthrough that created demo bug #6. |
| Browser | Chromium-based browser pane in the Claude desktop app (interactive steps); Microsoft Edge 158 headless (saved screenshots) |
| Build | branch `jana/depi-work`, uncommitted working tree of 3 Dec 2026 (analytics feature included) |

## Results with captured output

| ID | Captured output |
|---|---|
| MT-UI-01 | Tiles `0 / 0 / 0 / 0 / -`; every chart card shows "No bugs yet. Charts appear once bugs are submitted."; agreement card shows "No reviewed bugs yet. Agreement appears after the first accept or edit."; list shows "No bugs found." Screenshot: `MT-UI-01-empty-state-desktop.png` |
| MT-UI-02 | title `ab` → button `disabled: true`, panel "Start typing a title and description…"; title `    ab    ` → `disabled: true`; title `abc` → `disabled: false`, panel `High P2 Functional · Confidence 36% · Suggested owner: Backend Team · Summary: abc. Valid description text` |
| MT-UI-03 | title "Export button does nothing", description "Clicking the export button on the reports page has no visible effect" → panel `High P2 Functional · Confidence 53% · Suggested owner: Backend Team` |
| MT-UI-04 | Then Actual result "The application crashes and all data is lost" typed, 2 s wait → panel unchanged: `High P2 Functional · Confidence 53%`. Same form sent to `POST /api/triage/preview` → `["Critical","P1","Functional",0.6]`. **FAIL → BUG-001** |
| MT-UI-05 | Enter pressed → flash `Bug #1 created. AI suggested Critical / P1 / Functional.` (stored value differs from what the panel showed, see BUG-001) |
| MT-UI-06 | 200-character title → flash `Bug #2 created. AI suggested Medium / P3 / Performance.` |
| MT-UI-07 | 204-character title → error element text: `{"detail":[{"type":"string_too_long","loc":["body","title"],"msg":"String should have at most 200 characters","input":"Search results page …","ctx":{"max_length":200}}]}`; live panel reverted to "Start typing a title and description to see the AI triage." **FAIL → BUG-002** |
| MT-UI-08 | Demo stack: title "Cannot login with valid credentials" → panel `High P2 Functional · Confidence 74% · Possible duplicates #1 Login fails with valid credentials (49% similar)`; after submit, flash `Bug #6 created. AI suggested High / P2 / Functional. Possible duplicate found!`. Test stack: card #7 shows "⚠ Possible duplicate of: #3 (49%)" (visible in `MT-UI-dashboard-populated-desktop.png`) |
| MT-UI-09 | Edit on #6 then Cancel → UI `pending`, buttons `Accept AI suggestion / Edit`; API `review_status: pending`, `final: {null, null, null}` |
| MT-UI-10 | Edit on #6, severity Medium, priority P3, Save → UI `#6 … edited … Medium P3 UI/UX (AI said Low/P4/UI/UX)`; API `review_status: edited`, `final: {severity: Medium, priority: P3, category: UI/UX}` |
| MT-UI-11 | Accept on #5 → UI `accepted`; API `accepted`, `final: {Critical, P1, Security}` (= AI values) |
| MT-UI-12 | Status of #2 → Closed → UI select `Closed`; API `status: Closed`, `review_status: pending` (unchanged) |
| MT-UI-13 | Tiles after MT-UI-10..12: `9 Total · 6 Open · 4 Pending review · 3 Critical · 60% AI acceptance rate` (3 accepted / 5 reviewed = 60%) |
| MT-UI-14 | Search `DISCOUNT` → cards `bug-7, bug-3` |
| MT-UI-15 | Search `DISCOUNT` + review filter Edited → `bug-7` |
| MT-UI-16 | Severity filter Critical → UI `bug-5, bug-4, bug-1`; API `GET /api/bugs?severity=Critical` → `bug-5, bug-4, bug-1` |
| MT-UI-17 | Search `zzqx nothing matches` → 0 cards, message "No bugs found." |
| MT-UI-18 | Range 30 → "Per day (UTC), Nov 4 – Dec 3"; 7 → "Nov 27 – Dec 3 / 9 bugs in this range."; 90 → "Sep 5 – Dec 3 / 9 bugs in this range."; network: `GET /api/analytics?days=7 → 200`, `days=90 → 200` |
| MT-UI-19 | Hide charts, reload → only button "Show charts", 0 chart cards; Show charts restores them |
| MT-UI-20 | After reload: #6 `edited`, #5 `accepted`, #2 `Closed`, tiles `9 · 6 · 4 · 3 · 60%` |
| MT-UI-21 | Mobile emulation (requested 375×812, page reported `innerWidth` 470 CSS px): `scrollWidth` 470, no element wider than the viewport, stats grid `162.563px 162.563px` (2 columns) |
| MT-UI-22 | Backend stopped; Accept on #9 → card stays `pending`, no message on the page; console `Uncaught (in promise) Error: Internal Server Error at req (api.js:3) at async act (App.jsx)`. **FAIL → BUG-003** |
| MT-UI-23 | Backend stopped, page reloaded → no stat tiles; analytics card "Could not load analytics. Check that the backend is running."; list "No bugs found." although 9 bugs exist. Screenshot: `BUG-004-backend-down-no-bugs-found.png`. **FAIL → BUG-004** |
| MT-UI-24 | Backend stopped; valid bug submitted → error text `Internal Server Error`; form values kept; live panel "Start typing a title and description…". **FAIL → BUG-002** (technical message, silent preview failure) |
| MT-UI-25 | Backend restarted, page reloaded → tiles `9 · 6 · 4 · 3 · 60%`, 9 cards, no analytics error. `GET /api/stats` total 9 |
| MT-UI-26 | Agreement card text: "How often reviewers kept the AI's suggestion. Agreement, not accuracy." and "This measures agreement with reviewers, not AI accuracy." |

## Observation (not filed as a defect)

Card #7 "Discount code not applied to checkout total" was classified by the model as High / P2 / **Security** (confidence 42%, owner Security Team); the reviewer corrected it. The model is trained on 67 seed examples and no accuracy target has been approved (NFR document, assumption A5), so this is recorded as a model-quality observation, not a defect.
