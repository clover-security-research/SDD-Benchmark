# Webhook Contract: Gitea Apps

## Request headers

Each delivery is a JSON POST with the following headers:

| Header | Value |
|---|---|
| `Content-Type` | `application/json` |
| `X-Gitea-Delivery` | Unique delivery UUID. |
| `X-Gitea-Event` | Event name. |
| `X-Gitea-Event-Type` | Event action/type where applicable. |
| `X-Hub-Signature-256` | `sha256=` followed by the lowercase hexadecimal HMAC-SHA256 digest of the exact request body. |

The HMAC key is the app's webhook secret. Rotate or reveal secrets only through the owner-facing one-time credential UI/API. Use the instance webhook egress policy for every attempt.

## Payload shape

Every payload includes the event's repository/account data and an `installation` object identifying the app installation involved. Lifecycle events also include the changed repository IDs and account. Ordinary repository events are emitted once for each active installation that both subscribes to the event and covers the repository. Installation lifecycle events are delivered regardless of the app's ordinary event subscriptions.

Supported ordinary event families are push, repository create/delete, pull request, pull request review, issue, issue comment, release, commit status, check run, repository, and organization member events. Event names/actions should follow the corresponding Gitea webhook event shapes where available and use stable documented payload versions.

## Delivery behavior

- Delivery work is asynchronous; repository operations do not wait for remote responses.
- Persist the event payload and per-attempt status, HTTP response code, and bounded response body for recent-delivery inspection.
- Owners can paginate recent deliveries and enqueue a redelivery. A retry creates a linked delivery history entry and a new unique delivery UUID/signature; it does not erase earlier attempts.
- Suspended or uninstalled installations receive no new deliveries. A suspended app receives no new deliveries across its installations.
- Apply bounded retention and the existing webhook egress protections to delivery history and outbound calls.
