# Bug Reports

Only defects reproduced in the running application on 3 December 2026 are listed.

**Phase 6 update (3 December 2026):** all five defects are fixed and were re-tested on a disposable stack. BUG-005 was found during that retest. Each defect has a *Resolution* section below. The retest output is in [`evidence/phase6/ui-retest-log.md`](evidence/phase6/ui-retest-log.md), and the regression tests are in `frontend/tests/errors.test.js` (run with `npm test`).

Environment for the original reproduction of BUG-001..004:
- branch `jana/depi-work`, uncommitted build of 3 Dec 2026
- Windows 11
- Chromium-based browser
- Vite :5174 proxying to the backend on :8012, disposable SQLite DB

Raw output for each defect is in [`evidence/ui-execution-log.md`](evidence/ui-execution-log.md).

| ID | Title | Severity | Priority | Status | Found by |
|---|---|---|---|---|---|
| BUG-001 | Live AI suggestion is not refreshed when Expected/Actual result changes | Medium | P2 | Fixed, verified 3 Dec 2026 | MT-UI-04 |
| BUG-002 | Submit errors are shown as raw server text or JSON; preview failures are silent | Medium | P3 | Fixed, verified 3 Dec 2026 | MT-UI-07, MT-UI-24 |
| BUG-003 | Review actions fail silently when the request fails (reproduced on Accept) | Medium | P2 | Fixed, verified 3 Dec 2026 | MT-UI-22 |
| BUG-004 | With the backend down, the bug list says "No bugs found." and the stat tiles disappear | Medium | P3 | Fixed, verified 3 Dec 2026 | MT-UI-23 |
| BUG-005 | Review filter row overflows a 375 px phone screen (horizontal scroll) | Low | P3 | Fixed, verified 3 Dec 2026 | MT-UI-21 (retest) |

---

## BUG-001: Live AI suggestion is not refreshed when Expected/Actual result changes

- **Module:** Submit bug, live AI suggestion panel
- **Requirements:** FR-AI-01, FR-AI-02
- **Severity / priority:** Medium / P2. The panel can show a lower severity than the one that will be stored. In the reproduction, a Critical bug was previewed as High.

**Steps to reproduce:**
1. Open Submit bug.
2. Title: `Export button does nothing`. Description: `Clicking the export button on the reports page has no visible effect`. Wait 1 s. The panel shows **High / P2 / Functional, 53%**.
3. In **Actual result**, type `The application crashes and all data is lost`. Wait 2 s or longer.
4. Click Submit bug.

**Expected result:** after step 3, the panel updates to the suggestion the server gives for the whole form. `POST /api/triage/preview` returns **Critical / P1** for the same values.

**Actual result:**
- The panel still shows High / P2 / Functional, 53%.
- After submitting, the flash says "Bug #1 created. AI suggested **Critical / P1** / Functional."

**Cause (from the code):** in `frontend/src/App.jsx` the preview `useEffect` depends only on `[f.title, f.description, f.steps]`. The backend's `ai.suggest()` also reads `actual`, and duplicate matching uses `actual` too.

**Suggested fix:** add `f.actual` to the dependency list. Add `f.expected` too if the model ever reads it.

**Evidence:** `evidence/ui-execution-log.md` (MT-UI-04, MT-UI-05).

**Resolution (Phase 6):**
- `frontend/src/errors.js` defines `PREVIEW_FIELDS = ["title", "description", "steps", "actual"]`. These are exactly the parameters of `bug_text()` in `backend/app/ai.py`, which feeds both `suggest()` and `find_duplicates()`.
- The preview effect in `App.jsx` is keyed on `previewKey(f)`, which is built from those fields. Responses that arrive after a newer edit are ignored.
- While a new suggestion is pending, the panel shows "Updating suggestion…" and dims the old values. A user who submits during the 500 ms debounce can therefore see that the shown values are stale.
- `expected` is left out on purpose: the model does not read it.
- **Regression tests:** `frontend/tests/errors.test.js`. One test checks that `PREVIEW_FIELDS` equals the parameters of `bug_text()` parsed from `ai.py`, so it fails if the backend starts reading another field.
- **Verified:** MT-UI-04 PASS. The panel changed from High / P2 to Critical / P1 and matched the stored value. Screenshot `evidence/phase6/BUG-001-fixed-preview-refreshes-on-actual-result.jpg`.

