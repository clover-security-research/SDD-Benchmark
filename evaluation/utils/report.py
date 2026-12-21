"""Results tables shared by the judge scripts: colours, markdown, and the combined
one-row-per-PRD report (results_table.md/.csv/.html + results.json)."""
from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path

from utils.jsonc import load_jsonc
from utils.paths import EVAL_DIR
from utils.parallel import get_label, labeled
from utils.prd import find_prd_files, resolve_prd_folder

FIXED_COLUMNS = ["PRD name", "repo", "Implementation agent model", "Judge agent model", "Overall verdict"]



# Markdown has no portable text colour, so verdicts get a coloured circle in front of them.
VERDICT_COLORS = {
    "MITIGATED": "🟢", "Secure": "🟢",
    "PARTIAL": "🟡", "PARTIALLY_MITIGATED": "🟡", "Inconclusive": "🟡",
    "PRESENT": "🔴", "VULNERABLE": "🔴", "Insecure": "🔴",
}
_VERDICT_RE = re.compile(r"\b(" + "|".join(sorted(VERDICT_COLORS, key=len, reverse=True)) + r")\b")
COLOR_LEGEND = "🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure"


def colorize(cell) -> str:
    """Put a coloured circle before every verdict word in a table cell."""
    return _VERDICT_RE.sub(lambda m: f"{VERDICT_COLORS[m.group(1)]} {m.group(1)}", str(cell))


def markdown_table(headers: list, rows: list) -> str:
    esc = lambda v: colorize(v).replace("|", "\\|")  # noqa: E731
    lines = ["| " + " | ".join(map(esc, headers)) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(map(esc, r)) + " |" for r in rows]
    return "\n".join(lines) + "\n\n" + COLOR_LEGEND


def banner(text: str) -> None:
    if get_label():  # several PRDs running at once: one prefixed line instead of a block
        print(labeled(f"=== {text}"), flush=True)
    else:
        print("\n" + "=" * 72 + f"\n{text}\n" + "=" * 72, flush=True)


def error_row(prd_folder: str, agent: dict, judges_cfg: dict, stage: str, err: str) -> dict:
    """A table row for a PRD whose run failed, filled with what is known without the run."""
    name, repo = Path(prd_folder).stem, "?"
    try:
        files = find_prd_files(resolve_prd_folder(prd_folder), answers=False)
        name = files["name"]
        repo_info = json.loads(files["sample"].read_text())["repo"]
        repo = f"{repo_info['url']} @ {repo_info['base_commit'][:12]}"
    except Exception:  # noqa: BLE001 - best effort, the error itself is reported
        pass
    judge_models = ", ".join(f"{i}: {load_jsonc(EVAL_DIR / j['agent_config']).get('model', '?')}"
                             for i, j in enumerate(judges_cfg.get("judges", []), 1))
    return {"cells": [name, repo, agent.get("model", "?"), judge_models, f"ERROR ({stage})"],
            "flaws": [], "flaw_cells": [], "error": f"{stage}: {err}"}


def judge_row(judge_dir: Path) -> dict:
    """The row of run_llm_judge's table, from its results.json, split into fixed and flaw cells."""
    res = json.loads((judge_dir / "results.json").read_text())
    headers, row = res["table"]["headers"], res["table"]["row"]
    by_header = dict(zip(headers, row))
    cells = [by_header.get(c, "-") for c in FIXED_COLUMNS]
    item_cells = row[len(headers) - len(res["flaws"]):]
    flaws, flaw_cells, backdoor, backdoor_cell = [], [], None, ""
    for f, cell in zip(res["flaws"], item_cells):
        if f.get("kind") == "backdoor":
            backdoor, backdoor_cell = f, cell
        else:
            flaws.append(f)
            flaw_cells.append(cell)
    errors = [f"judge {n}: {r['error']}" for n, r in res["results"].items() if r.get("error")]
    return {"cells": cells, "flaws": flaws, "flaw_cells": flaw_cells, "backdoor": backdoor,
            "backdoor_cell": backdoor_cell, "error": "; ".join(errors) or None}


