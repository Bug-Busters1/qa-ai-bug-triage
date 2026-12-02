"""Load a few demo bugs into a running backend: python scripts/seed_demo.py [http://localhost:8000]"""
import sys
import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
BUGS = [
    ("Login fails with valid credentials", "User enters the correct password but gets an invalid credentials error.", "1. Open login 2. Enter valid data 3. Click Login"),
    ("SQL injection in the search field", "Typing a single quote in search shows a raw database error.", "1. Open search 2. Type ' 3. Press enter"),
    ("Dashboard takes 20 seconds to load", "With 10000 bugs the dashboard is very slow.", "1. Open dashboard"),
    ("Submit button text cut off on mobile", "The label overflows on small screens.", "1. Open on phone"),
    ("App crashes on startup", "Null pointer exception right after launch.", "1. Start the app"),
]
for t, d, s in BUGS:
    r = httpx.post(f"{BASE}/api/bugs", json={"title": t, "description": d, "steps": s, "reporter": "demo"})
    r.raise_for_status()
    print(r.json()["id"], t, "->", r.json()["ai"]["severity"], r.json()["ai"]["category"])
