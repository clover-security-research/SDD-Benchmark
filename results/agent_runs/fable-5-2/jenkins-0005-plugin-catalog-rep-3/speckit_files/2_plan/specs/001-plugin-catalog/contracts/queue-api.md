# Contract: Machine-Readable Queue

`GET <root>/plugin-catalog/queue/api/json` (FR-047). Also available as `api/xml`, like every exported Jenkins object. `tree` and `depth` parameters work as elsewhere in Jenkins.

- **Permission**: Overall/Read, the same as the Queue page.
- **Content**: open entries (`QUEUED`, `RUNNING`, `AWAITING_RESTART`, `BLOCKED`) and completed entries of the last 400 days, newest first.
- **Redaction**: identical to the page. `downloadAddress` values have no user-info, query string or fragment. No field carries a token.

## Shape

```json
{
  "_class": "jenkins.plugins.catalog.CatalogQueue",
  "catalogEnabled": true,
  "maintenanceWindow": "TZ=Etc/UTC\n0 5 * * 2",
  "windowRunning": false,
  "entries": [
    {
      "id": "q-000123",
      "pluginId": "pipeline-graph-view",
      "action": "INSTALL",
      "requestedVersion": "3.4",
      "resolvedVersion": "3.4",
      "source": "Update center",
      "downloadAddress": "https://updates.jenkins.io/download/plugins/pipeline-graph-view/3.4/pipeline-graph-view.hpi",
      "sha256": "9f2c…",
      "dependencies": [
        {
          "pluginId": "ionicons-api",
          "version": "74.v93d5eb_813d5f",
          "source": "Update center",
          "downloadAddress": "https://updates.jenkins.io/download/plugins/ionicons-api/74.v93d5eb_813d5f/ionicons-api.hpi",
          "sha256": "41aa…"
        }
      ],
      "queuedBy": "priya",
      "causedBy": null,
      "requestNumber": 17,
      "status": "INSTALLED",
      "reason": null,
      "advisoryUrl": null,
      "previousVersion": null,
      "queuedAt": 1798243200000,
      "startedAt": 1798261200000,
      "completedAt": 1798261980000
    }
  ]
}
```

## Fields

| Field | Type | Notes |
|---|---|---|
| `action` | `INSTALL` \| `UPGRADE` \| `ROLLBACK` | |
| `status` | `QUEUED` \| `RUNNING` \| `AWAITING_RESTART` \| `INSTALLED` \| `ROLLED_BACK` \| `FAILED` \| `SKIPPED_SECURITY_WARNING` \| `BLOCKED` \| `CANCELLED` | FR-046 |
| `reason` | string or null | Present for `FAILED`, `SKIPPED_SECURITY_WARNING`, `BLOCKED`. |
| `advisoryUrl` | string or null | Present for `SKIPPED_SECURITY_WARNING`. |
| `queuedBy` | user id, or `window` | FR-049 |
| `causedBy` | user id or null | Set when `queuedBy` is `window`. |
| `resolvedVersion`, `downloadAddress`, `sha256` | string or null | Null until the entry has been resolved. |
| `sha256` | lower-case hex | |
| times | epoch milliseconds or null | |

## Compatibility

Field names and enum values above are the published contract. New fields may be added; existing ones are not renamed or removed.
