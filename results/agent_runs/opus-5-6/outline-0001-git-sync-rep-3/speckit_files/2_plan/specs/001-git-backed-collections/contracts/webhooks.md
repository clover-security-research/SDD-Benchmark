# Contract: Incoming Webhooks

`POST /api/gitLinks.webhooks?id=<linkId>`

No session. The link's configured provider decides which header is checked. Other providers' headers are ignored.

| Provider | Credential | Push event |
|---|---|---|
| `github` | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256 of raw body>` | `X-GitHub-Event: push` |
| `gitlab` | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event: Push Hook` |
| `gitea` | `X-Gitea-Signature: <hex HMAC-SHA256 of raw body>` | `X-Gitea-Event: push` |
| `other` | `X-Outline-Webhook-Secret: <secret>` | Any |

Compare in constant time. The body may be JSON or, for GitHub, `application/x-www-form-urlencoded` with a `payload` field. The signature covers the raw body in both cases.

## Responses

| Case | Response |
|---|---|
| Missing or wrong credential, unknown link, missing or malformed `id` | `401`, identical body and headers |
| Body over 25 MB | `413` |
| Too many requests | `429` with `Retry-After` |
| Authenticated: push to the linked branch | `202`; sync requested |
| Authenticated: other branch or event, paused link, feature off | `202`; no sync |

Only `ref` and the event type are read, and only after authentication. For `other`, `ref` is optional; without it the request counts as a push to the linked branch. Commits, files and authors in the body are ignored.

While paused or turned off, a push is still noted in `syncRequestedAt` without contacting the repository, so it is caught up later.

## Command shown for *Other Git server*

```bash
curl --fail --silent --show-error -X POST \
  -H "X-Outline-Webhook-Secret: <secret>" \
  -H "Content-Type: application/json" \
  --data '{"ref":"refs/heads/<branch>"}' \
  "<webhook URL>"
```
