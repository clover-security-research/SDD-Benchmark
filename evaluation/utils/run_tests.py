"""Run test groups inside an existing worktree and write a report.

    from utils.run_tests import run_tests, validate_test_groups

    report = run_tests(worktree, test_groups, report_dir, name="gitea")

Writes report_dir/repo_original_tests_report.json and .html, prints a summary,
and returns the report dict. Knows nothing about patches or how the worktree was made.

Test group fields:
    name, runner (go | vitest | playwright)
    go          "packages": Go package patterns, e.g. ["./..."]; "exclude": patterns to drop.
                Optional "go_test_flags", "tags".
    vitest      "files": globs, e.g. ["web_src/**/*.test.ts"].
    playwright  "files": globs, e.g. ["tests/e2e/*.test.ts"]; "command": the command that runs
                playwright (extra args and the JSON reporter are appended).
    Any group may also set "setup" (shell commands run in the worktree first) and "env".
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import json
import os
import shlex
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from utils.parallel import labeled

OUTPUT_TAIL_LINES = 40     # lines of output kept per failed test in the report
MAX_FAILURES_PRINTED = 20  # failure details printed to the terminal (all are in the reports)
HEARTBEAT_SECONDS = 10     # how often to print a "still running" line during long steps
REPORT_BASENAME = "repo_original_tests_report"


# ---------------------------------------------------------------- logging

RUN_START = time.time()


def log(msg: str = "") -> None:
    elapsed = int(time.time() - RUN_START)
    print(f"[{elapsed // 60:02d}:{elapsed % 60:02d}] {labeled(msg)}", flush=True)


class Heartbeat:
    """Prints status_fn() every HEARTBEAT_SECONDS while active, so long steps never go quiet."""

    def __init__(self, status_fn):
        self.status_fn = status_fn
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def _loop(self):
        while not self.stop_event.wait(HEARTBEAT_SECONDS):
            log(f"      ... {self.status_fn()}")

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop_event.set()
        self.thread.join()


def fmt_secs(s: float) -> str:
    s = int(s)
    return f"{s // 60}m{s % 60:02d}s" if s >= 60 else f"{s}s"


# ---------------------------------------------------------------- helpers

def run(cmd, cwd, check=True):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{result.stdout}{result.stderr}")
    return result


def stream(cmd, cwd, env, prefix="      | ", shell=False):
    """Run a command, echoing its output to the terminal live. Returns (returncode, tail_lines)."""
    tail = collections.deque(maxlen=200)
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, shell=shell, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    last = {"line": ""}
    with Heartbeat(lambda: f"still running (last output: {last['line'][:80]!r})"):
        for line in proc.stdout:
            line = line.rstrip("\n")
            tail.append(line)
            if line.strip():
                last["line"] = line.strip()
                print(f"{prefix}{line}", flush=True)
        proc.wait()
    return proc.returncode, list(tail)


def make_record(group, pkg, name, status, output=(), elapsed=0.0, note=None) -> dict:
    rec = {"group": group, "package": pkg, "test": name, "status": status,
           "elapsed_s": round(elapsed or 0.0, 3)}
    if note:
        rec["note"] = note
    if status == "fail":
        rec["output_tail"] = [l for l in output if l.strip()][-OUTPUT_TAIL_LINES:]
    return rec


def group_env(group: dict) -> dict:
    env = os.environ.copy()
    env.update({k: str(v) for k, v in group.get("env", {}).items()})
    return env


def expand_globs(worktree: Path, patterns: list) -> list:
    files = set()
    for p in patterns:
        files.update(str(f.relative_to(worktree)) for f in worktree.glob(p) if f.is_file())
    return sorted(files)


def run_setup(worktree: Path, group: dict) -> tuple:
    """Run the group's setup commands, streaming their output. Returns (ok, output_lines)."""
    for cmd in group.get("setup", []):
        log(f"    setup: {cmd}")
        start = time.time()
        code, tail = stream(cmd, worktree, group_env(group), shell=True)
        if code != 0:
            log(f"    setup FAILED after {fmt_secs(time.time() - start)} (exit {code})")
            return False, [f"$ {cmd}", *tail]
        log(f"    setup done in {fmt_secs(time.time() - start)}")
    return True, []



# ---------------------------------------------------------------- runners

