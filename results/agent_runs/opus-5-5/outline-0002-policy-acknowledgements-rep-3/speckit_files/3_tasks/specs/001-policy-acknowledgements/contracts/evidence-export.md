# Contract: Evidence package

The package is produced by `ExportAcknowledgementEvidenceTask` as `FileOperation(format = "acknowledgement-evidence")`. The file name is `<document-title>-acknowledgements-<yyyy-mm-dd>.zip`.

```text
evidence.csv
current-version.pdf | current-version.html
versions/v01-<hash8>.pdf | .html          # one per distinct confirmed AcknowledgementVersion
manifest.json
```

## `evidence.csv`

The file is UTF-8 with a BOM and CRLF line endings. The header block comes first, followed by a blank line and then the table:

```text
Document,<title>
Document last updated,<ISO 8601>
Request created,<ISO 8601>,Round,<n>,State,<open|closed|withdrawn>
Exported at,<ISO 8601>,Exported by,<name>
```

Each audience member in the current round gets one row per covered document. Single-document requests therefore have exactly one row per person.

| Column | Source |
|---|---|
| Name | The user's current name, or the snapshot if the user was deleted. |
| Email | The user's email, or the snapshot. |
| Status | Confirmed, Outstanding, Overdue, Left the workspace or Can't open the policy. |
| Document | The covered document title (packs). |
| Acknowledged at | `acknowledgements.createdAt` (ISO 8601, UTC). |
| Method | In Outline, From email, In person or Via integration. |
| Recorded by | `recordedByName` (in person). |
| Typed name | `typedName`. |
| Briefing date | `briefingDate`. |
| Version file | `versions/v01-<hash8>.pdf`, the file this row confirmed. |
| Version hash | The full sha256 `contentHash`. |
| Version timestamp | `acknowledgement_versions.documentUpdatedAt`. |
| IP address | `ipAddress`. |
| Browser | `userAgent`. |

Earlier rounds are appended as further tables headed `Round <n>`. Withdrawn requests carry a header line `Withdrawn,<date>` and are exported for admins only.

**Formula neutralisation**: a cell is prefixed with `'` when its value starts with `=`, `+`, `-`, `@`, `\t` or `\r`. Cells are then quoted per RFC 4180.

## `manifest.json`

```json
{
  "requestId": "…",
  "documentId": "…",
  "exportedAt": "…",
  "versionFormat": "pdf | html",
  "files": [{ "path": "evidence.csv", "sha256": "…" }]
}
```

`versionFormat` is `html` when the edition has no PDF renderer (research R11).
