# Contract: Inbound Provider Webhooks

Provider → Plane. Served by `plane/git_sync/webhooks.py`, registered in `plane/app/urls/git_sync.py` without authentication (verification replaces it). Implements FR-041 to FR-044.

## Endpoints

| Path | Used by | Secret |
|------|---------|--------|
| `POST /webhooks/git-sync/github/` | GitHub.com, through the single shared GitHub App address (FR-005) | GitHub App webhook secret (instance configuration) |
| `POST /webhooks/git-sync/connections/{connection_id}/github/` | GitHub Enterprise Server, one per connection (FR-005) | Connection `webhook_secret` |
| `POST /webhooks/git-sync/connections/{connection_id}/gitlab/` | Self-managed GitLab and gitlab.com connections (FR-005) | Connection `webhook_secret` |

The per-connection address is shown to the admin with the secret at creation, or when registration fails (FR-006).

## Verification (FR-041)

| Provider | Check | Header |
|----------|-------|--------|
| GitHub | HMAC-SHA256 of the raw body, compared in constant time to `sha256=<hex>` | `X-Hub-Signature-256` |
| GitLab | Token equals the connection secret, compared in constant time | `X-Gitlab-Token` |

A missing or wrong secret, an unknown connection id, or a removed connection returns **401** (or 404 for an unknown connection) and stores a `GitSyncLogEntry` with result `rejected` and no `GitSyncInboundDelivery` row. No other data changes (edge case: wrong secret). The response body is generic and does not reveal which check failed.

## Delivery identifiers (FR-042)

| Provider | Delivery identifier header | Event type header |
|----------|---------------------------|-------------------|
| GitHub | `X-GitHub-Delivery` | `X-GitHub-Event` |
| GitLab | `X-Gitlab-Event-UUID` when present; otherwise a SHA-256 of the raw body combined with the event type | `X-Gitlab-Event` |

A duplicate `(connection, provider_delivery_id)` returns **200** with `{"status": "duplicate"}` and changes nothing.

## Acknowledgment (FR-044)

After verification and storage, the handler returns **202** `{"status": "accepted"}` and enqueues `process_delivery(delivery_id)`. Processing never runs in the request.

## Events processed

| Event | Effect |
|-------|--------|
| GitHub `create` (branch) / GitLab `push` (new branch) | Branch record; references for `branch_name`; `branch_created` mapping (FR-023) |
| GitHub `pull_request` (`opened`, `edited`, `ready_for_review`, `converted_to_draft`, `closed`, `reopened`, `synchronize`) / GitLab `Merge Request Hook` | PR record; title/body references; state mappings for `pr_opened`, `pr_ready_for_review`, `pr_merged` (on `closed` with merged=true), `pr_closed_without_merge`; closing keywords on merge; summary-comment refresh (FR-035) |
| GitHub `push` / GitLab `Push Hook` on the default branch | Commit records; references in `commit_message`; closing keywords applied on push (FR-024) |
| GitHub `check_suite` / `check_run` / GitLab `Pipeline Hook` | Updates `ci_status` of matching PRs |
| GitHub `installation` / GitLab `Project Hook` (rename, archive) | Updates repository metadata |
| Any other event | Recorded as `ignored` |

Events for a repository with no active link in any project are recorded as `ignored` with reason `no_active_link`, and no work item changes (edge case). Events are applied to every active link of the repository (FR-043).

## Replay (FR-050)

Replay is performed by an admin through `POST /api/workspaces/{slug}/git-sync/sync-log/deliveries/{id}/replay/` (see [app-api.md](./app-api.md)). It re-runs `process_delivery` with the stored payload. Idempotency keys (research R8) ensure no duplicate activity.

## Security notes

- The raw body is read once and used for both verification and parsing.
- Request size is capped (1 MB for the body stored in `GitSyncInboundDelivery.payload`); larger events are rejected with 413 and logged as `rejected`.
- Webhook endpoints are exempt from CSRF and session authentication, and rate limited per connection id.
- Payloads are never copied into error reports (FR-049).
