# Data Model: Git Sync

All models extend `BaseModel` (UUID pk, soft delete, audit fields) unless noted; project-scoped ones extend `ProjectBaseModel`. Table names are prefixed `git_sync_`. Encrypted columns use Fernet via `plane.license.utils.encryption` and are never serialized.

## Connection (`git_sync_connections`)
| Field | Notes |
|---|---|
| workspace FK | required |
| kind | `workspace` \| `personal` |
| owner FK User | required iff personal |
| provider | `github` \| `ghes` \| `gitlab` |
| base_url | null for github.com; HTTP/HTTPS for ghes/gitlab; `is_insecure_http` derived |
| account_login, account_id | provider account/org |
| status | `active` \| `needs_reauth` \| `suspended` \| `error` ; `status_detail` (no secrets) |
| credentials_enc | encrypted JSON (token / app private key / refresh token) |
| app_id, installation_id | GitHub/GHES app |
| webhook_token | unguessable public id for URL |
| webhook_secret_enc | encrypted; revealed once |
| ca_bundle_enc | optional PEM |
| allow_workspace_use | personal only; default false (FR-025) |
| created_by FK | "connected by" |
Constraints: personal ⇒ owner set; unique `(workspace, provider, base_url, account_id, owner)` where not deleted.

## Repository (`git_sync_repositories`) — instance-wide, not workspace-scoped
`host` (normalised), `provider`, `provider_repo_id` (stable id), `full_path`, `default_branch`, `visibility` (`public|private|internal`), `web_url`, `last_linked_at`. Unique `(host, provider_repo_id)`.

## RepositoryLink (`git_sync_repository_links`) — `ProjectBaseModel`
`repository` FK, `connection` FK (link made through), `status` (`active|broken|needs_reauth`), `mapping_branch_created/pr_opened/pr_ready/pr_merged/pr_closed` → nullable `State` FKs, `hide_draft_prs` bool (default false), `created_by`. Unique `(project, repository)` where not deleted. One repository ↔ many links (FR-011).

## Branch / PullRequest / Commit (workspace-scoped via repository + link context)
Provider objects are stored once per **Repository**; visibility to a workspace is through references.
- **Branch**: `repository`, `name`, `head_sha`, `url`, `deleted_on_provider`.
- **PullRequest**: `repository`, `number`, `title`, `description`, `author_login`, `author_account_id`, `state` (`open|merged|closed`), `is_draft`, `ci_status` (`pending|success|failure|none`), `url`, `head_branch`, `base_branch`, `merged_by_account_id`, `provider_updated_at`. Unique `(repository, number)`.
- **Commit**: `repository`, `sha`, `message`, `author_name`, `author_email_unverified`, `committed_at`, `url`, `on_default_branch`. Unique `(repository, sha)`.

## WorkItemReference (`git_sync_references`)
`workspace`, `issue` FK, one of `branch|pull_request|commit` FK (check constraint exactly one), `source` (`branch_name|title|description|commit_message`), `is_closing` bool. Unique `(issue, target)`. Link-less references (issue in a project with no link) are valid and show in panel only (US3-3).

## AutomationLedger (`git_sync_automation_ledger`)
`issue`, `link`, `event_kind`, `target_state`, `source_ref` (PR/commit), unique `(issue, link, event_kind, source_ref)`; guarantees idempotency (R6).

## PullRequestComment (`git_sync_pr_comments`)
`pull_request` (one-to-one per workspace via `workspace`), `connection`, `provider_comment_id`, `fingerprint`, `last_synced_at`. Unique `(workspace, pull_request)`.

## EventDelivery (`git_sync_event_deliveries`)
`connection` (nullable for shared GitHub App → store `installation_id`), `delivery_id`, `event_type`, `repository` (nullable), `payload` JSON, `status` (`received|processed|failed|ignored`), `error` (no secrets), `received_at`, `processed_at`, `replay_of` FK self. Unique `(connection_key, delivery_id)`.

## SyncLogEntry (`git_sync_log_entries`)
`workspace`, `connection`, `link` (nullable), `direction` (`inbound|outbound`), inbound: event_type, delivery FK, repository, result, error; outbound: method, url (redacted), request_headers (redacted), status, response_headers (redacted), duration_ms, body_excerpt (≤2 KB, redacted). Indexed by `(workspace, created_at)`; purged at 30 days.

## GitSyncWorkspaceSetting (`git_sync_workspace_settings`)
`workspace` one-to-one, `enabled` (beta flag), `pr_comments_enabled` (default true), `public_repo_comment_detail` (default false), default mappings (5 nullable State-name/group defaults), `legacy_migrated_at`, `bot_user` FK.

## Git Sync Bot
Not a table: a `User` with `is_bot=True`, `bot_type="git_sync"`, unusable password, one per workspace (referenced by `GitSyncWorkspaceSetting.bot_user`).

## State transitions
- **Connection.status**: `active → needs_reauth` (401/403, token revoked, owner removed) → `active` (credential replaced); `active → suspended` (app uninstalled); `active → error` (persistent 5xx/timeouts) → `active` on success.
- **PullRequest.state**: follows provider; `open ⇄ closed`, `open → merged`; reopened recomputes.
- **EventDelivery.status**: `received → processed | failed | ignored`; replay creates a child delivery.
- **Automation**: item moves only if current state group ≠ Completed and current ≠ target; ledger row written in same transaction.

## Validation rules (from requirements)
Base URL scheme ∈ {http, https}; link creation verifies the connection can read the repository; personal connection browsing/write requires `allow_workspace_use` + project-admin; repository list capped at 5,000 with `truncated` flag; retention: log 30 d, orphan commits 90 d.
