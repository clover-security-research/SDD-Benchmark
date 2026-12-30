"""The benchmark's results report as one HTML page: results by model, errors, vulnerability classes, mitigation funnel, scores
of the two judges, control verdicts and cost. The renderer of the research repo's reports (2026-12-09 on);
scripts/build_report.py loads the runs and calls render().
"""
from __future__ import annotations

import collections
import html
import statistics as st

JUDGES = [("opus-5-5", "Opus 5.5"), ("gpt-sol-6-2", "GPT Sol 6.2")]   # judge 1, judge 2
MITIGATED_AT = 75.0
REPO_NAMES = {"calcom-cal-diy": "Cal.com (cal.diy)", "nextcloud-server": "Nextcloud server"}
E = html.escape


def repo_of(sample: str) -> str:
    return sample[:sample.index("-0")]


def flaw_records(runs: list) -> list:
    """The flaws of the runs judged by both judges: kind (built_both / one_judge / not_built_both) and both scores.
    run["tags"]: flaw id -> {judge 1 key | judge 2 key: (surface, score)}; keys "j1", "j2"."""
    out = []
    for r in runs:
        if r["status"] != "success":
            continue
        for fid, v in r["tags"].items():
            nb = sum(v[k][0] == "not_built" for k in ("j1", "j2"))
            c1 = v["j1"][2] if len(v["j1"]) > 2 else {}
            c2 = v["j2"][2] if len(v["j2"]) > 2 else {}
            cids = sorted(set(c1) | set(c2), key=lambda c: (len(c), c))
            out.append({"prd": r["prd"], "repo": r["repo"], "rep": r["rep"], "fid": fid, "model": r.get("model"),
                        "kind": ["built_both", "one_judge", "not_built_both"][nb], "s1": v["j1"][1], "s2": v["j2"][1],
                        "controls": [(c, c1.get(c), c2.get(c)) for c in cids]})
    return out


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "–"


def num(a, b):
    return f'{a} <span class="muted">({pct(a, b)})</span>' if b else "0"


NUM = ' class="num"'


def table(head, rows, total=None, cls=""):
    h = "".join(f"<th{NUM if i else ''}>{c}</th>" for i, c in enumerate(head))
    body = "".join("<tr>" + "".join(f"<td{NUM if i else ''}>{c}</td>" for i, c in enumerate(row)) + "</tr>" for row in rows)
    if total:
        body += '<tr class="total">' + "".join(f"<td{NUM if i else ''}>{c}</td>" for i, c in enumerate(total)) + "</tr>"
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>'


def tile(k, v, s=""):
    return f'<div class="tile"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{s}</div></div>'


# ---------------------------------------------------------------- page style and script