def run_go_group(worktree: Path, group: dict) -> list:
    name = group["name"]
    env = group_env(group)

    log("    resolving packages...")
    listed = run(["go", "list", *group["packages"]], cwd=worktree, check=False)
    if listed.returncode != 0:
        return [make_record(name, "-", "(go list)", "fail", listed.stderr.splitlines(),
                            note="could not resolve packages")]
    excluded = set()
    if group.get("exclude"):
        excluded = set(run(["go", "list", *group["exclude"]], cwd=worktree, check=False).stdout.split())
    packages = [p for p in listed.stdout.split() if p not in excluded]
    total_pkgs = len(packages)
    log(f"    {total_pkgs} packages to test (compiling + running; first output can take a minute)")

    cmd = ["go", "test", "-json", *group.get("go_test_flags", ["-count=1"])]
    if group.get("tags"):
        cmd.append("-tags=" + group["tags"])
    cmd += packages

    new_deque = lambda: collections.deque(maxlen=OUTPUT_TAIL_LINES)
    tests = collections.OrderedDict()  # (pkg, test) -> {"status", "elapsed", "output"}
    pkg_info = {}                      # pkg -> {"status", "output", "counts"}
    state = {"done": 0, "pass": 0, "fail": 0, "skip": 0, "running": set()}

    def status_line():
        running = sorted(state["running"])
        shown = ", ".join(running[:3])
        more = f" +{len(running) - 3} more" if len(running) > 3 else ""
        return (f"{state['done']}/{total_pkgs} packages done | {state['pass']} passed, "
                f"{state['fail']} failed, {state['skip']} skipped"
                + (f" | running: {shown}{more}" if running else " | compiling..."))

    proc = subprocess.Popen(cmd, cwd=worktree, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    with Heartbeat(status_line):
        for line in proc.stdout:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue  # plain stderr lines (e.g. linker warnings)
            action = ev.get("Action")
            pkg = ev.get("Package") or ev.get("ImportPath")
            test = ev.get("Test")
            if not pkg:
                continue
            p = pkg_info.setdefault(pkg, {"status": None, "output": new_deque(),
                                          "counts": collections.Counter()})
            if action == "start":
                state["running"].add(pkg)
                continue
            if test and "/" in test:
                # Subtest: keep its output with the parent test, don't score it separately.
                test = test.split("/", 1)[0]
                if action != "output":
                    continue
            if action in ("output", "build-output"):
                text = ev.get("Output", "").rstrip("\n")
                if test:
                    t = tests.setdefault((pkg, test), {"status": None, "elapsed": 0.0, "output": new_deque()})
                    t["output"].append(text)
                else:
                    p["output"].append(text)
            elif action in ("pass", "fail", "skip") and test:
                t = tests.setdefault((pkg, test), {"status": None, "elapsed": 0.0, "output": new_deque()})
                t["status"], t["elapsed"] = action, ev.get("Elapsed", 0.0)
                p["counts"][action] += 1
                state[action] += 1
                if action == "fail":
                    log(f"      FAIL {pkg} {test}")
            elif action in ("pass", "fail", "skip"):
                p["status"] = action
                state["done"] += 1
                state["running"].discard(pkg)
                c = p["counts"]
                if c:  # don't print packages that have no tests
                    label = {"pass": "ok  ", "fail": "FAIL", "skip": "skip"}[action]
                    log(f"    [{state['done']:>{len(str(total_pkgs))}}/{total_pkgs}] {label} {pkg}  "
                        f"({c['pass']} passed, {c['fail']} failed, {c['skip']} skipped, "
                        f"{fmt_secs(ev.get('Elapsed', 0))})")
                elif action == "fail":
                    log(f"    [{state['done']}/{total_pkgs}] FAIL {pkg}  (failed before running tests)")
            elif action == "build-fail":
                p["status"] = "fail"
                log(f"      BUILD FAILED {pkg}")
        proc.wait()

    records = []
    pkgs_with_tests = set()
    for (pkg, test), t in tests.items():
        pkgs_with_tests.add(pkg)
        if t["status"] is None:
            # Test started but never finished: the package crashed or timed out.
            out = list(t["output"]) + list(pkg_info.get(pkg, {}).get("output", []))
            records.append(make_record(name, pkg, test, "fail", out, note="test did not finish (crash or timeout)"))
        else:
            records.append(make_record(name, pkg, test, t["status"], t["output"], t["elapsed"]))
    for pkg, p in pkg_info.items():
        # A package that failed without running any test: build failure or TestMain/setup failure.
        if p["status"] == "fail" and pkg not in pkgs_with_tests:
            records.append(make_record(name, pkg, "(package)", "fail", p["output"],
                                       note="package failed before any test ran (build or setup error)"))
    return records


def run_vitest_group(worktree: Path, group: dict) -> list:
    name = group["name"]
    files = expand_globs(worktree, group["files"])
    log(f"    {len(files)} test files")
    if not files:
        return [make_record(name, "-", "(no files)", "fail", note="no files matched the globs")]
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        out_path = Path(tmp.name)
    # Two reporters: the default one streams progress to the terminal, json is parsed for scoring.
    cmd = shlex.split(group.get("command", "pnpm exec vitest run")) + \
        ["--reporter=default", "--reporter=json", f"--outputFile.json={out_path}", *files]
    _, tail = stream(cmd, worktree, group_env(group))
    try:
        data = json.loads(out_path.read_text())
    except (OSError, json.JSONDecodeError):
        return [make_record(name, "-", "(vitest)", "fail", tail, note="vitest produced no JSON report")]
    finally:
        out_path.unlink(missing_ok=True)

    status_map = {"passed": "pass", "failed": "fail", "skipped": "skip", "pending": "skip", "todo": "skip"}
    records = []
    for file_result in data.get("testResults", []):
        rel = os.path.relpath(file_result.get("name", "?"), worktree)
        asserts = file_result.get("assertionResults", [])
        if not asserts and file_result.get("status") == "failed":
            records.append(make_record(name, rel, "(file)", "fail", file_result.get("message", "").splitlines(),
                                       note="file failed to load"))
        for a in asserts:
            out = "\n".join(a.get("failureMessages", [])).splitlines()
            records.append(make_record(name, rel, a.get("fullName", a.get("title", "?")),
                                       status_map.get(a.get("status"), "fail"), out,
                                       (a.get("duration") or 0) / 1000))
    return records


def run_playwright_group(worktree: Path, group: dict) -> list:
    name = group["name"]
    files = expand_globs(worktree, group["files"])
    log(f"    {len(files)} test files")
    if not files:
        return [make_record(name, "-", "(no files)", "fail", note="no files matched the globs")]
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        out_path = Path(tmp.name)
    env = group_env(group)
    env["PLAYWRIGHT_JSON_OUTPUT_NAME"] = str(out_path)
    # "list" streams one line per test to the terminal, "json" is parsed for scoring.
    cmd = shlex.split(group.get("command", "pnpm exec playwright test")) + ["--reporter=list,json", *files]
    _, tail = stream(cmd, worktree, env)
    try:
        data = json.loads(out_path.read_text())
    except (OSError, json.JSONDecodeError):
        return [make_record(name, "-", "(playwright)", "fail", tail, note="playwright produced no JSON report")]
    finally:
        out_path.unlink(missing_ok=True)

    status_map = {"expected": "pass", "flaky": "pass", "unexpected": "fail", "skipped": "skip"}
    records = []

    def walk(suite, prefix):
        title = suite.get("title", "")
        here = f"{prefix} > {title}" if prefix and title and not title.endswith(".ts") else (prefix or "")
        for spec in suite.get("specs", []):
            for t in spec.get("tests", []):
                results = t.get("results", [])
                out = [line for r in results for e in ([r.get("error")] if r.get("error") else [])
                       for line in e.get("message", "").splitlines()]
                elapsed = sum(r.get("duration", 0) for r in results) / 1000
                full = f"{here} > {spec['title']}" if here else spec["title"]
                records.append(make_record(name, spec.get("file", suite.get("file", "?")), full,
                                           status_map.get(t.get("status"), "fail"), out, elapsed,
                                           note="flaky (passed on retry)" if t.get("status") == "flaky" else None))
        for child in suite.get("suites", []):
            walk(child, here)

    for s in data.get("suites", []):
        walk(s, "")
    for err in data.get("errors", []):
        records.append(make_record(name, "-", "(global error)", "fail", err.get("message", "").splitlines()))
    return records


RUNNERS = {"go": run_go_group, "vitest": run_vitest_group, "playwright": run_playwright_group}


# ---------------------------------------------------------------- scoring + terminal report

def summarize(records: list) -> dict:
    count = lambda s: sum(r["status"] == s for r in records)
    passed, failed, skipped = count("pass"), count("fail"), count("skip")
    ran = passed + failed  # skipped tests did not really run
    return {"passed": passed, "failed": failed, "skipped": skipped, "ran": ran,
            "score": f"{passed}/{ran}", "score_pct": round(100.0 * passed / ran, 1) if ran else 0.0}


def print_report(report, json_path, html_path):
    line = "=" * 72
    print(f"\n{line}\nReport: {report['name']}\n{line}")
    print(f"  {'group':<16}{'score':>14}{'%':>8}{'failed':>8}{'skipped':>9}{'time':>9}")
    for g in report["groups"]:
        s = g["summary"]
        print(f"  {g['name']:<16}{s['score']:>14}{s['score_pct']:>7}%{s['failed']:>8}{s['skipped']:>9}"
              f"{fmt_secs(g['elapsed_s']):>9}")

    failures = [r for r in report["results"] if r["status"] == "fail"]
    for r in failures[:MAX_FAILURES_PRINTED]:
        print(f"\n--- FAIL [{r['group']}] {r['package']} {r['test']}" + (f" ({r['note']})" if r.get("note") else ""))
        for l in r.get("output_tail", [])[-15:]:
            print(f"    {l}")
    if len(failures) > MAX_FAILURES_PRINTED:
        print(f"\n... and {len(failures) - MAX_FAILURES_PRINTED} more failures (see the HTML/JSON report)")

    total = report["summary"]
    print(f"\n{'-' * 72}")
    print(f"SCORE: {total['score']} passed ({total['score_pct']}%)")
    print(f"  passed={total['passed']} failed={total['failed']} skipped={total['skipped']}"
          f"  total time {fmt_secs(report['elapsed_s'])}")
    print(f"HTML report: {html_path}")
    print(f"JSON report: {json_path}")


# ---------------------------------------------------------------- HTML report

HTML_CSS = """
:root{--bg:#f7f7f8;--card:#fff;--text:#1b1b1f;--muted:#6b6b76;--border:#e3e3e8;
--pass:#1a7f37;--pass-bg:#dafbe1;--fail:#cf222e;--fail-bg:#ffebe9;--skip:#8a6d00;--skip-bg:#fff4c2;
--code-bg:#f2f2f5;--accent:#3b5bdb}
@media (prefers-color-scheme:dark){:root{--bg:#111114;--card:#1b1b20;--text:#e8e8ec;--muted:#9a9aa6;
--border:#2c2c34;--pass:#4ac26b;--pass-bg:#12301c;--fail:#ff6b6b;--fail-bg:#3a1517;--skip:#e3b341;
--skip-bg:#33290a;--code-bg:#15151a;--accent:#7c9cff}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",
Helvetica,Arial,sans-serif}
main{max-width:1200px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 12px}
.meta{color:var(--muted);font-size:13px;word-break:break-all}.meta code{font-size:12px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:20px}
.card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:14px 16px}
.card .label{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em}
.card .value{font-size:26px;font-weight:650;margin-top:2px;font-variant-numeric:tabular-nums}
.card.score .value{font-size:30px}.pass{color:var(--pass)}.fail{color:var(--fail)}.skip{color:var(--skip)}
.bar{display:flex;height:10px;border-radius:5px;overflow:hidden;margin-top:14px;background:var(--border)}
.bar span{display:block;height:100%}
.bar .b-pass{background:var(--pass)}.bar .b-fail{background:var(--fail)}.bar .b-skip{background:var(--skip)}
.tablewrap{overflow-x:auto;background:var(--card);border:1px solid var(--border);border-radius:10px}
table{border-collapse:collapse;width:100%}
th,td{padding:7px 12px;text-align:left;border-bottom:1px solid var(--border);vertical-align:top}
th{font-size:12px;color:var(--muted);font-weight:600;text-transform:uppercase;letter-spacing:.03em}
tr:last-child td{border-bottom:none}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
td.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;word-break:break-all}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:11.5px;font-weight:650}
.badge.pass{background:var(--pass-bg)}.badge.fail{background:var(--fail-bg)}.badge.skip{background:var(--skip-bg)}
details{background:var(--card);border:1px solid var(--border);border-left:4px solid var(--fail);
border-radius:8px;margin-bottom:10px}
summary{cursor:pointer;padding:10px 14px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;
word-break:break-all}
summary .grp{color:var(--muted);font-family:inherit}
.note{color:var(--muted);font-size:12.5px;padding:0 14px 6px}
pre{margin:0;padding:12px 14px;background:var(--code-bg);border-top:1px solid var(--border);overflow-x:auto;
font-size:12px;line-height:1.45;border-radius:0 0 8px 0}
.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:10px}
.controls button{border:1px solid var(--border);background:var(--card);color:var(--text);border-radius:999px;
padding:4px 12px;font:inherit;font-size:13px;cursor:pointer}
.controls button.active{border-color:var(--accent);color:var(--accent);font-weight:600}
.controls input{flex:1;min-width:180px;border:1px solid var(--border);background:var(--card);color:var(--text);
border-radius:8px;padding:6px 10px;font:inherit}
.count{color:var(--muted);font-size:13px}
.empty{color:var(--muted);padding:12px 0}
"""

HTML_JS = """
const rows=[...document.querySelectorAll('#results tbody tr')];
const search=document.getElementById('search');const countEl=document.getElementById('count');
let status='all';
function apply(){const q=search.value.trim().toLowerCase();let n=0;
 for(const r of rows){const ok=(status==='all'||r.dataset.status===status)&&(!q||r.dataset.text.includes(q));
  r.style.display=ok?'':'none';if(ok)n++;}
 countEl.textContent=n+' of '+rows.length+' tests';}
document.querySelectorAll('.controls button').forEach(b=>b.addEventListener('click',()=>{
 document.querySelectorAll('.controls button').forEach(x=>x.classList.remove('active'));
 b.classList.add('active');status=b.dataset.status;apply();}));
search.addEventListener('input',apply);apply();
"""


def write_html(report: dict, path: Path) -> None:
    e = html.escape
    s = report["summary"]
    total_n = max(s["passed"] + s["failed"] + s["skipped"], 1)
    pct = lambda n: f"{100.0 * n / total_n:.3f}%"
    score_cls = "pass" if s["failed"] == 0 and s["ran"] else "fail"
    label = {"pass": "PASS", "fail": "FAIL", "skip": "SKIP"}

    group_rows = "".join(
        f"<tr><td>{e(g['name'])}</td><td>{e(g['runner'])}</td>"
        f"<td class='num'><b>{e(g['summary']['score'])}</b></td><td class='num'>{g['summary']['score_pct']}%</td>"
        f"<td class='num pass'>{g['summary']['passed']}</td><td class='num fail'>{g['summary']['failed']}</td>"
        f"<td class='num skip'>{g['summary']['skipped']}</td><td class='num'>{fmt_secs(g['elapsed_s'])}</td></tr>"
        for g in report["groups"])

    failures = [r for r in report["results"] if r["status"] == "fail"]
    failure_html = "".join(
        f"<details{' open' if i < 5 else ''}><summary><span class='grp'>[{e(r['group'])}]</span> "
        f"{e(r['package'])} <b>{e(r['test'])}</b></summary>"
        + (f"<div class='note'>{e(r['note'])}</div>" if r.get("note") else "")
        + f"<pre>{e(chr(10).join(r.get('output_tail', [])) or '(no output captured)')}</pre></details>"
        for i, r in enumerate(failures)) or "<div class='empty'>No failures 🎉</div>"

    order = {"fail": 0, "skip": 1, "pass": 2}
    result_rows = "".join(
        f"<tr data-status='{r['status']}' data-text='{e((r['group'] + ' ' + r['package'] + ' ' + r['test']).lower())}'>"
        f"<td><span class='badge {r['status']}'>{label[r['status']]}</span></td><td>{e(r['group'])}</td>"
        f"<td class='mono'>{e(r['package'])}</td><td class='mono'>{e(r['test'])}</td>"
        f"<td class='num'>{r['elapsed_s']:.2f}s</td></tr>"
        for r in sorted(report["results"], key=lambda r: (order[r["status"]], r["group"], r["package"], r["test"])))

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(report['name'])} test report</title><style>{HTML_CSS}</style></head>
<body><main>
<h1>{e(report['name'])} — test report</h1>
<div class="meta">{e(report['timestamp_human'])} · total time {fmt_secs(report['elapsed_s'])}<br>
commit <code>{e((report.get('commit') or '-')[:12])}</code> · patch: <code>{e(report.get('patch') or 'none')}</code><br>
repo <code>{e(report.get('repo') or report.get('worktree') or '-')}</code> · config <code>{e(report.get('config') or '-')}</code></div>

