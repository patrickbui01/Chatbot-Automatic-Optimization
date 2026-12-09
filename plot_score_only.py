import json
from pathlib import Path

import matplotlib.pyplot as plt

EVAL = Path(__file__).parent / "output" / "evaluator"

# (label, score file, color)
RUNS = [
    ("Baseline", EVAL / "baseline" / "26-12-09_08-18.json", "#9aa0a6"),
    ("Light", EVAL / "test" / "26-12-09_08-18.json", "#4c8bf5"),
    ("Medium", EVAL / "test" / "26-12-09_07-49.json", "#1a4aa3"),
    ("Heavy", EVAL / "test" / "26-12-09_07-07.json", "#8e44ad"),
]


def load_cases(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


labels = [r[0] for r in RUNS]
colors = [r[2] for r in RUNS]
cases = [load_cases(r[1]) for r in RUNS]

# All runs must have evaluated the same questions in the same order
ids = [c["id"] for c in cases[0]]
for run_cases in cases:
    assert [c["id"] for c in run_cases] == ids, "The runs do not have the same questions"

scores = [100 * sum(c["rag_metric"] for c in run_cases) / len(run_cases) for run_cases in cases]
question_scores = [[100 * c["rag_metric"] for c in run_cases] for run_cases in cases]
x_labels = [f"F-{i:02d}\n({q_id})" for i, q_id in enumerate(ids, start=1)]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw={"width_ratios": [1, 1.8]})

bars = ax1.bar(labels, scores, color=colors)
ax1.bar_label(bars, labels=[f"{s:.2f}" for s in scores], padding=3)
ax1.set_ylabel("Durchschnittlicher Score")
ax1.set_title("Durchschnittlicher Score pro Run")
ax1.set_ylim(0, 100)

# Only these runs are drawn in the line chart. Where both have the same score, the baseline marker
# is bigger and drawn first, so that the heavy marker stays visible on top of it.
LINE_RUNS = ["Baseline", "Heavy"]
for i, (label, color, values) in enumerate(zip(labels, colors, question_scores)):
    if label not in LINE_RUNS:
        continue
    n = LINE_RUNS.index(label)
    ax2.plot(range(len(ids)), values, marker="o", markersize=11 - 3 * n, linewidth=2.4 - 0.4 * n,
             color=color, label=label, zorder=2 + n)
ax2.set_xticks(range(len(ids)), x_labels)
ax2.set_ylabel("Score der Frage")
ax2.set_title("Score pro Frage")
ax2.set_ylim(-5, 105)
ax2.legend(loc="lower right", frameon=False, ncol=2)
# Much flatter than the bar chart: the height is only a third of the width, titles of both charts line up
ax2.set_box_aspect(0.33)
ax2.set_anchor("N")

for ax in (ax1, ax2):
    ax.spines[["top", "right"]].set_visible(False)

plt.tight_layout()
out = Path(__file__).parent / "avg_score_only.png"
plt.savefig(out, dpi=150)
print(dict(zip(labels, [round(s, 2) for s in scores])), "->", out)
plt.show()
