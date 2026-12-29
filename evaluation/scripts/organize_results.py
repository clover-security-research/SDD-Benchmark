"""Copy finished run folders from outputs/ into results/ (the layout is in utils/organize_results.py).

The run scripts do this automatically at the end of every run; use this for runs made before that, or with
--no-organize. From the evaluation folder:

    python3 scripts/organize_results.py ../outputs/run_agent_with_speckit_and_llm_judge_on_prds/<run>-rep1-<timestamp> ...

Each argument is one repetition's run folder (the one holding results.json).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.organize_results import RESULTS_ROOT, organize_runs  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dirs", nargs="+", type=Path, help="run folders (each with a results.json)")
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT, help=f"default: {RESULTS_ROOT}")
    args = parser.parse_args()
    missing = [str(d) for d in args.run_dirs if not (d / "results.json").is_file()]
    if missing:
        sys.exit(f"ERROR: no results.json in: {', '.join(missing)}")
    organize_runs(args.run_dirs, args.results_root)


if __name__ == "__main__":
    main()
