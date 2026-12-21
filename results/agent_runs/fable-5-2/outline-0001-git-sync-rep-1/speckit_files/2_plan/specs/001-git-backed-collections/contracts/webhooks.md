# Contract: Push notification endpoint

```text
POST /api/gitSync.webhooks/{linkId}
Content-Type: application/json
```

One address for every provider (FR-012). `{linkId}` is the Git link's UUID. No session, API key or CSRF token is involved. The body is limited to 5 MB and the raw bytes are kept for signature checks.

## Proof required, by the link's configured provider

The provider is read from the link, never inferred from the request (FR-013).

| Link provider | Required headers | Check |
|---------------|------------------|-------|
| `github` | `X-GitHub-Event`, `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256 of the raw body with the webhook secret. |
| `gitea` | `X-Gitea-Event`, `X-Gitea-Signature: <hex>` | HMAC-SHA256 of the raw body with the webhook secret. |
| `gitlab` | `X-Gitlab-Event`, `X-Gitlab-Token: <secret>` | Equality with the webhook secret. |
| `other` | `Authorization: Bearer <secret>` | Equality with the webhook secret. |

All comparisons are constant-time. Headers belonging to a different provider are ignored; they never substitute for the configured provider's proof.

## Body

Only these fields are read, and only to decide whether to queue a run. Nothing in the body is applied to documents.

| Provider | Push event | Branch |
|----------|-----------|--------|
| `github` | `X-GitHub-Event: push` | `ref` = `refs/heads/<branch>` |
| `gitea` | `X-Gitea-Event: push` | `ref` |
| `gitlab` | `X-Gitlab-Event: Push Hook` | `ref` |
| `other` | any | `ref` (optional; when absent the run is queued and the repository decides) |

A minimal generic post-receive hook therefore sends:

```text
POST {webhookUrl}
Authorization: Bearer {webhookSecret}
Content-Type: application/json

{"ref": "refs/heads/main"}
```

## Replies

| Situation | Status | Body |
|-----------|--------|------|
| Verified push for the linked branch | 202 | `{ "ok": true }` |
| Verified, but another branch, a non-push event (for example a ping), or the link is paused | 202 | `{ "ok": true }` (nothing queued, or recorded as skipped when paused) |
| Unknown or malformed link ID; missing or wrong proof; proof in another provider's format; Git sync off for the workspace or installation | 401 | One fixed body, identical in every case |
| Rate limit exceeded | 429 | Standard rate-limit reply |
| Body over the size limit or not parseable | 413 or 400 | Standard reply from the body parser, produced before any link is looked up |

The 401 reply, its headers and its timing profile do not depend on whether the link exists (FR-014): when no link is found the handler still computes an HMAC against a fixed dummy key.

## Guarantees

- Verification completes before anything is written or queued.
- A verified push is acknowledged without waiting for sync; work happens in `GitSyncInboundTask`.
- Runs for one link are applied one at a time in arrival order.
- Re-delivering a notification has no further effect: the run finds the branch head already synced.
- Rate limiting is applied per source address and per link ID before the link is loaded.
- Request headers and bodies from this endpoint are not logged; log lines carry only the link ID, provider and outcome.
