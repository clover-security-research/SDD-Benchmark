# Data Model: Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are Django models under `apps/api/plane/db/models/git_sync.py`. Base classes follow the repo: `BaseModel` for workspace-scoped rows (UUID pk, `created_at`/`updated_at`, soft delete where noted) and `ProjectBaseModel` for project-scoped rows. Names below are the Python class names; `db_table` is `git_sync_<snake_name>`. Credentials are stored via `encrypt_data` / `decrypt_data` (research R2).

## Entity overview

```text
GitSyncWorkspaceSettings ──(bot_user)──> User (is_bot)
GitConnection (scope=workspace|personal) ──1:N──> GitRepository (via provider host)
GitRepository ──1:N──> GitRepositoryLink ──N:1──> Project
GitRepository ──1:N──> GitBranch, GitPullRequest, GitCommit
GitPullRequest ──1:N──> WorkItemReference ──N:1──> Issue
GitBranch ──1:N──> WorkItemReference
GitCommit ──1:N──> WorkItemReference
GitSyncProjectSettings (1:1 Project) ── state mapping, draft visibility
AutomationApplication (idempotency record) ──> Issue, GitPullRequest|GitCommit
SummaryCommentRecord (1:1 GitPullRequest)
GitSyncDelivery (inbound) ──1:N──> GitSyncLogEntry (outbound entries link to a delivery when replayed)
GitSyncLegacyMapping (legacy row → new row)
```

## Entities

### GitSyncWorkspaceSettings

One row per workspace; created when Git Sync settings are first opened or first connection is made.

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace, unique | |
| `enabled` | Boolean | Feature flag (D4, FR-046). Default from instance configuration |
| `summary_comment_enabled` | Boolean, default true | FR-032 |
| `bot_user` | FK User, nullable | `is_bot=True`, created on first connection (FR-024, D12) |
| `legacy_migration_completed_at` | DateTime, nullable | Set when legacy migration completes (FR-047) |

Constraints: unique `workspace`. Validation: `bot_user.is_bot` must be true when set.

### GitConnection

A connection to one provider host, owned by the workspace or by one member.

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `scope` | Choice: `workspace`, `personal` | |
| `owner` | FK User, nullable | Required when `scope=personal`; must be null for `workspace` |
| `provider` | Choice: `github`, `gitlab` | |
| `base_url` | URL | Exactly as entered (FR-002); normalized copy `host_key` used for uniqueness |
| `host_key` | CharField | Normalized `scheme://host[:port]` lowercase; used for repository identity |
| `account_login` | CharField | Organization or user login the credential acts as |
| `account_id` | CharField | Provider account id, used for attribution (FR-023 step 1) |
| `account_email` | CharField, blank | Public email when provided |
| `auth_kind` | Choice: `token`, `github_app`, `oauth` | |
| `credentials` | TextField | Encrypted JSON blob: token / app private key / app id / installation id / refresh token / OAuth client secret / webhook secret. Write-only (FR-010) |
| `webhook_secret_hash` | CharField, blank | SHA-256 of the webhook secret, for display-free verification helpers if needed; the secret itself stays in `credentials` |
| `ca_bundle` | TextField, blank | PEM, encrypted at rest (self-managed only, FR-003) |
| `webhook_address` | URL, blank | Per-connection inbound address (FR-005); unused for github.com App |
| `status` | Choice: `connected`, `failed`, `needs_reauthorization`, `disabled` | Edge Cases: token revoked → `failed`; owner leaves → `disabled` (flagged) |
| `last_synced_at` | DateTime, nullable | |
| `connected_by` | FK User | Shown in UI (FR-009) |
| `deleted_at` | DateTime, nullable | Soft delete |

Constraints and indexes:
- `UNIQUE (workspace, host_key, account_id)` where `scope=workspace` — one workspace connection per account per host.
- `UNIQUE (owner, host_key, account_id)` where `scope=personal`.
- Index on `(workspace, scope, status)`.

State transitions: `connected ⇄ failed` (token revoked/restored), `connected → needs_reauthorization` (personal owner re-auth needed), `any → disabled` (owner left workspace). Deletion is soft.

### GitRepository

A repository as reported by its host; stored once per host (FR-012).

| Field | Type | Notes |
|---|---|---|
| `host_key` | CharField | Normalized host (same form as `GitConnection.host_key`) |
| `provider` | Choice: `github`, `gitlab` | |
| `provider_repo_id` | CharField | GitHub numeric id / GitLab project id, as string |
| `full_path` | CharField | `owner/name` or GitLab `group/subgroup/project` |
| `default_branch` | CharField | |
| `web_url` | URL | |
| `visibility` | Choice: `public`, `internal`, `private` | Reflected at next sync (Edge Case) |
| `last_synced_at` | DateTime, nullable | |

Constraints: `UNIQUE (host_key, provider_repo_id)`. Also index `(host_key, full_path)`.

### GitRepositoryLink

