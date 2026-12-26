# Contract: App event deliveries

One HTTP `POST` with a JSON body per installation and event, sent to the app's webhook address while its webhook is active.

## Request

| Header | Value |
|---|---|
| `Content-Type` | `application/json` |
| `X-Gitea-Event`, `X-GitHub-Event` | event name, as for repository webhooks |
| `X-Gitea-Event-Type` | detailed event type |
| `X-Gitea-Delivery`, `X-GitHub-Delivery` | delivery UUID |
| `X-Gitea-Signature` | hex HMAC-SHA256 of the body with the app's webhook secret |
| `X-Hub-Signature-256` | `sha256=<hex>` |
| `X-Gitea-Hook-Installation-Target-Type` | `integration` |
| `X-Gitea-Hook-Installation-Target-ID` | App ID |

Destination rules, timeout and TLS verification are those of repository webhooks (`[security] ALLOWED_HOST_LIST`, `[security] EGRESS_MODE`, `[webhook] DELIVER_TIMEOUT`, `SKIP_TLS_VERIFY`). A delivery is attempted once; any 2xx is success. Failed deliveries stay visible under **Recent deliveries** and can be redelivered by the app owner.

## Body

The body is the repository-webhook payload for the same event with one added member:

```json
{
  "…": "repository webhook payload",
  "installation": { "id": 7, "account": { "id": 3, "login": "halvard", "type": "Organization" } }
}
```

## Subscribable events

Delivered only when all hold: the repository is covered by the installation; neither the installation nor the app is suspended; the event is subscribed by the app **and** approved on the installation; the required permission is at least `read` in the installation's effective permissions.

| Event | Required permission | Covers |
|---|---|---|
| `push` | `contents` | pushes |
| `create`, `delete` | `contents` | branch / tag created or deleted |
| `pull_request` | `pull_requests` | opened, closed, edited, synchronized, assigned, labeled, milestoned, review requested |
| `pull_request_review` | `pull_requests` | approved, rejected, commented; review comments on pull requests |
| `issues` | `issues` | opened, closed, edited, assigned, labeled, milestoned |
| `issue_comment` | `issues` | comments on issues |
| `release` | `releases` | published, updated, deleted |
| `status` | `statuses` | commit status created |
| `repository` | `metadata` | created, deleted, renamed, transferred |
| `member` | `members` | collaborator added, removed, permission changed (new payload: `action`, `member`, `repository`, `sender`) |

## Lifecycle events (always delivered while the webhook is active)

### `installation`

```json
{
  "action": "created | deleted | suspend | unsuspend | new_permissions_accepted",
  "installation": { "…": "Installation, as in the REST API" },
  "repositories": [ { "id": 41, "name": "billing-api", "full_name": "halvard/billing-api", "private": true } ],
  "sender": { "…": "User" }
}
```

`repositories` is present for `created` with a *selected* choice. `suspend` and `deleted` are the last deliveries for that installation.

### `installation_repositories`

```json
{
  "action": "added | removed",
  "installation": { "…": "Installation" },
  "repository_selection": "all | selected",
  "repositories_added": [ ], "repositories_removed": [ ],
  "sender": { "…": "User" }
}
```

Sent when owners change the selection, and with `removed` when a selected repository is deleted or transferred away.
