# Contract: Incoming Git Webhook

`POST https://<workspace host>/api/gitSync.webhook?id=<link id>` (FR-016)

Unauthenticated (no session, no API key). The route matches the raw-body parser in `server/routes/api/index.ts` (matcher extended from `/\.webhooks$/` to `/\.webhooks?$/`), so signatures are computed over the exact bytes received.

## Processing order

| Step | Check | Failure response | Work queued |
|---|---|---|---|
| 1 | Body size ≤ `GIT_SYNC_WEBHOOK_MAX_BODY_BYTES` (2 MiB) | `413` | none |
| 2 | `id` is a UUID; per-link rate limit (60/min) | `401` / `429` | none |
| 3 | Link exists, plugin enabled, workspace `gitSync` on, collection active (not deleted, not archived) | `401 Invalid signature` (same as step 4) | none |
| 4 | Verification by the **link's configured provider** (table below) | `401 Invalid signature` / `401 Missing signature header` | none |
| 5 | Event is a push | `202` | none |
| 6 | `ref === "refs/heads/" + link.branch` | `202` | none |
| 7 | `after` (and `before`) are hex SHAs of length 40 or 64; `after` is not all zeros (branch deletion ignored) | `202` | none |
| 8 | Schedule `GitSyncInboundTask { linkId, after, before, trigger: "webhook" }`, Bull `jobId = gitSync:inbound:<linkId>:<after>` | — | one task |

Response on success: `202` with empty body. Paused links still pass steps 1–8; the task records the run as `skipped (paused)` and keeps the cursor, so take over catches up.

## Verification by provider (FR-017)

Request headers never choose the check. A header for a different provider is ignored.

| Link provider | Required header | Check |
|---|---|---|
| `github` | `X-Hub-Signature-256: sha256=<hex>` | `safeEqual(hex, HMAC_SHA256(secret, rawBody))` |
| `gitea` | `X-Gitea-Signature: <hex>` | `safeEqual(hex, HMAC_SHA256(secret, rawBody))` |
| `gitlab` | `X-Gitlab-Token: <secret>` | `safeEqual(value, secret)` |
| `other` | `Authorization: Bearer <secret>` | `safeEqual(value, secret)` |

## Push detection and payload fields read

| Provider | Push event header | Fields read |
|---|---|---|
| `github` | `X-GitHub-Event: push` | `ref`, `before`, `after`, `head_commit.author.name/email` (display only) |
| `gitea` | `X-Gitea-Event: push` | `ref`, `before`, `after` |
| `gitlab` | `X-Gitlab-Event: Push Hook` | `ref`, `before`, `after` (`checkout_sha` ignored) |
| `other` | none required | `ref`, `before`, `after` |

`commits[]`, `added`, `modified`, `removed` and any other field are ignored. What changed is always computed from the provider (research R6).

## Run-time verification (FR-019)

Before any write, the inbound task confirms through the provider API, using the stored token:

1. `after` is reachable from the current head of `link.branch` (compare `after...head` is `identical` or `behind`).
2. For `other` links, `before` is an ancestor of `after` unless `before` is all zeros.
3. If any check fails, the run is `failed` with `code: "commit_not_on_branch"`; nothing is applied and the cursor does not move.

## Example (generic server)

```http
POST /api/gitSync.webhook?id=6f1c4c3e-1d1f-4c9a-9a51-0d2b8b4c2b1a HTTP/1.1
Host: wiki.example.com
Content-Type: application/json
Authorization: Bearer 4b7d…e91c

{"ref":"refs/heads/main","before":"9fceb02d0ae598e95dc970b74767f19372d61af8","after":"e8c3d2b9b6f4a1c0d5e7f8a9b0c1d2e3f4a5b6c7"}
```

→ `202 Accepted`
