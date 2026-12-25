# Contract: transform instructions and helpers

Implemented by `plane/vault/transforms/`. The engine works on plain dictionaries. It has no access to models, settings, files or the network.

## Where they appear

`manifest.processing` maps an entity name to an ordered list of instructions. `manifest.helpers` maps a helper name to a definition. Everything is validated before anything runs; unknown keys, wrong types and out-of-range values reject the archive with `invalid_transform`.

## Instructions

| `op` | Fields | Effect |
|---|---|---|
| `remap_enum` | `field`, `map`, optional `default` | Replaces the value using `map`. An unmapped value is kept, or set to `default` |
| `rename_field` | `from`, `to` | Moves a value. Fails if `to` already has one |
| `set_order` | `field`, `start`, `step` | Sets `start + position × step`, with finite numbers |
| `template` | `field`, `template`, `args` | Substitutes `{0}`, `{1}`… with the values of `args` |
| `lookup` | `field`, `key`, and either `table` or `entity` with `select` | Reads from an inline table, or from a related archived record |
| `call` | `helper`, `field`, `args` | Stores the result of a helper |

An argument is `{"field": "name"}`, `{"value": <string, number, boolean or null>}`, or, inside a helper, `{"arg": 0}`.

- `position` is the record's index within its entity file, starting at 0.
- Templates accept only `{` digits `}`; `{{` and `}}` are literal braces. Attributes, indexing, conversions and format specifications are rejected.
- `lookup` by `entity` is limited to a record that the current record references directly. `select` must be a scalar field of that entity.

## Helpers

Built-in: `slugify(text)`, `now()` (the time the import was confirmed, the same for every record) and `uuid()` (a random string).

A custom helper is `{"params": 2, "steps": [...], "returns": <argument>}`. Its steps may use every instruction except `call` to another custom helper, and write only to local names beginning with `$`. Names match `^[a-z][a-z0-9_]{0,63}$` and must not match a built-in name.

## Fields that can be written

Each entity in the registry has a `transformable` list. These are never on it, and any instruction that writes to them is rejected during validation:

- `id`, `workspace`, `project`, and every reference to another record
- `created_by`, `updated_by`, `owned_by`, `actor`, and every person reference
- `created_at`, `updated_at`, `deleted_at`
- `access`, `network`, `guest_view_all_features`, and anything in `person`
- `entry`, `type`, `size` and `sha256` of an attachment

## Limits

Limits are in [research.md, R25](../research.md#r25-limits-set-by-planning). Exceeding one rejects the archive with `transform_limit_exceeded`. After transformation, records pass the normal validation and HTML sanitization.
