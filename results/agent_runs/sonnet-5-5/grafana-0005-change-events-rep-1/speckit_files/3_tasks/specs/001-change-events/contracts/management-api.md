# Contract: Source management API

Base: `/api/change-events/sources` (requires `changeEvents` toggle; org from session).

| Method & path | Action | Permission |
|---|---|---|
| `GET /` | list sources (no secrets) | `changesources:read` |
| `POST /` | create; returns ingest URL + signing secret (+ Argo token for argocd-enabled) once and in read view | `changesources:write` |
| `GET /{uid}` | read incl. signing secret, Argo token, ingest URL; enrichment token omitted (`hasEnrichmentToken`) | `changesources:read` |
| `PUT /{uid}` | edit (name, labels, formats, hosts, quiet, alsoPostTo, tokens) | `changesources:write` |
| `POST /{uid}/disable`, `/enable` | state change | write |
| `DELETE /{uid}` | soft delete | write |
| `GET /deleted` | list Recently deleted | read |
| `POST /{uid}/restore` | restore within retention | write |
| `POST /{uid}/rotate-secret` body `{ "revokePrevious": bool }` | new secret returned; previous valid 24 h unless revoked | write |
| `POST /{uid}/regenerate-argocd-token` | invalidates old token | write |
| `POST /{uid}/test-event` | pushes a sample through the real intake path (signed internally) | write |
| `GET /orgs` | orgs the caller may select for Also post to (FR-027) | write |

Errors: 400 validation (duplicate name, quota, bad window, unauthorized target org with message naming the org), 403, 404, 409 (version mismatch).

Source JSON (read):
```json
{ "uid":"…","name":"…","type":"github","enabledFormats":["github","argocd"],"state":"active",
  "defaultLabels":{"env":"prod"},"linkedDashboards":[],"linkedFolders":[],
  "allowedHosts":[{"host":"ghe.example.com","allowHttp":false}],
  "quiet":{"enabled":true,"windowSeconds":900},"alsoPostTo":[2,3],
  "ingestUrl":"https://…/api/change-events/ingest/<uid>","signingSecret":"…","argocdToken":"…",
  "hasEnrichmentToken":true,"previousSecretExpiresAt":null,"version":3 }
```

Provisioning file (`conf/provisioning/change_sources/*.yaml`): `apiVersion: 1`, `sources: [ {orgId, name, type, …same fields…, signingSecret, enrichmentToken} ]`, `deleteSources: [{orgId, name}]`.

Audit events: create, update, delete, restore, rotate (actor, source uid, org; no secret values).
