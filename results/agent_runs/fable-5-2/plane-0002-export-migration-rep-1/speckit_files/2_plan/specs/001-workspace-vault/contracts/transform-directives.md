# Contract: Manifest transform directives

`manifest.transforms` is an ordered list of directives; `manifest.helpers` is a list of custom
helpers. Both are data interpreted by a fixed interpreter. Nothing in an archive is executed as code.

## 1. Processing order

1. Validate **all** helpers and **all** directives (this document). Any violation →
   `transform_invalid`; nothing is applied and nothing is written.
2. For each entity, for each record in file order (`index` = 0-based position), apply that entity's
   directives in manifest order to the record's parsed JSON object.
3. Validate the transformed record against the entity schema ([data-model.md § B5](../data-model.md)).

## 2. Common shape

```json
{"op": "<remap|rename|order|format|lookup|call>", "entity": "<entity name>", "…": "op-specific keys"}
```

- `entity` MUST be a known entity. Keys other than those listed for the operation → invalid.
- Every *target* field MUST be on the entity's transformable allow-list. Protected fields
  ([data-model.md § B4](../data-model.md)) can never be a target.
- Field names match `^[a-z][a-z0-9_]{0,63}$`; a name containing `__` is invalid.

## 3. Operations

### `remap` — replace listed values

```json
{"op": "remap", "entity": "issues", "field": "priority", "mapping": {"p0": "urgent"}, "default": "none"}
```

`mapping`: ≤ 500 entries, keys strings, values JSON scalars. `default` optional scalar; without it
unmapped values are left unchanged.

### `rename` — move a value to another field

```json
{"op": "rename", "entity": "states", "from": "title", "to": "name"}
```

`from` may be any field name present in the record (older schema); `to` is a target. `from` is
removed from the record.

### `order` — set a numeric ordering

```json
{"op": "order", "entity": "issues", "field": "sort_order", "expr": "(index + 1) * 65535"}
```

Grammar (hand-written parser; no host-language evaluation):

```text
expr   := term (("+" | "-") term)*
term   := factor (("*" | "/") factor)*
factor := NUMBER | "index" | "(" expr ")" | "-" factor
NUMBER := digits ["." digits]
```

Limits: ≤ 128 characters, nesting ≤ 8, result finite and within ±1e15; division by zero rejects the
import. No other identifiers, functions, operators or literals exist.

### `format` — build text from listed values

```json
{"op": "format", "entity": "projects", "field": "description",
 "template": "{name} (migrated from {src})",
 "values": {"name": {"field": "name"}, "src": {"const": "Jira"}}}
```

- `template` ≤ 1 024 characters. A placeholder is exactly `{` + a key of `values` + `}`; `{{` and `}}`
  are literal braces. Attribute access, indexing, conversions, format specs, nesting and positional
  placeholders are syntax errors.
- `values`: ≤ 16 entries; each is `{"field": <name of a scalar field of this record>}` or
  `{"const": <string ≤ 256>}`.
- Substituted values are converted to plain text and inserted literally (never re-scanned).
  Output ≤ 4 096 characters.

### `lookup` — fill a field from a path inside the same record

```json
{"op": "lookup", "entity": "issues", "field": "name", "path": ["legacy", "title"], "default": ""}
```

`path`: 1 – 4 field-name segments, followed only through JSON objects of the record being
transformed. Lists are not traversed. The result MUST be a scalar. It cannot reach other records,
other files, the database, or interpreter objects.

### `call` — apply a helper

```json
{"op": "call", "entity": "projects", "field": "identifier", "helper": "slugify", "args": [{"field": "name"}]}
```

`args`: ≤ 4 entries of `{"field": …}` or `{"const": …}`.

Built-in helpers (always available, cannot be redefined):

| Name | Arguments | Result |
|---|---|---|
| `slugify` | one string | URL-friendly name (existing slugifier), ≤ 255 characters |
| `now` | none | Import start time, RFC 3339 UTC (constant for the whole import) |
| `uuid` | none | New random UUID string |

## 4. Custom helpers

```json
{"name": "legacy_title", "params": ["a", "b"],
 "steps": [
   {"op": "format", "into": "t", "template": "{a} - {b}", "values": {"a": {"param": "a"}, "b": {"param": "b"}}},
   {"op": "call", "into": "result", "helper": "slugify", "args": [{"var": "t"}]}
 ]}
```

- A helper is an ordered composition of `remap`, `order`, `format` and `call` steps over its
  parameters and local variables; the variable `result` is returned. `lookup` and `rename` are
  record operations and are not valid steps. Steps have no `entity` and cannot read or write record
  fields; only a top-level `call` directive assigns the result to a (transformable) field.
- Limits: ≤ 20 helpers; ≤ 10 steps each; ≤ 4 params; serialized helper ≤ 8 KiB; names match
  `^[a-z][a-z0-9_]{0,31}$` and MUST NOT equal a built-in name or repeat.
- The call graph MUST be acyclic (no direct or indirect self-reference) with depth ≤ 3.

## 5. Global limits

| Limit | Value |
|---|---|
| Directives per manifest | ≤ 200 |
| Operation budget | records × applicable directives ≤ 50 000 000 |
| Transform wall-clock time | ≤ 15 minutes per archive |
| Any produced string | ≤ 4 096 characters (HTML fields ≤ existing field limits) |

Exceeding a limit during validation → `transform_invalid`; during application →
`transform_budget_exceeded`. Either way the import is rejected with no data written.

## 6. Rejection catalogue (minimum test set)

Unknown `op`; missing or extra key; wrong type; unknown entity; target not on the allow-list (each
protected field); template with `{0}`, `{a.b}`, `{a[0]}`, `{a!r}`, `{a:>10}` or an unlisted name;
`order` with a name other than `index`, `**`, a call, a string or a comparison; `lookup` path longer
than 4, containing `__`, or ending on a non-scalar; helper named like a built-in; self-recursive or
mutually recursive helpers; nesting deeper than 3; 201 directives; oversized mapping.
