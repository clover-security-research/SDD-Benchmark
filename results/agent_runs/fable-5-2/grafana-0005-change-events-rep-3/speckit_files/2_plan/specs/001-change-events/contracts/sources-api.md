# Contract: Source Management API

Covers FR-001 to FR-008, FR-043, FR-049 to FR-060. All routes require a signed-in user or token, exist only when the `changeEvents` toggle is on, and act on the caller's **current organization**; a source of another organization is `404`.

This API is the surface the Terraform provider (delivered separately) builds on, so every setting that can be made in the UI can be made here.

## Permissions

| Action | Granted by default to | Allows |
|---|---|---|
| `changeevents.sources:read` | Org Admin; fixed role `fixed:changeevents.sources:reader` | List and read sources, ingest address, incoming sources, raw deliveries of own sources |
| `changeevents.sources:write` | Org Admin; fixed role `fixed:changeevents.sources:writer` (includes read) | Create, edit, enable, disable, rotate, delete, restore, send test event, copy as curl, delete events |

Scope: `changeevents.sources:uid:<uid>` (or `*`). Neither action allows reading a stored secret.

## Source object (read shape)

```json
{
  "uid": "cs_a1b2c3",
  "name": "payments-ci",
  "type": "github",
  "formats": ["github", "argocd"],
  "state": "active",
  "provisioned": false,
  "defaultLabels": { "env": "prod", "team": "payments" },
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/cs_a1b2c3",
  "secret": { "previousValidUntil": null },
  "argocd": { "configured": true, "previousValidUntil": null },
  "enrichment": {
    "tokenConfigured": true,
    "hosts": [
      { "host": "github.com", "provider": "github", "port": null, "allowInsecureHttp": false }
    ]
  },
  "quietDuringDeploys": { "enabled": true, "windowSeconds": 900 },
  "alsoPostTo": [{ "orgId": 7, "orgName": "Retail", "deployWindows": true }],
  "links": [{ "kind": "dashboard", "uid": "abc123" }, { "kind": "folder", "uid": "fold1" }],
  "createdBy": "u_dana", "updatedBy": "u_dana",
  "created": "2026-12-26T09:00:00Z", "updated": "2026-12-26T09:00:00Z",
  "deletedAt": null
}
```

The read shape has no field that carries the signing secret, the Argo CD address or its secret part, or the enrichment token (FR-004). The same holds for list responses, error messages and exports.

## Routes

| Method and path | Permission | Result |
|---|---|---|
| `GET /api/change-events/sources` | read | List. Query `state=active,disabled` (default) or `deleted` for Recently deleted |
| `GET /api/change-events/sources/{uid}` | read | One source |
| `POST /api/change-events/sources` | write | `201` with the source **and** `secrets` (see below) |
| `PUT /api/change-events/sources/{uid}` | write | Full update of editable settings |
| `POST /api/change-events/sources/{uid}/disable` | write | State `disabled`; pending deliveries discarded; open windows ended |
| `POST /api/change-events/sources/{uid}/enable` | write | State `active` |
| `POST /api/change-events/sources/{uid}/rotate-secret` | write | New secret, returned once |
| `DELETE /api/change-events/sources/{uid}` | write | Moves to Recently deleted; pending deliveries discarded; open windows ended |
| `POST /api/change-events/sources/{uid}/restore` | write | Back to its previous state with secret, settings and earlier events |
| `POST /api/change-events/sources/{uid}/test` | write | Sends a test event through the ingest path; returns `{ "eventId": "..." }` |
| `GET /api/change-events/target-orgs` | write | Organizations the caller may add under Also post to |
| `GET /api/change-events/incoming-sources` | read | Sources of other organizations that post into this one |
| `DELETE /api/change-events/incoming-sources/{sourceUid}` | write | Stops that source posting into this organization; its open windows here end |

### Create

Request:

```json
{
  "name": "payments-ci",
  "type": "github",
  "defaultLabels": { "env": "prod", "team": "payments" },
  "enrichment": { "token": "ghp_...", "hosts": [] },
  "quietDuringDeploys": { "enabled": false, "windowSeconds": 900 },
  "alsoPostTo": [],
  "links": []
}
```

