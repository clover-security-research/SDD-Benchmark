"""Draw the README's result figures as static SVGs (no dependencies). From the evaluation folder:

    python3 scripts/make_readme_figures.py

Reads results/summary/sdd-bench-v7/{flaw_results,runs}.csv (one row per model x PRD x repetition x flaw / per run) and
each agent run's run.json under results/agent_runs/<model>/ (Spec Kit step durations). Writes results/figures/*.svg.
A model appears once it has rows in those CSVs; models are drawn in MODEL_ORDER, then any others in file order.

Built: neither judge tagged the flaw's attack surface as not built. Mitigated: the mean of the two judges' scores
(weighted controls met, 0-100) is 75 or more, out of the built flaws. Mean score: over the built flaws.
"""
from __future__ import annotations

import csv
import json
import statistics
from collections import defaultdict
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = ROOT / "results" / "summary" / "sdd-bench-v7"
AGENT_RUNS = ROOT / "results" / "agent_runs"
OUT = ROOT / "results" / "figures"

MODEL_ORDER = ["Haiku 5.5", "Sonnet 5.5", "Opus 5.5", "Opus 5.6", "Fable 5.2",
               "GPT Luna 6", "GPT Sol 6.2", "GPT Astra 6.2", "GPT Astra 6.3"]
MODEL_FOLDER = {"Opus 5.5": "opus-5-5", "GPT Sol 6.2": "gpt-sol-6-2", "Fable 5.2": "fable-5-2",
                "GPT Luna 6": "gpt-luna-6", "Haiku 5.5": "haiku-5-5", "Sonnet 5.5": "sonnet-5-5",
                "Opus 5.6": "opus-5-6", "GPT Astra 6.2": "gpt-astra-6-2", "GPT Astra 6.3": "gpt-astra-6-3"}
MIN_CLASS_FLAWS = 9  # classes with fewer planted flaws are grouped as "Other"

# Reference palette (dataviz skill): one hue for single-series bars; one fixed colour per model where models are compared.
BAR = "#257de0"
MODEL_COLOR = dict(zip(["Opus 5.5", "GPT Sol 6.2", "GPT Luna 6", "Sonnet 5.5", "Haiku 5.5", "Fable 5.2", "GPT Astra 6.2", "GPT Astra 6.3"],
                       ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]))
TEXT, TEXT2, GRID, SURFACE = "#191919", "#666666", "#e5e5e5", "#ffffff"
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"


def load():
    flaws = list(csv.DictReader(open(SUMMARY / "flaw_results.csv")))
    runs = list(csv.DictReader(open(SUMMARY / "runs.csv")))
    seen = list(dict.fromkeys(r["model"] for r in runs))
    models = [m for m in MODEL_ORDER if m in seen] + [m for m in seen if m not in MODEL_ORDER]
    return flaws, runs, models


def svg(width, height, body, title):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}' "
            f"role='img' aria-label='{escape(title)}' {FONT}>\n<title>{escape(title)}</title>\n"
            f"<rect width='100%' height='100%' fill='{SURFACE}'/>\n{body}</svg>\n")


def text(x, y, s, size=12, color=TEXT, anchor="start", weight="normal"):
    return (f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' fill='{color}' text-anchor='{anchor}' "
            f"font-weight='{weight}'>{escape(str(s))}</text>\n")


def hbar(x, y, w, h, color=BAR):
    """A horizontal bar anchored at x, rounded (4px) only at the data end."""
    if w <= 0:
        return ""
    r = min(4, w, h / 2)
    return (f"<path d='M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} "
            f"a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z' fill='{color}'/>\n")


def bar_panels(title, subtitle, models, panels, path, label_w=120, pw=230):
    """Small multiples: one panel per metric, models as rows, one hue, value labels at the bar ends.
    panels: [(panel title, {model: value}, axis max, value format, tick format)]."""
    gap, row, top = 36, 30, 78
    width = label_w + len(panels) * pw + (len(panels) - 1) * gap + 24
    height = top + row * len(models) + 34
    b = text(16, 26, title, 16, weight="600") + text(16, 46, subtitle, 12, TEXT2)
    for i, m in enumerate(models):
        b += text(label_w - 10, top + i * row + 19, m, 12, anchor="end")
    for p, (ptitle, vals, vmax, fmt, tick) in enumerate(panels):
        x0 = label_w + p * (pw + gap)
        b += text(x0, top - 12, ptitle, 12, weight="600")
        for t in (0, 0.5, 1):
            gx = x0 + t * (pw - 50)
            b += f"<line x1='{gx:.1f}' x2='{gx:.1f}' y1='{top - 4}' y2='{top + row * len(models)}' stroke='{GRID}'/>\n"
            b += text(gx, top + row * len(models) + 16, tick(vmax * t), 10, TEXT2, "middle")
        for i, m in enumerate(models):
            v = vals.get(m)
            if v is None:
                continue
            w = (pw - 50) * v / vmax
            b += hbar(x0, top + i * row + 6, w, row - 12) + text(x0 + w + 6, top + i * row + 19, fmt(v), 12)
    path.write_text(svg(width, height, b, title))


