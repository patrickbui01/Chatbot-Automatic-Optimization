import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).parent / "output"
EVAL = ROOT / "evaluator"
TIMING = ROOT / "timing" / "runs.csv"
TOKENS = ROOT / "tokens" / "tokens.csv"

# (label, score file, run name in runs.csv, color)
RUNS = [
    ("Baseline", EVAL / "baseline" / "26-12-09_08-18.json", None, "#9aa0a6"),
    ("Light", EVAL / "test" / "26-12-09_08-18.json", "26-12-09_08-18", "#4c8bf5"),
    ("Medium", EVAL / "test" / "26-12-09_07-49.json", "26-12-09_07-49", "#1a4aa3"),
    ("Heavy", EVAL / "test" / "26-12-09_07-07.json", "26-12-09_07-07", "#8e44ad"),
]
BASELINE_RUN = "26-12-09_08-18"


def avg_score(path: Path) -> float:
    with open(path, encoding="utf-8") as f:
        cases = json.load(f)
    return 100 * sum(c["rag_metric"] for c in cases) / len(cases)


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
colors = [r[3] for r in RUNS]
scores = [avg_score(r[1]) for r in RUNS]
splits = [runtime_split_s(r[2], timing) for r in RUNS]
opt_times = [o for o, _ in splits]
eval_times = [e for _, e in splits]
times = [o + e for o, e in splits]

def runtime_tokens(run: str | None, tokens: dict[str, dict]) -> tuple[int, int, int]:
    """(requests, input, output) of optimization + eval, without warm-up. Baseline: only the eval."""
    if run is None:
        row, phases = tokens[BASELINE_RUN], ["baseline"]
    else:
        row, phases = tokens[run], ["optimization", "test"]
    return tuple(sum(int(row[f"{p}_{k}"]) for p in phases) for k in ("requests", "in", "out"))


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


with open(TOKENS, encoding="utf-8", newline="") as f:
    token_rows = {row["run"]: row for row in csv.DictReader(f)}
token_sums = [runtime_tokens(r[2], token_rows) for r in RUNS]

fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(17, 6.2), gridspec_kw={"width_ratios": [1, 1, 1.15]})

bars = ax1.bar(labels, scores, color=colors)
ax1.bar_label(bars, labels=[f"{s:.2f}" for s in scores], padding=3)
ax1.set_ylabel("Durchschnittlicher Score")
ax1.set_title("Durchschnittlicher Score pro Run")
ax1.set_ylim(0, 100)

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

ax3.axis("off")
ax3.set_title("Tokens")
cells = [[fmt_int(req), fmt_int(i), fmt_int(o), fmt_int(i + o)] for req, i, o in token_sums]
table = ax3.table(cellText=cells, rowLabels=labels,
                  colLabels=["Anfragen", "Input", "Output", "Gesamt"],
                  cellLoc="right", loc="center")
table.auto_set_font_size(False)
table.set_fontsize(10)
table.scale(1, 2.6)
for (row, col), cell in table.get_celld().items():
    cell.set_edgecolor("#dddddd")
    if row == 0:
        cell.set_text_props(fontweight="bold")
        cell.set_facecolor("#f3f3f3")
    elif col == -1:  # row label cell gets the color of the run
        cell.set_facecolor(colors[row - 1])
        cell.set_text_props(color="white", fontweight="bold")

for ax in (ax1, ax2):
    ax.spines[["top", "right"]].set_visible(False)

# What was used: taken from the timing file (all runs share the same settings) plus the local machine
info = timing[BASELINE_RUN]
n_cases = len(json.load(open(RUNS[0][1], encoding="utf-8")))
setup_lines = [
    ("Setup", f"Chatbot-Modell {info['model']} (Ollama, lokal)  |  Embedder {info['embedder']}  |  "
              f"Optimierer DSPy MIPROv2  |  Temperatur 0, Seed 42"),
    ("Daten", f"Datensatz {info['dataset']}  |  Score = Ø rag_metric auf {n_cases} Testfällen"),
    ("Hardware", "AMD Ryzen 5 7500F (6 Kerne)  |  AMD Radeon RX 7700 XT (12 GB VRAM)  |  32 GB RAM"),
]
plt.tight_layout(rect=(0, 0.14, 1, 1))
for i, (title, text) in enumerate(setup_lines):
    y = 0.095 - i * 0.035
    fig.text(0.04, y, f"{title}:", fontsize=10, fontweight="bold", va="center")
    fig.text(0.125, y, text, fontsize=10, va="center")
out = Path(__file__).parent / "avg_scores.png"
plt.savefig(out, dpi=150)
print({l: (round(s, 2), fmt_time(t)) for l, s, t in zip(labels, scores, times)}, "->", out)
plt.show()