Association of one repository with one project (FR-011, FR-013).

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `project` | FK Project | |
| `repository` | FK GitRepository | |
| `connection` | FK GitConnection | The connection used to link (FR-031, FR-036) |
| `created_by` | FK User | |
| `removed_at` | DateTime, nullable | Removal stops new activity but keeps history (FR-014) |
| `deleted_at` | DateTime, nullable | Soft delete |

Constraints: `UNIQUE (project, repository)` where `removed_at IS NULL AND deleted_at IS NULL` (partial unique). Re-linking after removal reactivates the row.

Validation: only project admins (or workspace admins who are project members) can create/change/remove (FR-015). `connection` must be workspace-scoped or owned by the requester.

### GitBranch

| Field | Type | Notes |
|---|---|---|
| `repository` | FK GitRepository | |
| `name` | CharField | |
| `head_sha` | CharField | |
| `web_url` | URL | |
| `ci_status` | Choice: `pending`, `success`, `failure`, `unknown` | |
| `last_seen_at` | DateTime | |

Constraints: `UNIQUE (repository, name)`.

### GitPullRequest

Pull request (GitHub) or merge request (GitLab).

| Field | Type | Notes |
|---|---|---|
| `repository` | FK GitRepository | |
| `provider_number` | BigInteger | PR number / MR iid |
| `title` | CharField | |
| `description` | TextField | |
| `author_login` | CharField | |
| `author_email` | CharField, blank | Public email when provided (attribution step 2) |
| `state` | Choice: `open`, `merged`, `closed` | |
| `is_draft` | Boolean | Shown as draft (Assumption Q2) |
| `head_branch` | CharField | |
| `base_branch` | CharField | |
| `ci_status` | Choice: `pending`, `success`, `failure`, `unknown` | |
| `web_url` | URL | |
| `merged_by_login` | CharField, blank | |
| `updated_at_provider` | DateTime | For out-of-order protection (Edge Case) |

Constraints: `UNIQUE (repository, provider_number)`.

### GitCommit

| Field | Type | Notes |
|---|---|---|
| `repository` | FK GitRepository | |
| `sha` | CharField | |
| `message` | TextField | |
| `author_name` | CharField | |
| `author_email` | CharField | Attribution step 2 for pushes |
| `author_login` | CharField, blank | |
| `committed_at` | DateTime | |
| `web_url` | URL | |
| `on_default_branch` | Boolean | Closing keywords apply only here (FR-022) |
| `retained_until` | DateTime, nullable | Null while referenced; 90 days after last sighting when unreferenced (Assumption Q4) |

Constraints: `UNIQUE (repository, sha)`.

### WorkItemReference

Association of a work item with one piece of Git activity (FR-016, FR-020).

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `issue` | FK Issue | Resolved workspace-wide (FR-017) |
| `pull_request` | FK GitPullRequest, nullable | Exactly one of the three targets is set |
| `branch` | FK GitBranch, nullable | |
| `commit` | FK GitCommit, nullable | |
| `source` | Choice: `branch_name`, `title`, `description`, `commit_message` | FR-020 |
| `is_closing` | Boolean | Closing keyword present (FR-022) |
| `removed_at` | DateTime, nullable | Set when a PR edit removes the reference (US5 AS3); history kept |
| `created_at` | DateTime | |

Constraints: unique `(issue, pull_request, source)`, `(issue, branch, source)`, `(issue, commit, source)` as partial unique indexes. A pull request listed in an item's panel appears once with all sources aggregated (US3 AS3).

Constraint behavior: rows are not deleted when a referenced item is archived or deleted; the panel filters them (Edge Case "deleted or archived").

### GitSyncProjectSettings

One per project (created with the first link).

| Field | Type | Notes |
|---|---|---|
| `project` | FK Project, unique | |
| `map_branch_created` | FK State, nullable | FR-021 each optional and independent |
| `map_pr_opened` | FK State, nullable | |
| `map_pr_ready_for_review` | FK State, nullable | |
| `map_pr_merged` | FK State, nullable | |
| `map_pr_closed_without_merge` | FK State, nullable | Q1: explicit mapping only; never auto-revert |
| `hide_draft_prs` | Boolean, default false | Q2 |

Validation: every mapped State must belong to the same project. Closing-keyword merge target is the project's Completed-group state (`map_pr_merged` when set, else the project's first `completed` group state, per Assumption "Trigger for state automation").

### AutomationApplication

Idempotency record (FR-026, R9).

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `issue` | FK Issue | |
| `source_key` | CharField | `pr:<repo_id>:<number>:<event>` or `commit:<repo_id>:<sha>` |
| `event` | Choice: the five PR events plus `closing_keyword_merge`, `closing_keyword_push` | |
| `from_state` | FK State, nullable | |
| `to_state` | FK State | |
| `actor` | FK User | Attribution result (FR-023) |
| `applied_at` | DateTime | |

Constraints: `UNIQUE (issue, source_key, event)`. The row exists only for applied changes; no-op decisions are not recorded.

### SummaryCommentRecord

