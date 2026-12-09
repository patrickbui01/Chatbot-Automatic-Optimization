import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).parent / "output"
TIMING = ROOT / "timing" / "runs.csv"

# (label, run name in runs.csv, color)
RUNS = [
    ("Baseline", None, "#9aa0a6"),
    ("Light", "26-12-09_08-18", "#4c8bf5"),
    ("Medium", "26-12-09_07-49", "#1a4aa3"),
    ("Heavy", "26-12-09_07-07", "#8e44ad"),
]
BASELINE_RUN = "26-12-09_08-18"
PIE_RUNS = ["Light", "Heavy"]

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

fig, (ax2, *pie_axes) = plt.subplots(1, 1 + len(PIE_RUNS), figsize=(17, 6.6),
                                     gridspec_kw={"width_ratios": [1.1] + [1] * len(PIE_RUNS)})

# Runtime chart, taken over unchanged
ax2.bar(labels, [t / 60 for t in opt_times], color=colors)
ax2.bar(labels, [t / 60 for t in eval_times], bottom=[t / 60 for t in opt_times],
        color=colors, hatch="///", edgecolor="white", linewidth=0)
for i, (o, e, t) in enumerate(zip(opt_times, eval_times, times)):
    if o:
        ax2.text(i, o / 60 / 2, f"Optimierung\n{fmt_time(o)}", ha="center", va="center",
                 color="white", fontsize=8.5)
    label = f"{fmt_time(t)}\n(Eval {fmt_time(e)})" if o else f"Eval\n{fmt_time(e)}"
    ax2.text(i, t / 60, label, ha="center", va="bottom", fontsize=9)
ax2.set_ylabel("Laufzeit (Minuten)")
ax2.set_title("Laufzeit")
ax2.set_ylim(0, max(times) / 60 * 1.15)
ax2.legend(handles=[Patch(facecolor="#555555", label="Optimierung"),
                    Patch(facecolor="#555555", hatch="///", edgecolor="white", label="Eval")],
           loc="upper left", frameon=False)
ax2.spines[["top", "right"]].set_visible(False)

# One pie chart per run: what takes how long
for ax, name in zip(pie_axes, PIE_RUNS):
    run = next(r[1] for r in RUNS if r[0] == name)
    color = next(r[2] for r in RUNS if r[0] == name)
    optimization_s, eval_s = runtime_split_s(run, timing)
    parts = [("Optimierung", optimization_s), ("Eval (Test)", eval_s)]
    # Optimization in the run color, the eval hatched like in the bar chart
    fills = [color, color]
    total = sum(s for _, s in parts)

    wedges, _, autotexts = ax.pie(
        [s for _, s in parts], colors=fills, startangle=90, counterclock=False,
        wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        autopct=lambda p: f"{p:.0f} %" if p >= 4 else "", pctdistance=0.75,
        textprops={"color": "white", "fontsize": 11, "fontweight": "bold"})
    wedges[-1].set_hatch("///")
    autotexts[-1].set_text("")  # the eval is listed in the legend, the hatching makes the text hard to read
    ax.set_title(f"{name}: Was braucht wie lange?")
    ax.legend(wedges, [f"{label}:  {fmt_time(s)}  ({100 * s / total:.1f} %)" for label, s in parts],
              loc="upper center", bbox_to_anchor=(0.5, 0.02), frameon=False, fontsize=10)
    ax.text(0, 0, f"Gesamt\n{fmt_time(total)}", ha="center", va="center", fontsize=11, fontweight="bold")
    # A ring instead of a full pie, so that the total fits in the middle
    for w in wedges:
        w.set_width(0.55)

plt.tight_layout(rect=(0, 0.03, 1, 1))
out = Path(__file__).parent / "runtime_pies.png"
plt.savefig(out, dpi=150)
print("->", out)
plt.show()
