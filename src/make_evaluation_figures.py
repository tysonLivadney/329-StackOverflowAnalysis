"""Draw the report evaluation figures from the saved 100-question results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from score_blooms import LEVELS, PREDICTIONS, read_csv
from score_sample_review import main as score_sample

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report/figures"


def main():
    score_sample()
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 11})
    metrics = json.loads((ROOT / "outputs/blooms_sample100_evaluation_metrics.json").read_text())
    classes = read_csv(ROOT / "outputs/blooms_sample100_class_metrics.csv")
    confusion = read_csv(ROOT / "outputs/blooms_sample100_confusion_counts.csv")

    names = ["Exact agreement", "Weighted precision", "Weighted recall", "Weighted F1"]
    values = [100 * metrics[key] for key in ("accuracy", "weighted_precision", "weighted_recall", "weighted_f1")]
    figure, ax = plt.subplots(figsize=(9, 4.3))
    bars = ax.barh(names, values, color=["#dc9a48", "#669cc0", "#669cc0", "#669cc0"])
    ax.bar_label(bars, labels=[f"{value:.2f}%" for value in values], padding=5)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Percent")
    ax.set_title("Classifier results: 100-question sample")
    ax.spines[["top", "right"]].set_visible(False)
    note = (f"{metrics['exact_matches']}/{metrics['sample_questions']} exact matches; "
            f"{metrics['definite_predictions']} definite predictions; "
            f"agreement among definite predictions: {metrics['definite_accuracy']:.2%}.")
    figure.text(0.5, 0.025, note, ha="center", fontsize=9)
    figure.tight_layout(rect=(0, 0.08, 1, 1))
    figure.savefig(OUT / "evaluation_sample100.png", dpi=180)
    plt.close(figure)

    matrix = [[int(row[column]) for column in PREDICTIONS] for row in confusion]
    figure, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    ax.imshow(matrix, cmap="Blues", vmin=0)
    ax.set_xticks(range(len(PREDICTIONS)), PREDICTIONS, rotation=35, ha="right")
    ax.set_yticks(range(len(LEVELS)), LEVELS)
    ax.set_xlabel("Original keyword prediction")
    ax.set_ylabel("Revised AI reference label")
    ax.set_title("Confusion matrix: 100-question sample")
    maximum = max(map(max, matrix))
    for i, values in enumerate(matrix):
        for j, value in enumerate(values):
            ax.text(j, i, str(value), ha="center", va="center", color="white" if value > maximum / 2 else "black")
    figure.savefig(OUT / "confusion_matrix_sample100.png", dpi=180)
    plt.close(figure)

    figure, ax = plt.subplots(figsize=(10, 5.8))
    y = np.arange(len(classes))
    for offset, key, label, color in [(-0.25, "precision", "Precision", "#669cc0"),
                                       (0, "recall", "Recall", "#dc9a48"),
                                       (0.25, "f1", "F1", "#87a887")]:
        values = [100 * float(row[key]) if row[key] else np.nan for row in classes]
        bars = ax.barh(y + offset, values, height=0.23, label=label, color=color)
        ax.bar_label(bars, labels=[f"{value:.1f}" if np.isfinite(value) else "" for value in values], padding=3, fontsize=8)
        for position, value in zip(y + offset, values):
            if not np.isfinite(value):
                ax.text(1, position, "n/a", va="center", fontsize=8)
    ax.set_yticks(y, [f"{row['level']} (n={int(float(row['support']))})" for row in classes])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Percent")
    ax.set_title("Results by Bloom level: 100-question sample")
    ax.legend(loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    figure.text(0.5, 0.02, "n = AI reference count. Creating recall is undefined because there are no Creating reference cases.", ha="center", fontsize=9)
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    figure.savefig(OUT / "class_metrics_sample100.png", dpi=180)
    plt.close(figure)
    print(f"Saved three evaluation figures in {OUT}")


if __name__ == "__main__":
    main()
