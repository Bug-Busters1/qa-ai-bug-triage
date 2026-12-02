import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# SQLite by default so the project runs with zero setup.
# Set DATABASE_URL=postgresql://user:pass@localhost:5432/qa_triage to use PostgreSQL.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./qa_triage.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
