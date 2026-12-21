# Contract: Evidence export

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R16, R17)

## Flow

1. An owner calls `acknowledgementRequests.export` ([api.md](./api.md#acknowledgementrequestsexport)).
2. A `FileOperation` is created with `type: export`, `format: acknowledgement-evidence`, `documentId`, and `options.acknowledgementRequestId`.
3. `ExportAcknowledgementEvidenceTask` builds the ZIP in the background and uploads it to private storage.
4. `AcknowledgementExportEmail` is sent to the person who started the export.
5. The person downloads it through `fileOperations.redirect` while signed in.

## Who can download

| Person | Result |
|---|---|
| The person who started the export, who can still edit and read the document | Download |
| The same person after losing edit access, being suspended or leaving | Refused |
| Any other owner of the document | Refused. They start their own export. |
| Workspace admin | Refused. Admins can delete the file operation, not read it. |
| Anyone, after the standard export expiry (15 days) | Refused, file removed by the existing cleanup task |

The check runs at download time, not only when the export is created.

## Archive layout

Single-document request:

```text
<policy-slug>-acknowledgements-<YYYY-MM-DD>.zip
├── acknowledgements.csv
├── policy.pdf
└── versions/
    ├── <versionId>.md
    └── <versionId>.html
```

Policy pack:

```text
<policy-slug>-acknowledgements-<YYYY-MM-DD>.zip
├── acknowledgements.csv
├── policy.pdf                       (the request's own document)
├── documents/
│   ├── 01-<slug>/policy.pdf
│   └── 02-<slug>/policy.pdf
└── versions/
    ├── <versionId>.md
    └── <versionId>.html
```

- `policy.pdf`: the document as it reads at export time.
- `versions/`: one pair of files for every version referenced by at least one row of the CSV. The file name is the `version_id` in the CSV.

## `acknowledgements.csv`

UTF-8 with BOM, comma separated, RFC 4180 quoting, CRLF line endings.

```csv
Policy,Code of Conduct
Last updated,2027-01-03T16:20:00Z
Request started,2027-01-04T09:00:00Z
Round,1
Exported,2027-02-01T10:15:00Z

name,email,status,acknowledged_at,method,recorded_by,typed_name,version_id,version_date
Ana Ruiz,ana@example.com,Confirmed,2027-01-05T08:12:44Z,In app,,Ana Ruiz,5b0c…,2027-01-03T16:20:00Z
Ben Okoro,ben@example.com,Confirmed,2027-01-06T07:01:10Z,In person,Ana Ruiz,,9d41…,2027-01-05T18:02:00Z
Cy Tran,cy@example.com,Outstanding,,,,,,
Dee Park,dee@example.com,Left the workspace,,,,,,
```

| Column | Content |
|---|---|
| `name`, `email` | As recorded on the response. For people without a response, as recorded on the audience row. |
| `status` | `Confirmed`, `Outstanding`, `Overdue`, `Left the workspace` |
| `acknowledged_at` | ISO 8601 UTC |
| `method` | `In app`, `Email`, `In person`, `Integration` |
| `recorded_by` | Recorder's name for in-person responses |
| `typed_name` | As typed |
| `version_id` | Matches a file pair in `versions/` |
| `version_date` | When the document was last updated as of that version |

Rows: one per audience member of the current round, ordered by name then email. A person who left the workspace after confirming keeps their response columns and has status `Left the workspace`.

For a pack, three columns are added after `email`: `overall_status`, `document_title`, `document_id`. There is one row per person and covered document. `status` is then the status for that document.

Cells that start with `=`, `+`, `-` or `@` are prefixed with `'` so spreadsheets do not treat user-typed text as a formula.

Device details (IP address and browser) are not included in the export.

## Limits

- Built by streaming from the database and into the archive. Target: delivered within 10 minutes for a 10,000-person request (SC-011).
- A timed-out or failed export is marked as errored by the existing file operation handling and the person receives the existing failure email.
