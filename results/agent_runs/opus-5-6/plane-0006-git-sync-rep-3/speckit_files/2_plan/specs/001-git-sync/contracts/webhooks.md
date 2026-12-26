# Contract: Inbound webhooks

Receiver: `apps/api/plane/app/views/git_sync/webhook.py`, a plain Django view (`csrf_exempt`, `POST` only, no session or throttle).

| Address | Secret |
|---|---|
| `{WEB_URL}/api/git-sync/webhooks/<connection_id>/` | The connection's |
| `{WEB_URL}/api/git-sync/webhooks/github-app/` | The instance's GitHub App |

## Processing order

1. `Content-Length` over 25 MiB: `413`. Read the body with the same limit.
2. Find the connection and decrypt its secret. If it is missing, verify against a random value, so the response and work are the same.
3. Verify over the raw bytes with a constant-time comparison.
4. For the GitHub App, find active connections by the `installation.id` in the verified body.
5. Skip workspaces where Git Sync is off, and connections that are not `active`.
6. Insert the delivery with a masked payload; on conflict, stop. A conflict with a `failed` delivery queues it again.
7. Respond, then queue `process_git_delivery(delivery_id)` on commit.

## Responses

| Case | Response |
|---|---|
| Accepted, duplicate, or ignored event type | `202 {"status": "accepted"}` |
| Unknown connection, bad or missing signature, no secret, old timestamp, Git Sync off, inactive connection | `401 {"error": "Invalid webhook request"}`, always identical |
| Too large | `413` |

For the shared App address, a verified event with no matching connection returns `202`. Refused requests store nothing except a per-connection "last refused" time, updated at most once a minute, which helps diagnose a wrong secret.

## Verification

| Mode | Check |
|---|---|
| `github_hmac` | `X-Hub-Signature-256` = `sha256=` + HMAC-SHA256(secret, body). `X-Hub-Signature` (SHA-1) is not accepted. |
| `gitlab_signing` | `webhook-signature` contains `v1,` + base64 HMAC-SHA256(key, `{webhook-id}.{webhook-timestamp}.{body}`); timestamp within 5 minutes. Key: base64 part of `whsec_…`. |
| `gitlab_token` | `X-Gitlab-Token` equals the secret |

The mode comes from the connection, never from the request.

## Events

| Normalized event | GitHub | GitLab |
|---|---|---|
| Push, branch created or deleted | `push`, `create`, `delete` | Push Hook |
| Pull request | `pull_request`: opened, edited, reopened, synchronize, converted_to_draft, ready_for_review, closed | Merge Request Hook |
| CI status | `check_suite`, `status` | Pipeline Hook |
| Repository changed | `repository`: renamed, transferred, publicized, privatized, deleted | (hourly check) |
| Installation | `installation`, `installation_repositories` | none |

Comment events are not subscribed to, so Plane's own comments cannot cause a loop.

## Effects of an accepted event

- Only links that use the authenticated connection are affected. The repository is found by its external ID within that connection's workspace; host names in the payload are ignored.
- **Trigger actor**: PR opener for *opened*; merger for *merged*; sender for *ready*, *reopened* and *closed*; pusher for branches and commits. *Reopened* uses the *PR opened* mapping.
- **Closing keywords in commits** act when the pushed ref is the default branch.
- A PR merge and the push it causes do not move an item twice: the item is already in a final state.
- Pushes of more than the payload's commits (GitLab sends at most 20) are completed through the compare API, up to 250 commits.
