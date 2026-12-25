# Contract: Evidence export

Created by `acknowledgementRequests.createExport` for one round, the current one by default. Covers FR-045 to FR-047.

## File operation

| Field | Value |
|---|---|
| `type`, `format` | `export`, `acknowledgements` |
| `acknowledgementRequestId` | The request |
| `documentId` | Empty, because it would cascade on permanent deletion |
| `options` | `{ round, currentVersionDocumentIds }` |

**Download**: `fileOperations.redirect`, signed in. Allowed only for the person who made the export, while they may read the report. They must also still be able to open every document in `currentVersionDocumentIds`. Other admins see the entry in the export list but cannot download it, and can create their own. The file expires after 15 days like other exports.

## ZIP

```text
<title>-acknowledgements-round-<n>.zip
├── acknowledgements.csv
└── versions/
    ├── 1-<title>-v1.html
    ├── 1-<title>-v2.html
    └── 1-<title>-current.html
```

- One file per version confirmed in the round. `v1`, `v2` and so on are ordered by `contentUpdatedAt`, per document.
- `current` is added when the document exists, the person can open it, and its text differs from every version already included. If it is the same, that file is labelled as current too.
- Each file starts with the title, version label and date, and has its images inside, so it works offline and prints. Images over the inlining limit are replaced by a note with their name.
- Where PDF export is available, files are `.pdf` with the same content.

## CSV

UTF-8. The first two lines describe the document, then a blank line and the table.

```text
Document,Information Security Policy
Last updated,2027-01-08T09:12:00Z

Name,Email,Status,Document,Acknowledged at,Method,Recorded by,Briefing date,Typed name,Round,Version
```

- One row per recipient, or per recipient and covered document for packs. People without a record have empty record columns.
- Name and email are those stored with the record, or with the recipient if there is no record.
- Times are ISO 8601 in UTC. Status and method are written in English words.
- `Version` matches a label in `versions/`.
- Network address and browser are never included.
- Every value goes through `CSVHelper`, including the title in the first line.
- For a permanently deleted document, `Last updated` is the date of the newest stored version.

## Failure

The file operation is set to `error`, and the person is emailed and can try again. No record is changed.