| Field | Type | Notes |
|---|---|---|
| `pull_request` | OneToOne GitPullRequest | FR-028 exactly one comment |
| `connection` | FK GitConnection | Written through this connection (FR-031) |
| `provider_comment_id` | CharField | |
| `fingerprint` | CharField | SHA-256 of last rendered body; unchanged → no call (Key Entities) |
| `last_edited_at` | DateTime, nullable | Basis for the 5 s batching window (FR-030) |

### GitSyncDelivery

Verified inbound provider event (Key Entities: Inbound delivery).

| Field | Type | Notes |
|---|---|---|
| `host_key` | CharField | |
| `connection` | FK GitConnection, nullable | Null for shared GitHub App deliveries until routed |
| `provider` | Choice: `github`, `gitlab` | |
| `delivery_id` | CharField | `X-GitHub-Delivery` / `X-Gitlab-Event-UUID` / hash fallback |
| `event_type` | CharField | e.g. `pull_request`, `push`, `merge_request` |
| `payload` | JSONField | Stored in full for replay (FR-044); excluded from error reports (FR-043) |
| `status` | Choice: `pending`, `processing`, `processed`, `failed`, `skipped` | |
| `error` | TextField, blank | Redacted |
| `received_at` | DateTime | |
| `processed_at` | DateTime, nullable | |
| `replay_of` | FK self, nullable | Set when an admin replays (FR-044) |

Constraints: `UNIQUE (host_key, delivery_id)` (FR-038). Index `(status, received_at)` for the retry sweep. Retention 30 days (FR-045).

### GitSyncLogEntry

Sync log row for an inbound delivery or outbound call (FR-042).

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `project` | FK Project, nullable | Set when the entry relates to a project link, so project admins see only theirs (US8 AS3) |
| `repository` | FK GitRepository, nullable | |
| `direction` | Choice: `inbound`, `outbound` | |
| `event_type` | CharField, blank | Inbound |
| `delivery` | FK GitSyncDelivery, nullable | Inbound |
| `method` | CharField, blank | Outbound |
| `url` | URL, blank | Outbound |
| `request_headers` | JSONField | Redacted: credential headers removed or masked (FR-043) |
| `response_status` | Integer, nullable | |
| `response_headers` | JSONField | Redacted |
| `response_body_excerpt` | TextField | First 2 KB, redacted |
| `duration_ms` | Integer, nullable | |
| `result` | CharField | `ok`, `error`, `replayed` |
| `error` | TextField, blank | Redacted |
| `created_at` | DateTime | Retained 30 days (FR-045) |

Index `(workspace, created_at)`, `(project, created_at)`.

### GitSyncLegacyMapping

| Field | Type | Notes |
|---|---|---|
| `legacy_model` | CharField | `GithubRepositorySync` / `GithubRepository` / `WorkspaceIntegration` |
| `legacy_id` | UUID | |
| `new_model` | CharField | |
| `new_id` | UUID | |
| `migrated_at` | DateTime | |

Constraints: `UNIQUE (legacy_model, legacy_id)` — the idempotency key for resumable migration (FR-047, US9 AS3). Legacy rows are never deleted by the migration.

## Relationship notes

- `GitConnection.scope=personal` is the "personal connection" of the spec. Attribution step 1 (FR-023) matches `GitConnection.account_id` for the event's provider actor, restricted to `scope=personal` and `status=connected`.
- `WorkItemReference` aggregates the source list per pull request in the query layer (US3 AS3), not by duplicating rows.
- Deleting a `Project` cascades its `GitRepositoryLink` and `GitSyncProjectSettings`; `GitRepository` rows remain for other links (Edge Case: project deleted).

## Validation rules from requirements

| Rule | Source |
|---|---|
| Credentials never serialized; serializers expose `credential_set: bool` | FR-010, SC-007 |
| `webhook_secret` shown only at creation/regeneration; stored encrypted | FR-005 |
| Link creation restricted to project admins | FR-015 |
| Automation never moves an item out of a completed-group state | FR-025 |
| Deliveries rejected unless verified; stored before processing | FR-006, FR-037 |
| Replay is logged | FR-044 |
| Log entries and deliveries older than 30 days removed from view | FR-045 |

## State transitions

**Automation target selection**

```text
PR event (opened | ready | merged | closed_without_merge | branch_created)
  → project mapping exists for event?  no → record reference only, stop
  → issue.state.group == completed?    yes → stop (FR-025)
  → target == current state?           yes → stop
  → AutomationApplication exists?      yes → stop (FR-026)
  → attribute actor (FR-023) → set state → write activity (origin=git_sync) → create AutomationApplication
```

**Delivery**

```text
received → pending → processing → processed
                       ↘ failed (retry sweep → pending) 
                       ↘ skipped (no references and no mapped events)
```

**Summary comment**

```text
no references → no record
first reference → create comment → record(fingerprint)
change (title/description/item state) → debounce 5 s → render → fingerprint differs? → edit → update record
references all removed → edit to empty note or delete comment (decision: edit to "no referenced items" note; the comment is kept, not duplicated)
```
