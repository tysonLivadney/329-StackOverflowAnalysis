"""Label a fixed evaluation sample without seeing the classifier's predictions."""

import csv
import os
import textwrap
from pathlib import Path

from classify_blooms import VERBS


REVIEW_PATH = Path(__file__).resolve().parents[1] / "data/processed/blooms_evaluation.csv"
LEVELS = list(VERBS)


def save_reviews(rows, columns):
    temporary = REVIEW_PATH.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temporary, REVIEW_PATH)


def main():
    if not REVIEW_PATH.exists():
        raise SystemExit("Run python src/evaluate_blooms.py first to create the sample.")
    with REVIEW_PATH.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames
        rows = list(reader)
    pending = [row for row in rows if not row["reviewed_level"].strip()]
    print(f"{len(pending)} questions left. Choose 1-6, s to skip, or q to quit.")
    print("Predictions are hidden so you can judge each question independently.")
    try:
        for number, row in enumerate(pending, start=1):
            print("\n" + "-" * 75)
            print(f"Question {number}/{len(pending)} | ID {row['question_id']}")
            print(row["question_title"])
            print()
            print(textwrap.fill(row["question_prose"], width=90))
            print(f"\nFull question (including code): {row['question_url']}")
            for index, level in enumerate(LEVELS, start=1):
                print(f"{index}. {level}")
            while True:
                choice = input("\nLevel [1-6/s/q]: ").strip().lower()
                if choice == "q":
                    return
                if choice == "s":
                    break
                if choice not in {"1", "2", "3", "4", "5", "6"}:
                    print("Enter 1-6, s, or q.")
                    continue
                row["reviewed_level"] = LEVELS[int(choice) - 1]
                save_reviews(rows, columns)
                print(f"Saved: {row['reviewed_level']}")
                break
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Earlier decisions are saved.")


if __name__ == "__main__":
    main()
