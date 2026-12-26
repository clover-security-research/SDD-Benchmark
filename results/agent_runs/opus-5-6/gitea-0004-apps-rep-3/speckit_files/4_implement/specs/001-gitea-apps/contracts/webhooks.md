# Contract: App Webhooks

One URL per app, `POST` with JSON. Headers are the ones repository webhooks use. `X-Gitea-Signature` is the hex HMAC-SHA256 of the body with the app's webhook secret. `X-Gitea-Hook-Installation-Target-Type` is `app`.

## Repository and account events

The payload equals the repository webhook payload plus:

```json
{"installation": {"id": 42, "account": {"id": 7, "login": "halvard"}}}
```

`account` is the standard `User` object.

| Subscription | Internal event types | Read permission needed |
|---|---|---|
| `push` | push | contents |
| `create`, `delete` (one subscription) | create, delete | contents |
| `pull_request` | pull_request, `_assign`, `_label`, `_milestone`, `_sync`, `_review_request` | pull_requests |
| `pull_request_review` | `pull_request_review_approved`, `_rejected`, `_comment` | pull_requests |
| `issues` | issues, `issue_assign`, `issue_label`, `issue_milestone` | issues |
| `issue_comment` | issue_comment on issues | issues |
| `issue_comment` | pull_request_comment | pull_requests |
| `release` | release | releases |
| `status` | status | statuses |
| `repository` | repository | metadata |
| `member` | new; `action` is `added` or `removed`, with `member` and `organization` | members |

`issue_comment` can be selected with either permission; each comment is delivered only if its own category is approved. `member` has no repository and depends only on the account.

An event is created, and checked again before sending, only if the feature and webhooks are enabled, the app and installation are not suspended and were not suspended in between, the installation approved the event and permission, and it covers the repository. Otherwise nothing is sent and the queued entry is removed.

## Lifecycle events

Always sent while the app's webhook is active, without a subscription:

| Event | Actions |
|---|---|
| `installation` | `created`, `deleted`, `suspended`, `unsuspended`, `permissions_approved` |
| `installation_repositories` | `added`, `removed`, with `repositories_added` and `repositories_removed` (`id`, `name`, `full_name`) |

Body: `action`, `installation` (as `AppInstallation` in the [REST contract](rest-api.md)), `sender`. Not sent while the app is suspended instance-wide.

## Redelivery

The app owner can resend from **Recent deliveries**. A repository event is refused when the conditions above no longer hold. There are no automatic retries.
