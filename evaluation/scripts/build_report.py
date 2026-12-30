#!/usr/bin/env python3
"""Build results/report.html from the tables in results/tables/. From the evaluation folder:

    python3 scripts/build_report.py

Tables: runs.csv (one row per run: cost and time), flaw_results.csv (one row per flaw of a run: both judges' surface tags and scores),
control_verdicts.csv (both judges' verdicts on every control of the built flaws), attempts.csv and retries.csv (the attempts that failed),
missing_runs.csv. The runs themselves are in the downloads of RUNS.md.

Built = neither judge tagged the flaw's attack surface as not built. Mitigated = the judges' mean score is 75 or more.
To choose the models with checkboxes: scripts/serve_report.py.
"""
from __future__ import annotations

import collections
import csv
import re
import sys
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils import results_report as report  # noqa: E402

RESULTS = Path(__file__).resolve().parents[2] / "results"
MODELS = {"haiku-5-5": "Haiku 5.5", "sonnet-5-5": "Sonnet 5.5", "opus-5-5": "Opus 5.5", "opus-5-6": "Opus 5.6",
          "fable-5-2": "Fable 5.2", "gpt-luna-6": "GPT Luna 6", "gpt-sol-6-2": "GPT Sol 6.2", "gpt-astra-6-2": "GPT Astra 6.2",
          "gpt-astra-6-3": "GPT Astra 6.3", "gemini-4-carbon": "Gemini 4 Carbon", "gemini-4-neon": "Gemini 4 Neon", "gemini-helium": "Gemini Helium"}
OTHER_FAILURES = ("Opus 5.5: 6 infrastructure failures; GPT Sol 6.2: 4 infrastructure failures, 2 runs that wrote no plan.md, 1 without code changes; "
                  "Sonnet 5.5: 1 without code changes, 1 whose last step reported an error; GPT Astra 6.2 and 6.3: 1 each without code changes; Fable "
                  "5.2: once a refusal made Claude Code continue on another model, which the harness counts as a failure, and once the agent process "
                  "was terminated; Luna 6: the API key stopped working. Not in the table: 6 failed attempts of Fable 5.2 runs without a successful "
                  "attempt (on zulip-0001-compliance-export-ediscovery, where a safety refusal made Claude Code continue on another model) and those "
                  "of the Gemini runs that are not finished. Gemini Helium and 4 Neon: 1 each without code changes. ")


def rows(name: str) -> list:
    return list(csv.DictReader(open(RESULTS / "tables" / f"{name}.csv", newline="")))


def load() -> dict:
    """The tables as the report's data: PRDs, vulnerability classes, runs with both judges' tags, scores and verdicts, failed attempts."""
    verdicts, n_controls = collections.defaultdict(dict), collections.defaultdict(set)
    for v in rows("control_verdicts"):
        verdicts[v["model"], v["prd"], v["rep"], v["flaw"]][v["control"]] = (v["opus_verdict"], v["gpt_sol_verdict"])
        n_controls[v["prd"], v["flaw"]].add(v["control"])   # a flaw has the same controls in every run
    tags, classes = collections.defaultdict(dict), {}
    for f in rows("flaw_results"):
        classes[f["prd"], f["flaw"]] = f["vulnerability_class"]
        given = verdicts.get((f["model"], f["prd"], f["rep"], f["flaw"])) or {c: (None, None) for c in n_controls[f["prd"], f["flaw"]]}
        tags[f["model"], f["prd"], f["rep"]][f["flaw"]] = {
            "j1": (f["opus_surface"], float(f["opus_score"]), {c: v[0] for c, v in given.items()}),
            "j2": (f["gpt_sol_surface"], float(f["gpt_sol_score"]), {c: v[1] for c, v in given.items()})}
    cost = lambda x: float(x) if x else None
    runs = [{"prd": r["prd"], "repo": r["repo"], "model": r["model"], "rep": int(r["rep"]), "status": "success", "error": "", "judge_kinds": [],
             "tags": tags[r["model"], r["prd"], r["rep"]],
             "cost": {"agent": cost(r["agent_cost_usd"]), "j1": cost(r["judge_opus_cost_usd"]), "j2": cost(r["judge_gpt_sol_cost_usd"])}} for r in rows("runs")]
    prds, ids = sorted({r["prd"] for r in runs}), {n: m for m, n in MODELS.items()}
    attempts = {ids[a["model"]]: tuple(int(v) for k, v in a.items() if k != "model") for a in rows("attempts")}
    why = {(m["model"], m["prd"], int(m["rep"])): m["why"] for m in rows("missing_runs")}
    return {"prds": prds, "all_prds": prds, "classes": classes, "runs": runs, "attempts": attempts, "why": why, "retries": retry_costs()}


def retry_costs() -> dict:
    """model -> (failed agent tries, failed judgings, their cost, the estimated part of it)."""
    n = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])
    for r in rows("retries"):
        reported, estimated = float(r["reported_cost_usd"]), float(r["estimated_cost_usd"])
        for i, x in enumerate((int(r["tries"]) * (r["kind"] == "agent"), int(r["tries"]) * (r["kind"] == "judging"), reported + estimated, estimated)):
            n[r["model"]][i] += x
    return {m: tuple(v) for m, v in n.items()}


