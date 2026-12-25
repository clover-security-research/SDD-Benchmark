# Contract: Export package

```text
export-<caseId>-<exportId>.zip
├── <custodian uid>/<path in custodian's files>   # natives; preserved copies for deleted files
├── loadfile.csv
└── caselog.csv
```

`loadfile.csv` is UTF-8 with BOM and RFC 4180 quoting. Columns, in order: `item_reference, custodian, provider, path, original_name, size, sha256, created, modified, review_tags`. Dates are ISO 8601 UTC. `review_tags` is `;`-joined. `caselog.csv` columns: `time, actor, action, subject`.

Rules:
- Any cell starting with `=`, `+`, `-`, `@`, TAB or CR is prefixed with `'`.
- Path segments `..`, `.`, empty segments and leading `/` are dropped. Duplicate names are suffixed. The final entry path must start with `<custodian uid>/`. Custodian uid folders are sanitised the same way.
- `sha256` is computed while writing the native and must equal the hash of the stored entry (SC-007).
- Rejected references (malformed, unavailable, not a custodian of the case) are omitted and listed in the outcome report with a reason, and never disclose content.
- Provider items without a file body (events, contacts) are exported as `.ics` and `.vcf` natives.
