# Contract: Export package

An export is one ZIP file (ZIP64 when needed).

```text
<export>.zip
├── loadfile.csv
├── caselog.csv
├── <custodian>/<path>/<file>          natives
└── <custodian>/_calendar/<name>.ics   calendar items; contacts under _contacts/<name>.vcf
```

## Paths inside the package

- `<custodian>` is the user ID with every character outside letters, digits, `.`, `_`, `-`, `@` replaced by `_`.
- `<path>` is the item's path relative to the custodian's files. Each segment is taken literally except: empty, `.` and `..` segments are dropped; `\`, control characters and a leading drive prefix are replaced by `_`; no entry is absolute. An entry can therefore never leave its custodian folder.
- If two items map to the same entry name, the later one gets ` (2)`, ` (3)`, … before the extension. The load file always carries the original name and path.

## `loadfile.csv`

UTF-8 with byte order mark, comma-separated, RFC 4180 quoting, CRLF line ends, one header line, one line per requested item.

| Column | Content |
|---|---|
| `item_ref` | item reference |
| `custodian` | user ID |
| `source` | `files`, `calendar`, `contacts` |
| `path` | original path |
| `original_name` | original file name |
| `package_path` | entry name inside the ZIP; empty if not exported |
| `size` | bytes written |
| `sha256` | SHA-256 of the bytes written, lower-case hex |
| `created` | ISO 8601 UTC; empty if the source does not know it |
| `modified` | ISO 8601 UTC |
| `review_tags` | tags of this case, separated by `;` |
| `state` | `exported`, `exported_from_preserved_copy`, `not_exported` |
| `reason` | for `not_exported`: `unavailable`, `invalid`, `duplicate`, `failed` |

## `caselog.csv`

Same CSV conventions. Columns: `time` (ISO 8601 UTC), `actor`, `action`, `subject_type`, `subject`, `details`. Contains the case log up to the moment the export was built.

## Formula-safe values

Any cell whose value begins with `=`, `+`, `-`, `@`, a tab, a carriage return or `'` is written with one additional leading `'`. To recover the original value, remove one leading `'` from every cell that starts with `'`. This applies to both CSV files and to every column.

## Integrity

For every line with `state` other than `not_exported`, `sha256` and `size` match the ZIP entry `package_path`. The package's own SHA-256 is shown on the export in the case and in the case log entry `export.created`.
