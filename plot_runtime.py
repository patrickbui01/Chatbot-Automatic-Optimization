import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

TIMING = Path(__file__).parent / "output" / "timing" / "runs.csv"

# (label, run name in runs.csv, color)
RUNS = [
    ("Baseline", None, "#9aa0a6"),
    ("Light", "26-12-09_08-18", "#4c8bf5"),
    ("Medium", "26-12-09_07-49", "#1a4aa3"),
    ("Heavy", "26-12-09_07-07", "#8e44ad"),
]
BASELINE_RUN = "26-12-09_08-18"


def load_timing() -> dict[str, dict]:
    with open(TIMING, encoding="utf-8", newline="") as f:
        return {row["run"]: row for row in csv.DictReader(f)}


def runtime_split_s(run: str | None, timing: dict[str, dict]) -> tuple[float, float]:
    """(optimization, eval) in seconds. Baseline: only the eval."""
    if run is None:
        return 0.0, float(timing[BASELINE_RUN]["baseline_s"])
    return float(timing[run]["optimization_s"]), float(timing[run]["test_s"])


def fmt_time(seconds: float) -> str:
    m, s = divmod(round(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d} h" if h else f"{m}:{s:02d} min"


timing = load_timing()
labels = [r[0] for r in RUNS]
colors = [r[2] for r in RUNS]
splits = [runtime_split_s(r[1], timing) for r in RUNS]
opt_times = [o for o, _ in splits]
eval_times = [e for _, e in splits]
times = [o + e for o, e in splits]

fig, ax = plt.subplots(figsize=(7, 6.2))

ax.bar(labels, [t / 60 for t in opt_times], color=colors)
ax.bar(labels, [t / 60 for t in eval_times], bottom=[t / 60 for t in opt_times],
       color=colors, hatch="///", edgecolor="white", linewidth=0)
for i, (o, e, t) in enumerate(zip(opt_times, eval_times, times)):
    if o:
        ax.text(i, o / 60 / 2, f"Optimierung\n{fmt_time(o)}", ha="center", va="center",
                color="white", fontsize=8.5)
    label = f"{fmt_time(t)}\n(Eval {fmt_time(e)})" if o else f"Eval\n{fmt_time(e)}"
    ax.text(i, t / 60, label, ha="center", va="bottom", fontsize=9)
ax.set_ylabel("Laufzeit (Minuten)")
ax.set_title("Laufzeit")
ax.set_ylim(0, max(times) / 60 * 1.15)
ax.legend(handles=[Patch(facecolor="#555555", label="Optimierung"),
                   Patch(facecolor="#555555", hatch="///", edgecolor="white", label="Eval")],
          loc="upper left", frameon=False)
ax.spines[["top", "right"]].set_visible(False)

plt.tight_layout()
out = Path(__file__).parent / "runtime.png"
plt.savefig(out, dpi=150)
print("->", out)
plt.show()
