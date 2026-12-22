# Contract: Evidence export ZIP

**Feature**: `001-policy-acknowledgements` | Decisions in [../research.md](../research.md) R17. Requirements FR-040–FR-043.

## Delivery

- Started by `acknowledgementRequests.export` and runs as `ExportAcknowledgementEvidenceTask` (an `ExportTask` subclass) through `FileOperation` with format `acknowledgement-evidence`.
- On completion the requester receives the existing export-ready email. The link opens `fileOperations.redirect`, which requires a signed-in session and re-checks `manage` on the request through `canAccessSource` (FR-040).
- File name: `<document-slug>-acknowledgements-<yyyy-mm-dd>.zip`. The file expires like other exports.

## ZIP layout

```text
acknowledgements.csv
current/<nn>-<document-slug>.pdf                    # current version of each covered document (current round order)
versions/<document-slug>-<fingerprint[0:12]>.pdf     # one per distinct version referenced by any response (all rounds)
```

## acknowledgements.csv

- UTF-8 with BOM, CRLF line endings, RFC 4180 quoting for every field.
- Preamble: lines starting with `#`, one key per line. Spreadsheet tools show them as text rows.

```text
# Policy: <documentTitle>
# Request ID: <id>
# Requested by: <createdByName>
# Requested at: <ISO 8601 UTC>
# Due: <ISO 8601 UTC>
# State: open|closed|withdrawn
# Current round: <n>
# Exported at: <ISO 8601 UTC>
# Exported by: <name> <email>
```

- Then one header row and data rows. There is one row per (round, audience member, covered document), current round first, then earlier rounds in descending order (FR-041):

| Column | Value |
|---|---|
| round | round number |
| name | `userName` snapshot for responders, otherwise the current name or member snapshot |
| email | snapshot email |
| status | `Confirmed`, `Outstanding`, `Overdue`, `Left the workspace`, `No access` or `Removed` |
| document | covered document title (from the version snapshot when confirmed) |
| acknowledged_at | ISO 8601 UTC, empty if none |
| method | `In Outline`, `Email` or `In person`, empty if none |
| recorded_by | recorder name and email for in-person, empty otherwise |
| typed_name | typed name, if any |
| briefing_date | `YYYY-MM-DD` for in-person |
| version_fingerprint | full SHA-256 of the confirmed version |
| version_file | `versions/<slug>-<fp12>.pdf`, so each row maps to its PDF (FR-042) |
| ip_address | device IP |
| user_agent | browser |

- **Formula neutralisation (FR-043)**: any cell whose first character is `=`, `+`, `-`, `@`, TAB (`\t`) or CR (`\r`) is prefixed with `'`. This happens before quoting and applies to every column, including names, typed names, titles and user agents. Implemented by reusing the existing `CSVHelper.sanitizeValue` and `CSVHelper.escapeCSVField` (`shared/utils/csv.ts`). `sanitizeValue` already neutralises `+ - = @` and similar characters, but it currently does **not** neutralise a leading TAB or CR, so it is extended to cover them, with cases added to `shared/utils/csv.test.ts`.

## PDFs

- Rendered by `AcknowledgementPdfRenderer` (pdfkit) from `acknowledgement_document_versions.content`.
- Header on each page: the document title. On the first page: `Version <fingerprint>`, `Captured <capturedAt ISO>` and, for `current/`, `Current version as of <export time>`. Footer: `Page x of y`.
- Supported nodes are listed in R17. Unsupported nodes render as `[<node type>]` placeholders, so the text is never silently dropped.

## Scale

A 10,000-person request must be ready within 10 minutes (SC-008). Rows are read in batches of 1,000 and written straight into the yazl stream. PDFs are generated once per distinct version.
