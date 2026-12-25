# Contract: Change Sources Management API

**Feature**: `001-change-events` | **Consumers**: Grafana UI, Terraform provider, automation | **Spec**: FR-001 to FR-007, FR-042 to FR-044, FR-053, FR-056, FR-057, US1, US6 to US8

All routes are under `/api/change-sources`, are organization-scoped to the caller's current organization, and require a signed-in user. Routes are registered only when `grafana.changeEvents` is on.

## Permissions

| Action | Required |
| --- | --- |
| List and read a source (no secrets) | Change-source reader, or Org Admin (FR-057) |
| Read the ingest URL and copy the secret action | Change-source reader or Org Admin (FR-057) |
| Create, edit, disable, enable, delete, restore, rotate secret, send test event | Change-source writer, or Org Admin (FR-056) |
| List target organizations in the picker | Caller's own memberships only (FR-043) |
| Add a target organization | Caller can manage change sources in that org (FR-043) |

## Resource shape: ChangeSource

```json
{
  "uid": "7f3c2b1e9a0d4c6f8e2b1a9d3c5e7f10",
  "name": "payments pipeline",
  "type": "github",
  "defaultLabels": { "team": "payments", "environment": "prod" },
  "linkedDashboards": ["dash-uid-1"],
  "linkedFolders": ["folder-uid-1"],
  "targetOrgIds": [4, 7],
  "trustedEnrichmentHosts": ["github.example.com"],
  "enrichmentTokenSet": true,
  "quiet": { "enabled": false, "windowSeconds": 900 },
  "state": "active",
  "deletedAt": null,
  "ingestUrl": "https://grafana.example.com/api/change-sources/ingest/7f3c2b1e9a0d4c6f8e2b1a9d3c5e7f10",
  "created": "2026-12-24T10:00:00Z",
  "updated": "2026-12-24T10:00:00Z"
}
```

Never present in any read response (FR-006):
- signing secret
- previous secret
- enrichment token value (only `enrichmentTokenSet: true`)

`ingestUrl` is returned to readers only (FR-057).

## Endpoints

| Method | Path | Purpose | Success |
| --- | --- | --- | --- |
| `GET` | `/api/change-sources` | List active sources. `?state=deleted` lists "Recently deleted" | `200` array |
| `POST` | `/api/change-sources` | Create a source. Response includes `signingSecret` once (FR-002) | `201` ChangeSource + `signingSecret` |
| `GET` | `/api/change-sources/{uid}` | Read a source | `200` ChangeSource |
| `PATCH` | `/api/change-sources/{uid}` | Edit settings. Cannot change `type` after creation | `200` ChangeSource |
| `POST` | `/api/change-sources/{uid}/disable` | Disable (FR-017, US7) | `200` ChangeSource |
| `POST` | `/api/change-sources/{uid}/enable` | Re-enable | `200` ChangeSource |
| `DELETE` | `/api/change-sources/{uid}` | Move to "Recently deleted" (FR-019) | `202` |
| `POST` | `/api/change-sources/{uid}/restore` | Restore from "Recently deleted" (FR-019) | `200` ChangeSource |
| `POST` | `/api/change-sources/{uid}/rotate-secret` | Rotate; returns new secret once and keeps the old one for 24 h (FR-004, FR-005) | `200` `{"signingSecret": "...", "previousExpiresAt": "..."}` |
| `POST` | `/api/change-sources/{uid}/test-event` | Send a sample delivery through the ingest path (US1) | `202` `{"id": ...}` |
| `POST` | `/api/change-sources/{uid}/enrichment-token` | Set or replace the token. Write-only | `204` |

Creating or editing a source may update `linkedDashboards` and `linkedFolders`. These only control where the Changes annotation is switched on (spec Assumptions); they do not change where events are stored.

## Validation and error responses

Errors use the repository's standard error envelope:

```json
{ "message": "...", "messageId": "changeevents.<code>", "statusCode": 400 }
```

| Condition | Status | `messageId` |
| --- | --- | --- |
| Name empty or over 190 characters | `400` | `changeevents.name-invalid` |
| Unknown `type` | `400` | `changeevents.type-invalid` |
| `windowSeconds` below 60 | `400` | `changeevents.window-invalid` |
| `windowSeconds` above 7200 | `200` with `warnings: ["window capped at 7200 seconds"]` | n/a (FR-050) |
| Trusted host includes a path or scheme | `400` | `changeevents.host-invalid` |
| Target org the caller cannot manage | `403` | `changeevents.target-org-forbidden` |
| Organization limit reached | `409` with clear message | `changeevents.source-limit` (FR-053, edge case) |
| Duplicate name in org | `409` | `changeevents.name-taken` |
| Source not found, or not visible to caller | `404` | n/a |
| Restore when not deleted | `409` | `changeevents.not-deleted` |

## Pagination

`GET /api/change-sources` returns all sources for the org. Expected count is bounded by the per-org limit (default 100), so no pagination in the first release.

## Provisioning

Sources can also be defined in provisioning files (FR-059). Provisioned sources are read-only in the UI and API for edits, with a `provenance` field set to `file`. Only server administrators can place provisioning files. A provisioned source names its organization in the file.

## Audit (FR-062)

Creation, update, deletion, restoration and secret rotation write audit entries when enterprise auditing is available. Each entry records the acting user.

## Analytics (FR-063)

Analytics events on create and on the share of dashboards using the Changes annotation contain source type and counts only. They never include names, UIDs or labels.
