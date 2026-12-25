# Contract: Git Webhook Receiver

**Feature**: `001-git-collection-sync` | **Research**: [R4, R5](../research.md)

Public endpoint, one per link. It accepts requests from GitHub, GitLab, Gitea and any generic post-receive hook or CI step (FR-012, FR-014).

## Endpoint

`POST /api/collectionGitLinks.webhook/:linkId`

- `:linkId` is the link UUID. It is not a secret: the sync panel shows the address to readers (FR-010). Authenticity comes from the provider signature or from repository verification, never from the URL.
- The route reads the raw request body before JSON parsing, because HMAC signatures are computed over raw bytes (R5).
- The route is rate limited with the `rateLimiter` middleware, keyed on the link and the client IP (Assumptions, Generic requests).

## Provider detection

| Header present | Provider | Verification |
|----------------|----------|--------------|
| `X-GitHub-Event` | GitHub | `X-Hub-Signature-256` = `sha256=` + HMAC-SHA256(secret, raw body), constant-time compare |
| `X-Gitlab-Event` | GitLab | `X-Gitlab-Token` constant-time equal to the stored secret |
| `X-Gitea-Event` or `X-Gogs-Event` | Gitea | `X-Gitea-Signature` (or `X-Gogs-Signature`) = HMAC-SHA256 hex of raw body, constant-time compare |
| none | Generic | None. Each claimed commit is verified with the repository (FR-014) |

A provider request whose signature or token fails verification returns `401` and changes nothing (FR-013). The response body is `{ "error": "invalid_signature" }` with no detail about the secret.

## Accepted events

Push events only. Other events return `202` with `{ "ignored": true }`.

- GitHub and Gitea: `push` events, where `ref` must equal `refs/heads/<branch>` (FR-015).
- GitLab: `Push Hook`, where `ref` must equal `refs/heads/<branch>`.
- Generic: a JSON body `{ "ref": "refs/heads/<branch>", "before": "sha", "after": "sha" }`. Generic requests that name another branch are ignored (FR-015).

Pushes to other branches return `202` with `{ "ignored": true }` and change nothing (Story 2, scenario 4).

## Request handling

1. Load the link by `linkId`. Unknown, deleted or unlinked: `404`.
2. Verify the provider signature or token (for provider requests).
3. Check the branch and folder relevance. If nothing is under the folder, respond `202` and record nothing.
4. Write a `GitSyncRun` with `status: "queued"` and the next `sequence`, with de-duplication on `deliveryId` (R4). A duplicate returns `202` with `{ "duplicate": true }`.
5. Schedule the drain task after commit with non-fatal scheduling (AGENTS.md). A scheduling failure does not fail the response, because the queued row is durable and the next drain picks it up.
6. Respond `202` with `{ "queued": true, "runId": "uuid", "sequence": 42 }`.

Step 4 happens before any change is applied, so the push is never dropped (FR-017).

## Generic request verification

For a generic request, the worker runs these checks before applying any commit:

1. `after` exists in the repository at the linked branch head or in its history (`isomorphic-git` `readCommit` plus ancestry check).
2. `before` and `after` are both reachable from the linked branch.
3. If either check fails, the run records a warning, the claim is ignored, and no change is applied (FR-014, Edge Cases).

## Responses summary

| Status | Meaning |
|--------|---------|
| `202` | Accepted, queued, duplicate or ignored |
| `401` | Provider signature or token failed verification |
| `404` | Unknown or unlinked link |
| `429` | Rate limit exceeded |

Errors never include the secret, the token, or the raw body.
