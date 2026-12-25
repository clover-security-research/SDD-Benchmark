# Contract: Export archive and load file

```text
export-<caseId>-<timestamp>.zip
├── natives/<custodian>/<path...>
├── loadfile.csv
├── case-log.csv
└── unresolved.csv        # only when references could not be resolved
```

- Archive entry names: custodian and path segments sanitised (no `..`, no leading `/`, no control characters); collisions get ` (2)`, ` (3)` suffixes so no entry overwrites another.
- `loadfile.csv` (UTF-8, header row): `reference,custodian,source,path,original_name,size,sha256,created,modified,review_tags`. Dates ISO 8601 UTC. Tags separated by `;`. Any cell whose first character is `=`, `+`, `-`, `@`, tab or CR is prefixed with `'`.
- `sha256` is computed over the bytes written into the archive.
- Calendar and contact items are exported as `.ics` and `.vcf`.
- `case-log.csv`: case log up to export creation. Credentials never appear.
- Only the CSV format ships (Concordance DAT out of scope).
