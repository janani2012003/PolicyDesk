"""Train the ticket triage model and print its report card."""

import sys
from pathlib import Path

from app.ml.triage import MIN_MACRO_F1, train


def main() -> None:
    data = Path(__file__).resolve().parent.parent / "data"
    report = train(data / "tickets.csv", data / "tickets_holdout.csv", Path("var/model"))
    split, honest = report["random_split"], report["holdout"]
    print(f"trained on {report['training_rows']} rows")
    print(f"random split : accuracy {split['accuracy']}  <- too good to believe")
    print(f"new wording  : accuracy {honest['accuracy']} on {honest['rows']} hand-written rows")
    print(f"baseline     : accuracy {report['baseline_accuracy']} (always one class)")
    print(f"macro F1     : {honest['macro_f1']} (gate {MIN_MACRO_F1})")
    for label, scores in honest["per_class"].items():
        print(f"  {label:11} precision {scores['precision']:<6} recall {scores['recall']}")
    print("confusion matrix (rows = truth): " + ", ".join(honest["classes"]))
    for row in honest["confusion"]:
        print("  ", row)
    print("PROMOTED to var/model" if report["promoted"] else "REJECTED: below the gate")
    sys.exit(0 if report["promoted"] else 1)


if __name__ == "__main__":
    main()
