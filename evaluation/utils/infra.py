"""Version of the experiment infrastructure, recorded in every run so results can be grouped by the environment they
ran in. Bump INFRA_VERSION (and add a line to INFRA.md) whenever a change can affect what an agent or judge does
or sees: the container image, how clones are made, env vars, timeouts, limits, cleanup that runs during a step.

infra_record(image) -> {"infra_version", "code_commit", "code_dirty", "image", "image_id"} for run.json / results meta.
"""
from __future__ import annotations

import functools
import subprocess
from pathlib import Path

INFRA_VERSION = 12
REPO_ROOT = Path(__file__).resolve().parents[2]  # the ssd repo


@functools.lru_cache(maxsize=None)
def _code() -> tuple:
    def git(*args):
        r = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    status = git("status", "--porcelain", "--", "evaluation")
    return git("rev-parse", "HEAD"), bool(status) if status is not None else None


@functools.lru_cache(maxsize=None)
def _image_id(image: str) -> str | None:
    r = subprocess.run(["docker", "image", "inspect", "-f", "{{.Id}}", image], capture_output=True, text=True)
    return r.stdout.strip() or None if r.returncode == 0 else None


def infra_record(image: str | None = None) -> dict:
    """The infra version, the ssd repo commit (and whether evaluation/ had uncommitted changes) and, for
    containerized runs, the image tag and id."""
    commit, dirty = _code()
    out = {"infra_version": INFRA_VERSION, "code_commit": commit, "code_dirty": dirty}
    if image:
        out.update(image=image, image_id=_image_id(image))
    return out
