# Contract: Change Sources API

JSON, for signed-in users and service accounts, in the current org. Used by the UI and the Terraform provider. `404` while the toggle is off. Errors use the `errutil` shape (`message`, `messageId`, `statusCode`).

`read` means `changesources:read` and `write` means `changesources:write`, in the source's owning org.

| Method and path | Permission | Purpose |
| --- | --- | --- |
| `GET /api/change-sources?state=live\|deleted` | read | List; `live` (default) covers active and disabled |
| `POST /api/change-sources` | write | Create |
| `GET /api/change-sources/:uid` | read | Get |
| `PUT /api/change-sources/:uid` | write | Replace settings, including `enabled` |
| `DELETE /api/change-sources/:uid` | write | Move to Recently deleted |
| `POST /api/change-sources/:uid/restore` | write | Restore; optional `{ "name": "..." }` |
| `POST /api/change-sources/:uid/credentials/:kind/rotate` | write | `{ "revokePrevious": false }`; `:kind` is `signing` or `argocd` |
| `POST /api/change-sources/:uid/credentials/:kind/revoke-previous` | write | Revoke superseded credentials now |
| `POST /api/change-sources/:uid/test` | write | Send a test event through the ingest path |
| `GET /api/change-sources/:uid/deliveries/:eventUid` | read | Raw delivery, provider excerpts and curl command |
| `GET /api/change-sources/target-orgs` | write | Orgs the caller may add |
| `GET /api/change-sources/incoming` | read | Sources in other orgs that post into this org |
| `DELETE /api/change-sources/incoming/:uid` | write | Stop one for this org |

## Source

```json
{
  "uid": "payments-ci",
  "name": "payments-ci",
  "type": "github",
  "enabled": true,
  "state": "active",
  "version": 3,
  "defaultLabels": { "env": "prod", "team": "payments" },
  "linkedDashboards": ["abc123"],
  "linkedFolders": [],
  "argocdEnabled": false,
  "quiet": { "enabled": false, "windowSeconds": 900 },
  "providers": [
    { "uid": "p1", "kind": "gitlab", "url": "https://gitlab.example.com", "tokenSet": true }
  ],
  "targetOrgs": [{ "orgId": 4, "name": "Retail", "state": "active" }],
  "credentials": {
    "signing": { "set": true, "previousValidUntil": "2026-12-27T10:00:00Z" },
    "argocd": { "set": false }
  },
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/payments-ci",
  "provisioned": false,
  "deletedAt": null,
  "lastGap": null,
  "problems": []
}
```

- `problems` lists current failures that managers should see, such as Alerting being unavailable in a target org.
- `targetOrgs[].state` is `removed` when that org stopped the source.
- Secrets and tokens are never part of this object.

## Writing

**Create and update** accept `uid` (create only), `name`, `type` (create only), `enabled`, `defaultLabels`, `linkedDashboards`, `linkedFolders`, `argocdEnabled`, `quiet`, `providers`, `targetOrgIds` and, for update, `version`.

- A provider accepts `token`. Leaving it out keeps the stored token, as long as the address is unchanged; `null` removes it.
- Sending a signing secret is refused. Grafana generates it.

**One-time credentials.** These responses add a `newCredentials` object, sent with `Cache-Control: no-store`:

| Response | Field |
| --- | --- |
| Create | `signingSecret`, and `argocdIngestUrl` for type `argocd` |
| Update that enables Argo CD deliveries | `argocdIngestUrl` |
| Rotate | the rotated one |

**Restore** returns the source with `lastGap: { "from", "to" }`.

## Permission in other orgs

Checked on the server for every create and update, before anything is saved:

| Change | Required |
| --- | --- |
| Add an org to `targetOrgIds`, or re-add one that removed the source | `changesources:write` in that org, or server admin |
| Turn on quiet, or increase its window | The same, in every active target org |
| Remove an org, or any other edit | Nothing beyond `write` in the owning org |

If one org fails, the whole request fails with `403` and names only the org IDs the caller sent. Orgs that do not exist get the same answer. Service accounts cannot add other orgs.

## Status codes

| Status | When |
| --- | --- |
| `400` | Invalid field; the message names it |
| `403` | Permission missing, a target org not permitted, or the source is provisioned |
| `404` | Not found in this org |
| `409` | Stale `version`, the name or UID is in use, or a test event for a disabled source |
| `422` | Source limit reached |

A provisioned source allows only `GET`, test and removal by a receiving org.

## Raw delivery

```json
{
  "eventUid": "ce3k9x2m1a",
  "format": "github",
  "eventType": "deployment_status",
  "receivedAt": "2026-12-26T09:14:02Z",
  "repeatCount": 0,
  "body": "{ ... }",
  "bodyEncoding": "utf-8",
  "providerReplies": [{ "commit": "9f2c1ab", "status": 403, "excerpt": "..." }],
  "curl": "BODY='...'\n..."
}
```

- `404` when the delivery is older than 30 days or the caller is in another org, including receiving orgs.
- `bodyEncoding` is `base64` if the body is not valid UTF-8.
- `curl` uses `$CHANGE_SOURCE_SECRET`, or `$ARGOCD_INGEST_CREDENTIAL` for Argo CD.

## Contract tests

- A Viewer or Editor gets `403` on every route.
- A manager of A and B who is only a Viewer in C can add B; adding C, or B and C together, changes nothing.
- After org B removes a source, a `PUT` by someone without rights in B that still lists B gets `403`.
- An unrelated edit succeeds for someone without rights in the listed orgs.
- No response except the one-time responses contains a secret, checked by searching the full body.
- The curl command, run by `sh` and `bash` with bodies containing `'`, `$(...)`, backticks and newlines, sends exactly the original bytes and executes nothing.
