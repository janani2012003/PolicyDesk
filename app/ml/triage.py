"""Train, evaluate and safely load the ticket triage model."""

import csv
import hashlib
import json
from pathlib import Path

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

MIN_MACRO_F1 = 0.75
REVIEW_BELOW = 0.4


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_rows(path: Path) -> tuple[list[str], list[str]]:
    """Read ticket text and category labels from a CSV file."""
    texts = []
    labels = []

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not {"text", "category"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain text and category columns")

        for row in reader:
            text = (row.get("text") or "").strip()
            label = (row.get("category") or "").strip()

            if text and label:
                texts.append(text)
                labels.append(label)

    if not texts:
        raise ValueError(f"No valid ticket rows found in {path}")

    return texts, labels


def build_pipeline() -> Pipeline:
    """Build the character-based ticket classification pipeline."""
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    sublinear_tf=True,
                ),
            ),
            ("classifier", LogisticRegression(C=5, max_iter=2000)),
        ]
    )


def _metrics(truth: list[str], predictions: list[str], classes: list[str]) -> dict:
    """Calculate classification metrics."""
    per_class = {}

    for label in classes:
        per_class[label] = {
            "precision": round(
                precision_score(
                    truth, predictions, labels=[label],
                    average="macro", zero_division=0
                ),
                3,
            ),
            "recall": round(
                recall_score(
                    truth, predictions, labels=[label],
                    average="macro", zero_division=0
                ),
                3,
            ),
        }

    return {
        "accuracy": round(accuracy_score(truth, predictions), 3),
        "macro_f1": round(
            f1_score(
                truth, predictions, labels=classes,
                average="macro", zero_division=0
            ),
            3,
        ),
        "per_class": per_class,
        "confusion": confusion_matrix(
            truth, predictions, labels=classes
        ).tolist(),
        "classes": classes,
        "rows": len(truth),
    }


def train(
    data: Path,
    holdout: Path,
    out: Path,
    seed: int = 42,
) -> dict:
    """Train the classifier and promote it only when quality gates pass."""
    texts, labels = load_rows(data)
    holdout_texts, holdout_labels = load_rows(holdout)

    if len(set(labels)) < 2:
        raise ValueError("Training data must contain at least two categories")

    classes = sorted(set(labels))

    # Evaluate a random split of the training data.
    x_train, x_valid, y_train, y_valid = train_test_split(
        texts,
        labels,
        test_size=0.2,
        random_state=seed,
        stratify=labels,
    )

    split_model = build_pipeline()
    split_model.fit(x_train, y_train)
    split_predictions = split_model.predict(x_valid)

    random_split = _metrics(
        y_valid, list(split_predictions), classes
    )

    # Train the final model using all training rows.
    model = build_pipeline()
    model.fit(texts, labels)

    holdout_predictions = list(model.predict(holdout_texts))
    holdout_report = _metrics(
        holdout_labels, holdout_predictions, classes
    )

    # Baseline: always predict the most common training category.
    majority_label = max(set(labels), key=labels.count)
    baseline_accuracy = round(
        sum(label == majority_label for label in holdout_labels)
        / len(holdout_labels),
        3,
    )

    promoted = (
        holdout_report["macro_f1"] >= MIN_MACRO_F1
        and holdout_report["accuracy"] > baseline_accuracy
    )

    data_hashes = {
        "training": _sha256(data),
        "holdout": _sha256(holdout),
    }
    combined_hash = hashlib.sha256(
        json.dumps(data_hashes, sort_keys=True).encode("utf-8")
    ).hexdigest()

    report = {
        "training_rows": len(texts),
        "random_split": random_split,
        "holdout": holdout_report,
        "baseline_accuracy": baseline_accuracy,
        "promoted": promoted,
        "data_sha256": combined_hash,
    }

    out.mkdir(parents=True, exist_ok=True)
    model_path = out / "triage.joblib"
    card_path = out / "model_card.json"

    # Remove old artifacts so a rejected model cannot leave a stale model.
    model_path.unlink(missing_ok=True)
    card_path.unlink(missing_ok=True)

    if promoted:
        joblib.dump(model, model_path)

        card = {
            "model_sha256": _sha256(model_path),
            "data_sha256": combined_hash,
            "data_hashes": data_hashes,
            "seed": seed,
            "training_rows": len(texts),
            "holdout": holdout_report,
            "baseline_accuracy": baseline_accuracy,
            "scikit_learn_version": sklearn.__version__,
        }

        card_path.write_text(
            json.dumps(card, indent=2),
            encoding="utf-8",
        )

    return report


class Triage:
    """Load a verified model and route uncertain tickets to human review."""

    def __init__(self, folder: Path):
        folder = Path(folder)
        model_path = folder / "triage.joblib"
        card_path = folder / "model_card.json"

        if not model_path.is_file() or not card_path.is_file():
            raise RuntimeError("Model files are missing")

        try:
            card = json.loads(card_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError("Invalid model card") from exc

        expected_hash = card.get("model_sha256")
        actual_hash = _sha256(model_path)

        if not expected_hash or actual_hash != expected_hash:
            raise RuntimeError("Model hash verification failed")

        # Only load a model after verifying its hash.
        self.model = joblib.load(model_path)

    def predict(self, text: str) -> tuple[str, float]:
        """Return a category and confidence, or request human review."""
        if not isinstance(text, str) or not text.strip():
            return "needs_review", 0.0

        probabilities = self.model.predict_proba([text])[0]
        best_index = probabilities.argmax()
        confidence = float(probabilities[best_index])
        category = str(self.model.classes_[best_index])

        if confidence < REVIEW_BELOW:
            return "needs_review", confidence

        return category, confidence


def load_triage(folder: str = "var/model") -> Triage | None:
    """Load a promoted model when available."""
    try:
        return Triage(Path(folder))
    except (FileNotFoundError, RuntimeError):
        return None
