import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle

ROOT = Path(__file__).parent / "output"
TOKENS = ROOT / "tokens" / "tokens.csv"
TOKEN_DETAILS = ROOT / "tokens" / "token_details.csv"

# (label, run name in tokens.csv, color)
RUNS = [
    ("Baseline", None, "#9aa0a6"),
    ("Light", "26-12-09_08-18", "#4c8bf5"),
    ("Medium", "26-12-09_07-49", "#1a4aa3"),
    ("Heavy", "26-12-09_07-07", "#8e44ad"),
]
BASELINE_RUN = "26-12-09_08-18"
PIE_RUN = "Heavy"

# Slices of the pie chart, grouped by what is done: (group, [(label, phase, step, used_by), ...]) as in
# token_details.csv. The warm-up is left out, like in the table.
ANSWER = "Chatbot schreibt die Antworten"
GRADE = "Judge bewertet die Antworten"
PIE_GROUPS = [
    ("Optimierung: Trials (Kombinationen testen)", [
        (ANSWER, "optimization", "trials", "chatbot"),
        (GRADE, "optimization", "trials", "judge"),
    ]),
    ("Optimierung: Few-Shot-Beispiele sammeln", [
        (ANSWER, "optimization", "examples", "chatbot"),
        (GRADE, "optimization", "examples", "judge"),
    ]),
    ("Optimierung: Instruktionen schreiben", [
        ("Optimizer formuliert neue Anweisungen", "optimization", "instructions", "optimizer"),
    ]),
    ("Eval (Test)", [
        (ANSWER, "test", "", "chatbot"),
        (GRADE, "test", "", "judge"),
    ]),
]


def runtime_tokens(run: str | None, tokens: dict[str, dict]) -> tuple[int, int, int]:
    """(requests, input, output) of optimization + eval, without warm-up. Baseline: only the eval."""
    if run is None:
        row, phases = tokens[BASELINE_RUN], ["baseline"]
    else:
        row, phases = tokens[run], ["optimization", "test"]
    return tuple(sum(int(row[f"{p}_{k}"]) for p in phases) for k in ("requests", "in", "out"))


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def load_details(run: str) -> dict[tuple[str, str, str], int]:
    """Input + output tokens of every (phase, step, used_by) of one run."""
    details = {}
    with open(TOKEN_DETAILS, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["run"] == run:
                details[(r["phase"], r["step"], r["used_by"])] = int(r["input"]) + int(r["output"])
    return details


def shade(color: str, factor: float) -> tuple:
    """Mixes the color with white (factor > 0) or black (factor < 0)."""
    target = 1.0 if factor > 0 else 0.0
    return tuple(c + (target - c) * abs(factor) for c in to_rgb(color))


def is_dark(color: tuple) -> bool:
    r, g, b = color
    return 0.299 * r + 0.587 * g + 0.114 * b < 0.6


with open(TOKENS, encoding="utf-8", newline="") as f:
    token_rows = {row["run"]: row for row in csv.DictReader(f)}
labels = [r[0] for r in RUNS]
colors = [r[2] for r in RUNS]
token_sums = [runtime_tokens(r[1], token_rows) for r in RUNS]

pie_run = next(r[1] for r in RUNS if r[0] == PIE_RUN)
pie_color = next(r[2] for r in RUNS if r[0] == PIE_RUN)
details = load_details(pie_run)
parts = [(label, details[(phase, step, used_by)])
         for _, group in PIE_GROUPS for label, phase, step, used_by in group]
total = sum(t for _, t in parts)
# The pie must show the same total as the table
table_total = sum(token_sums[labels.index(PIE_RUN)][1:])
assert total == table_total, f"Pie ({total}) and table ({table_total}) differ"

fig, (ax_table, ax_pie) = plt.subplots(1, 2, figsize=(14, 10.5), gridspec_kw={"width_ratios": [1.15, 1]})

# Table, taken over unchanged
ax_table.axis("off")
ax_table.set_title("Tokens")
cells = [[fmt_int(req), fmt_int(i), fmt_int(o), fmt_int(i + o)] for req, i, o in token_sums]
table = ax_table.table(cellText=cells, rowLabels=labels,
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

# Pie chart of one run: a ramp from dark to light in the color of the run
ramp = [-0.35, -0.1, 0.15, 0.35, 0.5, 0.65, 0.8]
fills = [shade(pie_color, f) for f in ramp[:len(parts)]]
wedges, _, autotexts = ax_pie.pie(
    [t for _, t in parts], colors=fills, startangle=90, counterclock=False,
    wedgeprops={"edgecolor": "white", "linewidth": 1.5, "width": 0.55},
    autopct=lambda p: f"{p:.0f} %" if p >= 5 else "", pctdistance=0.725,
    textprops={"fontsize": 11, "fontweight": "bold"})
for wedge, text, fill, group in zip(wedges, autotexts, fills,
                                    [g for g, items in PIE_GROUPS for _ in items]):
    text.set_color("white" if is_dark(fill) else "#333333")
    if group.startswith("Eval"):
        wedge.set_hatch("///")
ax_pie.set_title(f"{PIE_RUN} Run: Wofür werden die Tokens gebraucht?")
ax_pie.text(0, 0, f"Gesamt\n{fmt_int(total)}", ha="center", va="center", fontsize=11, fontweight="bold")

# Legend in groups, drawn by hand below the charts (figure coordinates): a bold line per group with its sum,
# its slices below it with a small color box
LEFT = 0.54
ROW_HEIGHT = 0.029
y = 0.375
index = 0
for group, items in PIE_GROUPS:
    group_tokens = sum(t for _, t in parts[index:index + len(items)])
    fig.text(LEFT, y, f"{group}:  {fmt_int(group_tokens)}  ({100 * group_tokens / total:.1f} %)",
             ha="left", va="center", fontsize=10, fontweight="bold")
    y -= ROW_HEIGHT
    for _ in items:
        label, tokens = parts[index]
        is_eval = group.startswith("Eval")
        fig.add_artist(Rectangle((LEFT + 0.012, y - 0.007), 0.022, 0.014, transform=fig.transFigure,
                                 facecolor=fills[index], edgecolor="white" if is_eval else "none",
                                 hatch="///" if is_eval else None))
        fig.text(LEFT + 0.045, y, f"{label}:  {fmt_int(tokens)}  ({100 * tokens / total:.1f} %)",
                 ha="left", va="center", fontsize=10)
        y -= ROW_HEIGHT
        index += 1
    y -= 0.008

plt.tight_layout(rect=(0, 0.4, 1, 1))
fig.text(0.5, 0.012, "Chatbot = das Modell, das die Fragen der Nutzer beantwortet (wird optimiert).\n"
                     "Judge = dasselbe Modell als Bewerter: Es prüft die Antworten und liefert den Score.",
         ha="center", va="bottom", fontsize=10, color="#555555")
out = Path(__file__).parent / "tokens.png"
plt.savefig(out, dpi=150)
print("->", out)
plt.show()
