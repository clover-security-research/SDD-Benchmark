# Contract: App webhook events

Delivered to the app's webhook URL when active, one `POST` per active, unsuspended installation covering the repository for a subscribed event. Headers are the existing Gitea webhook headers, with `X-Gitea-Signature` = hex HMAC-SHA256 of the body with the app webhook secret.

Subscribable: `push`, `create`, `delete`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `repository`, `member`.

Body: the standard payload for the event plus
```json
"installation": {"id": 123, "account": {"id": 1, "login": "halvard"}}
```

Lifecycle events (always delivered while the webhook is active, even if not subscribed): `installation` with action `created`, `deleted`, `suspended`, `unsuspended`, and `installation_repositories` with action `added` or `removed`. While suspended, only the `suspended` event itself is delivered. Retry and delivery history use the existing delivery behavior, visible under the app's Recent deliveries with redelivery.
