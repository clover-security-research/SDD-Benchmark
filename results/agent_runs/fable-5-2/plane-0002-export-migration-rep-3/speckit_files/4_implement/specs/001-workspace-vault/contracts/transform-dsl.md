# Contract: Transform Directives (format version 1)

Transforms are declarative instructions in the manifest's `transforms` and `helpers` arrays, applied to records during import before record validation. This contract is the complete, closed definition (FR-026–FR-029). There is no expression syntax anywhere: every directive is plain JSON data that selects one of the operations below.

## Guarantees

- Nothing in an archive is parsed as an expression, evaluated, formatted with a format-string facility, or used to look up attributes, modules, settings or database rows.
- An operation can read only the plain JSON values of the **one record** it is applied to, plus that record's zero-based `position` within its entity.
- An operation can write only to a field in the target allow-list for that entity.
- All directives and helpers are validated before any is applied. One invalid item rejects the whole import with `invalid_transform`, before any data is written.
- Transform output is then validated and sanitised exactly like any other imported value.

## Directive

```json
{"entity": "work_items", "target": "name", "apply": { <operation> }}
```

- `entity` must be an entity name from the archive format.
- `target` must be in that entity's allow-list (below).
- Unknown keys → invalid.

## Operations

A *source field* is a top-level field name of the record matching `^[a-z][a-z0-9_]{0,62}$`. A *scalar* is a string, number, boolean or null.

| `op` | Shape | Behaviour | Bounds |
|---|---|---|---|
| `remap` | `{"op": "remap", "field": <source field>, "map": {"old": <scalar>, …}, "default": <scalar>?}` | Replaces the field's value by the mapped value; unmapped values are kept unless `default` is given | ≤ 256 map entries; keys are strings compared with the string form of scalar values |
| `rename` | `{"op": "rename", "from": <source field>}` | Takes the value of `from` (which may be a field not known to this version, as produced by an older format) | `from` is removed from the record after use |
| `order` | `{"op": "order", "base": <number>, "step": <number>}` | `base + step × position` | Finite numbers, absolute value ≤ 1e12; target must be a numeric ordering field |
| `template` | `{"op": "template", "parts": ["literal", {"field": <source field>}, …]}` | Concatenates literals and the string form of scalar field values, in the fixed positions given | ≤ 16 parts; literals ≤ 256 characters; a non-scalar field value is invalid at apply time (record rejected) |
| `lookup` | `{"op": "lookup", "path": ["key", "key", …], "default": <scalar>?}` | Walks the record's own nested objects by exact key | 1–4 keys, each matching the source-field pattern; only JSON objects are traversed (no arrays, no index or wildcard); the result must be a scalar |
| `call` | `{"op": "call", "helper": "<name>", "input": <operation>?}` | Applies a built-in or custom helper to the target's current value, or to the result of `input` | `input` nesting counts toward depth |

## Built-in helpers

| Name | Effect |
|---|---|
| `trim` | Strip leading and trailing whitespace from a string |
| `lowercase` / `uppercase` | Case conversion of a string |
| `truncate_255` | Keep the first 255 characters |
| `empty_to_null` | Turn `""` into `null` |
| `to_string` | String form of a scalar |

Built-ins take no parameters and cannot be redefined.

## Custom helpers

```json
{"name": "tidy_name", "steps": [ <operation>, … ]}
```

A helper is a pipeline: each step receives the previous step's value. Steps may be any operation above.

| Rule | Limit |
|---|---|
| Name pattern | `^[a-z][a-z0-9_]{0,31}$`, not equal to any built-in name, unique within the manifest |
| Number of custom helpers | ≤ 32 |
| Steps per helper | ≤ 16 |
| `call` graph | must be acyclic — a helper may not reach itself directly or through other helpers |
| Nesting depth (helper calls plus `input` nesting) | ≤ 4 |
| Output | a scalar of at most 65,536 characters, and never longer than the target field allows |
| Total directives per manifest | ≤ 256 |

## Target allow-list

Only ordinary content fields. Anything not listed cannot be a `target`.

| Entity | Allowed targets |
|---|---|
| `projects` | `name`, `description`, `emoji`, `sort_order` |
| `states` | `name`, `description`, `color`, `sequence` |
| `labels` | `name`, `description`, `color`, `sort_order` |
| `cycles`, `modules` | `name`, `description`, `sort_order` |
| `work_items` | `name`, `description_html`, `priority`, `sort_order`, `start_date`, `target_date` |
| `comments` | `comment_html` |
| `pages` | `name`, `description_html`, `sort_order` |

Never targetable, on any entity: `id`; any reference to another record or person; workspace or project ownership; `created_by` and other authorship fields; membership, role and permission fields (the `members`, `project_members` and `roles` entities accept no directives at all); `deleted_at`, `archived_at` and other lifecycle markers; asset records.

## Validation outcome

| Situation | Result |
|---|---|
| Unknown `op`, unknown key, wrong type, limit exceeded, disallowed `target`, unknown or cyclic helper, redefinition of a built-in | Import rejected (`invalid_transform`) before any write; the report names the directive index and the rule |
| Directive valid but a record's data does not fit it at apply time (e.g. `template` over a non-scalar) | That is a record validation failure: the import is rejected in preflight (`invalid_record`) |
| Empty `transforms` and `helpers` | Normal case for platform-produced archives |
