"""Create a fixed review sample, then report agreement with human labels.

Run this once to create the sample and again after reviewing it.
The low/high groups are equal-sized halves of classified questions ranked by
keyword margin. Unresolved predictions are sampled separately.
"""

import csv
import random
from pathlib import Path

from classify_blooms import VERBS


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "data/processed/blooms_questions.csv"
SAMPLE_PATH = ROOT / "data/processed/blooms_evaluation.csv"
SEED = 42
PER_GROUP = 15
UNRESOLVED_COUNT = 10


def margin(row):
    scores = sorted((float(row[f"{level.lower()}_score"]) for level in VERBS), reverse=True)
    return (scores[0] - scores[1]) / sum(scores) if sum(scores) else 0.0


def create_sample():
    with SOURCE_PATH.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        columns = list(reader.fieldnames)
        rows = list(reader)

    for row in rows:
        row["confidence_margin"] = margin(row)
    classified = [row for row in rows if row["suggested_level"] in VERBS]
    classified.sort(key=lambda row: (row["confidence_margin"], row["question_id"]))
    midpoint = len(classified) // 2
    groups = {
        "low_margin": classified[:midpoint],
        "high_margin": classified[midpoint:],
        "unresolved": sorted(
            [row for row in rows if row["suggested_level"] not in VERBS],
            key=lambda row: row["question_id"],
        ),
    }
    randomizer = random.Random(SEED)
    sample = []
    for group, population in groups.items():
        count = UNRESOLVED_COUNT if group == "unresolved" else PER_GROUP
        for row in randomizer.sample(population, min(count, len(population))):
            row = dict(row)
            row["evaluation_group"] = group
            row["group_population"] = len(population)
            row["sample_seed"] = SEED
            row["reviewed_level"] = ""
            row["question_url"] = f"https://stackoverflow.com/questions/{row['question_id']}"
            sample.append(row)
    if "confidence_margin" not in columns:
        columns.append("confidence_margin")
    columns += ["evaluation_group", "group_population", "sample_seed", "question_url"]
    randomizer.shuffle(sample)
    with SAMPLE_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(sample)
    print(f"Created {len(sample)} questions in {SAMPLE_PATH}")
    print("Existing manual reviews are preserved in their original files.")


def show_results():
    with SAMPLE_PATH.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    estimates = []
    all_complete = True
    for group in ("low_margin", "high_margin", "unresolved"):
        sample = [row for row in rows if row["evaluation_group"] == group]
        if not sample:
            continue
        reviewed = [row for row in sample if row["reviewed_level"] in VERBS]
        print(f"{group}: {len(reviewed)}/{len(sample)} reviewed")
        if group == "unresolved":
            print("  Keyword classifier abstained; these labels help inspect missed questions.")
            continue
        all_complete = all_complete and len(reviewed) == len(sample)
        if reviewed:
            correct = sum(row["suggested_level"] == row["reviewed_level"] for row in reviewed)
            accuracy = correct / len(reviewed)
            print(f"  Agreement with your labels: {correct}/{len(reviewed)} ({accuracy:.1%})")
            estimates.append((int(sample[0]["group_population"]), accuracy))

    if all_complete and len(estimates) == 2:
        classified_count = sum(population for population, _ in estimates)
        estimate = sum(population * accuracy for population, accuracy in estimates) / classified_count
        unresolved_count = next(
            (int(row["group_population"]) for row in rows if row["evaluation_group"] == "unresolved"), 0
        )
        print(f"Population-weighted agreement estimate among classified questions: {estimate:.1%}")
        print(f"Classification coverage: {classified_count / (classified_count + unresolved_count):.1%}")
        print("Small sample estimate against one reviewer's labels, not a validated ground truth.")


def main():
    if not SAMPLE_PATH.exists():
        create_sample()
    show_results()


if __name__ == "__main__":
    main()
