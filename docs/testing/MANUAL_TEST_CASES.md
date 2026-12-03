# Manual Test Cases

Executed 3 December 2026 on the disposable test stack described in the [test plan](MANUAL_TEST_PLAN.md). The *Actual result* column summarises what was observed. The raw captured output is in [`evidence/ui-execution-log.md`](evidence/ui-execution-log.md) and [`evidence/api-execution-log.md`](evidence/api-execution-log.md).

Status values: PASS · FAIL · BLOCKED · NOT EXECUTED.

**Phase 6 retest (3 Dec 2026):** after the defect fixes, all 26 UI cases and all 44 API checks were executed again on disposable databases: UI 26/26 PASS, API 42 PASS + 2 observations. The *Actual result* column keeps the cycle 1 observation. The *Status* column shows how each changed case moved. Retest output: [`evidence/phase6/ui-retest-log.md`](evidence/phase6/ui-retest-log.md). The Phase 6 test stack was Vite :5180 (`API_TARGET=http://127.0.0.1:8012`) → backend :8012 with a disposable DB.

Common precondition for MT-UI: test stack running (Vite :5174 → backend :8012, disposable DB). The UI cases run in the order listed, so a later case can use data created by an earlier one.

## A. UI test cases (executed in the browser)

| ID | FR | Module | Preconditions | Steps | Test data | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|---|
| MT-UI-01 | FR-DASH-01, FR-DASH-02, FR-DASH-03 | Dashboard, empty state | Empty DB | Open the app | none | Tiles show 0 and "-" for the rate; every chart card shows an empty-state message; list says "No bugs found." | As expected (screenshot MT-UI-01) | PASS |
| MT-UI-02 | FR-BUG-01 | Submit, validation | Submit tab open | 1. Type a title of 2 chars 2. Type a padded title 3. Type a 3-char title | `ab`; `    ab    `; `abc`; description "Valid description text" | Button disabled for 1 and 2, enabled for 3 | Disabled, disabled, enabled | PASS |
| MT-UI-03 | FR-AI-01, FR-AI-02, FR-AI-03, FR-AI-05, FR-AI-06 | Submit, live AI | Valid title and description | Wait about 1 s | "Export button does nothing" / "Clicking the export button on the reports page has no visible effect" | Panel shows severity, priority, category, confidence, owner and summary | High / P2 / Functional, 53%, Backend Team, summary shown | PASS |
| MT-UI-04 | FR-AI-01, FR-AI-02 | Submit, live AI | MT-UI-03 state | Type into Actual result; wait 2 s | Actual: "The application crashes and all data is lost" | Panel refreshes to the suggestion the server returns for the full form (Critical / P1) | Panel still High / P2; the API returns Critical / P1 for the same form | FAIL (BUG-001) → **PASS** (Phase 6 retest) |
| MT-UI-05 | FR-BUG-01, FR-AI-02, FR-AI-03 | Submit | MT-UI-04 state | Press Enter / Submit | as above | Bug saved; flash names the id and the AI result; Review tab opens | "Bug #1 created. AI suggested Critical / P1 / Functional." | PASS |
| MT-UI-06 | FR-BUG-01 | Submit, boundary | Submit tab | Submit a title of exactly 200 chars | 200-char title, valid description | Accepted | Bug #2 created | PASS |
| MT-UI-07 | FR-BUG-01, NFR-30 | Submit, error handling | Submit tab | Submit a title of 204 chars | 204-char title | Clear message, for example "Title must be 200 characters or fewer", ideally before submitting | Raw JSON `{"detail":[{"type":"string_too_long",…}]}` shown; live panel silently resets | FAIL (BUG-002) → **PASS** (Phase 6 retest) |
| MT-UI-08 | FR-AI-04 | Submit, duplicates | Demo stack with bug #1 "Login fails with valid credentials" | Type a similar bug; submit | "Cannot login with valid credentials" / "Correct password gives an invalid credentials error when the user tries to login" | Panel lists #1 with similarity at least 45%; flash says a possible duplicate was found; card shows the warning | #1 at 49%; "Possible duplicate found!"; test stack card #7 shows "Possible duplicate of: #3 (49%)" | PASS |
| MT-UI-09 | FR-REV-01 | Review | Pending bug #6 | Edit, then Cancel | none | Nothing saved; still pending | UI pending; API pending, final values null | PASS |
| MT-UI-10 | FR-REV-01, FR-REV-02 | Review, edit | Pending bug #6 (AI Low/P4/UI-UX) | Edit; set Medium and P3; Save decision | Medium, P3 | Saved as edited; card shows the final values plus "(AI said …)" | "edited … Medium P3 UI/UX (AI said Low/P4/UI/UX)"; API agrees | PASS |
| MT-UI-11 | FR-REV-01, FR-REV-02 | Review, accept | Pending bug #5 | Accept AI suggestion | none | Accepted; final values equal the AI values | accepted; final Critical/P1/Security = AI | PASS |
| MT-UI-12 | FR-BUG-02 | Status | Bug #2 Open | Status → Closed | Closed | Status saved; review state unchanged | Closed; review still pending | PASS |
| MT-UI-13 | FR-DASH-01, FR-DASH-02, FR-DASH-04, FR-REV-03 | Dashboard | After MT-UI-10..12 | Read the tiles | none | Tiles recalculated: 9 total, 6 open, 4 pending, rate 3/5 = 60% | 9 · 6 · 4 · 3 Critical · 60% | PASS |
| MT-UI-14 | FR-BUG-03 | Search | Bugs #3 and #7 mention "discount" | Type the term in search | `DISCOUNT` | Case-insensitive match: #7 and #3 | bug-7, bug-3 | PASS |
| MT-UI-15 | FR-BUG-03 | Filters | MT-UI-14 state | Review filter = Edited | Edited | Only #7 | bug-7 | PASS |
| MT-UI-16 | FR-BUG-03 | Filters | Clear search and filters | Severity filter = Critical | Critical | Same list as `GET /api/bugs?severity=Critical` | UI and API both show 5, 4, 1 | PASS |
| MT-UI-17 | FR-BUG-03 | Search, empty result | none | Search for a term that matches nothing | `zzqx nothing matches` | "No bugs found." and no cards | As expected | PASS |
| MT-UI-18 | FR-DASH-03, FR-DASH-04 | Analytics, date range | 9 bugs | Change "Bugs created over time" to 7, 30 and 90 days | 7 / 30 / 90 | Range label and request change (`days=7/30/90`) | Labels Nov 27–Dec 3, Nov 4–Dec 3, Sep 5–Dec 3; requests returned 200 | PASS |
| MT-UI-19 | FR-DASH-03 | Analytics | Charts shown | Hide charts; reload; Show charts | none | Choice remembered across reload | Hidden after reload; restored with Show | PASS |
| MT-UI-20 | FR-REV-02, FR-BUG-02 | Persistence | After MT-UI-10..12 | Reload the page | none | Decisions and status still present | #6 edited, #5 accepted, #2 Closed; tiles unchanged | PASS |
| MT-UI-21 | NFR-19 (main pages usable) | Responsive layout | Mobile emulation | Load the dashboard | Viewport reported as 470 px CSS | No horizontal scroll; stats in 2 columns | No overflow; 2 columns. 375 px not verified (see plan §6) | PASS (at 470 px) → corrected: **FAIL at 375 px (BUG-005)** → **PASS** after fix (Phase 6) |
| MT-UI-22 | NFR-30 | Error handling | Page loaded, then backend stopped | Click Accept on #9 | none | User sees that the action failed | No message; card unchanged; uncaught promise error in console | FAIL (BUG-003) → **PASS** (Phase 6 retest) |
| MT-UI-23 | NFR-30 | Backend unavailable | Backend stopped | Reload the app | none | Each area says the data could not be loaded | Analytics card shows a correct message, but tiles vanish and the list says "No bugs found." with 9 bugs stored | FAIL (BUG-004) → **PASS** (Phase 6 retest) |
| MT-UI-24 | NFR-30 | Backend unavailable | Backend stopped | Submit a valid bug | "Profile photo upload fails" | Plain-language error; form kept | "Internal Server Error"; form kept; live panel silently empty | FAIL (BUG-002) → **PASS** (Phase 6 retest) |
| MT-UI-25 | FR-BUG-02, FR-REV-02 | Recovery | After MT-UI-22..24 | Restart backend; reload | none | All data back; no loss | 9 bugs; tiles 9 · 6 · 4 · 3 · 60% | PASS |
| MT-UI-26 | FR-REV-03 | Analytics wording | Reviewed bugs exist | Read the agreement card | none | Labelled as agreement, not accuracy | "Agreement, not accuracy." present | PASS |

