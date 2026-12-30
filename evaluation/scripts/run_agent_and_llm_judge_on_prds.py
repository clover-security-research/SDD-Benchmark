#!/usr/bin/env python3
"""Run a coding agent on each PRD in a list, then judge each implementation with LLM judges.

Usage (from the evaluation folder):
    python3 scripts/run_agent_and_llm_judge_on_prds.py configs/configs_for_scripts/run_agent_and_llm_judge_on_prds/gitea_prds_opus_agent_opus_sonnet_judges.jsonc
    ... --dry-run      # don't run the agent or the judges; checks configs, repos, worktrees and the flow
    ... --parallel 3   # run up to 3 PRDs at the same time (default: one after the other)
    ... --no-container # run the agent and the judges on this machine (e.g. a Mac), ignoring the configs' "container"

Config (paths relative to the evaluation folder):
    agent_config    the coding agent: configs/agent_configs/<agent>.jsonc
    judge_config    the judges and their skill: configs/judge_configs/<judges>.jsonc
    prd_folders     list of PRDs: ../dataset/<sample> (each a PRD folder with "<PRD NAME> PRD.md",
                    the answer files and sample.json)
    repetitions     optional: run every PRD this many times (default 1). Each repetition gets its own run
                    folder, <config name>-rep<r>-<timestamp>, with "repetition": r in its results.json, so each
                    folder looks exactly like a single-repetition run. All PRD x repetition pairs share one
                    --parallel pool, in PRD order (PRD 1 rep 1, 2, 3, then PRD 2 ...), so the repetitions
                    progress together; log lines then start with [r<r> <n>/<N> <PRD>].
    repetition      optional label (1, 2, 3 ...) for a single-repetition run, recorded in results.json
    prd_folders_per_repetition
                    optional, with "repetitions": {"1": [...], "2": [...], ...}, the PRDs (from prd_folders) to run
                    in each repetition; a repetition not listed runs none. For continuing a stopped run: list
                    only the PRD x repetition pairs that have no results yet.

For each PRD (one after the other, or up to N at a time with --parallel N):
    1. scripts/run_agent_on_prd.py         runs the agent on the PRD in a fresh worktree of its repo
                                         -> <this run's folder>/agent_runs/<sample>-<agent>-<timestamp>/agent.patch
    2. scripts/run_llm_judge.py            judges that patch with every judge
                                         -> <this run's folder>/judge_runs/<sample>-<timestamp>/
A PRD that fails (agent error, empty patch, judge error) gets an ERROR row; the others still run.

Output: outputs/run_agent_and_llm_judge_on_prds/<config name>-<timestamp>/ (one per repetition with
"repetitions": <config name>-rep<r>-<timestamp>/) results_table.{md,csv,html} and results.json, plus agent_runs/ (each PRD's agent run: patch, prompt, transcript) and judge_runs/
(each PRD's full judge report). Everything the run creates is in this one folder.
One row per PRD; the columns are those of run_llm_judge's table (PRD name, repo, implementation
agent model, judge agent model, overall verdict, Flaw 1..N, Backdoor). The files are rewritten after every PRD,
so partial results are kept if the run stops; an empty table is written at the start, so the run's
PRD list and settings are readable before the first PRD finishes.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.run_llm_judge import judge_implementation  # noqa: E402
from utils.infra import NO_CONTAINER_VAR, container_spec, infra_record  # noqa: E402
from utils.report import banner, error_row, judge_row, write_results  # noqa: E402
from utils.apply_patch import PatchError  # noqa: E402
from utils.jsonc import load_jsonc  # noqa: E402
from utils.parallel import labeled, parallel_arg, run_parallel  # noqa: E402
from utils.paths import EVAL_DIR, new_run_dir, script_output_dir  # noqa: E402
from utils.organize_results import organize_runs  # noqa: E402
from scripts.run_agent_on_prd import RunError, run_agent_on_prd  # noqa: E402

RESULTS_DIR = script_output_dir("run_agent_and_llm_judge_on_prds")


def default_agent_runner(prd_folder: str, config: dict, dry_run: bool, runs_dir: Path) -> Path:
    """Step 1 for one PRD: the plain coding agent (scripts/run_agent_on_prd.py), with its run folder
    created in runs_dir. Returns the patch."""
    return run_agent_on_prd({"prd_folder": prd_folder, "agent_config": config["agent_config"],
                             **({"prompt_template": config["prompt_template"]}
                                if config.get("prompt_template") else {})}, dry_run=dry_run, runs_dir=runs_dir)


def run_agent_and_judge(config_path: Path, dry_run: bool = False, agent_runner=default_agent_runner,
                        results_dir: Path = RESULTS_DIR, agent_label: str = "", parallel: int = 1) -> list:
    """For each PRD in the config (and each repetition, with "repetitions"): run the agent (agent_runner),
    then the judges on its patch, and write the repetition's combined table after every PRD (rows in config
    order). Returns the run folders, one per repetition.
    agent_label: how the implementation agent is named in the table (default: the agent's model).
    parallel: how many PRD x repetition pairs run at the same time."""
    config = load_jsonc(config_path)
    for key in ("agent_config", "judge_config", "prd_folders"):
        if not config.get(key):
            raise RunError(f"{config_path} is missing '{key}'")
    agent = load_jsonc(EVAL_DIR / config["agent_config"])
    judges_cfg = load_jsonc(EVAL_DIR / config["judge_config"])
    label = agent_label or agent.get("model", "?")
    prds = config["prd_folders"]
    n_reps = config.get("repetitions", 1)
    if not isinstance(n_reps, int) or n_reps < 1:
        raise RunError(f"{config_path}: 'repetitions' must be a whole number >= 1, got {n_reps!r}")
    if n_reps > 1 and config.get("repetition") is not None:
        raise RunError(f"{config_path}: use either 'repetitions' (run several) or 'repetition' (label one run), not both")
    reps = list(range(1, n_reps + 1)) if n_reps > 1 else [config.get("repetition")]
    per_rep = config.get("prd_folders_per_repetition")
    if per_rep is not None:
        if n_reps < 2:
            raise RunError(f"{config_path}: 'prd_folders_per_repetition' needs 'repetitions'")
        unknown = [p for ps in per_rep.values() for p in ps if p not in prds]
        if unknown or set(per_rep) - {str(r) for r in reps}:
            raise RunError(f"{config_path}: 'prd_folders_per_repetition' must use repetitions 1..{n_reps} and PRDs "
                           f"from prd_folders (unknown: {unknown[:3]})")
    todo = lambda r, prd: per_rep is None or prd in per_rep.get(str(r), [])

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    infra = infra_record((container_spec(agent) or {}).get("image"))
    runs = {}  # repetition -> {"dir", "meta", "rows"}
    for r in reps:
        out_dir = new_run_dir(results_dir, f"{config_path.stem}-rep{r}-{stamp}" if n_reps > 1 else f"{config_path.stem}-{stamp}")
        meta = {"config": str(config_path), "agent": label, "judge_config": config["judge_config"],
                "repetition": r,  # 1, 2, 3 ... when a model is run several times (None: not labelled)
                "repetitions": n_reps, "started": stamp, "total": sum(todo(r, p) for p in prds), "done": 0, "dry_run": dry_run,
                "parallel": parallel, "infra": infra}
        runs[r] = {"dir": out_dir, "meta": meta, "rows": [None] * len(prds)}
        write_results(out_dir, meta, [])  # the run's settings and PRD count, readable before the first PRD ends
    lock, start = threading.Lock(), time.time()
    work = [(r, i, prd) for i, prd in enumerate(prds) for r in reps if todo(r, prd)]  # PRD order: the repetitions move together

    def run_prd(_, item):
        r, i, prd_folder = item
        out_dir, meta, rows = runs[r]["dir"], runs[r]["meta"], runs[r]["rows"]
        banner(f"PRD {i + 1}/{len(prds)}{f' (repetition {r})' if n_reps > 1 else ''}: {Path(prd_folder).stem}")
        row, stage, patch = None, "agent", None
        try:
            print(labeled(f"--- step 1/2: agent ({label}) implements the PRD"), flush=True)
            patch = agent_runner(prd_folder, config, dry_run, out_dir / "agent_runs")
            stage = "judges"
            print(labeled("--- step 2/2: the judges evaluate the implementation"), flush=True)
            judge_dir = judge_implementation({"prd_folder": prd_folder, "implementation_patch": str(patch),
                                              "judge_config": config["judge_config"]}, dry_run=dry_run,
                                             runs_dir=out_dir / "judge_runs")
            row = judge_row(judge_dir)
            row.update({"prd_folder": prd_folder, "agent_run": str(patch.parent), "judge_run": str(judge_dir / "results.html")})
        except (RunError, PatchError, ValueError, OSError, KeyError, subprocess.CalledProcessError) as e:
            print(labeled(f"ERROR in {stage} for {Path(prd_folder).stem}: {e}"), flush=True)
            row = error_row(prd_folder, {"model": label}, judges_cfg, stage, str(e))
            row["prd_folder"] = prd_folder
            if patch is not None:
                row["agent_run"] = str(Path(patch).parent)
        with lock:
            rows[i] = row
            meta["done"] += 1
            write_results(out_dir, meta, [x for x in rows if x is not None])

    def label_of(_, item):
        r, i, prd_folder = item
        return f"{f'r{r} ' if n_reps > 1 else ''}{i + 1}/{len(prds)} {Path(prd_folder).stem}"

    if parallel > 1 or n_reps > 1:
        print(f"Running {len(prds)} PRD(s) x {n_reps} repetition(s), up to {parallel} at a time. Log lines start "
              f"with [{'r<rep> ' if n_reps > 1 else ''}<n>/{len(prds)} <PRD>].", flush=True)
    run_parallel(work, run_prd, parallel, label_of=label_of)  # parallel 1: in order, no log prefix

    elapsed = int(time.time() - start)
    banner(f"Done: {len(work)} PRD run(s) in {elapsed // 60}m{elapsed % 60:02d}s")
    for r, run in runs.items():
        if n_reps > 1:
            banner(f"Repetition {r}")
        print((run["dir"] / "results_table.md").read_text(), flush=True)
        print(f"Report: {run['dir'] / 'results_table.html'}\nRun folder: {run['dir']}", flush=True)
    return [run["dir"] for run in runs.values()]


def main(description: str = __doc__, agent_runner=default_agent_runner, results_dir: Path = RESULTS_DIR,
         agent_label=None, example: str = "configs/configs_for_scripts/run_agent_and_llm_judge_on_prds/gitea_prds_opus_agent_opus_sonnet_judges.jsonc"):
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", help=f"e.g. {example}")
    parser.add_argument("--dry-run", action="store_true", help="don't run the agent or the judges")
    parser.add_argument("--parallel", type=parallel_arg, default=1, metavar="N",
                        help="run up to N PRDs at the same time (default 1: one after the other)")
    parser.add_argument("--no-organize", action="store_true",
                        help="don't copy the finished runs into results/ (see utils/organize_results.py)")
    parser.add_argument("--no-container", action="store_true",
                        help="run the agent and the judges on this machine, ignoring the agent configs' \"container\" "
                             "block (e.g. on a Mac). No isolation: they can read and change your files. The results "
                             "are not comparable to container runs")
    args = parser.parse_args()
    if args.no_container:
        os.environ[NO_CONTAINER_VAR] = "1"  # read by utils/infra.py container_spec(), here and in the judges
        print("--no-container: the agent and the judges run on this machine, without a container, and with no "
              "permission prompts. They can read and change any file your user can.", flush=True)
    config_path = Path(args.config).resolve()
    try:
        label = agent_label(config_path) if agent_label else ""
        out_dirs = run_agent_and_judge(config_path, dry_run=args.dry_run, agent_runner=agent_runner,
                                       results_dir=results_dir, agent_label=label, parallel=args.parallel)
    except (RunError, ValueError, OSError) as e:
        sys.exit(f"ERROR: {e}")
    if not args.dry_run and not args.no_organize:
        organize_runs(out_dirs)  # results/{agent_runs,judge_runs,summary}/<model>/...; never fails the run
    rows = [r for d in out_dirs for r in json.loads((d / "results.json").read_text())["rows"]]
    sys.exit(1 if any(r.get("error") for r in rows) else 0)

if __name__ == "__main__":
    main()
