# Contract: Transforms and helpers

Supplied when exporting, checked then, signed into the archive, and checked again on import. Data only: no expression
strings, no `eval`, no Django or Jinja templates, no `str.format`.

```json
{
  "transforms": [
    {"entity": "issues", "op": "map_value", "field": "priority", "map": {"urgent": "high"}, "default": "keep"},
    {"entity": "issues", "op": "rename_field", "from": "point", "to": "external_estimate"},
    {"entity": "issues", "op": "set_order", "field": "sort_order", "base": 65535, "step": 10000},
    {"entity": "issues", "op": "template", "field": "name", "template": "[{{project.identifier}}] {{name}}"},
    {"entity": "cycles", "op": "lookup", "field": "description", "path": "logo_props.name"},
    {"entity": "labels", "op": "call", "field": "name", "helper": "tidy", "args": [{"path": "name"}]}
  ],
  "helpers": {
    "tidy": {"params": ["value"], "steps": [{"op": "call", "helper": "slug", "args": [{"param": "value"}]}]}
  }
}
```

| Operation | Rule |
|---|---|
| `map_value` | scalar to scalar; `default` is `keep` or a constant; target must be valid for the field |
| `rename_field` | both names must be on the entity's allowlist or be an unknown source field; never overwrites a present value |
| `set_order` | `base + position × step`; finite numbers only; result within ±1e15 |
| `template` | `{{path}}` substituted once; inserted text is not scanned again |
| `lookup` | dotted path of dictionary keys and list indexes |
| `call` | one built-in (`slug`, `now`, `new_id`) or archive helper |

- **Paths** walk plain dictionaries and lists parsed from the record, at most 8 steps. Attribute access is never used. A
  segment starting with `_` is refused. `project` and `state` are plain, read-only extracts from the archive itself.
- **Writable fields** are an allowlist per entity in the registry. Always refused: `id`, any reference field, workspace,
  project, authors, owners, members, roles, `access`, `network`, deletion and archive marks, `asset`, storage and external identity fields.
- `now` is fixed at the start of the import, so preview and apply agree. `new_id` is derived from the job, rule and record for the same reason.
- **Helpers** take declared parameters and combine only the operations above on values. A name equal to a built-in, an
  undefined name, direct or indirect recursion, or exceeding a limit rejects the import. The call graph is checked before anything runs.
- Every rule is validated before any is applied. One bad rule rejects the import with `transform_invalid`, its index and a reason code.
- Results go through the same validation and sanitisation as any other imported value.
- Limits: 200 rules, 50 helpers, 20 steps each, call depth 5, 64 KiB per result, 50 ms per record.

## Clarifications made during implementation

- Helper steps have no `entity` or `field`: `call` (`helper`, `args`), `template` (`template`), `map_value` (`value`,
  `map`, `default`), `lookup` (`value`, `path`) and `set_order` (`base`, `step`). The name `result` stands for the
  value of the step before, `{"param": "result"}` or `{{result}}`. A helper returns the value of its last step.
- `position` in `set_order` starts at 0 and counts the entity's records in archive order.
- A `lookup` whose path is missing from a record leaves the field unchanged.
