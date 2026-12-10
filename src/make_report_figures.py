"""Generate compact figures from saved results for the written report."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from build_network import CSV_PATH, build_network
from show_blooms import load_levels, count_interactions

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report/figures"

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 11})
    with (ROOT / "outputs/top_degree_metrics.csv").open(newline="") as file:
        users = list(csv.DictReader(file))
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.3), layout="constrained")
    for ax, flag, degree, title, color in [
        (axes[0], "top_10_asker", "in_degree", "Top askers by in-degree", "#dc9a48"),
        (axes[1], "top_10_answerer", "out_degree", "Top answerers by out-degree", "#669cc0"),
    ]:
        selected = sorted([row for row in users if int(row[flag])], key=lambda row: (-int(row[degree]), row["user_id"]))
        bars = ax.barh([row["user_id"] for row in selected], [int(row[degree]) for row in selected], color=color)
        ax.bar_label(bars, padding=3, fontsize=9)
        ax.invert_yaxis()
        ax.set_title(title)
        ax.set_xlabel("Different users")
        ax.margins(x=0.15)
    figure.savefig(OUT / "degree_comparison.png", dpi=170)
    plt.close(figure)

    with (ROOT / "outputs/blooms_confusion_counts.csv").open(newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames[1:]
        matrix_rows = list(reader)
    matrix = [[int(row[column]) for column in columns] for row in matrix_rows]
    figure, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    image = ax.imshow(matrix, cmap="Blues", vmin=0)
    ax.set_xticks(range(len(columns)), columns, rotation=35, ha="right")
    ax.set_yticks(range(len(matrix_rows)), [row["reference_level"] for row in matrix_rows])
    ax.set_xlabel("Keyword prediction")
    ax.set_ylabel("AI reference judgment")
    for i, values in enumerate(matrix):
        for j, value in enumerate(values):
            ax.text(j, i, str(value), ha="center", va="center", color="white" if value > 5 else "black")
    ax.set_title("Evaluation sample confusion counts (40 questions)")
    figure.savefig(OUT / "confusion_matrix.png", dpi=170)
    plt.close(figure)

    with (ROOT / "outputs/blooms_counts.csv").open(newline="") as file:
        counts = list(csv.DictReader(file))
    figure, ax = plt.subplots(figsize=(10, 3.9), layout="constrained")
    bars = ax.barh([row["suggested_level"] for row in counts], [int(row["questions"]) for row in counts], color="#669cc0")
    ax.bar_label(bars, padding=3)
    ax.invert_yaxis()
    ax.set_xlabel("Questions")
    ax.set_title("Original keyword suggestions")
    ax.margins(x=0.12)
    figure.savefig(OUT / "blooms_counts.png", dpi=170)
    plt.close(figure)

    graph = build_network(CSV_PATH)
    focus = sorted(graph, key=lambda user: (-graph.in_degree(user), user))[0]
    partners = sorted(graph.predecessors(focus))
    users = [focus] + partners
    positions = nx.circular_layout(partners)
    positions[focus] = (0.0, 0.0)
    interactions = count_interactions(load_levels())
    figure, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    for ax, category in zip(axes, ["All questions", "Applying", "Evaluating"]):
        panel = nx.DiGraph()
        panel.add_nodes_from(users)
        for partner in partners:
            if category == "All questions":
                weight = graph.edges[partner, focus]["weight"]
            else:
                weight = len(interactions.get((category, partner, focus), ()))
            if weight:
                panel.add_edge(partner, focus, weight=weight)
        nx.draw_networkx(panel, positions, ax=ax, nodelist=users,
                         node_color=["#e9aa59"]+["#72aed3"]*len(partners),
                         node_size=[140+12*(graph.nodes[user]["questions_asked"]+graph.nodes[user]["answers_written"]) for user in users],
                         width=[panel.edges[edge]["weight"] for edge in panel.edges],
                         arrowsize=13, font_size=6, connectionstyle="arc3,rad=0.1")
        ax.set_title(f"{category} ({panel.number_of_edges()} partners)")
        ax.set_axis_off()
        ax.margins(0.22)
    figure.suptitle(f"Asker {focus} and the users who answered them")
    figure.savefig(OUT / "network_blooms_example.png", dpi=200)
    plt.close(figure)

if __name__ == "__main__":
    main()
