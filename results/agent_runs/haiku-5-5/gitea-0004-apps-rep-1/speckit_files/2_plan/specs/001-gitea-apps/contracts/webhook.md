# Contract: Gitea Apps webhook deliveries

Deliveries use the existing webhook request path (`services/webhook/deliver.go`) and the existing retry policy (FR-032).

## Headers

| Header | Value |
|--------|-------|
| `X-Gitea-Event` | Event name, for example `push` or `installation` |
| `X-Gitea-Event-Type` | Same event name, as the existing webhooks send it |
| `X-Gitea-Signature` | Hex HMAC-SHA256 of the raw request body, keyed with the app's webhook secret (FR-029) |
| `X-Gitea-Delivery` | Delivery UUID, the same value shown in recent deliveries |
| `X-Gitea-Hook-Installation-Target-Type` | Existing header (`organization` or `user`) for the hook's owner. For app deliveries it describes the installation's account, and it is unrelated to the body's `installation` object. |

## Body

The body has the same shape as a repository webhook for the event, plus an `installation` object (FR-028):

```json
{
  "...": "repository webhook payload for the event",
  "installation": {
    "id": 4812,
    "account": { "id": 17, "login": "halvard", "type": "Organization" }
  }
}
```

For `installation` lifecycle events, the body is the lifecycle object with `action` and `installation`. It carries no repository payload.

## Events

Subscribable by the app (FR-027): `push`, `create`, `delete`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `check_run`, `repository`, `member`.

Always delivered regardless of subscription (FR-031): `installation` (`created`, `deleted`, `suspended`, `unsuspended`) and `installation_repositories` (`added`, `removed`).

Event types `installation`, `installation_repositories`, `check_run` and `member` are new in `modules/webhook/type.go` (R-05).

## Delivery rules

- One delivery per event per installation whose selection covers the event's repository (spec User Story 5 scenario 1).
- No delivery when the event is not subscribed and is not a lifecycle event (scenario 2).
- No delivery while the installation is suspended (FR-021).
- Redelivery replays the stored payload byte for byte (scenario 4).

## Recent deliveries

Owners see the list with result, response code and timestamp, and can redeliver any entry (FR-030). The list reuses the existing hook task history.
