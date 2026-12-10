"""Evaluate frozen keyword predictions against the contextual AI reference sample.

Weights are stratum population / stratum sample size. Abstentions are included
as missed classifications in end-to-end recall and accuracy. This is agreement
with AI reference judgments, not validated accuracy against an expert panel.
"""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from classify_blooms import VERBS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
OUTPUT = ROOT / "outputs"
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


def main():
    sample = read_csv(DATA / "blooms_evaluation.csv")
    reference_rows = read_csv(DATA / "blooms_ai_reference.csv")
    reference = {row["question_id"]: row for row in reference_rows}
    assert len(reference) == len(reference_rows), "Duplicate reference IDs"
    assert set(reference) == {row["question_id"] for row in sample}, "Reference/sample mismatch"
    populations = {}
    for row in sample:
        group = row["evaluation_group"]
        population = int(row["group_population"])
        assert group not in populations or populations[group] == population
        populations[group] = population
    sizes = Counter(row["evaluation_group"] for row in sample)
    comparisons = []
    for row in sample:
        ref = reference[row["question_id"]]
        assert ref["reference_level"] in LEVELS
        comparisons.append({
            "question_id": row["question_id"], "group": row["evaluation_group"],
            "prediction": row["suggested_level"], "reference": ref["reference_level"],
            "alternative": ref["alternative_level"],
            "weight": populations[row["evaluation_group"]] / sizes[row["evaluation_group"]],
            "exact_match": row["suggested_level"] == ref["reference_level"],
            "ordinal_credit": partial_credit(row["suggested_level"], ref["reference_level"]),
            "rationale": ref["rationale"],
        })
    classified = [row for row in comparisons if row["prediction"] in LEVELS]
    summary, per_class = calculate_scores(comparisons)
    conditional, conditional_classes = calculate_scores(classified)
    summary["conditional_classified_metrics"] = conditional
    summary["coverage"] = sum(row["weight"] for row in classified) / sum(populations.values())
    summary["sample_questions"] = len(comparisons)
    summary["sample_classified_questions"] = len(classified)
    summary["sample_exact_matches"] = sum(row["exact_match"] for row in comparisons)
    summary["sample_accuracy_all_40"] = summary["sample_exact_matches"] / len(comparisons)
    summary["sample_accuracy_classified_30"] = sum(row["exact_match"] for row in classified) / len(classified)
    summary["sample_ordinal_score_all_40"] = sum(row["ordinal_credit"] for row in comparisons) / len(comparisons)
    summary["sample_ordinal_score_classified_30"] = sum(row["ordinal_credit"] for row in classified) / len(classified)
    summary["population_weighted_ordinal_score"] = sum(row["weight"] * row["ordinal_credit"] for row in comparisons) / sum(populations.values())
    summary["classified_weighted_ordinal_score"] = sum(row["weight"] * row["ordinal_credit"] for row in classified) / sum(row["weight"] for row in classified)
    summary["ordinal_rule"] = "Exploratory post-review sensitivity: exact=1, adjacent Bloom level=0.5, more distant or abstention=0. Not standard accuracy."
    summary["alternative_label_sensitivity"] = sum(
        row["weight"] for row in comparisons
        if row["exact_match"] or (row["alternative"] and row["prediction"] == row["alternative"])
    ) / sum(populations.values())
    summary["reference_source"] = "AI-assisted contextual judgments, not independent expert ground truth"
    summary["weighting"] = "stratum population / sampled questions in stratum"
    summary["undefined_metrics"] = "null in class CSVs; zero contribution in aggregate precision/F1"
    summary["groups"] = []
    for group, population in populations.items():
        group_rows = [row for row in comparisons if row["group"] == group]
        summary["groups"].append({"group": group, "population": population,
                                   "sample": len(group_rows),
                                   "exact_matches": sum(row["exact_match"] for row in group_rows)})
    OUTPUT.mkdir(exist_ok=True)
    write_csv(OUTPUT / "blooms_evaluation_details.csv", comparisons)
    write_csv(OUTPUT / "blooms_class_metrics.csv", per_class)
    write_csv(OUTPUT / "blooms_classified_metrics.csv", conditional_classes)
    matrix = []
    for level in LEVELS:
        matrix.append({"reference_level": level, **{
            predicted: sum(row["reference"] == level and row["prediction"] == predicted
                           for row in comparisons) for predicted in PREDICTIONS}})
    write_csv(OUTPUT / "blooms_confusion_counts.csv", matrix)
    (OUTPUT / "blooms_evaluation_metrics.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
