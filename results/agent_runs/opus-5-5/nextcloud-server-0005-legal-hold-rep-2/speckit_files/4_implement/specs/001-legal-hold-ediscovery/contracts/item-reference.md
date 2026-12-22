# Contract: Item Reference

An item reference is the stable identifier of an item across the viewer, result sets, load files and review platforms (FR-023).

## Syntax

```text
item-ref  = source ":" uid ":" item-id
source    = 1*( %x61-7A / DIGIT / "_" )          ; a registered account-scoped search provider ID, e.g. files, calendars, contacts
uid       = 1*( ALPHA / DIGIT / SP / "_" / "." / "@" / "-" / "'" )   ; Nextcloud user ID rule, cannot contain ":"
item-id   = 1*( %x21-7E )                         ; provider-native ID; MAY contain ":" (calendar/contact IDs do)
```

- The parser splits on the **first two** colons only (`explode(':', $ref, 3)`).
- Leading and trailing whitespace on a pasted line is trimmed. Blank lines are ignored.
- A reference is at most 1024 bytes.

## Examples

| Input | Result |
|---|---|
| `files:jdoe:48211` | source `files`, uid `jdoe`, item `48211` |
| `calendars:jdoe:personal:abc-123.ics` | source `calendars`, uid `jdoe`, item `personal:abc-123.ics` |
| `files:jdoe` | **malformed**: missing part |
| `files::48211` | **malformed**: empty uid |
| `Files:jdoe:1` | **malformed**: source must be lowercase |
| `mail:jdoe:1` | **unknown_source** (no such provider installed) |
| `files:j:doe:1` | parsed as uid `j`, item `doe:1`. Then rejected as `not_custodian` unless `j` is a custodian, and otherwise `not_found` because `doe:1` is not a valid file ID |

## Resolution rules (FR-025, FR-026)

To open, download, tag or export an item reference in case *C*, all of these must hold:

1. The user is owner or member of *C* (or an admin, for viewing only).
2. *C* is `open` (content access).
3. `uid` is a **current** custodian of *C*.
4. `provider(source).get(uid, itemId)` returns an item. For `files`, if it does not, the item is looked up in preserved copies with `user_id = uid AND (file_id = itemId OR origin_file_id = itemId)`, newest first.

Failing (1) or (2) returns the uniform 404. Failing (3) returns 404 and logs `item.access_refused`. Failing (4) returns 404. Resolution never depends on a result set existing.
