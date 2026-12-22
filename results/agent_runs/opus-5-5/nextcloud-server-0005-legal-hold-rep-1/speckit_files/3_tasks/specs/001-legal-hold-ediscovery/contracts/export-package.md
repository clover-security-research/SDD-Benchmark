# Contract: Export package

File name on download: `<matter-number>-export-<exportId>.zip` (matter number reduced to `[A-Za-z0-9._-]`).

## Layout

```text
<uid>/<path inside the custodian's files>            # natives from the files source
<uid>/calendar/<itemId-sanitised>.ics                 # calendar items
<uid>/contacts/<itemId-sanitised>.vcf                 # contacts
<uid>/_preserved/<sha256-prefix-8>-<original name>    # files that only exist as preserved copies
loadfile.csv
caselog.csv
```

Entry-name rules (FR-035, US5-4):

- Normalise the path by splitting on `/` and `\`, then dropping empty, `.` and `..` segments and control or NUL characters.
- Prefix with `<uid>/`, and assert the result starts with `<uid>/` and contains no `..` segment.
- Name collisions get ` (n)` before the extension.
- Entries are written as UTF-8 names.

## `loadfile.csv`

RFC 4180, UTF-8 with BOM, CRLF line ends, header row:

```text
item_reference,custodian,source,path,original_name,size,sha256,created,modified,review_tags,preserved,preserved_reason
```

- `sha256` is computed over the exact bytes written to the ZIP entry (SC-008).
- `created` and `modified` are ISO 8601 UTC. Empty when unknown.
- `review_tags` holds tag names separated by `;`, limited to this case.
- `path` is the ZIP entry path.
- Every cell beginning with `=`, `+`, `-`, `@`, `\t` or `\r` is prefixed with `'` (`CsvSanitizer`). This also applies to tag names and original names.

## `caselog.csv`

```text
time,actor,action,subject_type,subject,details
```

The full case log at build time, including the `export_created` entry for this export, sanitised like the load file.

## Export summary (API, not in the ZIP)

`rejected[]`: `{line: int, reference: string (truncated to 512 characters), reason: invalid_format|not_available|source_unavailable}`.
