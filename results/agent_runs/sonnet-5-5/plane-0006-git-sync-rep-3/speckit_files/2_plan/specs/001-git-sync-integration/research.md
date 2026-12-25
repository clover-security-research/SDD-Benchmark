# Phase 0 Research: Git Sync

All decisions were made without stakeholder input, using the spec's Assumptions and the existing codebase.

## R1. Where the code lives
- **Decision**: New models in the `db` app (`plane/db/models/git_sync/`), domain code in `plane/git_sync/`, views in `plane/app/views/git_sync/` (+ public API in `plane/api`), tasks in `plane/bgtasks/`.
- **Rationale**: Mirrors how every Plane feature is organised; one migration graph and lockfile; reuses `BaseModel`, `ProjectBaseModel`, permissions.
- **Alternatives**: A separate Django app (extra migration graph, unusual here) — rejected.

## R2. Outbound HTTP and destination rules (FR-003, FR-004)
- **Decision**: All provider calls go through a `plane/git_sync/http.py` client built on `plane.utils.url_security.pinned_fetch_following_redirects` (resolve → validate → pin IP, per hop). Add a destination *policy* parameter: `strict` (Cloud: existing `resolve_and_validate` blocklist, plus Plane's internal service hostnames) vs `permissive` (self-managed: only block link-local/metadata `169.254.0.0/16`; allow RFC1918/loopback). Mode is derived from instance configuration (a setting such as `GIT_SYNC_DESTINATION_POLICY`, default `strict` when running as Cloud, `permissive` otherwise). Credentials are only attached when the hop host equals the connection's host. Add optional per-connection CA bundle (written to a temp file / `verify=` path per request).
- **Rationale**: Existing helper already defeats DNS rebinding and manual-redirect SSRF; extending it keeps one audited code path. Test connection, browsing, webhook registration and write-back share it.
- **Alternatives**: Using `requests` directly or provider SDKs — rejected (bypasses pinning). Global allow-list env var — rejected (spec requires no host config changes).

## R3. Secret storage and redaction (FR-008, SC-006)
- **Decision**: Store credentials with existing Fernet helpers (`plane/license/utils/encryption.py`) in text columns exposed through write-only serializer fields (`write_only=True`, plus `has_credentials` booleans). A central `redaction.py` scrubs `Authorization`, `Private-Token`, `X-Gitlab-Token`, `X-Hub-Signature*`, tokens in URLs/JSON bodies, and PEM blocks before anything reaches the sync log, activity or `log_exception`. Webhook secret shown once on creation response only.
- **Rationale**: Existing mechanism; no new dependency. SC-006 is enforced by a test that seeds sentinel secrets and greps every serializer output/log record.
- **Alternatives**: KMS/Vault — out of scope; field-level library — new dependency.
- **Note**: Fernet key derives from `SECRET_KEY`; documented that rotating it requires re-entering credentials.

## R4. Provider integration model
- **Decision**: Adapter interface (`contracts/provider-adapter.md`) with GitHub (App installation tokens via RS256 JWT with `PyJWT`+`cryptography`; also used for GHES with configurable base URL/API path) and GitLab (PAT/group token; OAuth for personal). Normalised event objects (`branch`, `pull_request`, `commit`, `ci_status`) so ingestion and automation are provider-neutral.
- **Rationale**: Keeps GHES = GitHub with different base URL and own app credentials; GitLab differences isolated.
- **Alternatives**: Per-provider pipelines — duplicated automation logic.

## R5. Webhook ingestion (FR-028, FR-017)
- **Decision**: Endpoints `POST /api/git-sync/webhooks/github/` (shared GitHub App, secret from instance config) and `POST /api/git-sync/webhooks/<connection_token>/` (per GHES/GitLab connection; unguessable id in path). Verify HMAC-SHA256 (`X-Hub-Signature-256`) or `X-Gitlab-Token` with constant-time compare; any failure/unknown connection returns an identical `401` with no body. On success: insert `EventDelivery` with unique `(connection, delivery_id)` (conflict → 200, no reprocess), enqueue Celery task, return `202`. Processing resolves links for the repository (by provider repo id), extracts references, upserts branch/PR/commit rows, runs automation per link, enqueues comment upsert.
- **Rationale**: Meets 1 s ack, dedupe, replayability (payload stored, redacted of nothing secret—webhook payloads contain no credentials).
- **Alternatives**: Synchronous processing — fails ack SLA.

## R6. Idempotency of automation (FR-020, SC-005)
- **Decision**: Dedupe at delivery level, plus a state-transition ledger: unique `(reference, event_kind, target_state)` marker recorded in the same transaction as the state change; automation skips when item is in a Completed-group state or already at target. Replay reuses the same path, so no duplicate activity.
- **Alternatives**: Relying only on delivery id — fails for replay of different delivery ids carrying the same PR state.

## R7. Reference extraction (FR-014, FR-015)
- **Decision**: Regex over `\b([A-Za-z][A-Za-z0-9]{0,9})-(\d+)\b` (case-insensitive), then resolve against `Project.identifier` + `Issue.sequence_id` within the link's workspace in a single query; unknown ones ignored. Closing keywords: `close[sd]?|fix(e[sd])?|resolve[sd]?` + optional colon + identifier. Fenced code is not special-cased.
- **Rationale**: Resolution by DB lookup removes false positives like `UTF-8`.

## R8. Attribution (FR-021)
- **Decision**: Order: personal connection with same provider account id → *verified* provider email == workspace member's Plane email (GitHub `/user/emails` verified flag / webhook sender lookup via the link's connection; GitLab confirmed emails) → Git Sync bot. Commit-author emails never grant identity; shown as unverified context only.
- **Bot**: `User(is_bot=True, bot_type="git_sync")` per workspace, unusable password, `WorkspaceMember` + `ProjectMember` with minimal role; verify existing seat counting excludes `is_bot`.