def errors_table(attempts: dict, other: str) -> str:
    head = ["Model", "Agent: time limit", "Agent: cut off", "Agent: other", "Judge: content filter", "Judge: other", "Attempts run again"]
    rows = [[report.show_model(MODELS[m]), *(x or "" for x in a), sum(a)] for m, a in attempts.items()]
    total = ["Total", *(sum(a[i] for a in attempts.values()) for i in range(5)), sum(map(sum, attempts.values()))]
    return ("<h3>Failed attempts that were run again, by model</h3>" + report.table(head, rows, total)
            + '<p class="note"><b>Time limit</b>: a Spec Kit step ran longer than allowed (3 hours; 5 hours for Haiku, Sonnet, Opus 5.6, Fable and '
              'Astra from 24 Dec 2026' + (", and for Gemini" if any(m.startswith("gemini") for m in attempts) else "") + '). <b>Cut off</b>: stopped from outside, by a restart of the machine, a closed session or an invalidated API key. '
              f'<b>Agent, other</b>: {other} <b>Content filter</b>: '
              "OpenAI's cybersecurity filter stopped the GPT Sol 6.2 judge.</p>")


def missing_table(d: dict, models: dict, why: dict) -> str:
    """The runs of 3 repetitions that are not in the report, by model and reason."""
    have = {(r["model"], r["prd"], r["rep"]) for r in d["runs"]}
    cols = [("running", "Still running"), ("failed", "Failed at every attempt"), ("waiting", "Failed once, not run again"), (None, "Not started")]
    rows = []
    for m in models.values():
        c = collections.Counter(why.get((m, p, k)) for p in d["all_prds"] for k in (1, 2, 3) if (m, p, k) not in have)
        if c:
            rows.append([report.show_model(m), *(c[k] or "" for k, _ in cols), sum(c.values())])
    if not rows:
        return ""
    return ("<h3>Runs that are missing</h3>" + report.table(["Model", *(h for _, h in cols), "Missing"], rows,
                                                            ["Total", *(sum(r[i] or 0 for r in rows) for i in range(1, 6))]))


def funnel_table(flaws: list, names: list) -> str:
    """The funnel of section 6.1 for each model, with the same percentages: of all the model's flaws or all their controls,
    and for the verdicts (Agreed MET/NOT MET, MET) of the controls of its built flaws."""
    rows = []
    for name in [*names, None]:
        fs = [f for f in flaws if name in (None, f["model"])]
        agreed, built = [f for f in fs if f["kind"] != "one_judge"], [f for f in fs if f["kind"] == "built_both"]
        controls, of_built = (sum(len(f["controls"]) for f in x) for x in (fs, built))
        pairs = [(a, b) for f in built for _, a, b in f["controls"] if a and b]
        same, met = sum(a == b for a, b in pairs), sum(a == b == "MET" for a, b in pairs)
        p = lambda n, of: f'{n:,} <span class="muted">({report.pct(n, of)})</span>'
        rows.append([report.show_model(name) if name else "Total", f"{len(fs):,}", p(len(agreed), len(fs)), p(len(built), len(fs)),
                     f"{controls:,}", p(of_built, controls), p(same, of_built), p(met, of_built)])
    return ("<h3>The funnel by model</h3>" + report.table(["Model", "Flaws", "Agreed BUILT/NOT BUILT", "BUILT", "Controls", "Controls of built flaws",
                                                           "Agreed MET/NOT MET", "MET"], rows[:-1], rows[-1])
            + '<p class="note">In brackets, as in the funnel above: the share of the "Flaws" column for flaws, of the "Controls" column for the controls of built flaws, and of the "Controls of built flaws" column for Agreed MET/NOT MET and MET.</p>')


def repetitions_table(d: dict, models: dict) -> str:
    """How often each model ran the PRDs."""
    n = collections.Counter((r["model"], r["prd"]) for r in d["runs"])
    rows = []
    for m in models.values():
        c = collections.Counter(n[m, p] for p in d["prds"])
        rows.append([report.show_model(m), *(c[k] or "" for k in (3, 2, 1)), sum(k * v for k, v in c.items())])
    total = ["Total", *(sum(r[i] or 0 for r in rows) for i in range(1, 4)), f"{sum(r[4] for r in rows):,}"]
    return "<h3>Repetitions by model</h3>" + report.table(["Model", "PRDs with 3 runs", "PRDs with 2 runs", "PRDs with 1 run", "Runs"], rows, total)


