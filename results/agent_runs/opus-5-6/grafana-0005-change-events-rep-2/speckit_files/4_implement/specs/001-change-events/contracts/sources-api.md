# Contract: Change Sources API

Base path `/api/change-sources`. Acts on the caller's current org. All routes return `404` when `changeEvents` is off. A source in another org is `404`, never `403`.

R = `changesources:read`, W = `changesources:write`.

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /` | R | List. `?deleted=true` lists Recently deleted |
| `POST /` | W | Create. Returns credentials once |
| `GET /{uid}` | R | Get |
| `PUT /{uid}` | W | Replace editable settings. Requires `version` |
| `POST /{uid}/enable`, `/disable` | W | Change state |
| `DELETE /{uid}` | W | Move to Recently deleted |
| `POST /{uid}/restore` | W | Restore. Optional `{"name": "…"}` |
| `POST /{uid}/rotate` | W | Rotate a credential. Returns it once |
| `POST /{uid}/test` | W | Send a test event through ingest |
| `GET /{uid}/deliveries` | R | Recent deliveries with state and diagnostics |
| `GET /{uid}/deliveries/{eventUid}` | R | Raw body, diagnostics and curl command |
| `GET /target-orgs` | W | Orgs where the caller may add targets |
| `GET /incoming` | R | Outside sources that post into this org |
| `PUT /incoming/{uid}/block`, `/unblock` | W | Block or unblock one |

## ChangeSource

```json
{
  "uid": "…", "name": "payments-ci", "type": "github", "state": "active",
  "formats": ["github", "argocd"],
  "defaultLabels": { "service": "payments-api", "env": "prod" },
  "links": [{ "kind": "dashboard", "uid": "abc" }, { "kind": "folder", "uid": "def" }],
  "connections": [
    { "uid": "…", "provider": "github", "scheme": "https", "host": "github.com", "port": 443,
      "allowInsecureToken": false, "tokenSet": true }
  ],
  "quiet": { "enabled": true, "windowSeconds": 900 },
  "targets": [{ "orgId": 7, "orgName": "Retail", "blocked": false }],
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/<uid>",
  "credentials": {
    "signingSecretSet": true, "signingSecretPreviousExpiresAt": null,
    "argocdKeySet": true, "argocdKeyPreviousExpiresAt": 1798200000000
  },
  "gaps": [{ "from": 1798100000000, "to": 1798103600000 }],
  "deletedAt": null, "purgeAt": null,
  "provisioned": false, "version": 4
}
```

`ingestUrl` never includes the Argo CD key. No response contains a stored credential or token.

## Envelopes

| Route | Response body |
|---|---|
| `GET /`, `GET /{uid}/deliveries`, `GET /target-orgs`, `GET /incoming` | `{"items": [...]}` |
| `GET /{uid}`, `/enable`, `/disable`, `/restore` | `ChangeSource` |
| `POST /`, `PUT /{uid}`, `/rotate` | `{"source": ChangeSource, "newCredentials": {...}}`; `newCredentials` only when one was issued |
| `DELETE /{uid}`, `/block`, `/unblock` | `{"message": "..."}` |
| `POST /{uid}/test` | The ingest response |

A delivery in the list has `eventId`, `format`, `eventType`, `receivedAt`, `state`, `test`, `enrichmentState`, `diagnostics` and `bodyAvailable`. A target org has `orgId` and `orgName`.

## Writing

`POST` and `PUT` accept `name`, `type` (create only), `formats`, `defaultLabels`, `links`, `connections`, `quiet` and `targets` (org IDs). In `connections`, `token` is write-only: omitted keeps the stored one, and `clearToken: true` removes it.

Create, and a `PUT` that enables Argo CD for the first time, add:

```json
{ "newCredentials": { "signingSecret": "gcs_…", "argocdKey": "gck_…", "argocdIngestUrl": "https://…?key=gck_…" } }
```

Responses that carry credentials set `Cache-Control: no-store`.

**Rotate** request: `{"credential": "signingSecret" | "argocdKey", "revokePrevious": false}`. With `revokePrevious: true` the old value stops working before the response is sent. Rotating again discards the older previous value.

## Errors

| Status | When |
|---|---|
| `400` | Validation, including a changed connection address without a new token, or a token on `http` without `allowInsecureToken` |
| `403` | Missing permission here, in a linked dashboard or folder, or in a target org; provisioned source; org limit reached |
| `404` | Not in this org, or feature off |
| `409` | Stale `version`, name in use (also on restore), or wrong state for the action |
| `410` | Test event for a disabled source |

A refused update saves nothing. For target orgs the error lists only the org IDs the caller submitted.

## Target org rules

Checked in the service for every interface (FR-048 to FR-050):

| Change | Permission needed |
|---|---|
| Add a target | W in the owning org and in that org |
| Turn on quiet mode, lengthen its window, change default labels | W in the owning org and in every target left after the change |
| Remove a target | W in the owning org |

`GET /incoming` returns only `uid`, `name`, `ownerOrgName`, `quietEnabled`, `quietWindowSeconds` and `blocked`.

## Delivery detail

```json
{
  "eventId": "…", "format": "github", "eventType": "deployment", "receivedAt": 1798200000000,
  "state": "done", "body": "<text>", "bodyBase64": null,
  "diagnostics": [{ "code": "provider_error", "message": "…", "providerStatus": 403, "providerText": "…" }],
  "curl": "…"
}
```

- `404` if the body has been removed or the owning org's annotation no longer exists.
- Sent as JSON with `X-Content-Type-Options: nosniff`; the UI renders it as text.
- `curl` uses `GRAFANA_CHANGE_SECRET` or `GRAFANA_CHANGE_KEY` with placeholder values. The body is embedded as base64.

## Provisioning file

`<provisioning>/change-sources/*.yaml`, reloaded with `POST /api/admin/provisioning/change-sources/reload`.

```yaml
apiVersion: 1
changeSources:
  - orgId: 1            # or orgName
    uid: payments-ci-prod
    name: payments-ci
    type: github
    formats: [github, argocd]
    defaultLabels: { service: payments-api, env: prod }
    quiet: { enabled: true, window: 15m }
    alsoPostTo: [2, 3]
    links:
      - { kind: folder, uid: payments }
    connections:
      - { provider: github, url: https://github.com, token: $GITHUB_READ_TOKEN }
    secureSettings:
      signingSecret: $PAYMENTS_CI_SECRET
      argocdKey: $__file{/etc/secrets/argocd-key}
deleteChangeSources:
  - { orgId: 1, name: old-ci }
```

- Files must supply the credentials, because generated ones could not be shown to anyone. Values under 32 characters are rejected. This is an exception to FR-004, limited to server administrators.
- `uid` is required so the ingest URL is known in advance.
- Changing a credential in the file keeps the previous one for 24 hours unless `revokePrevious: true` is set.
- Removing an entry does not delete the source; use `deleteChangeSources`, as for data sources.
