# Contract: app event deliveries

**Feature**: `001-gitea-apps` | Covers FR-015 to FR-019, US5

Deliveries use the existing webhook delivery mechanism (research D8), so the headers and
signature are those of a repository webhook.

## Request

- Method `POST` to the app's webhook URL.
- Headers: the same event and delivery headers as repository webhooks, plus the signature
  headers computed with the app's webhook secret (FR-016).
- Body: the same JSON as the repository webhook for that event, plus two top-level fields:

```json
{
  "installation": { "id": 42, "account": { "id": 7, "login": "acme" } },
  "...": "repository webhook fields"
}
```

`installation.id` and `installation.account` are required on every app delivery (FR-016).

## Which events are delivered

- Events in the app's `events` list, for repositories inside each active installation's
  selection (FR-015, FR-019).
- Installation lifecycle events always, whatever the subscription (FR-018): `created`,
  `deleted`, `suspend`, `unsuspend`, and `repositories_changed`. The installation block
  carries the installation's id and account.
- A suspended installation receives nothing further (US4 scenario 1).

## Delivery history

- Recent deliveries, with status, are listed on the app's settings page (FR-017, SC-005).
- Any delivery can be redelivered from that page. Redelivery reuses the stored body and delivery
  UUID, so the receiver sees the same `X-Gitea-Delivery` and `X-GitHub-Delivery` values as
  the original (US5 scenario 3).

## Signature

- `X-Gitea-Signature` (HMAC-SHA256) and the `X-Hub-Signature-256` / `X-Hub-Signature` headers
  are computed with the app's webhook secret, as in `services/webhook/deliver.go` (US5 scenario 2).
