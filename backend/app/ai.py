"""Turns a bug report into a suggestion a human can accept or overrule: severity, priority,
category, summary, owner and any near-duplicates. It all runs offline on the local model;
_llm_hook() is the only part that would call out, and it does nothing unless LLM_API_KEY is set."""
import os
import re
from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity

from .seed_data import DATA

DUP_THRESHOLD = float(os.getenv("DUP_THRESHOLD", "0.45"))

CRITICAL_WORDS = ("crash", "data loss", "corrupt", "injection", "bypass", "plain text", "charged twice", "expired")
CATEGORY_TEAM = {
    "Functional": "Backend Team",
    "API": "Backend Team",
    "Security": "Security Team",
    "Performance": "Backend Team",
    "UI/UX": "Frontend Team",
    "Compatibility": "Frontend Team",
    "Localization": "Frontend Team",
    "Deployment": "DevOps Team",
}
SEVERITY_TO_PRIORITY = {"Critical": "P1", "High": "P2", "Medium": "P3", "Low": "P4"}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def bug_text(title, description, steps="", actual=""):
    # title counted twice: it is the strongest signal
    return _clean(f"{title} {title} {description} {steps} {actual}")


@lru_cache(maxsize=1)
def _models():
    texts = [_clean(t) for t, _, _ in DATA]
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    X = vec.fit_transform(texts)
    cat = LogisticRegression(max_iter=1000, C=10).fit(X, [c for _, c, _ in DATA])
    sev = LogisticRegression(max_iter=1000, C=10).fit(X, [s for _, _, s in DATA])
    return vec, cat, sev


def summarize(title, description):
    first = re.split(r"(?<=[.!?])\s+", (description or "").strip())[0] if description else ""
    s = f"{title.strip()}. {first}".strip() if first and first.lower() not in title.lower() else title.strip()
    return s[:240]


def suggest(title, description, steps="", actual=""):
    vec, cat_m, sev_m = _models()
    text = bug_text(title, description, steps, actual)
    x = vec.transform([text])
    cat_p, sev_p = cat_m.predict_proba(x)[0], sev_m.predict_proba(x)[0]
    category = cat_m.classes_[int(np.argmax(cat_p))]
    severity = sev_m.classes_[int(np.argmax(sev_p))]
    confidence = float((cat_p.max() + sev_p.max()) / 2)
    if any(w in text for w in CRITICAL_WORDS) and severity not in ("Critical",):
        severity = "Critical"  # safety rule: never under-rate crashes / data loss / security holes
        confidence = max(confidence, 0.6)
    result = {
        "severity": severity,
        "priority": SEVERITY_TO_PRIORITY[severity],
        "category": category,
        "summary": summarize(title, description),
        "assignee": CATEGORY_TEAM.get(category, "QA Team Leader"),
        "confidence": round(confidence, 2),
        "source": "local-ml",
    }
    llm = _llm_hook(title, description, steps)
    if llm:
        result.update({k: v for k, v in llm.items() if v})
        result["source"] = "llm"
    return result


def find_duplicates(title, description, existing, threshold=None, steps="", actual=""):
    """existing: list of objects with id, title, description, steps, actual. Returns top-3 above threshold."""
    threshold = DUP_THRESHOLD if threshold is None else threshold
    if not existing:
        return []
    docs = [bug_text(b.title, b.description, b.steps, b.actual) for b in existing]
    new = bug_text(title, description, steps, actual)
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
    try:
        M = vec.fit_transform(docs + [new])
    except ValueError:
        return []
    sims = cosine_similarity(M[-1], M[:-1])[0]
    order = np.argsort(-sims)[:3]
    return [
        {"id": existing[i].id, "title": existing[i].title, "score": round(float(sims[i]), 2)}
        for i in order if sims[i] >= threshold
    ]


def _llm_hook(title, description, steps):
    """Optional. Does nothing unless LLM_API_KEY is set, and the suite does not cover it."""
    key = os.getenv("LLM_API_KEY")
    if not key:
        return None
    try:
        import httpx, json
        url = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
        prompt = (
            "Triage this bug. Reply JSON only with keys severity (Critical|High|Medium|Low), "
            "category, summary.\nTitle: %s\nDescription: %s\nSteps: %s" % (title, description, steps)
        )
        r = httpx.post(url, timeout=15, headers={"Authorization": f"Bearer {key}"},
                       json={"model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
                             "messages": [{"role": "user", "content": prompt}]})
        out = json.loads(r.json()["choices"][0]["message"]["content"])
        if out.get("severity") in SEVERITY_TO_PRIORITY:
            out["priority"] = SEVERITY_TO_PRIORITY[out["severity"]]
        return out
    except Exception:
        return None  # fall back to the local model
