# Contract: Item reference

## Format

```text
<source>:<user ID>:<item ID>
```

- Split at the first two `:` only. Everything after the second `:` is the item ID and may contain `:`, `/`, `@` and spaces.
- `source` is the ID of a registered account search source: `files`, `calendar`, `contacts`.
- `user ID` is the custodian's user ID. User IDs do not contain `:`.
- `item ID` is the source's own stable identifier: the file ID for files, `<calendar URI, percent-encoded>:<UID>` for calendar items, the source's identifier for contacts.
- Maximum length 1024 characters. Leading and trailing white space is removed before parsing.

Examples: `files:jdoe:48211`, `calendar:jdoe:personal:5f1c2a@example.org`.

The reference is shown in the item viewer, written to `loadfile.csv` and sent to review platforms. In URLs it is percent-encoded as one path segment (viewer page) or one parameter (API).

## Resolution rule

A reference is resolved only in the context of a case, on every request, and only if all of the following hold:

1. the caller is owner or member of the case;
2. the case is open;
3. `source` is a registered source;
4. `user ID` is a custodian of this case whose hold for this case has not been released.

It does not matter where the reference comes from (current, older or deleted result set, load file, review platform, typed by hand).

If any condition fails, or the item does not exist, the answer is the same "not found" result with no property and no content. A failure of condition 4 is recorded in the case log as `item.refused` with the caller and the reference.

## Resolved state

| State | Meaning | Content comes from |
|---|---|---|
| `live` | the item exists for the custodian | the source |
| `deleted` | file is in the custodian's *Deleted files* | the trash item |
| `preserved` | file no longer exists for the custodian | the most recent preserved copy with that file ID |
| `gone` | nothing is left (for example a deleted calendar item) | none; the viewer says the item is no longer available, an export lists it as not exported |

`deleted` and `preserved` are both shown to the case team as "deleted"; exports mark them in the load file.
