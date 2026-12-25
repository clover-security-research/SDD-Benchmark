# Contract: App webhooks

Requests keep the headers, signature and body of repository webhooks. `X-Gitea-Hook-Installation-Target-Type` is `integration`, as on GitHub. The secret is the app's webhook secret.

Every body has an additional top-level object:

```json
{"installation": {"id": 42, "account": {"id": 7, "login": "halvard", "type": "Organization"}}}
```

## Repository events

| Subscription | Existing event types | Permission (read) |
|---|---|---|
| `push` | `push` | contents |
| `create`, `delete` | `create`, `delete` | contents |
| `pull_request` | `pull_request`, `_assign`, `_label`, `_milestone`, `_sync`, `_review_request` | pull_requests |
| `pull_request_review` | `pull_request_review_approved`, `_rejected`, `_comment` | pull_requests |
| `issues` | `issues`, `issue_assign`, `_label`, `_milestone` | issues |
| `issue_comment` | `issue_comment` | issues |
| `issue_comment` | `pull_request_comment` | pull_requests |
| `release` | `release` | releases |
| `status` | `status` | statuses |
| `repository` | `repository` | metadata |

`member` (`action`: `added` or `removed`; `member`, `organization`, `sender`) concerns the account's membership and needs *members: read*. It has no repository, so coverage does not apply.

## Lifecycle events

Always sent if the app has a webhook address, whatever its subscriptions.

| Event | `action` |
|---|---|
| `installation` | `created`, `deleted`, `suspend`, `unsuspend`, `new_permissions_accepted` |
| `installation_repositories` | `added`, `removed`, with `repositories_added` and `repositories_removed` |

`installation` additionally carries `permissions`, `events`, `repository_selection`, and `repositories` on `created` when selected. Instance-wide suspension sends `suspend` and `unsuspend` for each installation. Switching between all and selected repositories sends `installation_repositories` with the new `repository_selection`.

## When an event is sent

Checked when queued **and** again immediately before every send, including redelivery:

1. The app is usable and its webhook active.
2. The installation exists and is not suspended.
3. The installation approved the event and *read* on its permission.
4. The installation covers the repository now.

Exceptions:

- Lifecycle events skip items 2 to 4 and are sent even while the app is suspended instance-wide. They still need the feature on, an active webhook and an active app owner.
- For `repository` with `deleted`, item 4 is decided when queued.
- Item 4 does not apply to `member`.

A dropped event is recorded in **Recent deliveries** as not sent, with the reason. Its stored payload is not shown for repositories no longer covered.

Destination restrictions, timeouts, retention and `DISABLE_WEBHOOKS` apply as for other webhooks. There is no automatic retry, as today.
