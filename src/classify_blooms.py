"""Suggest Bloom levels using the ACM CCECC computing verb table.

Source: https://ccecc.acm.org/assessment/blooms-for-computing
This is a keyword baseline. Review suggested levels in context before reporting
them as final labels. Verbs can also be nouns (for example, list or code).
"""
import csv
import json
import re
from collections import Counter
from html import unescape
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT / "data/raw/questions_sample.json"
OUTPUT_PATH = ROOT / "data/processed/blooms_questions.csv"
SUMMARY_PATH = ROOT / "outputs/blooms_counts.csv"

VERBS = {
    "Remembering": "define duplicate enumerate find identify label list locate memorize name recall recognize reference retrieve select state".split(),
    "Understanding": "annotate classify comment convert demonstrate describe differentiate discuss exemplify explain infer interpret paraphrase report summarize translate".split(),
    "Applying": [
        "apply", "backup", "build", "calculate", "carry out", "code", "compile",
        "compute", "configure", "connect", "decrypt", "deploy", "diagram",
        "document", "edit", "encrypt", "execute", "graph", "illustrate",
        "implement", "install", "investigate", "iterate", "manipulate", "map",
        "measure", "modify", "operate", "perform", "produce", "provision",
        "randomize", "recover", "restore", "schedule", "solve", "store", "train",
        "use", "virtualize", "write",
    ],
    "Analyzing": "analyze articulate attribute automate categorize compare contextualize contrast correlate decompose deconstruct deduce detect discriminate distinguish examine generalize integrate model monitor organize outline predict simulate structure trace translate update".split(),
    "Evaluating": "adapt administer appraise argue assess choose critique debate debug decide defend estimate evaluate judge justify optimize prioritize prove support test validate value verify".split(),
    "Creating": "assemble collaborate compose construct create design develop devise formulate generate hypothesize invent make plan program script secure visualize".split(),
}


class QuestionTextParser(HTMLParser):
    # override methods to remove tags
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.open_code_tags = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"pre", "code"}:
            self.open_code_tags += 1
        self.text_parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"pre", "code"} and self.open_code_tags > 0:
            self.open_code_tags -= 1
        self.text_parts.append(" ")

    def handle_data(self, text):
        if self.open_code_tags == 0:
            self.text_parts.append(text)


def question_text(html):
    parser = QuestionTextParser()
    parser.feed(html)
    parser.close()
    # Collapse extra spaces and line breaks to make one readable line.
    return " ".join("".join(parser.text_parts).split())


def match_verbs(text):
    words = re.findall(r"[a-z]+", text.lower())
    text = " " + " ".join(words) + " "
    matches = {}
    for level, verbs in VERBS.items():
        matches[level] = []
        for verb in verbs:
            if " " + verb + " " in text:
                matches[level].append(verb)
    return matches


def classify_question(question):
    title = " ".join(unescape(question["title"]).split())
    prose = question_text(question["body"])
    title_matches = match_verbs(title)
    body_matches = match_verbs(prose)

    scores = {}
    for level in VERBS:
        scores[level] = 2 * len(title_matches[level]) + len(body_matches[level])     # Distinct title verbs get weight 2 and distinct body verbs get weight 1.
    highest = max(scores.values())
    candidates = [level for level, score in scores.items() if score == highest]
    if highest == 0:
        suggested = "Unclassified"
        reason = "No listed base-form verb matched"
    elif len(candidates) > 1:
        suggested = "Ambiguous"
        reason = "Multiple levels tied for highest score"
    else:
        suggested = candidates[0]
        reason = "Unique highest keyword score; context review required"

    # Relative gap between the strongest and second-strongest scores.
    # This measures keyword separation, not the probability of being correct.
    ranked_scores = sorted(scores.values(), reverse=True)
    confidence_margin = (
        (ranked_scores[0] - ranked_scores[1]) / sum(ranked_scores)
        if sum(ranked_scores) else 0.0
    )

    row = {
        "confidence_margin": confidence_margin,
        "question_id": question["question_id"],
        "question_title": title,
        "question_prose": prose,
        "suggested_level": suggested,
        "review_reason": reason,
        "reviewed_level": "",
    }
    for level in VERBS:
        row[f"{level.lower()}_score"] = scores[level]
        row[f"{level.lower()}_title_verbs"] = "; ".join(title_matches[level])
        row[f"{level.lower()}_body_verbs"] = "; ".join(body_matches[level])
    return row


def main():
    if OUTPUT_PATH.exists():
        raise SystemExit(
            f"{OUTPUT_PATH} already exists. Rename it before rerunning to preserve manual labels."
        )
    try:
        questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))["items"]
    except FileNotFoundError:
        raise SystemExit("Collect questions first.") from None
    rows = []
    seen_questions = set()
    for question in questions:
        if question["question_id"] not in seen_questions:
            rows.append(classify_question(question))
            seen_questions.add(question["question_id"])
    if not rows:
        raise SystemExit("No questions to classify.")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(row["suggested_level"] for row in rows)
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SUMMARY_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["suggested_level", "questions", "fraction"])
        for level in [*VERBS, "Ambiguous", "Unclassified"]:
            writer.writerow([level, counts[level], counts[level] / len(rows)])
    print(f"Saved {len(rows)} question suggestions to {OUTPUT_PATH}")
    print(f"Saved suggested-level counts to {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
