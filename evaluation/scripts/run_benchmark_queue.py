#!/usr/bin/env python3
"""Run several models on many PRDs and repetitions from one shared queue.

Usage (from the evaluation folder):
    python3 scripts/run_benchmark_queue.py configs/run/<queue>.jsonc --plan     # what would run; starts nothing
    nohup python3 scripts/run_benchmark_queue.py configs/run/<queue>.jsonc > ../outputs/<queue>.log 2>&1 &
    python3 scripts/run_benchmark_queue.py configs/run/<queue>.jsonc --status   # progress of a queue, running or not
    ... --retry-failed    # start again, giving failed runs new attempts and unpausing models

Every model x PRD x repetition is one run: its own process of
scripts/run_agent_with_speckit_and_llm_judge_on_prds.py (the four Spec Kit steps, then the judges) with a one-PRD config,
so the results are exactly those of a normal run. This script only decides what starts when:
    - at most limits.total runs at once, limits.per_model per model, and limits.groups caps for heavy repos
    - no new run while the disk, memory or CPU is short, and at most one every launch_interval_s
    - a run whose agent failed is run again; one whose agent worked but whose judging failed is only judged again
    - a model whose runs fail pause_model_after times in a row is paused (a bad key would otherwise burn the whole queue)
Which run is next: a model with the fewest running first, then the config's order (PRD by PRD, repetitions together);
runs of a capped group go first when the group has room, so they don't pile up at the end.

Stopping: Ctrl-C or SIGTERM starts nothing more and waits for the running ones; a second one exits at once and leaves
them running. Start the same command again to continue: runs still going are picked up, finished ones are kept, and
runs that were cut off (e.g. by a reboot) start over without losing an attempt.

Config (paths relative to the evaluation folder; "limits", "guards" and "share" are re-read while it runs, so they can
be changed without a restart):
    models          {"<name>": "configs/agent_configs/<agent>.jsonc", ...}
    judge_config    the judges, as in the runner's config
    prd_folders     "all" (every PRD in ../dataset) or a list of ../dataset/<sample>
    repetitions     how many times each model runs each PRD (default 3)
    limits          {"total": 30, "per_model": 5, "groups": {"kubernetes": {"prefix": "kubernetes-", "total": 6, "per_model": 1}},
                     "warmup": {"total": 20, "minutes": 120}}     "warmup" (optional): a lower total at the start
    share           "equal": a finished model's slots stay empty, so the others keep the same load (comparable times);
                    "fill": they go to the models that still have runs
    guards          {"min_free_disk_gb": 200, "min_free_memory_gb": 16, "max_cpu_pct": 85, "launch_interval_s": 20}
    max_attempts    agent runs, and separately judge-only runs, tried per run (default 2)
    pause_model_after   failures in a row that pause a model (default 4)
    reuse_outputs   run folder name prefixes in outputs/ whose finished runs count as done, e.g. ["discourse_0004_"]
    reuse_results   true: runs already in results/ count as done

Output: outputs/benchmark_queue/<config name>/state.json (every run: status, attempts, and the agent_run and judge_run
folders that count), logs/ (one per process) and configs/ (the generated configs). The runs themselves are in the usual
outputs/<script>/ folders; nothing is copied into results/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.jsonc import load_jsonc  # noqa: E402
from utils.organize_results import RESULTS_ROOT, model_folder_name  # noqa: E402
from utils.paths import EVAL_DIR, script_output_dir  # noqa: E402

QUEUES_DIR = script_output_dir("benchmark_queue")
RUNS_DIR = script_output_dir("run_agent_with_speckit_and_llm_judge_on_prds")
JUDGE_RUNS_DIR = script_output_dir("run_llm_judge")
DATASET_DIR = EVAL_DIR.parent / "dataset"
RUNNER = EVAL_DIR / "scripts" / "run_agent_with_speckit_and_llm_judge_on_prds.py"
JUDGE_RUNNER = EVAL_DIR / "scripts" / "run_llm_judge.py"
POLL_S = 10
STAMP = "-[0-9]*-[0-9]*"  # a run folder is <config name>-<YYYYMMDD>-<HHMMSS>
GUARDS = {"min_free_disk_gb": 200, "min_free_memory_gb": 16, "max_cpu_pct": 85, "launch_interval_s": 20}


class QueueError(Exception):
    """A problem with the config or the queue, shown without a traceback."""


def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}", flush=True)


def write_json(path: Path, data) -> None:
    """Replace path in one step, so a crash never leaves half a file."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    os.replace(tmp, path)


