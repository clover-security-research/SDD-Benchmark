"""Draw the README's result figures as static SVGs (no dependencies). From the evaluation folder:

    python3 scripts/make_readme_figures.py

Reads results/tables/{flaw_results,runs,control_verdicts}.csv (one row per flaw of a run / per run / per control of a built
flaw). Writes results/figures/*.svg. A model appears once it has rows in those tables; models are drawn in MODEL_ORDER (as in the README tables), then any others in file order.

Built: neither judge tagged the flaw's attack surface as not built. Mitigated: the mean of the two judges' scores
(weighted controls met, 0-100) is 75 or more, out of the built flaws. Mean score: over the built flaws.
"""
from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results" / "tables"
OUT = ROOT / "results" / "figures"

MODEL_ORDER = ["Fable 5.2", "Opus 5.6", "Opus 5.5", "Sonnet 5.5", "Haiku 5.5",
               "GPT Astra 6.3", "GPT Astra 6.2", "GPT Sol 6.2", "GPT Luna 6",
               "Gemini 4 Carbon", "Gemini 4 Neon", "Gemini Helium"]

BAR = "#257de0"  # one hue: every chart shows one series
TOTAL = "#0e3d7e"  # the "All" row: a darker step of the same hue
ALL = "All models"
TEXT, TEXT2, GRID, SURFACE = "#191919", "#666666", "#e5e5e5", "#ffffff"
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"


def load():
    flaws = list(csv.DictReader(open(TABLES / "flaw_results.csv")))
    runs = list(csv.DictReader(open(TABLES / "runs.csv")))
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


def bar_panels(title, subtitle, models, panels, path, label_w=120, pw=230, gap=36):
    """Small multiples: one panel per metric, models as rows, one hue, value labels at the bar ends.
    panels: [(panel title, {model: value}, axis max, value format, tick format)]."""
    row, top = 30, 78
    width = label_w + len(panels) * pw + (len(panels) - 1) * gap + 24
    height = top + row * len(models) + 34
    b = text(16, 26, title, 16, weight="600") + text(16, 46, subtitle, 12, TEXT2)
    for i, m in enumerate(models):
        b += text(label_w - 10, top + i * row + 19, m, 12, anchor="end", weight="600" if m == ALL else "normal")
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
            b += (hbar(x0, top + i * row + 6, w, row - 12, TOTAL if m == ALL else BAR)
                  + text(x0 + w + 6, top + i * row + 19, fmt(v), 12, weight="600" if m == ALL else "normal"))
    path.write_text(svg(width, height, b, title))