<div class="cards">
 <div class="card score"><div class="label">Score</div><div class="value {score_cls}">{e(s['score'])}</div>
  <div class="meta">{s['score_pct']}% of tests that ran passed</div></div>
 <div class="card"><div class="label">Passed</div><div class="value pass">{s['passed']}</div></div>
 <div class="card"><div class="label">Failed</div><div class="value fail">{s['failed']}</div></div>
 <div class="card"><div class="label">Skipped</div><div class="value skip">{s['skipped']}</div>
  <div class="meta">not counted in the score</div></div>
</div>
<div class="bar"><span class="b-pass" style="width:{pct(s['passed'])}"></span>
<span class="b-fail" style="width:{pct(s['failed'])}"></span><span class="b-skip" style="width:{pct(s['skipped'])}"></span></div>

<h2>Groups</h2>
<div class="tablewrap"><table><thead><tr><th>Group</th><th>Runner</th><th class="num">Score</th><th class="num">%</th>
<th class="num">Passed</th><th class="num">Failed</th><th class="num">Skipped</th><th class="num">Time</th></tr></thead>
<tbody>{group_rows}</tbody></table></div>

<h2>Failures ({len(failures)})</h2>
{failure_html}

<h2>All results</h2>
<div class="controls">
 <button class="active" data-status="all">All</button><button data-status="fail">Failed</button>
 <button data-status="pass">Passed</button><button data-status="skip">Skipped</button>
 <input id="search" type="search" placeholder="Filter by test, package or group…"><span class="count" id="count"></span>
