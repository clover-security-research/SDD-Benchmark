# Contract: App events

## Delivery

`POST` to the app's webhook address, `Content-Type: application/json`, with the headers repository webhooks send today (`X-Gitea-Event`, `X-Gitea-Event-Type`, `X-Gitea-Delivery`, `X-Gitea-Signature`, `X-Hub-Signature-256` and their `X-GitHub-*` / `X-Gogs-*` equivalents). The existing `X-Gitea-Hook-Installation-Target-Type` header carries the new value `app`, and one header is added:

```text
X-Gitea-Hook-Installation-Target-ID: <app id>
```

The signature is the HMAC-SHA256 of the body with the app's **current** webhook secret, computed as for repository webhooks. Deliveries use the instance's webhook timeout, proxy and outgoing-request rules; a destination those rules refuse is not contacted and the delivery is recorded as `blocked`.

## When an event is delivered

All of these must hold when the event happens **and** when it is sent or redelivered:

- the feature is on, the app is not suspended and its webhook is active;
- the installation on the repository's owner is not suspended;
- the installation covers the repository;
- the event is in both the app's and the installation's events;
- the app and the installation still hold the read permission the event needs.

## Subscribable events

| Event | Needs (read) |
|---|---|
| `push`, `create`, `delete` | `contents` |
| `pull_request`, `pull_request_review` | `pull_requests` |
| `issues` | `issues` |
| `issue_comment` | `issues` for issues, `pull_requests` for pull requests |
| `release` | `releases` |
| `status` | `statuses` |
| `repository` | `metadata` |
| `member` | `organization_members` |

## Payload

The repository webhook payload for the event, unchanged, plus:

```json
"installation": {
  "id": 41,
  "account": {"id": 9, "login": "halvard", "type": "Organization"}
}
```

## Lifecycle events

Sent to every app with an active webhook, regardless of subscriptions. Not sent for an account while its installation is suspended, except `installation` / `suspend` itself.

| `X-Gitea-Event` | `action` | Extra fields |
|---|---|---|
| `installation` | `created`, `deleted`, `suspend`, `unsuspend`, `new_permissions_accepted` | `installation`, `repositories` (for `created`), `sender` |
| `installation_repositories` | `added`, `removed` | `installation`, `repository_selection`, `repositories_added`, `repositories_removed`, `sender` |

`repositories*` entries are `{id, name, full_name, private}`.

## Delivery record

`{id, uuid, event, action, installation_id, repository_id, outcome, status_code, delivered_at}` with `outcome` one of `pending`, `succeeded`, `failed`, `blocked`, `skipped`. Records never contain the webhook secret; the signature header is stored as sent.
