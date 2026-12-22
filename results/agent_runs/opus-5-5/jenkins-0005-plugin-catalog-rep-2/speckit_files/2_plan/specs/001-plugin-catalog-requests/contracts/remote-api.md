# Contract: Remote API and history export (JSON)

**Feature**: `001-plugin-catalog-requests` | Requirements: FR-020, FR-028, FR-029, FR-011

Both documents are produced from the same model objects the UI renders (`@ExportedBean`), so the UI and the API always show the same fields with the same redaction (US8-AS1). Timestamps are in epoch milliseconds, matching existing Jenkins remote-API conventions. Unknown fields must be ignored by clients, and new fields may be added in later versions.

## 1. Queue: `GET /pluginCatalog/queue/api/json?depth=1`

Requires Overall/Read. The response shape (types are shown in place of values):

```json
{
  "_class": "jenkins.plugins.catalog.install.InstallQueue",
  "nextWindow": 1797224400000,
  "windowRunning": false,
  "actions": [
    {
      "_class": "jenkins.plugins.catalog.install.QueueAction",
      "id": 42,
      "pluginId": "pipeline-graph-view",
      "type": "INSTALL",
      "requestedVersion": "3.4",
      "resolvedVersion": "3.4",
      "siteId": "default",
      "downloadLocation": "https://updates.jenkins.io/download/plugins/pipeline-graph-view/3.4/pipeline-graph-view.hpi",
      "sha256": "9f2c…",
      "queuedBy": "alice",
      "originRequestId": 17,
      "parentActionId": null,
      "immediate": false,
      "status": "INSTALLED",
      "statusDetail": null,
      "advisoryUrl": null,
      "queuedAt": 1797100000000,
      "startedAt": 1797224400000,
      "finishedAt": 1797224460000,
      "windowId": "w-20261215T050000Z"
    }
  ]
}
```

- `nextWindow` is `null` when no schedule is configured. `actions` contains active and completed actions that have not been purged. Use `GET /pluginCatalog/queue/history/api/json?start=&limit=` (limit at most 1000) for paging.
- `status` is one of `QUEUED`, `RUNNING`, `INSTALLED`, `FAILED`, `SKIPPED`, `CANCELLED`. When it is `SKIPPED`, `statusDetail` starts with a stable reason code: `SECURITY_WARNING`, `REQUIRES_CORE`, `SITE_UNAVAILABLE`, `NO_CHECKSUM`, `DOWNGRADE_CONFLICT`, `DEPENDENCY_BLOCKED`, `SITE_MISSING` or `ALREADY_INSTALLED`. That code is followed by `: ` and a human-readable explanation. When it is `FAILED`, `CHECKSUM_MISMATCH` or `DOWNLOAD_FAILED` is used in the same way.
- **Invariants**: `downloadLocation` never contains userinfo or the site's token parameter. No field is ever the token.

## 2. Request: `GET /pluginCatalog/requests/{id}/api/json`

Requires Overall/Read. It exports the fields in data-model §4, except `events` (use the history export) and `preview.bodyHead`, which is only included at `depth>=1`.

## 3. Request history export: `GET /pluginCatalog/requests/{id}/history.json`

Requires Overall/Read. The schema is stable and versioned through `schemaVersion`:

```json
{
  "schemaVersion": 1,
  "controllerUrl": "https://ci.example.com/",
  "exportedAt": "2026-12-15T09:12:44Z",
  "exportedBy": "auditor1",
  "request": {
    "id": 17,
    "kind": "SITE_PLUGIN",
    "pluginId": "pipeline-graph-view",
    "requestedVersion": "3.4",
    "siteId": "default",
    "sourceUrl": null,
    "sha256": null,
    "justification": "…",
    "status": "APPROVED",
    "revision": 2,
    "requester": {"id": "alice", "fullName": "Alice A."}
  },
  "events": [
    {"at": "2026-12-13T10:00:00Z", "actor": "alice", "type": "REQUEST_FILED", "revision": 1, "details": {}},
    {"at": "2026-12-13T11:00:00Z", "actor": "bob", "type": "REQUEST_APPROVED", "revision": 1, "details": {}},
    {"at": "2026-12-13T11:30:00Z", "actor": "alice", "type": "REQUEST_EDITED", "revision": 2, "details": {"field": "requestedVersion", "from": "3.3", "to": "3.4"}},
    {"at": "2026-12-13T11:30:00Z", "actor": "system", "type": "APPROVALS_CLEARED", "revision": 2, "details": {"clearedApprovers": "bob"}},
    {"at": "2026-12-13T12:00:00Z", "actor": "bob", "type": "REQUEST_APPROVED", "revision": 2, "details": {}},
    {"at": "2026-12-13T12:05:00Z", "actor": "carol", "type": "REQUEST_APPROVED", "revision": 2, "details": {}},
    {"at": "2026-12-13T12:05:00Z", "actor": "carol", "type": "REQUEST_COMPLETED", "revision": 2, "details": {}},
    {"at": "2026-12-13T12:05:00Z", "actor": "carol", "type": "ACTION_LINKED", "revision": 2, "details": {"actionId": "42"}}
  ],
  "queueActions": [ { "...": "QueueAction object, same fields as §1" } ]
}
```

- `events` is ordered by `at` (ties keep insertion order). `queueActions` includes the action's current status at export time.
- The printable variant `GET /pluginCatalog/requests/{id}/history` renders the same data as an HTML table with a print stylesheet. It has no scripts or interactive controls.