---

## BUG-002: Submit errors are shown as raw server text or JSON; preview failures are silent

- **Module:** Submit bug, error handling
- **Requirements:** FR-BUG-01, NFR-30
- **Severity / priority:** Medium / P3. No data is lost, but the message exposes internal validation details and does not tell the user what to fix.

**Steps to reproduce (case A, validation error):**
1. Open Submit bug.
2. Enter a title of more than 200 characters (204 used) and a valid description. Nothing on the form shows a limit.
3. Click Submit bug.

**Steps to reproduce (case B, server unreachable):**
1. Stop the backend.
2. Fill in a valid bug and submit.

**Expected result:**
- Case A: a plain-language message such as "Title must be 200 characters or fewer". Better still, the field limits input to 200 characters.
- Case B: "Could not reach the server. Your report was not saved; try again."
- In both cases the live panel should say why no suggestion is shown.

**Actual result:**
- Case A shows `{"detail":[{"type":"string_too_long","loc":["body","title"],"msg":"String should have at most 200 characters","input":"…","ctx":{"max_length":200}}]}`.
- Case B shows `Internal Server Error`.
- In both cases the live panel silently reverts to "Start typing a title and description to see the AI triage." even though both fields are filled.
- The form values are kept, which is correct.

**Cause:**
- `api.js` throws `new Error(await r.text())`, and `SubmitForm` renders `ex.message` as it is.
- The preview call ends in `.catch(() => {})`.
- The inputs have no `maxLength`.

**Evidence:** `evidence/ui-execution-log.md` (MT-UI-07, MT-UI-24).

**Resolution (Phase 6):**
- `api.js` turns every failure into an `ApiError` whose message comes from `friendlyMessage()` in `errors.js`:
  - pydantic 422 items become sentences, for example "Title must be 200 characters or fewer."
  - 5xx and proxy errors become "The server could not complete the request (HTTP 500). Check that the backend is running, then try again."
  - a network failure becomes "Could not reach the server. …"
- A submit failure starts with "Your report was not saved." The message clears on the next edit.
- The live panel shows "AI suggestion unavailable. …" instead of reverting silently.
- The title field has `maxLength=200`, a live counter, and help text ("3–200 characters", or "Title must be at least 3 characters." / "…200 characters or fewer.") linked with `aria-describedby` and `aria-invalid`.
- **Verified:** MT-UI-07 and MT-UI-24 PASS. Screenshots `evidence/phase6/BUG-002-fixed-plain-title-error.jpg` and `…/BUG-002-fixed-backend-down-submit-and-preview.jpg`.

---

## BUG-003: Review actions fail silently when the request fails (reproduced on Accept)

- **Module:** Review bugs
- **Requirements:** FR-REV-01, FR-BUG-02, NFR-30
- **Severity / priority:** Medium / P2. A reviewer can believe a decision was recorded when it was not.

**Steps to reproduce:**
1. Load Review bugs with at least one pending bug.
2. Stop the backend, or otherwise make the request fail.
3. Click **Accept AI suggestion** on a pending bug. The same applies to Save decision and the Status dropdown.

**Expected result:** a visible message that the action failed, and the card stays in its previous state.

**Actual result:**
- No message on the page. The card stays "pending" with no indication.
- The browser console shows `Uncaught (in promise) Error: Internal Server Error at req (api.js:3) at async act (App.jsx)`.
- Only Accept was executed with the backend down. Save decision and the Status dropdown use the same unguarded pattern in the code, but they were not separately executed in this failure state.

**Cause:** `act()` and the status `onChange` in `BugRow` (`App.jsx`) await the API call with no `try/catch` and no error state.

