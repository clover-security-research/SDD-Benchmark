# Contract: `gitSync.webhook` (inbound push notifications)

`POST /api/gitSync.webhook?id=<gitLinkId>` on the workspace host. The request
is not authenticated as a user. Verification uses the raw request body.

## Provider detection

Headers are checked in this order. Gitea also sends GitHub- and Gogs-style
headers.

| Order | Header present | Detected provider |
|---|---|---|
| 1 | `X-Gitea-Event` | `gitea` |
| 2 | `X-Gitlab-Event` | `gitlab` |
| 3 | `X-GitHub-Event` | `github` |
| 4 | none of the above | `generic` |

The detected provider **must equal** `link.provider`. Otherwise the request is
rejected as an invalid signature (FR-012). For example, a GitHub-provider link
receiving a request with no event header is rejected.

## Authentication per provider

| Provider | Credential | Check |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | `HMAC-SHA256(webhookSecret, rawBody)` compared with `safeEqual` |
| Gitea | `X-Gitea-Signature: <hex>` | `HMAC-SHA256(webhookSecret, rawBody)` compared with `safeEqual` |
| GitLab | `X-Gitlab-Token: <secret>` | `safeEqual(webhookSecret, header)` |
| Other Git server | `Authorization: Bearer <secret>` | `safeEqual(webhookSecret, token)`. The secret is never accepted in the query string. |

## Processing order and responses

| Step | Condition | Response | Work queued |
|---|---|---|---|
| 1 | Per-link rate limit exceeded (60/min per `id`) | `429` | no |
| 2 | Unknown `id`, link deleted, collection deleted or archived, provider mismatch, missing or invalid credential | `401` `"Invalid signature"` (identical body in all cases) | no |
| 3 | Event is `ping` (GitHub `X-GitHub-Event: ping`) or a GitLab or Gitea test event that is not a push | `200` `{ "ok": true }` | no |
| 4 | Not a push event | `202` `{ "ignored": "event" }` | no |
| 5 | Hosted provider and `ref !== "refs/heads/<branch>"` (FR-014) | `202` `{ "ignored": "branch" }` | no |
| 6 | Workspace Git sync off, plugin off, link `paused` | `202` `{ "ignored": "inactive" }` | no |
| 7 | Otherwise | `202` `{ "queued": true }` | `GitSyncRun` (`trigger: webhook`) + `GitSyncRunTask` |

Payload fields read (as **hints only**, FR-015):

- GitHub and Gitea: `ref`, `after` (stored as `headCommitHint`).
- GitLab: `ref`, `checkout_sha` (stored as `headCommitHint`).
- Generic: the body is ignored.

`commits[].added/modified/removed` and file contents in the payload are
**never** read. The run always asks the provider for the current branch head
with the link's token, and diffs `lastSyncedCommit...head` through the
provider (see [research.md R8](../research.md)).

## Example: Other Git server post-receive hook

```sh
#!/bin/sh
# hooks/post-receive on the Git server
curl -fsS -X POST \
  -H "Authorization: Bearer $OUTLINE_GIT_SECRET" \
  "https://outline.example.com/api/gitSync.webhook?id=$OUTLINE_GIT_LINK_ID"
```

## Logging

Each request logs `{ gitLinkId, provider, outcome }` at `info`. Header values,
signatures and bodies are never logged.
