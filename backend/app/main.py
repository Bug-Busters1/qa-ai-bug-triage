from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal, Optional
from .auth_testcases import ensure_default_test_users, router as auth_testcases_router

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import ai, analytics, demo_seed, settings
from .db import DATABASE_URL, Base, SessionLocal, engine, get_db
from .models import Bug

Severity = Literal["Critical", "High", "Medium", "Low"]
Priority = Literal["P1", "P2", "P3", "P4"]
Status = Literal["Open", "Resolved", "Closed"]

# Field limits. Title and environment/reporter follow the DB columns; free-text fields are capped so a
# public instance cannot be filled with huge payloads.
TITLE_MAX, TEXT_MAX, ENV_MAX, REPORTER_MAX = 200, 5000, 200, 100

Base.metadata.create_all(engine)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.demo_seed():
        with SessionLocal() as db:
            demo_seed.seed(db, DATABASE_URL)
            with SessionLocal() as db:
        ensure_default_test_users(db)
    yield

app = FastAPI(title="QA Assistant - Smart AI Bug Triage", version="0.1.0", lifespan=lifespan)
app.include_router(auth_testcases_router)

# DEMO_MODE: deny by default. Every method that can change data is rejected, except the AI preview,
# which saves nothing. New write endpoints are therefore blocked automatically.
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
DEMO_ALLOWED_WRITES = {("POST", "/api/triage/preview"), ("POST", "/api/auth/login")}


@app.middleware("http")
async def demo_read_only(request: Request, call_next):
    if settings.demo_mode() and request.method not in READ_METHODS:
        path = request.url.path.rstrip("/") or "/"
        if (request.method, path) not in DEMO_ALLOWED_WRITES:
            return JSONResponse(status_code=403, content={
                "detail": "This public demo is read-only: saving, reviewing and status changes are disabled. "
                          "The live AI suggestion still works."})
    return await call_next(request)


# Added after the demo guard so it is the outer layer and CORS headers are also set on 403 responses.
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins(), allow_credentials=False,
                   allow_methods=["GET", "POST", "PATCH", "OPTIONS"], allow_headers=["Content-Type"])