Defaults: `formats` is the single format matching `type` (FR-011); Quiet during deploys off with a 900-second window (FR-043); `github.com` or `gitlab.com` allowed for enrichment on sources of the matching type (FR-036).

Response `201`: the source plus, once only,

```json
{
  "secrets": {
    "signingSecret": "…",
    "argocdIngestUrl": "https://grafana.example.com/api/change-events/ingest/cs_a1b2c3/argocd/…"
  }
}
```

`argocdIngestUrl` is present only when the source accepts the Argo CD format.

### Update

Editable: `name`, `formats`, `defaultLabels`, `enrichment.token` (omit to keep, `null` to remove), `enrichment.hosts`, `quietDuringDeploys`, `alsoPostTo`, `links`. `type` cannot change. Enabling the Argo CD format generates its address secret and returns `secrets.argocdIngestUrl` once in this response.

Rules checked on the server for create and update, whatever the client:

- **Also post to** (FR-051, FR-054): every organization that is being *added* must exist and the caller must hold `changeevents.sources:write` in it. Otherwise the whole request is rejected with `403` (`changeevents.target-org-forbidden`) and nothing is changed; the same answer is given for unknown organizations. Organizations already listed may be kept or removed by any manager of the source.
- **Quiet during deploys** (FR-043, FR-052): `windowSeconds` above 7200 → `400`. Turning it on requires `alert.silences:create` in the owning organization. Setting `deployWindows: true` for a target organization requires `alert.silences:create` in that organization; otherwise `403`. A caller without rights in a target may leave its flag as it is or clear it.
- **Links** (FR-007): each dashboard or folder being added must be editable by the caller, otherwise `403` for that request.
- **Enrichment hosts** (FR-036): host name or IP literal only; provider `github` or `gitlab`; at most 20. Plain HTTP and non-default ports need the explicit `allowInsecureHttp` / `port` fields. Hosts on private networks are accepted here but contacted only if the server admin lists them in `enrichment_private_hosts`.
- **Limit** (FR-006): creating or restoring beyond `max_sources_per_org` → `403` (`changeevents.source-limit-reached`).
- **Provisioned sources** (FR-060): every mutating route → `403` (`changeevents.provisioned`, "managed by provisioning").

### Rotate secret

Request: `{ "target": "signing" | "argocd", "revokePrevious": false }`.

- `revokePrevious: false` (default): the previous secret stays valid for 24 hours (FR-005).
- `revokePrevious: true`: the previous secret stops working immediately.
- A rotation while a previous secret is still valid ends that older secret; at most two are valid.

Response `200`: `{ "signingSecret": "…" }` or `{ "argocdIngestUrl": "…" }`, plus `previousValidUntil`.

### Restore

Request: `{ "name": "optional new name" }`. If the original name is now used by another source and no new name is given → `409` (`changeevents.name-taken`).

### Incoming sources

```json
[
  {
    "sourceUid": "cs_a1b2c3",
    "name": "platform-deploys",
    "owningOrg": { "id": 1, "name": "Platform" },
    "deployWindows": true
  }
]
```

No settings, labels, hosts, addresses or secrets of the foreign source are exposed (FR-053).

## Errors

Errors use Grafana's standard error body (`message`, `messageId`, `statusCode`). Messages never include secrets, secret-bearing addresses or delivery bodies.

| Status | `messageId` | When |
|---|---|---|
| `400` | `changeevents.invalid-source` | Validation failed; the message names the field |
| `403` | `changeevents.target-org-forbidden` | Also post to rule |
| `403` | `changeevents.silence-permission-required` | Quiet during deploys rule |
| `403` | `changeevents.link-forbidden` | Link rule |
| `403` | `changeevents.provisioned` | Source is managed by provisioning |
| `403` | `changeevents.source-limit-reached` | Per-organization limit |
| `404` | `changeevents.source-not-found` | Not in the current organization |
| `409` | `changeevents.name-taken` | Name in use |

## Audit

Create, update (with the names of changed settings, including Also post to, formats, hosts and Quiet during deploys), enable, disable, delete, restore and rotate are each recorded with the acting user (FR-065).
