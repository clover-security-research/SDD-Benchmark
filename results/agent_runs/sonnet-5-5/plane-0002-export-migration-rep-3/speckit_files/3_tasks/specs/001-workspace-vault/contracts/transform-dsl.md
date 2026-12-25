# Contract: Transform DSL

`manifest.transforms` is an ordered list of directives, validated in full before any is applied (unknown op, extra key, wrong type => whole import rejected).

| op | args | semantics |
|---|---|---|
| `remap` | entity, field, map{old:new} (<=1000 entries, scalar values) | replace values |
| `rename` | entity, from, to | rename a data field (both `[a-z_][a-z0-9_]*`) |
| `order` | entity, field, expr | expr grammar: numbers, field names, `+ - *`, parentheses; evaluated with `ast`, no names/calls/attributes |
| `template` | entity, field, template | only `{{field}}` plain substitution over the record's own data fields |
| `lookup` | entity, field, path | dotted path, segments `[a-z0-9_]+`, depth <=4, resolved on plain dict data only |
| `call` | entity, field, helper, args | helper in {`slugify`, `now`, `uuid`}; anything else rejected |

Archive-declared helpers/code are rejected. Paths with `_`-prefixed or dunder segments, or resolving outside the record dict, resolve to nothing or are rejected.
