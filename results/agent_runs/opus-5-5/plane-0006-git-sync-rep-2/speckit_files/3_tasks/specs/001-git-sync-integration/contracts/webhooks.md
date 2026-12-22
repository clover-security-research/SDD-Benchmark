# Contract: Inbound Provider Webhooks

**Feature**: `001-git-sync-integration` | Requirements: FR-007, FR-017–FR-020 | Entities: [data-model.md](../data-model.md) §10

## Endpoints

| Provider | URL | Authenticates with |
|---|---|---|
| github.com (Plane GitHub App, shared) | `POST /api/git-sync/webhooks/github/` | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(raw body, instance GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET)>` |
| GitHub Enterprise Server | `POST /api/git-sync/webhooks/github-enterprise/<connection_id>/` | `X-Hub-Signature-256` with the connection's webhook secret |
| GitLab (gitlab.com & self-managed) | `POST /api/git-sync/webhooks/gitlab/<connection_id>/` | `X-Gitlab-Token` equal to the connection's webhook secret |

No session/API-key auth, no CSRF, `AllowAny` + dedicated anonymous throttle (e.g. 600/min per source IP and per connection).

## Request handling order (must be preserved)

1. Reject `Content-Length` > 5 MB or a body that exceeds 5 MB while reading → `413`, sync-log entry `rejected` **without body**.
2. Resolve the receiver: connection by `<connection_id>` (must be `active` or `needs_reauthorization`, not `disabled`, not deleted) or, for github.com, installation by `payload.installation.id` → its `GitConnection`.
3. Verify signature/token with `hmac.compare_digest`. Unknown receiver, disabled receiver, missing header and bad signature all return the **same** response: `401 {"error": "invalid_signature"}`; for unknown receivers a dummy comparison is performed so timing does not differ materially.
4. Only after step 3: dedupe `(receiver_key, provider_delivery_id)`; delivery id from `X-GitHub-Delivery` or `X-Gitlab-Event-UUID` (fallback SHA-256 of body). Duplicate → `200 {"status": "duplicate"}`.
5. Store `GitEventDelivery` (payload redacted) + inbound `GitSyncLogEntry`, enqueue `process_git_delivery`, return `202 {"status": "accepted"}`. Target: < 1 s p99 (FR-018).
6. If `is_git_sync_enabled(workspace)` is false: store with `skipped_flag_off`, log, return `202`, do not process.

## Events consumed

| Provider event | Used for |
|---|---|
| GitHub `ping`, GitLab test hooks | connection health (`last_synced_at`) |
| GitHub `installation`, `installation_repositories` | installation coverage (`GitInstallationRepository`), `deleted`/`suspend` → `needs_reauthorization` |
| GitHub `create` (ref_type=branch), `delete`; GitLab `Push Hook` with `before=000…` / `after=000…` | branch created/deleted, `branch_created` automation |
| GitHub `pull_request` (`opened`, `edited`, `reopened`, `ready_for_review`, `converted_to_draft`, `synchronize`, `closed`); GitLab `Merge Request Hook` (`open`, `update`, `reopen`, `merge`, `close`, draft changes) | PR upsert, references, automation, summary comment |
| GitHub `push`; GitLab `Push Hook` | commits (≤ provider page in payload; GitHub caps 20 → fetch rest via compare API up to 250), closing keywords on default branch |
| GitHub `check_suite`, `status`; GitLab `Pipeline Hook` | `ci_status` |
| GitHub `repository` (`renamed`, `transferred`, `publicized`, `privatized`, `edited` default branch); GitLab `Project Hook`/system rename fields in payload | `full_path`, `visibility`, `default_branch` |
| anything else | stored, logged `ignored` |

## Processing rules (in `process_git_delivery`)

1. Repository lookup by `(connection.host, payload repository id)` only; names/paths in payload are display data.
2. Eligible links = active links in **receiver's workspace** for that repository on that host (+ installation coverage for github.com). If none → `ignored`.
3. Parse identifiers (≤ 50 distinct per object; overflow noted in log) and resolve within the receiver's workspace only (all projects, FR-022).
4. Upsert Git objects + `WorkItemGitReference` (dedupe). For open PRs, references no longer present in title/body/branch → `is_removed=true`.
5. Automation per item whose project has an eligible link (FR-029), with FR-030 author rule, FR-031/032 actor, FR-033 guards; one `GitAutomationRun` per `(delivery, trigger, issue)`.
6. Schedule summary comment render per `(pull_request, workspace)` (debounced 5 s) when the workspace setting is on.
7. Mark delivery `processed` / `failed` (with sanitized error); provider failures retried with back-off.

## Responses summary

| Case | Status | Body |
|---|---|---|
| accepted | 202 | `{"status":"accepted"}` |
| duplicate delivery id (same receiver) | 200 | `{"status":"duplicate"}` |
| flag off | 202 | `{"status":"accepted"}` |
| auth failure / unknown / disabled receiver | 401 | `{"error":"invalid_signature"}` |
| too large | 413 | `{"error":"payload_too_large"}` |
| malformed JSON (after auth) | 400 | `{"error":"invalid_payload"}` |
