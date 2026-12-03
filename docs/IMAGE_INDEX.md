# Image index

QA Assistant – AI Bug Triage System · Bug-Busters1 · prepared 3 December 2026

This document lists every image in the project and says what kind of image each one is. The kind matters:

| Kind | Meaning |
|---|---|
| **Application screenshot** | A capture of the real running React app. |
| **Test evidence** | An application screenshot cited as evidence for a specific manual test case or defect. |
| **Design mockup** | A frame exported from the HTML prototype in `design/prototype/`. It shows a design, **not** the running app. Frames 09–16 are planned screens that the MVP does not have. |
| **Diagram / graphic** | A design or presentation diagram. Not a screenshot. |

The design work is an HTML prototype with PNG, PDF and SVG exports. **There is no native Figma (`.fig`) file.** See `design/README.md` §3.

All paths are relative to the root of the `qa-ai-bug-triage` repository unless the section says otherwise.

## 1. Final demo captures (application screenshots, 3 December 2026)

Folder: `docs/testing/evidence/final-demo/`

**How they were captured.** The capture used the local Public Demo Mode at `http://localhost:5181`, where the backend runs with `DEMO_MODE` on (`GET /api/meta` → `"demo_mode": true`). A script drove headless Microsoft Edge over the DevTools protocol. Desktop captures use a 1440 × 900 viewport at device scale 1. Mobile captures use 375 × 812 with mobile emulation. No write action was performed. The only POST was the AI preview (`/api/triage/preview`), which demo mode allows. `GET /api/stats` returned the same values before and after the run: 6 bugs, 5 Open, 4 pending review, 50% acceptance.

**What the page reported during the capture:**
- Tiles: `6 Total bugs · 5 Open · 4 Pending review · 2 Critical · 50% AI acceptance rate`
- Bugs #1–#6 listed
- No Accept or Edit buttons on any card
- All 6 status selects `disabled`
- Submit button `disabled`
- Mobile: `innerWidth` 375 and `scrollWidth` 375, so there was no horizontal scroll

| Path | Shows |
|---|---|
| `desktop/01-dashboard-analytics.png` | Read-only banner, the 5 stat tiles and all 9 analytics charts: bug status, severity, priority, bugs over time, category, review funnel, duplicate detection, AI vs human agreement, AI confidence |
| `desktop/02-bug-list-six-demo-bugs.png` | Review bugs tab: search and filters plus the six demo bugs #6–#1 |
| `desktop/03-review-cards-edited-accepted-pending.png` | Close-up of the review cards. #6 is accepted and has a duplicate warning (#1, 49%). #5 is pending. #4 is pending and Resolved. #3 is edited and shows "(AI said Medium/P3/Performance)". The project has no separate bug-detail page; these cards are the review view. |
| `desktop/04-ai-preview-sample-bug.png` | Submit bug tab filled with the sample bug "Export button does nothing", with Actual result "The application crashes and all data is lost". The live AI suggestion is **Critical / P1 / Functional**, 60%, Backend Team. |
| `desktop/05-read-only-banner-and-disabled-submit.png` | The demo banner, the note "Saving is disabled in this read-only demo…" and the disabled **Submit bug** button. Charts are collapsed with "Hide charts" so everything fits in one image. |
| `desktop/00-full-page-review-tab.png` | The whole page on the Review tab, from top to bottom (reference) |
| `mobile/06-mobile-375-dashboard-top.png` | 375 px phone view, first screen: wrapped banner and stat tiles in 2 columns |
| `mobile/07-mobile-375-full-page-review.png` | 375 px phone view, whole page: charts stacked in one column, filters and the six bug cards |

## 2. Test evidence from the manual test cycles

### Cycle 1, before the fixes (`docs/testing/evidence/`)
Captured with headless Edge. Described in `docs/testing/evidence/ui-execution-log.md`.

| Path | Test / defect | Shows |
|---|---|---|
| `docs/testing/evidence/MT-UI-01-empty-state-desktop.png` | MT-UI-01 | Empty dashboard |
| `docs/testing/evidence/MT-UI-dashboard-populated-desktop.png` | MT-UI-08 | Dashboard and list after the test actions (9 bugs); card #7 flagged as a duplicate |
| `docs/testing/evidence/BUG-004-backend-down-no-bugs-found.png` | MT-UI-23, BUG-004 (failure) | Backend down: the list wrongly says "No bugs found." |

### Phase 6 retest, after the fixes (`docs/testing/evidence/phase6/`)
Captured in the browser pane. Described in `docs/testing/evidence/phase6/ui-retest-log.md`.

