# Contract: Audit log

**Feature**: `001-plugin-catalog-requests` | Requirements: FR-031, FR-032, SC-008

## Sinks

1. The JUL logger `jenkins.plugins.catalog.audit` at `INFO`. Administrators can attach it to a Log Recorder or an external handler.
2. The file `$JENKINS_HOME/logs/plugin-catalog/audit.<n>.log`, rotated by size: 10 MB × 10 files by default. Override with the system properties `jenkins.plugins.catalog.audit.CatalogAuditLog.limitBytes` and `.count`.

Download log (FR-032): logger `jenkins.plugins.catalog`, level `INFO`, message `Downloading {pluginId} {version} from {credentialFreeLocation}`.

## Line format

Each event is one line of UTF-8 JSON, with no pretty-printing:

```json
{"ts":"2026-12-15T05:00:03.120Z","event":"INSTALL_RESULT","actor":"schedule","subjectType":"action","subjectId":"42","details":{"pluginId":"pipeline-graph-view","type":"INSTALL","version":"3.4","siteId":"default","status":"INSTALLED","originRequestId":"17"}}
```

- `actor` is a user id, or `schedule` (window started by the cron), or `SYSTEM`.
- `details` keys are allow-listed per event type (table below). Values are strings. Before writing, values are passed through the site URL redactor. **A token value can never be written**, because no event accepts a token field and URLs are redacted.

## Event catalogue (covers every FR-031 item)

| Event | subjectType | details keys |
|---|---|---|
| `CATALOG_ENABLED` / `CATALOG_DISABLED` | catalog | `seededEntries` |
| `SETTINGS_CHANGED` | catalog | `field` (`maintenanceWindow`, `hideLatestPolicy`, `sourceUrlAllowList`), `from`, `to` |
| `ENTRY_ADDED` | entry | `pluginId`, `policy`, `pinnedVersion`, `siteId`, `addedBy`, `originRequestId` |
| `ENTRY_EDITED` | entry | `pluginId`, `field`, `from`, `to` |
| `ENTRY_REMOVED` | entry | `pluginId`, `cancelledActions` |
| `ENTRY_REBOUND` | entry | `pluginId`, `fromSiteId`, `toSiteId`, `originRequestId` |
| `POLICY_CHANGED` | entry | `pluginId`, `from`, `to`, `reason` (`admin`, `rollback`, `restore`) |
| `REQUEST_FILED` | request | `pluginId`, `kind`, `version`, `siteId`, `sourceUrl` (redacted) |
| `REQUEST_EDITED` | request | `fields`, `material` (`true`/`false`), `revision` |
| `REQUEST_APPROVED` | request | `revision`, `approvalCount` |
| `REQUEST_APPROVAL_CLEARED` | request | `clearedApprovers`, `revision` |
| `REQUEST_REJECTED` | request | `comment` (truncated to 500 characters) |
| `SITE_ADDED` / `SITE_EDITED` / `SITE_DELETED` | site | `siteId`, `displayName`, `url`, `owner`, `tokenChanged` (`true`/`false`, never the value) |
| `SITE_REORDERED` | site | `order` |
| `SITE_CONVERTED` | site | `siteId`, `url` |
| `ACTION_QUEUED` / `ACTION_CANCELLED` | action | `pluginId`, `type`, `requestedVersion`, `originRequestId`, `reason` |
| `WINDOW_STARTED` / `WINDOW_FINISHED` | window | `windowId`, `trigger`, `actions`, `installed`, `failed`, `skipped`, `restartScheduled` |
| `INSTALL_RESULT` | action | `pluginId`, `type` (INSTALL, UPGRADE or ROLLBACK), `version`, `siteId`, `status`, `statusDetail`, `originRequestId`, `sha256` |
