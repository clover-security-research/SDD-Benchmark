# Contract: Git webhook

`POST /api/gitSync.webhook/:linkId` (unauthenticated, rate limited, body limited to 1 MB). The address is shown to managers after saving.

## Responses

Always `202 { "success": true }` with an identical body for: unknown or deleted link id, workspace toggle off, failed verification, ignored branch, duplicate delivery. This hides whether a link exists. Only malformed content type or oversized body return `4xx` (`413`, `415`), also independent of link existence. Rate limit exceeded returns `429`.

## Verification (chosen by the link's stored provider)

| Provider | Required header | Check |
|----------|-----------------|-------|
| github | `X-Hub-Signature-256: sha256=<hmac>` | HMAC-SHA256 of the raw body with `webhookSecret`, constant-time. |
| gitlab | `X-Gitlab-Token` | Equals `webhookSecret`, constant-time. |
| gitea | `X-Gitea-Signature` | HMAC-SHA256 hex of the raw body, constant-time. |
| other | `Authorization: Bearer <webhookSecret>` | Constant-time. |

A missing provider header on a provider link fails verification. A request with no provider header is only accepted for links with provider `other` and a valid bearer secret.

## Accepted payload fields

- GitHub / Gitea push: `ref`, `before`, `after`, `commits[].{added,modified,removed,author}`, `pusher`.
- GitLab push: `ref`, `before`, `checkout_sha`, `commits[]`, `user_email`.
- Generic: `{ "ref", "before", "after" }`.

## Processing contract

1. Ignore when `ref` is not `refs/heads/<branch>`.
2. Create a `pending` `GitSyncRun` keyed on `after` (duplicate delivery is a no-op).
3. The task verifies with the provider that `after` is on the branch, and uses provider compare results for removals when the payload is truncated or generic.
4. Pushes made from Outline's own commits are marked `ignored`.