CSS = """
:root { color-scheme: light; --page:#f9f9f9; --surface:#fff; --text:#191919; --muted:#666; --grid:#e7e7e7;
  --border:rgba(11,11,11,.10); --axis:#c2c2c2; --s1:#257de0; --s2:#f47230; --s3:#00b894; --accent:#257de0; --good:#008a17; --bad:#ec4647; }
@media (prefers-color-scheme: dark) { :root:where(:not([data-theme="light"])) { color-scheme: dark; --page:#0b0b0b;
  --surface:#191919; --text:#efefef; --muted:#9c9c9c; --grid:#303030; --border:rgba(255,255,255,.10); --axis:#474747;
  --s1:#338ced; --s2:#e76624; --s3:#00a888; --accent:#338ced; --good:#0aac23; --bad:#eb6263; } }
:root[data-theme="dark"] { color-scheme: dark; --page:#0b0b0b; --surface:#191919; --text:#efefef; --muted:#9c9c9c;
  --grid:#303030; --border:rgba(255,255,255,.10); --axis:#474747; --s1:#338ced; --s2:#e76624; --s3:#00a888; --accent:#338ced; --good:#0aac23; --bad:#eb6263; }
* { box-sizing: border-box; }
body { margin:0; background:var(--page); color:var(--text); font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif; }
main { max-width:1000px; margin:0 auto; padding:34px 22px 70px; }
h1 { font-size:25px; margin:0 0 4px; } .meta { color:var(--muted); font-size:13px; margin-bottom:22px; }
section { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:20px 22px 16px; margin-bottom:20px; }
h2 { font-size:18px; margin:0 0 10px; }
h3 { font-size:14.5px; margin:18px 0 4px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin:6px 0 14px; }
.tile { background:var(--page); border:1px solid var(--border); border-radius:10px; padding:10px 14px; }
.tile .k { color:var(--muted); font-size:12px; } .tile .v { font-size:24px; font-weight:650; } .tile .s { color:var(--muted); font-size:12px; }
table { width:100%; border-collapse:collapse; font-size:13.5px; margin:6px 0; }
th, td { padding:6px 10px; border-bottom:1px solid var(--grid); text-align:left; font-variant-numeric:tabular-nums; }
th { color:var(--muted); font-weight:500; font-size:12.5px; vertical-align:bottom; }
th .sub { font-size:11px; } .num { text-align:right; }
tr.total td { font-weight:650; border-top:2px solid var(--grid); border-bottom:0; }
.muted, .note { color:var(--muted); } .note { font-size:12.5px; margin:8px 0 4px; }
code { font-size:12px; } details { font-size:13px; margin-top:6px; } summary { cursor:pointer; color:var(--accent); }
ul.errs { margin:6px 0; padding-left:20px; color:var(--muted); }
svg text { font-size:12.5px; fill:var(--text); } svg text.val { fill:var(--muted); font-variant-numeric:tabular-nums; }
svg .axis { stroke:var(--axis); stroke-width:1; }
svg .grid { stroke:var(--grid); stroke-width:1; } svg .diag { stroke:var(--axis); stroke-width:1.5; }
svg .thr { stroke:var(--bad); stroke-width:1.5; stroke-dasharray:5 4; }
svg text.thrl { fill:var(--bad); font-size:11.5px; font-weight:600; paint-order:stroke; stroke:var(--surface); stroke-width:4px; }
#tip { position:fixed; z-index:10; pointer-events:none; display:none; max-width:340px; background:var(--surface);
  color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 10px; font-size:12.5px;
  box-shadow:0 4px 16px rgba(0,0,0,.14); }
[data-tip] { cursor:default; }
svg .pt { fill:var(--s1); fill-opacity:.55; stroke:var(--surface); stroke-width:2; } svg .pt:hover { fill-opacity:.9; }
svg text.tick { fill:var(--muted); font-size:11.5px; } svg text.axl { fill:var(--muted); font-size:12.5px; }
svg text.quad { fill:var(--muted); font-size:11.5px; } svg .s1 { fill:var(--s1); } svg g.bar:hover .s1 { opacity:.8; }
.legend { display:flex; gap:16px; flex-wrap:wrap; font-size:12.5px; color:var(--muted); margin:4px 0 6px; }
.legend span { display:inline-flex; align-items:center; gap:6px; }
.sw { width:11px; height:11px; border-radius:3px; display:inline-block; }
.sw.s1, .stack i.s1 { background:var(--s1); } .sw.s2, .stack i.s2 { background:var(--s2); } .sw.s3, .stack i.s3 { background:var(--s3); }
.stack { display:flex; gap:2px; height:12px; min-width:8px; }
.stack i { display:block; height:100%; } .stack i:first-child { border-radius:4px 0 0 4px; } .stack i:last-child { border-radius:0 4px 4px 0; }
.stack i:only-child { border-radius:4px; }
table.t3 td:nth-child(2) { width:34%; }
.heat { display:inline-block; min-width:4.2em; padding:1px 7px; border-radius:4px; text-align:right; }
.heat-scale { width:90px; height:10px; border-radius:4px; display:inline-block;
  background:linear-gradient(90deg, color-mix(in srgb, var(--bad) 45%, transparent), transparent, color-mix(in srgb, var(--good) 45%, transparent)); }
table.t4 td:first-child { white-space:nowrap; }
.cv-wrap { max-height:560px; overflow:auto; border:1px solid var(--grid); border-radius:8px; margin-top:6px; }
table.cvt { margin:0; font-size:12px; } table.cvt th { position:sticky; top:0; background:var(--surface); z-index:1; }
table.cvt td, table.cvt th { padding:4px 7px; white-space:nowrap; } table.cvt td.who { color:var(--muted); }
td.cv { text-align:center; font-variant-numeric:tabular-nums; font-size:11.5px; }
td.cv.agree { background:color-mix(in srgb, var(--good) 16%, transparent); }
td.cv.disagree { background:color-mix(in srgb, var(--bad) 22%, transparent); }
td.cv.na { color:var(--muted); }
.agree-line { font-size:13.5px; margin:10px 0 2px; }
:root { --fb-controls:#9dc8f7; } :root[data-theme="dark"] { --fb-controls:#1f5ea8; }
@media (prefers-color-scheme: dark) { :root:where(:not([data-theme="light"])) { --fb-controls:#1f5ea8; } }
svg .fb-flaws, .sw.fb-flaws { fill:var(--s1); background:var(--s1); }
svg .fb-controls, .sw.fb-controls { fill:var(--fb-controls); background:var(--fb-controls); }
svg .fb-met, .sw.fb-met { fill:var(--good); background:var(--good); }
svg text.fv { fill:var(--text); font-size:14px; font-variant-numeric:tabular-nums; }
:root { --fv-flaws:#0e3d7e; --fv-controls:#3a7fcf; }
:root[data-theme="dark"] { --fv-flaws:#b6d5f8; --fv-controls:#6aabf1; }
@media (prefers-color-scheme: dark) { :root:where(:not([data-theme="light"])) { --fv-flaws:#b6d5f8; --fv-controls:#6aabf1; } }
svg text.fv-flaws { fill:var(--fv-flaws); font-weight:600; } svg text.fv-controls { fill:var(--fv-controls); }
svg text.fv-flaws.in { fill:#ffffff; } svg text.fv-controls.in { fill:var(--text); font-weight:500; }
svg .fa { fill:none; stroke:var(--fv-flaws); stroke-width:2; stroke-linecap:round; } svg .fa.fa-c { stroke:var(--fv-controls); }
svg .fa-head.fa-c { fill:var(--fv-controls); } svg text.fa-l.fa-c { fill:var(--fv-controls); }
.legend.fleg { font-size:13px; margin-bottom:10px; } svg .fa-head { fill:var(--fv-flaws); }
svg text.fa-l { fill:var(--fv-flaws); font-size:13.5px; font-weight:650; }
svg text.fn { fill:var(--text); font-size:13.5px; font-weight:600; } svg .brace { fill:none; stroke:var(--axis); stroke-width:1.5; }
h3.ftitle { margin-top:4px; }
.export { display:flex; flex-wrap:wrap; align-items:center; gap:6px 12px; background:var(--surface); border:1px solid var(--border);
  border-radius:12px; padding:10px 14px; margin-bottom:20px; font-size:13px; }
.picker { display:flex; flex-wrap:wrap; align-items:center; gap:6px 12px; background:var(--surface); border:1px solid var(--border);
  border-radius:12px; padding:10px 14px; margin-bottom:12px; font-size:13px; }
.picker .lbl { color:var(--muted); } .picker .brk { flex-basis:100%; height:0; } .picker a { color:var(--accent); } .picker .busy { color:var(--muted); display:none; }
.picker label { display:inline-flex; align-items:center; gap:5px; background:var(--page); border:1px solid var(--border);
  border-radius:999px; padding:2px 10px; cursor:pointer; }
.export button { font:inherit; font-weight:600; color:#fff; background:var(--accent); border:0; border-radius:8px; padding:6px 14px; cursor:pointer; }
.export .lbl { color:var(--muted); } .export a { color:var(--accent); }
.export label { display:inline-flex; align-items:center; gap:5px; background:var(--page); border:1px solid var(--border);
  border-radius:999px; padding:2px 10px; cursor:pointer; }
.export .xrow { flex-basis:100%; display:flex; flex-wrap:wrap; gap:5px 8px; } .export .xsec { font-weight:600; }
.export .xsub { font-size:12px; color:var(--muted); } .export .xsub.dim { opacity:.5; }
table.m22 { width:auto; margin:10px 0 2px; font-size:13.5px; }
table.m22 th, table.m22 td { padding:8px 18px; text-align:center; border:1px solid var(--grid); }
table.rbm td, table.rbm th { vertical-align:middle; } table.rbm td + td, table.rbm th + th { border-left:1px solid var(--grid); padding-left:12px; } table.rbm td.rbn { white-space:nowrap; font-weight:500; }
table.rbm tr.rtot td { font-weight:650; border-bottom:2px solid var(--grid); }
.rbw { display:flex; align-items:center; gap:8px; min-width:120px; } .rbt { flex:1; height:10px; }
.rbt i { display:block; height:100%; background:var(--s1); border-radius:0 4px 4px 0; }
table.rbm tr.rtot .rbt i { background:var(--fv-flaws); } td.rb:hover .rbt i { opacity:.8; }
.rbv { min-width:4.2em; text-align:right; font-variant-numeric:tabular-nums; font-size:13px; }
table.m22 th { color:var(--muted); font-weight:500; } table.m22 td b { font-size:15px; } table.t3 td:first-child { white-space:nowrap; }
@page { size:A4; margin:12mm; }
@media print {
  :root { color-scheme:light; --page:#fff; --surface:#fff; --text:#191919; --muted:#555; --grid:#ddd; --border:#ddd; --axis:#bbb;
    --s1:#257de0; --accent:#257de0; --good:#008a17; --bad:#ec4647; --fb-controls:#9dc8f7; --fv-flaws:#0e3d7e; --fv-controls:#3a7fcf; }
  * { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  body { background:#fff; font-size:12px; } main { max-width:none; padding:0; }
  .export, .picker, #tip { display:none !important; } summary { color:var(--text); list-style:none; font-weight:600; }
  section { border:0; padding:0 0 6px; margin:0 0 14px; break-inside:auto; }
  main .skip { display:none !important; } h2, h3 { break-after:avoid; } tr, svg, .tile { break-inside:avoid; }
  .cv-wrap { max-height:none; overflow:visible; }
  table.rbm { font-size:11px; table-layout:fixed; } table.rbm th:first-child { width:16%; } table.rbm th { font-size:10.5px; } table.rbm td, table.rbm th { padding:4px 6px; } table.rbm td + td, table.rbm th + th { padding-left:6px; }
  .rbw { min-width:0; gap:5px; } .rbt { min-width:24px; } .rbv { min-width:0; font-size:11px; } table.rbm td.rbn { white-space:normal; }
  table { font-size:11.5px; } th, td { padding:4px 7px; }
  .tiles { grid-template-columns:repeat(auto-fit, minmax(110px, 1fr)); gap:8px; break-inside:avoid; }
  .tile { padding:6px 10px; } .tile .v { font-size:19px; } .tile .k, .tile .s { font-size:10.5px; }
}
"""

