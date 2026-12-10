"""Shared scoring and CSV helpers for the Bloom evaluation."""
import csv

from classify_blooms import VERBS

LEVELS = list(VERBS)
PREDICTIONS = LEVELS + ["Ambiguous", "Unclassified"]


def partial_credit(prediction, reference):
    """Exploratory ordinal score: exact=1, adjacent=0.5, all other cases=0.

    Bloom levels do not have a validated equal-distance scale. This score is a
    sensitivity analysis added after review, not a replacement for accuracy.
    """
    if prediction not in LEVELS:
        return 0.0
    distance = abs(LEVELS.index(prediction) - LEVELS.index(reference))
    if distance == 0:
        return 1.0
    if distance == 1:
        return 0.5
    return 0.0


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def calculate_scores(rows):
    total = sum(row["weight"] for row in rows)
    correct = sum(row["weight"] for row in rows if row["prediction"] == row["reference"])
    per_class = []
    for level in LEVELS:
        true_positive = sum(row["weight"] for row in rows
                            if row["prediction"] == level and row["reference"] == level)
        predicted = sum(row["weight"] for row in rows if row["prediction"] == level)
        support = sum(row["weight"] for row in rows if row["reference"] == level)
        precision = true_positive / predicted if predicted else None
        recall = true_positive / support if support else None
        f1 = 2 * true_positive / (predicted + support) if predicted + support else None
        per_class.append({"level": level, "precision": precision, "recall": recall,
                          "f1": f1, "estimated_support": support,
                          "sample_support": sum(row["reference"] == level for row in rows)})
    supported = [row for row in per_class if row["estimated_support"] > 0]
    summary = {
        "accuracy": correct / total if total else None,
        "macro_precision_supported_classes": sum(row["precision"] or 0 for row in supported) / len(supported),
        "macro_recall_supported_classes": sum(row["recall"] for row in supported) / len(supported),
        "macro_f1_supported_classes": sum(row["f1"] or 0 for row in supported) / len(supported),
        "weighted_precision": sum((row["precision"] or 0) * row["estimated_support"] for row in per_class) / total,
        "weighted_recall": sum((row["recall"] or 0) * row["estimated_support"] for row in per_class) / total,
        "weighted_f1": sum((row["f1"] or 0) * row["estimated_support"] for row in per_class) / total,
        "estimated_population": total,
    }
    return summary, per_class
