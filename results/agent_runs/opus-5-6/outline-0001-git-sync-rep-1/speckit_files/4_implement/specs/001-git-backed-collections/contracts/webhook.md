# Webhook Contract: `gitSync.webhook`

`POST https://<workspace>/api/gitSync.webhook?id=<link id>`

## Proof of the secret

| Sender | Header | Check |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256 of the raw body |
| Gitea | `X-Gitea-Signature: <hex>` | HMAC-SHA256 of the raw body |
| GitLab | `X-Gitlab-Token` | Equal to the secret |
| Generic hook | `X-Outline-Webhook-Secret` | Equal to the secret |

At least one proof must be valid, whatever the link's provider. Other headers, including ones that identify a provider, never affect the decision. Comparisons use `safeEqual`. The secret is not accepted in the URL, where it would be logged. A generic request may have an empty body.

```bash
curl -fsS -X POST -H "X-Outline-Webhook-Secret: $OUTLINE_WEBHOOK_SECRET" \
  "https://<workspace>/api/gitSync.webhook?id=<link id>"
```

## Responses

| Status | When |
|---|---|
| `200 {"success":true}` | Proof valid. Also returned, without scheduling work, when the link is paused or the feature is off |
| `401` | Missing or malformed id, unknown link, missing or invalid proof. The body is always the same, and an unknown link is checked against a random secret so that timing does not differ |
| `413` | Body over 5 MB |
| `429` | Over 100 requests per minute from one address |

## Effect

A valid request sets `requestedAt` and schedules `GitSyncTask`. The body is used only to verify the signature. Pushes to other branches start a run that finds nothing to do. Waiting notifications merge into one run.
