"""Runtime settings read from environment variables. No secrets live here.

DEMO_MODE     "1"/"true"/"yes"/"on" makes the API read-only for the public (see main.py). Default: off.
DEMO_SEED     same values. Seeds the fixed demo bugs at startup (see demo_seed.py). Default: off.
CORS_ORIGINS  comma-separated allow-list of browser origins, e.g. "https://qa-demo.onrender.com".
              Default: the local Vite dev server only. "*" is refused.
"""
import logging
import os

log = logging.getLogger("qa_triage.settings")

TRUE_VALUES = {"1", "true", "yes", "on"}
DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")


def _flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in TRUE_VALUES


def demo_mode() -> bool:
    # Read on every request so it cannot be cached into a stale state.
    return _flag("DEMO_MODE")


def demo_seed() -> bool:
    return _flag("DEMO_SEED")


def parse_origins(raw: str | None) -> list[str]:
    """Explicit origins only. A wildcard would let any website call the API, so it is dropped."""
    if raw is None or not raw.strip():
        return list(DEFAULT_CORS_ORIGINS)
    origins = []
    for item in raw.split(","):
        o = item.strip().rstrip("/")
        if not o:
            continue
        if o == "*" or "*" in o:
            log.warning("CORS_ORIGINS: ignoring wildcard entry %r; list origins explicitly", o)
            continue
        if not (o.startswith("http://") or o.startswith("https://")):
            log.warning("CORS_ORIGINS: ignoring %r (must start with http:// or https://)", o)
            continue
        origins.append(o)
    return origins


def cors_origins() -> list[str]:
    return parse_origins(os.getenv("CORS_ORIGINS"))
