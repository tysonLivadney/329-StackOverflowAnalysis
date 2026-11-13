"""Show a frequency-filtered view of the Stack Overflow network."""

import matplotlib.pyplot as plt
import networkx as nx

from build_network import CSV_PATH, build_network


USER_LIMIT = 20


def activity(graph, user):
    counts = graph.nodes[user]
    return counts["questions_asked"] + counts["answers_written"]


def select_users(graph):
    # Grow from the most active connected user so the preview shows interactions.
    ranked = sorted(graph, key=lambda user: (-activity(graph, user), user))
    connected = [user for user in ranked if graph.degree(user)]
    if not connected:
        return ranked[:USER_LIMIT]

    selected = []
    neighbors = set()
    remaining = set(connected)

    while remaining and len(selected) < USER_LIMIT:
        candidates = neighbors or remaining
        user = next(user for user in connected if user in candidates)
        selected.append(user)
        remaining.remove(user)
        neighbors.discard(user)
        neighbors.update(remaining.intersection(graph.predecessors(user)))
        neighbors.update(remaining.intersection(graph.successors(user)))

    return selected


def main():
    graph = build_network(CSV_PATH)
    users = select_users(graph)
    visible = graph.subgraph(users)
    edges = list(visible.edges)
    positions = nx.spring_layout(visible, seed=42)

    plt.figure(figsize=(12, 8))
    nx.draw_networkx(
        visible,
        positions,
        nodelist=users,
        edgelist=edges,
        node_size=[200 + 25 * activity(graph, user) for user in users],
        width=[visible.edges[edge]["weight"] for edge in edges],
        arrowsize=14,
        font_size=8,
        connectionstyle="arc3,rad=0.12",
    )
    plt.title(f"Stack Overflow Python network ({len(users)} active users)")
    plt.axis("off")
    plt.show()


if __name__ == "__main__":
    main()