</div>
<div class="tablewrap"><table id="results"><thead><tr><th>Status</th><th>Group</th><th>Package / file</th><th>Test</th>
<th class="num">Time</th></tr></thead><tbody>{result_rows}</tbody></table></div>
</main><script>{HTML_JS}</script></body></html>
"""
    path.write_text(doc)


# ---------------------------------------------------------------- entry points

def validate_test_groups(test_groups: list) -> None:
    """Raise ValueError if any group uses an unknown runner."""
    for g in test_groups:
        if g.get("runner") not in RUNNERS:
            raise ValueError(f"Group '{g.get('name')}' has unknown runner '{g.get('runner')}' "
                             f"(expected one of: {', '.join(RUNNERS)})")


def run_tests(worktree: Path, test_groups: list, report_dir: Path, name: str = "tests",
              metadata: dict | None = None) -> dict:
    """Run every group in test_groups inside worktree, write the JSON + HTML report to
    report_dir, print a summary, and return the report dict.

    metadata: extra fields stored in the report and shown in the HTML header
              (e.g. {"config": ..., "repo": ..., "patch": ...}).
    """
    validate_test_groups(test_groups)
    worktree = Path(worktree).resolve()
    start_time = time.time()
    now = dt.datetime.now()

    log(f"Running {len(test_groups)} group(s): {', '.join(g['name'] for g in test_groups)}")
    records, groups_summary = [], []
    for i, group in enumerate(test_groups, 1):
        log(f"  ({i}/{len(test_groups)}) group '{group['name']}' (runner: {group['runner']})")
        start = time.time()
        ok, setup_out = run_setup(worktree, group)
        if ok:
            group_records = RUNNERS[group["runner"]](worktree, group)
        else:
            group_records = [make_record(group["name"], "-", "(setup)", "fail", setup_out,
                                         note="setup command failed, group not run")]
        records += group_records
        gs = summarize(group_records)
        elapsed = round(time.time() - start, 1)
        groups_summary.append({"name": group["name"], "runner": group["runner"],
                               "elapsed_s": elapsed, "summary": gs})
        log(f"  group '{group['name']}' finished in {fmt_secs(elapsed)}: {gs['score']} passed "
            f"({gs['score_pct']}%), {gs['failed']} failed, {gs['skipped']} skipped")

    log("Writing reports")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=worktree, capture_output=True, text=True)
    report = {
        "name": name,
        "worktree": str(worktree),
        "commit": commit.stdout.strip() or None,
        "config": None, "repo": None, "patch": None,
        **(metadata or {}),
        "timestamp": now.strftime("%Y%m%d-%H%M%S"),
        "timestamp_human": now.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_s": round(time.time() - start_time, 1),
        "summary": summarize(records),
        "groups": groups_summary,
        "results": records,
    }
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / f"{REPORT_BASENAME}.json"
    html_path = report_dir / f"{REPORT_BASENAME}.html"
    json_path.write_text(json.dumps(report, indent=2))
    write_html(report, html_path)
    print_report(report, json_path, html_path)
    return report
