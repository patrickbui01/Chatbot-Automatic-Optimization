import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle

TOKEN_DETAILS = Path(__file__).parent / "output" / "tokens" / "token_details.csv"

RUN = "26-12-09_07-07"  # the heavy run
RUN_LABEL = "Heavy"
RUN_COLOR = "#8e44ad"

# Slices of the pie chart, grouped by what is done: (group, [(label, phase, step, used_by), ...]) as in
# token_details.csv. The warm-up is left out.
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


details = load_details(RUN)
parts = [(label, details[(phase, step, used_by)])
         for _, group in PIE_GROUPS for label, phase, step, used_by in group]
part_groups = [group for group, items in PIE_GROUPS for _ in items]
total = sum(t for _, t in parts)

fig, ax = plt.subplots(figsize=(15, 6.8))
ax.set_position((0.02, 0.1, 0.46, 0.8))

# Pie chart: a ramp from dark to light in the color of the run
ramp = [-0.35, -0.1, 0.15, 0.35, 0.5, 0.65, 0.8]
fills = [shade(RUN_COLOR, f) for f in ramp[:len(parts)]]
wedges, _, autotexts = ax.pie(
    [t for _, t in parts], colors=fills, startangle=90, counterclock=False,
    wedgeprops={"edgecolor": "white", "linewidth": 1.5, "width": 0.55},
    autopct=lambda p: f"{p:.0f} %" if p >= 5 else "", pctdistance=0.725,
    textprops={"fontsize": 12, "fontweight": "bold"})
for wedge, text, fill, group in zip(wedges, autotexts, fills, part_groups):
    text.set_color("white" if is_dark(fill) else "#333333")
    if group.startswith("Eval"):
        wedge.set_hatch("///")
ax.set_title(f"{RUN_LABEL} Run: Wofür werden die Tokens gebraucht?")
ax.text(0, 0, f"Gesamt\n{fmt_int(total)}", ha="center", va="center", fontsize=12, fontweight="bold")

# Description on the right: a bold line per group with its sum, its slices below it with a color box
LEFT = 0.54
ROW_HEIGHT = 0.052
GROUP_GAP = 0.016
y = 0.8
index = 0
for group, items in PIE_GROUPS:
    is_eval = group.startswith("Eval")
    group_tokens = sum(t for _, t in parts[index:index + len(items)])
    fig.text(LEFT, y, f"{group}:  {fmt_int(group_tokens)}  ({100 * group_tokens / total:.1f} %)",
             ha="left", va="center", fontsize=11, fontweight="bold")
    y -= ROW_HEIGHT
    for _ in items:
        label, tokens = parts[index]
        fig.add_artist(Rectangle((LEFT + 0.012, y - 0.0125), 0.02, 0.025, transform=fig.transFigure,
                                 facecolor=fills[index], edgecolor="white" if is_eval else "none",
                                 hatch="///" if is_eval else None))
        fig.text(LEFT + 0.042, y, f"{label}:  {fmt_int(tokens)}  ({100 * tokens / total:.1f} %)",
                 ha="left", va="center", fontsize=11)
        y -= ROW_HEIGHT
        index += 1
    y -= GROUP_GAP

fig.text(0.5, 0.025, "Chatbot = das Modell, das die Fragen der Nutzer beantwortet (wird optimiert).  "
                     "Judge = dasselbe Modell als Bewerter: Es prüft die Antworten und liefert den Score.",
         ha="center", va="bottom", fontsize=10, color="#555555")

out = Path(__file__).parent / "tokens_pie.png"
plt.savefig(out, dpi=150)
print("->", out)
plt.show()
