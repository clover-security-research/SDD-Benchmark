# Contract: export package (ZIP, load file and case log)

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

An export is a ZIP archive built in the background (FR-032, FR-033). This file defines its layout and the columns of each CSV so that outside counsel and review platforms can rely on them.

## Archive layout

```text
export-<exportId>.zip
├── natives/
│   └── <custodian uid>/
│       └── <original path>/<original name>     # one file per item, current or preserved content
├── loadfile.csv
└── caselog.csv
```

Rules:

- Natives are grouped by custodian `uid` first and then by the file's path at export time (FR-033, US5 scenario 4).
- Each item's content is its current state, or its preserved copy when the item has been deleted (FR-034).
- Path segments are sanitized for the archive and the original name is kept in `loadfile.csv`. Two items with the same path get distinct names with the item ID appended, so no native is overwritten.
- An export with no items still contains `loadfile.csv` (header row only) and `caselog.csv` (FR-033, spec edge case).
- Items listed as not found are recorded in `loadfile.csv` with `status` set to `not found` and no file in `natives/` (FR-031).

## `loadfile.csv`

UTF-8, RFC 4180 CSV, comma-separated, with a header row. One row per exported item (FR-033).

| Column | Type | Description |
|--------|------|-------------|
| `item_reference` | string | `<source>:<custodian uid>:<item ID>`, for example `files:jdoe:48211` (FR-024) |
| `custodian` | string | Custodian user ID |
| `source` | string | `files`, `calendars` or `contacts` |
| `path` | string | Path inside `natives/`, relative to the archive root; empty for not-found rows |
| `original_name` | string | Name as it was at export time |
| `size` | integer | Bytes |
| `sha256` | string (64 hex) | SHA-256 of the native as archived (FR-033, SC-009). Empty for not-found rows |
| `created` | ISO 8601 UTC | Creation date of the item |
| `modified` | ISO 8601 UTC | Modification date of the item |
| `review_tags` | string | Current tags for this case and item reference, separated by `;` |
| `status` | string | `exported`, `deleted (preserved copy)` or `not found` |

Rules:

- Every exported item appears exactly once, even when it was in several result sets (duplicates are exported once).
- `sha256` must match the archived native for every row with a path (SC-009). The export job verifies each native's hash after writing it and fails the export if one differs.
- Values containing commas, quotes or newlines are quoted per RFC 4180.

## `caselog.csv`

UTF-8 CSV with a header row. Contains the case log up to the time of export (FR-042, US7 scenario 3).

| Column | Description |
|--------|-------------|
| `occurred_at` | ISO 8601 UTC |
| `actor` | Acting account user ID |
| `action` | Action name from FR-042, for example `custodian_added`, `hold_type_changed`, `search_run`, `item_opened`, `item_downloaded`, `tag_changed`, `export_created`, `export_downloaded`, `destination_added`, `delivery_made`, `notice_sent`, `notice_acknowledged`, `case_opened`, `member_added`, `member_removed` |
| `subject_type` | `custodian`, `item`, `export`, `destination`, `delivery`, `notice`, `case`, `search`, `member` |
| `subject` | Subject identifier, such as a custodian user ID or an item reference |
| `details` | Short JSON with extra facts (for example old and new hold type). Empty when none |

The log is the chain of custody, so rows are never edited or removed by the app.

## Stability

Column names and order in `loadfile.csv` and `caselog.csv` are part of this contract. A change needs a new contract version and a note in the app's changelog. The Concordance DAT format is deferred (spec Assumptions, PRD open question 2).
