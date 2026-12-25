# Data Model: Git Sync

**Feature**: 001-git-sync-integration | **Date**: 2026-12-24 | **Research**: [research.md](research.md)

All models are Django models in `apps/api/plane/db/models/git_sync/` (one module per model group,
re-exported from `plane/db/models/__init__.py`), following the existing `BaseModel` / `ProjectBaseModel`
conventions (UUID primary key, `created_at`, `updated_at`, `deleted_at` soft delete on `BaseModel`).
Table names use the `git_sync_` prefix. Legacy `github_*` tables are read-only inputs to migration (R10).

Credential columns hold Fernet ciphertext produced by `plane.git_sync.crypto` (R2). No serializer exposes them.

## Entities

### GitSyncWorkspaceSettings (`git_sync_workspace_settings`)

One row per workspace (feature flag and workspace options, R8).

| Field | Type | Rules |
|-------|------|-------|
| `workspace` | FK `db.Workspace`, unique | Required |
| `enabled` | bool | Default `false`. When false, Git Sync endpoints return 404 (FR-049) |
| `summary_comment_enabled` | bool | Default `true` (FR-032). Only workspace admins may change it |
| `git_sync_bot` | FK `db.User`, nullable | The *Git Sync* bot (`is_bot=true`), created on first connection (FR-024) |
| `legacy_migrated_at` | datetime, nullable | Set when R10 migration completes; prevents re-run |

### GitConnection (`git_sync_connections`)

A link from a workspace or a single member to a code-host account (FR-001, FR-008, Key Entities).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `workspace` | FK `db.Workspace` | Required |
| `kind` | enum `workspace` \| `personal` | Required |
| `owner` | FK `db.User`, nullable | Required when `kind=personal`; null for workspace connections |
| `provider` | enum `github` \| `gitlab` | Required |
| `base_url` | URL | Required. For GitHub.com `https://api.github.com`; for GitLab.com `https://gitlab.com`; self-managed or Enterprise Server as entered (FR-003). Scheme `http` or `https`, any host, any port |
| `auth_method` | enum `token` \| `github_app` \| `oauth` | Required |
| `account_login` | string(255) | Account, organization or installation name (FR-009) |
| `account_id` | string(64) | Provider account id; used for attribution (R7) |
| `status` | enum `connected` \| `error` \| `needs_reauthorization` | Default `error` until the connection test passes (Story 1, scenario 2) |
| `status_reason` | text | Last failure reason, no secrets |
| `credentials` | text (encrypted) | Token, app private key, app client secret or OAuth refresh token. Write-only (FR-007) |
| `webhook_secret` | text (encrypted) | Write-only. Shown once at creation (FR-006) |
| `webhook_path_token` | string(64), unique | Random token in the inbound URL, separate from the secret |
| `ca_bundle` | text (encrypted), nullable | Optional PEM bundle (FR-004) |
| `created_by` | FK `db.User` | "connected by" (FR-009, FR-010) |

Constraints:
- `kind=workspace` connections are created and edited only by workspace admins (FR-002).
- `kind=personal` connections are editable, testable and removable only by `owner` (FR-008, Story 6 scenario 4).
- Unique `(workspace, provider, base_url, account_id)` for workspace connections.
- Removing a connection sets `status=needs_reauthorization` on its repository links rather than deleting them (Edge Cases).

State transitions:

```text
error ──test passes──▶ connected
connected ──provider 401/403 on call──▶ needs_reauthorization
needs_reauthorization ──admin replaces credentials and test passes──▶ connected
connected | needs_reauthorization ──connection deleted──▶ (row removed; links flagged)
```

### Repository (`git_sync_repositories`)

A repository stored once regardless of how many links point at it (FR-014, SC-010).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `provider` | enum `github` \| `gitlab` | Required |
| `host` | string(255) | Hostname (and port when non-default) of the provider instance |
| `provider_repo_id` | string(64) | Provider's numeric or global id |
| `full_path` | string(500) | `owner/name` or GitLab namespace path |
| `default_branch` | string(255) | Refreshed on each webhook for the repository |
| `visibility` | enum `public` \| `private` \| `internal` | |
| `web_url` | URL | Link to the repository on the host |

Constraints: unique `(provider, host, provider_repo_id)`.

### RepositoryLink (`git_sync_repository_links`)

