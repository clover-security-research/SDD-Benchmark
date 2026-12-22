# Contract: Queue API (machine-readable, FR-037)

**Feature**: `001-plugin-catalog-requests` | **Endpoint**: `GET ${rootURL}/plugin-catalog/queue/api/json` (also `/api/xml`, `/api/python` via the standard Jenkins `Api` class)

- **Permission**: Overall/Read. 404 when the catalog is disabled.
- **Mechanism**: `@ExportedBean` on `CatalogQueue` and `QueueEntry`; standard `tree=`, `depth=` and `pretty=true`
  parameters apply. Paging: `start` (default 0) and `limit` (default 100, max 1000), newest first.
- **Secrecy**: no field may contain a token value; `downloadUrl` is always the redacted form (query parameter
  named by the site's `tokenParam` removed). Covered by the SC-007 automated search.
- **Stability**: field names below are the contract; new fields may be added, existing ones are not renamed.

## Response shape (JSON)

```json
{
  "_class": "jenkins.plugins.catalog.CatalogQueue",
  "total": 2,
  "start": 0,
  "limit": 100,
  "windowSchedule": "TZ=UTC\n0 5 * * 2,4",
  "nextWindow": "2026-12-15T05:00:00Z",
  "running": false,
  "entries": [
    {
      "_class": "jenkins.plugins.catalog.QueueEntry",
      "id": 42,
      "pluginId": "pipeline-graph-view",
      "action": "INSTALL",
      "targetVersion": "3.4",
      "resolvedVersion": "3.4",
      "siteId": "default",
      "downloadUrl": "https://updates.jenkins.io/download/plugins/pipeline-graph-view/3.4/pipeline-graph-view.hpi",
      "sha256": "3f1c…",
      "queuedBy": "ola",
      "originRequestId": 17,
      "status": "INSTALLED",
      "reason": null,
      "advisoryUrl": null,
      "queuedAt": "2026-12-13T10:02:11Z",
      "startedAt": "2026-12-15T05:00:03Z",
      "finishedAt": "2026-12-15T05:00:41Z",
      "dependencies": [
        { "pluginId": "echarts-api", "version": "5.5.1-1", "siteId": "default", "sha256": "…", "change": "UPGRADE", "result": "INSTALLED" }
      ]
    },
    {
      "_class": "jenkins.plugins.catalog.QueueEntry",
      "id": 43,
      "pluginId": "git",
      "action": "POLICY_UPDATE",
      "targetVersion": null,
      "resolvedVersion": "5.7.1-nw1",
      "siteId": "catalog-northwind-plugins",
      "downloadUrl": "https://artifacts.northwind.example/jenkins/git/5.7.1-nw1/git.hpi",
      "sha256": null,
      "queuedBy": "policy",
      "originRequestId": null,
      "status": "SKIPPED_SECURITY_WARNING",
      "reason": "Version 5.7.1-nw1 is affected by an active security warning",
      "advisoryUrl": "https://www.jenkins.io/security/advisory/…",
      "queuedAt": "2026-12-15T05:00:01Z",
      "startedAt": "2026-12-15T05:00:02Z",
      "finishedAt": "2026-12-15T05:00:02Z",
      "dependencies": []
    }
  ]
}
```

## Field semantics

| Field | Type | Notes |
|---|---|---|
| `action` | enum | `INSTALL`, `UPGRADE`, `POLICY_UPDATE`, `ROLLBACK`, `ROLLBACK_NOW` |
| `status` | enum | `QUEUED`, `RUNNING`, `INSTALLED`, `FAILED`, `SKIPPED_SECURITY_WARNING`, `CANCELLED`, `INTERRUPTED` |
| `sha256` | string\|null | SHA-256 of the installed artifact (hex), `null` until installed. |
| `queuedBy` | string | User id or the literal `policy`. |
| `reason` | string\|null | Redacted. Fixed prefixes for machine use: `Site unavailable:`, `Artifact changed since approval`, `Requires Jenkins`, `Dependency`, `Security warning`. |
| timestamps | string | ISO-8601 UTC, `null` when not reached. |