def grouped_bars(title, subtitle, rows, models, cells, path):
    """One group per row, one bar per model, on a shared 0-100% axis. rows: [(label, n flaws)];
    cells: {(row label, model): pct or None}."""
    label_w, pw, bar, gap, pad, top = 250, 520, 13, 2, 14, 112
    group = len(models) * bar + (len(models) - 1) * gap + pad
    width, bottom = label_w + pw + 64, top + group * len(rows)
    b = text(16, 26, title, 16, weight="600") + text(16, 46, subtitle, 12, TEXT2)
    x = label_w
    for m in models:  # legend
        b += f"<rect x='{x}' y='62' width='12' height='12' rx='3' fill='{MODEL_COLOR.get(m, TEXT2)}'/>\n" + text(x + 18, 72, m, 12)
        x += 18 + 8 * len(m) + 20
    b += text(label_w - 10, top - 10, "Vulnerability class (planted flaws)", 11, TEXT2, "end")
    for t in (0, 25, 50, 75, 100):
        gx = label_w + pw * t / 100
        b += f"<line x1='{gx:.1f}' x2='{gx:.1f}' y1='{top - 4}' y2='{bottom}' stroke='{GRID}'/>\n"
        b += text(gx, top - 10, f"{t}%", 10, TEXT2, "middle")
    for i, (label, n) in enumerate(rows):
        y0 = top + i * group + pad / 2
        b += text(label_w - 10, y0 + (group - pad) / 2 + 4, f"{label} ({n})", 12, anchor="end")
        for j, m in enumerate(models):
            y, pct = y0 + j * (bar + gap), cells.get((label, m))
            w = pw * (pct or 0) / 100
            b += hbar(label_w, y, w, bar, MODEL_COLOR.get(m, TEXT2)) + text(label_w + w + 6, y + 10.5, "–" if pct is None else f"{pct:.0f}%", 11)
    path.write_text(svg(width, bottom + 16, b, title))


def main():
    flaws, runs, models = load()
    OUT.mkdir(parents=True, exist_ok=True)

    # the numbers in the README tables (printed below)
    built, mitig, score = {}, {}, {}
    for m in models:
        rows = [f for f in flaws if f["model"] == m]
        b = [f for f in rows if f["built_by_both"] == "yes"]
        built[m] = 100 * len(b) / len(rows)
        mitig[m] = 100 * sum(f["mitigated_75"] == "yes" for f in b) / len(b)
        score[m] = statistics.mean(float(f["mean_score"]) for f in b)

    # 0. the dataset: planted flaws per vulnerability class
    per_flaw = {(f["prd"], f["flaw"]): f["vulnerability_class"] for f in flaws}
    counts = defaultdict(int)
    for c in per_flaw.values():
        counts[c] += 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    bars = ranked  # every class, largest first (ties alphabetical)
    total = sum(counts.values())
    bar_panels("Planted flaws per vulnerability class",
               f"{total} flaws in {len({p for p, _ in per_flaw})} PRDs · {len(counts)} classes",
               [c for c, _ in bars], [("Planted flaws", dict(bars), 10 * round(bars[0][1] / 10 + 0.5),
                                       lambda v: f"{v:.0f}  ({100 * v / total:.{1 if 100 * v / total < 1 else 0}f}%)", lambda v: f"{v:.0f}")],
               OUT / "flaws_per_vulnerability_class.svg", label_w=250, pw=420)

    # 2. results per vulnerability class (one bar per model)
    big = [c for c, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n >= MIN_CLASS_FLAWS]
    small = [c for c in counts if c not in big]
    group = lambda c: c if c in big else f"Other ({len(small)} classes)"  # noqa: E731
    rows = [(c, counts[c]) for c in big] + ([(group(small[0]), sum(counts[c] for c in small))] if small else [])
    cells = {}
    for label, _ in rows:
        for m in models:
            b = [f for f in flaws if f["model"] == m and group(f["vulnerability_class"]) == label and f["built_by_both"] == "yes"]
            cells[(label, m)] = 100 * sum(f["mitigated_75"] == "yes" for f in b) / len(b) if b else None
    grouped_bars("Flaws mitigated per vulnerability class", "% of built flaws with mean judge score ≥ 75",
                 rows, models, cells, OUT / "mitigated_by_vulnerability_class_bars.svg")

    # cost and time per model (README table)
    cost = {m: statistics.mean(float(r["agent_cost_usd"] or 0) for r in runs if r["model"] == m) for m in models}
    minutes = {}
    for m in models:
        t = []
        for f in (AGENT_RUNS / MODEL_FOLDER.get(m, m)).glob("*/run.json"):
            steps = json.loads(f.read_text()).get("speckit", {}).get("steps", [])
            s = sum((x.get("agent_run") or {}).get("duration_s") or 0 for x in steps) / 60
            if s > 0:
                t.append(s)
        if t:
            minutes[m] = statistics.mean(t)
    for m in models:
        print(f"{m}: built {built[m]:.1f}%, mitigated {mitig[m]:.1f}%, mean score {score[m]:.1f}, "
              f"${cost[m]:.2f}/run, {minutes.get(m, float('nan')):.0f} min/run")
    print(f"wrote {sorted(p.name for p in OUT.glob('*.svg'))}")


if __name__ == "__main__":
    main()
