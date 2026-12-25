# Contract: Source Management API

Base path `/api/change-sources`. All endpoints need a signed-in identity, act on the identity's current organization, and exist only when the `changeEvents` toggle is on. This is the API the UI and the Terraform provider use.

Permissions: `changesources:read` (R), `changesources:write` (W). Extra checks are listed per endpoint and are enforced in the service layer, so they apply to every caller.

## Endpoints

| Method | Path | Perm. | Purpose |
|---|---|---|---|
| `GET` | `/api/change-sources` | R | List live sources. `?state=deleted` lists Recently deleted. |
| `POST` | `/api/change-sources` | W | Create. Returns the secret once. |
| `GET` | `/api/change-sources/:uid` | R | Read one source. |
| `PUT` | `/api/change-sources/:uid` | W | Update settings. |
| `POST` | `/api/change-sources/:uid/disable` | W | Disable; open windows expire. |
| `POST` | `/api/change-sources/:uid/enable` | W | Enable. |
| `DELETE` | `/api/change-sources/:uid` | W | Move to Recently deleted; open windows expire. |
| `POST` | `/api/change-sources/:uid/restore` | W | Restore. Body `{ "name": "<optional new name>" }`. |
| `POST` | `/api/change-sources/:uid/rotate` | W | Rotate secrets. Body `{ "revokePrevious": false }`. Returns the new secret once. |
| `POST` | `/api/change-sources/:uid/argocd-url` | W | Reveal the Argo CD ingest URL. |
| `POST` | `/api/change-sources/:uid/test` | W | Send a test event. Returns `{ "eventId": "..." }`. |
| `GET` | `/api/change-sources/target-orgs` | W | Organizations the caller may add under Also post to. `?quiet=true` also requires silence permission there. |
| `GET` | `/api/change-sources/inbound` | R | Outside sources that post into the current organization. |
| `DELETE` | `/api/change-sources/inbound/:uid` | W | Remove the current organization from that source; its windows here expire. |

## Source object (read)

```json
{
  "uid": "ce1f0c2a9k3",
  "orgId": 1,
  "name": "payments-ci",
  "type": "github",
  "state": "active",
  "provisioned": false,
  "defaultLabels": { "env": "prod", "team": "payments" },
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/ce1f0c2a9k3",
  "argocd": { "enabled": false },
  "previousSecretValidUntil": null,
  "links": [{ "kind": "dashboard", "uid": "abc123" }, { "kind": "folder", "uid": "fold1" }],
  "enrichment": {
    "hosts": [{ "baseUrl": "https://gitlab.acme.internal", "provider": "gitlab", "tokenConfigured": true }]
  },
  "quietDuringDeploys": { "enabled": false, "windowSeconds": 900 },
  "alsoPostTo": [{ "orgId": 2, "name": "Retail EU" }],
  "openDeployWindows": 0,
  "deployWindowLimitHits": 0,
  "created": "2026-12-24T10:00:00Z",
  "updated": "2026-12-24T10:00:00Z"
}
```

Never present in any read: the signing secret, previous secrets, the Argo CD URL or its secret, enrichment tokens.

## Create and update (write)

```json
{
  "name": "payments-ci",
  "type": "github",
  "defaultLabels": { "env": "prod" },
  "argocd": { "enabled": false },
  "links": [{ "kind": "dashboard", "uid": "abc123" }],
  "enrichment": {
    "hosts": [{ "baseUrl": "https://gitlab.acme.internal", "provider": "gitlab", "token": "glpat-..." }]
  },
  "quietDuringDeploys": { "enabled": true, "windowSeconds": 900 },
  "alsoPostTo": [2, 7]
}
```

- `type` is create-only.
- An enrichment host sent without `token` keeps its stored token; `"token": ""` clears it.
- `alsoPostTo` is the full desired list. The server computes what was added and removed.

Create response (`201`) and rotate response (`200`) are the source object plus, once:

```json
{
  "signingSecret": "<64 hex characters>",
  "argocdIngestUrl": "https://grafana.example.com/api/change-events/ingest/ce1f0c2a9k3/argocd/<token>"
}
```

`argocdIngestUrl` is included only when Argo CD deliveries are on. Responses that carry secrets are sent with `Cache-Control: no-store`.

## Server-side rules

| Rule | Failure |
|---|---|
| Name unique among live sources of the organization | `409` |
| Live sources per organization ≤ `max_sources_per_org` | `403`, message names the limit |
| Source is provisioned | `403` on every write, including rotate and delete. Inbound removal of a provisioned source is also `403`, with a message to ask the server admin, because the file would add the organization back |
| Each added link: caller has `dashboards:write` on that dashboard, or `folders:write` on that folder | `403`, source unchanged |
| Each organization added to `alsoPostTo`: it exists, is not the owning organization, and the caller holds `changesources:write` in it | `403`, source unchanged |
| Organization added while Quiet during deploys is on (or turned on in the same request): caller also holds `alert.silences:create` in it | `403`, source unchanged |
| Quiet during deploys turned on with organizations already listed: caller holds `alert.silences:create` in each of them | `403`, source unchanged |
| `windowSeconds` between 60 and 7200 | `400` |
| Enrichment host: valid base address, at most 10, allowed by `enrichment_allowed_hosts` when that is set | `400` |
| Labels within limits | `400` |
| Restore: within retention, name free (or a new name supplied), organization under its source limit | `404`, `409`, `403` |

A request that fails any rule changes nothing. Organizations already on `alsoPostTo` are kept without re-checking the caller. Error messages for target organizations do not reveal whether an organization the caller cannot see exists.

Side effects that happen before the response is sent: disabling, deleting, turning Quiet during deploys off and removing a target organization expire the affected open deploy windows.

## Inbound source object

```json
{ "uid": "ce1f0c2a9k3", "name": "payments-ci", "ownerOrgId": 1, "ownerOrgName": "Platform", "opensDeployWindows": true }
```

No other field of the source is exposed to the receiving organization.

## Audit

Create, update, enable, disable, delete, restore, rotate, Argo CD URL reveal and every change to `alsoPostTo` (from either side) write one audit log line with the action, source UID, organization and acting user. No secret value is logged.
