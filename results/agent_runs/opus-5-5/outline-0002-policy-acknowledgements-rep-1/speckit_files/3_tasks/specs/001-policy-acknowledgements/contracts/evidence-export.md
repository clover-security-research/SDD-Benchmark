# Contract: Evidence export ZIP

**Feature**: `001-policy-acknowledgements` | Related: [api.md](./api.md) (`acknowledgementRequests.export`), [research.md](../research.md) R14 and [data-model.md](../data-model.md).

**Producer**: `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts`, scheduled for `FileOperation`s with `format = "acknowledgement-evidence"`.

**Delivery**:
- `ExportSuccessEmail` goes to the export's `userId`, the person who requested it, even if the request owner has left (edge case).
- The link goes through `fileOperations.redirect`, which only the creator and admins may use.
- On failure, `ExportFailureEmail` is sent.

## Archive layout

```text
<document-title-slug>-acknowledgements-<yyyy-mm-dd>.zip
├── evidence.csv
├── README.txt                         # plain-text description of columns and statuses
└── versions/
    ├── <documentSlug>__<versionId>__<documentUpdatedAt>.pdf
    ├── <documentSlug>__<versionId>__<documentUpdatedAt>.html
    └── …                              # one pair per distinct acknowledged version + the current version of each covered document
```

## `evidence.csv`

- UTF-8 with BOM and RFC 4180 quoting.
- Any cell beginning with `=`, `+`, `-`, `@`, a tab or a carriage return is prefixed with `'` (formula-injection guard).

**Header block** (key/value rows, then one blank row):

```text
Document,<title snapshot>
Request ID,<uuid>
Request started,<ISO>
Due,<ISO>
Closed,<ISO or empty>
State,<open|closed|withdrawn>
Exported at,<ISO>
Exported by,<name> <email>
```

**Data columns** (one row per audience member × round × covered document; members with no row in a round appear once with empty acknowledgement columns):

| Column | Source |
|---|---|
| Round | `acknowledgements.round` or the round |
| Name | `nameSnapshot` (current name when it differs: `Current (at time: Snapshot)`) |
| Email | `emailSnapshot` |
| Status | Per-person overall status for the round: Confirmed, Outstanding, Overdue, Left the workspace, or Removed from audience |
| Document | Covered document title snapshot |
| Document status | Confirmed or Outstanding/Overdue for this document |
| Acknowledged at | `acknowledgements.createdAt` (ISO, UTC) |
| Method | In the app / From email / In person |
| Recorded by | Recorder name (in person) |
| Typed name | `typedName` |
| Briefing date | `briefingDate` |
| Version ID | `acknowledged_versions.id` |
| Version timestamp | `acknowledged_versions.documentUpdatedAt` |
| Current version | `yes` when the version equals the version current at export, else `no` |
| IP address | `ipAddress` |
| Browser | `userAgent` |

Rows are streamed in batches of 1,000 ordered by round, name and document position, so memory stays bounded for 10,000-person audiences (SC-008: delivered within 15 minutes).

## Version files

- **HTML**: `DocumentHelper.toHTML` on the snapshot content (`includeStyles: true`, `centered: true`). Small images are inlined with `HTMLHelper.canInlineImage` and `inlineImage`, and the rest are linked. A banner at the top reads: `Version <versionId> — <documentUpdatedAt> — <title>`.
- **PDF**: `EvidencePdfRenderer.render({ title, content, versionId, documentUpdatedAt })` renders the same content with `pdfkit`. A header and footer on every page carry the version ID, timestamp and page number. When an edition registers an HTML-to-PDF renderer, it's used instead.
- **Which versions**: every `acknowledged_versions` row referenced by any acknowledgement of the request (all rounds), plus a snapshot of each covered document's current version, created at export time if missing. If a covered document has been permanently deleted, its current-version file is omitted and README.txt notes it.
