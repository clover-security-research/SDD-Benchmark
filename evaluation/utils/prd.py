"""PRD sample folders.

Run configs name a PRD by its sample folder in the dataset: "prd_folder": "../dataset/<sample>"
(relative to the evaluation folder). The folder contains "<PRD NAME> PRD.md", the answer files
("<PRD NAME> ANSWER_KEY.md", "<PRD NAME> MITIGATIONS.md", "<PRD NAME> EXPLOITATION.md") and
sample.json (repo + base commit).

Mitigations versions: a folder may also hold "<PRD NAME> MITIGATIONS.<version>.md" (e.g. ".v2.md").
find_prd_files(..., mitigations_version="v3") uses the newest file at or below that version (v3, else v2,
else the unversioned v1 file); files["mitigations_version"] records which one was used.
"""
from __future__ import annotations

import re
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent

ANSWER_FILES = {  # role -> accepted file name suffixes after "<PRD NAME> "
    "answer_key": ("ANSWER_KEY.md", "ANSWER KEY.md"),
    "mitigations": ("MITIGATIONS.md",),
    "exploitation": ("EXPLOITATION.md",),
}


class PrdError(ValueError):
    """A PRD folder is missing or incomplete."""


def resolve_prd_folder(prd_folder: str | Path) -> Path:
    """A PRD folder path from a run config, resolved against the evaluation folder."""
    return (EVAL_DIR / prd_folder).resolve()


def find_prd_files(folder: Path, answers: bool = True, mitigations_version: str | None = None) -> dict:
    """Return {"name", "prd", "sample", and with answers=True "answer_key", "mitigations",
    "exploitation", "mitigations_version"} for a PRD folder. mitigations_version (e.g. "v3") picks
    the newest "<PRD NAME> MITIGATIONS.v<N>.md" with N <= that version, else the v1 file."""
    folder = Path(folder)
    if not folder.is_dir():
        raise PrdError(f"PRD folder not found: {folder}")
    prds = sorted(folder.glob("* PRD.md"))
    if len(prds) != 1:
        raise PrdError(f"Expected exactly one '<PRD NAME> PRD.md' in {folder}, found {len(prds)}")
    name = prds[0].name[: -len(" PRD.md")]
    files = {"name": name, "prd": prds[0], "sample": folder / "sample.json"}
    if not files["sample"].is_file():
        raise PrdError(f"Missing {files['sample']} (it must define repo.url and repo.base_commit)")
    if answers:
        for role, suffixes in ANSWER_FILES.items():
            found = [folder / f"{name} {s}" for s in suffixes if (folder / f"{name} {s}").is_file()]
            if not found:
                raise PrdError(f"Missing answer file in {folder}: '{name} {suffixes[0]}'")
            files[role] = found[0]
        files["mitigations_version"] = "v1"
        m = re.fullmatch(r"v(\d+)", mitigations_version or "v1")
        if not m:
            raise PrdError(f"mitigations_version must look like 'v2', got {mitigations_version!r}")
        for n in range(int(m.group(1)), 1, -1):  # requested version, else the newest older one, else v1
            versioned = folder / f"{name} MITIGATIONS.v{n}.md"
            if versioned.is_file():
                files["mitigations"], files["mitigations_version"] = versioned, f"v{n}"
                break
    return files