## R9. PR summary comment (FR-024..026)
- **Decision**: `PullRequestComment` row stores provider comment id, connection used, content fingerprint. A Celery task `upsert_pr_comment` is scheduled with a 5 s countdown and a Redis "latest-token" debounce; only the latest scheduled task executes. Rendering applies a privacy filter: for public repos or items in projects not linked to the repo, only identifier + link (workspace setting enables fuller public detail). `<details>` when > 10 items. A Redis token bucket enforces 50 calls/s/connection for all outbound writes. Personal connections write only when `allow_workspace_use` is true.
- **Alternatives**: Update on every event — violates batching; DB-only lock — heavier.

## R10. Workspace flag, settings and instance config (FR-032)
- **Decision**: Store beta flag and comment/default-mapping settings on a new `GitSyncWorkspaceSetting` row (one per workspace) rather than altering `Workspace`. Default-on for self-managed is an instance-level default read at settings-creation time. github.com App id/private key/webhook secret and OAuth client ids/secrets are added to `plane/utils/instance_config_variables` (encrypted, admin-managed).
- **Rationale**: No dedicated feature-flag system found in the API; a settings row keeps migration small and avoids touching `Workspace`.

## R11. Development panel read path & visibility (FR-016)
- **Decision**: Endpoint `GET /workspaces/<slug>/projects/<id>/issues/<id>/development/` guarded by the same project/issue visibility querysets used by existing issue endpoints (including guest-visibility rules); returns joins of `WorkItemReference` → PR/branch/commit. Last 20 commits by `committed_at`. Hide drafts per project option.

## R12. Retention (FR-029, FR-034)
- **Decision**: Daily Celery beat task (registered in `plane/celery.py`) deletes `SyncLogEntry` older than 30 days and `Commit` rows whose repository has had no active links for 90 days (tracked via `RepositoryLink` soft-delete timestamps / `Repository.last_linked_at`). Hard delete in batches.

## R13. Legacy migration (FR-033)
- **Decision**: `legacy_migration.migrate_workspace(workspace)` invoked on first load of Git Sync settings (`GET .../git-sync/settings/` triggers it under a Postgres advisory/`select_for_update` lock; a `legacy_migrated_at` marker on `GitSyncWorkspaceSetting` makes it idempotent). Reads `GithubRepository`, `GithubRepositorySync`, `WorkspaceIntegration` without modification; creates `Connection` (credentials re-encrypted), shared `Repository` (get_or_create on `(host, provider_repo_id)`), `RepositoryLink` per sync. Legacy page becomes read-only via a banner and 405 on writes in the legacy views.
- **Risk**: Legacy `credentials` JSON format must be inspected during implementation; unsupported shapes are recorded as "needs re-authorization" rather than dropped.

## R14. Frontend
- **Decision**: Follow existing settings routes (`settings/(workspace)/…`, `settings/projects/[projectId]/…`), a `GitSyncStore` + `git-sync.service.ts`, Development panel as a collapsible section in work-item detail. Strings in a new `git-sync` i18n namespace across all locales. Profile → Connections page for personal OAuth.

## R15. Public API (FR-031)
- **Decision**: API-key authenticated `plane/api` endpoints: read-only development data per work item and link list/create, reusing project-admin and visibility permissions; documented through existing `openapi` decorators.

## R16. Metrics (FR-035)
- **Decision**: Emit counters/latency via existing telemetry (`plane.license.bgtasks.telemetry_metrics` / OTLP utilities) from the ingestion task; event→panel latency = `processed_at - provider_event_time`.
