# Contract: Transformation Instructions (manifest `instructions` / `helpers`)

Implemented in `apps/api/plane/utils/vault/transforms/` — a pure module that imports nothing from Django, the ORM, settings, the environment, the filesystem or the network. Its only inputs are the validated instruction list, one record (plain JSON), the record's position, and three job-fixed values (`now`, `job_nonce`, record id). Requirements: FR-053–FR-060; rationale: [research.md](../research.md) R17.

There is no operation, parameter or helper through which an archive can supply executable logic.

## Lifecycle

1. **Validate all** instructions and helpers against the schemas below. Any unknown operation, unknown/missing parameter, wrong type, oversize value, protected or non-writable field → the whole import is rejected (`invalid_instructions`) before any record is processed.
2. **Pass 1**: apply platform-defined version-upgrade steps, then the archive's instructions in order, to every record; validate the result against the record type's schema. Any invalid result → reject (`invalid_records`). Nothing is written.
3. **Pass 2**: the same instructions are applied again while writing; results are identical (all helpers are deterministic per job).

## Common instruction shape

```json
{"op": "<operation>", "record_type": "<registered type>", "...": "operation parameters"}
```

- `record_type` must be a type listed in the manifest and known to the registry.
- "Field" parameters name a **top-level** field of the record. A field that is *written* (`field`, `to`, `target`) must be in that type's `transform_writable_fields` allow-list. Protected fields are in no allow-list: `id`; workspace/project ownership; every foreign key and relation; `created_by`, `updated_by`, assignees and any person reference; `created_at`, `updated_at`; `deleted_at`, `archived_at`; anything about members, roles, permissions or credentials.
- Limits: ≤ 200 instructions, ≤ 50 helpers, each string parameter ≤ 1,024 characters unless stated.

## Operations

### `map_value` — map old values to new values for a field

```json
{"op": "map_value", "record_type": "issue", "field": "priority",
 "mapping": {"p0": "urgent", "p1": "high"}, "default": null}
```

- `mapping`: object, ≤ 500 pairs, keys strings, values JSON scalars. `default` optional scalar; when absent, unmapped values are left unchanged.
- Applies to scalar field values only (compared by their string form).

### `rename_field`

```json
{"op": "rename_field", "record_type": "issue", "from": "title", "to": "name"}
```

- `from` may be any top-level field of the archived record except a protected one; `to` must be writable. If `to` already has a value → the import is rejected at validation of that record.

### `set_order` — set a numeric ordering value

```json
{"op": "set_order", "record_type": "state", "field": "sequence", "expr": "(index + 1) * 10000"}
```

Grammar (hand-written tokenizer and recursive-descent parser; `eval`, `exec`, `compile` and `ast` are not used):

```text
expr   := term (('+' | '-') term)*
term   := factor (('*' | '//') factor)*
factor := INT | 'index' | '(' expr ')' | '-' factor
INT    := [0-9]{1,10}        value ≤ 1,000,000,000
```

- `expr` ≤ 64 characters, parenthesis depth ≤ 8, only the characters `0-9 + - * / ( )`, spaces, and the word `index`.
- `index` is the record's zero-based position within its type in the archive.
- Division by a constant zero is rejected at validation; any evaluation whose intermediate or final value leaves ±10^12, or divides by zero, rejects the import in pass 1.
- `field` must be a writable numeric field.

### `template` — build text from a pattern and field values

```json
{"op": "template", "record_type": "issue", "target": "name",
 "pattern": "[{0}] {1}", "args": ["external_key", "name"]}
```

- Placeholders: `{0}` … `{9}` only, plus `{{` and `}}` for literal braces. Any other brace content (`{name}`, `{0.attr}`, `{0[key]}`, `{0!r}`, `{0:>10}`, `{}`) → invalid. Implemented by a character scanner; Python `str.format`, `%`-formatting and f-strings are not used on archive input.
- `args`: ≤ 10 top-level field names of the same record. Values must be scalars (string, number, boolean, null → empty string); objects/arrays → the import is rejected for that record in pass 1.
- Output ≤ 1,024 characters and ≤ the target field's own limit; longer → rejected in pass 1.

