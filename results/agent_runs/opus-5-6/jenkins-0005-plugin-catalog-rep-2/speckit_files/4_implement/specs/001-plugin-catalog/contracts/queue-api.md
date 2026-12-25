# Contract: Queue data interface

`GET /plugin-catalog/queue/api/json`, with Overall/Read. It uses the standard Jenkins remote API, so `tree` and `depth` work, and `/api/xml` returns the same data.

```json
{
  "_class": "jenkins.plugins.catalog.install.CatalogQueue",
  "enabled": true,
  "nextWindow": 1798250400000,
  "items": [
    {
      "id": "a-000123",
      "plugin": "pipeline-graph-view",
      "action": "INSTALL",
      "version": "3.4",
      "site": "default",
      "url": "https://updates.jenkins.io/download/plugins/pipeline-graph-view/3.4/pipeline-graph-view.hpi",
      "sha256": "9f2c…",
      "queuedBy": "rita",
      "origin": "REQUEST",
      "requestId": "r-000045",
      "parentId": null,
      "runId": "w-000012",
      "status": "INSTALLED",
      "reasonCode": null,
      "reason": null,
      "advisoryUrl": null,
      "skippedVersions": null,
      "queuedAt": 1798200000000,
      "startedAt": 1798250400000,
      "finishedAt": 1798250700000
    }
  ]
}
```

| Rule | Detail |
|---|---|
| Order | Open actions first, then newest first |
| Times | Milliseconds since 1970 UTC; null when not reached |
| `nextWindow` | Null when no window is set or the catalog is off |
| `sha256` | Lowercase hex; null until downloaded |
| `queuedBy` | Null for automatic upgrades, whose `origin` is `POLICY` |
| `url` | Never contains a token; every query value is replaced by `***` |
| `status`, `reasonCode`, `action`, `origin` | Values in [data-model.md](../data-model.md) |
| `skippedVersions` | Newer versions that weren't chosen because they can't be installed, for example because of a security warning; separated by commas |
| `reason` | Localised text; use `reasonCode` in scripts |

Pages and this interface read the same masked values. New fields may be added; existing fields keep their meaning.
