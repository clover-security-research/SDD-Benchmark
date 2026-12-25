# Contract: Evidence export file

`acknowledgements-<document-slug>-<yyyy-mm-dd>.zip` containing:

1. `acknowledgements.csv` (UTF-8 with BOM, RFC 4180 quoting)
   - Line 1: document title; line 2: `Last updated: <ISO date>`; line 3 blank; line 4 header.
   - Columns: `Name, Email, Status, Acknowledged at (UTC), Method, Recorded by, Typed name, Round, Document, Document version`.
   - One row per audience member per covered document per round, including earlier rounds; outstanding members have empty time/method.
   - Formula safety: any cell starting with `=`, `+`, `-`, `@`, tab or CR is prefixed with `'`.
2. `<document-title>.pdf` — document text as at export time (not as at acknowledgement); each CSV row's "Document version" identifies the revision acknowledged.

Delivery: background task, `FileOperation` of type export; the requester receives an email with a signed download link when complete, or a failure email. Only managers may request it; an audit event is recorded.
