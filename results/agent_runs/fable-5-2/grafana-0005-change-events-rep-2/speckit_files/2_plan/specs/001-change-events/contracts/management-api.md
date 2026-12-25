# Contract: Change Source Management API

Used by the UI, by automation and by the Terraform provider. Requires a signed-in identity. Every
route is scoped to the caller's current organization: a source is addressed by `(orgId, uid)`, and a
UID that belongs to another organization answers 404. All routes answer 404 when the `changeEvents`
toggle is off. Swagger annotations are added on the handlers and `make swagger-gen` is run.

## Permissions

| Action | Fixed role | Default grant |
|---|---|---|
| `changesources:read` | `fixed:changesources:reader` | Admin |
| `changesources:write` | `fixed:changesources:writer` (includes read) | Admin |

## Endpoints

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /api/change-sources` | read | list; `?state=active\|disabled\|deleted` |
| `POST /api/change-sources` | write | create; returns credentials once |
| `GET /api/change-sources/{uid}` | read | one source, no secrets |
| `PUT /api/change-sources/{uid}` | write | update settings (requires `version`) |
| `DELETE /api/change-sources/{uid}` | write | move to Recently deleted |
| `POST /api/change-sources/{uid}/restore` | write | restore; optional `{"name": "…"}` on name collision |
| `POST /api/change-sources/{uid}/enable` | write | |
| `POST /api/change-sources/{uid}/disable` | write | |
| `POST /api/change-sources/{uid}/rotate` | write | rotate a credential; returns it once |
| `POST /api/change-sources/{uid}/test` | write | send a test event |
| `GET /api/change-sources/target-orgs` | write | organizations the caller may add to Also post to |
| `GET /api/change-sources/inbound` | read | sources of other orgs posting into this org |
| `DELETE /api/change-sources/inbound/{uid}` | write | stop that source posting into this org |

## Source representation (read)

```json
{
  "uid": "ce8k2j1x9",
  "name": "payments-ci",
  "type": "github",
  "acceptedFormats": ["github", "argocd"],
  "defaultLabels": { "env": "prod", "team": "payments" },
  "linkedDashboards": { "dashboardUids": [], "folderUids": [] },
  "state": "active",
  "deletedAt": null,
  "ingestUrl": "https://grafana.example/api/change-events/ingest/ce8k2j1x9",
  "hasArgoCDIngestUrl": true,
  "hasEnrichmentToken": true,
  "previousSigningSecretExpires": null,
  "previousArgoCDUrlExpires": null,
  "enrichmentHosts": [
    { "url": "https://gitlab.internal.example:8443", "provider": "gitlab", "allowInsecure": false }
  ],
  "quietDuringDeploys": { "enabled": false, "windowSeconds": 900 },
  "alsoPostTo": [ { "orgId": 4, "name": "Retail" } ],
  "provenance": "",
  "version": 3,
  "created": "…", "updated": "…"
}
```

No read or list response contains a signing secret, an Argo CD ingest URL or token, or an
enrichment token, for any caller (FR-004).

## Create / update request

```json
{
  "name": "payments-ci",
  "type": "github",
  "acceptedFormats": ["github"],
  "defaultLabels": {},
  "linkedDashboards": { "dashboardUids": [], "folderUids": [] },
  "enrichmentToken": "write-only; omit to keep, empty string to clear",
  "enrichmentHosts": [],
  "quietDuringDeploys": { "enabled": false, "windowSeconds": 900 },
  "alsoPostTo": [4],
  "version": 3
}
```

Rules enforced by the server on every request, regardless of client:

- `uid`, credentials, `state`, `provenance` and owner org cannot be set by the caller.
- `alsoPostTo`: each org **added** by this request requires the caller to hold
  `changesources:write` in that org, evaluated now; otherwise 403 and nothing is saved. Stored
  targets may be kept or removed freely. Unknown org IDs answer the same 403.
- `enrichmentHosts`: absolute `https` origin (or `http` with `allowInsecure: true`), no user-info,
  path or query; `provider` is `github` or `gitlab`.
- Limits from [data-model.md](../data-model.md) (labels, window length, hosts, targets, sources per org).
- Sources with `provenance: "file"` reject every mutating call with 403 and a message that the
  source is managed by provisioning.

## Create response (201) and rotate response (200) — the only places credentials appear

```json
{
  "source": { "…": "source representation" },
  "credentials": {
    "signingSecret": "…",
    "argoCDIngestUrl": "https://grafana.example/api/change-events/ingest/ce8k2j1x9/argocd/…"
  }
}
```

`argoCDIngestUrl` is present only when `argocd` is an accepted format. When `argocd` is added to an
existing source by an update, the new URL is returned in that update's response, once.

## Rotate request

```json
{ "credential": "signingSecret | argoCDIngestUrl", "revokePrevious": false }
```

`revokePrevious: false` keeps the previous credential valid for 24 hours; `true` invalidates it
immediately.

## Inbound representation

```json
{ "uid": "ce8k2j1x9", "name": "platform-deploys", "ownerOrg": { "id": 1, "name": "Platform" } }
```

## Errors

| Status | When |
|---|---|
| 400 | validation failure, with field and reason |
| 403 | missing permission, target org not permitted, or provisioned source |
| 404 | not found in this org, or toggle off |
| 409 | name already used; version conflict; name collision on restore |
| 422 | sources-per-org limit reached (create, restore) |

## Side effects

- Disable, delete, turning Quiet during deploys off and removing a target expire the affected open
  deploy windows before the response is sent (retried in the background on failure).
- Every mutating call publishes an audit event with acting user, org, source UID, operation and
  changed field names; never credential values.
