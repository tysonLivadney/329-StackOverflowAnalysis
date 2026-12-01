"""Save preliminary Bloom distributions and comparable network views.

Uses the original keyword suggestions for every question. Human review is still
in progress, so these figures do not mix reviewed and automated labels.
"""

import csv
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from build_network import CSV_PATH, build_network
from classify_blooms import VERBS
from show_top_degree import top_users


ROOT = Path(__file__).resolve().parents[1]
LABELS_PATH = ROOT / "data/processed/blooms_questions.csv"
OUTPUT_DIR = ROOT / "outputs"
CATEGORIES = [*VERBS, "Ambiguous", "Unclassified"]
COLORS = ["#6699cc", "#66aa99", "#ddaa44", "#aa88cc", "#dd7777", "#77aacc", "#999999", "#cccccc"]


def load_levels():
    with LABELS_PATH.open(encoding="utf-8", newline="") as file:
        labels = {row["question_id"]: row["suggested_level"] for row in csv.DictReader(file)}
    if any(level not in CATEGORIES for level in labels.values()):
        raise ValueError("Classification file contains an unexpected level.")
    return labels


def count_interactions(labels):
    # Sets count each answerer-asker-question once, even with multiple answers.
    interactions = defaultdict(set)
    with CSV_PATH.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            question_id = row["question_id"]
            if question_id not in labels:
                raise ValueError("Some questions lack labels. Regenerate the classification file.")
            if not row["answer_id"] or not row["asker_id"] or not row["answerer_id"]:
                continue
            if row["asker_id"] == row["answerer_id"]:
                continue
            key = (labels[question_id], row["answerer_id"], row["asker_id"])
            interactions[key].add(question_id)
    return interactions


def main():
    graph = build_network(CSV_PATH)
    labels = load_levels()
    interactions = count_interactions(labels)
    question_counts = Counter(labels.values())
    interaction_counts = Counter()
    for (level, answerer, asker), questions in interactions.items():
        interaction_counts[level] += len(questions)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUTPUT_DIR / "blooms_summary.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["keyword_category", "questions", "question_fraction", "question_interactions"])
        for level in CATEGORIES:
            writer.writerow([level, question_counts[level], question_counts[level] / len(labels),
                             interaction_counts[level]])

    figure, ax = plt.subplots(figsize=(12, 6), layout="constrained")
    bars = ax.barh(CATEGORIES, [question_counts[level] for level in CATEGORIES], color=COLORS)
    ax.bar_label(bars, padding=4)
    ax.invert_yaxis()
    ax.set_xlabel("Number of unique questions")
    ax.set_title("Preliminary Bloom classifications | keyword-based suggestions")
    ax.margins(x=0.15)
    figure.savefig(OUTPUT_DIR / "blooms_distribution.png", dpi=180)
    plt.close(figure)

    # Reuse the top-degree selection from the earlier visualization.
    users = list(dict.fromkeys(top_users(graph.in_degree()) + top_users(graph.out_degree())))
    if not users:
        raise SystemExit("No connected users to display.")
    visible = graph.subgraph(users)
    positions = nx.circular_layout(users)
    sizes = [200 + 25 * (graph.nodes[user]["questions_asked"] +
                        graph.nodes[user]["answers_written"]) for user in users]
    panels = [("All included interactions", visible, "#557799")]
    for level, color in zip(CATEGORIES, COLORS):
        level_graph = nx.DiGraph()
        level_graph.add_nodes_from(users)
        for (category, answerer, asker), questions in interactions.items():
            if category == level and answerer in visible and asker in visible:
                level_graph.add_edge(answerer, asker, weight=len(questions))
        panels.append((level, level_graph, color))

    figure, axes = plt.subplots(3, 3, figsize=(18, 15), layout="constrained")
    for ax, (title, panel, color) in zip(axes.flat, panels):
        edges = list(panel.edges())
        nx.draw_networkx(
            panel, positions, ax=ax, nodelist=users, edgelist=edges,
            node_size=sizes, node_color="#d9e5ee", font_size=6,
            width=[panel.edges[edge]["weight"] for edge in edges],
            edge_color=color, arrowsize=12, connectionstyle="arc3,rad=0.12",
        )
        ax.set_title(f"{title} ({len(edges)} edges)")
        ax.margins(0.2)
        ax.set_axis_off()
    figure.suptitle(
        "Preliminary Bloom networks | same top 10 askers and top 10 answerers in every panel\n"
        "Arrows: answerer to asker | size: total activity | width: distinct questions answered",
        fontsize=14,
    )
    figure.savefig(OUTPUT_DIR / "blooms_networks.png", dpi=180)
    plt.close(figure)
    print(f"Saved blooms_distribution.png, blooms_networks.png and blooms_summary.csv in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
