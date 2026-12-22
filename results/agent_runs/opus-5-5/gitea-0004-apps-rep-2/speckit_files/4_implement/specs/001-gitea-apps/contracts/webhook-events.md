# Contract: App event delivery

One webhook per app. Deliveries reuse the existing webhook queue, retry policy, timeout, proxy and `[webhook]`/`[security]` egress rules.

## Request

```http
POST <app webhook URL>
Content-Type: application/json
X-Gitea-Delivery: <uuid>            X-GitHub-Delivery: <uuid>
X-Gitea-Event: <event>              X-GitHub-Event: <event>
X-Gitea-Event-Type: <event type>    X-GitHub-Event-Type: <event type>
X-Gitea-Signature: <hex hmac-sha256> X-Hub-Signature-256: sha256=<hex hmac-sha256>
X-Hub-Signature: sha1=<hex hmac-sha1>
X-Gitea-Hook-Installation-Target-Type: integration
X-GitHub-Hook-Installation-Target-Type: integration
X-GitHub-Hook-Installation-Target-ID: <app id>
```

Signatures use the app's webhook secret over the raw body; no signature headers carry values when the secret is empty.

## Body

Exactly the payload a repository webhook would receive for the same event, plus:

```json
"installation": { "id": 11, "account": { /* User or Organization, API User struct */ } }
```

## Subscribable events

| Event name (subscription) | Hook event types delivered | Requires read on |
|---|---|---|
| `push` | `push` | contents |
| `create` / `delete` | `create` / `delete` | contents |
| `pull_request` | `pull_request`, `pull_request_assign`, `pull_request_label`, `pull_request_milestone`, `pull_request_sync`, `pull_request_review_request` | pull_requests |
| `pull_request_review` | `pull_request_review_approved`, `pull_request_review_rejected`, `pull_request_review_comment`, `pull_request_comment` | pull_requests |
| `issues` | `issues`, `issue_assign`, `issue_label`, `issue_milestone` | issues |
| `issue_comment` | `issue_comment` | issues |
| `release` | `release` | releases |
| `status` | `status` | commit_statuses |
| `repository` | `repository` | metadata |
| `member` | organization member changes | organization_members |

Not offered in 1.29: check runs, wiki, package, fork, actions workflow events.

## Delivery rule

An event on repository *R* owned by account *A* is delivered to app *P* iff: `[apps] ENABLED`; *P* not suspended; *P*'s webhook active; *P* has an installation *I* on *A*; *I* not suspended; *R* covered by *I* (`all` or selected); the event is in `P.events ∩ I.events`; the required category is ≥ read in `min(P.permissions, I.permissions)`. At delivery time the installation is re-checked; tasks for inactive installations are dropped (recorded as not delivered).

## Lifecycle events (always delivered, no subscription needed)

| `X-Gitea-Event` | `action` | When |
|---|---|---|
| `installation` | `created` | owner installs |
| `installation` | `deleted` | owner uninstalls, account deleted |
| `installation` | `suspend` | owner suspends (delivered despite suspension) |
| `installation` | `unsuspend` | owner unsuspends |
| `installation` | `new_permissions_accepted` | owner accepts updated permissions/events |
| `installation_repositories` | `added` / `removed` | selection changed, or selection switched between all/selected |

Body:

```json
{ "action": "created",
  "installation": { /* full Installation struct from rest-api.md */ },
  "repositories": [ { "id": 42, "name": "billing-api", "full_name": "halvard/billing-api", "private": true } ],
  "repositories_added": [], "repositories_removed": [],
  "repository_selection": "selected",
  "sender": { /* User */ } }
```

`repositories` is present on `installation` events (selected repositories only); `repositories_added`/`repositories_removed` on `installation_repositories`.

## Deliveries UI

App settings → Advanced → Recent deliveries lists `hook_task` rows of the app hook (newest first, filterable by installation), with request headers/body, response status/headers/body and a Redeliver button (existing replay).
