# Contract: Export archive

**Feature**: `001-legal-hold-ediscovery` (FR-050 to FR-054, SC-009)

An export is one ZIP archive (ZIP64, UTF-8 entry names), named `<matter number>-<export ID>.zip` with the matter number reduced to `A-Z a-z 0-9 . _ -`.

## Layout

```text
loadfile.csv
caselog.csv
report.csv
<custodian user ID>/
    <path as in the custodian's files>/<file name>
    calendar/<calendar>/<uid>.ics
    contacts/<address book>/<uid>.vcf
```

## Entry names

- Every item's entry lies under the folder of the custodian named in its reference. The folder name is the user ID with every character outside `A-Z a-z 0-9 . _ @ -` replaced by `_`.
- The path below it is built from the item's path segments. Empty segments, `.` and `..` are dropped; `\`, control characters and NUL are replaced by `_`; leading and trailing spaces and dots are trimmed; each segment is cut to 255 bytes. No entry name is absolute or contains `..`.
- If two items produce the same entry name, the second and later ones get ` (2)`, ` (3)`, … before the extension.
- The content is the item's current version at build time. Items opened from the trash or a preserved copy are exported from there.

## `loadfile.csv`

UTF-8 with BOM, comma-separated, every field quoted, quotes doubled, CRLF line ends, one header row, one row per exported item.

| Column | Content |
|---|---|
| `item_reference` | as in [item-reference.md](item-reference.md) |
| `custodian` | user ID |
| `provider` | `files`, `calendar`, `contacts` |
| `path` | the item's original path, as the custodian sees it |
| `original_name` | the item's original name |
| `archive_path` | the entry name inside the archive (differs from `path` after cleaning or de-duplication) |
| `size` | bytes written to the archive |
| `sha256` | lower-case hex, computed over the bytes written to the archive |
| `created` | ISO 8601 UTC, empty when unknown |
| `modified` | ISO 8601 UTC |
| `review_tags` | this case's tags on the item, separated by `;` |

`archive_path` is an addition to the columns the spec lists, so that a row can be matched to its entry when the path had to be changed.

## `caselog.csv`

The case log up to the moment of the build, same CSV rules: `time` (ISO 8601 UTC), `actor`, `action`, `subject_type`, `subject`, `details`.

## `report.csv`

One row per requested reference that was left out: `item_reference` (as given, truncated to 700 characters), `reason`.

| Reason | When |
|---|---|
| `malformed` | the reference does not match the format |
| `not available in this case` | every other failure of item resolution; deliberately the same for "no such item", "not a custodian of this case" and "provider unavailable" |

The same information is available from the export's report endpoint.

## Spreadsheet safety

In all three CSV files a field that begins with `=`, `+`, `-`, `@`, tab or carriage return is written with a leading apostrophe. `item_reference`, `sha256`, `size` and the date columns can never begin with these characters.

## Guarantees

- For every row of `loadfile.csv`, the SHA-256 of the entry at `archive_path` equals `sha256`.
- An archive is offered for download or delivery only when the build finished; a failed or cancelled build leaves no archive.
- The archive is stored in app data, outside every user's files, and is removed when the export expires or the closed case is deleted.
