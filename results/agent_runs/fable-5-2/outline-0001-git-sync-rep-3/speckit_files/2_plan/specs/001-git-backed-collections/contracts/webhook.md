# Contract: Inbound push webhook

```text
POST /api/gitSync.webhooks?linkId={link id}
Content-Type: application/json
```

One route serves every provider. `linkId` identifies the link (FR-014). No session, API key or CSRF token is involved.

## Authentication

The link's configured provider decides which proof is accepted. Headers that belong to another provider are not considered.

| Link provider | Must be present | Proof |
|---|---|---|
| `github` | `X-GitHub-Event`, `X-Hub-Signature-256: sha256={hex}` | HMAC-SHA256 of the raw request body, keyed with the link's webhook secret |
| `gitea` | `X-Gitea-Event`, `X-Gitea-Signature: {hex}` | HMAC-SHA256 of the raw request body |
| `gitlab` | `X-Gitlab-Event`, `X-Gitlab-Token: {secret}` | Equal to the webhook secret |
| `other` | `X-Outline-Token: {secret}` or `Authorization: Bearer {secret}` | Equal to the webhook secret |

Comparisons are constant-time. The secret is never accepted in the query string.

Example for a generic hook, shown to the manager after saving:

```bash
curl -X POST "https://{workspace}/api/gitSync.webhooks?linkId={link id}" \
  -H "X-Outline-Token: {webhook secret}" \
  -H "Content-Type: application/json" \
  -d '{"ref":"refs/heads/main","after":"'"$(git rev-parse HEAD)"'"}'
```

## Body

Only these fields are read, after authentication:

| Field | Notes |
|---|---|
| `ref` | `refs/heads/{branch}`. Optional for `other`; when absent the link's branch is assumed. |
| `after` (GitHub, Gitea, generic) or `checkout_sha` (GitLab) | The resulting commit. Optional for `other`. |

File lists, commit lists and author details in the body are ignored; they are read from the repository ([research.md](../research.md) R3).

## Responses

| Situation | Status | Body |
|---|---|---|
| Authenticated, push to the linked branch | `202` | `{ "success": true }` and a pending sync run |
| Authenticated, other branch, non-push event (for example `ping`), or link not operational | `200` | `{ "success": true }`, nothing queued |
| Link unknown, proof missing, proof wrong, provider header missing or for another provider | `401` | The same fixed body in every case |
| Body larger than 1 MB | `413` | |
| Too many requests | `429` | |

The `401` case does the same amount of work whether or not the link exists.

## Guarantees

- Nothing is queued, logged with its body, or written before authentication succeeds (FR-015).
- Delivering the same push again, or an older one, changes nothing (FR-020).
- A commit that Outline pushed produces no revision and no commit when its notification arrives (FR-034).
- Runs for one link are processed one at a time in the order their notifications were accepted (FR-020).