Association of a repository with a project through a connection (Key Entities, FR-011, FR-012).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `workspace` | FK `db.Workspace` | Denormalised for scoping |
| `project` | FK `db.Project` | Required |
| `repository` | FK `Repository` | Required |
| `connection` | FK `GitConnection`, nullable | Null once the connection is deleted |
| `created_by` | FK `db.User` | The project admin who linked it |
| `status` | enum `active` \| `paused` \| `needs_reauthorization` \| `unlinked` | `unlinked` stops events but keeps history (FR-013) |
| `branch_created_state` | FK `db.State`, nullable | Mapping for "branch created" (FR-020) |
| `pr_opened_state` | FK `db.State`, nullable | |
| `pr_ready_state` | FK `db.State`, nullable | |
| `pr_merged_state` | FK `db.State`, nullable | Also the target of closing keywords (FR-021, FR-022) |
| `pr_closed_state` | FK `db.State`, nullable | Open question 1: default null, meaning the item is left unchanged |
| `bot_actor` | FK `db.User` | Denormalised *Git Sync* bot for the project's workspace |

Constraints:
- Unique `(project, repository)` while `status != unlinked` (partial unique constraint). Matches the
  existing `GithubRepositorySync` unique rule.
- Each mapping state must belong to `project` (validated in service and serializer, FR-020).
- Only project admins may create, update or unlink (FR-042).

### DevelopmentItem (`git_sync_development_items`)

A branch, pull/merge request, or commit seen on a repository (Key Entities, FR-017).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `repository` | FK `Repository` | Required |
| `kind` | enum `branch` \| `pull_request` \| `commit` | Required |
| `external_id` | string(128) | PR number, branch name, or commit SHA |
| `title` | text | Branch name, PR title, or first line of commit message |
| `author_login` | string(255) | Provider login |
| `author_email` | string(255), nullable | Commit author email or PR provider public email (R7) |
| `state` | enum `open` \| `draft` \| `merged` \| `closed` \| `pushed` | `draft` is a badge on open PRs (Edge Cases) |
| `ci_status` | enum `pending` \| `success` \| `failure` \| `unknown` \| null | Shown on PR entries (FR-017) |
| `web_url` | URL | Link to the code host (FR-017) |
| `head_branch` | string(255), nullable | Source branch for PRs |
| `last_event_at` | datetime | Provider timestamp of the most recent applied event; drives staleness (R7) |
| `connection` | FK `GitConnection`, nullable | Connection through which it was observed |

Constraints: unique `(repository, kind, external_id)`. Records are shared across links, so a
repository linked to four projects has one record per branch, PR and commit (SC-010).

### WorkItemReference (`git_sync_work_item_references`)

Relationship between a work item and a development item (Key Entities, FR-015).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `workspace` | FK `db.Workspace` | |
| `issue` | FK `db.Issue` | Resolved across the workspace (FR-016) |
| `development_item` | FK `DevelopmentItem` | |
| `source` | enum `branch_name` \| `title` \| `description` \| `commit_message` | Where the identifier was found |
| `is_closing` | bool | True when preceded by a closing keyword (FR-021, FR-022) |
| `created_at` | datetime | |

Constraints: unique `(issue, development_item, source)`. Deleting an `Issue` removes its references.

### GitSyncDelivery (`git_sync_deliveries`)

Stored, verified inbound provider event (Key Entities, FR-037).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `connection` | FK `GitConnection` | Required |
| `provider_delivery_id` | string(128) | `X-GitHub-Delivery`, or `X-Gitlab-Event-UUID`, or body-hash fallback (R4) |
| `event_type` | string(64) | For example `pull_request`, `push`, `Merge Request Hook` |
| `payload` | JSON | Payload with secret fields redacted (R12) |
| `status` | enum `received` \| `processing` \| `processed` \| `stale` \| `ignored` \| `failed` | |
| `error` | text, nullable | No secrets |
| `attempts` | int | Default 0 |
| `received_at` | datetime | |
| `processed_at` | datetime, nullable | |

Constraints: unique `(connection, provider_delivery_id)` (FR-037). Replay (FR-038) re-enqueues the same row
and is idempotent (R4).

### GitSummaryComment (`git_sync_summary_comments`)

Single comment Plane maintains on a pull/merge request (Key Entities, FR-028).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `development_item` | FK `DevelopmentItem`, unique | One summary per PR |
| `connection` | FK `GitConnection` | Writer identity |
| `external_comment_id` | string(64), nullable | Provider comment id; null until created |
| `last_rendered_hash` | string(64) | Skip the update when the rendered body is unchanged |
| `last_updated_at` | datetime | Basis for the 5-second debounce (FR-041) |
| `status` | enum `active` \| `skipped_no_permission` \| `disabled` | `skipped_no_permission` when the connection cannot write comments (Edge Cases) |

### GitSyncLogEntry (`git_sync_log_entries`)

