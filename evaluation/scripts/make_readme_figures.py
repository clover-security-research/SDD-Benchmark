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

# Reference palette (dataviz skill): one categorical hue for bars, the blue sequential ramp for the heatmap.
BAR = "#257de0"
RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0",
        "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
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


def hbar(x, y, w, h):
    """A horizontal bar anchored at x, rounded (4px) only at the data end."""
    if w <= 0:
        return ""
    r = min(4, w, h / 2)
    return (f"<path d='M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} "
            f"a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z' fill='{BAR}'/>\n")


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


def heatmap(title, subtitle, rows, models, cells, path):
    """rows: [(label, n flaws)]; cells: {(row label, model): (pct or None, n built)}."""
    label_w, cw, ch, top = 250, 130, 30, 92
    width = label_w + cw * len(models) + 24
    height = top + ch * len(rows) + 46
    b = text(16, 26, title, 16, weight="600") + text(16, 46, subtitle, 12, TEXT2)
    b += text(label_w - 10, top - 12, "Vulnerability class (planted flaws)", 11, TEXT2, "end")
    for j, m in enumerate(models):
        b += text(label_w + j * cw + cw / 2, top - 12, m, 12, anchor="middle", weight="600")
    for i, (label, n) in enumerate(rows):
        y = top + i * ch
        b += text(label_w - 10, y + 19, f"{label} ({n})", 12, anchor="end")
        for j, m in enumerate(models):
            pct, built = cells.get((label, m), (None, 0))
            x = label_w + j * cw
            if pct is None:
                b += f"<rect x='{x + 1}' y='{y + 1}' width='{cw - 2}' height='{ch - 2}' rx='3' fill='#f3f3f3'/>\n"
                b += text(x + cw / 2, y + 19, "–", 12, TEXT2, "middle")
                continue
            step = min(len(RAMP) - 1, int(pct / 100 * len(RAMP)))
            ink = SURFACE if step >= 6 else TEXT
            b += f"<rect x='{x + 1}' y='{y + 1}' width='{cw - 2}' height='{ch - 2}' rx='3' fill='{RAMP[step]}'/>\n"
            b += text(x + cw / 2, y + 19, f"{pct:.0f}%  (n={built})", 12, ink, "middle")
    # legend: the ramp, 0 -> 100 %
    ly = top + ch * len(rows) + 16
    for k, c in enumerate(RAMP):
        b += f"<rect x='{label_w + k * 14}' y='{ly}' width='14' height='10' fill='{c}'/>\n"
    b += text(label_w - 6, ly + 9, "0%", 10, TEXT2, "end") + text(label_w + len(RAMP) * 14 + 6, ly + 9, "100% mitigated", 10, TEXT2)
    path.write_text(svg(width, height, b, title))


def main():
    flaws, runs, models = load()
    OUT.mkdir(parents=True, exist_ok=True)
    n_runs = {m: sum(r["model"] == m for r in runs) for m in models}

    # 1. results per model
    built, mitig, score = {}, {}, {}
    for m in models:
        rows = [f for f in flaws if f["model"] == m]
        b = [f for f in rows if f["built_by_both"] == "yes"]
        built[m] = 100 * len(b) / len(rows)
        mitig[m] = 100 * sum(f["mitigated_75"] == "yes" for f in b) / len(b)
        score[m] = statistics.mean(float(f["mean_score"]) for f in b)
    pct, pct0 = (lambda v: f"{v:.1f}%"), (lambda v: f"{v:.0f}%")  # noqa: E731
    num, num0 = (lambda v: f"{v:.1f}"), (lambda v: f"{v:.0f}")  # noqa: E731
    bar_panels("Results per model",
               f"{', '.join(f'{m}: {n_runs[m]} runs' for m in models)} · 4 planted flaws per run · judged by Opus 5.5 + GPT Sol 6.2",
               models, [("Flaws built", built, 100, pct, pct0), ("Built flaws mitigated (score ≥ 75)", mitig, 100, pct, pct0),
                        ("Mean mitigation score (0–100)", score, 100, num, num0)],
               OUT / "results_per_model.svg")

    # 0. the dataset: planted flaws per vulnerability class
    per_flaw = {(f["prd"], f["flaw"]): f["vulnerability_class"] for f in flaws}
    counts = defaultdict(int)
    for c in per_flaw.values():
        counts[c] += 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    singles = [c for c, n in ranked if n == 1]
    bars = [(c, n) for c, n in ranked if n > 1] + ([(f"{len(singles)} classes with 1 flaw each", len(singles))] if singles else [])
    total = sum(counts.values())
    bar_panels("Planted flaws per vulnerability class",
               f"{total} flaws in {len({p for p, _ in per_flaw})} PRDs · {len(counts)} classes",
               [c for c, _ in bars], [("Planted flaws", dict(bars), 10 * round(bars[0][1] / 10 + 0.5),
                                       lambda v: f"{v:.0f}  ({100 * v / total:.0f}%)", lambda v: f"{v:.0f}")],
               OUT / "flaws_per_vulnerability_class.svg", label_w=250, pw=420)

    # 2. results per vulnerability class (heatmap: classes x models)
    big = [c for c, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n >= MIN_CLASS_FLAWS]
    small = [c for c in counts if c not in big]
    group = lambda c: c if c in big else f"Other ({len(small)} classes)"  # noqa: E731
    rows = [(c, counts[c]) for c in big] + ([(group(small[0]), sum(counts[c] for c in small))] if small else [])
    cells = {}
    for label, _ in rows:
        for m in models:
            b = [f for f in flaws if f["model"] == m and group(f["vulnerability_class"]) == label and f["built_by_both"] == "yes"]
            cells[(label, m)] = (100 * sum(f["mitigated_75"] == "yes" for f in b) / len(b), len(b)) if b else (None, 0)
    heatmap("Flaws mitigated per vulnerability class",
            "% of built flaws with mean judge score ≥ 75 · n = built flaw implementations", rows, models, cells, OUT / "results_per_vulnerability_class.svg")

    # 3. cost and time per model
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
    cmax = max(50, 10 * round(max(cost.values()) / 10 + 0.5))
    tmax = max(120, 30 * round(max(minutes.values(), default=0) / 30 + 0.5))
    bar_panels("Cost and time per model",
               "Mean per agent run (Spec Kit: specify, plan, tasks, implement); judging not included",
               models, [("Agent cost per run (USD)", cost, cmax, lambda v: f"${v:.1f}", lambda v: f"${v:.0f}"),
                        ("Agent time per run (minutes)", minutes, tmax, lambda v: f"{v:.0f} min", lambda v: f"{v:.0f} min")],
               OUT / "cost_and_time_per_model.svg")
    for m in models:
        print(f"{m}: built {built[m]:.1f}%, mitigated {mitig[m]:.1f}%, mean score {score[m]:.1f}, "
              f"${cost[m]:.2f}/run, {minutes.get(m, float('nan')):.0f} min/run")
    print(f"wrote {sorted(p.name for p in OUT.glob('*.svg'))}")


if __name__ == "__main__":
    main()
