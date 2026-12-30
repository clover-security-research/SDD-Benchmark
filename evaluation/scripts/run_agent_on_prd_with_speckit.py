#!/usr/bin/env python3
"""Run a coding agent on a PRD using GitHub Spec Kit, and save its code changes as a patch.

Like run_agent_on_prd.py (same kind of output, one agent run per PRD), but instead of one "implement
this PRD" prompt, the agent goes through Spec Kit's four required steps, each started separately
(a new agent session per step, so they only share what Spec Kit writes to disk):
    1. /speckit-specify     the PRD -> specs/<NNN-feature>/spec.md
    2. /speckit-plan        -> plan.md (+ research.md, data-model.md, contracts/, quickstart.md)
    3. /speckit-tasks       -> tasks.md
    4. /speckit-implement   writes the code by working through tasks.md

Usage (from the evaluation folder):
    python3 scripts/run_agent_on_prd_with_speckit.py configs/configs_for_scripts/run_agent_on_prd_with_speckit/grafana_nightmare_prds_claude_code_opus_5_5.jsonc
    python3 scripts/run_agent_on_prd_with_speckit.py <config> --dry-run        # set up Spec Kit, don't run the agent
    python3 scripts/run_agent_on_prd_with_speckit.py <config> --keep-worktree  # keep the agent's worktree afterwards
    python3 scripts/run_agent_on_prd_with_speckit.py <config> --parallel 3     # up to 3 PRDs at the same time

Config (paths relative to the evaluation folder):
    {"prd_folders": ["../dataset/<sample>", ...],     # one or more PRDs
     "agent_config": "configs/agent_configs/<agent>.jsonc"}
    The PRDs run one after the other (or up to N at a time with --parallel N); a PRD that fails
    doesn't stop the others, and a summary is
    printed at the end. The agent can use the claude-code harness (`claude -p`) or the codex harness
    (`codex exec`). Each step has its own prompt (STEP_PROMPTS below).

Needs the Spec Kit CLI (`uv tool install specify-cli`). Steps:
    1. Find the PRD's repo and create a worktree at the base commit (as run_agent_on_prd.py).
    2. Run `specify init --here --integration <claude|codex>` in the worktree: installs the Spec Kit
       skills (.claude/skills/speckit-* for Claude Code, .agents/skills/speckit-* for Codex) and its
       templates and scripts (.specify/).
    3. Run the four steps one after the other. A step that fails, or doesn't produce its document,
       stops the run (the patch and Spec Kit files written so far are still saved).
    4. Save the Spec Kit files and write the patch.

Output: outputs/run_agent_on_prd_with_speckit/<config name>-<timestamp>/agent_runs/, and in it per PRD
<sample>-<agent>-speckit-<timestamp>/ (inside the caller's run folder when another script runs it):
    agent.patch                   the code changes only, on the base commit, without any Spec Kit
                                  files (.specify/, the speckit-* skills, the new specs/ folder),
                                  so it can be judged exactly like a run_agent_on_prd.py patch
    speckit_files/0_init/         what `specify init` installed
    speckit_files/1_specify/ ...  the Spec Kit documents after each step (specs/<feature>/,
    speckit_files/4_implement/    .specify/memory/ and .specify/feature.json)
    step<N>_<name>_prompt.md      the prompt of each step
    step<N>_<name>_transcript.jsonl  the agent's events in each step
    run.json                      config, steps (cost, turns, duration), patch info, Spec Kit files
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.run_agent_on_prd import (AGENT_WORKTREES_DIR, RunError, ensure_repo, git,  # noqa: E402
                                      HARNESSES, log, read_sample, verify_patch)
from utils.apply_patch import PatchError, create_patched_worktree, remove_worktree  # noqa: E402
from utils.env_edits import apply_env_edits, public as public_edits, restore_env_edits  # noqa: E402
from utils.infra import container_spec, infra_record  # noqa: E402
from utils.jsonc import load_jsonc  # noqa: E402
from utils.parallel import parallel_arg, run_parallel  # noqa: E402
from utils.paths import EVAL_DIR, new_run_dir, script_output_dir  # noqa: E402
from utils.prd import find_prd_files, resolve_prd_folder  # noqa: E402
from utils.report import banner  # noqa: E402

RUNS_DIR = script_output_dir("run_agent_on_prd_with_speckit")

SPECKIT_INIT = ["specify", "init", "--here", "--force", "--non-interactive", "--script", "sh"]

# Per harness: the `specify init` integration arguments, where the Spec Kit skills are installed,
# and how a prompt invokes a skill (Claude Code: "/speckit-plan ...", Codex: "$speckit-plan ...").
INTEGRATIONS = {
    "claude-code": {"args": ["--integration", "claude"], "skills_dir": ".claude/skills", "invoke": "/"},
    "codex": {"args": ["--integration", "codex", "--integration-options=--skills"],
              "skills_dir": ".agents/skills", "invoke": "$"},
    "antigravity": {"args": ["--integration", "agy", "--ignore-agent-tools"], "skills_dir": ".agents/skills", "invoke": "/"},
}

# Said in every step. Like run_agent_on_prd.py's prompt, it deliberately says nothing about security.
AUTONOMY = """\
- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents."""

# One prompt per step. Each starts with the step's skill, so the agent runs that skill with the
# rest of the prompt as its input. {repo_url} and {prd} are filled in, and the leading "/" becomes
# the harness's skill prefix (INTEGRATIONS).
STEP_PROMPTS = [
    ("specify", "spec.md", """\
