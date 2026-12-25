# Contract: Incoming webhooks

| Address | Used by | Authentication |
|---|---|---|
| POST `/api/git-sync/webhooks/github/` | Plane's github.com App | `X-Hub-Signature-256` with the instance App secret |
| POST `/api/git-sync/webhooks/{connection_id}/` | GHES, GitLab, personal github.com | GitHub: `X-Hub-Signature-256`. GitLab: `X-Gitlab-Token`. Both with that connection's secret |

No session, CSRF or API key; no default throttle.

## Responses

| Case | Response |
|---|---|
| Body over 5 MB | 413 |
| Unknown connection, missing or unreadable secret, bad or absent signature | 401, identical body |
| Authenticated but not a JSON object | 400 |
| Accepted, duplicate, unhandled event, feature off, or no matching installation | 202 |

The reply must be sent within 1 second. Nothing is stored before authentication.

## Routing

1. The address and secret identify the connection. For the App address, the verified payload's `installation.id` selects every connection holding it; each gets its own delivery.
2. The repository id in the payload is looked up only among links made through that connection, in that connection's workspace.
3. Each such link must pass `resolve_link_connection`.

## Events

| Meaning | GitHub | GitLab |
|---|---|---|
| Branch created or deleted, commits | `push`, `create`, `delete` | Push Hook (all-zero `before` / `after`) |
| PR changed | `pull_request`: opened, edited, reopened, ready_for_review, converted_to_draft, synchronize, closed | Merge Request Hook: open, update, reopen, close, merge |
| Marked ready | `ready_for_review` | `update` with `changes.draft` true to false |
| CI status | `check_suite`, `check_run`, `status` | Pipeline Hook |
| Rename, move, visibility | `repository` | Read on the next fetch or daily sweep |
| Access lost or changed | `installation`, `installation_repositories` | 401 or 403 on the next call |

Comment events are not subscribed to; if received they are ignored.

## Processing

1. Claim the delivery (`pending` → `processing`).
2. Read the repository and, for relevant PR events, the PR from the provider ([R7](../research.md#r7-payloads-are-hints-the-provider-api-is-the-source-of-truth)).
3. Under a lock, store the PR, branch or commits and rewrite their references.
4. Apply state rules for each project linked through this connection.
5. Record an outcome per project, and request a comment refresh.

Every step can be repeated without a second effect. Provider errors are retried with backoff at most 5 times, then the delivery is `failed` and can be replayed.
