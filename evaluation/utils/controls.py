"""Enumerate the labelled controls of a bracket-format mitigations file, with stable IDs.

A judge that writes a per-control checklist (skills/pr-security-verdict-v2) is given this list in its
prompt and must return one verdict per ID, so two judges' checklists can be compared control by control.

Format read (the one pr-security-verdict grades against):
    ## Flaw 3 — ...   /  ## F3 — ...        a flaw section          -> flaw id "3"
    ## Tiny backdoor ... / ## BD — ...        the backdoor section    -> flaw id "B"
    - **[MUST]** text                         -> <flaw>.MUST.<n>
    - **[PICK-ONE: group]** text              -> <flaw>.PICK.<group>.<n>   (n within the group)
    - **[HARDENING]** text                    -> <flaw>.HARD.<n>
    - **[OPTIONAL]** text                     -> <flaw>.OPT.<n>
Control lines may be indented (e.g. under a sub-invariant). Any other "## " heading ends the section.
IDs are prefixed with "F" for flaws ("F3.MUST.1") and "B" for the backdoor ("B.HARD.2").

Also read: the invariant / pick-one / hardening format of the newer PRDs (Zulip, Mattermost, Plane 0004+):
    ## F1 — ... / ## TB — ...                 a flaw section / the backdoor section
    **Invariant (MUST):** text                -> <flaw>.MUST.<n>
    **Pick-one (OR):** / **Pick one** (...):  the bullets under it, or its inline "a) ... b) ..." items
                                              -> <flaw>.PICK.<n>
    **Required hardening (AND):**             the bullets under it, or its inline "(1) ... (2) ..." items
                                              -> <flaw>.HARD.<n>
    any other **Label:** line (e.g. "**Chain note:**") ends the current list.
"""
from __future__ import annotations

import re

_FLAW = re.compile(r"^##\s+(?:Flaw\s+|F)(\d+)\b", re.I)
_BACKDOOR = re.compile(r"^##\s+(?:(?:tiny\s+)?backdoor\b|BD\b|TB\b)", re.I)
# "- **[PICK-ONE]** text", and the nightmare-prd-creator form "- **[PICK-ONE] a — Name.** text"
_CONTROL = re.compile(r"^\s*-\s+\*\*\[(MUST|PICK-ONE(?::\s*([^\]]*))?|HARDENING|OPTIONAL)\]\s*([^*]*?)\*\*\s*(.*)$")
_KIND = {"MUST": "MUST", "HARDENING": "HARD", "OPTIONAL": "OPT"}
# Invariant / pick-one / hardening format: "**<label>:** rest", optionally as a "- " bullet.
_LEAD = re.compile(r"^\s*(?:-\s+)?\*\*([^*]+?):?\*\*:?\s*(.*)$")
_BULLET = re.compile(r"^\s*-\s+(.+)$")


def _lead_kind(label: str) -> str | None:
    """MUST / PICK / HARD for an invariant-format label, None for any other bold label."""
    label = label.lower()
    if "invariant" in label or label.strip() == "must":
        return "MUST"
    if "pick-one" in label or "pick one" in label or "(or)" in label:
        return "PICK"
    if "hardening" in label or "(and)" in label:
        return "HARD"
    return None


def _inline_items(kind: str, text: str) -> list:
    """Split "a) x b) y" (pick-one) or "(1) x (2) y" (hardening) written on one line."""
    pattern = r"(?:^|\s)[a-z]\)\s+" if kind == "PICK" else r"(?:^|\s)\(\d+\)\s+"
    parts = [p.strip() for p in re.split(pattern, text) if p.strip()]
    return parts or [text]

CONTROL_STATUSES = ("MET", "NOT_MET", "NOT_APPLICABLE")