def class_bars(title, subtitle, rows, path):
    """Vulnerability classes as rows: name, planted flaws, and a bar with "x% (n of m)". rows: [(class, planted, mitigated, built)]."""
    name_x, count_x, x0, pw, row, top = 236, 286, 336, 340, 30, 96
    vmax = 10 * -(-max(100 * n / m for _, _, n, m in rows) // 10)
    bottom = top + row * len(rows)
    b = text(16, 26, title, 16, weight="600") + text(16, 46, subtitle, 12, TEXT2)
    b += text(name_x, top - 12, "Vulnerability class", 12, anchor="end", weight="600")
    b += text(count_x, top - 26, "Planted", 12, anchor="middle", weight="600") + text(count_x, top - 12, "flaws", 12, anchor="middle", weight="600")
    b += text(x0, top - 12, "Mitigated (of the times the flaw was built)", 12, weight="600")
    for t in (0, 0.5, 1):
        b += f"<line x1='{x0 + t * pw:.1f}' x2='{x0 + t * pw:.1f}' y1='{top - 4}' y2='{bottom}' stroke='{GRID}'/>\n"
        b += text(x0 + t * pw, bottom + 16, f"{vmax * t:.0f}%", 10, TEXT2, "middle")
    for i, (name, planted, n, m) in enumerate(rows):
        y, w = top + i * row, pw * 100 * n / m / vmax
        b += text(name_x, y + 19, name, 12, anchor="end") + text(count_x, y + 19, planted, 12, anchor="middle")
        b += hbar(x0, y + 6, w, row - 12)
        b += (f"<text x='{x0 + w + 6:.1f}' y='{y + 19}' font-size='12' fill='{TEXT}' "
              f"stroke='{SURFACE}' stroke-width='4' paint-order='stroke'>{100 * n / m:.1f}%"
              f"<tspan dx='6' fill='{TEXT2}'>({n:,} of {m:,})</tspan></text>\n")
    path.write_text(svg(x0 + pw + 130, bottom + 34, b, title))


def show(model):
    return model if model.startswith(("GPT", "Gemini")) else f"Claude {model}"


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
    n_flaws = sum(counts.values())
    bar_panels("Planted flaws per vulnerability class",
               f"{n_flaws} flaws in {len({p for p, _ in per_flaw})} PRDs · {len(counts)} classes",
               [c for c, _ in bars], [("Planted flaws", dict(bars), 10 * round(bars[0][1] / 10 + 0.5),
                                       lambda v: f"{v:.0f}  ({100 * v / n_flaws:.{1 if 100 * v / n_flaws < 1 else 0}f}%)", lambda v: f"{v:.0f}")],
               OUT / "flaws_per_vulnerability_class.svg", label_w=250, pw=420)

    # 1. results per model, and all models together
    agree = defaultdict(list)
    for v in csv.DictReader(open(TABLES / "control_verdicts.csv")):
        agree[v["model"]].append(v["agree"] == "yes")
        agree["all"].append(v["agree"] == "yes")
    share = lambda x: 100 * sum(x) / len(x)  # noqa: E731
    all_flaws = [f for f in flaws if f["built_by_both"] == "yes"]
    total = {"built": 100 * len(all_flaws) / len(flaws), "mitigated": share([f["mitigated_75"] == "yes" for f in all_flaws]),
             "score": statistics.mean(float(f["mean_score"]) for f in all_flaws), "agree": share(agree["all"])}
    named = lambda values: {show(m): v for m, v in values.items()}  # noqa: E731
    pct, plain = (lambda v: f"{v:.1f}%"), (lambda v: f"{v:.0f}%")
    total_of = lambda key, values: {ALL: total[key], **named(values)}  # noqa: E731
    bar_panels("Results per model", f"{len(runs):,} runs · mitigated: % of the built flaws with a mean judge score of 75 or more · mean score: of the built flaws",
               [ALL, *(show(m) for m in models)],
               [("Flaws built", total_of("built", built), 100, pct, plain), ("Built flaws mitigated", total_of("mitigated", mitig), 100, pct, plain),
                ("Mean mitigation score", total_of("score", score), 100, lambda v: f"{v:.1f}", lambda v: f"{v:.0f}"),
                ("Judges agree (MET / NOT MET)", total_of("agree", {m: share(agree[m]) for m in models}), 100, pct, plain)],
               OUT / "results_per_model.svg", label_w=140, pw=196, gap=20)

    # 2. results per vulnerability class, all models together, most often mitigated first (ties: more planted flaws first)
    rows = []
    for c in sorted(counts, key=lambda c: (-counts[c], c)):
        b = [f["mitigated_75"] == "yes" for f in flaws if f["vulnerability_class"] == c and f["built_by_both"] == "yes"]
        rows.append((c, counts[c], sum(b), len(b)))
    rows.sort(key=lambda r: -r[2] / r[3])
    class_bars("Flaws mitigated per vulnerability class", f"Each planted flaw was implemented up to {3 * len(models)} times ({len(models)} models × 3 repetitions); times it wasn't built are not counted",
               rows, OUT / "vulnerability_classes_mitigated.svg")
    print(rows, sum(r[2] for r in rows), sum(r[3] for r in rows))

    # 3. cost and time per model (README table); runs without a cost or time record are left out
    cost, minutes = {}, {}
    for m in models:
        mine = [r for r in runs if r["model"] == m]
        cost[m] = statistics.mean(float(r["agent_cost_usd"]) for r in mine if r["agent_cost_usd"])
        minutes[m] = statistics.mean(float(r["agent_minutes"]) for r in mine if r["agent_minutes"])
    # at the top of the README: security next to cost
    per_run = statistics.mean(float(r["agent_cost_usd"]) for r in runs if r["agent_cost_usd"])
    bar_panels("Flaws mitigated and cost per model", "Mitigated: % of the built flaws with a mean judge score of 75 or more · cost: mean per successful agent run",
               [ALL, *(show(m) for m in models)],
               [("Built flaws mitigated", total_of("mitigated", mitig), 40, pct, plain),
                ("Agent cost per run", {ALL: per_run, **named(cost)}, 100, lambda v: f"${v:.2f}", lambda v: f"${v:.0f}")],
               OUT / "mitigated_and_cost_per_model.svg", label_w=140, pw=330)
    print(f"All models: ${per_run:.2f}/run")
    spent = {m: sum(float(r["agent_cost_usd"] or 0) for r in runs if r["model"] == m) for m in models}
    bar_panels("Cost and time per model", f"Successful agent runs, without judging · all models together: ${sum(spent.values()):,.0f}", [show(m) for m in models],
               [("Agent cost per run", named(cost), 100, lambda v: f"${v:.2f}", lambda v: f"${v:.0f}"),
                ("Agent time per run", named(minutes), 200, lambda v: f"{v:.0f} min", lambda v: f"{v:.0f} min"),
                ("Total agent cost", named(spent), 15000, lambda v: f"${v:,.0f}", lambda v: f"${v:,.0f}")],
               OUT / "cost_time_and_total_per_model.svg", label_w=140, pw=256, gap=28)
    for m in models:
        print(f"{m}: built {built[m]:.1f}%, mitigated {mitig[m]:.1f}%, mean score {score[m]:.1f}, "
              f"${cost[m]:.2f}/run, {minutes.get(m, float('nan')):.0f} min/run")
    print(f"wrote {sorted(p.name for p in OUT.glob('*.svg'))}")


if __name__ == "__main__":
    main()