Inbound and outbound entries for the Git Sync log (FR-045, FR-046).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `workspace` | FK `db.Workspace` | Scope for admin visibility |
| `project` | FK `db.Project`, nullable | Set for project-scoped entries so project admins see their own (FR-043) |
| `connection` | FK `GitConnection`, nullable | |
| `kind` | enum `inbound` \| `outbound` | |
| `event_type` | string(64), nullable | Inbound only |
| `delivery` | FK `GitSyncDelivery`, nullable | Inbound entries link to their delivery for replay |
| `method`, `url` | string, nullable | Outbound only. Query and userinfo stripped (R12) |
| `request_headers`, `response_headers` | JSON | Secret headers replaced by `[redacted]` |
| `response_status` | int, nullable | |
| `duration_ms` | int, nullable | |
| `response_body_excerpt` | text, nullable | First 2 KB (FR-005, FR-045) |
| `result` | enum `success` \| `retry` \| `failed` \| `rejected` | `rejected` for failed signature checks, which are logged but not stored as deliveries (FR-036) |
| `error` | text, nullable | |
| `created_at` | datetime | Deleted after 30 days (FR-046) |

Indexes: `(workspace, created_at)`, `(project, created_at)`, `(connection, created_at)`.

### AutomationTransition (`git_sync_transitions`)

Idempotency record for each automated state change (FR-026, FR-027, R7).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | PK |
| `issue` | FK `db.Issue` | Work item moved |
| `development_item` | FK `DevelopmentItem`, nullable | Originating PR or commit |
| `idempotency_key` | string(255) | `pr:{repository_id}:{number}:{action}` or `commit:{sha}:{issue_id}` |
| `from_state` | FK `db.State`, nullable | |
| `to_state` | FK `db.State` | |
| `actor` | FK `db.User` | Matched member, or the *Git Sync* bot (FR-023) |
| `activity` | FK `db.IssueActivity`, nullable | Activity record written for the transition (FR-027) |
| `delivery` | FK `GitSyncDelivery`, nullable | Delivery that caused it |

Constraints: unique `(issue, idempotency_key)`. A repeated delivery hits this constraint and is recorded
as `ignored` on the delivery (SC-005).

### GitSyncMigration (`git_sync_migrations`)

Marker row for legacy GitHub migration (R10).

| Field | Type | Rules |
|-------|------|-------|
| `workspace` | FK `db.Workspace`, unique | |
| `legacy_integration` | FK `db.WorkspaceIntegration` | Source row |
| `status` | enum `completed` \| `completed_with_errors` | |
| `summary` | JSON | Counts of connections, repositories and links created, and any per-row errors |
| `completed_at` | datetime | |

### Changes to existing models

- None required. Legacy `GithubRepository`, `GithubRepositorySync`, `GithubIssueSync` and
  `GithubCommentSync` are read by the migration and left in place (R10).
- `IssueActivity` (existing) receives automated state-change records with `actor` set to the matched
  member or the bot, and `issue_comment`/`epoch` unchanged (FR-027). The originating PR or commit link is
  stored in the activity `verb`/`field` detail JSON, not in a new column.

## Relationships (summary)

```text
Workspace 1─1 GitSyncWorkspaceSettings
Workspace 1─* GitConnection ──(owner)── User   [personal when kind=personal]
GitConnection 1─* GitSyncDelivery 1─* GitSyncLogEntry
GitConnection 1─* RepositoryLink *─1 Project
RepositoryLink *─1 Repository 1─* DevelopmentItem
DevelopmentItem 1─* WorkItemReference *─1 Issue
DevelopmentItem 1─1 GitSummaryComment
Project 1─* RepositoryLink ─(mappings)─▶ State
```

## Validation rules (from requirements)

| Rule | Source |
|------|--------|
| Admin-only mutation of workspace connections | FR-002 |
| Owner-only mutation of personal connections | FR-008, US6-4 |
| Secrets never serialized, returned, or logged | FR-007, FR-046, SC-006 |
| `base_url` scheme must be `http` or `https`; host resolution checked per R3 | FR-003, R3 |
| Identifier matches are word-bounded and case-insensitive | FR-015, Edge Cases |
| Mapping states belong to the link's project | FR-020 |
| Automation never transitions Completed-group states | FR-025 |
| Delivery and transition idempotency keys are unique | FR-026, FR-037 |
| Development items are unique per repository | SC-010, FR-014 |
| Log entries expire after 30 days; unlinked commits after 90 | FR-046, Open question 4 |

## State machines

### Automation transition (per work item, per event)

```text
event received ──match refs──▶ for each ref:
  item.state.group == completed ──▶ skip (FR-025)
  event.timestamp < link_state.last_event_at ──▶ stale, skip (Edge Cases)
  idempotency key already applied ──▶ skip (FR-026)
  otherwise ──▶ set state to mapped state, write IssueActivity with actor
                (member, or bot per FR-023), write AutomationTransition
```

### Delivery

```text
received ──enqueue──▶ processing ──ok──▶ processed
                         │──no-op/out-of-order──▶ stale | ignored
                         └──error after retries──▶ failed ──sweep/replay──▶ processing
```
