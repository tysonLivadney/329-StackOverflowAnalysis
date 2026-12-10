"""Evaluate saved keyword predictions against the revised 100-question review."""
import json
from pathlib import Path

from score_blooms import LEVELS, PREDICTIONS, calculate_scores, partial_credit, read_csv, write_csv

ROOT = Path(__file__).resolve().parents[1]


def main():
    references = read_csv(ROOT / "data/processed/blooms_sample100_reference.csv")
    predictions = {row["question_id"]: row["suggested_level"]
                   for row in read_csv(ROOT / "data/processed/blooms_questions.csv")}
    if len(references) != 100 or len({row["question_id"] for row in references}) != 100:
        raise ValueError("Expected exactly 100 unique reviewed questions")
    if any(row["reference_level"] not in LEVELS for row in references):
        raise ValueError("Invalid reference level")
    rows = [{"question_id": row["question_id"], "prediction": predictions[row["question_id"]],
             "reference": row["reference_level"], "weight": 1} for row in references]
    definite = [row for row in rows if row["prediction"] in LEVELS]
    metrics, classes = calculate_scores(rows)
    metrics["evaluated_questions"] = metrics.pop("estimated_population")
    metrics.update({
        "sample_seed": 20261211, "source_dataset_questions": 2500,
        "sample_questions": len(rows), "exact_matches": sum(row["prediction"] == row["reference"] for row in rows),
        "definite_predictions": len(definite), "coverage": len(definite) / len(rows),
        "definite_accuracy": calculate_scores(definite)[0]["accuracy"],
        "partial_credit_score": sum(partial_credit(row["prediction"], row["reference"]) for row in rows) / len(rows),
        "definite_partial_credit_score": sum(partial_credit(row["prediction"], row["reference"]) for row in definite) / len(definite),
        "scope": "Revised AI reference labels for a random sample of100; not a full-dataset or independent expert evaluation",
    })
    for row in classes:
        row["support"] = row.pop("estimated_support")
    matrix = [{"reference_level": level, **{
        predicted: sum(row["reference"] == level and row["prediction"] == predicted for row in rows)
        for predicted in PREDICTIONS}} for level in LEVELS]
    output = ROOT / "outputs"
    write_csv(output / "blooms_sample100_class_metrics.csv", classes)
    write_csv(output / "blooms_sample100_confusion_counts.csv", matrix)
    (output / "blooms_sample100_evaluation_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
