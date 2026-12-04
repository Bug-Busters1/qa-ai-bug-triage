# Test Execution Report

QA Assistant – AI Bug Triage System · Bug-Busters1 · cycle executed 3 December 2026 · tester: Jana

The report counts only tests that were actually executed. The details are in [MANUAL_TEST_CASES.md](MANUAL_TEST_CASES.md), with raw output in [`evidence/`](evidence/).

## 0. Phase 6 retest after the defect fixes (3 December 2026)

All four defects from cycle 1 were fixed. The full suites were then executed again on disposable databases. Raw output: [`evidence/phase6/ui-retest-log.md`](evidence/phase6/ui-retest-log.md) and [`evidence/phase6/api-execution-log.md`](evidence/phase6/api-execution-log.md).

| Suite | Executed | PASS | FAIL | Observation | Cycle 1 |
|---|---|---|---|---|---|
| Manual UI (MT-UI-01..26) | 26 | **26** | 0 | – | 21 PASS / 5 FAIL |
| Manual API (MT-API-01..44), script | 44 | **42** | 0 | 2 (MT-API-43/44: no auth, open CORS, both documented MVP scope; the script's own checks pass, 44/44) | 42 PASS / 2 observations |
| Automated backend (`pytest`) | 53 | **53** | 0 | – | 53 / 53 |
| Automated frontend (`npm test`, new) | 17 | **17** | 0 | – | did not exist |
| Frontend production build (`npm run build`) | 1 | **built** | 0 | – | not recorded |

Note added 4 December 2026: the team branch was merged after this retest. The backend suite is now 108 tests and the frontend suite 21, both passing. The counts in the table above are what was executed in this cycle, on the code as it stood then.

| Defect | Status after Phase 6 | Re-tested by |
|---|---|---|
| BUG-001 preview not refreshed on Actual result | Fixed, verified | MT-UI-04, 05; frontend tests |
| BUG-002 raw or technical errors; silent preview failure | Fixed, verified | MT-UI-02, 07, 24; frontend tests |
| BUG-003 review actions fail silently | Fixed, verified (Accept, Save decision and Status all executed) | MT-UI-22; frontend tests |
| BUG-004 backend down shows "No bugs found." | Fixed, verified | MT-UI-23, 25; frontend tests |
| BUG-005 filter row overflows at 375 px (**new**, found in the retest) | Fixed, verified | MT-UI-21; frontend test |

**Correction to cycle 1:** MT-UI-21 had been recorded as PASS "at 470 px". The retest showed that the emulator's 470 px was caused by the overflowing filter row at a real 375 px viewport (`clientWidth` 375, `scrollWidth` 470). That result is now recorded as BUG-005. After the fix, the 375 px width is verified.

**Differences from cycle 1:** MT-UI-08 was run on the test stack this time, not on the demo database. The test data differ (7–8 bugs instead of 9), so the absolute tile values differ. The same rules were checked.

The sections below are the original cycle 1 report, kept unchanged as the baseline.

## 1. Summary (cycle 1, before the fixes)

| Suite | Executed | PASS | FAIL | BLOCKED | Observation | Not executed |
|---|---|---|---|---|---|---|
| Manual UI (MT-UI-01..26) | 26 | 21 | 5 | 0 | – | – |
| Manual API (MT-API-01..44) | 44 | 42 | 0 | 0 | 2 | – |
| Unimplemented requirements (FR-AUTH-*, FR-TC-*, bug detail page) | 0 | – | – | – | – | all (not built) |
| Automated regression (`pytest`, backend) | 53 | 53 | 0 | 0 | – | – |

The 5 UI failures come from 4 distinct defects. MT-UI-07 and MT-UI-24 share BUG-002. See [BUG_REPORTS.md](BUG_REPORTS.md).

| Defect | Severity | Priority | Failed cases |
|---|---|---|---|
| BUG-001 Live AI suggestion not refreshed when Actual result changes | Medium | P2 | MT-UI-04 |
| BUG-002 Raw or technical submit errors; silent preview failure | Medium | P3 | MT-UI-07, MT-UI-24 |
| BUG-003 Review action fails silently | Medium | P2 | MT-UI-22 |
| BUG-004 Backend down shows "No bugs found." and hides tiles | Medium | P3 | MT-UI-23 |

No Critical or High defects were found. All four defects are in frontend error handling or state refresh. Every backend rule tested behaved as documented.

## 2. What was verified

- **Bug submission and validation:**
  - title of 3–200 characters after trimming, with the boundaries 2, 3, 200, 201 and 204 tested
  - a required description
  - all FR-BUG-01 fields stored
- **AI prediction:**
  - severity, priority (derived from severity), category, summary, owning team and confidence returned on preview and stored on creation
  - the crash/data-loss safety rule
  - security and UI/UX categorisation
- **Duplicate detection:**
  - shown in the live panel, the flash message and the bug card
  - snapshot stored at creation, threshold 0.45, at most 3 entries
  - no match for unrelated text
- **Review:**
  - accept, edit and cancel
  - an edit with unchanged values is stored as accepted
  - invalid severity and unknown category rejected
  - the blank-category fallback
- **Status:** Open → Resolved → Closed, without changing the review state; invalid values rejected.
- **Dashboard and analytics:**
  - tiles and acceptance rate recalculated after each action
  - the 7/30/90-day range selector
  - "Hide charts" remembered across reloads
  - range limits of 7–365 enforced by the API
  - agreement labelled as agreement, not accuracy
- **Empty states:** the empty database, and a search with no results.
- **Persistence:** decisions and status survive a page reload and a backend restart.
- **Responsive:** no horizontal overflow and a 2-column stats grid at a 470 px CSS viewport.
- **API behaviour:** 404 for unknown ids, 422 for invalid input, newest-first ordering, literal `%` in search.

## 3. Evidence

| File | Content |
|---|---|
| `evidence/api-execution-log.md` | 44 API checks with the live response for each |
| `evidence/ui-execution-log.md` | captured UI and API output for MT-UI-01..26 |
| `evidence/MT-UI-01-empty-state-desktop.png` | empty dashboard |
| `evidence/MT-UI-dashboard-populated-desktop.png` | dashboard and list after the test actions (9 bugs) |
| `evidence/BUG-004-backend-down-no-bugs-found.png` | backend-down state |
| `tools/api_manual_checks.py` | the script that executed the API cases, so the run can be repeated |

**Phase 6 evidence** (`evidence/phase6/`, screenshots taken in the browser pane during the retest):

| File | Content |
|---|---|
| `ui-retest-log.md` | captured output for MT-UI-01..26 after the fixes |
| `api-execution-log.md` | 44 API checks, rerun on a fresh disposable backend |
| `BUG-001-fixed-preview-refreshes-on-actual-result.jpg` | panel shows Critical / P1 after Actual result is typed |
| `BUG-002-fixed-plain-title-error.jpg` | readable title-length message and help text |
| `BUG-002-fixed-backend-down-submit-and-preview.jpg` | "Your report was not saved…" and "AI suggestion unavailable…" |
| `BUG-003-fixed-accept-failure-shown.jpg` | failed Accept reported on the card |
| `BUG-004-fixed-backend-down-errors-shown.jpg` | statistics, analytics and list each report the outage; Retry offered |
| `BUG-005-fixed-mobile-375-filters-wrap.jpg` | Review page at 375 px with no horizontal scroll |
| `MT-UI-25-recovered-dashboard.jpg` | dashboard after Retry, once the backend is back |

The existing screenshots in `docs/screenshots/01–04` predate this cycle and are not used as evidence here.

## 4. Known limitations of this cycle

- **Not tested, because not built:** FR-AUTH-01..03, FR-TC-01..03 and the bug detail page named in NFR-19.
- **Accessibility (NFR-19):** no keyboard-only walkthrough and no automated scan were run.
- **Responsive testing:** cycle 1 checked at "470 px" only. *Phase 6:* verified at 375 px, which found and fixed BUG-005. Real devices were not tested.
- **Browsers:** only Chromium-based browsers were used. Firefox and Safari were not tested.
- **Not exercised:** performance and load, the PostgreSQL configuration, and the optional LLM hook.
- **Model quality:** AI accuracy was not measured. The model is trained on 67 examples, and one stored bug (#7, a checkout issue) was categorised as Security at 42% confidence. This is recorded as an observation because no accuracy target is approved (NFR assumption A5).
- **Security observations:** the API has no authentication and allows any CORS origin (MT-API-43/44). Both are documented MVP scope, but they mean the backend must not be exposed publicly as it is.

## 5. Recommendation

*Phase 6:* BUG-001..004, plus BUG-005 found in the retest, are fixed and verified. The recommendation below is the cycle 1 text.


The core triage flow is fit for a supervised demo. Before the final demo, fix BUG-003 and BUG-001 (P2), since both can mislead a reviewer. BUG-002 and BUG-004 should be fixed when the error-state design in `design/` (frames 03 and 05) is implemented.

## 6. Data safety

*Phase 6:*
- The demo DB was fingerprinted before and after the retest, with an identical SHA-256 of all rows.
- One misconfigured test-server start served the demo DB for read-only requests. It was caught and stopped before any write. See `evidence/phase6/ui-retest-log.md`.
- `scripts/seed_demo.py` was not run.


All destructive and repeatable tests ran against a disposable database. The demo database `backend/qa_triage.db` was checked after the cycle: still 6 bugs, in the same states as before (#3 edited, #4 Resolved, #6 accepted, the rest pending and Open).
