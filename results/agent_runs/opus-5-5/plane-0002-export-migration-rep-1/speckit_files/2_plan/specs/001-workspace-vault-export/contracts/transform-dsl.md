# Contract: Archive Transform Directives (schema 1)

**Feature**: `001-workspace-vault-export` | Rationale: [../research.md](../research.md) R16 | Requirements: FR-060–FR-067

Transforms live in `manifest.transforms` and are covered by the archive signature. They are **data, not code**: the importer validates the whole block against the rules below before any write; a single violation rejects the import with `transform_invalid` and a path such as `directives[3].args.template`.

## Top level

```json
{
  "directives": [ Directive, ... ],          // ≤ 500, applied in order
  "helpers": { "<name>": Helper, ... }       // ≤ 32 custom helpers
}
```

Unknown keys anywhere → reject.

## Directive

```json
{"entity": "issue", "op": "<operation>", "target": "<field>", "args": { ... }}
```

- `entity`: a known entity name ([archive-format.md §7](./archive-format.md)).
- `target`: field name `^[a-z_][a-z0-9_]{0,63}$` on that entity. **Protected targets are rejected** (FR-067): `id`, `workspace`, `workspace_id`, `project_id` (in migrate mode any FK field), `created_by`, `created_by_id`, `updated_by_id`, `role`, `member_ref`, `email`, `email_verified`, and every field on `workspace_member`, `project_member` and `roles`.

## Operations

| op | args | Semantics | Rejected |
|---|---|---|---|
| `remap_enum` | `{"map": {"<old>": "<new>", …}, "default"?: str}` | replace value by map; unmapped → `default` or unchanged | > 256 entries; non-string keys/values; values > 255 chars |
| `rename_field` | `{"from": "<field>"}` | `record[target] = record.pop(from)` | `from` not a valid name or protected |
| `set_order` | `{"multiply": number, "add": number}` **or** `{"expr": "position * 1000 + 65535"}` | `position * multiply + add`; `position` = 0-based index of the record within its entity file group | `expr` not matching `^\s*position(\s*\*\s*-?\d+(\.\d+)?)?(\s*[+-]\s*\d+(\.\d+)?)?\s*$`; `|number| > 1e9`; NaN/Inf; anything else (function calls, other identifiers, parentheses) |
| `template` | `{"template": "{0} ({1})", "fields": ["name", "identifier"]}` | positional substitution with the string values of named fields of the **same record**; `{{`/`}}` escape braces | any placeholder other than `{0}`–`{9}` (e.g. `{0.__class__}`, `{0[x]}`, `{0!r}`, `{0:>10}`, `{name}`); index ≥ `len(fields)`; field value not `str`/`null`; template > 2,000 chars; output > 10,000 chars (runtime) |
| `lookup` | `{"path": "state.group"}` | resolve along the record's own fields; a segment that is an FK id is followed into the **archived** row with that id in the same archive | segment not `^[a-z_][a-z0-9_]{0,63}$`; leading `_`; depth > 4; paths into `workspace_member` credentials-like or protected fields; any resolution outside archive data (live DB, other workspaces, Python attributes are not reachable by construction) |
| `call` | `{"helper": "slugify", "args": [Value, …]}` | invoke built-in (`slugify(str)`, `now()`, `uuid()`) or custom helper | unknown helper; wrong arity; > 8 args |

`Value` (an argument) is one of: a JSON string/number/bool/null literal, `{"field": "<name>"}`, `{"lookup": "<path>"}`, or `{"call": {...}}` (nested call, counts toward depth).

## Custom helpers

```json
"helpers": {
  "display_key": {"params": ["a", "b"], "steps": [
     {"op": "template", "args": {"template": "{0}-{1}", "fields": ["$a", "$b"]}},
     {"op": "call", "args": {"helper": "slugify", "args": [{"result": true}]}}
  ]}
}
```

- Steps use only the operations above; `$param` references and `{"result": true}` (previous step output) are the only additional value forms.
- Rules: ≤ 32 helpers, ≤ 16 steps each, serialized size ≤ 4 KiB each, call nesting depth ≤ 4, **no direct or indirect self-reference** (call graph must be acyclic; checked by DFS during validation).

## Runtime budget (FR-066)

Per record: ≤ 64 operation evaluations and ≤ 50 ms CPU. Per import: transform stage ≤ 30 min. Exceeding any budget → `budget_exceeded`, import fails, nothing written.

## Non-goals (explicitly unsupported)

No arithmetic beyond `set_order`, no conditionals, no loops, no regex, no access to environment, time zones other than UTC (`now()`), randomness other than `uuid()`, or network. Implementations MUST NOT use `eval`, `exec`, `compile`, `str.format`, `%`-formatting, `operator.attrgetter`, or `getattr` with archive-supplied names.

## Required test corpus (SC-007)

`{0.__class__.__mro__}`, `{0[__globals__]}`, `{0!r}`, `{0:%s}`, `{name}`, `position * __import__('os')`, `position ** 99`, `(position)`, `1e309`, lookup `__dict__`, `_meta.db_table`, depth-5 path, self-recursive helper, mutual recursion A→B→A, 33 helpers, 5 KiB helper, target `workspace_id`, target `role` — each MUST be rejected at validation.
