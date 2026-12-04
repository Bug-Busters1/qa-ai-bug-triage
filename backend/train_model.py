"""Train the triage model the app uses and save it with joblib.

Run from the backend/ folder:

    python train_model.py                       # writes models/qa_triage_model.pkl
    python train_model.py --out some/path.pkl

It calls app.ai._models(), the same function the app calls at runtime, so the saved
vectorizer and the two logistic regression models (category, severity) are exactly what
the running app trains from app/seed_data.py. The app does not need this file: it trains
in memory on first use and works with or without the .pkl.

Load it back with:

    import joblib
    bundle = joblib.load("models/qa_triage_model.pkl")
    bundle["vectorizer"], bundle["category_model"], bundle["severity_model"]
"""
import argparse
import os
from datetime import datetime, timezone

import joblib
import sklearn

from app import ai
from app.seed_data import DATA


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join("models", "qa_triage_model.pkl"))
    args = p.parse_args()

    vec, cat_model, sev_model = ai._models()
    bundle = {
        "vectorizer": vec,
        "category_model": cat_model,
        "severity_model": sev_model,
        "meta": {
            "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sklearn_version": sklearn.__version__,
            "training_examples": len(DATA),
            "categories": [str(c) for c in cat_model.classes_],
            "severities": [str(c) for c in sev_model.classes_],
            "vocabulary_size": len(vec.vocabulary_),
            "source": "app/seed_data.py via app.ai._models()",
        },
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    joblib.dump(bundle, args.out)
    print(f"saved {args.out} ({os.path.getsize(args.out) / 1024:.0f} KB)")
    for k, v in bundle["meta"].items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
