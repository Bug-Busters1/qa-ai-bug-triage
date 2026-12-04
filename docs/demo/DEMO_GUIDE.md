# Demo Guide: running and sharing the demo safely

QA Assistant – AI Bug Triage System · Bug-Busters1 · prepared 3 December 2026

## 1. Sharing method, and why there is no public link

> **Update (3 Dec 2026):** the code now has a read-only `DEMO_MODE`, idempotent demo seeding, a CORS allow-list and field limits. That makes a read-only public demo on Render possible after your approval; see [RENDER_DEPLOYMENT.md](RENDER_DEPLOYMENT.md). Nothing has been deployed. The local options below still apply.

The API has **no authentication**, and CORS allows only the origins listed in `CORS_ORIGINS` (the local dev server by default; a wildcard is refused). If it were deployed publicly as it is, anyone with the URL could read, create or change bugs. No free hosting option was found that puts a login in front of both the frontend and the API without paying or changing the code. A public deployment was therefore **not** made.

The demo is shared in one of these ways. None of them exposes the API to the network.

| Method | When to use | Exposure |
|---|---|---|
| **Live demo on the presenter's laptop** (section 3) | Discussion and final presentation | Backend on `127.0.0.1` and frontend on `localhost`: this computer only |
| **Screen share** of that demo in Teams, Google Meet or Zoom (free tiers) | Remote reviewers | Viewers see pixels only and cannot call the API |
| **Recorded walkthrough** (section 4 as the script) | Asynchronous review, or a fallback if the live demo fails | A video file |
| **Static material:** screenshots of the read-only demo in `docs/testing/evidence/final-demo/` (section 6), the test screenshots in `docs/testing/evidence/phase6/`, and the design files: `design/prototype/index.html` (clickable HTML prototype, no backend) and `design/mockups/` (exported designs, not screenshots of the app) | Sending something reviewers can open themselves | Static files, no API |

Before any public deployment, the team would need at least:
- authentication and RBAC (FR-AUTH-01..03)
- a CORS allow-list
- HTTPS
- a separate production database

## 2. Protect the six demo bugs

`backend/qa_triage.db` holds the 6 demo bugs and their review and status data:
- #3 edited
- #4 Resolved
- #6 accepted
- the rest pending and Open

Rules:
- **Never** run `scripts/seed_demo.py` against it.
- Run the demo with `scripts/run_demo_copy.ps1`. That script:
  - backs up the original to `backend/backups/qa_triage.<timestamp>.db`
  - runs the backend on a copy, `backend/demo_session.db`
- Accepts, edits and new bugs made during the demo go to the copy only. To start the next rehearsal from the original six again, add `-Fresh`.
- If the original is ever damaged, copy the newest file from `backend/backups/` back to `backend/qa_triage.db`.

## 3. Start the demo (Windows, PowerShell)

One-time setup is in `README_MVP.md`: the backend `.venv` with `pip install -r requirements.txt`, and `npm install` in `frontend/`.

```powershell
cd <path-to-your-clone>\qa-ai-bug-triage
powershell -ExecutionPolicy Bypass -File scripts\run_demo_copy.ps1 -Fresh
```

Then open <http://localhost:5173>. The API docs are at <http://127.0.0.1:8000/docs>.

- If port 8000 or 5173 is already in use, the script stops and says so. Close the other server, or pass `-BackendPort 8020 -FrontendPort 5190`.
- To stop the demo, close the two minimized windows, or run the `taskkill` line the script prints.

**Check before presenting:**
- The dashboard shows **6 total bugs** and a 50% acceptance rate.
- The analytics charts load.
- Review bugs lists #1–#6.

## 4. Walkthrough script (about 8 minutes)