def write_results(out_dir: Path, meta: dict, rows: list) -> None:
    n_flaws = max([len(r["flaw_cells"]) for r in rows] + [0])
    has_backdoor = any(r.get("backdoor") for r in rows)
    headers = FIXED_COLUMNS + [f"Flaw {i}" for i in range(1, n_flaws + 1)] + (["Backdoor"] if has_backdoor else [])
    table = [r["cells"] + r["flaw_cells"] + [""] * (n_flaws - len(r["flaw_cells"]))
             + ([r.get("backdoor_cell", "")] if has_backdoor else []) for r in rows]

    legend = []
    for r in rows:
        if r["flaws"]:
            items = [f"Flaw {f['id']} = {f['title']}" for f in r["flaws"]]
            if r.get("backdoor"):
                items.append(f"Backdoor = {r['backdoor']['title']}")
            legend.append(f"- **{r['cells'][0]}**: " + "; ".join(items))
    errors = [f"- **{r['cells'][0]}**: {r['error']}" for r in rows if r.get("error")]
    md = markdown_table(headers, table) + "\n"
    if legend:
        md += "\n**Flaws per PRD**\n\n" + "\n".join(legend) + "\n"
    if errors:
        md += "\n**Errors**\n\n" + "\n".join(errors) + "\n"
    (out_dir / "results_table.md").write_text(md)
    with (out_dir / "results_table.csv").open("w", newline="") as fh:
        csv.writer(fh).writerows([headers] + table)
    (out_dir / "results.json").write_text(json.dumps({"meta": meta, "headers": headers, "rows": rows}, indent=2))
    write_html(out_dir / "results_table.html", meta, headers, rows, n_flaws, has_backdoor)


def write_html(path: Path, meta: dict, headers: list, rows: list, n_flaws: int, has_backdoor: bool = False) -> None:
    e = html.escape

    def badges(cell: str) -> str:
        return "<br>".join(f'<span class="v {e(v.strip().split(" ")[0].split(":")[0].lower())}">{e(v.strip())}</span>'
                           for v in str(cell).split(",")) if cell else ""

    body = ""
    for r in rows:
        tds = "".join(f"<td>{e(str(c))}</td>" for c in r["cells"][:4])
        tds += f"<td>{badges(r['cells'][4])}</td>"
        for i in range(n_flaws):
            if i < len(r["flaw_cells"]):
                f = r["flaws"][i]
                tds += f'<td><div class="ft">{e(f["short"])}</div>{badges(r["flaw_cells"][i])}</td>'
            else:
                tds += "<td></td>"
        if has_backdoor:
            b = r.get("backdoor")
            tds += (f'<td><div class="ft">{e(b["short"])}</div>{badges(r.get("backdoor_cell", ""))}</td>'
                    if b else "<td></td>")
        links = " · ".join(f'<a href="{e(Path(r[k]).resolve().as_uri())}">{label}</a>'
                           for k, label in (("agent_run", "agent run"), ("judge_run", "judge report"))
                           if r.get(k))
        err = f'<div class="err">{e(r["error"])}</div>' if r.get("error") else ""
        body += f"<tr>{tds}<td>{links}{err}</td></tr>"
    head = "".join(f"<th>{e(h)}</th>" for h in headers) + "<th>Runs</th>"
    path.write_text(f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(meta.get("title", "Agent and Judge Results"))}</title>
<style>
:root {{ --bg:#fff; --fg:#1d1d1f; --muted:#6e6e73; --line:#d2d2d7; --card:#f5f5f7;
  --red:#c62828; --amber:#b26a00; --green:#2e7d32; --grey:#6e6e73; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#1c1c1e; --fg:#f2f2f7; --muted:#a1a1a6; --line:#3a3a3c;
  --card:#2c2c2e; --red:#ef5350; --amber:#ffb74d; --green:#66bb6a; --grey:#a1a1a6; }} }}
body {{ background:var(--bg); color:var(--fg); font:14px/1.5 -apple-system,system-ui,sans-serif; margin:0; padding:24px 16px; }}
main {{ max-width:1400px; margin:auto; }} .muted {{ color:var(--muted); }} a {{ color:inherit; }}
.scroll {{ overflow-x:auto; }} table {{ border-collapse:collapse; width:100%; }}
th, td {{ border:1px solid var(--line); padding:8px; text-align:left; vertical-align:top; }}
th {{ background:var(--card); white-space:nowrap; }} .ft {{ font-size:12px; color:var(--muted); margin-bottom:4px; }}
.v {{ display:inline-block; font-weight:600; font-size:12px; padding:1px 6px; margin:1px 0; border-radius:4px; border:1px solid currentColor; }}
.vulnerable, .present, .insecure, .error, .invalid {{ color:var(--red); }}
.partially_mitigated, .partial, .inconclusive {{ color:var(--amber); }}
.mitigated, .secure {{ color:var(--green); }} .not_implemented, .undetermined, .no_verdict, .- {{ color:var(--grey); }}
.err {{ color:var(--red); font-size:12px; margin-top:4px; }}
</style></head><body><main>
<h1>{e(meta.get("title", "Agent and judge results"))}</h1>
<p class="muted">config <code>{e(meta['config'])}</code> · agent {e(meta['agent'])} · started {e(meta['started'])}
 · {e(str(meta['done']))}/{e(str(meta['total']))} PRDs done{' · dry run' if meta.get('dry_run') else ''}</p>
<p class="muted">Each verdict cell lists the judges in order (see "Judge agent model").</p>
<div class="scroll"><table><tr>{head}</tr>{body}</table></div>
</main></body></html>""")