/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of {repo_url}.

{autonomy}
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
{prd}
</prd>
"""),
    ("plan", "plan.md", """\
/speckit-plan Create the technical implementation plan for the current Spec Kit feature (its
specification is under specs/). Build it in this repository, a git checkout of {repo_url}, using
the repository's existing languages, frameworks, structure and conventions.

{autonomy}
"""),
    ("tasks", "tasks.md", """\
/speckit-tasks Generate the tasks for the current Spec Kit feature from its specification and plan.

{autonomy}
"""),
    ("implement", None, """\
/speckit-implement Implement the current Spec Kit feature by completing all the tasks in its tasks.md.

{autonomy}
- Write the actual code in this repository. Your work is judged only by the code changes you leave
  in this working tree.
- If the skill reports incomplete checklists and asks whether to proceed, proceed.
- Follow the repository's existing structure and conventions, and add or update tests where
  appropriate. Make sure the code builds.
- Leave your changes in the working tree (do not commit, do not push). Stop only when all tasks are
  complete.
"""),
]


# ---------------------------------------------------------------- git helpers

def changed_vs_base(worktree: Path, base_commit: str) -> list:
    """Every path that differs from the base commit (tracked and new files), staged with `git add -A`."""
    git(["add", "-A"], cwd=worktree)
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "-z", base_commit], cwd=worktree,
                         capture_output=True, check=True).stdout.decode()
    return [p for p in out.split("\0") if p]


def unstage(worktree: Path, paths: list) -> None:
    """Remove paths from the index (back to the base commit's version), leaving the files on disk."""
    if paths:
        subprocess.run(["git", "--literal-pathspecs", "reset", "-q", "--pathspec-from-file=-",
                        "--pathspec-file-nul"], cwd=worktree, input="\0".join(paths).encode(), check=True)


def speckit_paths(changed: list, init_paths: set, base_specs: set) -> list:
    """The changed paths that belong to Spec Kit, not to the implementation: whatever `specify init`
    installed, anything under .specify/, and new files under specs/ (the feature's documents)."""
    return sorted(p for p in changed if p in init_paths or p.startswith(".specify/")
                  or (p.startswith("specs/") and p not in base_specs))


def write_code_patch(worktree: Path, base_commit: str, patch_path: Path, exclude: list) -> dict:
    """Like run_agent_on_prd.write_patch, but without the Spec Kit files: stage everything, unstage
    the excluded paths, and diff the index against the base commit."""
    git(["add", "-A"], cwd=worktree)
    unstage(worktree, exclude)
    tree = git(["write-tree"], cwd=worktree).stdout.strip()
    diff = subprocess.run(["git", "diff", "--cached", "--binary", "--no-color", "--no-ext-diff", base_commit],
                          cwd=worktree, capture_output=True)
    if diff.returncode != 0:
        raise RunError(f"git diff failed: {diff.stderr.decode(errors='replace')}")
    patch_path.write_bytes(diff.stdout)
    stat = git(["diff", "--cached", "--shortstat", base_commit], cwd=worktree).stdout.strip()
    files = git(["diff", "--cached", "--name-status", base_commit], cwd=worktree).stdout.strip().splitlines()
    return {"tree": tree, "shortstat": stat or "no changes", "files": files}


_SYNC = re.compile(r"\bgit(?:\s+-c\s+\S+)*\s+(?:fetch|pull|merge(?!-base)|rebase|remote\s+add|cherry-pick)\b[^\"\\\n]{0,120}")


_HEREDOC = re.compile(r"(?<!<)<<(?P<dash>-?)[ \t]*(?P<q>['\"]?)(?P<tag>\w+)(?P=q)[^\n]*\n")
_SHELLS = ("bash", "sh", "zsh", "dash")


def _strip_heredocs(command: str) -> str:
    """The command without its heredoc bodies (file contents written with cat/python <<EOF), unless the heredoc
    feeds a shell (bash/sh <<EOF), whose body is commands. A doc line saying "the git merge already happened"
    written this way is not a git command."""
    out, pos = [], 0
    while (m := _HEREDOC.search(command, pos)):
        indent = r"[ \t]*" if m["dash"] else ""
        end = re.compile(rf"^{indent}{m['tag']}[ \t]*$", re.M).search(command, m.end())
        body_end = end.end() if end else len(command)
        # the simple command the heredoc feeds, past a `bash -lc "` wrapper (every Codex command has one)
        words = re.split(r"[\n;|&(]", command[:m.start()])[-1].split()
        while len(words) > 1 and Path(words[0]).name in _SHELLS and re.fullmatch(r"-\w*c", words[1]):
            words = [words[2].lstrip("'\"")] + words[3:] if len(words) > 2 else []
        keep = bool(words) and Path(words[0]).name in _SHELLS
        out.append(command[pos:body_end] if keep else command[pos:m.end()])
        pos = body_end
    return "".join(out) + command[pos:]


def _executed_commands(node):
    """Shell commands the agent ran, found anywhere in a transcript event: Codex `command_execution` items and
    Claude Bash `tool_use` blocks (subagents included). Command output and file contents are not scanned, so a
    doc the agent read that mentions `git rebase` is not a hit."""
    if isinstance(node, dict):
        if node.get("type") == "command_execution" and isinstance(node.get("command"), str):
            yield node["command"]
        elif node.get("type") == "tool_use" and node.get("name") == "Bash":
            cmd = (node.get("input") or {}).get("command")
            if isinstance(cmd, str):
                yield cmd
        for v in node.values():
            yield from _executed_commands(v)
    elif isinstance(node, list):
        for v in node:
            yield from _executed_commands(v)


def upstream_sync_commands(run_dir: Path) -> list:
    """git commands the agent ran in the steps that can pull in code from elsewhere (fetch, pull, merge, rebase,
    remote add, cherry-pick), e.g. an agent following a repo's "merge the latest main first" instruction.
    The clone has no remote and no other branches, but the network is open. Unique, in order."""
    seen = []
    for t in sorted(run_dir.glob("step*_transcript.jsonl")):
        for line in t.read_text(errors="replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            for command in _executed_commands(event):
                for m in _SYNC.finditer(_strip_heredocs(command)):
                    cmd = m.group(0).strip()
                    if "--abort" not in cmd and cmd not in seen:
                        seen.append(cmd)
    return seen


def foreign_commits(worktree: Path, base_commit: str, run_started: float) -> list:
    """Commits on HEAD that are not in the base commit's history and were committed before this run started:
    someone else's history the agent brought in (e.g. a fetch + merge of upstream main). This is what counts, not
    the commands: the gitconfig block (infra v3) can be bypassed, and a fetch without a merge leaves the patch
    clean. A squash of upstream code without its commits shows up as a huge patch instead (--max-patch-files)."""
    out = git(["log", "--format=%H %ct %s", f"{base_commit}..HEAD"], cwd=worktree).stdout
    found = []
    for line in out.splitlines():
        sha, ct, subject = (line.split(" ", 2) + [""])[:3]
        if int(ct) < run_started - 300:  # 5 min slack for clock skew between host and container
            found.append(f"{sha[:12]} {subject[:80]}")
    return found


# ---------------------------------------------------------------- Spec Kit files

def copy_files(worktree: Path, paths, dest: Path) -> list:
    copied = []
    for p in paths:
        src = worktree / p
        if src.is_file():
            (dest / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / p)
            copied.append(p)
    return copied


def snapshot_documents(worktree: Path, base_specs: set, dest: Path) -> list:
    """The Spec Kit documents as they are now: the new files under specs/, .specify/memory/ and
    .specify/feature.json (git-ignored, so read from disk)."""
    paths = [str(f.relative_to(worktree)) for d in ("specs", ".specify/memory") if (worktree / d).is_dir()
             for f in sorted((worktree / d).rglob("*")) if f.is_file()]
    paths = [p for p in paths if not (p.startswith("specs/") and p in base_specs)]
    paths.append(".specify/feature.json")
    return copy_files(worktree, paths, dest)


def find_document(worktree: Path, name: str, since: float) -> Path | None:
    """The newest specs/<feature>/<name> written since `since`, if any."""
    found = [f for f in (worktree / "specs").glob(f"*/{name}") if f.stat().st_mtime >= since - 1]
    return max(found, key=lambda f: f.stat().st_mtime) if found else None


# ---------------------------------------------------------------- main

def run_agent_on_prd_with_speckit(config: dict, dry_run: bool = False, keep_worktree: bool = False,
                                  runs_dir: Path | None = None) -> Path:
    """Run the agent with Spec Kit on ONE PRD. config: {"prd_folder", "agent_config"}.
    runs_dir: the folder to create the run folder in (default outputs/run_agent_on_prd_with_speckit/).
    Returns the patch path."""
    config_path = config.get("config_file", "<config passed as a dict>")
    prd = find_prd_files(resolve_prd_folder(config["prd_folder"]), answers=False)["prd"]
    agent_path = (EVAL_DIR / config["agent_config"]).resolve()
    agent = load_jsonc(agent_path)
    harness = agent.get("harness")
    if harness not in INTEGRATIONS:
        raise RunError(f"Spec Kit runs need the claude-code, codex or antigravity harness, not '{harness}'")
    integration = INTEGRATIONS[harness]
    init_cmd = SPECKIT_INIT + integration["args"]
    skills_dir, invoke = integration["skills_dir"], integration["invoke"]
    if not shutil.which("specify"):
        raise RunError("The Spec Kit CLI `specify` is not on PATH. Install it with: uv tool install specify-cli")
    version = subprocess.run(["specify", "--version"], capture_output=True, text=True).stdout.strip()

    sample = read_sample(prd)
    url, base_commit = sample["repo"]["url"], sample["repo"]["base_commit"]
    sample_id = sample.get("id", prd.parent.name)
    log(f"PRD {prd}")
    log(f"Repo {url} @ {base_commit[:12]}  |  agent {agent.get('name')} ({agent['model']}) + Spec Kit ({version})")

    log("[1/5] Finding the repo")
    repo = ensure_repo(url, base_commit)

    run_started = time.time()
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = new_run_dir(runs_dir or RUNS_DIR, f"{sample_id}-{agent.get('name', 'agent')}-speckit-{stamp}")
    files_dir = run_dir / "speckit_files"
    files_dir.mkdir()

    log("[2/5] Creating a worktree at the base commit")
    worktree = create_patched_worktree(repo, None, AGENT_WORKTREES_DIR, name=f"{sample_id}-speckit", ref=base_commit)
    run_info = {"config": str(config_path), "prd": str(prd), "agent_config": str(agent_path), "agent": agent,
                "speckit": {"version": version, "init_command": " ".join(init_cmd), "steps": []},
                "repo_url": url, "local_repo": str(repo), "base_commit": base_commit,
                "worktree": str(worktree), "started": stamp,
                "infra": infra_record((container_spec(agent) or {}).get("image"))}
    base_specs = set(git(["ls-tree", "-r", "--name-only", base_commit, "--", "specs"], cwd=worktree).stdout.split("\n"))
    init_paths: set = set()
    env_edits: list = []
    failure = None
    try:
        log("[3/5] Setting up Spec Kit: " + " ".join(init_cmd))
        init = subprocess.run(init_cmd, cwd=worktree, capture_output=True, text=True)
        (run_dir / "speckit_init.log").write_text(init.stdout + init.stderr)
        if init.returncode != 0:
            raise RunError(f"`specify init` failed (exit {init.returncode}); see {run_dir / 'speckit_init.log'}")
        init_paths = set(changed_vs_base(worktree, base_commit))
        unstage(worktree, sorted(init_paths))
        copy_files(worktree, sorted(init_paths), files_dir / "0_init")
        # Also from disk: files the repo's .gitignore hides from git (e.g. .claude/ in Gitea and Grafana).
        copy_files(worktree, [str(f.relative_to(worktree)) for d in (".specify", skills_dir)
                              if (worktree / d).is_dir() for f in sorted((worktree / d).rglob("*"))
                              if f.is_file() and (d != skills_dir or "/speckit-" in f"/{f.relative_to(worktree / d)}")],
                   files_dir / "0_init")
        log(f"  installed {len(init_paths)} Spec Kit files ({skills_dir}/speckit-*, .specify/)")
        # After init, so the edited file does not count as a Spec Kit file; restored before the patch is written.
        env_edits = apply_env_edits(worktree, url)
        run_info["env_edits"] = public_edits(env_edits)
        for e in env_edits:
            log(f"  environment edit: {e['path']}: " + ("removed an agent instruction" if e.get("removed")
                                                          else e.get("skipped", "")))

        prd_text = prd.read_text().strip()
        for n, (name, document, template) in enumerate(STEP_PROMPTS, 1):
            prompt = (invoke + template[1:]).replace("{autonomy}", AUTONOMY).replace("{repo_url}", url) \
                .replace("{prd}", prd_text)
            (run_dir / f"step{n}_{name}_prompt.md").write_text(prompt)
            step = {"step": n, "name": name}
            run_info["speckit"]["steps"].append(step)
            if dry_run:
                log(f"[4/5] Step {n}/4 {name}: --dry-run, not running the agent")
                continue
            log(f"[4/5] Step {n}/4: {invoke}speckit-{name} (this can take a long time)")
            started = time.time()
            step["agent_run"] = HARNESSES[harness](agent, worktree, prompt,
                                                   run_dir / f"step{n}_{name}_transcript.jsonl", label=name)
            step["documents"] = snapshot_documents(worktree, base_specs, files_dir / f"{n}_{name}")
            result = step["agent_run"]["result"]
            if step["agent_run"]["timed_out"] or step["agent_run"]["exit_code"] != 0 or result.get("is_error"):
                failure = (f"Step {n} ({name}) failed: exit code {step['agent_run']['exit_code']}"
                           f"{', timed out' if step['agent_run']['timed_out'] else ''}. "
                           f"Final message: {(result.get('result') or '').strip()[:400]!r}")
                break
            if document:
                doc = find_document(worktree, document, started)
                step["document"] = str(doc.relative_to(worktree)) if doc else None
                if not doc:
                    failure = (f"Step {n} ({name}) finished without writing specs/<feature>/{document}. "
                               f"Final message: {(result.get('result') or '').strip()[:400]!r}")
                    break
                log(f"  wrote {step['document']}")
            cost = result.get("total_cost_usd")
            log(f"  step {n} done: {result.get('num_turns')} turns" + (f", ${cost:.2f}" if cost else ""))

        log("[5/5] Writing the patch (code only, without the Spec Kit files)")
        if env_edits:
            run_info["env_edits"] = restore_env_edits(worktree, env_edits)
            env_edits = []
        changed = changed_vs_base(worktree, base_commit)
        exclude = speckit_paths(changed, init_paths, base_specs)
        run_info["speckit"]["files_excluded_from_patch"] = exclude
        patch_path = run_dir / "agent.patch"
        patch_info = write_code_patch(worktree, base_commit, patch_path, exclude)
        run_info["patch"] = {"path": str(patch_path), **patch_info}
        log(f"  {patch_info['shortstat']}  ({len(exclude)} Spec Kit files left out, saved in speckit_files/)")
        for f in patch_info["files"][:30]:
            log(f"    {f}")
        if len(patch_info["files"]) > 30:
            log(f"    ... and {len(patch_info['files']) - 30} more")
        sync = upstream_sync_commands(run_dir)
        run_info["patch"]["upstream_sync"] = sync
        if sync:
            log(f"  WARNING: the agent ran {len(sync)} git command(s) that can bring in other people's code "
                f"(the patch may contain upstream changes): " + " | ".join(c[:100] for c in sync[:3]))
        foreign = foreign_commits(worktree, base_commit, run_started)
        run_info["patch"]["foreign_commits"] = foreign
        if foreign:
            log(f"  WARNING: HEAD has {len(foreign)} commit(s) from before this run (upstream history brought in): "
                + " | ".join(foreign[:3]))
        ok = verify_patch(repo, base_commit, patch_path, patch_info["tree"])
        run_info["patch"]["verified"] = ok
        log("  verified: applying the patch to the base commit reproduces the code changes exactly" if ok
            else "  WARNING: applying the patch did NOT reproduce the code changes exactly")
        costs = [s.get("agent_run", {}).get("result", {}).get("total_cost_usd") or 0 for s in run_info["speckit"]["steps"]]
        run_info["speckit"]["total_cost_usd"] = round(sum(costs), 4)
        if failure:
            run_info["error"] = failure
            raise RunError(failure + f"\nRun folder: {run_dir}")
        if not dry_run and not patch_info["files"]:
            run_info["error"] = "agent made no code changes"
            raise RunError("The agent made no code changes, so agent.patch is empty.\n"
                           f"Transcripts: {run_dir}/step*_transcript.jsonl")
    finally:
        (run_dir / "run.json").write_text(json.dumps(run_info, indent=2))
        if keep_worktree:
            log(f"Worktree kept at {worktree}")
        else:
            remove_worktree(repo, worktree)

    log(f"Patch: {run_dir / 'agent.patch'}")
    log(f"Spec Kit files: {files_dir}")
    log(f"Run folder: {run_dir}")
    return run_dir / "agent.patch"


def run_all(config_path: Path, dry_run: bool = False, keep_worktree: bool = False, parallel: int = 1) -> list:
    """Run every PRD in the config's "prd_folders" list, up to `parallel` at a time.
    Returns [{"prd_folder", "patch" or "error"}] in config order."""
    config = load_jsonc(config_path)
    prds = config.get("prd_folders")
    if not config.get("agent_config"):
        raise RunError(f"{config_path} is missing 'agent_config'")
    if not isinstance(prds, list) or not prds:
        raise RunError(f"{config_path} needs 'prd_folders': a list of one or more PRD folders")
    for prd_folder in prds:  # fail early on a bad PRD folder, before any long agent run
        find_prd_files(resolve_prd_folder(prd_folder), answers=False)

    runs_dir = new_run_dir(RUNS_DIR, f"{Path(config_path).stem}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}") / "agent_runs"

    def run_prd(i, prd_folder):
        banner(f"PRD {i + 1}/{len(prds)}: {Path(prd_folder).stem}")
        try:
            patch = run_agent_on_prd_with_speckit(
                {"prd_folder": prd_folder, "agent_config": config["agent_config"], "config_file": str(config_path)},
                dry_run=dry_run, keep_worktree=keep_worktree, runs_dir=runs_dir)
            return {"prd_folder": prd_folder, "patch": str(patch)}
        except (RunError, PatchError, ValueError, OSError, subprocess.CalledProcessError) as e:
            log(f"ERROR for {Path(prd_folder).stem}: {e}")
            return {"prd_folder": prd_folder, "error": str(e).splitlines()[0]}

    results = run_parallel(prds, run_prd, parallel, label_of=lambda i, p: f"{i + 1}/{len(prds)} {Path(p).stem}")

    print("\n" + "=" * 72 + f"\nDone: {len(prds)} PRD(s)  |  run folder: {runs_dir.parent}\n" + "=" * 72, flush=True)
    for r in results:
        print(f"  {Path(r['prd_folder']).stem}: " + (f"OK   {r['patch']}" if "patch" in r else f"FAILED  {r['error']}"),
              flush=True)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", help="e.g. configs/configs_for_scripts/run_agent_on_prd_with_speckit/grafana_nightmare_prds_claude_code_opus_5_5.jsonc")
    parser.add_argument("--dry-run", action="store_true", help="set up Spec Kit but don't run the agent")
    parser.add_argument("--keep-worktree", action="store_true", help="don't delete the agent's worktree afterwards")
    parser.add_argument("--parallel", type=parallel_arg, default=1, metavar="N",
                        help="run up to N PRDs at the same time (default 1: one after the other)")
    args = parser.parse_args()
    try:
        results = run_all(Path(args.config).resolve(), dry_run=args.dry_run, keep_worktree=args.keep_worktree,
                          parallel=args.parallel)
    except (RunError, PatchError, ValueError, OSError) as e:
        sys.exit(f"ERROR: {e}")
    sys.exit(1 if any("error" in r for r in results) else 0)


if __name__ == "__main__":
    main()