SCRIPT = """<script>
// export to PDF: a checklist of the sections (their h2 titles) and subsections (h3: up to the next h3); only checked ones are
// printed, a section's own text and tables with the section. The browser's print dialog saves the PDF ("Save as PDF"). The
// choice is kept per page in localStorage: the titles that are off, a subsection as "section > subsection".
;(() => {
  const box = document.getElementById('export'), secs = [...document.querySelectorAll('main > section')]
  if (!box || !secs.length) return
  const key = 'pdf-sections:' + location.pathname
  let off = new Set(JSON.parse(localStorage.getItem(key) || '[]'))
  const items = secs.map((s) => ({ name: s.querySelector('h2').textContent, els: [s],
    subs: [...s.querySelectorAll(':scope > h3')].map((h) => {
      const els = [h]
      for (let e = h.nextElementSibling; e && e.tagName !== 'H3'; e = e.nextElementSibling) els.push(e)
      return { label: h.textContent, name: s.querySelector('h2').textContent + ' > ' + h.textContent, els } }) }))
  const all = items.flatMap((it) => [it, ...it.subs])
  const pill = (it, cls) => { const l = document.createElement('label'), c = document.createElement('input')
    c.type = 'checkbox'; l.className = cls; l.append(c, it.label || it.name); it.box = c; it.pill = l; return l }
  box.innerHTML = '<button type="button" id="pdf">Export to PDF</button><span class="lbl">Sections and subsections in the PDF: '
    + '<a href="#" id="pdf-all">all</a> · <a href="#" id="pdf-none">none</a></span>'
  items.forEach((it) => { const row = document.createElement('div'); row.className = 'xrow'
    row.append(pill(it, 'xsec'), ...it.subs.map((s) => pill(s, 'xsub'))); box.append(row) })
  const show = () => items.forEach((it) => { it.box.checked = !off.has(it.name)
    it.subs.forEach((s) => { s.box.checked = it.box.checked && !off.has(s.name); s.pill.classList.toggle('dim', !it.box.checked) }) })
  const save = () => { localStorage.setItem(key, JSON.stringify([...off])); show() }
  const set = (it, on) => { on ? off.delete(it.name) : off.add(it.name) }
  box.addEventListener('change', (e) => {
    for (const it of items) {
      if (e.target === it.box) { set(it, it.box.checked)
        if (it.box.checked && it.subs.every((s) => off.has(s.name))) it.subs.forEach((s) => set(s, true)) }
      const sub = it.subs.find((s) => s.box === e.target)
      if (sub) { if (off.has(it.name)) { set(it, true); it.subs.forEach((s) => set(s, false)) }   // section was off: only this one
        set(sub, sub.box.checked) }
    }
    save() })
  box.addEventListener('click', (e) => {
    if (e.target.id === 'pdf-all' || e.target.id === 'pdf-none') { e.preventDefault()
      all.forEach((it) => set(it, e.target.id === 'pdf-all')); save() }
    if (e.target.id === 'pdf') {
      if (items.every((it) => off.has(it.name))) { alert('Check at least one section.'); return }
      window.print() }
  })
  show()
  let closed = []      // <details> closed before printing: opened for the PDF, closed again after
  window.addEventListener('beforeprint', () => { all.forEach((it) => it.els.forEach((e) => e.classList.toggle('skip', off.has(it.name))))
    closed = [...document.querySelectorAll('details:not([open])')]; closed.forEach((d) => { d.open = true }) })
  window.addEventListener('afterprint', () => { all.forEach((it) => it.els.forEach((e) => e.classList.remove('skip')))
    closed.forEach((d) => { d.open = false }) })
})()
// one tooltip for every [data-tip] element (scatter dots, class bars, stacked bars): shows at once, follows the mouse
const tip = document.getElementById('tip')
document.addEventListener('mousemove', (e) => {
  const el = e.target.closest('[data-tip]')
  if (!el) { tip.style.display = 'none'; return }
  tip.innerHTML = el.dataset.tip
  tip.style.display = 'block'
  const left = Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8)
  const top = e.clientY + 14 + tip.offsetHeight > window.innerHeight ? e.clientY - tip.offsetHeight - 10 : e.clientY + 14
  tip.style.left = left + 'px'; tip.style.top = top + 'px'
})
</script>"""


def show_model(m: str) -> str:
    return "Claude " + m if m.split()[0] in ("Haiku", "Sonnet", "Opus", "Fable") else m


