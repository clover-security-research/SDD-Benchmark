# Contract: Audit log and approval export

## Audit file

`$JENKINS_HOME/logs/plugin-catalog/audit-YYYY-MM.log`, UTF-8, one JSON object per line:

```json
{"time":"2026-12-25T02:00:07Z","actor":"rita","event":"REQUEST_APPROVED","objectType":"request","objectId":"r-000045","result":"OK","details":{"plugin":"git","version":"5.7.0-nw3","digest":"4be1…"}}
```

- `actor` is a user id, or `maintenance-window` for unattended work. In that case `details` includes `entry`, `requestId` when there is one, and `runId`.
- The system log gets the same event through the `jenkins.plugins.catalog.audit` logger, with control characters escaped.
- Tokens, full source URLs and response excerpts are never written.

| Area | Events |
|---|---|
| Settings | `CATALOG_ENABLED`, `CATALOG_DISABLED`, `SETTINGS_CHANGED` |
| Entries | `ENTRY_CREATED`, `ENTRY_CHANGED`, `ENTRY_REMOVED` |
| Requests | `REQUEST_FILED`, `REQUEST_EDITED`, `REQUEST_APPROVED`, `REQUEST_REJECTED` |
| Sites | `SITE_CREATED`, `SITE_CHANGED`, `SITE_DELETED`, `SITE_REORDERED`, `SITE_CONVERTED`, `SITE_CHANGE_CONFIRMED` |
| Queue | `ACTION_QUEUED`, `ACTION_CANCELLED`, `WINDOW_STARTED`, `WINDOW_FINISHED` |
| Results | `INSTALL_RESULT`, `UPGRADE_RESULT`, `ROLLBACK_RESULT` |

`result` is `OK`, `SKIPPED` or `FAILED`. The last two include `reasonCode`.

## Approval export

`GET /plugin-catalog/requests/<id>/export` returns `request-<id>-history.csv` as an attachment: UTF-8 with a byte-order mark, comma-separated, CRLF line ends, every field quoted.

Columns: `Time (UTC)`, `Event`, `User ID`, `User name`, `Plugin`, `Version`, `Pinned`, `Source`, `Artifact SHA-256`, `Content digest`, `Field`, `Old value`, `New value`, `Comment`, `Superseded`.

- Events appear oldest first. An edit has one row per changed field.
- Each approval row contains the content that was approved, not the current content.
- A value starting with `=`, `+`, `-`, `@`, tab or carriage return is prefixed with `'`.
- Query values in URLs are masked.
