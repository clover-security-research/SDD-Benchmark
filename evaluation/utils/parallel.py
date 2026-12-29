"""Run several PRDs at once (the scripts' --parallel N option).

Each PRD runs in its own thread, up to N at a time. Log lines from a PRD's thread (and from the
threads it starts, via start_thread) are prefixed with its label, e.g. "[2/3 gitea-0003-repo-sync]",
so interleaved output stays readable. With N = 1 everything runs in order, with no prefix.
"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

_local = threading.local()


def get_label() -> str:
    return getattr(_local, "label", "")


def set_label(label: str) -> None:
    _local.label = label


def labeled(msg: str) -> str:
    """msg with the current thread's PRD label in front (unchanged when there is no label)."""
    label = get_label()
    return f"[{label}] {msg}" if label else msg


def start_thread(target, *args, daemon: bool = False) -> threading.Thread:
    """Start a thread that keeps the caller's PRD label for its log lines."""
    label = get_label()

    def run():
        set_label(label)
        target(*args)

    thread = threading.Thread(target=run, daemon=daemon)
    thread.start()
    return thread


def run_parallel(items: list, fn, parallel: int, label_of) -> list:
    """Call fn(index, item) for every item, at most `parallel` at a time, and return the results
    in the items' order. label_of(index, item) names the item in log lines (parallel > 1 only).
    An exception raised by fn is re-raised here."""
    if parallel <= 1:
        return [fn(i, item) for i, item in enumerate(items)]

    def task(i, item):
        set_label(label_of(i, item))
        return fn(i, item)

    with ThreadPoolExecutor(max_workers=parallel) as pool:
        futures = [pool.submit(task, i, item) for i, item in enumerate(items)]
        return [f.result() for f in futures]


def parallel_arg(value: str) -> int:
    """argparse type for --parallel: a whole number >= 1."""
    n = int(value)
    if n < 1:
        raise ValueError("--parallel must be at least 1")
    return n
