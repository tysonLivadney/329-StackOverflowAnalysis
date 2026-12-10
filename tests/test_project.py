"""Run with python -m unittest discover -s tests -v. No API calls are made."""

import contextlib
import csv
import io
import json
import math
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from build_network import build_network
from classify_blooms import classify_question, question_text, match_verbs
from calculate_metrics import calculate_user_metrics, calculate_network_metrics
from collect_questions import fetch_questions, utc_timestamp
from collect_answers import fetch_answers
from score_blooms import calculate_scores, partial_credit


class ProjectTests(unittest.TestCase):
    def test_graph_direction_weight_and_activity(self):
        rows = [
            ["q1", "A", "a1", "B"], ["q1", "A", "a2", "B"],
            ["q2", "A", "a3", "B"], ["q3", "B", "a4", "B"],
            ["q4", "A", "a5", ""], ["q5", "C", "", ""],
        ]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.csv"
            with path.open("w", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["question_id", "asker_id", "answer_id", "answerer_id"])
                writer.writerows(rows)
            graph = build_network(path)
        self.assertEqual(set(graph.edges), {("B", "A")})
        self.assertEqual(graph.edges["B", "A"]["weight"], 2)
        self.assertEqual(graph.nodes["A"]["questions_asked"], 3)
        self.assertEqual(graph.nodes["B"]["answers_written"], 4)
        self.assertEqual(graph.graph["missing_user_rows"], 1)
        self.assertEqual(graph.graph["self_answer_rows"], 1)
        self.assertEqual(graph.degree("C"), 0)

    def test_html_code_removed_and_words_separated(self):
        self.assertEqual(question_text("<p>Explain <code>create()</code> now.</p><pre><code>debug()</code></pre><p>Next</p>"), "Explain now. Next")

    def test_whole_word_and_phrase_matching(self):
        self.assertEqual(match_verbs("Playlist")['Remembering'], [])
        self.assertIn("carry out", match_verbs("CARRY OUT")['Applying'])

    def test_title_weight_and_classification(self):
        result = classify_question({"question_id": 1, "title": "Explain", "body": "<p>Apply.</p>"})
        self.assertEqual(result["suggested_level"], "Understanding")
        self.assertEqual(result["understanding_score"], 2)

    def test_tie_and_unclassified(self):
        tied = classify_question({"question_id": 1, "title": "Explain apply", "body": ""})
        empty = classify_question({"question_id": 2, "title": "xyz", "body": ""})
        self.assertEqual(tied["suggested_level"], "Ambiguous")
        self.assertEqual(empty["suggested_level"], "Unclassified")
        self.assertEqual(tied["confidence_margin"], 0)
        self.assertEqual(empty["confidence_margin"], 0)

    def test_question_limit_and_anonymous_cap(self):
        def fake(page, key):
            return {"items": list(range((page-1)*100, page*100)), "has_more": True, "quota_remaining": 100}
        with patch("collect_questions.fetch_questions_page", side_effect=fake) as request, patch("collect_questions.time.sleep"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(len(fetch_questions(150)), 150)
            self.assertEqual(request.call_count, 2)
            request.reset_mock()
            self.assertEqual(len(fetch_questions(None)), 2500)
            self.assertEqual(request.call_count, 25)

    def test_keyed_pagination_and_backoff(self):
        def fake(page, key):
            return {"items": [page], "has_more": page < 26, "quota_remaining": 100, "backoff": 2}
        with patch("collect_questions.fetch_questions_page", side_effect=fake), patch("collect_questions.time.sleep") as pause, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(len(fetch_questions(None, "fake-key")), 26)
            pause.assert_called_with(2)

    def test_answer_batches_and_pages(self):
        calls = []
        def fake(endpoint, params):
            calls.append((endpoint, dict(params)))
            return {"items": [len(calls)], "has_more": params["page"] == 1, "quota_remaining": 100, "backoff": 3}
        with patch("collect_answers.fetch_json", side_effect=fake), patch("collect_answers.time.sleep") as pause, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(len(fetch_answers(list(range(101)))), 4)
            self.assertEqual([p["page"] for _, p in calls], [1, 2, 1, 2])
            self.assertEqual(len(calls[0][0].split("/")[-2].split(";")), 100)
            self.assertEqual(pause.call_count, 3)
            pause.assert_called_with(3)

    def test_utc_dates(self):
        self.assertEqual(utc_timestamp("2020-01-01"), 1577836800)

    def test_metric_formulas_on_known_graph(self):
        graph = nx.DiGraph(missing_user_rows=0, self_answer_rows=0)
        graph.add_nodes_from([("A", {"questions_asked": 1, "answers_written": 0}),
                              ("B", {"questions_asked": 0, "answers_written": 1}),
                              ("C", {"questions_asked": 0, "answers_written": 0})])
        graph.add_edge("B", "A", weight=2)
        rows = {row["user_id"]: row for row in calculate_user_metrics(graph)}
        self.assertEqual(rows["A"]["in_degree_centrality"], 0.5)
        self.assertEqual(rows["B"]["out_degree_centrality"], 0.5)
        self.assertAlmostEqual(rows["B"]["hub_score"], 1)
        self.assertAlmostEqual(rows["A"]["authority_score"], 1)

    def test_evaluation_abstention_and_precision(self):
        rows = [{"prediction": "Applying", "reference": "Applying", "weight": 2},
                {"prediction": "Applying", "reference": "Evaluating", "weight": 1},
                {"prediction": "Unclassified", "reference": "Applying", "weight": 1}]
        summary, per_class = calculate_scores(rows)
        applying = next(row for row in per_class if row["level"] == "Applying")
        self.assertEqual(summary["accuracy"], 0.5)
        self.assertAlmostEqual(applying["precision"], 2/3)
        self.assertAlmostEqual(applying["recall"], 2/3)

    def test_ordinal_partial_credit(self):
        self.assertEqual(partial_credit("Applying", "Applying"), 1)
        self.assertEqual(partial_credit("Applying", "Understanding"), 0.5)
        self.assertEqual(partial_credit("Understanding", "Applying"), 0.5)
        self.assertEqual(partial_credit("Applying", "Evaluating"), 0)
        self.assertEqual(partial_credit("Unclassified", "Applying"), 0)
        self.assertEqual(partial_credit("Ambiguous", "Applying"), 0)

    def test_saved_network_against_snapshot(self):
        path = ROOT / "tests/data/network_snapshot.csv"
        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        pairs = defaultdict(set)
        for row in rows:
            if row["answer_id"] and row["asker_id"] and row["answerer_id"] and row["asker_id"] != row["answerer_id"]:
                pairs[row["answerer_id"], row["asker_id"]].add(row["question_id"])
        graph = build_network(path)
        self.assertEqual(graph.number_of_nodes(), 3686)
        self.assertEqual(graph.number_of_edges(), 2794)
        self.assertEqual(sum(len(values) for values in pairs.values()), 2813)
        self.assertEqual({edge: graph.edges[edge]["weight"] for edge in graph.edges},
                         {edge: len(values) for edge, values in pairs.items()})
        recomputed = {row["metric"]: row["value"] for row in calculate_network_metrics(graph)}
        with (ROOT / "outputs/network_metrics.csv").open(newline="") as file:
            for row in csv.DictReader(file):
                self.assertAlmostEqual(float(row["value"]), recomputed[row["metric"]])

    def test_all_saved_classifications_reproduce(self):
        questions = json.loads((ROOT / "tests/data/questions_snapshot.json").read_text(encoding="utf-8"))["items"]
        with (ROOT / "data/processed/blooms_questions.csv").open(encoding="utf-8", newline="") as file:
            saved = {row["question_id"]: row for row in csv.DictReader(file)}
        self.assertEqual(len(questions), 2500)
        for question in questions:
            result = classify_question(question)
            original = saved[str(question["question_id"])]
            self.assertEqual(result["suggested_level"], original["suggested_level"])
            for level in ("remembering", "understanding", "applying", "analyzing", "evaluating", "creating"):
                self.assertEqual(result[level+"_score"], int(original[level+"_score"]))

    def test_saved_hits_satisfy_weighted_equations(self):
        graph = build_network(ROOT / "tests/data/network_snapshot.csv")
        with (ROOT / "outputs/user_metrics.csv").open(newline="") as file:
            saved = {row["user_id"]: row for row in csv.DictReader(file)}
        hubs = {user: float(row["hub_score"]) for user, row in saved.items()}
        authorities = {user: float(row["authority_score"]) for user, row in saved.items()}
        next_hubs = {user: sum(graph.edges[user, neighbor]["weight"] * authorities[neighbor]
                               for neighbor in graph.successors(user)) for user in graph}
        next_authorities = {user: sum(graph.edges[neighbor, user]["weight"] * hubs[neighbor]
                                      for neighbor in graph.predecessors(user)) for user in graph}
        for values, expected in [(next_hubs, hubs), (next_authorities, authorities)]:
            total = sum(values.values())
            error = max(abs(values[user] / total - expected[user]) for user in graph)
            self.assertLess(error, 1e-6)
        self.assertAlmostEqual(sum(hubs.values()), 1)
        self.assertAlmostEqual(sum(authorities.values()), 1)


if __name__ == "__main__":
    unittest.main()
