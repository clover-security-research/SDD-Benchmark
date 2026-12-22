# Contract: App event deliveries

One subscription per app covers every installation. The design is in [research.md](../research.md) R9.

## Transport

- **Request**: `POST` to the app's webhook URL with `Content-Type: application/json`, through the existing webhook queue and `[webhook]` delivery settings.
- **Outbound policy**: the `[security]` egress policy and allowed hosts, the same as repository webhooks (FR-034).
- **Headers**: the same set as repository webhooks:
  - `X-Gitea-Event`, `X-GitHub-Event`, `X-Gitea-Delivery`, `X-GitHub-Delivery`
  - `X-Gitea-Signature` (hex SHA-256 HMAC)
  - `X-Hub-Signature-256: sha256=<hex>`
  - `X-Hub-Signature: sha1=<hex>`
- **Signing**: with the **app's** webhook secret.
- **Target type**: `X-Gitea-Hook-Installation-Target-Type: integration` and `X-GitHub-Hook-Installation-Target-Type: integration`. Gitea also sends `X-Gitea-Hook-Installation-Target-ID: <app id>`.

## Payload

The payload is identical to the repository webhook payload for the same event (`modules/structs/hook.go`), plus a top-level object:

```json
"installation": { "id": 7, "account": { "id": 3, "login": "halvard", "...": "User fields" } }
```

## Selection rules

- The app subscribes to the event (lifecycle events are always included).
- The event's repository is covered by an **active** installation. Account-level events (organization `member`, packages) use the installation on that account.
- The installation's effective permissions allow reading the event content (see the event table in research R9).
- Nothing is queued while the installation or the app is suspended. Queued tasks are dropped at delivery time if a suspension happened in the meantime. Events that fire during a suspension are never delivered later.

## Subscribable events

| Event (`X-Gitea-Event`) | Notes |
|---|---|
| `push` | |
| `create`, `delete` | Branches and tags |
| `pull_request` | Includes assign, label, milestone and sync actions, as repository webhooks do |
| `pull_request_review` | Approved, rejected and comment |
| `issues` | |
| `issue_comment` | Issue or PR comment, gated by the matching permission |
| `release` | |
| `status` | Commit status |
| `repository` | |
| `member` | **New.** Actions: `added`, `removed`. Covers repository collaborators and, with `members: read`, organization membership |

## Lifecycle events (always delivered, not subscribable)

| Event | `action` | Extra fields |
|---|---|---|
| `installation` | `created`, `deleted`, `suspend`, `unsuspend`, `new_permissions_accepted` | `repository_selection`, `repositories` (on `created`), `sender` |
| `installation_repositories` | `added`, `removed` | `repository_selection`, `repositories_added`, `repositories_removed`, `sender` |

`installation.deleted` is sent when the owner uninstalls and when the installation account is deleted. It is not sent when the app itself is deleted, because the app's deliveries are removed with it.

## Recent deliveries

- App settings → **Advanced** lists deliveries (newest first, paged like webhook history) with the request, response, installation ID and a **Redeliver** button.
- A redelivery creates a new attempt. Both attempts appear in the list (AS-5.3).
- The same data is available through `GET /api/v1/app/hook/deliveries`.
