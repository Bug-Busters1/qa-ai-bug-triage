# Requirements Traceability Matrix

The requirement IDs and wording come from `Functional_Requirements_QA_System.docx`; no IDs were invented. Execution status comes from the cycle of 3 December 2026 ([execution report](TEST_EXECUTION_REPORT.md)). The automated tests are the backend pytest files; 53 tests were executed on that date and the suite is 108 tests now, all passing on 4 December 2026. **Phase 6 (3 Dec 2026):** the four defects were fixed and every manual case was re-executed (UI 26/26 PASS, API 42 PASS + 2 observations). A frontend regression suite was added (`frontend/tests/errors.test.js`, 17 tests at the time and 21 now, run with `npm test`); it covers BUG-001..005 and supports FR-AI-01/02, FR-BUG-01, FR-REV-01, NFR-19 and NFR-30.

Implementation status values:
- **Implemented:** the requirement as written works in the build.
- **Partial:** part of the requirement works; the gap is named.
- **Not implemented:** absent from the build.

| FR ID | Requirement (summary) | Feature in the build | Implementation | Manual test cases | Automated tests | Execution status |
|---|---|---|---|---|---|---|
| FR-AUTH-01 | Register and sign in securely | none (designed: frames 09–11) | Not implemented | none | none | Not executed: not built |
| FR-AUTH-02 | Role-based access (RBAC) | none (designed: frame 16) | Not implemented | none (MT-API-44 confirms writes need no login) | none | Not executed: not built |
| FR-AUTH-03 | Manage own profile | none (designed: frame 13) | Not implemented | none | none | Not executed: not built |
| FR-BUG-01 | Create a bug report with title, description, steps, expected, actual, environment | Submit bug form; `POST /api/bugs` | Implemented | MT-UI-02, 05, 06, 07; MT-API-02..08 | test_api, test_bugs_read_and_validation | PASS. MT-UI-07 failed in cycle 1 (BUG-002); fixed and PASS in the Phase 6 retest |
| FR-BUG-02 | Track and update status (Open, Resolved, Closed) **and update assignment information** | Status dropdown; `PATCH /api/bugs/{id}/status` | Partial: status implemented. Assignment cannot be edited; only the AI-suggested owning team is stored. | MT-UI-12, 20, 25; MT-API-23, 24, 35..39 | test_status, test_api | PASS |
| FR-BUG-03 | Search and filters | Search box, review and severity filters; `GET /api/bugs?q&status&review&severity` | Implemented. The UI has no status filter; the API has one. | MT-UI-14..17; MT-API-18..22, 33, 34, 37 | test_bugs_read_and_validation, test_api | PASS |
| FR-AI-01 | Analyse the report text automatically | TF-IDF plus logistic regression, run on preview and on create | Implemented | MT-UI-03, 04; MT-API-02, 14 | test_triage_preview, test_api | PASS. MT-UI-04 failed in cycle 1 (BUG-001); fixed and PASS in the Phase 6 retest. Frontend test checks the preview fields against `ai.bug_text()` |
| FR-AI-02 | Suggest severity and priority | Severity from the model plus safety rules; priority derived from severity | Implemented. Accuracy not measured (NFR A5). | MT-UI-03, 04, 05; MT-API-09, 12 | test_api, test_triage_preview | PASS (MT-UI-04 fixed in Phase 6, BUG-001) |
| FR-AI-03 | Categorise into the predefined categories | 8 categories | Implemented | MT-UI-03; MT-API-10, 11, 29 | test_api, test_triage_preview | PASS |
| FR-AI-04 | Detect possible duplicates | Cosine similarity at least 0.45, top 3, snapshot at creation | Implemented | MT-UI-08; MT-API-15..17 | test_duplicates, test_api | PASS |
| FR-AI-05 | Generate a short summary | Extractive: title plus first sentence, at most 240 chars | Implemented (extractive, not generative) | MT-UI-03; MT-API-13 | test_api | PASS |
| FR-AI-06 | Recommend the responsible team or developer | Rule: category → team | Implemented (team level, not individual developer) | MT-UI-03; MT-API-10, 11 | test_api | PASS |
| FR-TC-01 | Create and edit test cases | none (designed: frames 14–15) | Not implemented | none | none | Not executed: not built |
| FR-TC-02 | Record execution results | none | Not implemented | none | none | Not executed: not built |
| FR-TC-03 | Link test cases to bugs | none | Not implemented | none | none | Not executed: not built |
| FR-DASH-01 | Total number of bugs | Total tile; `GET /api/stats` | Implemented | MT-UI-01, 13; MT-API-40 | test_stats | PASS |
| FR-DASH-02 | Open, resolved and closed counts | Open tile; Bug status donut shows all three | Implemented | MT-UI-01, 13; MT-API-40 | test_stats, test_analytics | PASS |
| FR-DASH-03 | Charts by severity and status | Analytics: status, severity, priority, category, created over time with a range selector | Implemented (since this branch) | MT-UI-01, 18, 19; MT-API-41, 42 | test_analytics | PASS |
| FR-DASH-04 | Quality KPIs **and test-result progress** | Acceptance rate tile, review funnel, agreement, confidence, duplicate rate | Partial: AI and review KPIs implemented. Test-result progress needs FR-TC. | MT-UI-13, 18; MT-API-40, 41 | test_stats, test_analytics | PASS |
| FR-REV-01 | **Authorised** user accepts or edits AI suggestions | Accept, Edit, Save, Cancel; `POST /api/bugs/{id}/review` | Partial: accept and edit implemented. "Authorised" cannot be enforced without FR-AUTH, so any user can review. | MT-UI-09, 10, 11, 22; MT-API-25..32 | test_review, test_api | PASS. MT-UI-22 failed in cycle 1 (BUG-003); fixed and PASS in the Phase 6 retest, with Accept, Save decision and Status executed |
| FR-REV-02 | Store the final human decision | `final_*` columns, `review_status`, `reviewed_at` | Implemented. One decision per bug; no history. | MT-UI-10, 11, 20, 25; MT-API-25..27, 33 | test_review, test_api | PASS |
| FR-REV-03 | Collect feedback to evaluate AI usefulness | Acceptance rate, review funnel, severity/priority/category agreement, confidence by outcome | Implemented (derived from review decisions; no separate feedback form) | MT-UI-13, 26; MT-API-40, 41 | test_stats, test_analytics | PASS |

## Coverage summary

| | Count | IDs |
|---|---|---|
| Functional requirements in the FRD | 22 | |
| Implemented | 13 | FR-BUG-01, FR-BUG-03, FR-AI-01..06, FR-DASH-01..03, FR-REV-02, FR-REV-03 |
| Partial | 3 | FR-BUG-02, FR-DASH-04, FR-REV-01 |
| Not implemented, so no test coverage possible | 6 | FR-AUTH-01..03, FR-TC-01..03 |
| Implemented or partial requirements with manual and automated coverage | 16 of 16 | |

Non-functional checks used in this cycle:
- **NFR-30 (clear errors):** MT-UI-07, 22, 23 and 24 failed in cycle 1 (BUG-002/003/004). All four PASS in the Phase 6 retest, as do MT-UI-01, 17 and 25. Covered by `frontend/tests/errors.test.js`.
- **NFR-19 (main pages usable):** MT-UI-21 was recorded as passing at 470 px in cycle 1. The Phase 6 retest at a real 375 px viewport found horizontal overflow (BUG-005); it is fixed and now passes at 375 px. The keyboard and automated accessibility checks were not executed. The title field now has `aria-describedby` and `aria-invalid`, and error messages use `role="alert"`.
