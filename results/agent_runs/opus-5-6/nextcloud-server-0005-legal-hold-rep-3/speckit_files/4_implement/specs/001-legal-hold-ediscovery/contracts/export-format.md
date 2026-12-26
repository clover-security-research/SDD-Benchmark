# Contract: Export format

```text
<case name>-<export id>.zip
├── loadfile.csv
├── caselog.csv
└── <custodian user ID>/<path>
```

ZIP64, UTF-8 names. Calendar entries and contacts are placed in `<custodian>/calendar/` and `<custodian>/contacts/`; files in `<custodian>/files/`.

## Names

1. Split into segments. Drop empty segments, `.` and `..`.
2. Replace control characters and `\ : * ? " < > |` with `_`. Remove trailing dots and spaces. Add `_` to names reserved by Windows, such as `CON`.
3. Shorten each segment to 200 bytes, keeping the file extension.
4. If the path is already used, ignoring case and Unicode form, add ` (2)`, ` (3)` and so on before the extension.

Custodian folder names go through the same steps, so two custodians never share a folder.

## CSV files

UTF-8 with byte order mark, comma-separated, CRLF, every field quoted, quotes doubled. If a value starts with `=`, `+`, `-`, `@`, tab or carriage return, an apostrophe is put in front, and the column name is listed in `escaped_fields`. The same is done after a semicolon, tab or line break inside a value, because some spreadsheets split there even within quotes. Apostrophes that are already in these places are kept and one is added. This makes every change visible and reversible.

## `loadfile.csv`

One row for each requested item, in the requested order.

| Column | Content |
|---|---|
| `item_reference` | Canonical reference; for lines that are not a reference, the line as given |
| `status` | `exported` or `not_exported` |
| `reason` | Empty if exported, see below |
| `custodian`, `source` | |
| `path`, `original_name` | As in Nextcloud, before any change |
| `exported_path` | Path in the ZIP |
| `size`, `sha256` | Calculated from the exported bytes |
| `created`, `modified` | ISO 8601, UTC; empty if the source does not record it |
| `review_tags` | Separated by `; ` |
| `item_state` | `current` or `preserved_copy` |
| `preserved_at` | For preserved copies |
| `readable` | `no` for end-to-end encrypted files |
| `escaped_fields` | See above |

| Reason | Meaning |
|---|---|
| `invalid_reference` | The line is not a reference |
| `not_available` | Not available in this case; no further detail (FR-041) |
| `no_longer_available` | Item of a current custodian that is gone and has no preserved copy |
| `read_error` | The item exists but could not be read completely |
| `custodian_removed` | The custodian was removed while the export was running |

For rows with `not_available`, the columns after `reason` are empty.

## Which content is exported

- From a result set: the content that was found. A result marked as preserved copy exports that copy.
- From a list of references: the current item, or the latest preserved copy available to the case.
- Repeated references in a list are exported once; each further line refers to the same `exported_path`.

## `caselog.csv`

All log entries up to the start of the export: time, person, action, custodian, item reference, details. It contains the names of silent custodians. The export dialog says so.
