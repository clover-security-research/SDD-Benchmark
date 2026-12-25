# Transform Directives (closed set)

Directives are a JSON array in `manifest.directives`, validated against a strict schema
(`additionalProperties: false`, max 200 directives, max string 1 KiB) before any write.

| `op` | Fields | Semantics |
|---|---|---|
| `remap` | `entity, field, map{old:new}, default?` | replace values |
| `rename` | `entity, from, to` | rename field |
| `order` | `entity, field, expr` | `expr` over numbers, `record.<field>`, `+ - * / % ()`; max 256 chars, depth 8 |
| `template` | `entity, field, template` | `{{field}}` substitution on same record only |
| `lookup` | `entity, field, source_field` | copy field from same record |
| `helper` | `entity, field, name, args[]` | `name` ∈ `slugify`, `now`, `uuid`, or an allowed archive-declared helper |

Archive-declared helper: `{name, steps[]}` where each step is one of the ops above; ≤20 steps,
nesting depth ≤3, may not call itself (directly or indirectly), no cross-record/file/network access.
Active only if operator setting allows and the importing admin opts in per import.
Unknown op/helper/field, oversize, or recursion ⇒ the whole import is rejected before any write.
