import csv
from pathlib import Path

import networkx as nx

from build_network import CSV_PATH, build_network


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "outputs"
ROLE_LIMIT = 10


def top_users(degrees):
    ranked = sorted(degrees, key=lambda pair: (-pair[1], pair[0]))
    return set([user for user, degree in ranked if degree > 0][:ROLE_LIMIT])


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def calculate_user_metrics(graph):
    in_centrality = nx.in_degree_centrality(graph)
    out_centrality = nx.out_degree_centrality(graph)
    if graph.number_of_edges():
        hubs, authorities = nx.hits(graph, max_iter=10_000, tol=1e-12)
    else:
        hubs = authorities = dict.fromkeys(graph, 0.0)

    top_askers = top_users(graph.in_degree())
    top_answerers = top_users(graph.out_degree())
    rows = []
    for user in sorted(graph):
        counts = graph.nodes[user]
        rows.append({
            "user_id": user,
            "top_10_asker": int(user in top_askers),
            "top_10_answerer": int(user in top_answerers),
            "questions_asked": counts["questions_asked"],
            "answers_written": counts["answers_written"],
            "total_activity": counts["questions_asked"] + counts["answers_written"],
            "in_degree": graph.in_degree(user),
            "out_degree": graph.out_degree(user),
            "in_degree_centrality": in_centrality[user],
            "out_degree_centrality": out_centrality[user],
            "hub_score": hubs[user],
            "authority_score": authorities[user],
            "incoming_question_interactions": graph.in_degree(user, weight="weight"),
            "outgoing_question_interactions": graph.out_degree(user, weight="weight"),
        })
    return rows


def calculate_dataset_summary(csv_path):
    with csv_path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    questions = {row["question_id"] for row in rows}
    answers = {row["answer_id"] for row in rows if row["answer_id"]}
    answered = {row["question_id"] for row in rows if row["answer_id"]}
    counts = {"Questions": len(questions), "Answers": len(answers),
              "Questions with saved answers": len(answered),
              "Questions without saved answers": len(questions - answered),
              "Joined CSV rows": len(rows)}
    return [{"Dataset item": key, "Count": value} for key, value in counts.items()]


def calculate_network_metrics(graph):
    users = graph.number_of_nodes()
    edges = graph.number_of_edges()
    weights = [weight for _, _, weight in graph.edges(data="weight")]
    components = list(nx.weakly_connected_components(graph))
    largest = max((len(component) for component in components), default=0)
    active_answerers = sorted(
        (graph.out_degree(user, weight="weight") for user in graph), reverse=True
    )
    interactions = sum(weights)
    statistics = {
        "users": users,
        "directed_edges": edges,
        "distinct_answerer_asker_question_interactions": interactions,
        "density": nx.density(graph),
        "isolated_users": len(list(nx.isolates(graph))),
        "users_with_incoming_edges": sum(graph.in_degree(user) > 0 for user in graph),
        "users_with_outgoing_edges": sum(graph.out_degree(user) > 0 for user in graph),
        "users_with_both_incoming_and_outgoing_edges": sum(
            graph.in_degree(user) > 0 and graph.out_degree(user) > 0 for user in graph
        ),
        "mean_in_degree": edges / users if users else 0,
        "mean_out_degree": edges / users if users else 0,
        "weakly_connected_components": len(components),
        "largest_weakly_connected_component_users": largest,
        "largest_component_fraction": largest / users if users else 0,
        "reciprocity": nx.reciprocity(graph) if edges else 0,
        "pairs_with_multiple_questions": sum(weight > 1 for weight in weights),
        "fraction_of_pairs_with_multiple_questions": (
            sum(weight > 1 for weight in weights) / edges if edges else 0
        ),
        "mean_questions_per_directed_pair": interactions / edges if edges else 0,
        "maximum_questions_per_directed_pair": max(weights, default=0),
        "top_10_answerers_share_of_question_interactions": (
            sum(active_answerers[:ROLE_LIMIT]) / interactions if interactions else 0
        ),
        "answer_rows_missing_user_ids": graph.graph["missing_user_rows"],
        "self_answer_rows_excluded": graph.graph["self_answer_rows"],
    }
    return [{"metric": name, "value": value} for name, value in statistics.items()]


def main():
    try:
        graph = build_network(CSV_PATH)
    except FileNotFoundError:
        raise SystemExit("Run python src/convert_to_csv.py first.") from None
    if not graph:
        raise SystemExit("The CSV contains no users.")
    try:
        users = calculate_user_metrics(graph)
    except nx.PowerIterationFailedConvergence:
        raise SystemExit("HITS did not converge. No metrics files were written.") from None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(OUTPUT_DIR / "user_metrics.csv", users)
    selected = [row for row in users if row["top_10_asker"] or row["top_10_answerer"]]
    if selected:
        write_csv(OUTPUT_DIR / "top_degree_metrics.csv", selected)
    write_csv(OUTPUT_DIR / "network_metrics.csv", calculate_network_metrics(graph))
    write_csv(OUTPUT_DIR / "dataset_summary.csv", calculate_dataset_summary(CSV_PATH))
    print(f"Saved metrics to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
