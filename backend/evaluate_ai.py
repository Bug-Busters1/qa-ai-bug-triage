"""Measure the local triage model and the duplicate detector. Prints every number it
reports and writes them to a JSON file.

Run from the backend/ folder:

    python evaluate_ai.py                              # writes evaluation_results.json
    python evaluate_ai.py --db /path/to/qa_triage.db   # also summarise ai_confidence stored in a database

What is measured, and on what:

1. Category and severity accuracy: leave-one-out cross-validation on the labelled examples
   in app/seed_data.py (the only labelled data in the project). Each example is predicted
   by a model trained on all the others, using the same vectorizer and classifier settings
   as app.ai._models(). Severity is also reported after the app's Critical-keyword rule.
   Priority is a fixed mapping of severity, so priority accuracy equals severity accuracy.
2. Confidence: the confidence the app would show (mean of the top category and severity
   probabilities, raised to 0.6 by the keyword rule) for each held-out example.
3. Duplicate detection: PROBE_DUPLICATES below are paraphrases written by hand for 20 of
   the labelled examples; each is a known duplicate of its original. They are added to the
   67 labelled examples and every pair is scored at the app threshold. This is a small
   hand-written probe, not field data, so it says how the detector behaves on reworded
   reports, not how it performs on real project traffic. Flagged pairs that are not a
   known duplicate were read by hand and are listed in ADJUDICATED.
"""
import argparse
import json
import sqlite3
from collections import Counter
from itertools import combinations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut

from app import ai
from app.seed_data import DATA
from Duplicate_Detection_Pipeline import similarity_matrix

PROBE_DUPLICATES = {
    "app crashes on startup with null pointer exception": "Application closes immediately at launch, NullPointerException in the log",
    "payment is charged twice for one order": "Customer gets billed two times for a single purchase",
    "sql injection possible in the search field": "Search box is vulnerable to SQL injection attacks",
    "passwords stored in plain text in the database": "User passwords are saved unencrypted in the DB",
    "login fails with valid credentials": "Cannot sign in even though the username and password are correct",
    "export to csv produces empty file": "CSV export gives a file with no content",
    "api returns 500 for empty request body": "Sending an empty body to the API causes an internal server error 500",
    "endpoint timeout when requesting large list of items": "Request times out when fetching a big list of items from the endpoint",
    "page takes more than 10 seconds to load": "Page load is extremely slow, over 10 seconds",
    "memory leak, application slows down after an hour": "App gets slower and slower after running for an hour, memory keeps growing",
    "button text is cut off on small screens": "Label on the button is truncated on small screens",
    "typo in the page title": "Spelling mistake in the title of the page",
    "app does not work in firefox but works in chrome": "Works fine in Chrome but fails in Firefox",
    "arabic text is displayed from left to right and garbled": "Arabic content renders left-to-right with scrambled characters",
    "date format wrong for egyptian locale": "Dates are shown in the wrong format for Egypt locale",
    "docker container fails to start, missing environment variable": "Container will not start because an environment variable is missing",
    "ssl certificate expired on the production site": "Production website SSL certificate has expired",
    "password reset link never arrives": "Reset password email is never received",
    "session does not expire after logout": "User stays logged in on the session after logging out",
    "dashboard is very slow with 10000 records": "Dashboard is really slow when there are 10000 records",
}

# Flagged pairs that are not a known probe duplicate and were judged by hand: (text A, text B) -> True if the
# two reports describe the same defect. Empty: at the app threshold (0.45) every flagged pair is a known probe
# duplicate, so there was nothing to judge. Below that, unjudged flagged pairs count as false positives.
ADJUDICATED = {}

THRESHOLDS = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70]


def new_vec():
    return TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)


def new_clf():
    return LogisticRegression(max_iter=1000, C=10)


