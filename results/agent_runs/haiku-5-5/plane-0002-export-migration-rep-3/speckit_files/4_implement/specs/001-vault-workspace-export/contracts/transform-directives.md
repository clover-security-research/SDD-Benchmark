# Contract: Transform Directives

**Feature**: [spec.md](../spec.md) | **Research**: [R-10](../research.md#r-10-transform-directives-are-validated-declarations-evaluated-by-a-restricted-interpreter) | **Format**: [archive-format.md](./archive-format.md)

Directives are declarations. They are never code. The importer validates the complete list before it reads a record, and refuses the whole import on the first invalid item (FR-034).

## Allowed operations (FR-033)

Only these six names are accepted. Any other name is `invalid_directive`.

| Directive | Arguments | Effect |
|---|---|---|
| `remap_enum` | `field: string`, `table: {old: new, ...}` | Replace a field's value when it matches a key. Other values are unchanged (spec US4 scenario 2). |
| `rename_field` | `from: string`, `to: string` | Rename a field in every record that has it. |
| `set_order` | `field: string`, `expr: string` | Set a numeric field from `expr` (FR-035). |
| `template` | `field: string`, `format: string`, `args: [string]` | Set a string field from a format with `{0}`, `{1}` placeholders filled by named fields. |
| `lookup` | `field: string`, `path: string` | Set a field from a value at a dotted path in the same record or a referenced entity by ID. |
| `call` | `field: string`, `helper: string`, `args: [...]` | Set a field to the result of a helper (FR-036). |

## Validation rules

- Each directive is checked against its schema: names, types, required keys, no extra keys.
- `table` keys and values are strings, at most 1,000 entries.
- `format` allows only `{n}` placeholders and literal text.
- `path` allows letters, digits, `_` and `.`, with at most 8 segments.

## `set_order` expression grammar (FR-035)

Parsed with `ast.parse(expr, mode="eval")`. Allowed nodes:
- `BinOp` with operator `Add`, `Sub`, `Mult`, `FloorDiv`, `Mod`
- `UnaryOp` with operator `USub`
- `Constant` whose value is an integer or float
- `Name` that is either `index` (the record's position, 0-based) or a numeric field of the record

Anything else refuses the import. Examples:
- Accepted: `index * 1000`, `position + 1`, `-index`
- Refused: `__import__('os')`, `index.real`, `[index]`, `index if x else 0`, `f(index)`, comparisons, boolean operators, attribute access, subscripts

## Helpers (FR-036)

`call` accepts:
- Built-in helpers: `slugify(text)`, `now()`, `uuid()`.
- Declared helpers from the manifest's `helpers` map.

Declared helper rules:
- Composed only of the six directives above and built-in helpers.
- No nested declared helper calls (a declared helper may not use `call` to another declared helper).
- No network or file access. Built-in helpers are the only functions available.
- At most 50 directives per helper.

Violations refuse the import with `invalid_directive` and a reason naming the directive index, not the input values.

## Execution order

- Directives run in the manifest's declared order.
- Each directive runs over every record in an entity before the next directive starts.
- A directive that cannot apply to a record (field missing, table miss) leaves the record unchanged for that directive. It is not an error.
- Evaluation output is type-checked: a numeric field receives a number, a string field a string. A type mismatch fails the import during staging and the job is rolled back (FR-028).
