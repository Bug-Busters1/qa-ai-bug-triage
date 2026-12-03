"""Numbers behind the dashboard charts, computed only from columns the bugs table already has.

Where a human has reviewed a bug, its final_* value is used; otherwise the AI value (the same rule
as GET /api/stats). Agreement figures compare the AI suggestion with the reviewer's decision: they
measure agreement with a reviewer, not accuracy against a verified ground truth."""
from datetime import date, datetime, timedelta, timezone
from statistics import median

from .ai import CATEGORY_TEAM, DUP_THRESHOLD, SEVERITY_TO_PRIORITY

SEVERITIES = tuple(SEVERITY_TO_PRIORITY)            # Critical, High, Medium, Low
PRIORITIES = tuple(SEVERITY_TO_PRIORITY.values())   # P1..P4
CATEGORIES = tuple(CATEGORY_TEAM)                   # the eight categories the model knows
STATUSES = ("Open", "Resolved", "Closed")
REVIEW_STATES = ("pending", "accepted", "edited")

CONFIDENCE_EDGES = [i / 10 for i in range(11)]           # 0.0, 0.1, ... 1.0
DUP_SCORE_EDGES = [0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]


def _pct(part, whole):
    return round(100 * part / whole, 1) if whole else None


def _counts(values, known):
    """Counts in a fixed order, zeros included. Values outside `known` (for example a category
    stored before review categories were validated) are appended so the counts still add up."""
    tally = {}
    for v in values:
        tally[v] = tally.get(v, 0) + 1
    rows = [{"key": k, "count": tally.pop(k, 0)} for k in known]
    rows += [{"key": k, "count": n} for k, n in sorted(tally.items(), key=lambda kv: (-kv[1], str(kv[0])))]
    return rows


def _bucket_index(value, edges):
    """Index of the half-open bucket [edges[i], edges[i+1]) holding value; the top edge is inclusive."""
    for i in range(len(edges) - 1):
        if value < edges[i + 1]:
            return i
    return len(edges) - 2


def _bucket_label(lo, hi):
    return f"{round(lo * 100)}–{round(hi * 100)}%"


def _utc_date(dt):
    if dt.tzinfo is None:          # SQLite returns naive values; the app always writes UTC
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).date()


def _effective(bug, field):
    return getattr(bug, f"final_{field}") or getattr(bug, f"ai_{field}")


def compute(bugs, days=30, now=None):
    now = now or datetime.now(timezone.utc)
    today = _utc_date(now)
    total = len(bugs)
    reviewed = [b for b in bugs if b.review_status != "pending"]

    # --- review funnel (same acceptance rule as /api/stats) ---
    review_counts = {s: 0 for s in REVIEW_STATES}
    for b in bugs:
        review_counts[b.review_status] = review_counts.get(b.review_status, 0) + 1
    accepted = review_counts.get("accepted", 0)

    # --- created over time: one point per UTC day in the window, ending today ---
    start = today - timedelta(days=days - 1)
    per_day = {start + timedelta(days=i): 0 for i in range(days)}
    for b in bugs:
        if b.created_at is None:
            continue
        d = _utc_date(b.created_at)
        if d in per_day:
            per_day[d] += 1
    in_window = sum(per_day.values())

    # --- AI vs human agreement, reviewed bugs only ---
    matrix = {ai: {human: 0 for human in SEVERITIES} for ai in SEVERITIES}
    agree = {"severity": 0, "priority": 0, "category": 0}
    for b in reviewed:
        if b.ai_severity in matrix and b.final_severity in matrix[b.ai_severity]:
            matrix[b.ai_severity][b.final_severity] += 1
        for field in agree:
            if getattr(b, f"ai_{field}") == getattr(b, f"final_{field}"):
                agree[field] += 1
    n_reviewed = len(reviewed)

    # --- AI confidence histogram, split by review outcome ---
    conf_buckets = [
        {"label": _bucket_label(lo, hi), "min": lo, "max": hi, "total": 0,
         **{s: 0 for s in REVIEW_STATES}}
        for lo, hi in zip(CONFIDENCE_EDGES, CONFIDENCE_EDGES[1:])
    ]
    confidences = []
    for b in bugs:
        if b.ai_confidence is None:
            continue
        c = min(max(float(b.ai_confidence), 0.0), 1.0)
        confidences.append(c)
        bucket = conf_buckets[_bucket_index(c, CONFIDENCE_EDGES)]
        bucket["total"] += 1
        if b.review_status in REVIEW_STATES:
            bucket[b.review_status] += 1

    # --- duplicate detection (snapshot taken when each bug was created) ---
    flagged = [b for b in bugs if b.duplicates]
    scores = [float(d["score"]) for b in flagged for d in b.duplicates if isinstance(d, dict) and "score" in d]
    dup_buckets = [{"label": _bucket_label(lo, hi), "min": lo, "max": hi, "count": 0}
                   for lo, hi in zip(DUP_SCORE_EDGES, DUP_SCORE_EDGES[1:])]
    for s in scores:
        dup_buckets[_bucket_index(min(max(s, 0.0), 1.0), DUP_SCORE_EDGES)]["count"] += 1

    return {
        "generated_at": now.isoformat(),
        "total": total,
        "status": _counts((b.status for b in bugs), STATUSES),
        "severity": _counts((_effective(b, "severity") for b in bugs), SEVERITIES),
        "priority": _counts((_effective(b, "priority") for b in bugs), PRIORITIES),
        "category": _counts((_effective(b, "category") for b in bugs), CATEGORIES),
        "review_funnel": {
            "total": total,
            "pending": review_counts.get("pending", 0),
            "accepted": accepted,
            "edited": review_counts.get("edited", 0),
            "reviewed": n_reviewed,
            "acceptance_rate": _pct(accepted, n_reviewed),
        },
        "created_over_time": {
            "days": days,
            "start": start.isoformat(),
            "end": today.isoformat(),
            "in_window": in_window,
            "outside_window": total - in_window,
            "series": [{"date": d.isoformat(), "count": n} for d, n in per_day.items()],
        },
        "severity_agreement": {
            "reviewed": n_reviewed,
            "agreed": agree["severity"],
            "rate": _pct(agree["severity"], n_reviewed),
            "field_rates": {f: _pct(n, n_reviewed) for f, n in agree.items()},
            "labels": list(SEVERITIES),
            "matrix": [{"ai": ai, "human": [matrix[ai][h] for h in SEVERITIES]} for ai in SEVERITIES],
        },
        "confidence": {
            "count": len(confidences),
            "average": round(sum(confidences) / len(confidences), 2) if confidences else None,
            "median": round(median(confidences), 2) if confidences else None,
            "buckets": conf_buckets,
        },
        "duplicates": {
            "total": total,
            "flagged": len(flagged),
            "not_flagged": total - len(flagged),
            "flag_rate": _pct(len(flagged), total),
            "links": len(scores),
            "threshold": DUP_THRESHOLD,
            "score_buckets": dup_buckets,
        },
    }
