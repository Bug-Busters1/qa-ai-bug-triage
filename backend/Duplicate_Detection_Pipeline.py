"""Standalone duplicate-detection pipeline for the bug database.

Reads every bug from the SQLite database, builds the same TF-IDF text the app uses
(app.ai.bug_text), computes pairwise cosine similarity, flags pairs at or above the
duplicate threshold and prints a report. Nothing is written back to the database.

Run from the backend/ folder:

    python Duplicate_Detection_Pipeline.py                       # uses ./qa_triage.db
    python Duplicate_Detection_Pipeline.py --db path/to/file.db
    python Duplicate_Detection_Pipeline.py --threshold 0.6 --top 10

The default threshold is app.ai.DUP_THRESHOLD (0.45, or the DUP_THRESHOLD env variable).
"""
import argparse
import os
import sqlite3
import sys
from itertools import combinations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai import DUP_THRESHOLD, bug_text


def load_bugs(db_path):
    """Return a list of dicts for every row in the bugs table."""
    if not os.path.exists(db_path):
        sys.exit(f"Database not found: {db_path}")
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            "SELECT id, title, description, steps, actual, status FROM bugs ORDER BY id"
        ).fetchall()
    except sqlite3.OperationalError as e:
        sys.exit(f"Could not read the bugs table: {e}")
    finally:
        con.close()
    return [dict(r) for r in rows]


def similarity_matrix(texts):
    """Pairwise cosine similarity of TF-IDF vectors, same settings as app.ai.find_duplicates."""
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
    m = vec.fit_transform(texts)
    return cosine_similarity(m)


def bug_texts(bugs):
    return [bug_text(b["title"], b["description"], b.get("steps") or "", b.get("actual") or "") for b in bugs]


def flag_pairs(bugs, threshold):
    """Return [(score, bug_a, bug_b)] for every pair at or above the threshold, best first."""
    if len(bugs) < 2:
        return [], None
    sims = similarity_matrix(bug_texts(bugs))
    flagged = []
    for i, j in combinations(range(len(bugs)), 2):
        if sims[i, j] >= threshold:
            flagged.append((float(sims[i, j]), bugs[i], bugs[j]))
    flagged.sort(key=lambda t: -t[0])
    return flagged, sims


def group_duplicates(bugs, flagged):
    """Union flagged pairs into clusters, so A~B and B~C show up as one group."""
    parent = {b["id"]: b["id"] for b in bugs}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for _, a, b in flagged:
        parent[find(a["id"])] = find(b["id"])
    groups = {}
    for b in bugs:
        groups.setdefault(find(b["id"]), []).append(b["id"])
    return [sorted(g) for g in groups.values() if len(g) > 1]


def print_report(bugs, flagged, sims, threshold, top):
    n = len(bugs)
    pairs = n * (n - 1) // 2
    print("=" * 72)
    print("Duplicate detection report")
    print("=" * 72)
    print(f"Bugs loaded            : {n}")
    print(f"Pairs compared         : {pairs}")
    print(f"Threshold              : {threshold}")
    print(f"Pairs flagged          : {len(flagged)}")
    if sims is not None and n > 1:
        upper = sims[np.triu_indices(n, k=1)]
        print(f"Score, all pairs       : mean {upper.mean():.3f}, median {np.median(upper):.3f}, max {upper.max():.3f}")
    groups = group_duplicates(bugs, flagged)
    print(f"Duplicate groups       : {len(groups)}")
    print()
    if not flagged:
        print("No pair reached the threshold.")
    else:
        print(f"Flagged pairs (highest {min(top, len(flagged))} of {len(flagged)}):")
        for score, a, b in flagged[:top]:
            print(f"  {score:.2f}  #{a['id']} {a['title'][:60]}")
            print(f"        #{b['id']} {b['title'][:60]}")
        print()
        print("Groups:")
        for g in groups:
            print("  " + ", ".join(f"#{i}" for i in g))
    print()
    print("Closest pair that was NOT flagged:")
    if sims is not None and n > 1:
        best = max(((sims[i, j], i, j) for i, j in combinations(range(n), 2) if sims[i, j] < threshold),
                   default=None, key=lambda t: t[0])
        if best:
            s, i, j = best
            print(f"  {s:.2f}  #{bugs[i]['id']} {bugs[i]['title'][:60]}  /  #{bugs[j]['id']} {bugs[j]['title'][:60]}")
    else:
        print("  (fewer than two bugs)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--db", default="qa_triage.db", help="path to the SQLite file (default ./qa_triage.db)")
    p.add_argument("--threshold", type=float, default=DUP_THRESHOLD, help=f"default {DUP_THRESHOLD}")
    p.add_argument("--top", type=int, default=20, help="how many flagged pairs to print")
    args = p.parse_args()
    bugs = load_bugs(args.db)
    flagged, sims = flag_pairs(bugs, args.threshold)
    print_report(bugs, flagged, sims, args.threshold, args.top)


if __name__ == "__main__":
    main()
