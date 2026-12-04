"""Load the labelled example bugs from backend/app/seed_data.py into a running backend,
so the duplicate pipeline and the evaluation have a realistic number of records to work on.

    python scripts/load_labelled_bugs.py [http://localhost:8000]

Each example's text becomes both the title and the description of a bug report.
"""
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.seed_data import DATA  # noqa: E402

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
for text, category, severity in DATA:
    r = httpx.post(f"{BASE}/api/bugs", json={"title": text[:200], "description": text, "reporter": "seed_data"})
    r.raise_for_status()
print(f"loaded {len(DATA)} bugs")