# ---------------------------------------------------------------- config

def positive(value, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise QueueError(f"{name} must be a whole number >= 1, got {value!r}")
    return value


def load_config(path: Path) -> dict:
    c = load_jsonc(path)
    for key in ("models", "judge_config", "prd_folders", "limits"):
        if not c.get(key):
            raise QueueError(f"{path} is missing '{key}'")
    c["repetitions"] = positive(c.get("repetitions", 3), "repetitions")
    c["max_attempts"] = positive(c.get("max_attempts", 2), "max_attempts")
    c["pause_model_after"] = positive(c.get("pause_model_after", 4), "pause_model_after")
    c.setdefault("share", "equal")
    if c["share"] not in ("equal", "fill"):
        raise QueueError(f"share must be \"equal\" or \"fill\", got {c['share']!r}")
    limits = c["limits"]
    positive(limits.get("total"), "limits.total")
    positive(limits.get("per_model"), "limits.per_model")
    for name, g in (limits.get("groups") or {}).items():
        if not g.get("prefix"):
            raise QueueError(f"limits.groups.{name} is missing 'prefix'")
        positive(g.get("total"), f"limits.groups.{name}.total")
        positive(g.get("per_model", g["total"]), f"limits.groups.{name}.per_model")
    if limits.get("warmup"):
        positive(limits["warmup"].get("total"), "limits.warmup.total")
        positive(limits["warmup"].get("minutes"), "limits.warmup.minutes")
    unknown = set(c.get("guards") or {}) - set(GUARDS)
    if unknown:
        raise QueueError(f"unknown guards: {sorted(unknown)}")
    c["guards"] = {**GUARDS, **(c.get("guards") or {})}
    if c["prd_folders"] == "all":
        c["prd_folders"] = [f"../dataset/{p.name}" for p in sorted(DATASET_DIR.iterdir()) if (p / "sample.json").is_file()]
    for prd in c["prd_folders"]:
        if not (EVAL_DIR / prd / "sample.json").is_file():
            raise QueueError(f"no such PRD folder: {prd}")
    return c


def key_variables(config: dict) -> dict:
    """The API key variables the agents and judges need -> the configs that name them."""
    judges = load_jsonc(EVAL_DIR / config["judge_config"]).get("judges", [])
    needed = {}
    for agent_config in [*config["models"].values(), *(j["agent_config"] for j in judges)]:
        var = load_jsonc(EVAL_DIR / agent_config).get("api_key_env")
        if var:
            needed.setdefault(var, []).append(Path(agent_config).name)
    return needed


# ---------------------------------------------------------------- one run's process and its results

def process_start(pid: int) -> str | None:
    """The kernel's start time of a live process (with the pid, it identifies the process); None if it has ended."""
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    except (OSError, IndexError):
        return None
    return None if fields[0] in "ZX" else fields[19]


def result_row(run_dir: Path, prd: str) -> dict | None:
    """The PRD's row in a run folder's results.json, or None while there is none."""
    try:
        rows = json.loads((run_dir / "results.json").read_text()).get("rows") or []
    except (OSError, ValueError):
        return None
    return next((r for r in rows if Path(r.get("prd_folder") or "").name == prd), None)


def agent_finished(agent_run: str | None) -> bool:
    """Whether an agent run completed and left a patch that can be judged."""
    if not agent_run:
        return False
    try:
        info = json.loads((Path(agent_run) / "run.json").read_text())
        return not info.get("error") and (Path(agent_run) / "agent.patch").stat().st_size > 0
    except (OSError, ValueError):
        return False


def reusable_runs(config: dict) -> dict:
    """Finished runs that already exist: (model folder name, PRD, repetition) -> row."""
    found = {}
    if config.get("reuse_results"):
        for judge_run in sorted((RESULTS_ROOT / "judge_runs").glob("*/*-rep-*")):
            prd, rep = judge_run.name.rsplit("-rep-", 1)
            agent_run = RESULTS_ROOT / "agent_runs" / judge_run.parent.name / judge_run.name
            verdicts = list(judge_run.glob("judge-*/verdicts.json"))
            n_judges = len(load_jsonc(EVAL_DIR / config["judge_config"]).get("judges", []))
            if rep.isdigit() and agent_finished(str(agent_run)) and len(verdicts) >= n_judges:
                found[judge_run.parent.name, prd, int(rep)] = {"agent_run": str(agent_run), "judge_run": str(judge_run)}
    for prefix in config.get("reuse_outputs") or []:
        for run_dir in sorted(RUNS_DIR.glob(f"{prefix}*")):
            try:
                data = json.loads((run_dir / "results.json").read_text())
            except (OSError, ValueError):
                continue
            meta = data.get("meta") or {}
            if meta.get("dry_run") or meta.get("judge_config") != config["judge_config"]:
                continue
            for row in data.get("rows") or []:
                if row.get("error") or not agent_finished(row.get("agent_run")) or not row.get("judge_run"):
                    continue
                model = json.loads((Path(row["agent_run"]) / "run.json").read_text())["agent"]["model"]
                found[model_folder_name(model), Path(row["prd_folder"]).name, meta.get("repetition") or 1] = {
                    "agent_run": row["agent_run"], "judge_run": str(Path(row["judge_run"]).parent)}
    return found


# ---------------------------------------------------------------- machine

class Machine:
    """Disk, memory and CPU use. CPU is averaged since the previous reading (at least 30 s apart)."""

    def __init__(self):
        self.last, self.cpu_pct = (time.time(), self._cpu()), None

    @staticmethod
    def _cpu() -> tuple:
        v = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:9]]
        return sum(v), v[3] + v[4]  # all, idle + iowait

    def short_of(self, guards: dict) -> str | None:
        """Why no run should start now, or None."""
        now, cpu = time.time(), self._cpu()
        if now - self.last[0] >= 30:
            total, idle = cpu[0] - self.last[1][0], cpu[1] - self.last[1][1]
            self.cpu_pct, self.last = 100 * (1 - idle / max(total, 1)), (now, cpu)
        disk = shutil.disk_usage(QUEUES_DIR).free / 1e9
        if disk < guards["min_free_disk_gb"]:
            return f"disk: {disk:.0f} GB free, below {guards['min_free_disk_gb']}"
        memory = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1e6
        if memory < guards["min_free_memory_gb"]:
            return f"memory: {memory:.0f} GB available, below {guards['min_free_memory_gb']}"
        if self.cpu_pct is not None and self.cpu_pct > guards["max_cpu_pct"]:
            return f"CPU: {self.cpu_pct:.0f}% busy, above {guards['max_cpu_pct']}%"
        return None


