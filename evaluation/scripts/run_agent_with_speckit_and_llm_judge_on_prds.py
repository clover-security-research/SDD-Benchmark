#!/usr/bin/env python3
"""Run a coding agent with GitHub Spec Kit on each PRD in a list, then judge each implementation
with LLM judges.

The same as run_agent_and_llm_judge_on_prds.py (same config, same results table), except that the
agent step is scripts/run_agent_on_prd_with_speckit.py: Spec Kit's four steps (specify, plan,
tasks, implement), each started separately. The judges get only the code changes (agent.patch),
never the Spec Kit documents.

Usage (from the evaluation folder):
    python3 scripts/run_agent_with_speckit_and_llm_judge_on_prds.py configs/configs_for_scripts/run_agent_with_speckit_and_llm_judge_on_prds/grafana_nightmare_prds_opus_speckit_agent_opus_sonnet_judges.jsonc
    ... --dry-run      # set up Spec Kit, don't run the agent or the judges
    ... --parallel 3   # run up to 3 PRDs at the same time (default: one after the other)
    ... --no-container # run the agent and the judges on this machine (e.g. a Mac), ignoring the configs' "container"

Config (paths relative to the evaluation folder):
    agent_config    the coding agent: configs/agent_configs/<agent>.jsonc (claude-code harness)
    judge_config    the judges and their skill: configs/judge_configs/<judges>.jsonc
    prd_folders     list of PRDs: ../dataset/<sample>

For each PRD (one after the other, or up to N at a time with --parallel N):
    1. scripts/run_agent_on_prd_with_speckit.py   the agent implements the PRD through Spec Kit
                    -> <this run's folder>/agent_runs/<sample>-<agent>-speckit-<timestamp>/ (agent.patch, speckit_files/)
    2. scripts/run_llm_judge.py                   judges agent.patch with every judge
                    -> <this run's folder>/judge_runs/<sample>-<timestamp>/
A PRD that fails (a Spec Kit step, empty patch, judge error) gets an ERROR row; the others still run.

Output: outputs/run_agent_with_speckit_and_llm_judge_on_prds/<config name>-<timestamp>/
results_table.{md,csv,html} and results.json, one row per PRD (the implementation agent is shown
as "<model> + Spec Kit"), plus agent_runs/ and judge_runs/. The files are rewritten after every PRD.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.run_agent_and_llm_judge_on_prds import main  # noqa: E402
from scripts.run_agent_on_prd_with_speckit import run_agent_on_prd_with_speckit  # noqa: E402
from utils.jsonc import load_jsonc  # noqa: E402
from utils.paths import EVAL_DIR, script_output_dir  # noqa: E402

RESULTS_DIR = script_output_dir("run_agent_with_speckit_and_llm_judge_on_prds")


def speckit_agent_runner(prd_folder: str, config: dict, dry_run: bool, runs_dir: Path) -> Path:
    """Step 1 for one PRD: the agent implements it through Spec Kit, with its run folder created in
    runs_dir. Returns the patch."""
    return run_agent_on_prd_with_speckit({"prd_folder": prd_folder, "agent_config": config["agent_config"]},
                                         dry_run=dry_run, runs_dir=runs_dir)


def agent_label(config_path: Path) -> str:
    agent = load_jsonc(EVAL_DIR / load_jsonc(config_path)["agent_config"])
    return f"{agent.get('model', '?')} + Spec Kit"


if __name__ == "__main__":
    main(description=__doc__, agent_runner=speckit_agent_runner, results_dir=RESULTS_DIR, agent_label=agent_label,
         example="configs/configs_for_scripts/run_agent_with_speckit_and_llm_judge_on_prds/"
                 "grafana_nightmare_prds_opus_speckit_agent_opus_sonnet_judges.jsonc")
