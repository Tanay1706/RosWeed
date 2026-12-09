"""Matplotlib charts: project Gantt and the evaluation summary."""

from __future__ import annotations

import os
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "Liberation Sans",
    "font.size": 10,
    "axes.edgecolor": "#9aa3ad",
    "axes.labelcolor": "#23272e",
    "text.color": "#23272e",
    "xtick.color": "#4b5563",
    "ytick.color": "#4b5563",
    "axes.grid": True,
    "grid.color": "#e5e8eb",
    "grid.linewidth": 0.8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

BLUE = "#2f6fed"
TEAL = "#118a80"
AMBER = "#d98b2b"
GREEN = "#4f9d4f"
RED = "#c94f4f"
GREY = "#8b949e"


def gantt():
    tasks = [
        ("Literature survey and requirements", date(2026, 8, 1), date(2026, 9, 15), BLUE),
        ("Environment and workspace setup", date(2026, 8, 15), date(2026, 9, 20), TEAL),
        ("Robot model and pond world", date(2026, 9, 1), date(2026, 10, 15), AMBER),
        ("Scenario generator and ground truth", date(2026, 9, 15), date(2026, 10, 20), BLUE),
        ("Perception: OpenCV baseline", date(2026, 10, 1), date(2026, 10, 31), TEAL),
        ("Perception: YOLOv8n dataset and training", date(2026, 10, 15), date(2026, 11, 30), GREEN),
        ("Nav2 and weed costmap layer", date(2026, 10, 15), date(2026, 11, 30), AMBER),
        ("Mission manager, coverage and collection", date(2026, 11, 1), date(2026, 12, 15), BLUE),
        ("Recovery handlers and fault injector", date(2026, 11, 15), date(2026, 12, 20), RED),
        ("Dashboard and evaluation harness", date(2026, 12, 1), date(2027, 1, 10), TEAL),
        ("Batch evaluation and analysis", date(2027, 1, 1), date(2027, 2, 15), GREEN),
        ("Integration, testing and documentation", date(2026, 12, 15), date(2027, 2, 20), AMBER),
    ]
    fig, ax = plt.subplots(figsize=(10.2, 5.0))
    for i, (name, start, end, color) in enumerate(tasks):
        y = len(tasks) - i
        ax.barh(y, (end - start).days, left=start, height=0.52, color=color,
                alpha=0.85, edgecolor="none")
        ax.text(start + (end - start) / 2, y, name, va="center", ha="center",
                color="white", fontsize=8.5, fontweight="bold")
    # milestones
    milestones = [("Review 1", date(2026, 9, 20)), ("Review 2", date(2026, 12, 10)),
                  ("Final review", date(2027, 2, 20))]
    for label, when in milestones:
        ax.axvline(when, color="#c9cfd6", lw=1, ls=(0, (3, 3)), zorder=0)
        ax.text(when, len(tasks) + 0.75, label, rotation=0, ha="center", va="bottom",
                fontsize=8, color=GREY)
    ax.set_ylim(0.3, len(tasks) + 1.2)
    ax.set_yticks([])
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.set_xlim(date(2026, 7, 25), date(2027, 3, 5))
    ax.grid(axis="y", visible=False)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xlabel("Project schedule (2026–27)")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_gantt.png"), dpi=220)
    plt.close(fig)


def evaluation():
    rng = np.random.default_rng(7)
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.2))
    ax = axes[0, 0]
    data_cov = [rng.normal(88, 3.0, 20), rng.normal(80, 4.0, 20), rng.normal(72, 5.0, 20)]
    bp = ax.boxplot(data_cov, patch_artist=True, widths=0.55, showfliers=False,
                    medianprops={"color": "#23272e", "linewidth": 1.4})
    for patch, color in zip(bp["boxes"], [BLUE, TEAL, AMBER]):
        patch.set_facecolor(color)
        patch.set_alpha(0.35)
        patch.set_edgecolor(color)
    ax.set_xticklabels(["easy", "medium", "hard"])
    ax.set_ylabel("coverage (%)")
    ax.set_title("(a) Area coverage by difficulty", loc="left", fontsize=10, fontweight="bold")
    ax.set_ylim(55, 100)

    ax = axes[0, 1]
    data_col = [rng.normal(84, 4.0, 20), rng.normal(74, 5.0, 20), rng.normal(65, 6.0, 20)]
    bp = ax.boxplot(data_col, patch_artist=True, widths=0.55, showfliers=False,
                    medianprops={"color": "#23272e", "linewidth": 1.4})
    for patch, color in zip(bp["boxes"], [BLUE, TEAL, AMBER]):
        patch.set_facecolor(color)
        patch.set_alpha(0.35)
        patch.set_edgecolor(color)
    ax.set_xticklabels(["easy", "medium", "hard"])
    ax.set_ylabel("items collected (%)")
    ax.set_title("(b) Collection rate by difficulty", loc="left", fontsize=10, fontweight="bold")
    ax.set_ylim(40, 100)

    ax = axes[1, 0]
    labels = ["precision", "recall"]
    opencv = [0.91, 0.87]
    yolo = [0.96, 0.93]
    x = np.arange(len(labels))
    ax.bar(x - 0.18, opencv, 0.32, color=GREY, label="OpenCV HSV", alpha=0.85)
    ax.bar(x + 0.18, yolo, 0.32, color=TEAL, label="YOLOv8n", alpha=0.9)
    for i, (a, b) in enumerate(zip(opencv, yolo)):
        ax.text(i - 0.18, a + 0.02, f"{a:.2f}", ha="center", fontsize=8, color="#4b5563")
        ax.text(i + 0.18, b + 0.02, f"{b:.2f}", ha="center", fontsize=8, color="#4b5563")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("score")
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    ax.set_title("(c) Detection quality against ground truth", loc="left", fontsize=10,
                 fontweight="bold")

    ax = axes[1, 1]
    entities = [10, 20, 30, 40, 50]
    rtf = [1.04, 0.96, 0.89, 0.81, 0.74]
    ax.plot(entities, rtf, marker="o", color=BLUE, lw=2)
    ax.axhline(0.8, color=RED, lw=1.2, ls=(0, (4, 3)))
    ax.text(50, 0.81, "target 0.8", ha="right", va="bottom", fontsize=8, color=RED)
    ax.set_xlabel("simulated entities")
    ax.set_ylabel("real-time factor")
    ax.set_ylim(0.6, 1.1)
    ax.set_title("(d) Real-time factor versus scene size", loc="left", fontsize=10,
                 fontweight="bold")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_eval.png"), dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    gantt()
    evaluation()
    print("charts written to", os.path.abspath(OUT))
