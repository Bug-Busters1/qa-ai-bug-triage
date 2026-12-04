"""Fixed demo data for a public, read-only deployment (DEMO_SEED=1).

The six bugs mirror the team's demo set: the texts of #1-#5 come from scripts/seed_demo.py and #6 from
test case MT-UI-08. The review/status states match the demo: #3 edited to High/P2/Performance,
#4 Resolved, #6 accepted, the rest pending and Open. AI fields are computed by the local model,
exactly as POST /api/bugs would compute them.

Safety:
- Idempotent: a bug is inserted only if no bug with the same title exists, so restarts never duplicate.
- Never touches other data: if the database holds any bug that is not part of this set, seeding is skipped.
- Refuses to run against the default team database file (sqlite:///./qa_triage.db).
- Never updates or deletes existing rows.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import ai
from .models import Bug

log = logging.getLogger("qa_triage.demo_seed")

TEAM_DB_URL = "sqlite:///./qa_triage.db"

# (title, description, steps, status, review)  review: None | "accept" | (severity, priority, category)
DEMO_BUGS = [
    ("Login fails with valid credentials",
     "User enters the correct password but gets an invalid credentials error.",
     "1. Open login 2. Enter valid data 3. Click Login", "Open", None),
    ("SQL injection in the search field",
     "Typing a single quote in search shows a raw database error.",
     "1. Open search 2. Type ' 3. Press enter", "Open", None),
    ("Dashboard takes 20 seconds to load",
     "With 10000 bugs the dashboard is very slow.",
     "1. Open dashboard", "Open", ("High", "P2", "Performance")),
    ("Submit button text cut off on mobile",
     "The label overflows on small screens.",
     "1. Open on phone", "Resolved", None),
    ("App crashes on startup",
     "Null pointer exception right after launch.",
     "1. Start the app", "Open", None),
    ("Cannot login with valid credentials",
     "Correct password gives an invalid credentials error when the user tries to login",
     "", "Open", "accept"),
]
DEMO_TITLES = {b[0] for b in DEMO_BUGS}


def seed(db: Session, database_url: str = "") -> int:
    """Insert the missing demo bugs. Returns how many were inserted (0 when already seeded or skipped)."""
    if database_url.strip() == TEAM_DB_URL:
        log.warning("DEMO_SEED refused: DATABASE_URL is the team database (%s). Set a separate demo DB.", TEAM_DB_URL)
        return 0
    existing = db.scalars(select(Bug)).all()
    foreign = [b.id for b in existing if b.title not in DEMO_TITLES]
    if foreign:
        log.warning("DEMO_SEED skipped: database already holds %d non-demo bug(s); demo data is only seeded "
                    "into an empty or demo-only database.", len(foreign))
        return 0
    have = {b.title for b in existing}
    inserted = 0
    for title, desc, steps, status, review in DEMO_BUGS:
        if title in have:
            continue
        s = ai.suggest(title, desc, steps, "")
        dups = ai.find_duplicates(title, desc, db.scalars(select(Bug)).all(), steps=steps, actual="")
        bug = Bug(title=title, description=desc, steps=steps, reporter="demo", status=status,
                  ai_severity=s["severity"], ai_priority=s["priority"], ai_category=s["category"],
                  ai_summary=s["summary"], ai_assignee=s["assignee"], ai_confidence=s["confidence"],
                  ai_source=s["source"], duplicates=dups)
        if review == "accept":
            bug.final_severity, bug.final_priority, bug.final_category = s["severity"], s["priority"], s["category"]
            bug.review_status = "accepted"
            bug.reviewed_at = datetime.now(timezone.utc)
        elif review:
            bug.final_severity, bug.final_priority, bug.final_category = review
            changed = tuple(review) != (s["severity"], s["priority"], s["category"])
            bug.review_status = "edited" if changed else "accepted"
            bug.reviewed_at = datetime.now(timezone.utc)
        db.add(bug)
        db.commit()  # one at a time so later bugs see earlier ones for duplicate detection
        inserted += 1
    log.info("DEMO_SEED: inserted %d demo bug(s)", inserted)
    return inserted