| Path | Test / defect | Shows |
|---|---|---|
| `docs/testing/evidence/phase6/BUG-001-fixed-preview-refreshes-on-actual-result.jpg` | MT-UI-04, BUG-001 | Preview changes to Critical / P1 after Actual result is typed |
| `docs/testing/evidence/phase6/BUG-002-fixed-plain-title-error.jpg` | MT-UI-07, BUG-002 | Readable title-length message |
| `docs/testing/evidence/phase6/BUG-002-fixed-backend-down-submit-and-preview.jpg` | MT-UI-24, BUG-002 | "Your report was not saved…" and "AI suggestion unavailable…" |
| `docs/testing/evidence/phase6/BUG-003-fixed-accept-failure-shown.jpg` | MT-UI-22, BUG-003 | Failed Accept reported on the card |
| `docs/testing/evidence/phase6/BUG-004-fixed-backend-down-errors-shown.jpg` | MT-UI-23, BUG-004 | Each panel reports the outage; Retry offered |
| `docs/testing/evidence/phase6/BUG-005-fixed-mobile-375-filters-wrap.jpg` | MT-UI-21, BUG-005 | Review page at 375 px, no horizontal scroll |
| `docs/testing/evidence/phase6/MT-UI-25-recovered-dashboard.jpg` | MT-UI-25 | Dashboard after Retry, once the backend is back |
| `docs/testing/evidence/phase6/DEMO-MODE-read-only-banner.jpg` | Demo mode (referenced in `docs/demo/RENDER_DEPLOYMENT.md`) | Read-only demo banner |

## 3. Earlier application screenshots (`docs/screenshots/`)

These are real captures of the app from before the manual test cycles. `TEST_EXECUTION_REPORT.md` does not use them as evidence. For the current build, use §1.

| Path | Shows |
|---|---|
| `docs/screenshots/01-review-list.png` | Review bugs list |
| `docs/screenshots/02-submit-live-ai-and-duplicate.png` | Submit form with the live AI suggestion and a duplicate warning |
| `docs/screenshots/03-after-submit-duplicate-flagged.png` | List after submitting, with a duplicate flagged |
| `docs/screenshots/04-human-review-accepted-and-edited.png` | One accepted bug and one edited bug |

## 4. Design mockups (not application screenshots)

These are exported from `design/prototype/index.html` with headless Edge (`design/tools/export-mockups.ps1`). The sample data is fictional (`bugbusters.example`). Frames 09–16 carry a purple "Planned screen, not built in the MVP" bar.

The same 16 frames exist in two folders: `design/mockups/desktop/` (1440 px wide) and `design/mockups/mobile/` (390 px wide).

| File | Screen | Status |
|---|---|---|
| `01-dashboard-analytics.png` | Dashboard and analytics | Implemented |
| `02-dashboard-empty.png` | Dashboard, no bugs yet | Implemented |
| `03-dashboard-offline.png` | Backend unreachable | Implemented (design improves the message) |
| `04-submit-bug.png` | Submit bug with live AI suggestion | Implemented |
| `05-submit-bug-error.png` | Submit bug, request failed | Implemented (design improves the message) |
| `06-review-bugs.png` | Review bugs after submitting | Implemented |
| `07-review-edit-decision.png` | Editing the AI suggestion | Implemented |
| `08-review-no-results.png` | Search with no results | Implemented |
| `09-login.png` | Sign in | **Planned** |
| `10-login-error.png` | Sign in, wrong password | **Planned** |
| `11-register.png` | Create account | **Planned** |
| `12-bug-detail.png` | Bug detail | **Planned** |
| `13-profile.png` | My profile | **Planned** |
| `14-test-cases.png` | Test cases | **Planned** |
| `15-test-case-edit.png` | Record a test case result | **Planned** |
| `16-manage-users.png` | Manage users and roles | **Planned** |

Other design exports:

| Path | Kind | Shows |
|---|---|---|
| `design/mockups/design-system.png` (and `.pdf`) | Design export | Design system sheet: colours, type, spacing, components and states |
| `design/mockups/QA-Assistant-Mockups.pdf` | Design export | All 32 mockup frames, one per page |
| `design/flows/user-flows.svg` | Diagram (editable vector) | 8 user flows: 4 implemented and 4 planned |

## 5. Presentation graphic

| Path | Kind | Shows |
|---|---|---|
| `DEPI_Infographic_BugBusters1.png` | Presentation infographic (source: `DEPI_Infographic_BugBusters1.pptx`) | One-page project summary: problem, solution, features, architecture, stack, timeline, outcomes |

## 6. Technical diagrams (in the `System-Analysis-Design` repository)

Paths in this section are relative to the root of `System-Analysis-Design`.

| Path | Kind | Shows |
|---|---|---|
| `m3-technical/BugBusters1_M3_ERD.png` | Diagram | Database ERD (one `bugs` table, 23 columns; checked against the code in `M3_Addendum_Final_Build_Review.md`) |
| `m3-technical/BugBusters1_M3_Class_Diagram.png` | Diagram | Class diagram |
| `m3-technical/BugBusters1_M3_Integration_Diagram.png` | Diagram | System integration diagram |

Not listed: three sample images that belong to third-party Python packages inside `backend/.venv` (scipy, scikit-learn). They are not project files.