class BugIn(BaseModel):
    title: str = Field(min_length=3, max_length=TITLE_MAX)
    description: str = Field(min_length=3, max_length=TEXT_MAX)
    steps: str = Field("", max_length=TEXT_MAX)
    expected: str = Field("", max_length=TEXT_MAX)
    actual: str = Field("", max_length=TEXT_MAX)
    environment: str = Field("", max_length=ENV_MAX)
    reporter: str = Field("", max_length=REPORTER_MAX)

    @field_validator("title", "description", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class ReviewIn(BaseModel):
    action: Literal["accept", "edit"]
    severity: Optional[Severity] = None
    priority: Optional[Priority] = None
    category: Optional[str] = None

    @field_validator("category", mode="before")
    @classmethod
    def known_category(cls, value):
        """Only the categories the model can suggest; blank still means "not supplied"."""
        if isinstance(value, str):
            value = value.strip() or None
        if value is not None and value not in ai.CATEGORY_TEAM:
            raise ValueError(f"category must be one of: {', '.join(ai.CATEGORY_TEAM)}")
        return value


class StatusIn(BaseModel):
    status: Status


def out(b: Bug) -> dict:
    return {
        "id": b.id, "title": b.title, "description": b.description, "steps": b.steps,
        "expected": b.expected, "actual": b.actual, "environment": b.environment,
        "reporter": b.reporter, "status": b.status,
        "ai": {"severity": b.ai_severity, "priority": b.ai_priority, "category": b.ai_category,
               "summary": b.ai_summary, "assignee": b.ai_assignee, "confidence": b.ai_confidence,
               "source": b.ai_source},
        "duplicates": b.duplicates or [],
        "review_status": b.review_status,
        "final": {"severity": b.final_severity, "priority": b.final_priority, "category": b.final_category},
        "reviewed_at": b.reviewed_at.isoformat() if b.reviewed_at else None,
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/meta")
def meta():
    """Lets the UI show the read-only banner and the field limits. Contains no secrets."""
    return {"demo_mode": settings.demo_mode(),
            "limits": {"title": TITLE_MAX, "description": TEXT_MAX, "steps": TEXT_MAX, "expected": TEXT_MAX,
                       "actual": TEXT_MAX, "environment": ENV_MAX, "reporter": REPORTER_MAX}}


@app.post("/api/triage/preview")
def preview(body: BugIn, db: Session = Depends(get_db)):
    """Suggestion and duplicates for the live panel in the form. Nothing is saved."""
    s = ai.suggest(body.title, body.description, body.steps, body.actual)
    s["duplicates"] = ai.find_duplicates(body.title, body.description, db.scalars(select(Bug)).all(),
                                         steps=body.steps, actual=body.actual)
    return s


@app.post("/api/bugs", status_code=201)
def create_bug(body: BugIn, db: Session = Depends(get_db)):
    s = ai.suggest(body.title, body.description, body.steps, body.actual)
    dups = ai.find_duplicates(body.title, body.description, db.scalars(select(Bug)).all(),
                              steps=body.steps, actual=body.actual)
    bug = Bug(**body.model_dump(), ai_severity=s["severity"], ai_priority=s["priority"],
              ai_category=s["category"], ai_summary=s["summary"], ai_assignee=s["assignee"],
              ai_confidence=s["confidence"], ai_source=s["source"], duplicates=dups)
    db.add(bug)
    db.commit()
    db.refresh(bug)
    return out(bug)


@app.get("/api/bugs")
def list_bugs(q: str = "", status: Optional[Status] = None,
              review: Optional[Literal["pending", "accepted", "edited"]] = None,
              severity: Optional[Severity] = None, db: Session = Depends(get_db)):
    stmt = select(Bug).order_by(Bug.id.desc())
    if q:
        pattern = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        stmt = stmt.where(or_(Bug.title.ilike(pattern, escape="\\"),
                              Bug.description.ilike(pattern, escape="\\")))
    if status:
        stmt = stmt.where(Bug.status == status)
    if review:
        stmt = stmt.where(Bug.review_status == review)
    if severity:  # human decision wins over AI suggestion
        stmt = stmt.where(or_(Bug.final_severity == severity,
                              (Bug.final_severity.is_(None)) & (Bug.ai_severity == severity)))
    return [out(b) for b in db.scalars(stmt).all()]


def _get(db, bug_id) -> Bug:
    b = db.get(Bug, bug_id)
    if not b:
        raise HTTPException(404, "Bug not found")
    return b


@app.get("/api/bugs/{bug_id}")
def get_bug(bug_id: int, db: Session = Depends(get_db)):
    return out(_get(db, bug_id))


@app.post("/api/bugs/{bug_id}/review")
def review(bug_id: int, body: ReviewIn, db: Session = Depends(get_db)):
    b = _get(db, bug_id)
    if body.action == "accept":
        b.final_severity, b.final_priority, b.final_category = b.ai_severity, b.ai_priority, b.ai_category
        b.review_status = "accepted"
    else:
        if not (body.severity or body.priority or body.category):
            raise HTTPException(422, "Edit needs at least one of severity, priority, category")
        b.final_severity = body.severity or b.ai_severity
        b.final_priority = body.priority or b.ai_priority
        b.final_category = body.category or b.ai_category
        changed = (b.final_severity, b.final_priority, b.final_category) != \
                  (b.ai_severity, b.ai_priority, b.ai_category)
        b.review_status = "edited" if changed else "accepted"
    b.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return out(b)


@app.patch("/api/bugs/{bug_id}/status")
def set_status(bug_id: int, body: StatusIn, db: Session = Depends(get_db)):
    b = _get(db, bug_id)
    b.status = body.status
    db.commit()
    return out(b)


@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    bugs = db.scalars(select(Bug)).all()
    reviewed = [b for b in bugs if b.review_status != "pending"]
    accepted = [b for b in reviewed if b.review_status == "accepted"]
    sev = Counter(b.final_severity or b.ai_severity for b in bugs)
    cat = Counter(b.final_category or b.ai_category for b in bugs)
    return {
        "total": len(bugs),
        "by_status": dict(Counter(b.status for b in bugs)),
        "pending_review": len(bugs) - len(reviewed),
        "by_severity": dict(sev), "by_category": dict(cat),
        # KPI "Recommendation Acceptance Rate" from the KPI doc
        "acceptance_rate": round(100 * len(accepted) / len(reviewed), 1) if reviewed else None,
    }


@app.get("/api/analytics")
def get_analytics(days: int = Query(30, ge=7, le=365), db: Session = Depends(get_db)):
    """Chart data for the dashboard. /api/stats stays as it is; see app/analytics.py."""
    return analytics.compute(db.scalars(select(Bug)).all(), days=days)
