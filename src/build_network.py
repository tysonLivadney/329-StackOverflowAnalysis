import csv
from collections import defaultdict
from pathlib import Path

import networkx as nx


ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data/processed/questions_and_answers.csv"
# A fresh checkout can run the saved analysis without collecting data again.
if not CSV_PATH.exists():
    CSV_PATH = ROOT / "tests/data/network_snapshot.csv"


def build_network(csv_path):
    questions_by_user = defaultdict(set)
    answers_by_user = defaultdict(set)
    questions_by_pair = defaultdict(set)
    missing_user_rows = 0
    self_answer_rows = 0

    with csv_path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            asker = row["asker_id"]
            answerer = row["answerer_id"]
            question_id = row["question_id"]
            answer_id = row["answer_id"]

            if asker:
                questions_by_user[asker].add(question_id)
            if not answer_id:
                continue
            if answerer:
                answers_by_user[answerer].add(answer_id)
            if not asker or not answerer:
                missing_user_rows += 1
            elif answerer == asker:
                self_answer_rows += 1
            else:
                questions_by_pair[answerer, asker].add(question_id)

    graph = nx.DiGraph(
        missing_user_rows=missing_user_rows,
        self_answer_rows=self_answer_rows,
    )
    for user in questions_by_user.keys() | answers_by_user.keys():
        questions_asked = len(questions_by_user.get(user, ()))
        answers_written = len(answers_by_user.get(user, ()))
        graph.add_node(user, questions_asked=questions_asked, answers_written=answers_written)

    for (answerer, asker), question_ids in questions_by_pair.items():
        graph.add_edge(answerer, asker, weight=len(question_ids))

    return graph


def main():
    try:
        graph = build_network(CSV_PATH)
    except FileNotFoundError:
        raise SystemExit("Run python src/convert_to_csv.py to generate the CSV first.") from None

    print(f"Users: {graph.number_of_nodes():,}")
    print(f"Directed edges: {graph.number_of_edges():,}")
    print(f"Answer rows missing a user ID: {graph.graph['missing_user_rows']:,}")
    print(f"Self-answer rows excluded from edges: {graph.graph['self_answer_rows']:,}")


if __name__ == "__main__":
    main()
