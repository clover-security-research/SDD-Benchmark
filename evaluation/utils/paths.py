"""Where the scripts write their outputs.

ssd/outputs/                           (next to evaluation/, ignored by git)
    <script name>/<run name>/          everything one run of a script creates, including the agent
                                       and judge runs it starts, e.g.
                                       outputs/run_agent_and_llm_judge_on_prds/<config name>-<timestamp>/
                                           agent_runs/<sample>-<agent>-<timestamp>/
                                           judge_runs/<sample>-<timestamp>/
"""
from __future__ import annotations

import itertools
import os
import shutil
import stat
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent
OUTPUTS_DIR = EVAL_DIR.parent / "outputs"  # ssd/outputs/


def script_output_dir(script: str) -> Path:
    """outputs/<script name>/ for a script such as "run_llm_judge"."""
    return OUTPUTS_DIR / script


def new_run_dir(parent: Path, name: str) -> Path:
    """Create and return parent/name; if it already exists (e.g. two runs started in the same
    second), parent/name-2, name-3, ... Safe when several runs start at once."""
    parent.mkdir(parents=True, exist_ok=True)
    for n in itertools.count(1):
        path = parent / (name if n == 1 else f"{name}-{n}")
        try:
            path.mkdir()
            return path
        except FileExistsError:
            continue


def remove_tree(path: Path | str | None) -> bool:
    """Delete a folder an agent or judge wrote to, even where it made parts read-only (Go marks its
    module cache ~/go/pkg/mod read-only, and plain shutil.rmtree then silently leaves gigabytes
    behind). Never raises; prints a warning and returns False if anything is left."""
    if path is None or not os.path.lexists(path):
        return True

    def make_writable_and_retry(func, failed, _exc):
        for p in {os.path.dirname(failed), failed}:
            if os.path.isdir(p) and not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode | stat.S_IRWXU)
        func(failed)

    try:
        shutil.rmtree(path, onerror=make_writable_and_retry)
    except OSError as e:
        print(f"WARNING: could not fully delete {path}: {e}", file=sys.stderr, flush=True)
    if os.path.lexists(path):
        print(f"WARNING: {path} still exists after cleanup", file=sys.stderr, flush=True)
        return False
    return True
