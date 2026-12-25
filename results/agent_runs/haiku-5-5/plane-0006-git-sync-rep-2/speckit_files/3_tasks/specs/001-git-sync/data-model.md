# Data Model: Git Sync

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All models use the existing base classes: `BaseModel` (UUID `id`, audit fields, soft delete) or `ProjectBaseModel` (adds `project` and `workspace`). Table names follow the `git_sync_*` prefix. Encrypted fields use `GitSyncEncryptedField` (research R5). "Encrypted" fields are never serialized.

## Entities

### GitSyncWorkspaceSettings

One row per workspace (FR-059, FR-061, FR-037).

| Field | Type | Notes |
|-------|------|-------|
| workspace | FK Workspace, unique | |
| is_enabled | bool | Default from instance configuration: off on Cloud beta, on for self-managed |
| summary_comment_enabled | bool | Default true (FR-037) |
| default_state_mappings | JSON | Applied to new repository links (FR-061); keys are the five PR events |

### GitSyncConnection

A link between a workspace, or one member for a personal connection, and one code host account or installation (Key Entity "Git Connection").

| Field | Type | Notes |
|-------|------|-------|
| workspace | FK Workspace | |
| owner | FK User, nullable | Set for personal connections (FR-008); null for workspace connections |
| provider | enum: `github`, `gitlab` | |
| host_kind | enum: `github_com`, `github_enterprise`, `gitlab_com`, `gitlab_self_managed` | Determines the base address default |
| base_url | URL | Used exactly as entered (FR-002) |
| account_login | string | Account or organization name (FR-010) |
| provider_account_id | string | Provider numeric id, used for identity matching (FR-030) |
| public_email | string, nullable | Provider public email, used only for PR-event identity (FR-031) |
| auth_type | enum: `token`, `github_app`, `oauth_user` | |
| credential | encrypted text | Access token, refresh token or App private key (FR-007) |
| webhook_secret | encrypted text | Generated per connection (FR-005) |
| ca_bundle | encrypted text, nullable | Optional CA bundle (FR-003) |
| webhook_registration | enum: `registered`, `manual`, `failed` | FR-006 |
| status | enum: `active`, `needs_reauthorization`, `removed` | FR-011, FR-015 |
| created_by | FK User | Shown in the connection list (FR-010) |

**Validation**
- `base_url` must parse as `http` or `https` with a host (IP, host name or port allowed); blocked for link-local metadata addresses (research R4).
- A personal connection has `owner` set and workspace connections have `owner` null (FR-052).
- Credential, secret and CA bundle are write-only: the serializer returns `credential_configured`, `webhook_secret_configured` and `ca_bundle_configured` booleans (FR-007, SC-003).

**State transitions**: `active` → `needs_reauthorization` (provider returns 401/403 on a revoked token, FR-011) → `active` (re-authorized); `active` or `needs_reauthorization` → `removed` (user or admin removes it). Removing a connection marks dependent links `connection_removed` (FR-015) and does not delete them.

### GitSyncRepository

A repository on a host, stored once per `(connection provider, base_url, provider repository id)` regardless of how many connections or links use it (FR-013).

| Field | Type | Notes |
|-------|------|-------|
| provider | enum | |
| host_key | string | Normalized base URL, used for uniqueness |
| provider_repo_id | string | |
| full_name | string | `owner/name` or GitLab path |
| default_branch | string | |
| visibility | enum: `public`, `private`, `internal` | |
| web_url | URL | |
| last_seen_at | datetime | |

**Unique**: `(provider, host_key, provider_repo_id)`.

### GitSyncRepositoryLink

The association of a repository with a project, made through a connection (Key Entity "Repository Link").

| Field | Type | Notes |
|-------|------|-------|
| project | FK Project | Link belongs to one project (ProjectBaseModel) |
| repository | FK GitSyncRepository | Shared across links (FR-013) |
| connection | FK GitSyncConnection, `PROTECT` | Records the connection used (FR-015) |
| status | enum: `active`, `paused`, `connection_removed`, `unlinked` | `unlinked` keeps history (FR-014) |
| state_mappings | JSON | Keys: `branch_created`, `pr_opened`, `pr_ready_for_review`, `pr_merged`, `pr_closed_without_merge`; values: state id or null (FR-023) |
| hide_draft_pull_requests | bool | Per-project draft visibility (FR-020) |
| created_by | FK User | |

**Unique**: `(project, repository)` among non-deleted rows (one active link per project and repository).
**Validation**: A link may be created only by a project admin of `project` (FR-053). Every state id in `state_mappings` must belong to `project`.
**State transitions**: `active` ⇄ `paused`; `active` → `connection_removed` (connection removed, FR-015); `active` or `connection_removed` → `unlinked` (FR-014). Only `active` links produce events.

### GitSyncBranch, GitSyncPullRequest, GitSyncCommit

Development records of a repository (Key Entity "Git Branch, Pull Request and Commit"). Each is unique per `(repository, provider id)`.

| Entity | Key fields |
|--------|-----------|
| GitSyncBranch | name, head_sha, created_by_provider_login, actor (FK User, nullable), created_at_provider, deleted_at_provider |
| GitSyncPullRequest | number (or iid), title, body (for reference parsing only), author_login, author (FK User, nullable), state (`open`, `draft`, `merged`, `closed`), ci_status (`pending`, `success`, `failure`, `none`), head_branch, base_branch, web_url, merged_at, closed_at |
| GitSyncCommit | sha, message, author_email, author (FK User, nullable), committed_at, web_url, branch (nullable) |

