# Contract: Export Package

A ZIP64 file, `<case>-<export ID>.zip`:

```text
natives/<custodian>/files/<path>
natives/<custodian>/calendar/<calendar>/<name>.ics
natives/<custodian>/contacts/<address book>/<name>.vcf
loadfile.csv
caselog.csv
README.txt
```

## Paths

- `/` separates segments. `.` and `..`, control characters, `\ : * ? " < > |`, trailing dots and spaces, and names reserved by Windows are replaced or prefixed with `_`.
- Segments are at most 200 bytes, paths at most 1,000 bytes; the file extension is kept.
- Paths are unique without regard to case or Unicode normalisation; duplicates get ` (2)`, ` (3)`, … before the extension.
- No path is absolute or leaves the folder; no symbolic links.

## `loadfile.csv`

UTF-8 with BOM, comma, quotes as in RFC 4180, CRLF. One row per included item, in package order.

| Column | Content |
|---|---|
| `item_reference` | See [rest-api.md](rest-api.md#item-references) |
| `custodian` | Account ID |
| `source` | `files`, `calendar`, `contacts` |
| `original_path` | Path as in Nextcloud |
| `packaged_path` | Path in this package |
| `original_name` | |
| `size` | Bytes, of the packaged content |
| `sha256` | Lower-case hexadecimal, of the packaged content |
| `created`, `modified` | ISO 8601 UTC, empty if unknown |
| `review_tags` | Separated by `; ` |
| `preserved_copy` | Empty for current items, otherwise the copy ID |
| `preserved_at`, `preserved_reason` | For preserved copies |

## `caselog.csv`

Same format: `time`, `actor`, `action`, `subject`, `details`. Complete up to the entry that records the export's creation.

## Formula protection

A value beginning with `=`, `+`, `-`, `@`, tab, CR, LF or `'` is written with one additional `'` in front. To restore: remove one leading `'` from every value that has one. `README.txt` states this rule and explains the columns.

## Items not included

Shown on the export and available as a separate CSV (`item_reference`, `not available`), not part of the package. Unknown items, items of other accounts, malformed references and items that failed to read are all `not available`.

`included + not available = requested`, after removing duplicate references.
