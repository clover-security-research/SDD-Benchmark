# Contract: Audit log (FR-039, FR-040, Story 7)

**Feature**: `001-plugin-catalog-requests`

## Sinks

1. JUL logger `jenkins.plugins.catalog.audit` at level `INFO` (can be routed to *System Log* recorders or external
   handlers by administrators).
2. File `$JENKINS_HOME/logs/plugin-catalog/audit.log`, one JSON object per line (UTF-8), rotated by size
   (10 MB × 10 files, `audit.log.1` … `audit.log.9`). Retention otherwise follows the controller's log handling.
3. Read-only UI at `/plugin-catalog/audit/` for Overall/SystemRead and Overall/Administer.

## Record format

```json
{"v":1,"type":"REQUEST_APPROVED","user":"sam","timestamp":"2026-12-13T12:05:00.123Z","details":{"requestId":17,"pluginId":"pipeline-graph-view","approvers":["rita","sam"]}}
```

| Field | Rules |
|---|---|
| `v` | Format version, `1`. |
| `type` | One of the event types below. |
| `user` | Acting user id; `SYSTEM` for scheduled window runs and policy updates. |
| `timestamp` | ISO-8601 UTC with milliseconds. |
| `details` | Flat-ish JSON object; strings pass through the token redactor; never contains `Secret` plaintext, PEM private material, or response bodies. |

## Event types (covers Story 7 scenario 4)

| Type | Key details |
|---|---|
| `CATALOG_ENABLED`, `CATALOG_DISABLED` | `importedEntries` (first enable) |
| `ENTRY_ADDED`, `ENTRY_EDITED`, `ENTRY_REMOVED` | `pluginId`, `changes[{field,before,after}]`, `cancelledQueueIds` |
| `HOLD_CLEARED` | `pluginId`, `fromVersion` |
| `REQUEST_FILED`, `REQUEST_EDITED`, `REQUEST_APPROVAL_ADDED`, `REQUEST_APPROVALS_WITHDRAWN`, `REQUEST_APPROVED`, `REQUEST_REJECTED` | `requestId`, `pluginId`, `revision`, changes / approvers / comment |
| `SITE_REGISTERED`, `SITE_EDITED`, `SITE_CHANGE_PROPOSED`, `SITE_APPROVED`, `SITE_CHANGE_REJECTED`, `SITE_DELETED`, `SITES_REORDERED`, `SITE_ADOPTED`, `SITE_TOKEN_CHANGED` | `siteId`, `url` (redacted), `certificateSha256`, `order` — never the token |
| `ACTION_QUEUED`, `ACTION_CANCELLED` | `queueId`, `pluginId`, `action`, `targetVersion` |
| `WINDOW_STARTED`, `WINDOW_FINISHED`, `WINDOW_SKIPPED` | `runId`, `trigger`, `actionIds`, `restartScheduled` |
| `ACTION_RESULT` | `queueId`, `pluginId`, `status`, `version`, `sha256`, `reason` |
| `ROLLBACK_NOW` | `queueId`, `pluginId`, `fromVersion`, `toVersion` |
| `SETTINGS_CHANGED` | `windowSchedule`, `allowedSourceHosts` before/after |
| `ACTION_REFUSED` | `action`, `reason` (e.g. self-approval, duplicate approval, not owner) |

## System log line (FR-040)

Logger `jenkins.plugins.catalog.WindowRunner`, `INFO`:
`Plugin catalog downloading {pluginId} {version} from {redactedUrl}`.
