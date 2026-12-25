# Contract: Inbound webhook

`POST /api/gitsync.webhook/:linkId` — no session; authenticated by per-link secret.

| Provider | Authentication check |
|---|---|
| github | `X-Hub-Signature-256: sha256=<hmac(rawBody, secret)>`, constant-time |
| gitea | `X-Gitea-Signature: <hmac-sha256 hex(rawBody)>`, constant-time |
| gitlab | `X-Gitlab-Token` equals secret, constant-time |
| other | `Authorization: Bearer <secret>`, constant-time |

The stored provider alone chooses the mechanism. Any failure, unknown id, disabled/paused link or deleted link returns the same `401 {"ok":false}` response; nothing is fetched or changed. Rate limit per IP and per link id; body limit 1 MB enforced while reading.

Accepted payloads: provider push events (`ref`, `before`, `after`, commits with `added/modified/removed`, author name/email, pusher) and generic `{ref, before, after}` (diffed through the provider compare endpoint). Only `ref == refs/heads/<link.branch>` is processed; other refs return `202 {ok:true,ignored:true}`.

All paths are normalised and must stay inside `link.folder`; others are dropped. Success: `202` after enqueue (idempotent on `afterSha`). A `before` that cannot be found triggers a full resync run noted in the run log.
