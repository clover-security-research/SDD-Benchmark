# Contract: Management API

Under `/api/change-sources`, for signed-in users and service accounts, in the caller's current org. All routes return `404` when the toggle is off. Handlers carry swagger annotations so that `make swagger-gen` produces the frontend and Terraform client types.

`read` and `write` mean `changesources:read` and `changesources:write`.

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /api/change-sources` | read | List. `?deleted=true` lists Recently deleted |
| `POST /api/change-sources` | write | Create |
| `GET /api/change-sources/{uid}` | read | Get |
| `PUT /api/change-sources/{uid}` | write | Replace settings; `version` required |
| `PUT /api/change-sources/{uid}/enabled` | write | `{"enabled": bool}` |
| `DELETE /api/change-sources/{uid}` | write | Move to Recently deleted. `?reason=leaked` optional |
| `POST /api/change-sources/{uid}/restore` | write | `{"name": "…"}` optional |
| `POST /api/change-sources/{uid}/rotate` | write | `{"credential": "signing"\|"argocd", "revokePrevious": bool}` |
| `POST /api/change-sources/{uid}/test` | write | Send test event. Returns `{"eventId": "…"}` |
| `GET /api/change-sources/eligible-orgs` | write | Orgs the caller may add |
| `GET /api/change-sources/incoming` | read | Outside sources that post into this org |
| `DELETE /api/change-sources/incoming/{uid}` | write | Remove this org from an outside source |
| `POST /api/admin/provisioning/change-sources/reload` | `provisioning:reload` on `provisioners:change-sources` | Reload files |

## Source

```json
{
  "uid": "fe2k9x",
  "version": 3,
  "name": "payments",
  "type": "github",
  "enabled": true,
  "provisioned": false,
  "defaultLabels": { "env": "prod" },
  "linkedDashboards": ["abc"],
  "linkedFolders": [],
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/fe2k9x",
  "signingSecret": { "set": true, "previousExpiresAt": 0 },
  "argocd": { "enabled": false, "credential": { "set": false, "previousExpiresAt": 0 } },
  "enrichment": {
    "enabled": true,
    "hosts": [
      { "provider": "gitlab", "scheme": "https", "host": "gitlab.example.com", "port": 443, "tokenSet": true }
    ]
  },
  "quiet": { "enabled": false, "windowSeconds": 900 },
  "alsoPostTo": [{ "orgId": 2, "name": "Business unit", "state": "active" }],
  "deletedAt": 0
}
```

## Credentials

Plain values appear once, in the response to the request that generated them, with `Cache-Control: no-store`:

```json
{
  "source": {},
  "generated": {
    "signingSecret": "…",
    "argocdUrl": "https://grafana.example.com/api/change-events/ingest/fe2k9x/argocd/…"
  }
}
```

This applies to create, to rotate, and to an update that first turns on Argo CD deliveries. Clients cannot choose signing secrets or Argo CD credentials; only provisioning can. Host tokens are write-only: send `"token": "…"` to set, `"token": ""` to clear, or leave the field out to keep it.

## Rules enforced by the server

| Rule | Response |
|---|---|
| Source limit reached | `403`, `changeEvents.source-limit-reached` |
| Name in use, including on restore | `409`, `changeEvents.name-exists` |
| `version` out of date | `409`, `changeEvents.version-conflict` |
| Any change to a provisioned source, except turning it off, clearing that turn-off, or a receiving org removing itself | `403`, `changeEvents.provisioned` |
| Adding an org without `changesources:write` there, or without membership | `403`, `changeEvents.org-forbidden`. Nothing is saved |
| Reactivating an org that removed itself, without permission there | `403`, same error |
| Turning on quieting, or adding an org while it is on, without permission to create general silences in each affected org | `403`, `changeEvents.quiet-forbidden` |
| Turning on quieting while Grafana Alerting is disabled | `400`, `changeEvents.alerting-disabled` |
| Linking a dashboard or folder the caller cannot edit | `403`, `changeEvents.link-forbidden` |
| Changing a host's scheme, host or port and keeping its token | `400`, `changeEvents.token-required` |
| `http` host without `"allowInsecure": true` | `400`, `changeEvents.insecure-host` |

Org, quieting and link checks apply only to what the request *changes*. Unrelated edits need no permission in orgs already listed.

A forbidden org and a missing org get the same response, so the endpoint cannot be used to discover orgs.

`GET …/incoming` returns only the source's UID, name, type, owning org name, whether quieting is on, and its state. It never returns settings, hosts or credentials.

Restore returns `{"source": {}, "refusedFrom": 0, "refusedTo": 0, "rotationRecommended": true}` so that the interface can state the gap.
