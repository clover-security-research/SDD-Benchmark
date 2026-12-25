# Contract: Queue API

`GET /plugin-catalog/queue/api/json` (also `api/xml`, with the usual `tree` and `depth` parameters of the Jenkins remote API).

- **Permission**: Overall/Read. Same data and same omissions as the Queue page (FR-044).
- **Never contains**: access tokens, addresses with user-info or token parameters, raw exception text, response excerpts.

## Response

```json
{
  "_class": "jenkins.plugincatalog.CatalogQueue",
  "enabled": true,
  "nextWindow": "2026-12-29T05:00:00Z",
  "windowRunning": false,
  "items": [
    {
      "id": 42,
      "plugin": "git",
      "action": "UPGRADE",
      "requestedVersion": null,
      "resolvedVersion": "5.7.1-nw1",
      "source": { "kind": "SITE", "id": "catalog-northwind", "name": "Northwind internal" },
      "downloadUrl": "https://repo.northwind.example/plugins/git/5.7.1-nw1/git.hpi",
      "sha256": "9f2c…e1",
      "queuedBy": "maintenance-window",
      "causeEntry": "git",
      "request": null,
      "windowRun": 17,
      "status": "INSTALLED",
      "reason": null,
      "advisoryUrl": null,
      "queuedAt": "2026-12-24T05:00:03Z",
      "startedAt": "2026-12-24T05:00:09Z",
      "finishedAt": "2026-12-24T05:00:14Z"
    }
  ]
}
```

## Fields

| Field | Type | Notes |
|---|---|---|
| `enabled` | boolean | Whether the catalog is on. |
| `nextWindow` | string (ISO-8601) or null | Null when no schedule is set. |
| `windowRunning` | boolean | |
| `items[].id` | number | Stable identifier of the action. |
| `items[].plugin` | string | Plugin id. |
| `items[].action` | `INSTALL` \| `UPGRADE` \| `ROLLBACK` | |
| `items[].requestedVersion` | string or null | |
| `items[].resolvedVersion` | string or null | Null until the window resolves it. |
| `items[].source` | object | `kind` is `SITE` or `LINK`; `id`; `name`. For `LINK`, `id` is the request number. |
| `items[].downloadUrl` | string or null | Redacted address (FR-012). |
| `items[].sha256` | string or null | Lower-case hex. |
| `items[].queuedBy` | string | User id, or `maintenance-window`. |
| `items[].causeEntry` | string or null | Entry or dependent plugin that caused an automatic action. |
| `items[].request` | number or null | Originating request number. |
| `items[].windowRun` | number or null | |
| `items[].status` | `QUEUED` \| `RUNNING` \| `INSTALLED` \| `ALREADY_INSTALLED` \| `FAILED` \| `SKIPPED_SECURITY_WARNING` \| `CANCELLED` | |
| `items[].reason` | string or null | Human-readable, localised, redacted. |
| `items[].advisoryUrl` | string or null | Set for `SKIPPED_SECURITY_WARNING`. |
| `items[].queuedAt`, `startedAt`, `finishedAt` | string (ISO-8601) or null | |

## Ordering and retention

- Items are ordered: running, queued (oldest first), then completed (newest first).
- Completed items older than 400 days are absent (FR-045).

## Compatibility

Fields may be added. Existing fields and status values are not renamed or removed without a deprecation period, as for other Jenkins remote API beans.
