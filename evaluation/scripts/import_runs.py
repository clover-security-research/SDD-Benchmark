#!/usr/bin/env python3
"""Copy finished runs from outputs/ into results/{agent_runs,judge_runs}/<model>/<PRD>-rep-<r>/, small enough for git. From the
evaluation folder:

    python3 scripts/import_runs.py configs/run/<queue>.jsonc [...]     # every finished run those queues made or reused
    ... --dry-run

As utils/organize_results.py, but without what is only a transcript: the *transcript.jsonl files and the copy of the events in
the agents' run.json ("events_removed" says how many). A single file of more than MAX_FILE_MB inside a patch (git hosts refuse files
over 100 MB) is left out of the patch, and PATCH_NOTE.md next to it names it. outputs/ keeps the originals. A run that is
already in results/ is never touched.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.run_benchmark_queue import QUEUES_DIR, load_config  # noqa: E402
from utils.jsonc import load_jsonc  # noqa: E402
from utils.organize_results import RESULTS_ROOT, model_folder_name  # noqa: E402
from utils.paths import EVAL_DIR  # noqa: E402

MAX_PATCH_MB, MAX_FILE_MB = 95, 50


def finished(config_path: Path) -> dict:
    """(model folder, PRD, repetition) -> (agent run folder, judge run folder) of a queue's finished runs."""
    config = load_config(config_path)
    folder = {m: model_folder_name(load_jsonc(EVAL_DIR / a)["model"]) for m, a in config["models"].items()}
    state = json.loads((QUEUES_DIR / config_path.stem / "state.json").read_text())
    return {(folder[r["model"]], r["prd"], r["rep"]): (Path(r["agent_run"]), Path(r["judge_run"]))
            for r in state["runs"].values() if r["status"] == "done"}


def shrink_patch(patch: Path) -> list:
    """Leave the files over MAX_FILE_MB out of an oversized patch. Returns their names."""
    if not patch.is_file() or patch.stat().st_size <= MAX_PATCH_MB * 1e6:
        return []
    parts = re.split(rb"(?m)^(?=diff --git )", patch.read_bytes())
    dropped = [p for p in parts if len(p) > MAX_FILE_MB * 1e6]
    patch.write_bytes(b"".join(p for p in parts if len(p) <= MAX_FILE_MB * 1e6))
    return [f"{p.split(b' b/', 1)[1].splitlines()[0].decode(errors='replace')} ({len(p) / 1e6:.0f} MB in the patch)" for p in dropped]


def import_run(key: tuple, folders: tuple) -> str:
    model, prd, rep = key
    agent, judge = (RESULTS_ROOT / kind / model / f"{prd}-rep-{rep}" for kind in ("agent_runs", "judge_runs"))
    if agent.exists() or judge.exists():
        return "already there"
    skip = shutil.ignore_patterns("*transcript.jsonl")
    for src, dst in zip(folders, (agent, judge)):
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, symlinks=True, ignore=skip)
    for sub in sorted(judge.iterdir()):
        if sub.is_dir() and sub.name.startswith("judge_"):
            sub.rename(sub.with_name("judge-" + sub.name[len("judge_"):]))
    run = json.loads((agent / "run.json").read_text())
    for step in run["speckit"]["steps"]:
        events = (step.get("agent_run") or {}).pop("events", None)
        if events is not None:
            step["agent_run"]["events_removed"] = len(events)
    (agent / "run.json").write_text(json.dumps(run, indent=2))
    dropped = shrink_patch(agent / "agent.patch")
    if dropped:
        shrink_patch(judge / "materials" / "implementation.patch")
        (agent / "PATCH_NOTE.md").write_text("Left out of agent.patch here because of their size (the judges got the full patch): "
                                             + ", ".join(dropped) + ".\n")
    return "imported, patch shortened" if dropped else "imported"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("configs", nargs="+", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    runs = {}
    for c in args.configs:
        runs.update(finished(c.resolve()))
    todo = {k: v for k, v in runs.items() if not v[0].is_relative_to(RESULTS_ROOT)}
    print(f"{len(runs)} finished runs, {len(todo)} of them in outputs/")
    if args.dry_run:
        return
    with ThreadPoolExecutor(16) as pool:
        done = dict(zip(todo, pool.map(lambda kv: import_run(*kv), todo.items())))
    for what in sorted(set(done.values())):
        print(f"{what}: {sum(v == what for v in done.values())}" + ("  " + ", ".join("/".join(map(str, k)) for k, v in done.items() if v == what)
                                                                  if "shortened" in what else ""))


if __name__ == "__main__":
    main()
