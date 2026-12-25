# Contract: Export Archive

ZIP with ZIP64, encoding UTF-8.

```text
<matter number>_<export id>/
├── originals/<custodian>/<source>/<path>
├── loadfile.csv
├── not_included.csv
└── caselog.csv
```

## Names in the archive

- Every segment is cleaned: control characters and `< > : " | ? * \` become `_`; `.`, `..` and empty segments are dropped; trailing dots and spaces are removed; reserved Windows names get a leading `_`.
- Paths are always relative. A segment has at most 200 bytes, a path at most 1,000; the extension is kept.
- Names that are equal after Unicode normalisation and ignoring case get ` (2)`, ` (3)` and so on.
- The archive never contains links or special files.

## CSV rules

RFC 4180, comma, CRLF, UTF-8 with byte order mark, first row contains names, every value quoted.

**Formulas**: A value starting with `=`, `+`, `-`, `@`, tab or line break, also after leading spaces, gets a leading apostrophe. The last column, `escaped_columns`, lists the affected columns separated by `;`. Removing one apostrophe from these restores the original.

## `loadfile.csv`

One row per included item, in archive order.

| Column | Content |
|---|---|
| `item_reference` | Canonical reference |
| `custodian` | User ID |
| `source` | `files`, `calendar`, `contacts` |
| `path` | Path in the archive |
| `original_name` | Unchanged name |
| `original_path` | Unchanged path at the custodian, if any |
| `size` | Bytes |
| `sha256` | Of the content as exported |
| `created`, `modified` | ISO 8601 in UTC; empty if unknown |
| `review_tags` | Separated by `;` |
| `content_origin` | `live` or `preserved_copy` |
| `preserved_reason`, `preserved_at` | For preserved copies |
| `preserved_by_hold` | `yes` or `no` |
| `escaped_columns` | See above |

If a file no longer exists live, the most recent preserved copy visible to the case is exported.

## `not_included.csv`

`requested_reference`, `reason`, `escaped_columns`.

| Reason | Meaning |
|---|---|
| `not_available_in_case` | Person is not a current custodian of this case. Never says whether account or item exists |
| `not_found` | Custodian's item no longer exists and has no preserved copy |
| `not_readable` | Content cannot be read, for example end-to-end encryption |
| `source_unavailable` | Provider or storage did not answer |
| `checksum_mismatch` | Preserved copy is damaged; also reported to instance admins |
| `changed_while_reading` | File kept changing |

Requested items = rows in `loadfile.csv` + rows in `not_included.csv`, after removing duplicates and blank lines. Malformed references are rejected when the export is requested.

## `caselog.csv`

`time`, `actor`, `action`, `target_type`, `target`, `details`, `escaped_columns`. Contains the log of this case up to the building of the export.