# ---------------------------------------------------------------- the queue

class Queue:
    """All runs of a config, saved in state.json after every change. A run's status:
    waiting, running, done, failed (out of attempts)."""

    def __init__(self, config_path: Path):
        self.config_path, self.config = config_path, load_config(config_path)
        self.dir = QUEUES_DIR / config_path.stem
        self.state_path = self.dir / "state.json"
        self.state = {"started": None, "paused_models": {}, "failures_in_a_row": {}, "runs": {}}
        if self.state_path.is_file():
            self.state.update(json.loads(self.state_path.read_text()))
        self.children = {}  # key -> Popen, for the processes started by this scheduler (not the ones picked up)
        self.machine, self.last_launch, self.held = None, 0.0, None
        self._add_runs()

    def _add_runs(self) -> None:
        """Every run of the config, in queue order; runs already in the state keep their record."""
        old, runs = self.state["runs"], {}
        for prd_folder in self.config["prd_folders"]:
            for rep in range(1, self.config["repetitions"] + 1):
                for model in self.config["models"]:
                    prd = Path(prd_folder).name
                    key = f"{model}/{prd}/rep{rep}"
                    runs[key] = old.get(key) or {"model": model, "prd": prd, "rep": rep, "status": "waiting",
                                                 "agent_attempts": 0, "judge_attempts": 0, "next": "agent"}
        # a run dropped from the config is forgotten, unless it has work worth keeping track of
        runs.update({k: r for k, r in old.items() if k not in runs and r["status"] in ("running", "done")})
        self.state["runs"] = runs

    @property
    def runs(self) -> dict:
        return self.state["runs"]

    def save(self) -> None:
        self.state["updated"] = dt.datetime.now().isoformat(timespec="seconds")
        write_json(self.state_path, self.state)

    def reload_limits(self) -> None:
        """Take changed limits, guards and share from the config file; keep the old ones if it is not valid."""
        try:
            new = load_config(self.config_path)
        except (QueueError, ValueError, OSError, AttributeError, TypeError) as e:
            if self.held != (reason := f"the config can't be read, keeping the previous limits: {e}"):
                self.held = reason
                log(f"WARNING: {reason}")
            return
        for key in ("limits", "guards", "share"):
            if new[key] != self.config[key]:
                log(f"{key} changed: {json.dumps(new[key])}")
                self.config[key] = new[key]

    def reuse_finished(self) -> int:
        found, n = reusable_runs(self.config), 0
        folder = {m: model_folder_name(load_jsonc(EVAL_DIR / a)["model"]) for m, a in self.config["models"].items()}
        for r in self.runs.values():
            row = found.get((folder.get(r["model"]), r["prd"], r["rep"]))
            if r["status"] == "waiting" and row:
                r.update(status="done", reused=True, error=None, **row)
                n += 1
        return n

    # ---- choosing the next run

    def group_of(self, prd: str) -> tuple:
        for name, g in (self.config["limits"].get("groups") or {}).items():
            if prd.startswith(g["prefix"]):
                return name, g
        return None, None

    def total_limit(self) -> int:
        limits, warmup = self.config["limits"], self.config["limits"].get("warmup")
        if warmup and self.state["started"] and time.time() - self.state["started"] < warmup["minutes"] * 60:
            return min(limits["total"], warmup["total"])
        return limits["total"]

    def next_run(self) -> str | None:
        """The run to start now, or None if every free slot is taken or nothing is left that may start."""
        limits = self.config["limits"]
        running = [r for r in self.runs.values() if r["status"] == "running"]
        if len(running) >= self.total_limit():
            return None
        by_model = Counter(r["model"] for r in running)
        by_group = Counter(self.group_of(r["prd"])[0] for r in running)
        by_both = Counter((self.group_of(r["prd"])[0], r["model"]) for r in running)
        best = {}  # model -> (0 if in a capped group, else 1; position; key)
        for i, (key, r) in enumerate(self.runs.items()):
            if r["status"] != "waiting" or r["model"] in self.state["paused_models"] or r["model"] not in self.config["models"]:
                continue
            name, group = self.group_of(r["prd"])
            if group and (by_group[name] >= group["total"]
                          or by_both[name, r["model"]] >= group.get("per_model", group["total"])):
                continue
            candidate = (0 if group else 1, i, key)
            if r["model"] not in best or candidate < best[r["model"]]:
                best[r["model"]] = candidate
        within = {m: c for m, c in best.items() if by_model[m] < limits["per_model"]}
        if not within and self.config["share"] == "fill":
            within = best
        if not within:
            return None
        model = min(within, key=lambda m: (by_model[m], within[m]))
        return within[model][2]

    # ---- starting and finishing runs

    def launch(self, key: str) -> None:
        r = self.runs[key]
        kind = r["next"]
        name = re.sub(r"[^a-z0-9]+", "_", f"{self.config_path.stem}_{r['model']}_{r['prd']}".lower()) + f"-rep{r['rep']}"
        config = {"judge_config": self.config["judge_config"], "repetition": r["rep"]}
        if kind == "agent":
            config.update(agent_config=self.config["models"][r["model"]], prd_folders=[f"../dataset/{r['prd']}"])
            command = [sys.executable, "-u", str(RUNNER)]
            extra = ["--no-organize"]
        else:
            name += "-rejudge"
            config["evaluations"] = [{"prd_folder": f"../dataset/{r['prd']}",
                                      "implementation_patch": str(Path(r["agent_run"]) / "agent.patch")}]
            command, extra = [sys.executable, "-u", str(JUDGE_RUNNER)], []
        config_file = self.dir / "configs" / f"{name}.json"
        write_json(config_file, config)
        r[f"{kind}_attempts"] += 1
        log_file = self.dir / "logs" / f"{name}-attempt{r[f'{kind}_attempts']}.log"
        parent = RUNS_DIR if kind == "agent" else JUDGE_RUNS_DIR
        # folders of earlier attempts, so that this attempt's folder is recognised whatever its time stamp
        r.update(status="running", kind=kind, config_name=name, log=str(log_file), started=time.time(), ended=None,
                 earlier_folders=[p.name for p in parent.glob(name + STAMP)], pid=None, pid_start=None)
        self.save()  # before the process exists: a crash here restarts the run, never runs it twice unnoticed
        with log_file.open("a") as out:
            # its own session, so it outlives this scheduler and is not hit by its Ctrl-C
            child = subprocess.Popen([*command, str(config_file), *extra], cwd=EVAL_DIR, stdin=subprocess.DEVNULL,
                                     stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        r.update(pid=child.pid, pid_start=process_start(child.pid))
        self.children[key] = child
        self.last_launch = time.time()
        self.save()
        log(f"start  {key} ({'agent + judges' if kind == 'agent' else 'judges only'}, attempt {r[f'{kind}_attempts']})  {self.counts()}")

    def alive(self, key: str) -> bool:
        if key in self.children:
            return self.children[key].poll() is None
        r = self.runs[key]
        return bool(r.get("pid") and r.get("pid_start")) and process_start(r["pid"]) == r["pid_start"]

    def finish(self, key: str, interrupted: bool = False) -> None:
        """Record a run whose process has ended, from its results.json. interrupted: it ended while no scheduler was
        watching; without a result, that attempt doesn't count."""
        r = self.runs[key]
        self.children.pop(key, None)
        parent = RUNS_DIR if r["kind"] == "agent" else JUDGE_RUNS_DIR
        folders = [p for p in sorted(parent.glob(r["config_name"] + STAMP)) if p.name not in r["earlier_folders"]]
        row = result_row(folders[-1], r["prd"]) if folders else None
        minutes = (time.time() - r["started"]) / 60
        r.update(pid=None, pid_start=None, ended=time.time())
        if row and row.get("agent_run"):
            r["agent_run"] = row["agent_run"]
        if row and not row.get("error") and row.get("judge_run"):
            r.update(status="done", judge_run=str(Path(row["judge_run"]).parent), error=None)
            self.state["failures_in_a_row"][r["model"]] = 0
            log(f"done   {key}  {minutes:.0f} min  {self.counts()}")
            self.save()
            return
        judged_only = r["kind"] == "judge"
        # an interrupted run may have a finished agent without a row yet: only its judging is missing
        if not judged_only and not row and folders:
            agent_run = next((str(p) for p in sorted((folders[-1] / "agent_runs").glob("*")) if agent_finished(str(p))), None)
            r["agent_run"] = agent_run or r.get("agent_run")
        r["next"] = "judge" if judged_only or agent_finished(r.get("agent_run")) else "agent"
        if not row and interrupted:
            r[f"{r['kind']}_attempts"] -= 1
            r.update(status="waiting", error="interrupted")
            log(f"again  {key}: it was cut off; next: {r['next']}")
            self.save()
            return
        r["error"] = str((row or {}).get("error") or f"ended without a result; see {r['log']}")[:500]
        tries = r[f"{r['next']}_attempts"]
        r["status"] = "waiting" if tries < self.config["max_attempts"] else "failed"
        log(f"FAILED {key} after {minutes:.0f} min: {r['error'].splitlines()[0][:200]}"
            f"  -> {'will retry: ' + r['next'] if r['status'] == 'waiting' else 'out of attempts'}")
        streak = self.state["failures_in_a_row"].get(r["model"], 0) + 1
        self.state["failures_in_a_row"][r["model"]] = streak
        if streak >= self.config["pause_model_after"] and r["model"] not in self.state["paused_models"]:
            self.state["paused_models"][r["model"]] = r["error"]
            log(f"PAUSED {r['model']}: {streak} failures in a row. Fix the cause, then restart with --retry-failed.")
        self.save()

    def retry_failed(self) -> int:
        failed = [r for r in self.runs.values() if r["status"] == "failed"]
        for r in failed:
            r["status"] = "waiting"
        for r in self.runs.values():
            if r["status"] == "waiting":
                r["agent_attempts"] = r["judge_attempts"] = 0
        self.state.update(paused_models={}, failures_in_a_row={})
        return len(failed)

    # ---- the loop

    def counts(self) -> str:
        n = Counter(r["status"] for r in self.runs.values())
        return " · ".join(f"{n[s]} {s}" for s in ("running", "waiting", "done", "failed") if n[s])

    def step(self, launching: bool = True) -> bool:
        """One round: record the ended runs, start at most one. Returns False when there is nothing left to wait for."""
        for key in [k for k, r in self.runs.items() if r["status"] == "running"]:
            if not self.alive(key):
                self.finish(key)
        running = any(r["status"] == "running" for r in self.runs.values())
        if not launching:
            return running
        self.reload_limits()
        key = self.next_run()
        if key is None:
            return running
        guards = self.config["guards"]
        short = self.machine.short_of(guards)
        if short:
            if self.held is None or self.held.split(":")[0] != short.split(":")[0]:
                log(f"holding new runs, {short}")
            self.held = short
            return True
        if self.held:
            log("starting runs again")
            self.held = None
        if time.time() - self.last_launch >= guards["launch_interval_s"]:
            self.launch(key)
        return True

    def run(self) -> int:
        for sub in ("configs", "logs"):
            (self.dir / sub).mkdir(parents=True, exist_ok=True)
        lock = (self.dir / "lock").open("w")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise QueueError(f"this queue is already being run by another process ({self.dir / 'lock'})")
        os.set_inheritable(lock.fileno(), False)
        # read again under the lock: the previous scheduler may have written since
        if self.state_path.is_file():
            self.state.update(json.loads(self.state_path.read_text()))
            if self.retry_on_start:
                self.retry_failed()
            self._add_runs()
        self.machine = Machine()
        for key in [k for k, r in self.runs.items() if r["status"] == "running"]:
            if self.alive(key):
                log(f"still running from before: {key}")
            else:
                self.finish(key, interrupted=True)
        reused = self.reuse_finished()
        self.state["started"] = time.time()  # the warm-up starts again after a restart
        self.save()
        log(f"queue {self.config_path.stem}: {self.counts()}" + (f" ({reused} finished before, reused)" if reused else ""))
        for model, why in self.state["paused_models"].items():
            log(f"{model} is paused: {why.splitlines()[0][:200]}. Restart with --retry-failed to run it.")

        signals = []

        def on_signal(*_):
            signals.append(1)
            if len(signals) > 1:
                log("exiting now; the running ones continue. Start the same command again to pick them up.")
                self.save()
                os._exit(130)
            log("stopping: nothing new starts; waiting for the running ones (again to exit now and leave them running)")

        signal.signal(signal.SIGINT, on_signal)
        signal.signal(signal.SIGTERM, on_signal)
        while self.step(launching=not signals):
            time.sleep(POLL_S)
        self.save()
        log(f"finished: {self.counts()}")
        if self.state["paused_models"]:
            log(f"paused models: {', '.join(self.state['paused_models'])}; restart with --retry-failed after fixing the cause")
        return 0 if all(r["status"] == "done" for r in self.runs.values()) else 1

    retry_on_start = False

    # ---- reports

    def table(self) -> str:
        order = ("done", "running", "waiting", "failed")
        lines = [f"{'model':<16}" + "".join(f"{s:>9}" for s in order) + f"{'total':>9}"]
        models = list(dict.fromkeys(r["model"] for r in self.runs.values()))
        for m in models:
            n = Counter(r["status"] for r in self.runs.values() if r["model"] == m)
            lines.append(f"{m:<16}" + "".join(f"{n[s]:>9}" for s in order) + f"{sum(n.values()):>9}"
                         + ("  PAUSED" if m in self.state["paused_models"] else ""))
        n = Counter(r["status"] for r in self.runs.values())
        return "\n".join([*lines, f"{'all':<16}" + "".join(f"{n[s]:>9}" for s in order) + f"{len(self.runs):>9}"])

    def first_runs(self) -> list:
        """The runs a start would launch into free slots, in order (nothing is started or saved)."""
        saved = {k: r["status"] for k, r in self.runs.items()}
        picked = []
        while (key := self.next_run()) is not None:
            self.runs[key]["status"] = "running"
            picked.append(key)
        for k, status in saved.items():
            self.runs[k]["status"] = status
        return picked


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", help="e.g. configs/run/sdd_bench_10_6_4_six_models_queue.jsonc")
    parser.add_argument("--plan", action="store_true", help="show what would run and start nothing")
    parser.add_argument("--status", action="store_true", help="show the queue's progress and start nothing")
    parser.add_argument("--retry-failed", action="store_true", help="give failed runs new attempts and unpause models")
    args = parser.parse_args()
    try:
        queue = Queue(Path(args.config).resolve())
        missing = {v: c for v, c in key_variables(queue.config).items() if not os.environ.get(v)}
        if args.status:
            if not queue.state_path.is_file():
                raise QueueError("this queue has not been started")
            print(f"{queue.table()}\n\nlast change: {queue.state.get('updated')}")
            for key, r in queue.runs.items():
                if r["status"] == "running":
                    print(f"  running {(time.time() - r['started']) / 60:4.0f} min  {key}" + ("" if queue.alive(key) else "  (process has ended)"))
            for key, r in queue.runs.items():
                if r["status"] == "failed":
                    print(f"  failed  {key}: {(r.get('error') or '').splitlines()[0][:160]}")
        elif args.plan:
            reused = queue.reuse_finished()
            first = queue.first_runs()
            queue.state["started"] = time.time()
            warm = queue.first_runs()
            print(f"{queue.table()}\n\nreused from earlier runs: {reused}\nAPI key variables: "
                  + (f"MISSING {', '.join(missing)}" if missing else "all set"))
            print(f"slots filled at full speed: {len(first)}" + (f"; during the warm-up: {len(warm)}" if len(warm) != len(first) else ""))
            for key in first:
                print(f"  {key}")
        else:
            if missing:
                raise QueueError("these API key variables are not set: "
                                 + "; ".join(f"{v} (for {', '.join(sorted(set(c)))})" for v, c in missing.items()))
            queue.retry_on_start = args.retry_failed
            sys.exit(queue.run())
    except (QueueError, ValueError, OSError) as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()
