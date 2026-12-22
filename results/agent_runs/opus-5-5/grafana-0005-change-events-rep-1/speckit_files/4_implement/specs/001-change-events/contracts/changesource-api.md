# Contract: ChangeSource management API

**Feature**: `001-change-events` | Related: [data-model.md](../data-model.md) §1, [research.md](../research.md) R1, R4, R13, R14

API group `changeevents.grafana.app`, version `v0alpha1`, kind `ChangeSource`, plural `changesources`, namespaced (org namespace). The group is registered only when the `grafana.changeEvents` flag is enabled. Standard App Platform semantics apply: `resourceVersion` optimistic concurrency, `application/json`, Kubernetes `Status` errors.

Base: `/apis/changeevents.grafana.app/v0alpha1/namespaces/{ns}`

## RBAC

| Verb / route | Action required (in `{ns}`'s org) |
|---|---|
| `get`, `list`, `watch` changesources | `changesources:read` |
| `create`, `update`, `patch` changesources | `changesources:write` (+ target-org check for newly added `alsoPostTo`) |
| `delete` changesources (purge) | `changesources:write`, and `spec.state == deleted` |
| `POST changesources/{name}/secret` | `changesources:write` |
| `POST changesources/{name}/test` | `changesources:write` |
| `GET changesources/{name}/held` | `changesources:read` |
| `POST changesources/{name}/replay` | `changesources:write` |
| `GET changesources/{name}/postabletargets` | `changesources:read` |
| `GET inboundsources` | `changesources:read` |
| `DELETE inboundsources/{ownerOrgId}/{sourceUID}` | `changesources:write` |
| `POST changesources/{name}/ingest/{key}` | none (see [ingest-api.md](./ingest-api.md)) |

Fixed roles (granted to `Admin`):
- `fixed:changesources:reader` = {`changesources:read`}
- `fixed:changesources:writer` = reader + {`changesources:write`}

Provisioned sources (`grafana.app/managedBy=classic-file-provisioning`) reject `update`, `patch`, `delete`, `secret` and `replay` from non-service identities with `403` and the message "source is provisioned".

## Resource shape

```json
{
  "apiVersion": "changeevents.grafana.app/v0alpha1",
  "kind": "ChangeSource",
  "metadata": { "name": "payments-ci", "namespace": "default", "uid": "6b1e…", "resourceVersion": "…" },
  "spec": {
    "title": "payments-ci",
    "type": "github",
    "state": "active",
    "ingestKey": "Qm9aW…22chars",
    "defaultLabels": { "env": "prod", "team": "payments" },
    "linkedDashboards": ["payments-overview"],
    "linkedFolders": [],
    "allowUnsignedArgoCD": false,
    "quietDuringDeploys": { "enabled": false, "windowMinutes": 15 },
    "enrichment": { "hosts": ["github.kestrel.internal"] },
    "alsoPostTo": [3, 7]
  },
  "secure": {
    "enrichmentToken": { "create": "ghp_…" }
  },
  "status": {
    "secretCreatedAt": "2026-12-13T10:00:00Z",
    "previousSecretExpiresAt": null,
    "deletedAt": null,
    "lastDeliveryAt": null,
    "lastTestEventId": null,
    "heldDeliveries": { "count": 0 }
  }
}
```

- On reads, `secure.*` comes back as references only (`{"name": "…"}`); values are never returned.
- `secure.signingSecret` and `secure.previousSigningSecret` in a user request → `400` ("signing secrets are generated; use the secret subresource").
- Field validation is in [data-model.md](../data-model.md) §1. Errors are `422 Invalid` with field causes.

Specific failures:

| Case | Response |
|---|---|
| Duplicate `title` in namespace | `409 Conflict`, reason `AlreadyExists`, message "a change source with this name already exists" |
| Over `max_sources_per_org` | `403 Forbidden`, message "change source limit (N) reached for this organization" |
| `alsoPostTo` includes an org where the requester lacks `changesources:write` | `403 Forbidden`, message "you need change source management permission in organization <id>" |
| `alsoPostTo` org does not exist | `422` |
| `quietDuringDeploys.windowMinutes` outside 1–120 | `422` |
| `type` or `ingestKey` changed on update | `422` |
| `delete` when `state != deleted` | `409`, message "move the source to Recently deleted first" |

Lifecycle operations are ordinary patches:

| Operation | Patch | Notes |
|---|---|---|
| Disable | `{"spec":{"state":"disabled"}}` | |
| Enable | `{"spec":{"state":"active"}}` | |
| Delete (to Recently deleted) | `{"spec":{"state":"deleted"}}` | Sets `status.deletedAt`; expires windows |
| Restore | `{"spec":{"state":"active"}}` from `deleted` | Retention not expired |
| Purge | `DELETE` (only when `state=deleted`) | |

List Recently deleted with `list` and the field selector `spec.state=deleted`. If field selectors are unsupported for this kind, filter on the client.

## Subresources

### `POST changesources/{name}/secret`: create or rotate the signing secret (FR-003, FR-004)

**Request**: empty body.

**Response 200**:

```json
{ "secret": "4f9c…64 hex chars", "previousValidUntil": "2026-12-14T10:00:00Z" }
```

- `previousValidUntil` is `null` on first creation.
- This is the only response that ever contains the secret. It is sent with `Cache-Control: no-store`.

### `POST changesources/{name}/test`: send test event (FR-006)

**Request**: empty body.

**Behaviour**: the server builds a sample delivery for `spec.type`:

| Source type | Sample delivery |
|---|---|
| GitHub | `deployment` |
| GitLab | `Deployment Hook` |
| Argo CD | `on-deployed` |
| Generic | `custom` |

It signs the sample with the current secret using that format's mechanism and builds an `*http.Request` for the source's ingest URL. That request is served in-process by the same ingest handler used for real deliveries: lookup, state, rate limit, detection, authentication, mapping and queue. This avoids loopback networking problems behind proxies and TLS. The request also carries an in-process-only context marker, so the event gets `data.test=true`. The marker cannot be set over HTTP.

**Response 200**: `{ "status": "accepted", "eventId": "01J…" }` or the ingest error.

The UI then polls `GET changes/{eventId}` until it exists (≤ 10 s).

### `GET changesources/{name}/held` (FR-039)

**Response**: `{ "count": 12, "oldest": "RFC3339", "newest": "RFC3339" }`

### `POST changesources/{name}/replay` (FR-039)

**Request**: `{ "action": "replay" | "discard" }`

**Response**: `{ "processed": 12 }`

- `replay` queues each held delivery with its original `receivedAt`. Only allowed when `state=active`.
- Both actions delete the held records.

### `GET changesources/{name}/postabletargets` (FR-036)

**Response**: `{ "orgs": [ { "id": 3, "name": "Business Unit 3" } ] }`

Lists only orgs where the current user has `changesources:write`, excluding the owning org. `name` may be `-` (collection form, `GET changesources/-/postabletargets`) for new sources.

## Inbound sources (FR-037)

### `GET /apis/changeevents.grafana.app/v0alpha1/namespaces/{ns}/inboundsources`

```json
{ "items": [ { "ownerOrgId": 1, "ownerOrgName": "Platform", "sourceUID": "6b1e…", "title": "platform-deploys",
               "type": "argocd", "labels": {"team": "platform"}, "state": "active" } ] }
```

### `DELETE /apis/changeevents.grafana.app/v0alpha1/namespaces/{ns}/inboundsources/{ownerOrgId}/{sourceUID}`

**Response**: `204`.

As the service identity, this removes `{ns}`'s org ID from the owning source's `alsoPostTo` and expires that org's open windows for the source. It is audited as an apiserver request by the acting user.

## Terraform

The Grafana Terraform provider (separate repository) maps this resource as `grafana_change_source`:

- **Create**: create the resource, then `POST /secret`. The secret becomes a sensitive computed attribute.
- **Rotate**: a `rotate_trigger` attribute calls `/secret` again.
- **Destroy**: patch `state=deleted`. An optional `purge_on_destroy` also issues `DELETE`.

The target-org check applies to Terraform calls because they use this API.
