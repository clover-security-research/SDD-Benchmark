"""Create a fresh, isolated checkout of a repo, optionally with a patch applied.

Each checkout is its own self-contained repository (not a `git worktree`, not a shared clone): the base
commit and its history are fetched into a fresh .git with no remote, no branches or tags and no alternates.
So every run has a private .git, parallel agents cannot see or change each other's branches, commits or
hooks, nothing newer than the base commit is visible, and git also works in containers an agent starts.

    from utils.apply_patch import create_patched_worktree, remove_worktree

    worktree = create_patched_worktree(repo, patch, worktrees_dir, name="gitea")
    ...
    remove_worktree(repo, worktree)

Knows nothing about tests.
"""
from __future__ import annotations

import datetime as dt
import subprocess
import time
import uuid
from pathlib import Path

from utils.parallel import labeled
from utils.paths import remove_tree

_START = time.time()


class PatchError(RuntimeError):
    """The repo is invalid, or the patch is missing or does not apply."""


SOURCE_MARKER = "ssd-source-repo"  # in the clone's .git: the source repo it was made from


def _log(msg: str) -> None:
    elapsed = int(time.time() - _START)
    print(f"[{elapsed // 60:02d}:{elapsed % 60:02d}] {labeled(msg)}", flush=True)


def _git(args: list, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise PatchError(f"git {' '.join(args)} failed:\n{result.stdout}{result.stderr}")
    return result


def create_patched_worktree(repo: Path, patch: Path | list | None, worktrees_dir: Path,
                            name: str = "worktree", ref: str = "HEAD") -> Path:
    """Create worktrees_dir/<name>-<timestamp>-<random>: a self-contained repository holding `ref` (default:
    the repo's HEAD commit) and its history, checked out detached, and apply the patch(es).

    Self-contained on purpose: no remote, no branches or tags, no alternates and no object newer than `ref`, so
    an agent can't merge upstream work (the source repo's branches are ahead of the base commit) and git works
    inside containers the agent starts (an alternates path into the host's repo doesn't exist there).
    Costs a copy of the history (grafana: ~1.8 GB, ~1 min). A SOURCE marker file records `repo` for removal.

    `patch` may be None, one patch path, or a list of patch paths applied in order.
    Empty patch files are skipped. Returns the worktree path. If any patch fails, the worktree
    is removed and PatchError raised.
    """
    repo = Path(repo).resolve()
    patches = [] if patch is None else [patch] if isinstance(patch, (str, Path)) else list(patch)
    patches = [Path(p).resolve() for p in patches]
    if _git(["rev-parse", "--git-dir"], cwd=repo, check=False).returncode != 0:
        raise PatchError(f"{repo} is not a git repository")
    for p in patches:
        if not p.is_file():
            raise PatchError(f"Patch file not found: {p}")

    worktrees_dir.mkdir(parents=True, exist_ok=True)
    # The random suffix keeps names unique when several runs create worktrees at the same moment.
    worktree = worktrees_dir / f"{name}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    commit = _git(["rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=repo).stdout.strip()
    _log(f"Creating isolated clone of {repo} at {ref} ({commit[:12]})")
    _git(["init", "--quiet", str(worktree)], cwd=worktrees_dir)
    (worktree / ".git" / SOURCE_MARKER).write_text(f"{repo}\n")
    try:
        _git(["fetch", "--quiet", "--no-tags", str(repo), commit], cwd=worktree)
        _git(["checkout", "--quiet", "--detach", commit], cwd=worktree)
        (worktree / ".git" / "FETCH_HEAD").unlink(missing_ok=True)
    except PatchError:
        remove_worktree(repo, worktree)
        raise
    _log(f"      {worktree}")

    if not patches:
        _log("No patch given, worktree is the unmodified repo")
        return worktree

    for i, p in enumerate(patches, 1):
        label = f"patch {i}/{len(patches)}" if len(patches) > 1 else "patch"
        if p.stat().st_size == 0:
            _log(f"Skipping empty {label} {p}")
            continue
        _log(f"Applying {label} {p}")
        check = _git(["apply", "--check", str(p)], cwd=worktree, check=False)
        if check.returncode != 0:
            remove_worktree(repo, worktree)
            raise PatchError(f"Patch does not apply cleanly: {p}\n{check.stderr}")
        _git(["apply", str(p)], cwd=worktree)
    changed = _git(["status", "--short"], cwd=worktree).stdout.strip().splitlines()
    _log(f"      {len(changed)} file(s) changed in the worktree")
    return worktree


def remove_worktree(repo: Path, worktree: Path) -> None:
    """Delete a checkout created by create_patched_worktree (its own clone, so just the folder).
    Only deletes folders made from `repo` (SOURCE marker; older shared clones: alternates into its store)."""
    worktree = Path(worktree)
    marker = worktree / ".git" / SOURCE_MARKER
    alternates = worktree / ".git" / "objects" / "info" / "alternates"
    source_objects = (Path(repo).resolve() / ".git" / "objects").resolve()
    ours = (marker.is_file() and marker.read_text().strip() == str(Path(repo).resolve())) or \
        (alternates.is_file() and str(source_objects) in alternates.read_text())
    if not ours:
        _log(f"Not removing {worktree}: not a clone of {repo}")
        return
    _log("Removing worktree")
    remove_tree(worktree)
