# Contract: Push webhook

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md) (R5, R6, R7)

One endpoint receives push notifications from every provider.

## Request

```text
POST /api/gitSync.webhooks/:webhookId
Content-Type: application/json
```

- `webhookId` identifies the link. It is random, shown to collection managers as part of the webhook URL, and stops working when the link is removed.
- The body is the provider's push payload, at most 5 MB.
- No Outline authentication. The request is authenticated by proof of the link's webhook secret.

## Verification

The method is fixed by the provider stored on the link. Request headers cannot change which method is used, and no provider has an unauthenticated mode (FR-012).

| Link provider | Required header | Value |
|---|---|---|
| `github` | `X-Hub-Signature-256` | `sha256=<hex HMAC-SHA256 of the raw body, keyed with the secret>` |
| `gitlab` | `X-Gitlab-Token` | the secret |
| `gitea` | `X-Gitea-Signature` | `<hex HMAC-SHA256 of the raw body, keyed with the secret>` |
| `other` | `X-Outline-Signature-256` | `sha256=<hex HMAC-SHA256 of the raw body, keyed with the secret>` |

Comparison is constant-time. Headers belonging to another provider are ignored.

### Sending from a hook script or CI step (`other`)

Body:

```json
{
  "ref": "refs/heads/main",
  "before": "<commit id before the push, or 40 zeros>",
  "after": "<commit id after the push>"
}
```

An optional `commits` array of `{ "added": [], "modified": [], "removed": [] }` path lists may be included. When absent, Outline compares `before` and `after` in the repository.

The signature is the HMAC-SHA256 of the exact bytes sent, hex encoded, for example computed with `openssl dgst -sha256 -hmac "$SECRET"`.

## Fields read from provider payloads

Only these are used. File content, author details and everything else in the body are ignored (FR-016).

| Provider | Branch | Before | After | Path lists |
|---|---|---|---|---|
| `github` | `ref` | `before` | `after` | `commits[].added`, `.modified`, `.removed` |
| `gitlab` | `ref` | `before` | `after` | `commits[].added`, `.modified`, `.removed` |
| `gitea` | `ref` | `before` | `after` | `commits[].added`, `.modified`, `.removed` |
| `other` | `ref` | `before` | `after` | optional `commits[]` as above |

Provider event types other than a branch push (for example ping, tag push) are acknowledged and ignored.

## Responses

| Status | Body | When |
|---|---|---|
| `200` | `{ "success": true }` | Authenticated. Covers: queued, duplicate delivery, other branch, non-push event, link paused (the run is stored and waits) |
| `401` | `Invalid signature` | Unknown `webhookId`, workspace switch off, missing header, wrong signature or token. The body is identical in every case and timing does not depend on whether the link exists |
| `413` | standard | Body larger than 5 MB |
| `429` | standard | More than 60 deliveries per minute for the link, or more than 30 failed attempts per minute from one address |

An authenticated response never states what was or was not changed.

## Processing guarantees

- Nothing is queued before verification succeeds (SC-006).
- A delivery with the same `ref`, `before` and `after` as an earlier one for the link is acknowledged and queues nothing (FR-013).
- Runs for a link are applied one at a time in the order their deliveries were accepted (FR-017).
- The commit named by `after` must be reachable from the linked branch, otherwise the run fails with `commit_not_on_branch` and nothing is applied.
- Paths are normalised and must lie under the linked folder; anything else is ignored. Listed files that cannot be read at `after` are skipped and reported on the run.
- While the link is paused, authenticated deliveries are stored and applied only after a take-over (FR-036).
- While the workspace switch is off, deliveries are rejected with `401` and nothing is stored (FR-001). Pushes made during that time are picked up by the comparison from the last synced commit on the next accepted delivery or manual sync.
