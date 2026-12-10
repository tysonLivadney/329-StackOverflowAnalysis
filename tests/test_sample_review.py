"""Check the final sample, saved review labels and reported evaluation."""
import csv
import json
import random
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEVELS = {"Remembering", "Understanding", "Applying", "Analyzing", "Evaluating", "Creating"}


class SampleReviewTests(unittest.TestCase):
    def test_sample_labels_and_reported_results(self):
        def read(name):
            with (ROOT / name).open(encoding="utf-8", newline="") as file:
                return list(csv.DictReader(file))
        predictions = {row["question_id"]: row for row in read("data/processed/blooms_questions.csv")}
        rows = read("data/processed/blooms_sample100_reference.csv")
        references = {row["question_id"]: row for row in rows}
        self.assertEqual(len(rows), 100)
        self.assertEqual(len(references), 100)
        expected_sample = random.Random(20261211).sample(sorted(map(int, predictions)), 100)
        self.assertEqual([int(row["question_id"]) for row in rows], expected_sample)
        for row in rows:
            self.assertIn(row["reference_level"], LEVELS)
            self.assertIn(row["alternative_level"], LEVELS | {""})
            self.assertIn(row["review_confidence"], {"low", "medium", "high"})
            self.assertTrue(row["rationale"].strip())
        correct = sum(predictions[key]["suggested_level"] == row["reference_level"] for key, row in references.items())
        metrics = json.loads((ROOT / "outputs/blooms_sample100_evaluation_metrics.json").read_text())
        self.assertEqual(metrics["sample_questions"], 100)
        self.assertEqual(metrics["exact_matches"], correct)
        self.assertAlmostEqual(metrics["accuracy"], correct / 100)
        matrix = read("outputs/blooms_sample100_confusion_counts.csv")
        self.assertEqual(sum(int(value) for row in matrix for key, value in row.items() if key != "reference_level"), 100)
        self.assertEqual(sum(int(row[row["reference_level"]]) for row in matrix), correct)


if __name__ == "__main__":
    unittest.main()