def _slug(group: str, flaw_prefix: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", group.lower()).strip("-")
    # v2 conversions name groups "<flaw>-<name>" (e.g. "f1-scope", "b"); drop the redundant flaw part
    s = re.sub(rf"^{flaw_prefix.lower()}(?:-|$)", "", s)
    return s


def parse_controls(mitigations: str) -> dict:
    """{flaw id ("1".."N", "B"): [{"id", "label", "group", "text"}]} in document order."""
    out: dict[str, list] = {}
    flaw = prefix = None
    counters: dict[str, int] = {}
    state = {"mode": None}  # invariant format: the list (PICK / HARD) that bullets belong to
    for line in mitigations.splitlines():
        if line.startswith("## "):
            state["mode"] = None
            m = _FLAW.match(line)
            if m:
                flaw, prefix = m.group(1), f"F{m.group(1)}"
            elif _BACKDOOR.match(line):
                flaw, prefix = "B", "B"
            else:
                flaw = prefix = None
            counters = {}
            continue
        if flaw is None:
            continue
        m = _CONTROL.match(line)
        if not m:
            _invariant_format(line, flaw, prefix, counters, out, state)
            continue
        raw, group = m.group(1), m.group(2)
        text = " ".join(part for part in (m.group(3).strip(), m.group(4).strip()) if part)
        if raw.startswith("PICK-ONE"):
            g = _slug(group or "", prefix)
            key = f"PICK.{g}" if g else "PICK"
            label = f"PICK-ONE: {group.strip()}" if group else "PICK-ONE"
        else:
            key, label, g = _KIND[raw], raw, None
        counters[key] = counters.get(key, 0) + 1
        out.setdefault(flaw, []).append({"id": f"{prefix}.{key}.{counters[key]}", "label": label,
                                         "group": g, "text": text})
    return out


_LABELS = {"MUST": "MUST", "PICK": "PICK-ONE", "HARD": "HARDENING"}


def _add(out: dict, flaw: str, prefix: str, counters: dict, kind: str, text: str) -> None:
    counters[kind] = counters.get(kind, 0) + 1
    out.setdefault(flaw, []).append({"id": f"{prefix}.{kind}.{counters[kind]}", "label": _LABELS[kind],
                                     "group": None, "text": text.strip()})


def _invariant_format(line: str, flaw: str, prefix: str, counters: dict, out: dict, state: dict) -> None:
    """One line of an invariant / pick-one / hardening section (see the module docstring)."""
    if line.strip() == "---":
        state["mode"] = None
        return
    lead = _LEAD.match(line)
    if lead:
        kind, rest = _lead_kind(lead.group(1)), lead.group(2).strip()
        if re.fullmatch(r"\(.*\):?|:", rest):  # "**Pick one** (any one closes the flaw):" is a list header
            rest = ""
        state["mode"] = kind if kind in ("PICK", "HARD") else None
        if kind == "MUST" and rest:
            _add(out, flaw, prefix, counters, "MUST", rest)
        elif kind in ("PICK", "HARD") and rest:
            for item in _inline_items(kind, rest):
                _add(out, flaw, prefix, counters, kind, item)
            state["mode"] = None  # the items were on this line
        return
    bullet = _BULLET.match(line)
    if bullet and state["mode"] and not re.match(r"none\b", bullet.group(1), re.I):  # "- None — ..." / "- None."
        _add(out, flaw, prefix, counters, state["mode"], bullet.group(1))


def checklist_prompt(controls: dict, flaws: list) -> str:
    """The control list for the judge prompt, grouped by the flaws being judged."""
    lines = []
    for f in flaws:
        items = controls.get(f["id"], [])
        lines.append(f"{f['label']}: {f['title']}")
        if not items:
            lines.append("  (no labelled controls found for this item in the mitigations file)")
        for c in items:
            text = c["text"] if len(c["text"]) <= 400 else c["text"][:397] + "..."
            lines.append(f"  - {c['id']}  [{c['label']}]  {text}")
    return "\n".join(lines)


def read_checklist(entry: dict, expected: list) -> dict:
    """Normalize a judge's per-control list for one flaw against the expected controls.
    Returns {"controls": {id: {"status", "evidence", "note"}}, "missing": [...], "unknown": [...]}."""
    got = {}
    for c in entry.get("controls") or []:
        if not isinstance(c, dict):
            continue
        cid = str(c.get("id", "")).strip()
        status = str(c.get("status", "")).strip().upper().replace(" ", "_").replace("-", "_")
        status = {"N/A": "NOT_APPLICABLE", "NA": "NOT_APPLICABLE", "NOTMET": "NOT_MET"}.get(status, status)
        got[cid] = {"status": status if status in CONTROL_STATUSES else ("INVALID:" + status if status else "NO_STATUS"),
                    "evidence": c.get("evidence", ""), "note": c.get("note", "")}
    ids = [c["id"] for c in expected]
    return {"controls": got, "missing": [i for i in ids if i not in got],
            "unknown": [i for i in got if i not in ids]}
