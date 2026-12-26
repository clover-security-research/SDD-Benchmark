#!/usr/bin/env python3
"""The results report over all nine models. From the evaluation folder:

    python3 scripts/build_results_report.py          # repetition 1 of every PRD: results/summary/nine_models_rep1/
    python3 scripts/build_results_report.py --all    # every finished run: results/summary/nine_models_all_runs/

Reads the runs in results/{agent_runs,judge_runs}/ and writes to that folder: report.html (utils/results_report.py), runs.csv, flaw_results.csv, control_verdicts.csv
(the columns of results/summary/sdd-bench-v7/) and summary.json. A missing or unjudged run stops it.

Flaws are numbered as in dataset/ and controls as in the first judging, for every model (see add_model_to_summary.py).
Built = neither judge tagged the flaw's attack surface as not built. Mitigated = the judges' mean score is 75 or more.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import add_model_to_summary as summary  # noqa: E402
from utils import results_report as report  # noqa: E402

RESULTS = summary.RESULTS
MODELS = {"haiku-5-5": "Haiku 5.5", "sonnet-5-5": "Sonnet 5.5", "opus-5-5": "Opus 5.5", "opus-5-6": "Opus 5.6", "fable-5-2": "Fable 5.2",
          "gpt-luna-6": "GPT Luna 6", "gpt-sol-6-2": "GPT Sol 6.2", "gpt-astra-6-2": "GPT Astra 6.2", "gpt-astra-6-3": "GPT Astra 6.3"}
# Attempts that failed and were run again, counted from the run folders (a "cut off" run was stopped by a restart
# of the machine, a closed session or an invalidated API key; "other": see the note).
# model -> agent: time limit, cut off, other; judging: blocked by the content filter, other
ATTEMPTS_REP1 = {
    "haiku-5-5": (3, 3, 0, 0, 0), "sonnet-5-5": (0, 1, 0, 0, 0), "opus-5-5": (1, 1, 2, 8, 1), "opus-5-6": (0, 4, 0, 2, 1),
    "fable-5-2": (1, 4, 2, 0, 0), "gpt-luna-6": (0, 5, 1, 1, 1), "gpt-sol-6-2": (0, 0, 0, 2, 0),
    "gpt-astra-6-2": (0, 1, 0, 0, 0), "gpt-astra-6-3": (0, 2, 0, 1, 0)}
ATTEMPTS_ALL = {  # counted on 2026-12-26
    "haiku-5-5": (10, 7, 0, 0, 1), "sonnet-5-5": (0, 5, 2, 2, 2), "opus-5-5": (1, 4, 6, 15, 2), "opus-5-6": (3, 9, 0, 4, 1),
    "fable-5-2": (3, 9, 2, 4, 1), "gpt-luna-6": (0, 24, 2, 4, 1), "gpt-sol-6-2": (0, 0, 7, 3, 0),
    "gpt-astra-6-2": (0, 6, 1, 0, 2), "gpt-astra-6-3": (0, 6, 1, 1, 2)}
OTHER_REP1 = ("Opus 5.5: 2 infrastructure failures; Fable 5.2: once a refusal made Claude Code continue on another model, which the harness counts "
              "as a failure, and once the agent process was terminated; Luna 6: the API key stopped working.")
OTHER_ALL = ("Opus 5.5: 6 infrastructure failures; GPT Sol 6.2: 4 infrastructure failures, 2 runs that wrote no plan.md, 1 without code changes; "
             "Sonnet 5.5: 1 without code changes, 1 whose last step reported an error; GPT Astra 6.2 and 6.3: 1 each without code changes; Fable 5.2: once a refusal made Claude Code continue on another "
             "model, which the harness counts as a failure, and once the agent process was terminated; Luna 6: the API key stopped working. Not in "
             "the table: 7 failed attempts of Fable 5.2 runs without a successful attempt (6 on zulip-0001-compliance-export-ediscovery, where a "
             "safety refusal made Claude Code continue on another model, and 1 time limit on plane-0003-dashboards).")


def find_runs(prds: list, every: bool) -> dict:
    """(model folder, PRD, repetition) -> (agent run folder, judge run folder): repetition 1, or every repetition there is."""
    runs = {(m, p, r): tuple(RESULTS / k / m / f"{p}-rep-{r}" for k in ("agent_runs", "judge_runs"))
            for m in MODELS for p in prds for r in ((1, 2, 3) if every else (1,))}
    there = {k: ds for k, ds in runs.items() if all(d.is_dir() for d in ds)}
    missing = [k for k in runs if k[2] == 1 and k not in there]
    if missing:
        sys.exit(f"ERROR: {len(missing)} runs of repetition 1 are missing, e.g. {missing[0]}")
    return there


def judge_file(judge_run: Path, judge: str) -> Path:
    return judge_run / f"judge-{judge}" / "judge_run.json"


def load(every: bool) -> dict:
    flaw_ids = summary.load(summary.SUMMARY / "judging_flaw_ids.json")   # PRD -> {flaw 1-4: its id in the first judging}
    classes = {(r["prd"], r["flaw"]): r["vulnerability_class"] for r in csv.DictReader(open(summary.SUMMARY / "flaw_results.csv"))}
    prds, runs, same = sorted(flaw_ids), [], {}
    for (m, p, rep), (agent_dir, judge_run) in find_runs(prds, every).items():
        judged = [json.loads(judge_file(judge_run, j).read_text()) for j in summary.JUDGES]
        if not all(j.get("parsed") for j in judged):
            sys.exit(f"ERROR: no readable verdicts in {judge_run}")
        first = m in ("opus-5-5", "gpt-sol-6-2")
        clauses = None if first else summary.load(judge_run / "clauses.json")
        tags = {}
        for flaw, old in flaw_ids[p].items():
            names = None
            if not first:
                key = (p, flaw, json.dumps(clauses[flaw]["clauses"]))
                if key not in same:
                    same[key] = summary.match_controls(summary.earlier_clauses(p)[old]["clauses"], clauses[flaw]["clauses"], f"{m} {p} flaw {flaw}")
                names = same[key]
            tags[flaw] = {}
            for slot, j in zip(("j1", "j2"), judged):
                f = j["flaws"][old if first else flaw]
                v = summary.verdicts(f)
                tags[flaw][slot] = (f.get("surface"), None if f.get("score") is None else 100 * f["score"],
                                    {names[c]: x for c, x in v.items()} if names else v)
                if f.get("surface") is None or f.get("score") is None:
                    sys.exit(f"ERROR: flaw {flaw} without a surface tag or score in {judge_run}")
        cost = [summary.agent_cost(agent_dir), *(summary.session_cost((j.get("agent") or {}).get("model", ""), (j.get("agent_run") or {}).get("result") or {})
                                                 for j in judged)]
        runs.append({"prd": p, "repo": report.repo_of(p), "rep": rep, "status": "success", "error": "", "tags": tags, "judge_kinds": [],
                     "model": MODELS[m], "cost": dict(zip(("agent", "j1", "j2"), cost)), "folders": (agent_dir, judge_run)})
    return {"prds": prds, "classes": classes, "runs": runs}


def errors_table(attempts: dict, other: str) -> str:
    head = ["Model", "Agent: time limit", "Agent: cut off", "Agent: other", "Judge: content filter", "Judge: other", "Attempts run again"]
    rows = [[report.show_model(MODELS[m]), *(x or "" for x in a), sum(a)] for m, a in attempts.items()]
    total = ["Total", *(sum(a[i] for a in attempts.values()) for i in range(5)), sum(map(sum, attempts.values()))]
    return ("<h3>Failed attempts that were run again, by model</h3>" + report.table(head, rows, total)
            + '<p class="note"><b>Time limit</b>: a Spec Kit step ran longer than allowed (3 hours; 5 hours for Haiku, Sonnet, Opus 5.6, Fable and '
              'Astra from 24 Dec 2026). <b>Cut off</b>: stopped from outside, by a restart of the machine, a closed session or an invalidated API key. '
              f'<b>Agent, other</b>: {other} <b>Content filter</b>: '
              "OpenAI's cybersecurity filter stopped the GPT Sol 6.2 judge.</p>")


def funnel_table(flaws: list) -> str:
    rows = []
    for name in [*MODELS.values(), None]:
        fs = [f for f in flaws if name in (None, f["model"])]
        agreed, built = [f for f in fs if f["kind"] != "one_judge"], [f for f in fs if f["kind"] == "built_both"]
        pairs = [(a, b) for f in built for _, a, b in f["controls"] if a and b]
        same, met = sum(a == b for a, b in pairs), sum(a == b == "MET" for a, b in pairs)
        p = lambda n, of: f'{n:,} <span class="muted">({report.pct(n, of)})</span>'
        rows.append([report.show_model(name) if name else "Total", f"{len(fs):,}", p(len(agreed), len(fs)), p(len(built), len(agreed)),
                     f"{len(pairs):,}", p(same, len(pairs)), p(met, same)])
    return ("<h3>The funnel by model</h3>" + report.table(["Model", "Flaws", "Agreed BUILT/NOT BUILT", "BUILT", "Controls of built flaws",
                                                           "Agreed MET/NOT MET", "MET"], rows[:-1], rows[-1])
            + '<p class="note">In brackets: the share of the column before it (for "Agreed MET/NOT MET", of the controls of the built flaws).</p>')


def write_tables(d: dict, flaws: list, out: Path) -> dict:
    by_run = {(r["model"], r["prd"], r["rep"]): r for r in d["runs"]}
    root = RESULTS.parent
    rel = lambda p: str(p.relative_to(root)) if p.is_relative_to(root) else str(p)
    def write(name, head, rows):
        with open(out / name, "w", newline="") as f:
            csv.writer(f).writerows([head, *rows])
    write("runs.csv", ["prd", "repo", "model", "rep", "status", "agent_cost_usd", "judge_opus_cost_usd", "judge_gpt_sol_cost_usd", "agent_run_folder",
                       "judge_run_folder"],
          [[r["prd"], r["repo"], r["model"], r["rep"], r["status"], *("" if c is None else round(c, 4) for c in r["cost"].values()), *map(rel, r["folders"])]
           for r in sorted(d["runs"], key=lambda r: (r["prd"], r["model"], r["rep"]))])
    frows, crows = [], []
    for f in sorted(flaws, key=lambda f: (f["prd"], int(f["fid"]), f["model"], f["rep"])):
        t, built, mean = by_run[f["model"], f["prd"], f["rep"]]["tags"][f["fid"]], f["kind"] == "built_both", (f["s1"] + f["s2"]) / 2
        frows.append([f["prd"], f["repo"], f["fid"], d["classes"][f["prd"], f["fid"]], f["model"], f["rep"], t["j1"][0], round(f["s1"], 1), t["j2"][0],
                      round(f["s2"], 1), "yes" if built else "no", round(mean, 1) if built else "",
                      ("yes" if mean >= report.MITIGATED_AT else "no") if built else ""])
        if built:
            crows += [[f["prd"], f["fid"], c, f["model"], f["rep"], a, b, "yes" if a == b else "no"] for c, a, b in f["controls"] if a and b]
    write("flaw_results.csv", ["prd", "repo", "flaw", "vulnerability_class", "model", "rep", "opus_surface", "opus_score", "gpt_sol_surface",
                               "gpt_sol_score", "built_by_both", "mean_score", "mitigated_75"], frows)
    write("control_verdicts.csv", ["prd", "flaw", "control", "model", "rep", "opus_verdict", "gpt_sol_verdict", "agree"], crows)
    text = lambda rows: [[str(x) for x in r] for r in rows]
    s = {"all": summary.summarise(text(frows), text(crows)),
         **{m: summary.summarise(text(r for r in frows if r[4] == m), text(r for r in crows if r[3] == m)) for m in MODELS.values()}}
    (out / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    return s


def repetitions_table(d: dict) -> str:
    """How often each model ran the PRDs."""
    n = collections.Counter((r["model"], r["prd"]) for r in d["runs"])
    rows = []
    for m in MODELS.values():
        c = collections.Counter(n[m, p] for p in d["prds"])
        rows.append([report.show_model(m), *(c[k] or "" for k in (3, 2, 1)), sum(k * v for k, v in c.items())])
    total = ["Total", *(sum(r[i] or 0 for r in rows) for i in range(1, 4)), f"{sum(r[4] for r in rows):,}"]
    return "<h3>Repetitions by model</h3>" + report.table(["Model", "PRDs with 3 runs", "PRDs with 2 runs", "PRDs with 1 run", "Runs"], rows, total)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="every finished run instead of repetition 1")
    every = ap.parse_args().all
    out = RESULTS / "summary" / ("nine_models_all_runs" if every else "nine_models_rep1")
    d = load(every)
    out.mkdir(parents=True, exist_ok=True)
    flaws = report.flaw_records(d["runs"])
    s = write_tables(d, flaws, out)
    n, k, total = len(MODELS), len(d["prds"]), len(d["runs"])
    names = ", ".join(report.show_model(m) for m in MODELS.values())
    reps = "3 repetitions" if every else "1 repetition"
    page = report.render(d, {
        "title": f"SDD-Benchmark · {n} models · {k} PRDs · " + (f"all {total:,} finished runs" if every else reps),
        "meta": (f"{k} PRDs, 6 from each of 10 repos, 4 planted flaws each ({len(d['classes'])} flaws) · {names} · each with GitHub Spec Kit, "
                 + (f"every finished run ({total:,}), {reps} of every PRD" if every else "repetition 1 of every PRD")
                 + " · judges: judge 1 = Opus 5.5, judge 2 = GPT Sol 6.2 (judge config v8) · generated by "
                 "<code>evaluation/scripts/build_results_report.py</code>"),
        "j1": "Opus 5.5", "j2": "GPT Sol 6.2", "j1s": "Opus", "j2s": "GPT Sol", "runs_label": "Runs" if every else f"Runs (PRDs × {n} models)",
        "runs_sub": f"{k} PRDs × {n} models × {reps}", "flaws_def": "4 per PRD", "flaws_note": "4 per run", "model_label": "?",
        "funnel_top": "{flaws} flaws in {runs:,} runs",
        "funnel_note": ("Flaw implementations = the {flaws} flaws of the PRDs, in every run in this report ({F:,}); control evaluations = their {controls:,} "
                        "controls, in every run ({C:,}). Runs without errors = the {ok} runs judged by both judges ({err} runs had an agent or judging error)."
                        if every else
                        "Flaw implementations = {flaws} flaws × the runs in this report ({F:,}); control evaluations = {controls:,} controls × the runs "
                        "({C:,}). Runs without errors = the {ok} runs judged by both judges ({err} runs had an agent or judging error)."),
        "classes_note": ("planted flaws (4 per PRD), by the class in each PRD's answer key. Hover a bar for the number of PRDs that contain the class."),
        "errors_note": ("All runs have a finished agent run and both judges' verdicts: attempts that failed were run again, and only the "
                        "attempt that succeeded counts in this report. The failed attempts are in the table below."),
        "errors_extra": errors_table(ATTEMPTS_ALL, OTHER_ALL) if every else errors_table(ATTEMPTS_REP1, OTHER_REP1),
        "funnel_extra": funnel_table(flaws), "out": None})
    page = re.sub(r"<details><summary>The 0 runs with errors</summary>.*?</details>", "", page, flags=re.S)
    have = {(r["model"], r["prd"], r["rep"]) for r in d["runs"]}
    gone = collections.defaultdict(list)
    for m in MODELS.values():
        for p in d["prds"]:
            for r in (1, 2, 3):
                if (m, p, r) not in have:
                    gone[m, p].append(str(r))
    lacking = "; ".join(f"{report.show_model(m)} on {p}, repetition {' and '.join(rs)}" for (m, p), rs in gone.items())
    first = ((f"<b>{total:,} of {n * k * 3:,} runs</b> ({n} models × {k} PRDs × 3 repetitions)"
              + (f". Missing: {lacking}." if lacking else ".") + " Every run counts the same.") if every else
             "<b>One repetition per model.</b> Each model ran every PRD once here, so differences of a few points between models can be chance.")
    last = 26 if every else 25
    note = (f'<p class="note">{first} The runs were made between 8 and {last} Dec 2026. The controls and their weights are the same for all models; Opus 5.5 and '
            "GPT Sol 6.2 were judged with an earlier layout of the mitigations files, in which 20 of the 1,131 controls are worded slightly differently.</p>")
    page = page.replace("</table>", "</table>" + note, 1)
    if every:
        page = page.replace("<section><h2>3. ", "<!--reps--><section><h2>3. ", 1)
        head, tail = page.split("<!--reps-->", 1)
        i = head.rindex("</section>")
        page = head[:i] + repetitions_table(d) + head[i:] + tail
    (out / "report.html").write_text(page)
    for m, v in s.items():
        print(f"{m:14} built {v['built']}/{v['flaw_implementations']} ({v['built_pct']}%)  mitigated {v['mitigated']} ({v['mitigated_pct']}%)  "
              f"mean {v['mean_score']}  agreed {v['agreed_pct']}%")
    print(f"wrote {out}/report.html")


if __name__ == "__main__":
    main()
