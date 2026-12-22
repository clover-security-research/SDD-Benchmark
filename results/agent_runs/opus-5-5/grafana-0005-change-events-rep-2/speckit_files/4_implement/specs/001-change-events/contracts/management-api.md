# Contract: Change source management API

**Base**: `/api/change-events` (org taken from the signed-in user's current org, as in other legacy APIs).
**Auth**: `middleware.ReqSignedIn` + RBAC (`ac.Middleware`). All routes 404 when `changeEvents` is off.
**Implemented in**: `pkg/services/changeevents/api.go`. Swagger annotations follow
`pkg/services/correlations/api.go`; run `make swagger-gen`.
**Consumers**: Admin UI, HTTP API users, Grafana Terraform provider (separate repo).

## Resource representation (`ChangeSourceDTO`)

```json
{
  "uid": "Xb3k9QmT2aLp7Vn1Rz8cYd",
  "orgId": 1,
  "name": "payments-ci",
  "type": "github",
  "state": "active",
  "defaultLabels": { "env": "prod", "team": "payments" },
  "linkedDashboards": ["abc123"],
  "linkedFolders": [],
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/Xb3k9QmT2aLp7Vn1Rz8cYd",
  "secretSet": true,
  "previousSecretExpires": "2026-12-14T10:00:00Z",
  "enrichmentTokenSet": false,
  "enrichmentHosts": ["https://gitlab.halvorsen.example:8443"],
  "quietDuringDeploys": { "enabled": true, "windowMinutes": 15 },
  "allowUnverifiedArgoCD": false,
  "alsoPostTo": [{ "orgId": 3, "name": "BU Retail", "status": "ok" }],
  "provisioned": false,
  "lastDeliveryAt": "2026-12-13T09:59:00Z",
  "created": "…", "updated": "…", "createdBy": 7, "updatedBy": 7,
  "version": 3
}
```

Secrets and tokens are **never** returned except in the `secret` field of create/rotate responses.
`ingestUrl` is built from `cfg.AppURL`.

## Endpoints

| Method & path | Permission | Request | Response | Errors |
|---|---|---|---|---|
| `GET /sources` | `changesources:read` `changesources:*` | `?state=active\|disabled\|deleted&query=` | `ChangeSourceDTO[]` (filtered by scope) | — |
| `POST /sources` | `changesources:write` `changesources:*` | `CreateChangeSourceCommand` | `201 { source: DTO, secret: "gce_…" }` | 400 validation; 403 target org not permitted (names org); 409 name taken; 422 `max_sources_per_org` reached (message states limit) |
| `GET /sources/:uid` | `changesources:read` `changesources:uid:<uid>` | — | DTO | 404 |
| `PUT /sources/:uid` | `changesources:write` scope uid | `UpdateChangeSourceCommand` incl. `version` | DTO | 400; 403 provisioned / target org not permitted; 404; 409 version conflict |
| `POST /sources/:uid/disable` | write | `{ "endOpenWindows": false }` | DTO | 403 provisioned |
| `POST /sources/:uid/enable` | write | — | DTO | |
| `DELETE /sources/:uid` | write | `?endOpenWindows=false` | `204` | 403 provisioned |
| `POST /sources/:uid/restore` | write | — | DTO | 404 if purged; 409 name now taken |
| `POST /sources/:uid/rotate-secret` | write | `{ "revokePrevious": false }` | `{ source: DTO, secret: "gce_…" }` | |
| `PUT /sources/:uid/enrichment-token` | write | `{ "token": "…" }` or `{ "token": null }` to clear | DTO | |
| `POST /sources/:uid/test` | write | — | `{ status: 202, result: "accepted", eventUid }` — goes through the same ingest pipeline using a server-signed Generic sample (FR-007) | |
| `GET /sources/:uid/deliveries` | read | `?limit=100` | `DeliveryDTO[]` (no bodies) | |
| `GET /orgs/permitted-targets` | signed in | — | `[{orgId,name}]` orgs where user has `changesources:write` (picker, FR-045) | |
| `GET /incoming` | `changesources:read` `changesources:*` | — | `[{sourceUid, sourceName, owningOrgId, owningOrgName, lastDeliveryAt}]` (FR-047) | |
| `DELETE /incoming/:sourceUID` | `changesources:write` `changesources:*` | — | `204`; removes **current org** from that source's targets | 404 |
| `GET /events/:eventUid/raw` | `changesources:read` `changesources:*` **and** `annotations:read` | — | `{ body: "<string>", headers: {…}, format, ingestUrl }` for the event in the current org | 404 (also when caller lacks permission — no existence leak) |

### Commands

`CreateChangeSourceCommand`:

```json
{
  "name": "payments-ci", "type": "github",
  "defaultLabels": {"env":"prod"}, "linkedDashboards": [], "linkedFolders": [],
  "enrichmentToken": "optional", "enrichmentHosts": [],
  "quietDuringDeploys": {"enabled": false, "windowMinutes": 15},
  "allowUnverifiedArgoCD": false,
  "alsoPostTo": [3, 4]
}
```

`UpdateChangeSourceCommand`: same minus `type` (immutable) and `enrichmentToken` (dedicated endpoint), plus
`version`. `alsoPostTo` is the full desired list; the server computes added/removed orgs and checks
`changesources:write` in each **added** org for the acting user; orgs already present are preserved even if
the actor lacks permission there; removing an org requires write permission on the source only.

`DeliveryDTO`: `{ "received", "format", "result", "reason", "httpStatus", "verified" }`.

## Copy as curl (built client-side from `/events/:eventUid/raw`)

```bash
curl -X POST '<ingestUrl>' \
  -H 'Content-Type: application/json' \
  -H 'X-GitHub-Event: deployment_status' \
  -H 'X-Hub-Signature-256: <REPLACE_WITH_SIGNATURE>' \
  --data-binary @- <<'GRAFANA_CHANGE_EOF'
<raw body>
GRAFANA_CHANGE_EOF
```

Signature/token headers are always the literal placeholder `<REPLACE_WITH_SIGNATURE>` /
`<REPLACE_WITH_SECRET>` (FR-030); body goes in a quoted heredoc so it cannot break out of the shell command.

## Audit

Every mutating route above is an authenticated API request and is captured by enterprise request auditing
with the acting user (FR-057).
