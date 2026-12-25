# Contract: Export archive and load file

**Feature**: 001-legal-hold-ediscovery | **Requirements**: FR-032, FR-033, FR-034, SC-006 | **Research**: [R-12](../research.md)

This is the hand-over format that outside counsel and review platforms read. A change to it is a breaking change for those readers.

## Archive layout

The archive is a ZIP file, named `legal-hold-export-<caseId>-<exportId>.zip`.

```text
<custodian-uid>/<original path>      native file, one per item
loadfile.csv                         one row per item (FR-032)
caselog.csv                          the case log at creation time (FR-033)
```

- Native files are placed under the custodian's UID folder, keeping the path they had in Files. Path components are sanitised: `/`, `\` and `..` are not allowed in a name, and a clash is resolved by appending the item ID.
- An item whose current file is gone uses its preserved copy (FR-026). Its row shows the same reference and a `preserved` marker in the `path` column prefix. The file bytes are the preserved bytes.
- An item with neither a current file nor a preserved copy is not written to the archive and has no row in `loadfile.csv`. It is listed under `unavailableItems` in the export status (see [rest-api.md](rest-api.md)). Only exported items appear in the load file.

## `loadfile.csv`

RFC 4180 CSV, UTF-8, comma-separated, with a header row. Written with `fputcsv`.

| Column | Type | Content |
|--------|------|---------|
| `item_ref` | string | `<provider>:<custodian uid>:<item id>` (FR-024) |
| `custodian` | string | Custodian UID |
| `provider` | string | `files`, `calendars` or `contacts` |
| `path` | string | Path inside the archive, for example `jdoe/Documents/report.pdf` |
| `original_name` | string | Name as it was in Files |
| `size` | integer | Bytes |
| `sha256` | string | Lowercase hex SHA-256 of the archived bytes |
| `created` | ISO 8601 UTC | Creation time of the item |
| `modified` | ISO 8601 UTC | Modification time of the item at export time |
| `review_tags` | string | Tags joined with `;`, empty when none |

Rules:
- One row per exported item (FR-032).
- `sha256` is computed from the bytes written into the archive, not from the source file, so every row matches the archived file (SC-006).
- Non-file providers (calendars, contacts) are exported as their serialised form. Their `path` is `<custodian>/<provider>/<item id>.<ext>`, and `size` and `sha256` describe that serialisation.

## `caselog.csv`

RFC 4180 CSV, header row, the case log at export creation time (FR-033).

| Column | Content |
|--------|---------|
| `created_at` | ISO 8601 UTC |
| `actor_uid` | Empty for system actions |
| `action` | Action name from FR-045 |
| `subject` | Subject of the action |
| `details` | JSON text, empty when none |

## Retention

The archive and both CSV files are kept for the export retention period (default 30 days, FR-034), then removed by the export expiry job. The download endpoint returns `404` after that.

## Compatibility checks

- Column order and names above are fixed for the first release. A later Concordance DAT format is out of scope (A-3).
- A test reads the archive back, recomputes every SHA-256, and compares it with `loadfile.csv` (SC-006).