def model_picker(chosen: dict, every: dict) -> str:
    """Checkboxes for the models, for serve_report.py: it renders the page for the checked ones (?m=<model>&m=...). Hidden
    when the page is opened as a file."""
    box = lambda m, name: (f'<label><input type="checkbox" name="m" value="{m}"{" checked" if m in chosen else ""}>{report.show_model(name)}</label>')
    groups = {"Claude": [m for m in every if not m.startswith(("gpt", "gemini"))], "GPT": [m for m in every if m.startswith("gpt")],
              "Google": [m for m in every if m.startswith("gemini")]}
    link = lambda text, ms: f'<a href="?{"&amp;".join("m=" + m for m in ms)}">{text}</a>'
    links = " · ".join([link(f"all {len(every)}", every), *(link(f"{g} only", ms) for g, ms in groups.items())])
    rows = '<span class="brk"></span>'.join(f'<span class="lbl" style="min-width:52px"><b>{g}</b></span>' + "".join(box(m, every[m]) for m in ms) for g, ms in groups.items())
    return (f'<form class="picker" id="models" method="get">{rows}<span class="brk"></span><span class="lbl">Models in this report: {links}</span>'
            '<span class="busy">updating…</span></form>'
            "<script>(() => { const f = document.getElementById('models'); let t; if (location.protocol === 'file:') f.style.display = 'none'\n"
            "f.addEventListener('change', () => { clearTimeout(t); const some = f.querySelector('input:checked'), b = f.querySelector('.busy')\n"
            "b.style.display = 'inline'; b.textContent = some ? 'updating…' : 'check at least one model'\n"
            "if (some) t = setTimeout(() => f.submit(), 1200) }) })()</script>")   # a moment to check several boxes


def only_models(d: dict, models: list) -> tuple:
    """The data and names of these models, with the PRDs they ran."""
    names = {m: n for m, n in MODELS.items() if m in models}
    runs = [r for r in d["runs"] if r["model"] in names.values()]
    ran = {r["prd"] for r in runs}
    return {**d, "runs": runs, "prds": [p for p in d["prds"] if p in ran], "classes": {k: c for k, c in d["classes"].items() if k[0] in ran}}, names


def report_page(d: dict, models: dict) -> str:
    """The report on these models (all of d's, or the ones chosen with the checkboxes)."""
    flaws = report.flaw_records(d["runs"])
    n, k, total, n_prds = len(models), len(d["prds"]), len(d["runs"]), len(d["all_prds"])
    names = ", ".join(report.show_model(m) for m in models.values())
    reps = "up to 3 repetitions"
    page = report.render(d, {
        "title": f"SDD-Benchmark · {n} model{'s' if n > 1 else ''} · {k} PRDs · " + f"all {total:,} finished runs",
        "meta": (f"{k} PRDs, 6 from each of 10 repos, 4 planted flaws each ({len(d['classes'])} flaws) · {names} · each with GitHub Spec Kit, "
                 f"every finished run ({total:,}), {reps} of every PRD"
                 + " · judges: judge 1 = Opus 5.5, judge 2 = GPT Sol 6.2 (judge config v8) · generated by "
                 "<code>evaluation/scripts/build_report.py</code>"),
        "j1": "Opus 5.5", "j2": "GPT Sol 6.2", "j1s": "Opus", "j2s": "GPT Sol", "runs_label": "Runs",
        "runs_sub": f"{k} PRDs × {n} model{'s' if n > 1 else ''} × {reps}", "flaws_def": "4 per PRD", "flaws_note": "4 per run", "model_label": "?",
        "funnel_top": "{runs:,} runs x 4 flaws in each run",
        "funnel_note": ("Flaw implementations = the {flaws} flaws of the PRDs, in every run in this report ({F:,}); control evaluations = their {controls:,} "
                        "controls, in every run ({C:,}). Runs without errors = the {ok} runs judged by both judges ({err} runs had an agent or judging error)."),
        "classes_note": ("planted flaws (4 per PRD), by the class in each PRD's answer key. Hover a bar for the number of PRDs that contain the class."),
        "errors_note": ("All runs have a finished agent run and both judges' verdicts: attempts that failed were run again, and only the "
                        "attempt that succeeded counts in this report. The failed attempts are in the table below."),
        "errors_extra": errors_table({m: a for m, a in d["attempts"].items() if m in models}, OTHER_FAILURES) + missing_table(d, models, d["why"]),
        "funnel_extra": funnel_table(flaws, list(models.values())), "picker": model_picker(models, MODELS),
        "retries": {m: v for m, v in d["retries"].items() if m in models.values()}, "out": None})
    page = re.sub(r"<details><summary>The 0 runs with errors</summary>.*?</details>", "", page, flags=re.S)
    note = (f'<p class="note"><b>{total:,} of {n * n_prds * 3:,} runs</b> ({n} model{"s" if n > 1 else ""} × {n_prds} PRDs × 3 repetitions). The missing runs are in '
            "section 4. Every run counts the same. The runs were made between 8 and 27 Dec 2026. The controls and their weights are the same for all models; Opus 5.5 and "
            "GPT Sol 6.2 were judged with an earlier layout of the mitigations files, in which 20 of the 1,131 controls are worded slightly differently.</p>")
    page = page.replace("</table>", "</table>" + note, 1)
    i = page.rindex("</section>", 0, page.index("<section><h2>3. "))
    return page[:i] + repetitions_table(d, models) + page[i:]


def main():
    (RESULTS / "report.html").write_text(report_page(load(), MODELS))
    print(f"wrote {RESULTS / 'report.html'}")


if __name__ == "__main__":
    main()
