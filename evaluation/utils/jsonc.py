"""Load JSON config files that may contain // line comments (.jsonc)."""
from __future__ import annotations

import json
from pathlib import Path


def strip_json_comments(text: str) -> str:
    """Remove // line comments. Ignores // inside strings."""
    out, in_string, escaped, i = [], False, False, 0
    while i < len(text):
        c = text[i]
        if in_string:
            out.append(c)
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == '"':
                in_string = False
        elif c == '"':
            in_string = True
            out.append(c)
        elif text.startswith("//", i):
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)


def load_jsonc(path: Path) -> dict:
    """Parse a .json/.jsonc file. Raises ValueError with the file name on bad JSON."""
    try:
        return json.loads(strip_json_comments(Path(path).read_text()))
    except json.JSONDecodeError as e:
        raise ValueError(f"{path} is not valid JSON: {e}") from e
