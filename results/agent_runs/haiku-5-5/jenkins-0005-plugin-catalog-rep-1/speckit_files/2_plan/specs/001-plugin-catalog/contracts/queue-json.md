# Contract: Queue and history JSON

**Feature**: [../spec.md](../spec.md) | **Requirements**: FR-031, FR-032, FR-040, SC-008

Machine-readable form of the queue and of request approval history. Available to every user with Overall/Read (FR-032). Served through Jenkins' standard `api/json` convention on the catalog root action.

## Endpoints

| Path | Method | Returns |
|---|---|---|
| `/plugin-catalog/queue/api/json` | GET | Queue actions (paged) |
| `/plugin-catalog/queue/api/json?status=QUEUED,RUNNING` | GET | Filtered by status |
| `/plugin-catalog/request/{id}/api/json` | GET | One request with approvals and history |
| `/plugin-catalog/request/{id}/export?format=json` | GET | Approval history export (FR-040). Files: JSON now; CSV may follow |

Query parameters for the queue: `status` (comma list), `pluginId`, `limit` (default 100, max 500), `start` (offset).

## Queue response (200)

```json
{
  "_class": "jenkins.plugins.catalog.CatalogJsonApi$QueueResponse",
  "total": 42,
  "start": 0,
  "limit": 100,
  "actions": [
    {
      "id": 17,
      "pluginId": "pipeline-graph-view",
      "actionType": "INSTALL",
      "resolvedVersion": "3.4.1",
      "site": { "id": "northwind-plugins", "name": "northwind-plugins" },
      "downloadUrl": "https://updates.example.com/download/plugins/pipeline-graph-view/3.4.1/pipeline-graph-view.hpi",
      "sha256": "9f2c...e1",
      "queuedBy": "ola",
      "queuedAt": "2026-12-24T10:03:00Z",
      "requestId": 12,
      "status": "INSTALLED",
      "statusDetail": null,
      "startedAt": "2026-12-24T22:00:02Z",
      "finishedAt": "2026-12-24T22:00:41Z"
    }
  ]
}
```

### Field rules

- `status`: one of `QUEUED`, `RUNNING`, `INSTALLED`, `SKIPPED`, `FAILED`, `CANCELLED`.
- `statusDetail` carries the reason text used in the UI (for example `Skipped — security warning`, with `advisoryUrl` set as an extra field when the warning has a link).
- `downloadUrl` has any credential query parameter (for example the site token) removed. The token is never present (FR-007).
- `sha256` is `null` only while the action is `QUEUED` and the file has not been fetched.
- Timestamps are ISO-8601 UTC.
- `site` is present even when the site is no longer listed, with a `warning` field set (spec edge case).

## Request history export (200)

```json
{
  "requestId": 12,
  "pluginId": "pipeline-graph-view",
  "requestedVersion": "3.4",
  "status": "APPROVED",
  "requester": "ola",
  "approvals": [
    { "userId": "tomasz", "approvedAt": "2026-12-24T09:12:00Z" },
    { "userId": "priya", "approvedAt": "2026-12-24T09:40:00Z" }
  ],
  "history": [
    { "type": "FILED", "userId": "ola", "at": "2026-12-24T09:00:00Z", "detail": "" },
    { "type": "APPROVED", "userId": "tomasz", "at": "2026-12-24T09:12:00Z", "detail": "" },
    { "type": "APPLIED_TO_CATALOG", "userId": "priya", "at": "2026-12-24T09:40:00Z", "detail": "policy=LATEST_PATCH" }
  ],
  "decision": { "userId": "priya", "at": "2026-12-24T09:40:00Z", "comment": "" }
}
```

Each approval's user and time, each edit, and the final decision are included (FR-040, SC-008). Source addresses are included with credentials redacted.

## Compatibility

- Fields may be added in later releases. Existing fields and their meanings do not change without a version bump noted in the release notes.
- Status names are part of the public contract. Any new status must be documented here before use.
