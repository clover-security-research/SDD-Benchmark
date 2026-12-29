#!/usr/bin/env python3
"""Build results/index.html, the interactive table of all runs, from results/tables/. From the evaluation folder:

    python3 scripts/build_explorer.py

One page with the data inside (template: utils/explorer_template.html), published with GitHub Pages. It also opens as a file.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import build_report as build  # noqa: E402
from utils import results_report as report  # noqa: E402

TEMPLATE = Path(__file__).resolve().parent.parent / "utils" / "explorer_template.html"
ORDER = ["fable-5-2", "opus-5-6", "opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-astra-6-3", "gpt-astra-6-2", "gpt-sol-6-2", "gpt-luna-6",
         "gemini-4-carbon", "gemini-4-neon", "gemini-helium"]
SURFACE = {"not_built": 0, "partly_built": 1, "built": 2}


def data() -> dict:
    ids = sorted(build.MODELS, key=lambda m: ORDER.index(m) if m in ORDER else len(ORDER))
    vendor = lambda m: "OpenAI (GPT)" if m.startswith("gpt") else "Google (Gemini)" if m.startswith("gemini") else "Anthropic (Claude)"
    controls, count = collections.defaultdict(set), collections.defaultdict(lambda: [0, 0])
    for v in build.rows("control_verdicts"):
        controls[v["prd"], v["flaw"]].add(v["control"])   # a flaw has the same controls in every run
        c = count[v["model"], v["prd"], v["rep"], v["flaw"]]
        c[0] += v["opus_verdict"] == v["gpt_sol_verdict"]
        c[1] += v["opus_verdict"] == v["gpt_sol_verdict"] == "MET"
    classes, flaws = {}, collections.defaultdict(dict)
    n = lambda x: int(float(x)) if float(x) == int(float(x)) else float(x)
    for f in build.rows("flaw_results"):
        classes[f["prd"], f["flaw"]] = f["vulnerability_class"]
        flaws[f["model"], f["prd"], f["rep"]][int(f["flaw"])] = [SURFACE[f["opus_surface"]], SURFACE[f["gpt_sol_surface"]], n(f["opus_score"]), n(f["gpt_sol_score"]),
                                                                *count[f["model"], f["prd"], f["rep"], f["flaw"]]]
    runs = build.rows("runs")
    prds = sorted({r["prd"] for r in runs})
    name = lambda p: report.REPO_NAMES.get(report.repo_of(p), report.repo_of(p).capitalize())
    number = lambda x: round(float(x), 4) if x else None
    model_at, prd_at = {build.MODELS[m]: i for i, m in enumerate(ids)}, {p: i for i, p in enumerate(prds)}
    return {"models": [{"id": m, "name": report.show_model(build.MODELS[m]), "vendor": vendor(m)} for m in ids],
            "prds": [{"id": p, "repo": name(p), "classes": [classes[p, str(k)] for k in (1, 2, 3, 4)], "controls": [len(controls[p, str(k)]) for k in (1, 2, 3, 4)]} for p in prds],
            "runs": [[model_at[r["model"]], prd_at[r["prd"]], int(r["rep"]), number(r["agent_cost_usd"]), number(r["judge_opus_cost_usd"]), number(r["judge_gpt_sol_cost_usd"]),
                      number(r["agent_minutes"]), [flaws[r["model"], r["prd"], r["rep"]][k] for k in (1, 2, 3, 4)]]
                     for r in sorted(runs, key=lambda r: (model_at[r["model"]], r["prd"], int(r["rep"])))]}


def main():
    out = build.RESULTS / "index.html"
    out.write_text(TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(data(), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")))
    print(f"wrote {out} ({out.stat().st_size / 1e3:.0f} KB)")


if __name__ == "__main__":
    main()
