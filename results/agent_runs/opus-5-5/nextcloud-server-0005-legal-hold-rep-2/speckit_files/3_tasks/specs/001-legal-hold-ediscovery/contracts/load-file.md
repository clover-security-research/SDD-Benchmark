# Contract: Export Archive and Load File

## Archive layout (ZIP, ZIP64 when needed)

```text
export-<caseId>-<exportId>/
├── natives/
│   └── <custodian uid>/
│       └── <sanitised path>          # e.g. Projects/Harbor/contract.pdf, calendars/personal/abc-123.ics
├── loadfile.csv
└── case-log.csv
```

### Path sanitisation (US5-4)

Each native's archive path is `natives/<uid>/<p>`. `<uid>` is sanitised with the same rules, and `<p>` is derived from the item's `path` property (files) or `<source>/<collection>/<name>` (calendars/contacts):

1. Convert `\` to `/`, then split into segments.
2. Drop empty segments, `.` and `..`. This also removes a leading `/` and drive prefixes like `C:`, since `:` is replaced in step 3.
3. Remove C0/C1 control characters. Replace `< > : " | ? * \` with `_`. Strip trailing dots and spaces. Prefix Windows reserved names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`, with or without extension) with `_`.
4. Truncate each segment to 200 bytes (UTF-8 safe). If a segment becomes empty, use `_`.
5. If the resulting path already exists in the archive, insert `~<itemId-sanitised>` before the extension.

**Invariant**: After normalisation, every entry starts with `natives/<uid>/` and contains no `..` segment. The **original** path and name are written unchanged to the load file.

## `loadfile.csv`

- RFC 4180, UTF-8 with BOM, `\r\n` line endings, header row, every field quoted.
- Cells starting with `=`, `+`, `-`, `@`, TAB or CR are prefixed with `'` (CSV injection).
- One row per exported item, in the order items were processed.

| Column | Content |
|---|---|
| `ItemReference` | `<source>:<uid>:<itemId>` |
| `Custodian` | uid |
| `Source` | provider ID |
| `NativePath` | path inside the archive (`natives/...`) |
| `OriginalPath` | unsanitised path (files: relative to the custodian's Files root) |
| `OriginalName` | unsanitised file/item name |
| `State` | `current` \| `preserved_deleted` |
| `Size` | bytes of the native as written |
| `SHA256` | lowercase hex of the native's bytes as written (SC-007) |
| `Created` | ISO 8601 UTC, empty if unknown |
| `Modified` | ISO 8601 UTC |
| `ReviewTags` | `;`-separated tag keys/names for this case |

## `case-log.csv`

All case log entries at the time the export finished: `Id, Time (ISO 8601 UTC), Actor, Action, Subject (JSON)`. The same CSV rules apply.

## Rejected references

These are not part of the archive. They are stored as `legal_hold_export_rejects` and returned by `GET /cases/{caseId}/exports/{exportId}`.
