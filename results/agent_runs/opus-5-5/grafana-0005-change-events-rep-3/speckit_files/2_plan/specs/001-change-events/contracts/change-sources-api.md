# Contract: Change Sources Management API

Base path: `/api/change-sources`. Authenticated (session, service account token). Org = the request's current org.
All routes exist only when the `changeEvents` toggle is on. Errors use Grafana's `errutil` JSON shape
(`{"message", "messageId", "statusCode"}`). Mutating routes are audited (FR-053).

## Resource shape

```json
{
  "uid": "a1b2c3",
  "name": "payments-ci",
  "type": "github",
  "formats": ["github"],
  "defaultLabels": [{"name": "env", "value": "prod", "locked": false},
                    {"name": "team", "value": "payments", "locked": true}],
  "linkedDashboards": ["dash-uid"],
  "linkedFolders": ["folder-uid"],
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/<ingestId>",
  "secretMasked": "gcs_…9f2a",
  "previousSecretExpiresAt": null,
  "hasEnrichmentToken": true,
  "enrichmentHosts": ["https://github.com"],
  "quietDuringDeploys": {"enabled": false, "windowSeconds": 900},
  "alsoPostTo": [{"orgId": 4, "orgName": "BU Payments", "linkId": 12, "state": "pending", "allowSilences": false}],
  "state": "active",
  "deletedAt": null,
  "provisioned": false,
  "created": "2026-12-12T10:00:00Z",
  "updated": "2026-12-12T10:00:00Z",
  "version": 3
}
```

Write-only fields accepted on create/update: `enrichmentToken` (string; `""` clears it). Plaintext `secret`
appears only in create and rotate responses (FR-004, FR-005).

## Routes

| Method & path | Permission | Purpose / notes |
|---------------|------------|-----------------|
| `GET /api/change-sources?state=active\|disabled\|deleted&query=` | `changesources:read` | List; `deleted` = Recently deleted |
| `POST /api/change-sources` | `changesources:write` | Create; `201` with resource + `"secret"`. `403` when the org limit is reached (FR-006) with message `Change source limit (N) reached`. `409` name taken |
| `GET /api/change-sources/{uid}` | `changesources:read` on `changesources:uid:{uid}` | Read |
| `PUT /api/change-sources/{uid}` | `changesources:write` on uid | Full update; requires `version` (409 on mismatch); `403` if provisioned |
| `POST /api/change-sources/{uid}/disable` / `/enable` | write | State change; disable enqueues window close |
| `DELETE /api/change-sources/{uid}` | write | Soft delete → Recently deleted |
| `POST /api/change-sources/{uid}/restore` | write | Within retention; `409` if name now taken |
| `POST /api/change-sources/{uid}/rotate-secret` | write | Body `{"revokePrevious": bool}`; response `{"secret": "...", "previousSecretExpiresAt": ts\|null}` |
| `POST /api/change-sources/{uid}/test` | write | Send test event (see ingest contract) |
| `GET /api/change-sources/{uid}/events?limit=50` | read | Recent events for this source (owner org) |
| `GET /api/change-sources/{uid}/setup?tool=github\|gitlab\|argocd\|generic` | read | Setup instructions as structured steps with ingest URL; never includes the secret |
| `GET /api/change-sources/postable-orgs` | signed in | Orgs where the user has `changesources:write` (picker, FR-042) |
| `GET /api/change-sources/inbound` | `changesources:read` | Inbound links into the current org |
| `POST /api/change-sources/inbound/{linkId}/accept` | `changesources:write` (current org = target) | Body `{"allowSilences": bool}` |
| `POST /api/change-sources/inbound/{linkId}/revoke` | `changesources:write` (target) | Revoke/decline; closes windows in this org |

### Validation (422 / 400)

- `name` 1–190 chars, unique in org.
- `type` ∈ github, gitlab, argocd, generic; `formats` non-empty subset.
- `defaultLabels`: see [data-model.md §1](../data-model.md#1-change-source--change_source).
- `enrichmentHosts`: `http`/`https` origins only; no path, query, userinfo; ≤ 20.
- `quietDuringDeploys.windowSeconds` 60–7200; message: "The quiet window must be between 1 minute and 2 hours." (US4-8)
- `alsoPostTo`: each `orgId` ≠ current org; for each **newly added** org, the user must have `changesources:write`
  in that org, else `403` and no change (US7-2). Removing an org deletes its link.

## Change events read API (FR-028, FR-026, FR-027)

| Method & path | Permission | Purpose |
|---------------|------------|---------|
| `GET /api/change-events?from=&to=&service=&env=&kind=&q=&includeUnlabelled=true&limit=100` | `annotations:read` (org annotations) | Timeline. `service` matches label value; with `includeUnlabelled` (default true) also returns events without `service` label. `q` = case-insensitive substring on message, author, labels, PR title. Newest first. Response `{"events": [Event…]}` |
| `GET /api/change-events/{eventUid}` | `annotations:read` | Detail (normalised payload + enrichment, from the annotation in the current org); 404 if not written to this org |
| `GET /api/change-events/{eventUid}/raw` | `changesources:read` on the source's uid **and** current org = owner org | `{"body": "<string>", "headers": {…allow-listed…}, "ingestUrl": "...", "curl": "curl -X POST '<ingestUrl>' -H 'X-GitHub-Event: deployment' -H 'X-Hub-Signature-256: <SIGNATURE>' --data-binary @- <<'EOF'\n…\nEOF"}`; 404 otherwise (US8-3). The credential header is always a placeholder (`<SIGNATURE>`, `<TOKEN>`, `t=<UNIX_TS>,v1=<SIGNATURE>`) |
| `GET /api/change-events/dashboard-coverage?dashboardUid=` | `dashboards:read` on the dashboard | `{"covered": bool}` — true if any active source in the org (or an accepted inbound source) links the dashboard or its folder ancestry (FR-022) |

`Event` JSON = normalised payload from [data-model.md §4](../data-model.md#4-change-event--change_event-and-change_event_target),
plus `annotationId` and a boolean `canViewRaw`.

## Access control

| Action | Scope | Fixed role | Basic role default |
|--------|-------|------------|--------------------|
| `changesources:read` | `changesources:uid:*` | `fixed:changesources:reader`, `fixed:changesources:writer` | Admin |
| `changesources:write` | `changesources:uid:*` | `fixed:changesources:writer` | Admin |