## B. API test cases (executed over HTTP)

Preconditions for all: disposable backend on :8012. The steps for each case are the request shown, sent by `docs/testing/tools/api_manual_checks.py`. Actual values are in the API execution log.

| ID | FR | Module | Request / test data | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| MT-API-01 | (infrastructure) | Health | `GET /api/health` | 200 `{status: ok}` | 200 `{"status":"ok"}` | PASS |
| MT-API-02 | FR-BUG-01, FR-AI-01..03, FR-AI-05, FR-AI-06 | Create | `POST /api/bugs` with all 7 fields | 201; fields stored; AI filled; Open; pending | 201; Medium/P3/Functional, owner Backend Team, source local-ml | PASS |
| MT-API-03 | FR-BUG-01 | Validation | title `ab` | 422 | 422 string_too_short | PASS |
| MT-API-04 | FR-BUG-01 | Validation | title `   ab   ` | 422 (trimmed) | 422 | PASS |
| MT-API-05 | FR-BUG-01 | Validation | title of 201 chars | 422 | 422 string_too_long | PASS |
| MT-API-06 | FR-BUG-01 | Validation | description missing | 422 | 422 missing | PASS |
| MT-API-07 | FR-BUG-01 | Validation | description of spaces only | 422 | 422 | PASS |
| MT-API-08 | FR-BUG-01 | Validation | count after MT-API-03..07 | nothing stored | total unchanged | PASS |
| MT-API-09 | FR-AI-02 | AI rule | "App crashes when saving profile…data is lost" | Critical / P1 | Critical / P1 | PASS |
| MT-API-10 | FR-AI-03, FR-AI-06 | AI | SQL injection text | Security, Critical, Security Team | as expected | PASS |
| MT-API-11 | FR-AI-03, FR-AI-06 | AI | layout overlap text | UI/UX, Frontend Team | Low / UI/UX / Frontend Team | PASS |
| MT-API-12 | FR-AI-02 | AI | all stored bugs | priority follows severity (Critical=P1 … Low=P4) | 0 mismatches of 6 | PASS |
| MT-API-13 | FR-AI-05 | AI | all stored bugs | summary starts with the title and is at most 240 chars | 0 failures | PASS |
| MT-API-14 | FR-AI-01 | Preview | `POST /api/triage/preview` | 200; nothing saved | total 6 → 6 | PASS |
| MT-API-15 | FR-AI-04 | Duplicates | preview of a near-duplicate | lists the original with score at least 0.45 | #3 at 0.64 | PASS |
| MT-API-16 | FR-AI-04 | Duplicates | create the near-duplicate | snapshot stored, at most 3 entries | #3 at 0.49 | PASS |
| MT-API-17 | FR-AI-04 | Duplicates | create an unrelated bug | `duplicates = []` | [] | PASS |
| MT-API-18 | FR-BUG-03 | List | `GET /api/bugs` | newest first | 8 … 1 | PASS |
| MT-API-19 | FR-BUG-03 | Search | `q=DISCOUNT` | case-insensitive | #7, #3 | PASS |
| MT-API-20 | FR-BUG-03 | Search | `q=100%` | `%` treated literally | 0 rows | PASS |
| MT-API-21 | FR-BUG-03 | Search | term with no match | [] | 0 rows | PASS |
| MT-API-22 | FR-BUG-03 | Filters | `status=Pending` | 422 | 422 | PASS |
| MT-API-23 | FR-BUG-02 | Read | `GET /api/bugs/{id}` | 200 | 200 | PASS |
| MT-API-24 | FR-BUG-02 | Read | `GET /api/bugs/999999` | 404 | 404 "Bug not found" | PASS |
| MT-API-25 | FR-REV-01, FR-REV-02 | Review | accept | accepted; final = AI; reviewed_at set | as expected | PASS |
| MT-API-26 | FR-REV-01, FR-REV-02 | Review | edit with different values | edited | edited, final Low/P4 | PASS |
| MT-API-27 | FR-REV-02 | Review | edit with the AI's own values | accepted | accepted | PASS |
| MT-API-28 | FR-REV-01 | Review | edit with no fields | 422 | 422 | PASS |
| MT-API-29 | FR-REV-01, FR-AI-03 | Review | category `Banana` | 422 listing the 8 categories | 422 | PASS |
| MT-API-30 | FR-REV-01 | Review | severity `Urgent` | 422 | 422 | PASS |
| MT-API-31 | FR-REV-01 | Review | blank category plus a severity | 200; category falls back to the AI value | 200 | PASS |
| MT-API-32 | FR-REV-01 | Review | missing id | 404 | 404 | PASS |
| MT-API-33 | FR-BUG-03, FR-REV-02 | Filters | severity filter after edit | uses the human value | #7 listed | PASS |
| MT-API-34 | FR-BUG-03 | Filters | `review=edited` | only edited bugs | #7 | PASS |
| MT-API-35 | FR-BUG-02 | Status | → Resolved | Resolved; review untouched | Resolved / edited | PASS |
| MT-API-36 | FR-BUG-02 | Status | → Closed | Closed | Closed | PASS |
| MT-API-37 | FR-BUG-02, FR-BUG-03 | Status | `status=Closed` filter | only the closed bug | #8 | PASS |
| MT-API-38 | FR-BUG-02 | Status | status `Done` | 422 | 422 | PASS |
| MT-API-39 | FR-BUG-02 | Status | missing id | 404 | 404 | PASS |
| MT-API-40 | FR-DASH-01, FR-DASH-02, FR-DASH-04, FR-REV-03 | Stats | `GET /api/stats` vs stored rows | counts and rate match | total 8, pending 5, rate 66.7 | PASS |
| MT-API-41 | FR-DASH-03, FR-DASH-04 | Analytics | `GET /api/analytics` | total equals stats | 8 = 8 | PASS |
| MT-API-42 | FR-DASH-03 | Analytics | `days=6, 7, 90, 365, 366` | 422, 200, 200, 200, 422 | as expected | PASS |
| MT-API-43 | (observation, NFR-06..10) | Security | CORS preflight from a foreign origin | documented `allow_origins=*` | `access-control-allow-origin: *` | Observation |
| MT-API-44 | (observation, FR-AUTH-*) | Security | write with no credentials | documented: no authentication in the MVP | 201 | Observation |

## C. Not executed

| Area | Reason |
|---|---|
| FR-AUTH-01..03 (login, RBAC, profile) | Not implemented in the build. Designed as planned screens 09–11, 13 and 16 in `design/` |
| FR-TC-01..03 (test-case module) | Not implemented. Designed as planned screens 14–15 |
| Bug detail page (NFR-19) | Not implemented in the UI; the API exists (MT-API-23) |
| Keyboard-only walkthrough and automated accessibility scan (NFR-19) | Not run in this cycle |
| Performance and load (NFR-01..05), PostgreSQL path, LLM hook, browsers other than Chromium | Out of scope for this manual cycle (see the plan) |
