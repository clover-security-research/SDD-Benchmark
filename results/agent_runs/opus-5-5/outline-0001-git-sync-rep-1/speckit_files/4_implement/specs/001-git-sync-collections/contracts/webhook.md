# Contract: Inbound Git webhook

**Feature**: `001-git-sync-collections` | Rationale: [../research.md](../research.md) R6, R7

## Endpoint

`POST /api/gitLinks.webhook?id=<gitLinkId>[&token=<webhookSecret>]`

- No session authentication and no CSRF token (the request carries no cookies). The rate limit is applied per `id` (60/min) and per source IP (300/min).
- The raw body is required. The API router already sets `includeUnparsed: true`, and `ctx.request.rawBody` is used for HMAC. The body size limit is the API default.

## Authentication (FR-012, FR-013)

The scheme is chosen from headers. A header set that does not match the link's configured `provider` is rejected. `other` links accept the generic scheme and, for Forgejo and Gogs, the Gitea scheme.

| Detected by | Link providers accepted | Check |
|---|---|---|
| `X-GitHub-Event` | `github` | `X-Hub-Signature-256: sha256=<hex>` = HMAC-SHA256(secret, rawBody) |
| `X-Gitlab-Event` | `gitlab` | `X-Gitlab-Token` = secret |
| `X-Gitea-Event` / `X-Forgejo-Event` / `X-Gogs-Event` | `gitea`, `other` | `X-Gitea-Signature` / `X-Forgejo-Signature` / `X-Gogs-Signature` = HMAC-SHA256(secret, rawBody) hex |
| none of the above (generic) | all | `Authorization: Bearer <secret>`, **or** `X-Outline-Webhook-Secret: <secret>`, **or** `token=<secret>` query parameter |

All comparisons use constant time (`safeEqual`).

## Event handling

| Event | Action |
|---|---|
| GitHub `push`, GitLab `Push Hook`, Gitea `push`, generic (any body) | If a provider payload `ref` is present and is not `refs/heads/<link.branch>`, return `202` and do nothing (FR-015). Otherwise queue `GitSyncInboundTask({ gitLinkId, trigger: "webhook", receivedAt })` with `jobId gitSync:in:<id>` |
| GitHub `ping`, GitLab `System Hook` test, Gitea test deliveries | `202`, nothing queued |
| any other event | `202`, nothing queued |

The payload's commit lists, file lists, `before`, `after` and author fields are **ignored** for deciding changes (FR-016). The task reads the head and tree from the provider with the link token.

## Responses

| Situation | Status | Body |
|---|---|---|
| Authenticated and queued, or ignored | `202` | `{"ok":true}` |
| Unknown id, deleted link, plugin disabled, workspace toggle off, missing or invalid signature, provider mismatch | `404` | `{"ok":false}` (identical in every case, FR-014) |
| Rate limited | `429` | standard rate-limit body |
| Link paused | `202` | `{"ok":true}`. A run with status `paused` is recorded, and nothing is applied (acceptance scenario 6.1). Catch-up happens on take-over |

The response never echoes request content. Rejections are logged at `info` with `{ linkIdPresent, provider, reason }`, without the body, headers or secret (acceptance scenario 2.5).

## Example generic hook

```bash
curl -fsS -X POST \
  -H "Authorization: Bearer $OUTLINE_GIT_WEBHOOK_SECRET" \
  "https://outline.example.com/api/gitLinks.webhook?id=$LINK_ID"
```
