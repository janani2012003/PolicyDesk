"""Ticket triage: predict which team should handle a ticket.

A small classic ML model: cheaper, faster and easier to test than an LLM.
"""

import csv
import hashlib
import json
from functools import lru_cache
from pathlib import Path

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline

from app.evaluation import precision_recall_f1

MIN_MACRO_F1 = 0.75
REVIEW_BELOW = 0.40


def load_rows(path: Path) -> tuple[list[str], list[str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [r["text"] for r in rows], [r["category"] for r in rows]


def build_pipeline() -> Pipeline:
    # Letter groups (3 to 5) cope with new wording better than whole words here.
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        LogisticRegression(C=5, max_iter=2000),
    )


def _score(truth: list[str], guesses: list[str]) -> dict:
    classes = sorted(set(truth))
    per_class = {}
    for label in classes:
        precision, recall, f1 = precision_recall_f1(truth, guesses, label)
        per_class[label] = {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }
    pairs = list(zip(truth, guesses, strict=True))
    return {
        "rows": len(truth),
        "accuracy": round(sum(t == g for t, g in pairs) / len(truth), 3),
        "macro_f1": round(sum(c["f1"] for c in per_class.values()) / len(classes), 3),
        "per_class": per_class,
        "classes": classes,
        "confusion": [
            [sum(t == a and g == b for t, g in pairs) for b in classes] for a in classes
        ],
    }


def train(data: Path, holdout: Path, out: Path, seed: int = 42) -> dict:
    """Train on generated rows. Judge on hand-written rows the model never saw."""
    texts, labels = load_rows(data)
    # A random split of similar sentences looks great and proves little.
    train_x, test_x, train_y, test_y = train_test_split(
        texts, labels, test_size=0.25, random_state=seed, stratify=labels
    )
    split_model = build_pipeline().fit(train_x, train_y)
    random_split = _score(test_y, [str(g) for g in split_model.predict(test_x)])

    model = build_pipeline().fit(texts, labels)
    new_x, new_y = load_rows(holdout)
    honest = _score(new_y, [str(g) for g in model.predict(new_x)])
    baseline = max(new_y.count(c) for c in set(new_y)) / len(new_y)
    report = {
        "training_rows": len(texts),
        "seed": seed,
        "data_sha256": hashlib.sha256(data.read_bytes()).hexdigest(),
        "holdout_sha256": hashlib.sha256(holdout.read_bytes()).hexdigest(),
        "sklearn": sklearn.__version__,
        "random_split": random_split,
        "holdout": honest,
        "baseline_accuracy": round(baseline, 3),
        "promoted": honest["macro_f1"] >= MIN_MACRO_F1 and honest["accuracy"] > baseline,
    }
    if report["promoted"]:
        out.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, out / "triage.joblib")
        report["model_sha256"] = hashlib.sha256(
            (out / "triage.joblib").read_bytes()
        ).hexdigest()
        (out / "model_card.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


class Triage:
    def __init__(self, folder: Path):
        card = json.loads((folder / "model_card.json").read_text(encoding="utf-8"))
        file = folder / "triage.joblib"
        # joblib files can run code when loaded: load only your own, unchanged model.
        if hashlib.sha256(file.read_bytes()).hexdigest() != card["model_sha256"]:
            raise RuntimeError("The model file does not match its model card.")
        self.model = joblib.load(file)

    def predict(self, text: str) -> tuple[str, float]:
        scores = self.model.predict_proba([text])[0]
        best = int(scores.argmax())
        confidence = float(scores[best])
        if confidence < REVIEW_BELOW:
            return "needs_review", confidence  # a person decides
        return str(self.model.classes_[best]), confidence


@lru_cache(maxsize=4)
def load_triage(folder: str = "var/model") -> Triage | None:
    """None if no model has been trained: tickets then go to a person."""
    path = Path(folder)
    return Triage(path) if (path / "model_card.json").exists() else None
