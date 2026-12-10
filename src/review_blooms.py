"""Manually check questions from the final sample without seeing predictions."""
import csv
import textwrap
from pathlib import Path

from classify_blooms import VERBS
from score_blooms import read_csv, write_csv

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
REVIEW_PATH = DATA / "blooms_human_review.csv"
LEVELS = list(VERBS)


def main():
    questions = {row["question_id"]: row for row in read_csv(DATA / "blooms_questions.csv")}
    sample = read_csv(DATA / "blooms_sample100_reference.csv")
    saved = read_csv(REVIEW_PATH) if REVIEW_PATH.exists() else []
    reviews = {row["question_id"]: row["reviewed_level"] for row in saved}
    pending = [row["question_id"] for row in sample if row["question_id"] not in reviews]
    print(f"{len(pending)} questions left. Choose 1-6, s to skip, or q to quit.")
    try:
        for number, question_id in enumerate(pending, 1):
            question = questions[question_id]
            print(f"\nQuestion {number}/{len(pending)} | ID {question_id}")
            print(question["question_title"])
            print(textwrap.fill(question["question_prose"], width=90))
            print(f"https://stackoverflow.com/questions/{question_id}")
            for index, level in enumerate(LEVELS, 1):
                print(f"{index}. {level}")
            while True:
                choice = input("Level [1-6/s/q]: ").strip().lower()
                if choice == "q":
                    return
                if choice == "s":
                    break
                if choice not in {"1", "2", "3", "4", "5", "6"}:
                    print("Enter 1-6, s, or q.")
                    continue
                reviews[question_id] = LEVELS[int(choice) - 1]
                rows = [{"question_id": key, "reviewed_level": value} for key, value in reviews.items()]
                temporary = REVIEW_PATH.with_suffix(".tmp")
                write_csv(temporary, rows)
                temporary.replace(REVIEW_PATH)
                print(f"Saved: {reviews[question_id]}")
                break
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Earlier decisions are saved.")


if __name__ == "__main__":
    main()