def loo_predictions():
    texts = [ai._clean(t) for t, _, _ in DATA]
    cats = np.array([c for _, c, _ in DATA])
    sevs = np.array([s for _, _, s in DATA])
    rows = []
    for tr, te in LeaveOneOut().split(texts):
        vec = new_vec()
        X = vec.fit_transform([texts[i] for i in tr])
        cm, sm = new_clf().fit(X, cats[tr]), new_clf().fit(X, sevs[tr])
        x = vec.transform([texts[te[0]]])
        cp, sp = cm.predict_proba(x)[0], sm.predict_proba(x)[0]
        cat, sev = cm.classes_[cp.argmax()], sm.classes_[sp.argmax()]
        conf = float((cp.max() + sp.max()) / 2)
        sev_rule, conf_rule = sev, conf
        # same safety rule as app.ai.suggest, applied to the text the app sees
        if any(w in ai.bug_text(texts[te[0]], "") for w in ai.CRITICAL_WORDS) and sev != "Critical":
            sev_rule, conf_rule = "Critical", max(conf, 0.6)
        rows.append(dict(i=int(te[0]), cat_true=str(cats[te[0]]), cat_pred=str(cat), sev_true=str(sevs[te[0]]),
                         sev_pred=str(sev), sev_pred_rule=str(sev_rule), conf=conf, conf_rule=conf_rule))
    return rows


def per_class(rows, true_key, pred_key):
    out = {}
    for c in sorted({r[true_key] for r in rows}):
        tp = sum(r[true_key] == c and r[pred_key] == c for r in rows)
        fp = sum(r[true_key] != c and r[pred_key] == c for r in rows)
        fn = sum(r[true_key] == c and r[pred_key] != c for r in rows)
        p = tp / (tp + fp) if tp + fp else None
        rc = tp / (tp + fn) if tp + fn else None
        f1 = 2 * p * rc / (p + rc) if p and rc else (0.0 if tp + fn else None)
        out[c] = dict(support=tp + fn, precision=p, recall=rc, f1=f1)
    return out


def confidence_block(confs, correct):
    confs = np.array(confs)
    bins = [(0, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.01)]
    out = dict(n=len(confs), mean=float(confs.mean()), median=float(np.median(confs)), min=float(confs.min()),
               max=float(confs.max()), bins=[])
    for lo, hi in bins:
        idx = [i for i, c in enumerate(confs) if lo <= c < hi]
        acc = float(np.mean([correct[i] for i in idx])) if idx else None
        out["bins"].append(dict(range=f"{lo:.1f}-{min(hi, 1):.1f}", count=len(idx), accuracy=acc))
    return out


def classification_eval():
    rows = loo_predictions()
    n = len(rows)
    cat_acc = np.mean([r["cat_true"] == r["cat_pred"] for r in rows])
    sev_acc = np.mean([r["sev_true"] == r["sev_pred"] for r in rows])
    sev_rule_acc = np.mean([r["sev_true"] == r["sev_pred_rule"] for r in rows])
    cat_major = Counter(r["cat_true"] for r in rows).most_common(1)[0]
    sev_major = Counter(r["sev_true"] for r in rows).most_common(1)[0]
    # resubstitution accuracy: the model scored on its own training data (not a fair estimate)
    vec, cm, sm = ai._models()
    X = vec.transform([ai._clean(t) for t, _, _ in DATA])
    cat_train = float(np.mean(cm.predict(X) == np.array([c for _, c, _ in DATA])))
    sev_train = float(np.mean(sm.predict(X) == np.array([s for _, _, s in DATA])))
    cat_correct = [r["cat_true"] == r["cat_pred"] for r in rows]
    both_correct = [r["cat_true"] == r["cat_pred"] and r["sev_true"] == r["sev_pred_rule"] for r in rows]
    return dict(
        n=n,
        category=dict(accuracy=float(cat_acc), majority_baseline=cat_major[1] / n, majority_class=cat_major[0],
                      training_accuracy=cat_train, per_class=per_class(rows, "cat_true", "cat_pred")),
        severity_model_only=dict(accuracy=float(sev_acc), majority_baseline=sev_major[1] / n,
                                 majority_class=sev_major[0], training_accuracy=sev_train,
                                 per_class=per_class(rows, "sev_true", "sev_pred")),
        severity_with_critical_rule=dict(accuracy=float(sev_rule_acc),
                                         per_class=per_class(rows, "sev_true", "sev_pred_rule")),
        priority_accuracy_with_rule=float(sev_rule_acc),
        confidence_heldout=confidence_block([r["conf_rule"] for r in rows], both_correct),
        confidence_basis="accuracy per band = share of examples where category AND severity (after the rule) were both right",
        label_counts=dict(category=dict(Counter(r["cat_true"] for r in rows)),
                          severity=dict(Counter(r["sev_true"] for r in rows))),
    ), rows