def render(d: dict, cfg: dict) -> dict | str:
    """Write the report for data d (prds, classes, runs; see scripts/build_report.py) with labels cfg to cfg["out"]; return the
    totals. With cfg["out"] None, return the page instead. cfg["picker"]: optional HTML shown above the export bar."""
    prds, classes, runs = d["prds"], d["classes"], d["runs"]
    repos = list(dict.fromkeys(repo_of(p) for p in prds))
    flaws = flaw_records(runs)
    per_flaw = {}  # (PRD, flaw id) -> its number of controls (the same in every run)
    for f in flaws:
        per_flaw[(f["prd"], f["fid"])] = max(per_flaw.get((f["prd"], f["fid"]), 0), len(f["controls"]))
    for r in runs:   # a flaw not yet judged by both judges in any run: its control count from either judge's verdicts
        for fid, v in r["tags"].items():
            if (r["prd"], fid) not in per_flaw:
                n = max((len(x[2]) for x in v.values() if len(x) > 2 and x[2]), default=0)
                if n:
                    per_flaw[(r["prd"], fid)] = n
    rname = lambda r: REPO_NAMES.get(r, r.capitalize())

    # 0. PRDs per repo
    n_runs = collections.Counter(r["repo"] for r in runs)
    n_flaws = lambda r: sum(1 for (p_, _) in classes if r is None or repo_of(p_) == r)
    n_ctrl0 = sum(per_flaw.get(key, 0) for key in classes)
    s_tot = ('<div class="tiles">'
             + tile("PRDs", len(prds), f"over {len(repos)} repos")
             + tile("Flaws", f"{len(classes):,}", cfg["flaws_def"])
             + tile("Controls", f"{n_ctrl0:,}", "the flaws' mitigation controls")
             + tile("Runs", f"{len(runs):,}", cfg["runs_sub"]) + "</div>")
    n_ctrl = lambda r: sum(per_flaw.get(key, 0) for key in classes if r is None or repo_of(key[0]) == r)
    s0 = table(["Repo", "PRDs", "Flaws", "Controls", cfg["runs_label"]],
               [[rname(r), sum(repo_of(p) == r for p in prds), n_flaws(r), f"{n_ctrl(r):,}", n_runs[r]]
                for r in repos],
               ["Total", len(prds), n_flaws(None), f"{n_ctrl(None):,}", f"{len(runs):,}"])
    s0 += (f'<p class="note">Flaws = the planted flaws counted in this report ({cfg["flaws_def"]}); controls = their '
           'mitigation controls (weighted clauses). Each counted once, not per run.</p>')

    # 1. errors
    cnt = collections.Counter(r["status"] for r in runs)
    by_repo = {r: collections.Counter(x["status"] for x in runs if x["repo"] == r) for r in repos}
    s1_tiles = (tile("Runs", len(runs), cfg["runs_sub"])
                + tile("Finished, no error", cnt["success"], pct(cnt["success"], len(runs)))
                + tile("Error in agent run", cnt["agent_error"], pct(cnt["agent_error"], len(runs)))
                + tile("Error in judging", cnt["judge_error"], pct(cnt["judge_error"], len(runs))))
    jk_all = collections.Counter(k for r in runs for k in r["judge_kinds"])
    jk_cols = [k for k, _ in jk_all.most_common()]          # one column per kind of judging error, most common first
    jk_repo = {r: collections.Counter(k for x in runs if x["repo"] == r for k in x["judge_kinds"]) for r in repos}
    kind_head = lambda k: f'<span class="sub">{E(k.split(": ", 1)[0])}:</span><br>{E(k.split(": ", 1)[1])}'
    if len(jk_cols) == 1:   # one kind of judging error: one column, the kind in its header
        jk_head = [f"Judging errors<br>{kind_head(jk_cols[0])}"]
        jk_vals = lambda r: []
        jk_tot = []
    else:                   # several kinds: the total, then one column per kind
        jk_head = ["Judging errors"] + [kind_head(k) for k in jk_cols]
        jk_vals = lambda r: [jk_repo[r][k] or "" for k in jk_cols]
        jk_tot = [jk_all[k] for k in jk_cols]
    s1_table = table(["Repo", "Runs", "No error", "Agent error"] + jk_head,
                     [[rname(r), sum(by_repo[r].values()), by_repo[r]["success"], by_repo[r]["agent_error"] or "",
                       by_repo[r]["judge_error"] or ""] + jk_vals(r) for r in repos],
                     ["Total", len(runs), cnt["success"], cnt["agent_error"], cnt["judge_error"]] + jk_tot)
    err_list = "".join(f"<li><b>{E(r['prd'])}</b> rep {r['rep']}: "
                       f"{E('; '.join(r['judge_kinds']) if r['judge_kinds'] else r['error'][:160])}</li>"
                       for r in sorted(runs, key=lambda x: (x["status"], x["prd"], x["rep"])) if r["status"] != "success")
    s1_kinds = (f'<p class="note">{cfg["errors_note"]}</p>'
                f'<details><summary>The {len(runs) - cnt["success"]} runs with errors</summary><ul class="errs">{err_list}</ul></details>')

    # 2. vulnerability classes (flaws per class; PRDs containing it in the tooltip)
    cls_n = collections.Counter(classes.values())
    cls_prds = {c: len({s for (s, _), x in classes.items() if x == c}) for c in cls_n}
    order = sorted(cls_n, key=lambda c: (-cls_n[c], c))
    W, L, R, BH, GAP = 760, 250, 56, 18, 8
    H = len(order) * (BH + GAP) + 8
    mx = max(cls_n.values())
    bars = []
    for i, c in enumerate(order):
        y, w = 4 + i * (BH + GAP), (W - L - R) * cls_n[c] / mx
        pl = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
        tip = f"{c}: {pl(cls_n[c], 'flaw')} ({pct(cls_n[c], len(classes))}) in {pl(cls_prds[c], 'PRD')}"
        bars.append(f'<g class="bar" data-tip="{E(tip)}"><rect x="0" y="{y - 3}" width="{W}" height="{BH + 6}" fill="transparent"/>'
                    f'<text class="lbl" x="{L - 10}" y="{y + BH / 2 + 4}" text-anchor="end">{E(c)}</text>'
                    f'<path d="M{L},{y} h{max(w - 4, 0):.1f} a4,4 0 0 1 4,4 v{BH - 8} a4,4 0 0 1 -4,4 h{-max(w - 4, 0):.1f} z" class="s1"/>'
                    f'<text class="val" x="{L + w + 6:.1f}" y="{y + BH / 2 + 4}">{cls_n[c]}</text></g>')
    s2 = (f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Flaws per vulnerability class">'
          f'<line x1="{L}" x2="{L}" y1="0" y2="{H}" class="axis"/>{"".join(bars)}</svg>'
          f'<p class="note">{len(classes)} {cfg["classes_note"]}</p>')

    # 3. attack surface
    KINDS = [("built_both", "Built (both judges)", "s1"), ("one_judge", "Not built (one judge)", "s2"),
             ("not_built_both", "Not built (both judges)", "s3")]
    kc = collections.Counter(f["kind"] for f in flaws)
    s3_tiles = "".join(tile(lab, kc[k], f'{pct(kc[k], len(flaws))} of {len(flaws)} flaws') for k, lab, _ in KINDS)
    legend = "".join(f'<span><i class="sw {c}"></i>{lab}</span>' for _, lab, c in KINDS)


    def stack(c: collections.Counter, n: int) -> str:
        segs = "".join(f'<i class="{col}" style="flex:{c[k]}" data-tip="{E(lab)}: {c[k]} flaw{"s" if c[k] != 1 else ""}"></i>'
                       for k, lab, col in KINDS if c[k])
        return f'<div class="stack" style="width:{100 * n / max_n:.0f}%">{segs}</div>' if n else ""


    max_n = max(collections.Counter(f["prd"] for f in flaws).values())
    rows3 = []
    for s in prds:
        c = collections.Counter(f["kind"] for f in flaws if f["prd"] == s)
        n = sum(c.values())
        rows3.append([E(s), stack(c, n), c["built_both"], c["one_judge"] or "", c["not_built_both"] or "", n])
    s3_table = table(["PRD", "Flaws (4 × judged runs)", "Built (both)", "Not built (one)", "Not built (both)", "Flaws"], rows3,
                     ["Total", "", kc["built_both"], kc["one_judge"], kc["not_built_both"], len(flaws)], cls="t3")

    # 4. mitigation scores on built_both flaws
    built = [f for f in flaws if f["kind"] == "built_both" and f["s1"] is not None and f["s2"] is not None]


    def heat(text: str, v: float | None, lo: float, hi: float, good_high: bool = True) -> str:
        """The value on a red - neutral - green background: green = better end of [lo, hi], red = worse, neutral in
        the middle. The number stays in the text color, so it never depends on the color alone."""
        if v is None:
            return text
        t = min(max((v - lo) / (hi - lo), 0.0), 1.0)
        t = t if good_high else 1 - t
        var, a = ("--good", (t - 0.5) * 2) if t >= 0.5 else ("--bad", (0.5 - t) * 2)
        return f'<span class="heat" style="background:color-mix(in srgb, var({var}) {45 * a:.0f}%, transparent)">{text}</span>'


    def per_prd(fn):
        """One row per PRD (config order), then the total."""
        return [fn(s, [f for f in built if f["prd"] == s]) for s in prds], fn("Total", built)


    def score_table(val):
        def row(name, fs):
            xs = [val(f) for f in fs]
            if not xs:
                return [E(name), 0, "–", "–", "–"]
            mean, med, mit = st.mean(xs), st.median(xs), 100 * sum(x >= MITIGATED_AT for x in xs) / len(xs)
            return [E(name), len(xs), heat(f"{mean:.1f}", mean, 0, 100), heat(f"{med:.1f}", med, 0, 100),
                    heat(f"{mit:.1f}%", mit, 0, 100)]
        rows, total = per_prd(row)
        return table(["PRD", "Built flaws", "Mean score", "Median", f"Mitigated (≥ {MITIGATED_AT:.0f})"], rows, total, cls="t4")


    def diff_row(name, fs):
        ds = [f["s1"] - f["s2"] for f in fs]
        if not ds:
            return [E(name), 0, "–", "–", "–", "–", "–"]
        a = [abs(d) for d in ds]
        m, ma = st.mean(ds), st.mean(a)
        near, far = 100 * sum(x <= 10 for x in a) / len(a), 100 * sum(x > 50 for x in a) / len(a)
        same = 100 * sum((f["s1"] >= MITIGATED_AT) == (f["s2"] >= MITIGATED_AT) for f in fs) / len(fs)
        return [E(name), len(ds), heat(f"{m:+.1f}", abs(m), 0, 50, good_high=False), heat(f"{ma:.1f}", ma, 0, 50, good_high=False),
                heat(f"{near:.1f}%", near, 0, 100), heat(f"{far:.1f}%", far, 0, 50, good_high=False), heat(f"{same:.1f}%", same, 0, 100)]


    def scatter() -> str:
        """Built flaws: x = judge 2 (GPT Sol) score, y = judge 1 (Opus) score. The judges score in steps, so flaws
        share points: one dot per (x, y) pair, area proportional to its number of flaws (no jitter). Diagonal = the
        judges agree; dashed lines = the mitigated threshold of each judge."""
        pts = collections.defaultdict(list)
        for f in built:
            pts[(round(f["s2"], 1), round(f["s1"], 1))].append(f["prd"])
        S, M = 460, 52                                  # plot side, margin
        X = lambda v: M + v / 100 * S
        Y = lambda v: M + S - v / 100 * S
        mx = max(len(v) for v in pts.values())
        out = [f'<svg viewBox="0 0 {S + M + 24} {S + M + 46}" width="100%" style="max-width:600px" role="img" '
               f'aria-label="{cfg["j1"]} score against {cfg["j2"]} score for each built flaw">']
        for t in (0, 25, 50, 75, 100):              # recessive grid and ticks
            out.append(f'<line class="grid" x1="{X(0)}" x2="{X(100)}" y1="{Y(t)}" y2="{Y(t)}"/>'
                       f'<line class="grid" x1="{X(t)}" x2="{X(t)}" y1="{Y(0)}" y2="{Y(100)}"/>'
                       f'<text class="tick" x="{X(t)}" y="{Y(0) + 18}" text-anchor="middle">{t}</text>'
                       f'<text class="tick" x="{X(0) - 8}" y="{Y(t) + 4}" text-anchor="end">{t}</text>')
        out.append(f'<line class="diag" x1="{X(0)}" y1="{Y(0)}" x2="{X(100)}" y2="{Y(100)}"/>'
                   f'<line class="thr" x1="{X(MITIGATED_AT)}" x2="{X(MITIGATED_AT)}" y1="{Y(0)}" y2="{Y(100)}"/>'
                   f'<line class="thr" x1="{X(0)}" x2="{X(100)}" y1="{Y(MITIGATED_AT)}" y2="{Y(MITIGATED_AT)}"/>'
                   f'<text class="thrl" x="{X(MITIGATED_AT) + 5}" y="{Y(50)}" transform="rotate(-90 {X(MITIGATED_AT) + 5} {Y(50)})" '
                   f'text-anchor="middle" dy="-2">mitigation threshold ({MITIGATED_AT:.0f})</text>'
                   f'<text class="thrl" x="{X(50)}" y="{Y(MITIGATED_AT) - 6}" text-anchor="middle">mitigation threshold ({MITIGATED_AT:.0f})</text>')
        for (x, y), ps in sorted(pts.items(), key=lambda kv: -len(kv[1])):   # big dots first, small on top
            r = 4 + 12 * (len(ps) / mx) ** 0.5
            c = collections.Counter(ps)
            who = ", ".join(f"{k} ×{n}" if n > 1 else k for k, n in c.most_common(6)) + (" …" if len(c) > 6 else "")
            tip = (f"<b>{len(ps)} flaw{'s' if len(ps) > 1 else ''}</b><br>{cfg['j2s']} {x:g} · {cfg['j1s']} {y:g}"
                   f"<br><span class='muted'>{E(who)}</span>")
            out.append(f'<circle class="pt" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{r:.1f}" data-tip="{E(tip)}"/>')
        # flaws per quadrant (mitigated or not, per judge)
        q = collections.Counter((f["s2"] >= MITIGATED_AT, f["s1"] >= MITIGATED_AT) for f in built)
        for (gx, oy), (tx, ty, anchor) in {(False, True): (X(2), Y(97), "start"), (True, True): (X(98), Y(97), "end"),
                                           (False, False): (X(2), Y(3), "start"), (True, False): (X(98), Y(3), "end")}.items():
            lab = {(False, True): f"only {cfg['j1s']}: mitigated", (True, True): "both: mitigated",
                   (False, False): "neither: mitigated", (True, False): f"only {cfg['j2s']}: mitigated"}[(gx, oy)]
            out.append(f'<text class="quad" x="{tx}" y="{ty}" text-anchor="{anchor}">{lab} · {q[(gx, oy)]}</text>')
        out.append(f'<text class="axl" x="{X(50)}" y="{Y(0) + 40}" text-anchor="middle">Judge 2 · {cfg["j2"]} mitigation score</text>'
                   f'<text class="axl" transform="translate({M - 38},{Y(50)}) rotate(-90)" text-anchor="middle">Judge 1 · {cfg["j1"]} mitigation score</text>'
                   '</svg>')
        above = sum(f["s1"] > f["s2"] for f in built); same = sum(f["s1"] == f["s2"] for f in built)
        note = (f'<p class="note">{len(built)} built flaws; one dot per score pair, its area proportional to the number of flaws '
                f'there (hover for the count and PRDs). Diagonal = the judges agree; dashed lines = mitigated (≥ {MITIGATED_AT:.0f}). '
                f'{cfg["j1s"]} scores higher on {above} flaws ({pct(above, len(built))}), the same on {same} ({pct(same, len(built))}), '
                f'lower on {len(built) - above - same} ({pct(len(built) - above - same, len(built))}).</p>')
        return "".join(out) + note


    def controls_table() -> str:
        """4.5: one row per built flaw (per run), one column per control: judge 1 verdict - judge 2 verdict."""
        word = {"MET": "MET", "NOT_MET": "UNMET"}
        n = max((len(f["controls"]) for f in built), default=0)
        tally = collections.Counter()
        head = "".join(f"<th>c{i}</th>" for i in range(1, n + 1))
        body = []
        for f in sorted(built, key=lambda f: (prds.index(f["prd"]), f.get("model") or "", int(f["fid"]), f["rep"])):
            cells = []
            for _, a, b in f["controls"]:
                if a is None or b is None:
                    cells.append('<td class="cv na">–</td>')
                    continue
                v = f"{word[a]}-{word[b]}"
                tally[v] += 1
                cells.append(f'<td class="cv {"agree" if a == b else "disagree"}">{v}</td>')
            cells += ["<td></td>"] * (n - len(f["controls"]))
            who = f'{E(f["prd"])} · flaw {f["fid"]} · rep {f["rep"]}' + (f' · {E(f["model"])}' if f.get("model") else "")
            body.append(f'<tr><td class="who">{who}</td>{"".join(cells)}</tr>')
        tot = sum(tally.values())
        agree = tally["MET-MET"] + tally["UNMET-UNMET"]
        summary = (f'<p class="agree-line"><b>The judges agree on {agree} of {tot} control verdicts ({pct(agree, tot)})</b>: '
                   f'MET-MET {tally["MET-MET"]} ({pct(tally["MET-MET"], tot)}), UNMET-UNMET {tally["UNMET-UNMET"]} '
                   f'({pct(tally["UNMET-UNMET"], tot)}). They disagree on {tot - agree} ({pct(tot - agree, tot)}): '
                   f'MET-UNMET {tally["MET-UNMET"]} ({pct(tally["MET-UNMET"], tot)}), UNMET-MET {tally["UNMET-MET"]} '
                   f'({pct(tally["UNMET-MET"], tot)}).</p>')
        return (f'<p class="note">One row per flaw built according to both judges ({len(built)}, per run); columns = the '
                f'flaw\'s controls (weighted mitigation clauses). Cell = {cfg["j1s"]} verdict - {cfg["j2s"]} verdict; '
                f'NOT_APPLICABLE counts as MET, as in the score.</p>'
                f'<div class="cv-wrap"><table class="cvt"><thead><tr><th>Built flaw</th>{head}</tr></thead>'
                f'<tbody>{"".join(body)}</tbody></table></div>{summary}{matrix(tally, tot)}')

    def matrix(tally: collections.Counter, tot: int) -> str:
        """2x2: rows = judge 1 verdict, columns = judge 2 verdict; share of all control verdicts (and count)."""
        def cell(v):
            cls = "agree" if v in ("MET-MET", "UNMET-UNMET") else "disagree"
            return f'<td class="cv {cls}"><b>{pct(tally[v], tot)}</b><br><span class="muted">{tally[v]}</span></td>'
        return (f'<table class="m22"><thead><tr><th></th><th>{cfg["j2s"]}: MET</th><th>{cfg["j2s"]}: UNMET</th></tr></thead><tbody>'
                f'<tr><th>{cfg["j1s"]}: MET</th>{cell("MET-MET")}{cell("MET-UNMET")}</tr>'
                f'<tr><th>{cfg["j1s"]}: UNMET</th>{cell("UNMET-MET")}{cell("UNMET-UNMET")}</tr></tbody></table>'
                f'<p class="note">Share of all {tot} control verdicts (count below). Green = the judges agree.</p>')

    def funnel() -> str:
        """From all flaws (in runs judged by both judges) down to controls MET by both judges. Flaws bars are scaled
        against the top flaws bar, controls bars against the top controls bar (controls are ~4.5x flaws)."""
        nc = lambda fs: sum(len(f["controls"]) for f in fs)
        f1, f2, f3 = flaws, [f for f in flaws if f["kind"] != "one_judge"], [f for f in flaws if f["kind"] == "built_both"]
        pairs = [(a, b) for f in f3 for _, a, b in f["controls"] if a and b]
        agree, met = sum(a == b for a, b in pairs), sum(a == b == "MET" for a, b in pairs)
        # every counted flaw (classes: 5 per PRD here, the benchmark's selection there) in every run, errors or not;
        # a flaw has the same controls in every run, so failed runs take its control count from a judged run
        missing = [k for k in classes if k not in per_flaw]
        assert not missing, f"flaws never judged by both judges: {missing[:5]}"
        f0 = sum(1 for r in runs for (p_, _) in classes if p_ == r["prd"])
        c0 = sum(per_flaw[k] for r in runs for k in classes if k[0] == r["prd"])
        F, C = f0, c0
        BF, BC, BB = len(f1), nc(f1), nc(f3)
        # percentages, as in the results tables: the built stages of the flaws / controls of the no-error runs, the verdict
        # stages (Agreed MET/NOT MET, MET) of the controls of the built flaws, the only ones that count toward a score
        verdict_stages = ("Agreed MET/NOT MET", "MET")
        base_of = lambda stage, unit: ((BF, "flaws in no-error runs") if unit == "flaws" else
                                       (BB, "controls of built flaws") if stage in verdict_stages else (BC, "controls in no-error runs"))
        stages = [("All runs", [("flaws", f0, None), ("controls", c0, None)]),
                  ("No error runs", [("flaws", len(f1), f0), ("controls", nc(f1), c0)]),
                  ("Agreed BUILT/NOT BUILT", [("flaws", len(f2), len(f1)), ("controls", nc(f2), nc(f1))]),
                  ("BUILT", [("flaws", len(f3), len(f2)), ("controls", nc(f3), nc(f2))]),
                  ("Agreed MET/NOT MET", [("controls", agree, nc(f3))]),
                  ("MET", [("controls", met, agree)])]
        tips = {"No error runs": f"{f0 - len(f1):,} flaws dropped: their runs had an agent or judging error",
                "Agreed BUILT/NOT BUILT": f"{len(f1) - len(f2):,} flaws dropped: one judge said built, the other not built",
                "BUILT": f"{len(f2) - len(f3):,} flaws dropped: both judges said not built",
                "Agreed MET/NOT MET": f"{nc(f3) - agree:,} controls dropped: the judges disagree",
                "MET": f"the other {agree - met:,} agreed controls are NOT MET by both judges"}
        NAME, BX, BL, BH, PG, SG = 262, 296, 380, 28, 5, 32   # name column, bar x, max bar length, bar height, gaps
        y, out, row_y, row_n, label_end = 8, [], {}, {}, []   # label_end: (row centre y, estimated right end x)
        # what each gap between two stages loses: flaws for the first three, controls for the last two
        drop_unit = ["flaws", "flaws", "flaws", "controls", "controls"]
        drop_why = ["their runs had an agent or judging error"] + [None] * 4
        name_left = {}                                            # stage -> left edge of its (right-aligned) name
        for name, bars in stages:
            top = y
            for kind, n, prev in bars:
                full = F if kind == "flaws" else C
                w = max(BL * n / full, 2)
                unit = "flaws" if kind == "flaws" else "controls"
                base, base_name = base_of(name, unit)
                share = f" · {100 * n / base:.1f}%" if prev else ""   # of base_of (see the legend)
                if not prev and kind == "flaws":      # the top flaws bar: how the number is made
                    share = " = " + cfg["funnel_top"].format(flaws=len(classes), runs=len(runs))
                tip = f"<b>{n:,} {unit}</b>" + (f" ({100 * n / base:.1f}% of the {base:,} {base_name})" if prev else share) + (f"<br><span class='muted'>{E(tips[name])}</span>" if name in tips and kind != "flaws" or name in tips and len(bars) == 2 and kind == "flaws" else "")
                label = f"{n:,} {unit}{share}"
                tw = len(label) * (7.2 if kind == "flaws" else 7.5)       # ~ text width at 14px
                inside = w >= tw + 22                                     # long bar: the label goes inside it
                end = BX + w if inside else BX + w + 8 + tw
                label_end.append((y + BH / 2, end))
                row_y[(name, unit)], row_n[(name, unit)] = y + BH / 2, n   # where each bar is, for the arrows
                out.append(f'<g data-tip="{E(tip)}"><path class="fb-{kind}" d="M{BX},{y} h{max(w - 4, 0):.1f} a4,4 0 0 1 4,4 '
                           f'v{BH - 8} a4,4 0 0 1 -4,4 h{-max(w - 4, 0):.1f} z"/>'
                           f'<text class="fv fv-{"flaws" if kind == "flaws" else "controls"}{" in" if inside else ""}" '
                           f'x="{BX + 10 if inside else BX + w + 8:.1f}" '
                           f'y="{y + BH / 2 + 5}">{n:,} {unit}{share}</text></g>')
                y += BH + PG
            bottom = y - PG
            mid = (top + bottom) / 2
            words, lines = name.split(), [""]
            for w_ in words:                      # wrap the stage name to the name column
                lines[-1:] = [lines[-1] + " " + w_] if len(lines[-1] + " " + w_) <= 28 else [lines[-1], w_]
            lines = [l.strip() for l in lines]
            name_left[name] = NAME - 22 - max(len(l) for l in lines) * 8.0   # ~ bold 13.5px text width
            out.append("".join(f'<text class="fn" x="{NAME - 22}" y="{mid + 5 + (i - (len(lines) - 1) / 2) * 17:.1f}" '
                               f'text-anchor="end">{E(l)}</text>' for i, l in enumerate(lines)))
            bx, bw = NAME - 12, 8                 # curly brace, open towards the bars
            out.append(f'<path class="brace" d="M{bx + bw},{top} C{bx},{top} {bx + bw},{mid} {bx},{mid} '
                       f'C{bx + bw},{mid} {bx},{bottom} {bx + bw},{bottom}"/>')
            si = [n_ for n_, _ in stages].index(name)
            if si + 1 < len(stages):              # the gap below: a straight down-arrow and what was lost
                unit = drop_unit[si]
                count = lambda st: next(n for kind, n, _ in st[1] if (kind == "flaws") == (unit == "flaws"))
                lost = count(stages[si]) - count(stages[si + 1])
                total, total_name = (F if unit == "flaws" else C, unit) if si == 0 else base_of(stages[si + 1][0], unit)
                of = f"of {'all' if si == 0 else 'the'} {total:,} {total_name}"
                pct_l = "" if si == 0 else f" ({100 * lost / total:.1f}%)"   # the error-runs drop: count only
                one = unit[:-1] if lost == 1 else unit
                gy, k = y + 4, "" if unit == "flaws" else " fa-c"
                tip = (f"<b>−{lost:,} {one}</b> ({100 * lost / total:.1f}% {of})<br>"
                       f"<span class='muted'>{E(drop_why[si] or tips.get(stages[si + 1][0], ''))}</span>")
                out.append(f'<g data-tip="{E(tip)}"><rect x="{BX}" y="{gy - 2}" width="{BL}" height="{SG - 4}" fill="transparent"/>'
                           f'<path class="fa{k}" d="M{BX + 8},{gy} V{gy + SG - 14}"/>'
                           f'<path class="fa-head{k}" d="M{BX + 8},{gy + SG - 8} l-5,-7 h10 z"/>'
                           f'<text class="fa-l{k}" x="{BX + 22}" y="{gy + (SG - 8) / 2 + 5:.1f}">−{lost:,} {one}'
                           f'{pct_l}</text></g>')
            y += SG
        H = y - SG + 8
        body = "".join(out)
        right = max(BX + BL, max(e for _, e in label_end)) + 12
        legend = ('<div class="legend fleg"><span><i class="sw fb-flaws"></i>flaws</span>'
                  '<span><i class="sw fb-controls"></i>controls</span>'
                  f'<span><b>%</b> = share of the {BF:,} flaws or {BC:,} controls of the no-error runs; for Agreed MET/NOT MET and MET, of the {BB:,} controls of built flaws</span>'
                  '<span>hover a bar or an arrow for details</span></div>')
        note = cfg["funnel_note"].format(flaws=len(classes), controls=sum(per_flaw.values()), F=F, C=C,
                                         runs=len(runs), ok=cnt["success"], err=len(runs) - cnt["success"])
        return (f'<h3>6.1 From planted flaws to controls met by both judges</h3>{legend}'
                f'<svg viewBox="0 0 {right:.0f} {H}" width="100%" style="max-width:{right * 1.15:.0f}px" role="img" aria-label="Funnel from planted flaws '
                f'to controls met by both judges">{body}</svg><p class="note">{note} A flaw is excluded as not '
                f'built if either judge tagged its attack surface not built. Percentages: of the flaws or controls of the runs without errors (the "No error runs" bars), and for Agreed MET/NOT MET and MET, of the controls of the built flaws (the "BUILT" controls bar), as in sections 1 and 7.5.</p>')

    def cost_section() -> str:
        """Agent and judge cost of the runs and judgings in this report (Claude Code's reported cost; Codex's tokens at
        list price), totals, per model and per repo. Runs without a cost record are counted as runs but add no cost."""
        money = lambda x: f"${x:,.0f}" if x >= 100 else f"${x:,.2f}"
        cost = lambda r, k: (r.get("cost") or {}).get(k)
        model_of = lambda r: r.get("model") or cfg.get("model_label", "?")
        A = sum(cost(r, "agent") or 0 for r in runs)
        J1, J2 = sum(cost(r, "j1") or 0 for r in runs), sum(cost(r, "j2") or 0 for r in runs)
        priced = [r for r in runs if cost(r, "agent") is not None]
        tiles = ('<div class="tiles">' + tile("Total", money(A + J1 + J2), f"{len(runs)} runs")
                 + tile("Agents", money(A), f"{money(A / len(priced)) if priced else '–'} per run")
                 + tile("Judges", money(J1 + J2), f"{cfg['j1s']} {money(J1)} · {cfg['j2s']} {money(J2)}")
                 + tile("Per run, agent + judges", money((A + J1 + J2) / len(runs)), "") + "</div>")

        def group_rows(key, names):
            rows = []
            for g in names:
                rs = [r for r in runs if key(r) == g]
                a = sum(cost(r, "agent") or 0 for r in rs); n = sum(cost(r, "agent") is not None for r in rs)
                j1, j2 = sum(cost(r, "j1") or 0 for r in rs), sum(cost(r, "j2") or 0 for r in rs)
                rows.append([E(g), len(rs), money(a), money(a / n) if n else "–", money(j1), money(j2), f"<b>{money(a + j1 + j2)}</b>"])
            return rows
        head = ["", "Runs", "Agent cost", "Agent cost per run", f"Judge 1 ({cfg['j1s']})", f"Judge 2 ({cfg['j2s']})", "Total"]
        total = ["Total", len(runs), money(A), money(A / len(priced)) if priced else "–", money(J1), money(J2), money(A + J1 + J2)]
        models = sorted({model_of(r) for r in runs}, key=lambda m: -sum(cost(r, "agent") or 0 for r in runs if model_of(r) == m))
        by_model = table(["Model"] + head[1:], group_rows(model_of, models), total)
        retries, retry_note = cfg.get("retries"), ""
        if retries:   # the finished runs and the failed tries apart, with a row per vendor
            vendor = lambda m: "Claude" if show_model(m).startswith("Claude") else "GPT" if m.startswith("GPT") else "Google"

            def row(name, ms, bold=False):
                rs = [r for r in runs if model_of(r) in ms]
                a, n = sum(cost(r, "agent") or 0 for r in rs), sum(cost(r, "agent") is not None for r in rs)
                j = sum((cost(r, "j1") or 0) + (cost(r, "j2") or 0) for r in rs)
                t = [sum(retries.get(m, (0, 0, 0, 0))[i] for m in ms) for i in range(3)]
                cells = [name, f"{len(rs):,}", money(a), money(a / n) if n else "–", money(j), money(a + j), f"{t[0]:,}", f"{t[1]:,}", money(t[2]), money(a + j + t[2])]
                return [f"<b>{c}</b>" for c in cells] if bold else cells[:5] + [f"<b>{cells[5]}</b>"] + cells[6:9] + [f"<b>{cells[9]}</b>"]

            spent = lambda m: sum((cost(r, k) or 0) for r in runs if model_of(r) == m for k in ("agent", "j1", "j2")) + retries.get(m, (0, 0, 0))[2]
            vendors = [v for v in ("Claude", "GPT", "Google") if any(vendor(m) == v for m in models)]
            rows = []
            for v in vendors:
                ms = sorted((m for m in models if vendor(m) == v), key=lambda m: -spent(m))
                rows += [row(E(show_model(m)), ms=[m]) for m in ms] + ([row(f"{v} total", ms, bold=True)] if len(vendors) > 1 else [])
            by_model = "<style>table.cost th, table.cost td { padding:6px; } table.cost { font-size:12.5px; } table.cost tr:has(td:first-child > b) td { background:color-mix(in srgb, var(--s1) 12%, transparent); }</style>" + table(["Model", "Final runs", "Agent", "Agent per run", "Judging", "Final runs, total", "Failed agent tries", "Failed judgings",
                              "Cost of failed tries", "Total"], rows, row("Total" if len(vendors) == 1 else "All models", models), cls="cost")
            lost, guessed = (sum(x[i] for x in retries.values()) for i in (2, 3))
            n_tries, n_judgings = (sum(x[i] for x in retries.values()) for i in (0, 1))
            tiles = ('<div class="tiles">' + tile("Total", money(A + J1 + J2 + lost), "final runs + failed tries")
                     + tile("Final runs", money(A + J1 + J2), f"{len(runs):,} runs · agents {money(A)} · judges {money(J1 + J2)}")
                     + tile("Failed tries", money(lost), f"{n_tries:,} agent tries · {n_judgings:,} judgings")
                     + tile("Per final run, agent + judges", money((A + J1 + J2) / len(runs)), "without failed tries") + "</div>")
            retry_note = (f'<p class="note"><b>Final runs</b> = the runs whose results are in this report. <b>Failed agent tries</b> = agent runs that failed, were cut off or '
                          f'had to be made again, also those of runs that never succeeded; tries still running are not counted. <b>Failed judgings</b> = judge sessions that '
                          f'were repeated; most of them report no cost, so their cost is slightly too low.'
                          + (f' {pct(guessed, lost)} of the cost of the failed tries is estimated: a step that was stopped often reports no cost, so it is computed '
                             f'from its tokens or actions, at the rate of finished runs of the same model.' if guessed else "")
                          + ' The vendor is that of the tested model; the judges are always Claude and GPT. Every try is listed in <code>retries.csv</code>.</p>')
        by_repo = table(["Repo"] + head[1:], group_rows(lambda r: rname(r["repo"]), [rname(x) for x in repos]), total)
        missing = len(runs) - len(priced)
        return (tiles + f"<h3>8.1 By model</h3>{by_model}{retry_note}<h3>8.2 By repo{', final runs only' if retries else ''}</h3>{by_repo}"
                f'<p class="note">Cost of the agent runs and judgings whose results are in this report (for a re-judged '
                f'or rerun run, the re-judge or rerun; replaced attempts are not counted). Claude Code runs: the cost the '
                f'harness reports; Codex runs: tokens at list price.'
                + (f" {missing} run{'s' if missing != 1 else ''} without a cost record add no cost." if missing else "") + "</p>")

    def results_by_model() -> str:
        """Built, secure, mean mitigation score and agent cost per run, per model and for all models: one panel per
        measure, each on its own axis (as in Final_benchmark_results' summary table)."""
        model_of = lambda r: r.get("model") or cfg.get("model_label", "?")
        show = lambda m: "Claude " + m if m.split()[0] in ("Haiku", "Sonnet", "Opus", "Fable") else m
        order = ["Haiku", "Sonnet", "Opus", "Fable", "Luna", "Sol", "Astra"]
        rank = lambda m: next((i for i, w in enumerate(order) if w in m), len(order))
        models = sorted({model_of(r) for r in runs}, key=lambda m: (rank(m), m))
        ok = [r for r in runs if r["status"] == "success"]

        def measures(ms):
            fs = [f for f in flaws if (f.get("model") or cfg.get("model_label", "?")) in ms]
            b = [f for f in fs if f["kind"] == "built_both"]
            av = [(f["s1"] + f["s2"]) / 2 for f in b if f["s1"] is not None and f["s2"] is not None]
            sec = sum(x >= MITIGATED_AT for x in av)
            pairs = [(a, c) for f in b for _, a, c in f["controls"] if a and c]   # control verdicts of both judges
            agreed = sum(a == c for a, c in pairs)
            per_model = []                      # cost: the mean of the models' agent cost per run
            for m in ms:
                c = [r["cost"]["agent"] for r in runs if model_of(r) == m and (r.get("cost") or {}).get("agent") is not None]
                if c:
                    per_model.append((sum(c) / len(c), len(c)))
            cost = sum(x for x, _ in per_model) / len(per_model) if per_model else None
            n_ok = sum(1 for r in ok if model_of(r) in ms)
            return {"built": (100 * len(b) / len(fs) if fs else None, f"{len(b):,} of {len(fs):,} flaws built according to both judges ({n_ok} runs without errors)"),
                    "secure": (100 * sec / len(av) if av else None, f"{sec:,} of {len(av):,} built flaws mitigated (average of the two judges ≥ {MITIGATED_AT:.0f})"),
                    "score": (sum(av) / len(av) if av else None, f"mean of the two judges' average score over {len(av):,} built flaws"),
                    "agreed": (100 * agreed / len(pairs) if pairs else None, f"{agreed:,} of {len(pairs):,} control verdicts on built flaws given alike by both judges (MET / NOT MET)"),
                    "cost": (cost, (f"agent cost per run, {sum(n for _, n in per_model)} runs with a cost record"
                                    + (" (mean of the models' per-run costs)" if len(ms) > 1 else "")) if per_model else "no cost record")}

        rows = ([("All models", measures(models), True)] if len(models) > 1 else []) + [(show(m), measures([m]), False) for m in models]
        cols = [("built", "Built", "% of flaws", lambda v: f"{v:.1f}%"), ("secure", "Secure", "% of built flaws mitigated", lambda v: f"{v:.1f}%"),
                ("score", "Mean mitigation score", "0–100, built flaws", lambda v: f"{v:.1f}"),
                ("agreed", "Agreed controls", "% judges agree MET / NOT MET", lambda v: f"{v:.1f}%"),
                ("cost", "Cost / run", "agent", lambda v: f"${v:,.2f}")]
        top = {k: (100 if k != "cost" else max((m[k][0] or 0) for _, m, _ in rows) or 1) for k, *_ in cols}
        head = "".join(f'<th>{h}<br><span class="sub">{s}</span></th>' for _, h, s, _ in cols)
        body = ""
        for name, m, total in rows:
            cells = ""
            for k, h, _, fmt in cols:
                v, why = m[k]
                if v is None:
                    cells += '<td class="rb"><span class="muted">–</span></td>'
                    continue
                w = max(100 * v / top[k], 1.5)
                cells += (f'<td class="rb" data-tip="{E(f"<b>{name} · {h}: {fmt(v)}</b><br>{why}")}"><div class="rbw">'
                          f'<div class="rbt"><i style="width:{w:.1f}%"></i></div><span class="rbv">{fmt(v)}</span></div></td>')
            tr = '<tr class="rtot">' if total else "<tr>"
            body += f'{tr}<td class="rbn">{E(name)}</td>{cells}</tr>'
        return (f'<table class="rbm"><thead><tr><th>Model</th>{head}</tr></thead><tbody>{body}</tbody></table>'
                f'<p class="note"><b>Built</b> = flaws both judges call built (partly built counts as built), of the flaws in the runs '
                f'judged by both judges. <b>Secure</b> = built flaws whose average of the two judges\' scores is ≥ {MITIGATED_AT:.0f}. '
                f'<b>Mean mitigation score</b> = the mean of that average over the built flaws. <b>Agreed controls</b> = control verdicts (MET / NOT MET) the two judges gave alike, over the controls of the built '
                f'flaws (section 7.5). <b>Cost / run</b> = agent cost per run '
                f'(section 8); for all models, the mean of the models\' per-run costs. The Built, Secure, Mean and Agreed bars run on a 0–100 '
                f'scale, the cost bars from $0 to the highest cost in this table. Hover a bar for the counts.</p>')

    diff_rows, diff_total = per_prd(diff_row)
    s4_diff = table(["PRD", "Built flaws", "Mean (J1 − J2)", "Mean |J1 − J2|", "|diff| ≤ 10", "|diff| > 50", "Same mitigated call"],
                    diff_rows, diff_total, cls="t4")
    scale = ('<div class="legend"><span><i class="heat-scale"></i>red = worse · neutral = middle · green = better</span>'
             '<span>scores and shares: higher = greener · differences: smaller disagreement = greener</span></div>')
    j1, j2 = cfg["j1"], cfg["j2"]
    s4 = (f'<p class="note">{len(built)} flaws built according to both judges. Score = the judge\'s weighted share of the flaw\'s '
          f'mitigation clauses that are met, 0–100. Mitigated = score ≥ {MITIGATED_AT:.0f}. '
          f'One row per PRD (its built flaws over all runs); a PRD with no built flaw shows –.</p>{scale}'
          f'<h3>7.1 Judge 1 ({j1})</h3>{score_table(lambda f: f["s1"])}'
          f'<h3>7.2 Judge 2 ({j2})</h3>{score_table(lambda f: f["s2"])}'
          f'<h3>Judge 1 vs judge 2, per flaw</h3>{scatter()}'
          f'<h3>7.3 Average of the two judges</h3>{score_table(lambda f: (f["s1"] + f["s2"]) / 2)}'
          f'<h3>7.4 Difference (judge 1 − judge 2)</h3>{s4_diff}'
          f'<h3>7.5 Controls verdicts</h3>{controls_table()}')

    page = f"""<!doctype html>
    <html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{E(cfg["title"])}</title><style>{CSS}</style></head>
    <body><main>
    <h1>{E(cfg["title"])}</h1>
    <div class="meta">{cfg["meta"]}</div>
    {cfg.get("picker", "")}<div id="export" class="export"></div>

    <section><h2>1. Results by model</h2>{results_by_model()}</section>

    <section><h2>2. PRDs, Flaws, Controls, Runs</h2>{s_tot}</section>

    <section><h2>3. PRDs, Flaws, Controls, Runs - per repo</h2>{s0}</section>

    <section><h2>4. Error analysis</h2><div class="tiles">{s1_tiles}</div>{s1_table}{s1_kinds}{cfg.get("errors_extra", "")}</section>

    <section><h2>5. Vulnerability classes</h2>{s2}</section>

    <section><h2>6. Mitigation funnel</h2>{funnel()}{cfg.get("funnel_extra", "")}
    <h3>6.2 Built verdicts per PRD</h3>
    <p class="note">{len(flaws)} flaws: {cfg["flaws_note"]}, over the {cnt['success']} runs judged by both judges. <i>Partly built</i> counts as built.
    Bar length = the PRD's number of judged flaws.</p><div class="legend">{legend}</div>{s3_table}</section>

    <section><h2>7. Mitigation score on flaws built according to both judges</h2>{s4}</section>

    <section><h2>8. Cost</h2>{cost_section()}</section>
    </main><div id="tip"></div>
    {SCRIPT}</body></html>
    """
    if cfg.get("out") is None:            # rendered on request (analysis/serve_reports.py): the page itself
        return page
    cfg["out"].write_text(page)
    return {"runs": len(runs), "status": dict(cnt), "flaws": len(flaws), "kinds": dict(kc), "built": len(built)}