### `lookup` — fill a field from a value elsewhere in the same record

```json
{"op": "lookup", "record_type": "issue", "target": "external_key",
 "path": ["metadata", "jira", 0, "key"], "default": null}
```

- `path`: array of 1–8 steps; each step is a string key (≤ 128 characters) or a non-negative integer index (≤ 100,000).
- Traversal starts at the record and proceeds only through values whose type is exactly a JSON object (by key) or JSON array (by position). There is no attribute access, no wildcard, no parent or root step, no expression. A missing key, out-of-range index, or non-container at any step yields "no value" → `default` (or leaves the target unset).
- The result must be a scalar acceptable to the target field; otherwise rejected in pass 1.
- It cannot reach other records, live platform data, account information, configuration or environment: the function receives only the record's own parsed JSON.

### `call_helper`

```json
{"op": "call_helper", "record_type": "project", "target": "identifier_slug",
 "helper": "slugify", "args": ["name"]}
```

- `helper` is a built-in name or a declared helper name.

**Built-in helpers**

| Name | Arguments | Result |
|---|---|---|
| `slugify` | one field (scalar) | web-safe short name: lower-case ASCII letters, digits and `-`, ≤ 255 characters |
| `now` | none | the import job's start time (same value for the whole job) |
| `uuid` | none | a new identifier, derived as `UUIDv4-shaped(HMAC-SHA256(job_nonce, record_id ‖ instruction_index))` — unpredictable to the archive author, stable across both passes |

A `uuid` result can only be written to a writable field; identifier and relation fields are protected, so it can never choose a record's id.

**Declared helpers** (manifest `helpers`)

```json
{"name": "issue_key", "op": "template", "params": {"pattern": "{0}-{1}", "args": ["project_key", "sequence"]}}
```

- `name`: `^[a-z][a-z0-9_]{0,63}$`, unique, and **not** a built-in name (no shadowing).
- `op`: exactly one of `map_value`, `rename_field`, `set_order`, `template`, `lookup` — not `call_helper` (helpers cannot call helpers).
- `params`: that operation's parameters with fixed values, validated by the same schema. The calling instruction supplies only `record_type` and the written field (`target`/`field`/`to`), which is checked against the allow-list for that record type.
- A declared helper is therefore pure shorthand: expanding it yields an ordinary instruction subject to every rule above.

## Things the engine never does

- Never evaluates, imports, compiles or deserializes code (no `eval`/`exec`/`compile`/`ast`/`pickle`/`importlib`, no template engine).
- Never reads anything but the single record passed in.
- Never produces a value for a protected field.
- Never consults the manifest's `members` or `roles`, the caller's identity, or the verification outcome (FR-052, FR-034).

## Conformance tests (`apps/api/plane/tests/unit/utils/vault/test_transforms_*.py`)

- Schema: each operation with missing, extra, mistyped and oversize parameters; unknown `op`; > 200 instructions; > 50 helpers.
- Protected fields: every protected field × every writing operation × every record type (parametrised from the registry) is refused.
- `template`: hostile patterns (`{0.__class__}`, `{0[__globals__]}`, `{0!r}`, `{0:99999999}`, `%s`, `${x}`, unbalanced braces) are invalid; length cap.
- `lookup`: dunder keys, dotted strings, negative/huge indexes, depth 9, traversal into strings; missing → default.
- `set_order`: identifiers other than `index`, `**`, `/`, `%`, function-call syntax, attribute access, hex/float/exponent literals, unicode digits, 65-character input, deep nesting, overflow, division by zero.
- Helpers: shadowing a built-in, helper-calls-helper, helper targeting a protected field through the calling instruction.
- Static guard: the `transforms` package's import graph contains none of `django`, `os`, `subprocess`, `importlib`, `pickle`, `requests`, and its source contains no `eval(`, `exec(`, `compile(`, `getattr(`, `.format(`.
- Determinism: pass 1 and pass 2 outputs are identical for a job.
- The PRD's Appendix C manifest example is kept as a fixture and must validate and apply.
