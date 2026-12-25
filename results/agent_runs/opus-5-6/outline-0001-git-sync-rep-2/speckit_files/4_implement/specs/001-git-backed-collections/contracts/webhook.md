# Contract: Incoming Webhook

```text
POST <workspace url>/api/gitLinks.webhooks?id=<link id>
Content-Type: application/json
```

## Proof

The request must carry at least one valid proof made with **this link's** secret. Every kind is accepted for every link.

| Header | Value | Sent by |
|---|---|---|
| `X-Hub-Signature-256` | `sha256=` + hex HMAC-SHA256 of the raw body | GitHub, Gitea |
| `X-Gitea-Signature` | hex HMAC-SHA256 of the raw body | Gitea |
| `X-Gitlab-Token` | the secret | GitLab, "Secret token" field |
| `X-Outline-Signature-256` | `sha256=` + hex HMAC-SHA256 of the raw body | Generic hooks |
| `X-Outline-Token` | the secret | Generic hooks |

- An empty body is signed as zero bytes.
- Provider event headers are never used to decide whether or how to check.
- The secret is not accepted in the URL, where proxies would log it.

Generic example:

```bash
curl -X POST -H "X-Outline-Token: $SECRET" -H "Content-Type: application/json" \
  -d '{"ref":"refs/heads/main"}' "$WEBHOOK_URL"
```

## Responses

| Status | When |
|---|---|
| 202 | Proof is valid. The same whether or not a sync is queued |
| 401 | Missing or wrong proof, unknown or malformed id, or unlinked. Identical body, comparable timing |
| 413 | Body over 5 MB |
| 429 | More than 100 requests per minute from one address |

## Handling

1. Verify. Nothing is read from the body before this.
2. If the body has a `ref` naming another branch, stop.
3. Record that a sync is requested and schedule it. The payload is neither stored nor passed on.

Without a `ref`, a sync is requested. The sync reads the branch itself, so wrong, repeated or incomplete payloads cannot change the result. A paused link returns 202 and does nothing.
