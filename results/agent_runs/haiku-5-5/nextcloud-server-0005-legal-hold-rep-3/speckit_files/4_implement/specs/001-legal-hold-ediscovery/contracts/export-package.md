# Contract: Export package and load file

Counsel and review platforms consume this format, so changes to it are breaking changes.

## Package layout

A ZIP archive named `legal-hold-export-<exportId>.zip`:

```text
<custodian uid>/<path of the item inside the custodian's home>   native file
loadfile.csv                                                     one row per exported item
caselog.csv                                                      case log as of the export (FR-031)
notfound.csv                                                     one row per reference that did not resolve (FR-032)
```

- Natives keep their original names. If two items in one folder share a name, the second gets the file ID appended to the stem (`report (48211).pdf`). The load file always holds the true path.
- Items with no native file (calendars, contacts) are written as `.ics` and `.vcf` under the same custodian folder.
- `notfound.csv` is written even when empty, so consumers can rely on it.

## loadfile.csv

RFC 4180, UTF-8 with no BOM, comma separator, `\n` line endings, every field quoted when it contains a comma, quote or newline. First row is the header.

| Column | Content |
|---|---|
| `item_reference` | `<provider>:<uid>:<itemId>` (FR-023) |
| `custodian` | Account UID |
| `provider` | `files`, `calendars` or `contacts` |
| `path` | Path in the package, for example `jdoe/Documents/report.pdf` |
| `original_name` | Name at preservation or export time |
| `size_bytes` | Integer |
| `sha256` | Lowercase hex SHA-256 of the native file in the package (FR-030, SC-007) |
| `created` | ISO 8601 UTC, empty if unknown |
| `modified` | ISO 8601 UTC |
| `review_tags` | Tag names joined by `; ` |
| `entry_path` | Name of the native inside the package, for example `alice/Documents/report (48211).pdf`. Equals `path` unless the collision rule renamed the native |

The `sha256` value is computed over the bytes written to the package, not over the source file. SC-007 is verified by recomputing each checksum from the extracted package, matched by `entry_path`.

## caselog.csv

Columns: `occurred_at` (UTC ISO 8601), `actor`, `action`, `subject`, `details` (JSON text). One row per log entry, ordered by `occurred_at` then ID.

## notfound.csv

Columns: `reference`, `reason`. Reasons: `not_found`, `not_accessible`. The export lists the reference and continues (FR-032).

## Limits

- At most 50 000 references per export (FR-029).
- Package expires 30 days after creation, or after the configured retention (FR-031, FR-048). After expiry the blob is removed and the log entry stays.