| # | Show | Say / point out | Requirement |
|---|---|---|---|
| 1 | Dashboard tiles and the 9 analytics charts | Live counts from the API. "AI acceptance rate" and the agreement card measure agreement with reviewers, not accuracy. | FR-DASH-01..03, FR-REV-03 |
| 2 | Submit bug. Type the title "Export button does nothing" and a description. | The live AI suggestion appears after about 0.5 s: severity, priority, category, owner team, confidence and summary. | FR-AI-01..03, 05, 06 |
| 3 | Type "The application crashes and all data is lost" into **Actual result** | The panel shows "Updating suggestion…" and then changes to **Critical / P1**: the crash/data-loss safety rule. (This was BUG-001, now fixed.) | FR-AI-01, 02 |
| 4 | Type a 2-character title | Inline hint "Title must be at least 3 characters." The counter shows the 200-character limit. (BUG-002 fix) | FR-BUG-01, NFR-30 |
| 5 | Submit "Cannot login with valid credentials" / "Correct password gives an invalid credentials error" | Duplicate warning in the panel and in the flash message, pointing to the similar demo login bugs (#1 and #6). | FR-AI-04 |
| 6 | Review bugs: Accept one bug, Edit another (change severity), change a status | The card shows "edited … (AI said …)". The tiles update. | FR-REV-01, 02; FR-BUG-02 |
| 7 | Search "login" and the severity filter | Case-insensitive search combined with filters. | FR-BUG-03 |
| 8 | *(optional, resilience)* Close the backend window and click Accept | "Accepting the AI suggestion failed…": nothing is silently lost. Reload: every panel says it could not load. Restart the script and click **Retry** to bring everything back. (BUG-003/004 fixes) | NFR-30 |
| 9 | Phone view (browser devtools, 375 px) | No horizontal scroll, and the stats show in 2 columns. (BUG-005 fix) | NFR-19 |
| 10 | Close: limitations | No login or RBAC yet (FR-AUTH), no test-case module (FR-TC), and the model is trained on 67 examples with accuracy not measured. | – |

Step 8 needs the backend restarted. Use the same command **without** `-Fresh` so the demo copy keeps the changes from steps 5–6.

## 5. If something goes wrong

| Symptom | Fix |
|---|---|
| "Could not load statistics / bugs … Check that the backend is running" | The backend window was closed or crashed. Re-run the script (without `-Fresh`), then click **Retry**. |
| "Port … is already in use" | Another copy is running. Use it, or stop it, or pass other ports. |
| Dashboard shows a number other than 6 right after `-Fresh` | Stop. `backend/qa_triage.db` may have been changed. Compare it with the newest backup in `backend/backups/` before going on. |

## 6. Screenshots of the demo

Captured on 3 December 2026 from the local Public Demo Mode (`DEMO_MODE` on, six demo bugs). These are screenshots of the real app. Every image in the project is listed in [docs/IMAGE_INDEX.md](../IMAGE_INDEX.md).

| Walkthrough step | Screenshot |
|---|---|
| 1. Dashboard and the 9 analytics charts | [01-dashboard-analytics.png](../testing/evidence/final-demo/desktop/01-dashboard-analytics.png) |
| 2–3. Live AI suggestion: crash/data-loss text in Actual result gives Critical / P1 | [04-ai-preview-sample-bug.png](../testing/evidence/final-demo/desktop/04-ai-preview-sample-bug.png) |
| 6–7. Review bugs: the six demo bugs, accepted / edited / pending | [02-bug-list-six-demo-bugs.png](../testing/evidence/final-demo/desktop/02-bug-list-six-demo-bugs.png), [03-review-cards-edited-accepted-pending.png](../testing/evidence/final-demo/desktop/03-review-cards-edited-accepted-pending.png) |
| Read-only demo: banner, Submit disabled, no Accept/Edit, status locked | [05-read-only-banner-and-disabled-submit.png](../testing/evidence/final-demo/desktop/05-read-only-banner-and-disabled-submit.png) |
| 9. Phone view at 375 px | [06-mobile-375-dashboard-top.png](../testing/evidence/final-demo/mobile/06-mobile-375-dashboard-top.png) |

In the public demo, steps 5, 6 and 8 cannot save anything. Run those on the local demo (section 3).

The mockups in `design/mockups/` are designs exported from the HTML prototype, not screenshots of the app. Frames 09–16 are planned screens the MVP does not have.
