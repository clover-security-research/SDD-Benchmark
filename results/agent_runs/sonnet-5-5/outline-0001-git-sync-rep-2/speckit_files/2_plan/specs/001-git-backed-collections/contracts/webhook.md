# Contract: Inbound webhook

`POST /api/gitLinks.webhook/:id`. Unauthenticated, CSRF-exempt, raw body retained for signature checks, rate limited (120 per minute per link).

## Verification (selected by the stored link provider, never by request headers)

| Provider | Check |
|---|---|
| github | `X-Hub-Signature-256: sha256=<hmac>` over the raw body with the webhook secret |
| gitea | `X-Gitea-Signature: <hex hmac>` (or `X-Hub-Signature-256`) over the raw body |
| gitlab | `X-Gitlab-Token` equals the secret |
| other | `Authorization: Bearer <secret>` or `X-Webhook-Secret: <secret>` |

All comparisons are constant time. A link whose provider is github, gitlab or gitea and that receives a generic request is verified by that provider's rule and rejected if invalid.

## Responses

- Unknown id, unverified, link paused or team switch off: `401` for bad credentials, otherwise `202` with an empty body. Nothing is fetched or changed on any non-success path, and bodies never carry detail.
- Verified: `202`. The handler only extracts hints (`ref`, `before`, `after`, delivery id), checks that `ref` equals `refs/heads/<branch>`, optionally that any changed path lies under the folder (when the payload lists paths and is not truncated), and enqueues `GitInboundSyncTask`. Payload content is never applied.

## Idempotency

Delivery id is remembered in Redis for 24 h. Independently, every run reconciles to head, so duplicates and reordering are harmless.
