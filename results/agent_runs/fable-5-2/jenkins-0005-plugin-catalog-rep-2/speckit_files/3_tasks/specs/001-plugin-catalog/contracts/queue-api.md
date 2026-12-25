# Contract: Queue API

`GET /plugin-catalog/queue/api/json` (also `/api/xml`, as for any Stapler `Api`)

- **Access**: Overall/Read, identical to the queue page. `404` while the catalog is off. Standard `tree=` and `depth=` parameters work.
- **Content**: exactly the fields the queue page shows, with the same redactions. There is no field for tokens, URL user-info, source-URL credentials or preview excerpts in the exported beans.

## Response shape

```json
{
  "_class": "jenkins.plugincatalog.CatalogQueue",
  "running": true,
  "lastWindow": {
    "id": "w-20261225-0200",
    "trigger": "SCHEDULE",
    "startedBy": "SYSTEM",
    "startedAt": 1798164000000,
    "finishedAt": null
  },
  "nextWindow": 1798250400000,
  "items": [
    {
      "id": "a-000123",
      "pluginId": "git",
      "action": "UPGRADE",
      "requestedVersion": null,
      "resolvedVersion": "5.7.1",
      "site": { "id": "pc-4f2a", "name": "Team repo" },
      "downloadLocation": "https://repo.example.com/plugins/git/5.7.1/git.hpi",
      "sha256": "9f2c…",
      "queuedBy": "alice",
      "trigger": "REQUEST",
      "requestId": 42,
      "parentActionId": null,
      "status": "QUEUED",
      "statusText": "Queued",
      "reason": null,
      "reasonUrl": null,
      "queuedAt": 1798160000000,
      "startedAt": null,
      "finishedAt": null
    }
  ]
}
```

## Field notes

| Field | Notes |
|---|---|
| `items` | queued and running actions plus actions completed since the last window finished; older completed actions are on the history page |
| `status` | one of the values in [data-model.md](../data-model.md#queueentry) |
| `statusText` | the localized text the page shows, including the reason |
| `reasonUrl` | advisory link for `SKIPPED_SECURITY_WARNING`; otherwise null |
| `downloadLocation` | redacted; null until resolved |
| `sha256` | lower-case hex; null until resolved |
| `queuedBy` | user id, or `SYSTEM` for policy-driven upgrades and their dependencies |
| `requestId` | visible to everyone with Overall/Read (the request's content is not) |
| `site` | null for source-URL entries, in which case `sourceUrl` (redacted) is present instead |

## Compatibility

Fields may be added. Status values may be added; clients must treat an unknown status as not final unless `finishedAt` is set.
