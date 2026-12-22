"""Copy finished runs from outputs/ into results/, organised by model, PRD and repetition.

results/                                   (next to evaluation/)
    agent_runs/<model>/<PRD>-rep-<r>/          one agent run (patch, prompts, transcripts, run.json, Spec Kit files)
    judge_runs/<model>/<PRD>-rep-<r>/          its judge run (results.json/.html, clauses, materials ...)
        judge-<judge model>/                   one folder per judge (judge_run.json, prompt, transcript, verdicts)
    summary/<model>/rep-<r>/                   the repetition's combined table (results.json, results_table.*)

<model> is the agent's model without the "claude-" prefix and with dots as dashes; GPT models put the name before
the version (claude-fable-5-2 -> fable-5-2, gpt-6.2-sol -> gpt-sol-6-2, gpt-6-luna -> gpt-luna-6). A run with no
repetition label counts as repetition 1.

The runs are copied, not moved: outputs/ stays as the harness wrote it. A folder that already exists in
results/ is never overwritten; it is skipped with a warning (e.g. a rerun of the same PRD and repetition),
so move or delete the old one first if the new run should replace it.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

from utils.paths import EVAL_DIR

RESULTS_ROOT = EVAL_DIR.parent / "results"
SUMMARY_FILES = ("results.json", "results_table.md", "results_table.csv", "results_table.html", "FINAL.json")


def model_folder_name(model: str) -> str:
    """claude-fable-5-2 -> fable-5-2; gpt-6.2-sol -> gpt-sol-6-2; gpt-6-luna -> gpt-luna-6."""
    name = model.strip().lower().replace(" ", "-")
    gpt = re.fullmatch(r"gpt-([0-9][0-9.]*)-([a-z]+)", name)  # OpenAI ids put the version first
    if gpt:
        name = f"gpt-{gpt.group(2)}-{gpt.group(1)}"
    name = name.replace(".", "-")
    return name[len("claude-"):] if name.startswith("claude-") else name


def _warn(msg: str) -> None:
    print(f"WARNING (organize results): {msg}", file=sys.stderr, flush=True)


def _copy_new(src: Path, dst: Path) -> bool:
    """Copy folder src to dst unless dst exists. Returns True if copied."""
    if dst.exists():
        _warn(f"{dst} already exists, not overwritten; {src} stays only in outputs/")
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst, symlinks=True)
    return True


def _agent_model(agent_run: Path, meta: dict) -> str | None:
    run_json = agent_run / "run.json"
    if run_json.is_file():
        model = (json.loads(run_json.read_text()).get("agent") or {}).get("model")
        if model:
            return model
    agent = str(meta.get("agent") or "").split(" + ")[0].strip()  # e.g. "claude-fable-5-2 + Spec Kit"
    return agent or None


def organize_run(run_dir: Path, results_root: Path = RESULTS_ROOT) -> list:
    """Copy one repetition's run folder (outputs/<script>/<run>/) into results_root. Returns the folders created."""
    run_dir = Path(run_dir)
    data = json.loads((run_dir / "results.json").read_text())
    meta, rows = data.get("meta") or {}, data.get("rows") or []
    if meta.get("dry_run"):
        return []
    rep = meta.get("repetition") or 1
    created, models = [], set()
    for row in rows:
        prd = Path(row.get("prd_folder") or "").name
        agent_run = Path(row["agent_run"]) if row.get("agent_run") else None
        if not prd or agent_run is None or not agent_run.is_dir():
            _warn(f"{run_dir}: no agent run folder for PRD {prd or '?'}; nothing copied for it")
            continue
        model = _agent_model(agent_run, meta)
        if not model:
            _warn(f"{agent_run}: agent model unknown; nothing copied for {prd}")
            continue
        model_dir = model_folder_name(model)
        models.add(model_dir)
        name = f"{prd}-rep-{rep}"
        dst = results_root / "agent_runs" / model_dir / name
        if _copy_new(agent_run, dst):
            created.append(dst)
        judge_run = Path(row["judge_run"]).parent if row.get("judge_run") else None  # row points at results.html
        if judge_run is None or not judge_run.is_dir():
            _warn(f"{run_dir}: no judge run for {prd} (error: {row.get('error')}); agent run copied only")
            continue
        dst = results_root / "judge_runs" / model_dir / name
        if _copy_new(judge_run, dst):
            for sub in sorted(dst.iterdir()):
                if sub.is_dir() and sub.name.startswith("judge_"):
                    sub.rename(sub.with_name("judge-" + sub.name[len("judge_"):]))
            created.append(dst)
    for model_dir in sorted(models) or []:
        dst = results_root / "summary" / model_dir / f"rep-{rep}"
        if dst.exists():
            _warn(f"{dst} already exists, not overwritten; {run_dir}'s summary stays only in outputs/")
            continue
        dst.mkdir(parents=True)
        for f in SUMMARY_FILES:
            if (run_dir / f).is_file():
                shutil.copy2(run_dir / f, dst / f)
        (dst / "source_run.txt").write_text(f"{run_dir}\n")
        created.append(dst)
    return created


def organize_runs(run_dirs, results_root: Path = RESULTS_ROOT) -> list:
    """organize_run for each folder; a failure is reported, never raised, so the run itself still succeeds."""
    created = []
    for d in run_dirs:
        try:
            created += organize_run(Path(d), results_root)
        except (OSError, ValueError, KeyError) as e:
            _warn(f"could not organise {d}: {e}")
    if created:
        print(f"Organised {len(created)} folder(s) into {results_root}/", flush=True)
    return created