def duplicate_eval():
    originals = [t for t, _, _ in DATA]
    docs = originals + [PROBE_DUPLICATES[o] for o in PROBE_DUPLICATES]
    truth = {frozenset((o, PROBE_DUPLICATES[o])) for o in PROBE_DUPLICATES}
    texts = [ai.bug_text(d, "") for d in docs]
    sims = similarity_matrix(texts)
    pairs = [(float(sims[i, j]), docs[i], docs[j]) for i, j in combinations(range(len(docs)), 2)]

    def is_dup(a, b):
        k = frozenset((a, b))
        return k in truth or ADJUDICATED.get((a, b)) or ADJUDICATED.get((b, a))

    sweep = []
    for th in THRESHOLDS:
        flagged = [p for p in pairs if p[0] >= th]
        tp = sum(bool(is_dup(a, b)) for _, a, b in flagged)
        fp = len(flagged) - tp
        known = len(truth)
        found_known = sum(frozenset((a, b)) in truth for _, a, b in flagged)
        fn = known - found_known
        sweep.append(dict(threshold=th, flagged=len(flagged), tp=tp, fp=fp, fn=fn,
                          precision=tp / len(flagged) if flagged else None,
                          recall=found_known / known))
    th = ai.DUP_THRESHOLD
    flagged = [p for p in pairs if p[0] >= th]
    missed = sorted(((round(s, 3), a, b) for s, a, b in pairs if frozenset((a, b)) in truth and s < th))
    unknown = [(round(s, 3), a, b) for s, a, b in sorted(flagged, reverse=True)
               if frozenset((a, b)) not in truth and is_dup(a, b) is None]
    all_scores = [s for s, a, b in pairs if frozenset((a, b)) in truth]
    return dict(corpus_size=len(docs), pairs_scored=len(pairs), known_duplicate_pairs=len(truth),
                threshold=th, at_threshold=[s for s in sweep if abs(s["threshold"] - th) < 1e-9][0],
                sweep=sweep, missed_duplicates=missed,
                known_pair_scores=dict(min=min(all_scores), median=float(np.median(all_scores)), max=max(all_scores)),
                flagged_not_in_ground_truth=[(s, a, b) for s, a, b in unknown],
                adjudicated_count=len(ADJUDICATED))


def db_confidence(path):
    con = sqlite3.connect(path)
    rows = con.execute("SELECT ai_confidence, ai_source, review_status FROM bugs").fetchall()
    con.close()
    confs = [r[0] for r in rows]
    return dict(n=len(rows), mean=float(np.mean(confs)), median=float(np.median(confs)), min=min(confs), max=max(confs),
                sources=dict(Counter(r[1] for r in rows)), review_status=dict(Counter(r[2] for r in rows)),
                note="every bug in this database is still pending review, so there is no human decision to compare against")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db")
    ap.add_argument("--out", default="evaluation_results.json")
    args = ap.parse_args()
    cls, _ = classification_eval()
    dup = duplicate_eval()
    res = dict(classification=cls, duplicates=dup)
    if args.db:
        res["database_confidence"] = db_confidence(args.db)
    with open(args.out, "w") as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
