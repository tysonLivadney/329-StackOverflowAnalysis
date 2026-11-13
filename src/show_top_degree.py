"""Plot the ten highest-degree users in each role."""

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Patch

from build_network import CSV_PATH, build_network


ROLE_LIMIT = 10
ASKER_COLOR = "#e9aa59"
ANSWERER_COLOR = "#72aed3"
BOTH_COLOR = "#ac92ce"


def top_users(degrees):
    ranked = sorted(degrees, key=lambda pair: (-pair[1], pair[0]))
    return [user for user, degree in ranked if degree > 0][:ROLE_LIMIT]


def main():
    graph = build_network(CSV_PATH)
    askers = top_users(graph.in_degree())
    answerers = top_users(graph.out_degree())
    users = list(dict.fromkeys(askers + answerers))
    if not users:
        raise SystemExit("The network has no interactions to display.")

    visible = graph.subgraph(users)
    edges = list(visible.edges())
    positions = nx.circular_layout(users)
    colors = []
    for user in users:
        if user in askers and user in answerers:
            colors.append(BOTH_COLOR)
        elif user in askers:
            colors.append(ASKER_COLOR)
        else:
            colors.append(ANSWERER_COLOR)

    _, ax = plt.subplots(figsize=(12, 8), layout="constrained")
    nx.draw_networkx(
        visible,
        positions,
        nodelist=users,
        edgelist=edges,
        node_color=colors,
        node_size=[
            200 + 25 * (graph.nodes[user]["questions_asked"] + graph.nodes[user]["answers_written"])
            for user in users
        ],
        width=[visible.edges[edge]["weight"] for edge in edges],
        arrowsize=15,
        font_size=8,
        connectionstyle="arc3,rad=0.12",
        ax=ax,
    )
    ax.legend(handles=[
        Patch(color=ASKER_COLOR, label="Top askers by in-degree"),
        Patch(color=ANSWERER_COLOR, label="Top answerers by out-degree"),
        Patch(color=BOTH_COLOR, label="Ranked in both groups"),
    ], loc="upper right")
    ax.set_title(f"Top users by degree | {len(users)} users, {len(edges)} arrows")
    if not edges:
        ax.text(0.5, 0.5, "No direct interactions among these users.",
                transform=ax.transAxes, ha="center", va="center")
    ax.margins(0.2)
    ax.set_axis_off()
    plt.show()


if __name__ == "__main__":
    main()
