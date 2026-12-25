# Contract: Git Webhook Receiver

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Research**: R4, R5

## Endpoint

```
POST /api/gitLinks.webhook/:webhookToken
Content-Type: application/json
```

`webhookToken` is the per-link random value returned to the manager when the link is created (`GitLinkManager.webhookUrl`). The route is unauthenticated; the body is read as raw bytes so that signatures cover the exact payload (`ctx.request.rawBody`).

## Provider detection

The provider is identified from the event header. The first match wins.

| Provider | Event header | Verification | Secret used |
|---|---|---|---|
| GitHub | `X-GitHub-Event` | HMAC-SHA256 hex of raw body, `X-Hub-Signature-256: sha256=<hex>` | `webhookSecret` |
| Gitea | `X-Gitea-Event` | HMAC-SHA256 hex of raw body, `X-Gitea-Signature: <hex>` | `webhookSecret` |
| GitLab | `X-Gitlab-Event` | Constant-time token equality, `X-Gitlab-Token: <token>` | `webhookSecret` |
| Generic | none | None (accepted, see below) | none |

Verification uses `validateWebhook` (`server/middlewares/validateWebhook.ts`) with `safeEqual`. GitLab uses `hmacSign: false`.

## Responses

| Condition | Status | Body | Effect |
|---|---|---|---|
| Unknown `webhookToken` | 404 | none | Nothing |
| Team setting `gitSync` off | 202 | none | Ignored (FR-002, Acceptance Scenario 2 of US9). Logged as a skipped run. |
| Provider header present, verification fails | 401 | `Invalid signature` | Nothing changes (FR-011) |
| Event is not a push | 202 | none | Ignored |
| Push ref is not `refs/heads/<link.branch>` | 202 | none | Ignored (FR-013) |
| Valid push or generic notification for the branch | 202 | none | `GitSyncRun` queued, `GitSyncRunTask` scheduled (R5) |
| Link is deleted | 404 | none | Nothing |

The handler returns once the run row is committed and the task is scheduled. It never waits for the repository (SC-001).

## Payload use

- **Signed provider push**: uses `after` (the newest commit) from the payload as the target commit hint, and `ref` to check the branch. The file list in the payload (`commits[].added/modified/removed`) is not used. The sync reads changes by comparing trees (research R5), which is the authoritative source.
- **Generic notification**: uses `before` and `after` commit identifiers only. Content, file lists and author fields are never read from the payload (FR-012, edge case "fabricated file list").
- In both cases the commit identifiers must resolve in the repository during the run. Identifiers that do not resolve, or do not belong to the link's branch history, fail the run with a redacted error. No document changes.

## Rate limiting

Generic notifications are rate limited per link with `Redis.ephemeralClient` (AGENTS rule for request-path caches and rate limits). Excess notifications are acknowledged with 202 and coalesced into the pending run, not queued again. Signed requests are not rate limited by this rule.

## Logging

Logged with the link identifier and provider (FR-037). Request headers are not logged. The signature header value is never logged.
