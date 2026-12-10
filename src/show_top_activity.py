"""Show users ranked by questions asked plus answers written."""

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Patch

from build_network import CSV_PATH, build_network
from show_top_degree import ASKER_COLOR, ANSWERER_COLOR, BOTH_COLOR


USER_LIMIT = 50


def activity(graph, user):
    counts = graph.nodes[user]
    return counts["questions_asked"] + counts["answers_written"]


def main():
    graph = build_network(CSV_PATH)
    users = sorted(graph, key=lambda user: (-activity(graph, user), user))[:USER_LIMIT]
    if not users:
        raise SystemExit("No users to display.")

    colors = []
    both_count = 0
    print(f"{'User ID':<14} {'Questions':>10} {'Answers':>8} {'Total':>7}  Role")
    for user in users:
        counts = graph.nodes[user]
        # Use activity in the full CSV, even if the user's edges are not shown.
        if counts["questions_asked"] > 0 and counts["answers_written"] > 0:
            role = "Both"
            color = BOTH_COLOR
            both_count += 1
        elif counts["questions_asked"] > 0:
            role = "Asker"
            color = ASKER_COLOR
        else:
            role = "Answerer"
            color = ANSWERER_COLOR
        colors.append(color)
        print(f"{user:<14} {counts['questions_asked']:>10} {counts['answers_written']:>8} "
              f"{activity(graph, user):>7}  {role}")
    print(f"Both roles among the top {len(users)}: {both_count}")

    visible = graph.subgraph(users)
    edges = list(visible.edges())
    _, ax = plt.subplots(figsize=(12, 8), layout="constrained")
    nx.draw_networkx(
        visible,
        nx.circular_layout(users),
        ax=ax,
        nodelist=users,
        edgelist=edges,
        node_color=colors,
        node_size=[200 + 25 * activity(graph, user) for user in users],
        width=[visible.edges[edge]["weight"] for edge in edges],
        arrowsize=15,
        font_size=8,
        connectionstyle="arc3,rad=0.12",
    )
    ax.legend(handles=[
        Patch(color=ASKER_COLOR, label="Asker"),
        Patch(color=ANSWERER_COLOR, label="Answerer"),
        Patch(color=BOTH_COLOR, label="Both"),
    ])
    ax.set_title(f"Top {len(users)} users by activity")
    if not edges:
        ax.text(0.5, 0.5, "No direct interactions among these users.",
                transform=ax.transAxes, ha="center")
    ax.margins(0.2)
    ax.set_axis_off()
    plt.figtext(
        0.5, 0.02, "Activity = questions asked + answers written in the sample",
        ha="center",
    )
    plt.show()


if __name__ == "__main__":
    main()