**Retention**: Commits not referenced by any work item and whose repository has no active link are purged after 90 days (research R13).

### GitSyncWorkItemReference

The record that a branch, PR or commit mentions a work item (Key Entity "Work Item Reference").

| Field | Type | Notes |
|-------|------|-------|
| workspace | FK Workspace | |
| work_item | FK Issue | Resolved by workspace-wide identifier (FR-017) |
| source_type | enum: `branch`, `pull_request`, `commit` | |
| source | GenericForeignKey-style pair or explicit FKs | Exactly one of branch, pull request or commit is set |
| mentioned_in | enum: `branch_name`, `title`, `description`, `commit_message` | |
| is_closing | bool | Closing keyword present (FR-024) |
| created_by | FK User | Actor for the reference, or the bot |

**Unique**: `(work_item, source_type, source_id, mentioned_in)`.
**Behaviour**: When a title or description changes and the reference disappears, the row is removed from the Development panel and the summary comment, and any state already applied is not reverted (edge case).

### GitSyncPullRequestSummaryComment

| Field | Type | Notes |
|-------|------|-------|
| pull_request | FK GitSyncPullRequest, unique | |
| connection | FK GitSyncConnection | The connection it is maintained through (FR-036) |
| provider_comment_id | string | |
| last_edited_at | datetime | Used for the 5-second debounce (FR-033, research R9) |
| body_hash | string | Skips edits when nothing changed |

### GitSyncInboundDelivery

A stored, verified provider event (Key Entity "Inbound Delivery").

| Field | Type | Notes |
|-------|------|-------|
| connection | FK GitSyncConnection, nullable | Null when the connection is unknown (rejected) |
| provider_delivery_id | string | Delivery identifier from the provider |
| event_type | string | e.g. `pull_request`, `push`, `merge_request` |
| repository | FK GitSyncRepository, nullable | |
| payload | JSON | Stored for replay; never copied into error reports (FR-049) |
| result | enum: `received`, `processed`, `ignored`, `failed`, `rejected`, `replayed` | |
| error | text, nullable | |
| received_at, processed_at | datetime | |

**Unique**: `(connection, provider_delivery_id)` (FR-042). Replays keep the original row and write a new `GitSyncLogEntry` (User Story 7, scenario 3).

### GitSyncLogEntry

The sync log (Key Entity "Sync Log Entry"), retained for 30 days (FR-051).

| Field | Type | Notes |
|-------|------|-------|
| workspace | FK Workspace | |
| connection | FK GitSyncConnection, nullable | |
| project | FK Project, nullable | Used for project-admin filtering (FR-048) |
| direction | enum: `inbound`, `outbound` | |
| inbound_delivery | FK GitSyncInboundDelivery, nullable | Inbound entries |
| method, url | string | Outbound entries |
| request_headers | JSON | Credential values removed before storage (FR-049) |
| response_status | int, nullable | |
| response_headers | JSON | Redacted |
| duration_ms | int | |
| response_excerpt | text | First 2 KB of the body |
| result | string | |
| error | text, nullable | Carries the connection id in error logs (FR-063) |
| created_at | datetime | Retention key |

**Index**: `(workspace, created_at)`, `(connection, created_at)`, `(project, created_at)`.

## Relationships

- Workspace 1—* GitSyncConnection; User 1—* GitSyncConnection (personal, `owner`).
- GitSyncConnection 1—* GitSyncRepositoryLink (`PROTECT`, so links are marked, not cascaded).
- GitSyncRepository 1—* GitSyncRepositoryLink; GitSyncRepository 1—* GitSyncBranch / GitSyncPullRequest / GitSyncCommit.
- Project 1—* GitSyncRepositoryLink; a repository can have many projects in any workspace on the instance (FR-013).
- Issue 1—* GitSyncWorkItemReference; GitSyncBranch / GitSyncPullRequest / GitSyncCommit 1—* GitSyncWorkItemReference.
- GitSyncPullRequest 1—0..1 GitSyncPullRequestSummaryComment.
- GitSyncConnection 1—* GitSyncInboundDelivery and 1—* GitSyncLogEntry.

## Identity and bot user

- The bot is a `User` row per workspace, created on the first connection (spec assumption). It is added as project admin to each project with an active link. It is referenced by `actor` on automated `IssueActivity` rows with an origin of `git_sync` (FR-062).
- Actor resolution order is implemented in `plane.git_sync.services.identity` (research R6).

## Derived state rules (business rules)

- **Completed guard**: Automation never changes a work item whose current state group is `completed` (FR-025). It is checked on every state change, not only on the first one.
- **Idempotency**: A state change or activity is written only if no `GitSyncWorkItemReference` row for the same source and mention already produced a change recorded in the activity log for the same target state (FR-026, SC-006).
- **Per-project mapping**: Each linked project's own `state_mappings` decide the target state of each work item (FR-029).

## Migrations

- New tables are added in one Django app `git_sync` with generated migrations. `apps/api/migrations_lockfile.txt` is updated by `makemigrations` and committed with them (AGENTS.md).
- Legacy tables `github_repositories`, `github_repository_syncs`, `github_issue_syncs` and `github_comment_syncs` are not dropped. They are read by the migration service (research R11).
