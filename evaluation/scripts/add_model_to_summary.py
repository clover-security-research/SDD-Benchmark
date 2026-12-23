#!/usr/bin/env python3
"""Add a model's runs in results/ to the benchmark's result tables. From the evaluation folder:

    python3 scripts/add_model_to_summary.py gpt-luna-6 "GPT Luna 6"
    python3 scripts/add_model_to_summary.py --check      # recompute the rows of every model in the tables and compare; writes nothing

Reads results/{agent_runs,judge_runs}/<model folder>/<PRD>-rep-<r>/ and rewrites that model's rows in
results/summary/sdd-bench-v7/{runs,flaw_results,control_verdicts}.csv and its entry (and "all") in summary.json; the
other models' rows stay as they are. Every PRD x repetition must be there, judged by both judges.

The controls: the Opus 5.5 and GPT Sol 6.2 runs were judged with an earlier layout of the mitigations files (flaws numbered
differently, some controls in another order). The tables number flaws as in dataset/ (judging_flaw_ids.json maps the
earlier numbers) and controls as in the earlier layout, so a control has the same number for every model. A run whose
controls do not match those of the earlier judging in number, weight and text (small rewordings aside) is refused.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
SUMMARY = RESULTS / "summary" / "sdd-bench-v7"
JUDGES = ("opus-5-5", "gpt-sol-6-2")
REPETITIONS = 3
MITIGATED_AT = 75
MIN_TEXT_MATCH = 0.9  # rewordings between the two layouts of the controls are all above 0.95
FOLDERS = {"Opus 5.5": "opus-5-5", "GPT Sol 6.2": "gpt-sol-6-2"}  # models whose runs have the earlier layout
# OpenAI list prices, USD per 1M tokens: uncached input, cached input, cache write, output (short context). Codex reports
# tokens, not cost; requests above 272k input tokens cost more, which its totals don't show.
PRICES = {"gpt-6.2-astra": (8.00, 0.40, 10.00, 40.00), "gpt-6.3-astra": (8.00, 0.40, 10.00, 40.00),
          "gpt-6.2-sol": (2.00, 0.10, 2.50, 10.00), "gpt-6-luna": (0.10, 0.01, 0.125, 0.50)}


def load(path: Path):
    return json.loads(path.read_text())


def session_cost(model: str, result: dict) -> float | None:
    """One agent or judge session: the cost Claude Code reports, else Codex's tokens at list price."""
    if result.get("total_cost_usd") is not None:
        return float(result["total_cost_usd"])
    u = result.get("usage")
    if not u or model not in PRICES:
        return None
    p_in, p_cached, p_write, p_out = PRICES[model]
    inp, cached, write, out = (u.get(k) or 0 for k in ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens"))
    return (max(inp - cached - write, 0) * p_in + cached * p_cached + write * p_write + out * p_out) / 1e6


def agent_cost(run_dir: Path) -> float | None:
    if not (run_dir / "run.json").is_file():
        return None
    run = load(run_dir / "run.json")
    costs = [session_cost(run["agent"]["model"], (s.get("agent_run") or {}).get("result") or {}) for s in run["speckit"]["steps"]]
    costs = [c for c in costs if c is not None]
    return sum(costs) if costs else None


def clause_text(clause: dict) -> str:
    return " ".join([clause["text"], *(a if isinstance(a, str) else a.get("text", "") for a in clause.get("alternatives") or [])])


def match_controls(reference: list, clauses: list, where: str) -> dict:
    """control id in `clauses` -> id of the same control in `reference`, by text."""
    if len(reference) != len(clauses):
        sys.exit(f"ERROR: {where}: {len(clauses)} controls, {len(reference)} in the earlier judging")
    pairs = sorted(((difflib.SequenceMatcher(None, clause_text(r), clause_text(c), autojunk=False).ratio(), r["id"], c["id"])
                    for r in reference for c in clauses if (r["weight"], r["any_of"]) == (c["weight"], c["any_of"])), reverse=True)
    found = {}
    for ratio, r, c in pairs:
        if ratio >= MIN_TEXT_MATCH and c not in found and r not in found.values():
            found[c] = r
    if len(found) != len(clauses):
        sys.exit(f"ERROR: {where}: controls differ from the earlier judging: {sorted({c['id'] for c in clauses} - set(found))}")
    return found


def verdicts(flaw: dict) -> dict:
    """control id -> MET / NOT_MET; NOT_APPLICABLE counts as MET, as in the score."""
    out = {}
    for cid, c in ((flaw.get("clause_grades") or {}).get("clauses") or {}).items():
        s = str(c.get("status", "")).upper()
        out[str(cid)] = "MET" if s in ("MET", "NOT_APPLICABLE") else "NOT_MET" if s == "NOT_MET" else None
    return out


def earlier_clauses(prd: str) -> dict:
    return load(RESULTS / "judge_runs" / "gpt-sol-6-2" / f"{prd}-rep-1" / "judge-opus-5-5" / "inputs" / "clauses.json")


def model_rows(folder: str, name: str, classes: dict, repos: dict, flaw_ids: dict, run_columns: dict | None = None) -> tuple:
    """(rows of runs.csv, flaw_results.csv, control_verdicts.csv) of one model. run_columns: keep these folder columns
    (PRD, repetition -> the two paths) instead of the paths in results/."""
    runs, flaws, controls, matched = [], [], [], {}
    earlier = name in FOLDERS
    for prd in sorted(flaw_ids):
        for rep in range(1, REPETITIONS + 1):
            run = f"{prd}-rep-{rep}"
            agent_dir, judge_dir = (RESULTS / k / folder / run for k in ("agent_runs", "judge_runs"))
            judged = {}
            for j in JUDGES:
                f = judge_dir / f"judge-{j}" / "judge_run.json"
                if not f.is_file() or not (judged.setdefault(j, load(f))).get("parsed"):
                    sys.exit(f"ERROR: no readable verdicts in {f}")
            costs = [agent_cost(agent_dir), *(session_cost((judged[j].get("agent") or {}).get("model", ""),
                                                           (judged[j].get("agent_run") or {}).get("result") or {}) for j in JUDGES)]
            paths = (run_columns or {}).get((prd, rep)) or [f"agent_runs/{folder}/{run}", f"judge_runs/{folder}/{run}"]
            runs.append([prd, repos[prd], name, rep, "success", *("" if c is None else round(c, 4) for c in costs), *paths])
            for flaw, old_id in flaw_ids[prd].items():
                fid = old_id if earlier else flaw
                a, b = (judged[j]["flaws"][fid] for j in JUDGES)
                scores = [None if f.get("score") is None else 100 * f["score"] for f in (a, b)]
                built = "not_built" not in (a.get("surface"), b.get("surface"))
                mean = sum(scores) / 2 if None not in scores else None
                flaws.append([prd, repos[prd], flaw, classes[prd, flaw], name, rep,
                              a.get("surface"), "" if scores[0] is None else round(scores[0], 1),
                              b.get("surface"), "" if scores[1] is None else round(scores[1], 1), "yes" if built else "no",
                              "" if mean is None or not built else round(mean, 1),
                              "" if mean is None or not built else ("yes" if mean >= MITIGATED_AT else "no")])
                if not built:
                    continue
                va, vb = verdicts(a), verdicts(b)
                if not earlier:
                    clauses = load(judge_dir / "clauses.json")[flaw]["clauses"]
                    key = (prd, flaw, json.dumps(clauses))
                    if key not in matched:
                        matched[key] = match_controls(earlier_clauses(prd)[old_id]["clauses"], clauses, f"{run}, flaw {flaw}")
                    va, vb = ({matched[key][c]: v for c, v in x.items()} for x in (va, vb))
                for c in sorted(set(va) | set(vb), key=lambda c: (len(c), c)):
                    if va.get(c) and vb.get(c):
                        controls.append([prd, flaw, c, name, rep, va[c], vb[c], "yes" if va[c] == vb[c] else "no"])
    return runs, flaws, controls


def read_csv(name: str) -> tuple:
    with open(SUMMARY / name, newline="") as f:
        header, *rows = csv.reader(f)
    return header, rows


def write_csv(name: str, header: list, rows: list) -> None:
    with open(SUMMARY / name, "w", newline="") as f:
        csv.writer(f).writerows([header, *rows])


def summarise(flaws: list, controls: list) -> dict:
    built = [f for f in flaws if f[10] == "yes"]
    # the exact means, not the rounded column
    means = [(float(f[7]) + float(f[9])) / 2 for f in built if f[7] != "" and f[9] != ""]
    pct = lambda n, of: round(100 * n / of, 1)
    return {"flaw_implementations": len(flaws), "built": len(built), "built_pct": pct(len(built), len(flaws)),
            "mitigated": sum(m >= MITIGATED_AT for m in means), "mitigated_pct": pct(sum(m >= MITIGATED_AT for m in means), len(means)),
            "mean_score": round(sum(means) / len(means), 1), "control_verdicts": len(controls),
            "agreed_pct": pct(sum(c[7] == "yes" for c in controls), len(controls))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", help="the model's folder in results/agent_runs, e.g. gpt-luna-6")
    ap.add_argument("name", nargs="?", help="its name in the tables, e.g. \"GPT Luna 6\"")
    ap.add_argument("--check", action="store_true", help="compare the tables with freshly computed rows; writes nothing")
    args = ap.parse_args()
    if not args.check and not (args.folder and args.name):
        ap.error("give the model's folder and name, or --check")

    tables = {n: read_csv(n) for n in ("runs.csv", "flaw_results.csv", "control_verdicts.csv")}
    flaw_ids = load(SUMMARY / "judging_flaw_ids.json")
    classes = {(r[0], r[2]): r[3] for r in tables["flaw_results.csv"][1]}
    repos = {r[0]: r[1] for r in tables["runs.csv"][1]}
    text = lambda rows: [[str(x) for x in r] for r in rows]
    model_column = {"runs.csv": 2, "flaw_results.csv": 4, "control_verdicts.csv": 3}

    if args.check:
        bad = 0
        for name in dict.fromkeys(r[2] for r in tables["runs.csv"][1]):
            columns = {(r[0], int(r[3])): r[8:10] for r in tables["runs.csv"][1] if r[2] == name}
            folder = FOLDERS.get(name) or next(iter(columns.values()))[0].split("/")[1]
            for (n, (_, rows)), new in zip(tables.items(), model_rows(folder, name, classes, repos, flaw_ids, columns)):
                have, want = (sorted(x) for x in ([r for r in rows if r[model_column[n]] == name], text(new)))
                diff = [(a, b) for a, b in zip(have, want) if a != b]
                bad += len(diff) + abs(len(have) - len(want))
                print(f"{name}: {n}: {len(have)} rows, {len(want)} recomputed, {len(diff)} different" + "".join(f"\n    {a}\n    {b}" for a, b in diff[:5]))
        sys.exit(1 if bad else 0)

    new = model_rows(args.folder, args.name, classes, repos, flaw_ids)
    for (n, (header, rows)), added in zip(tables.items(), new):
        kept = [r for r in rows if r[model_column[n]] != args.name]
        order = {"runs.csv": lambda r: (r[0], r[2], int(r[3])), "flaw_results.csv": lambda r: (r[0], int(r[2]), r[4], int(r[5])),
                 "control_verdicts.csv": lambda r: (r[0], int(r[1]), r[3], int(r[4]))}[n]
        tables[n] = (header, sorted(kept + text(added), key=order))
        write_csv(n, *tables[n])
        print(f"{n}: {len(added)} rows of {args.name}, {len(tables[n][1])} in all")
    summary = load(SUMMARY / "summary.json")
    for key in ("all", args.name):
        mine = lambda n: [r for r in tables[n][1] if key == "all" or r[model_column[n]] == key]
        summary[key] = summarise(mine("flaw_results.csv"), mine("control_verdicts.csv"))
        print(f"{key}: {summary[key]}")
    (SUMMARY / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
