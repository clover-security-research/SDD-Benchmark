# Contract: Export archive

An export is one ZIP file (ZIP64 when needed) named `<caseId>-<exportId>.zip` for download. It is stored at app data `legal_hold/exports/<caseId>/<exportId>.zip` until `expires_at` (FR-034, FR-036).

## Layout

```text
<custodian-folder>/<sanitised path>     # natives, current version (or preserved copy)
<custodian-folder>/...
loadfile.csv
caselog.csv
rejected.csv                             # always present; header only when nothing was rejected
```

### Archive path rules (`ArchivePath::for(uid, path)`)

- `custodian-folder` is the user ID with every character outside `[A-Za-z0-9._@-]` replaced by `_`. If two custodians map to the same folder, `~2`, `~3` and so on are appended, in order of user ID.
- `path` is the item's `path` property for files, relative to the custodian's user folder. Calendar items use `calendar/<calendarUri>/<sanitised title>.ics`, and contacts use `contacts/<addressBookUri>/<sanitised title>.vcf`.
- Each segment is NFC-normalised. `\` becomes `/`. NUL and control characters are removed. The segments `.`, `..` and empty segments are dropped. Leading `/` is stripped. Each segment is limited to 200 bytes and the whole path to 1,000 bytes, truncated with a short hash suffix.
- Name collisions inside a custodian folder get ` (2)`, ` (3)` and so on, inserted before the extension.
- The resulting entry name always starts with `<custodian-folder>/`. A unit test asserts this for adversarial inputs (`../../etc/passwd`, `/abs`, `a/../../b`, `..\\..\\x`, Unicode dots).
- Preserved copies use their `original_path` without the leading `files/`. Copies from trash or versions use the original file name derived by the trash bin's naming (`name.d<timestamp>`, `name.v<timestamp>`) under `_preserved/`.

## loadfile.csv

UTF-8 with BOM, RFC 4180, CRLF line endings, all fields quoted, one row per exported item:

| Column | Content |
|---|---|
| `ItemReference` | `<source>:<uid>:<itemId>` |
| `Custodian` | user ID |
| `Source` | provider ID |
| `ArchivePath` | entry name in the ZIP |
| `OriginalPath` | path as seen by the custodian (or preserved original path) |
| `OriginalName` | file name / title |
| `Size` | bytes of the exported native |
| `SHA256` | lowercase hex, computed while writing the native into the ZIP |
| `Created` | ISO 8601 UTC, empty if unknown |
| `Modified` | ISO 8601 UTC, empty if unknown |
| `State` | `live` \| `preserved` |
| `PreservedReason` | empty or `deletion`/`overwrite`/`trash_purge`/`version_expiry`/`moved_out` |
| `ReviewTags` | tag names joined with `;` |

## caselog.csv

Columns: `Time` (ISO 8601 UTC), `Actor`, `Action`, `SubjectType`, `Subject`, `Details` (JSON). It holds every case-log entry up to the moment the export finished building.

## rejected.csv

Columns: `Line`, `ItemReference` (raw input), `Reason` (`malformed` \| `not_custodian` \| `unavailable` \| `source_missing`). Rejected references are never exported (FR-033).

## Formula neutralisation (FR-035)

The rule applies to every cell in every CSV. If the value starts with `=`, `+`, `-`, `@`, `\t` (0x09) or `\r` (0x0D), it is prefixed with `'`. That includes values that become such after leading whitespace, e.g. `" =1+1"`, which is checked after left-trim. Values are otherwise unchanged, and quotes are escaped by doubling. Numeric columns produced by the app (`Size`) are not prefixed, because they are generated integers.

## Integrity

- Every `SHA256` in `loadfile.csv` must equal `sha256sum` of the corresponding ZIP entry (US5 independent test).
- `lh_exports.sha256` is the checksum of the whole ZIP and is shown in the UI for chain-of-custody records.