**Evidence:** `evidence/ui-execution-log.md` (MT-UI-22).

**Resolution (Phase 6):**
- Accept, Save decision and the Status dropdown in `BugRow` now go through one guarded `run()` helper.
- While a request is in flight the buttons and the dropdown are disabled. On failure the card keeps its previous state and shows an alert, for example "Accepting the AI suggestion failed. …".
- **Verified:** MT-UI-22 PASS. All three write paths were executed with the backend stopped, and no uncaught promise errors appeared in the console. Screenshot `evidence/phase6/BUG-003-fixed-accept-failure-shown.jpg`.

---

## BUG-004: With the backend down, the bug list says "No bugs found." and the stat tiles disappear

- **Module:** Dashboard and Review bugs
- **Requirements:** NFR-30, FR-DASH-01
- **Severity / priority:** Medium / P3. The page tells the user there is no data when the data is simply unreachable.

**Steps to reproduce:**
1. Have bugs stored (9 in the test DB).
2. Stop the backend.
3. Reload the app.

**Expected result:** every area says the data could not be loaded, as the analytics card already does ("Could not load analytics. Check that the backend is running.").

**Actual result:**
- The analytics card shows the correct message.
- The five stat tiles are not rendered at all, with no message.
- The bug list shows **"No bugs found."**
- After restarting the backend all 9 bugs return (MT-UI-25), so no data was lost.

**Cause:**
- `Dashboard` swallows the stats error (`.catch(() => {})`).
- `BugList` calls `api.list(p).then(setBugs)` with no error branch, so the empty initial state is shown as "No bugs found."

**Evidence:** `evidence/BUG-004-backend-down-no-bugs-found.png`, and `evidence/ui-execution-log.md` (MT-UI-23).

The UI design in `design/` already specifies the fixed behaviour for this state (frame 03 "Backend unreachable").

**Resolution (Phase 6):**
- `Dashboard` shows "Could not load statistics. …" when `/api/stats` fails.
- `BugList` has separate *loading*, *error* and *empty* states: "Loading bugs…", "Could not load bugs. … [Retry]" and "No bugs found.". "No bugs found." appears only after a successful empty response.
- **Retry** refreshes the statistics, the analytics and the list together.
- Out-of-order responses are ignored.
- **Verified:** MT-UI-23 and MT-UI-25 PASS. Screenshots `evidence/phase6/BUG-004-fixed-backend-down-errors-shown.jpg` and `…/MT-UI-25-recovered-dashboard.jpg`.

---

## BUG-005: Review filter row overflows a 375 px phone screen

- **Module:** Review bugs, filter bar (responsive layout)
- **Requirements:** NFR-19
- **Severity / priority:** Low / P3. The page scrolls sideways on a phone, and the severity filter is partly off-screen.
- **Found by:** the Phase 6 retest of MT-UI-21. Cycle 1 recorded MT-UI-21 as PASS at "470 px". The retest showed that 470 px was not the viewport: it was the width the overflowing filter forced onto the page. `clientWidth` was 375 and `scrollWidth` was 470.

**Steps to reproduce:**
1. Open the app with a 375×812 mobile viewport.
2. Open Review bugs.

**Expected result:** no horizontal scroll, as stated in MT-UI-21.

**Actual result:** `document.documentElement.scrollWidth` is 470. The "All severities" select spans x = 346–471.

**Cause:** `.filters` is a non-wrapping flex row. The selects' intrinsic width stops them from shrinking.

**Resolution (Phase 6):**
- `styles.css` now sets `.filters{flex-wrap:wrap}` and `min-width:0` on the filter items.
- Below 700 px the search box takes the full first row.
- **Verified:** at 375 px, `innerWidth`, `clientWidth` and `scrollWidth` are all 375, and no element extends past the viewport. The same holds on the Submit tab. Screenshot `evidence/phase6/BUG-005-fixed-mobile-375-filters-wrap.jpg`.
