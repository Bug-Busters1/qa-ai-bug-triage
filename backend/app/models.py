from datetime import datetime, timezone
from sqlalchemy import String, Text, Float, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import relationship

def now():
    return datetime.now(timezone.utc)


class Bug(Base):
    __tablename__ = "bugs"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    steps: Mapped[str] = mapped_column(Text, default="")
    expected: Mapped[str] = mapped_column(Text, default="")
    actual: Mapped[str] = mapped_column(Text, default="")
    environment: Mapped[str] = mapped_column(String(200), default="")
    reporter: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(20), default="Open")  # Open/Resolved/Closed
    # AI suggestion (FR-AI-01..06)
    ai_severity: Mapped[str] = mapped_column(String(20))
    ai_priority: Mapped[str] = mapped_column(String(10))
    ai_category: Mapped[str] = mapped_column(String(40))
    ai_summary: Mapped[str] = mapped_column(Text, default="")
    ai_assignee: Mapped[str] = mapped_column(String(60), default="")
    ai_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    ai_source: Mapped[str] = mapped_column(String(20), default="local-ml")
    duplicates: Mapped[list] = mapped_column(JSON, default=list)
    # Human decision (FR-REV-01..03)
    review_status: Mapped[str] = mapped_column(String(20), default="pending")  # pending/accepted/edited
    final_severity: Mapped[str | None] = mapped_column(String(20), nullable=True)
    final_priority: Mapped[str | None] = mapped_column(String(10), nullable=True)
    final_category: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    preconditions: Mapped[str] = mapped_column(Text, default="")
    steps: Mapped[str] = mapped_column(Text, default="")
    expected_result: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[str] = mapped_column(String(16), default="Medium")
    status: Mapped[str] = mapped_column(String(32), default="Draft")
    linked_bug_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("bugs.id", ondelete="SET NULL"), nullable=True
    )
    created_by: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

    linked_bug: Mapped["Bug | None"] = relationship("Bug", backref="test_cases")
