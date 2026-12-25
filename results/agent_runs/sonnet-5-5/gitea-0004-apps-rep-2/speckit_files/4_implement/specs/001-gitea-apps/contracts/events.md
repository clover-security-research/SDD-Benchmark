# Contract: Event deliveries

## Request

`POST <app webhook_url>` with the existing webhook headers (`X-Gitea-Delivery`, `X-Gitea-Event`, `X-Gitea-Event-Type`) plus `X-Gitea-Signature` = hex HMAC-SHA256 of the body with the app's webhook secret. Body = the repository webhook payload for the event plus:

```json
"installation": {"id": 42, "account": {"id": 7, "login": "acme", "type": "Organization"}}
```

Sent through the webhook egress policy and retry settings; a forbidden host records a failed delivery.

## Delivery rule (FR-025)

Deliver only if: installation active, app not suspended, repository covered (all, or in `app_installation_repo`), event approved and requested, and the app has read on the event's category.

| Event | Category needed |
|-------|-----------------|
| push, create, delete | contents |
| pull_request, pull_request_review | pull_requests |
| issues, issue_comment | issues |
| release | releases |
| status | commit_statuses |
| repository | metadata |
| member | members |

## Lifecycle events (always delivered while the webhook is active)

`installation` with action `created`, `deleted`, `suspend`, `unsuspend`; `installation_repositories` with action `added` or `removed`. `deleted` is delivered on uninstall; on suspension only the `suspend` notice is delivered.

## Recent deliveries

Owner-only list per app with event, installation, status, time; redeliver creates a new recorded delivery.
