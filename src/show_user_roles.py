"""Save user-role shares and activity histograms from the network."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from build_network import CSV_PATH, build_network


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "presentation_outputs"
COLORS = {
    "Askers only": "#e9aa59",
    "Answerers only": "#72aed3",
    "Both": "#ac92ce",
    "No included edges": "#cccccc",
}


def group_activity(graph):
    groups = {role: [] for role in COLORS}
    for user, counts in graph.nodes(data=True):
        asks = graph.in_degree(user) > 0
        answers = graph.out_degree(user) > 0
        if asks and answers:
            role = "Both"
        elif asks:
            role = "Askers only"
        elif answers:
            role = "Answerers only"
        else:
            role = "No included edges"
        activity = counts["questions_asked"] + counts["answers_written"]
        groups[role].append(activity)
    return groups


def save_role_chart(groups):
    total = sum(len(values) for values in groups.values())
    counts = [len(values) for values in groups.values()]
    figure, ax = plt.subplots(figsize=(12, 6.75), layout="constrained")
    bars = ax.barh(list(groups), counts, color=list(COLORS.values()), height=0.6)
    ax.invert_yaxis()
    ax.bar_label(
        bars,
        labels=[f"{count:,} ({count / total:.1%})" for count in counts],
        padding=10, fontsize=16,
    )
    ax.set_xlim(0, max(counts) * 1.35)
    ax.set_xlabel("Users")
    ax.set_title(f"Askers and answerers\n{total:,} users in the network", fontsize=23)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    figure.supxlabel(
        "Roles use included graph edges. Missing-ID interactions and self-answers are excluded.",
        fontsize=10,
    )
    figure.savefig(OUTPUT_DIR / "13_user_roles.png", dpi=180)
    plt.close(figure)


def save_activity_histograms(groups):
    maximum = max(value for values in groups.values() for value in values)
    # Each integer activity count gets one bin. All panels use the same bins.
    bins = np.arange(0.5, maximum + 1.5, 1)
    figure, axes = plt.subplots(2, 2, figsize=(13, 9), layout="constrained", sharex=True)
    for ax, (role, values) in zip(axes.flat, groups.items()):
        ax.hist(values, bins=bins, color=COLORS[role], edgecolor="white")
        ax.set_title(f"{role} ({len(values):,} users)")
        ax.set_xlabel("Questions asked + answers written")
        ax.set_ylabel("Users")
        ax.set_xlim(0.5, maximum + 0.5)
        ax.yaxis.get_major_locator().set_params(integer=True)
        if values:
            ax.text(
                0.97, 0.95,
                f"Median: {np.median(values):g}\nMean: {np.mean(values):.2f}",
                transform=ax.transAxes, ha="right", va="top",
            )
    figure.suptitle("Activity by user role", fontsize=22)
    figure.supxlabel(
        "Roles use included edges; activity counts all posts by identified users in the saved sample.\n"
        "Panels share activity bins; vertical scales differ.",
        fontsize=10,
    )
    figure.savefig(OUTPUT_DIR / "14_activity_by_role.png", dpi=180)
    plt.close(figure)


def main():
    graph = build_network(CSV_PATH)
    if not graph:
        raise SystemExit("No users to plot.")
    groups = group_activity(graph)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 13})
    save_role_chart(groups)
    save_activity_histograms(groups)
    print(f"Saved 13_user_roles.png and 14_activity_by_role.png in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
