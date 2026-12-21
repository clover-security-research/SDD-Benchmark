# Contract: Evidence export

**Feature**: [../spec.md](../spec.md) (FR-044 to FR-047) | **Research**: [../research.md](../research.md) R11 | **API**: [api.md](./api.md)

## Lifecycle

1. `acknowledgementRequests.export` creates a `FileOperation` with `type = export`, `format = acknowledgement-evidence`, `userId` = the caller, `options.acknowledgementRequestId`.
2. `FileOperationCreatedProcessor` schedules `ExportAcknowledgementEvidenceTask`.
3. The task builds the ZIP, uploads it, sets `options.includesPolicyText`, marks the operation complete, and sends `ExportSuccessEmail` to the caller.
4. The email links to `fileOperations.redirect?id=…`, which requires sign-in.
5. The file expires with other exports (15 days).

## Who can download

`read` on a `FileOperation` of this format requires **all** of:

- the signed-in user is the user who asked for the export;
- that user still has `export` on the request (workspace admin, or can edit the document, per research R3);
- if `options.includesPolicyText` is true, that user can still read the document.

Workspace admins have no access to another person's evidence export. API keys and OAuth clients are subject to the same rule and to their scopes.

## ZIP layout

```text
{policy-title}-acknowledgements-{YYYY-MM-DD}.zip
├── acknowledgements.csv
├── policy/
│   ├── current/{document-title}.md              one per covered document, text at export time
│   └── versions/{snapshotId}-{document-title}.md   one per snapshot referenced by a row, if different from current
└── README.txt
```

`policy/` is present only when the exporting person can read the document. Otherwise `README.txt` states that the policy text was withheld because the exporter does not have access to it, and the CSV is still complete.

`README.txt` states: the request id, state (open, closed or withdrawn), export time, who exported, how the `version` column maps to files, that device details are not included, and that images are not embedded.

## acknowledgements.csv

UTF-8 with BOM, RFC 4180 quoting, `\r\n` line endings.

Header block (two lines, then a blank line):

```text
Policy,{title}
Last updated,{ISO 8601 date}
```

Then a section per round, newest first. Each section starts with a line `Round {n} (current)` or `Round {n}`, followed by the column header and rows.

| Column | Content |
|---|---|
| `name` | Person's name (as recorded, or current name for people who have not confirmed) |
| `email` | Person's email (as recorded, or current) |
| `status` | `Confirmed`, `Outstanding`, `Overdue`, `Left the workspace`, `Needs access` — current round only; earlier rounds list confirmed rows only |
| `document` | Title of the covered document (one row per person and covered document for a pack) |
| `acknowledged_at` | ISO 8601 UTC, empty if not confirmed |
| `method` | `app`, `email`, `in person` |
| `recorded_by` | Recorder's name for in-person records |
| `briefed_on` | Date for in-person records |
| `typed_name` | As entered |
| `version` | Snapshot id of the text acknowledged; matches a file under `policy/versions/`, or `current` when it equals the text at export time |

IP addresses and user agents are not exported.

## Cell encoding

Every cell is written through one function:

1. If the value starts with `=`, `+`, `-`, `@`, tab (`\t`) or carriage return (`\r`), prefix it with a single quote (`'`).
2. Double any `"` and wrap the cell in `"` when it contains `"`, `,`, `\r` or `\n`.

This applies to every column, including names, emails, typed names, document titles and the header block.

## Limits

- Rows are read in pages and streamed into the archive; a request with 10,000 audience members must finish within 10 minutes (SC-010).
- The task follows `ExportTask` conventions for failure (`ExportFailureEmail`) and timeouts.
