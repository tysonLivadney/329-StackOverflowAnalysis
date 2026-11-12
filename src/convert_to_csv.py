import csv
import json
from collections import defaultdict
from html import unescape
from html.parser import HTMLParser
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
QUESTIONS_PATH = DATA_DIR / "raw" / "questions_sample.json"
ANSWERS_PATH = DATA_DIR / "raw" / "answers_sample.json"
CSV_PATH = DATA_DIR / "processed" / "questions_and_answers.csv"
COLUMNS = ["question_id", "asker_id", "question_title", "question_body_text", "answer_id", "answerer_id"]


class QuestionTextParser(HTMLParser):
    BLOCK_TAGS = {"br", "div", "h1", "h2", "h3", "h4", "h5", "h6", "hr", "li", "p", "pre", "table", "td", "th", "tr", "blockquote"}

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in self.BLOCK_TAGS:
            self.parts.append(" ")


def body_to_text(body):
    parser = QuestionTextParser()
    parser.feed(body)
    parser.close()
    return " ".join("".join(parser.parts).split())


def read_items(path):
    return json.loads(path.read_text(encoding="utf-8"))["items"]


def build_rows(questions, answers):
    question_ids = {question["question_id"] for question in questions}
    answers_by_question = defaultdict(list)
    for answer in answers:
        question_id = answer["question_id"]
        if question_id not in question_ids:
            raise ValueError(f"Answer data contains question {question_id}, which is missing from the saved questions. Run collect_answers.py again.")
        answers_by_question[question_id].append(answer)

    for question in questions:
        question_id = question["question_id"]
        question_fields = {
            "question_id": question_id,
            "asker_id": question.get("owner", {}).get("user_id"),
            "question_title": " ".join(unescape(question["title"]).split()),
            "question_body_text": body_to_text(question["body"]),
        }
        matching_answers = answers_by_question.get(question_id, [{}])
        for answer in matching_answers:
            yield {
                **question_fields,
                "answer_id": answer.get("answer_id"),
                "answerer_id": answer.get("owner", {}).get("user_id"),
            }


def main():
    try:
        rows = list(build_rows(read_items(QUESTIONS_PATH), read_items(ANSWERS_PATH)))
    except FileNotFoundError:
        raise SystemExit("Collect questions and answers before exporting the CSV.") from None
    except ValueError as error:
        raise SystemExit(str(error)) from None

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} rows to {CSV_PATH}")


if __name__ == "__main__":
    main()
