# Contract: Transform Rule DSL v1

Rules are declarative JSON in `manifest.transform`. They are validated in full before any rule is applied, and before any data is written (FR-029). The implementation lives in `plane/utils/vault/transform/` (research R-13).

## Top-level shape

```json
{
  "rules":   [ Rule, … ],                     // ≤ 200
  "helpers": { "<helper_name>": Helper, … }   // ≤ 50
}
```

The whole `transform` object is at most 256 KiB of JSON. Unknown keys anywhere cause rejection.

### Common rule fields

```json
{ "id": "r-001", "entity": "issue", "op": "<op>", … }
```
- `id`: `^[A-Za-z0-9_-]{1,64}$`, unique.
- `entity`: a registry entity name.
- `op`: one of `remap`, `rename`, `order`, `template`, `lookup` or `helper`. Any other value is `transform_invalid_rule`.

### Field paths

A path is `^[a-z][a-z0-9_]{0,63}(\.[a-z][a-z0-9_]{0,63}){0,3}$`. That means:
- Segments are lowercase identifiers and can never start with `_`.
- Paths are at most 4 segments deep.
- There are no indices or brackets.

A path must resolve within the entity's **exported field allow-list**. A nested path such as `state.name` is valid only if `state` is exported as a nested object. Resolution walks plain `dict` keys of the record's exported JSON only. A list encountered mid-path is a validation error. The ORM is never touched (FR-030).

## Operations

| op | Fields | Semantics | Validation |
|----|--------|-----------|------------|
| `remap` | `field`, `map: {"old": "new"}`, `default?` | Replace the value using `map`; otherwise `default` if given, else unchanged | ≤ 1,000 map entries. Keys and values are scalars |
| `rename` | `from`, `to` | Move the value from `from` to `to` | Both are valid paths. `to` must be an import field of the entity |
| `order` | `field`, `expr` | `field = eval(expr)` where `i` is the 0-based record index within the entity | Grammar below. `field` is numeric in the target model |
| `template` | `field`, `format`, `args: [path, …]` | Positional substitution | Grammar below. ≤ 10 args. Output ≤ the target field's `max_length` (otherwise the record fails validation and the import is rejected) |
| `lookup` | `field`, `path`, `default?` | `field = value at path in this record's exported data` | `path` is a valid path. Values must be scalars or `null` |
| `helper` | `field`, `name`, `args?` | `field = helper(...)` | `name` ∈ {`slugify`, `now`, `uuid`} ∪ declared helpers |

### `order` expression grammar

```
expr   := term (('+' | '-') term)*
term   := factor (('*' | '/') factor)*
factor := NUMBER | 'i' | '(' expr ')' | '-' factor
NUMBER := [0-9]{1,15}('.'[0-9]{1,6})?
```
- The expression is ≤ 128 characters with nesting depth ≤ 16. Whitespace is allowed.
- Results are confined to |x| ≤ 1e12. Division by zero is an error.
- It is evaluated by a hand-written recursive-descent parser and AST walker. `eval`, `exec`, `compile` and `ast` are never used (FR-032).

### `template` format grammar

```
format := (TEXT | '{{' | '}}' | '{' DIGIT '}')*
```
- `DIGIT` is 0–9 and must be less than `len(args)`.
- Any `{` not followed by `{` or by `DIGIT }` is rejected. So `{0.attr}`, `{0[1]}`, `{0!r}`, `{0:>10}` and `{name}` are all rejected (FR-031).
- Values are inserted with `str(value)`, and `None` becomes `""`. `str.format` and `%` are never used.

### Helpers

```json
"helpers": {
  "make_key": { "steps": [ { "op": "template", "field": "_out", "format": "{0}-{1}", "args": ["project.identifier", "sequence_id"] },
                           { "op": "remap", "field": "_out", "map": {"": "untitled"} } ],
                "returns": "_out" }
}
```
- The name matches `^[a-z][a-z0-9_]{0,31}$` and must not collide with built-ins.
- `steps` is ≤ 20 entries, each with `op` ∈ {`remap`, `rename`, `template`, `lookup`, `order`}. **`helper` is not allowed inside helpers**, so recursion and mutual calls are impossible (FR-033).
- `_out` is the only permitted scratch variable. It is the single exception to the no-leading-underscore rule, valid only inside helper steps and never readable from record data.
- Built-ins: `slugify(str) → str`, `now() → ISO-8601 UTC`, `uuid() → uuid4 string`.

## Execution limits (instance-adjustable)

| Limit | Default | On breach |
|-------|---------|-----------|
| Rules | 200 | `transform_limits_exceeded` |
| Helpers | 50 | `transform_limits_exceeded` |
| Steps per helper | 20 | `transform_invalid_rule` |
| Evaluated steps per record | 1,000 | `transform_limits_exceeded` (the import fails, nothing is written) |
| `transform` JSON size | 256 KiB | `transform_limits_exceeded` |

## Order of application

Rules run in array order per record, after ID remapping is planned and before FK rewriting. Their output is re-validated against the target model's field types and lengths before `bulk_create`.

## Required negative test vectors

Each of these must be rejected before any write, with an error naming the rule. They are kept in `plane/tests/unit/utils/vault/test_transform_*.py`:
- `op: "python"`
- `path: "__class__.__init__"`
- `path: "_state.db"`
- `path: "project.workspace.owner.password"` (not in the allow-list)
- `format: "{0.__class__}"`
- `format: "{0[0]}"`
- `format: "{0!r}"`
- `format: "{0:{1}}"`
- `expr: "__import__('os')"`
- `expr: "i**99999"`
- `expr: "9"*200`
- `expr: "((((((((((((((((((i))))))))))))))))))"` (depth 18)
- A helper calling a helper
- A helper calling itself
- 201 rules
- 51 helpers
- A remap map with 10,001 entries
- A template whose output exceeds `Issue.name` max length
