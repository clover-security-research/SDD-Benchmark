# Contract: Provider webhooks (inbound)

**Feature**: 001-git-sync-integration | **Producers**: GitHub.com, GitHub Enterprise Server, GitLab.com,
self-managed GitLab | **Consumer**: `apps/api`, `plane.app` URL module `git_sync.py`

## Endpoint

`POST /api/git-sync/webhooks/{webhook_path_token}/`

- `webhook_path_token` is the per-connection random token (`GitConnection.webhook_path_token`). It is public in the
  URL, and the signature or token check is what authenticates the request (FR-036).
- No session or CSRF. The view is `csrf_exempt` and disables session auth. Only the signature check authorizes it.
- Body: raw JSON. Read the raw bytes before parsing; signatures are computed over raw bytes.
- Request size limit: 25 MB (provider maximum for webhook bodies is smaller; the cap prevents abuse).

## Responses

| Status | When | Stored? | Logged? |
|--------|------|---------|---------|
| 202 | Verified and stored (new delivery), or verified duplicate | Yes (duplicate: no new row) | Inbound log entry |
| 401 | Signature or token missing or invalid | No (FR-036) | Log entry `result=rejected`, no payload |
| 404 | Unknown path token, or workspace feature disabled | No | No |
| 400 | Verified but body not valid JSON, or event type unsupported | Stored as `ignored` for unsupported types; not stored for invalid JSON | Log entry |
| 413 | Body over the size cap | No | Log entry `result=rejected` |

Processing is asynchronous. The response never waits on provider I/O. The provider's webhook timeout is respected.

## GitHub

Headers:
- `X-GitHub-Event`: event type (for example `pull_request`, `push`, `issue_comment`, `ping`)
- `X-GitHub-Delivery`: delivery id (stored as `provider_delivery_id`)
- `X-Hub-Signature-256`: `sha256=` + HMAC-SHA256(webhook_secret, raw body), hex

Verification: recompute the HMAC over the raw body with the decrypted webhook secret and compare in constant
time. A missing header is a rejection (401).

Event types handled:

| Event | Action(s) | Effects |
|-------|-----------|---------|
| `ping` | any | 202, no processing |
| `create` (ref_type `branch`) | any | Branch DevelopmentItem; branch-name references; "branch created" mapping |
| `pull_request` | `opened`, `reopened`, `edited`, `synchronize`, `ready_for_review`, `converted_to_draft`, `closed` | PR DevelopmentItem and references; state mappings (opened, ready, merged, closed); summary comment update |
| `push` (ref = default branch) | any | Commit DevelopmentItems; closing keywords in commit messages (FR-022) |
| `workflow_run`, `check_run`, `check_suite` | any | Update `ci_status` on matching PR head SHA |

`pull_request.closed` with `merged == true` is a merge (FR-021 closing keywords apply). `merged == false` is "closed without
merge" (open question 1: no state change unless mapped).

## GitLab

Headers:
- `X-Gitlab-Token`: the plain webhook secret. Compare in constant time against the decrypted secret.
- `X-Gitlab-Event`: event label, for example `Merge Request Hook`, `Push Hook`, `Pipeline Hook`
- `X-Gitlab-Event-UUID`: delivery id when present (GitLab 15.x and later). Fallback when absent: SHA-256 of raw body,
  combined with the event label (R4).

Verification: token equality, constant time. Missing header is a rejection (401).

Event types handled:

| Event (`object_kind`) | Effects |
|-----------------------|---------|
| `merge_request` (`action`: `open`, `reopen`, `update`, `approved`, `unapproved`, `merge`, `close`, `ready`/draft transitions via `draft` field) | MR DevelopmentItem, references, mappings, summary comment |
| `push` (ref = default branch) | Commit DevelopmentItems, closing keywords (FR-022) |
| `pipeline` | Update `ci_status` on matching MR head SHA |
| `tag_push`, other | Stored as `ignored` |

GitLab merge requests use `iid` for the per-project number; `DevelopmentItem.external_id` stores `iid`.

## Processing contract (after 202)

The Celery task `process_git_delivery(delivery_id)` runs these steps. Each step is idempotent:

1. Load the delivery; if status is `processed`, `ignored`, or `stale`, return.
2. Refresh `Repository` (default branch, visibility) from payload.
3. Upsert `DevelopmentItem` keyed by `(repository, kind, external_id)`.
4. Match identifiers (R6) on branch name, title, description or commit message. Upsert `WorkItemReference`.
5. Apply automation (R7) through `AutomationTransition` idempotency and the staleness check. Actor per FR-023.
6. Schedule the summary comment update (debounced, R5, FR-041) when references or title/description changed.
7. Mark the delivery `processed`, or `failed` with `error` and `attempts` incremented. Failed deliveries are retried by
   the sweep task (Celery beat) with backoff.

## Replay

`POST /api/workspaces/{slug}/git-sync/log/{delivery_id}/replay/` (see app-api contract) sets the delivery back to
`received` and enqueues step 1. Steps 3 to 6 do not duplicate records or transitions (FR-038, SC-005).

## Security notes

- Secrets are never written to the delivery payload or the log (R12). The `X-Gitlab-Token` header is stripped from
  stored headers.
- Path tokens are not secrets for authentication; they only route. Rotating the webhook secret does not change the
  path token. Regenerating the path token requires workspace admin and invalidates the old URL.
- Unknown path tokens and disabled features both return 404, so the endpoint does not reveal whether a workspace
  has Git Sync enabled. A 401 is returned only for a known connection with a bad signature.
