# Contract: App webhook deliveries

One delivery stream per app, to the app's webhook address, through the instance's webhook pipeline.

## Request

`POST <webhook address>`, `Content-Type: application/json`. Headers are those of a repository webhook of type `gitea`:

| Header | Value |
|---|---|
| `X-Gitea-Delivery`, `X-GitHub-Delivery` | delivery UUID |
| `X-Gitea-Event`, `X-GitHub-Event` | event name from the tables below |
| `X-Gitea-Signature` | hex HMAC-SHA256 of the body with the app's webhook secret |
| `X-Hub-Signature-256` | `sha256=` + the same value |
| `X-Gitea-Hook-Installation-Target-Type`, `X-GitHub-Hook-Installation-Target-Type` | `integration` |

Timeout, allowed hosts, proxy, TLS settings, the global webhook switch and the absence of automatic retries are the instance's webhook settings (`[webhook]`, `[security]`).

## When an event is delivered

All must hold at the time the event happens:

1. the feature is enabled, the app is not suspended and its webhook is switched on;
2. the installation on the repository's owner is not suspended;
3. the repository is covered by the installation's selection;
4. the app subscribed to the event;
5. the installation's effective permission gives at least read in the event's category ([permissions.md](permissions.md)).

Lifecycle events need only condition 1 and are sent regardless of subscriptions.

## Repository events

The body is the payload of the corresponding repository webhook with one added top-level object:

```json
{
  "…": "fields of the repository webhook payload",
  "installation": {
    "id": 77,
    "account": { "id": 3, "login": "halvard", "type": "Organization" }
  }
}
```

| Event | Payload struct (`modules/structs/hook.go`) |
|---|---|
| `push` | `PushPayload` |
| `create`, `delete` | `CreatePayload`, `DeletePayload` |
| `pull_request`, `pull_request_review` | `PullRequestPayload` (with `review` for reviews) |
| `issues` | `IssuePayload` |
| `issue_comment` | `IssueCommentPayload` |
| `release` | `ReleasePayload` |
| `status` | `CommitStatusPayload` |
| `repository` | `RepositoryPayload` |
| `member` | new `MemberPayload`: `action` (`added`, `removed`, `edited`), `member`, `repository`, `sender`, and `changes.permission.from` for `edited` |

## Lifecycle events

### `installation`

```json
{
  "action": "created",
  "installation": { "…": "Installation as in rest-api.md" },
  "repositories": [ { "id": 431, "name": "billing-api", "full_name": "halvard/billing-api", "private": true } ],
  "sender": { "…": "User" }
}
```

| `action` | Sent when |
|---|---|
| `created` | an owner installs the app |
| `deleted` | an owner uninstalls it, or the account is deleted; this is the last delivery for the installation |
| `suspend`, `unsuspend` | an owner suspends or unsuspends the installation |
| `new_permissions_accepted` | an owner accepts a permission request |

`repositories` is present for `created` with a *Selected repositories* installation.

### `installation_repositories`

```json
{
  "action": "added",
  "installation": { "…": "Installation" },
  "repository_selection": "selected",
  "repositories_added": [ { "…": "as above" } ],
  "repositories_removed": [],
  "sender": { "…": "User" }
}
```

Sent when owners change the selection (including switching between *All* and *Selected*), and with `removed` when a selected repository is deleted or transferred away.

## Delivery history and redelivery

- App owners see the recent deliveries of their app with event, installation, time, outcome and the recorded request and response, as for repository webhooks. Retention follows the instance's hook task cleanup.
- When the webhook is switched off the page says so; when the address is refused by the outgoing-request rules, each attempt shows that as its outcome.
- **Redeliver** sends the stored payload again only if the installation named in it is still active and still covers the repository named in it. Lifecycle deliveries can be redelivered while the installation exists. Otherwise the action is refused with a message.
