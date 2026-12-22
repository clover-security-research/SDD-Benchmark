# Data Model: Git Sync

**Feature**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All models in `plane/db/models/git_sync.py` extend the existing bases:
- `BaseModel` (UUID `id`, `created_at`/`updated_at`, `created_by`/`updated_by`, soft-delete `deleted_at`)
- `WorkspaceBaseModel` (adds `workspace`, nullable `project`)
- `ProjectBaseModel` (`workspace` + `project`)

Every query filters by `workspace_id` (FR-017). Encrypted columns hold Fernet ciphertext from `plane.git_sync.crypto` and are **never** serialized (FR-006).

## Enumerations (`packages/constants/src/git-sync.ts` mirrors them)

| Name | Values |
|---|---|
| `GitProvider` | `github`, `gitlab` |
| `GitHostKind` | `cloud` (github.com / gitlab.com), `self_managed` (GHES / self-managed GitLab) |
| `ConnectionKind` | `workspace`, `personal` |
| `ConnectionAuthType` | `github_app`, `gitlab_token`, `oauth`, `personal_token` |
| `ConnectionStatus` | `connected`, `needs_reauth`, `error`, `disabled` |
| `LinkStatus` | `active`, `needs_reauth`, `repo_not_found` |
| `GitEventKey` (mappable) | `branch_created`, `pr_opened`, `pr_ready_for_review`, `pr_merged`, `pr_closed_unmerged` |
| `PRState` | `open`, `draft`, `merged`, `closed` |
| `CIStatus` | `none`, `pending`, `running`, `success`, `failure`, `cancelled`, `skipped` |
| `ReferenceSource` | `branch_name`, `pr_title`, `pr_description`, `commit_message` |
| `DeliveryStatus` | `received`, `processing`, `processed`, `failed`, `rejected`, `ignored` |
| `SyncLogDirection` | `inbound`, `outbound` |
| `Visibility` | `public`, `private`, `internal` |

---

## GitConnection (`git_connections`) — WorkspaceBaseModel

An authorized link between a workspace and a provider account.

| Field | Type | Notes |
|---|---|---|
| `provider` | Char(16), `GitProvider` | |
| `host_kind` | Char(16), `GitHostKind` | |
| `kind` | Char(16), `ConnectionKind` | |
| `auth_type` | Char(24), `ConnectionAuthType` | |
| `owner` | FK User, null | Required when `kind=personal`, otherwise null |
| `base_url` | URL(1024) | `https://github.com` / `https://gitlab.com` for cloud; normalized (no trailing slash, no userinfo, no query) |
| `host` | Char(255) | Lower-cased host[:port] derived from `base_url`; indexed |
| `account_login` | Char(255) | Org/group/user login |
| `provider_account_id` | Char(64) | Stable provider id of the account/group |
| `provider_user_id` | Char(64), null | Personal: the owner's provider user id (identity mapping) |
| `installation_id` | BigInt, null | GitHub App installation; indexed |
| `app_id` | Char(32), null | GHES only (customer App) |
| `private_key_encrypted` | Text | GHES App private key |
| `access_token_encrypted` | Text | GitLab token / OAuth access / personal token |
| `refresh_token_encrypted` | Text | OAuth |
| `token_expires_at` | DateTime, null | |
| `oauth_client_id` | Char(255), null | Optional, self-managed hosts, for personal OAuth |
| `oauth_client_secret_encrypted` | Text | |
| `webhook_token` | Char(64), unique | Random URL id for `/webhooks/{provider}/{token}/` (not a secret) |
| `webhook_secret_encrypted` | Text | Generated; shown once |
| `webhook_registered` | Bool | Result of auto-registration (FR-008) |
| `webhook_registration_detail` | JSON | `{scope: "app"\|"group"\|"project", ids: [...], error?: str}` |
| `ca_bundle_pem` | Text, null | Public certificates (not secret); validated PEM |
| `status` | Char(16), `ConnectionStatus` | Default `connected` after a successful test + save |
| `status_reason` | Char(255) | Redacted, human-readable |
| `last_synced_at` | DateTime, null | |
| `migrated_from_legacy` | Bool | FR-051 |
| `revoked_at` | DateTime, null | Set on delete/member removal; credentials erased |

**Constraints / indexes**
- Unique `(workspace, provider, host, installation_id)` when `installation_id` is not null and `deleted_at` is null.
- Unique `(workspace, owner, provider, host)` when `kind=personal` and `deleted_at` is null.
- Index `(provider, host, installation_id)` (github.com fan-out).

**Validation**
- `kind=personal` ⇔ `owner` set.
- `host_kind=self_managed` requires `base_url` with an http/https scheme, an optional port, and no path beyond `/` (a GitLab relative URL root path is allowed).
- `base_url` passes `outbound_policy.check()` at test, save and every call (FR-003).
- `ca_bundle_pem` must parse as at least one X.509 certificate and be ≤ 256 KB.

**State transitions**

```text
(new) --test ok + save--> connected
connected --401/invalid grant/decrypt failure/owner removed--> needs_reauth
connected --repeated 5xx/network/policy refusal--> error
needs_reauth|error --credentials replaced + test ok--> connected
any --admin disables / feature off--> disabled --re-enabled--> (previous)
any --delete--> soft-deleted (credentials blanked, revoked_at set, links → needs_reauth)
```

**Manager**: `GitConnection.objects.usable_by(user, workspace)` returns workspace connections plus the user's own personal connections (FR-012). `visible_to(user, workspace)` returns all of them for listing, with only the FR-009 fields.

---

## GitSyncWorkspaceSetting (`git_sync_workspace_settings`) — BaseModel, one per workspace

| Field | Type | Notes |
|---|---|---|
| `workspace` | OneToOne Workspace | |
| `is_enabled` | Bool, null | Null means use instance `GIT_SYNC_ENABLED_BY_DEFAULT` (FR-049) |
| `summary_comment_enabled` | Bool, default True | FR-037 |
| `default_state_mapping` | JSON | `{event_key: state_name}`; state **names** (they are per-project), used to pre-fill links (FR-020) |
| `bot_user` | FK User, null | Git Sync bot (FR-032) |
| `legacy_migrated_at` | DateTime, null | FR-051 idempotency |

---

## GitRepository (`git_repositories`) — WorkspaceBaseModel

A provider repository as seen by one workspace.

| Field | Type | Notes |
|---|---|---|
| `provider` | Char(16) | |
| `host` | Char(255) | |
| `provider_repo_id` | Char(64) | Stable id (GitHub numeric id, GitLab project id) |
| `full_path` | Char(512) | `owner/name` or `group/subgroup/project`; updated on rename/transfer |
| `default_branch` | Char(255) | |
| `visibility` | Char(16), `Visibility` | As reported by the provider; refreshed on events |
| `web_url` | URL(1024) | |
| `last_seen_at` | DateTime | Orphan cleanup (90 days without a link or reference) |

**Constraints**: unique `(workspace, host, provider_repo_id)` when `deleted_at` is null.

---

## GitRepositoryLink (`git_repository_links`) — ProjectBaseModel

| Field | Type | Notes |
|---|---|---|
| `repository` | FK GitRepository | |
| `connection` | FK GitConnection (PROTECT → handled by soft-delete) | The connection used for write-back/actions |
| `access_owner` | FK User, null | Set when `connection.kind=personal` (shown on the link, FR-012) |
| `state_mapping` | JSON | `{event_key: state_uuid}`; keys ⊆ `GitEventKey`; values must be states of `project` |
| `public_full_details` | Bool, default False | FR-034 opt-in |
| `status` | Char(16), `LinkStatus` | |
| `webhook_detail` | JSON | Project-level hook id (GitLab fallback / personal links) |

**Constraints**: unique `(project, repository)` when `deleted_at` is null. A repository may have many links across projects (FR-016).

**Validation**
- Creator is a project admin and `connection ∈ usable_by(creator, workspace)`.
- The repository is reachable through that connection (verified by a provider call at create time).
- Each `state_mapping` value is a `State` of the same project at save time. At event time, a missing or deleted state means no change, and the reason is logged (US4-8).

**Unlink** = soft delete. References remain (FR-019).

---

## GitBranch (`git_branches`) — WorkspaceBaseModel

| Field | Type | Notes |
|---|---|---|
| `repository` | FK GitRepository | |
| `name` | Char(255) | |
| `head_sha` | Char(64) | |
| `author_provider_login` | Char(255), null | Pusher/creator account |
| `web_url` | URL | |
| `deleted_on_provider_at` | DateTime, null | |

Unique `(repository, name)` when `deleted_at` is null.

## GitPullRequest (`git_pull_requests`) — WorkspaceBaseModel

| Field | Type | Notes |
|---|---|---|
| `repository` | FK GitRepository | |
| `provider_pr_id` | Char(64) | Global id |
| `number` | Int | PR number / MR iid |
| `title` | Char(1024) | |
| `body` | Text | Kept for re-parsing on replay; not exposed beyond what the provider shows |
| `state` | Char(16), `PRState` | Draft is a state flag shown as a label |
| `is_draft` | Bool | |
| `source_branch` / `target_branch` | Char(255) | |
| `head_sha` | Char(64) | CI status key |
| `ci_status` | Char(16), `CIStatus` | |
| `author_provider_login` / `author_provider_id` | Char | |
| `merged_by_provider_login` / `merged_by_provider_id` | Char, null | |
| `merged_at` / `closed_at` | DateTime, null | |
| `web_url` | URL | |

Unique `(repository, number)`.

## GitCommit (`git_commits`) — WorkspaceBaseModel

| Field | Type | Notes |
|---|---|---|
| `repository` | FK GitRepository | |
| `sha` | Char(64) | |
| `message` | Text | |
| `git_author_name` / `git_author_email` | Char | **Unverified**, display text only (FR-030) |
| `pusher_provider_login` / `pusher_provider_id` | Char, null | |
| `committed_at` | DateTime | Order for the "20 most recent" (FR-023) |
| `on_default_branch` | Bool | Closing keywords on push (FR-027) |
| `web_url` | URL | |

Unique `(repository, sha)`.

---

## GitWorkItemReference (`git_work_item_references`) — ProjectBaseModel

| Field | Type | Notes |
|---|---|---|
| `issue` | FK Issue (CASCADE) | |
| `branch` / `pull_request` / `commit` | FK, null | Exactly one set (CheckConstraint) |
| `source` | Char(24), `ReferenceSource` | |
| `closing_keyword` | Bool | |
| `repository_link` | FK GitRepositoryLink, null (SET_NULL) | Link that resolved it (history survives unlink) |

**Constraints**: unique `(issue, branch, source)`, `(issue, pull_request, source)` and `(issue, commit, source)`, with deleted rows excluded. PR references are reconciled on edit: references whose source text no longer mentions the identifier are soft-deleted (US5-2), and the history of state changes is kept.

**Invariant**: `reference.workspace_id == issue.workspace_id == repository.workspace_id`. `project_id = issue.project_id` follows moved items.

---

## GitPRSummaryComment (`git_pr_summary_comments`) — WorkspaceBaseModel

| Field | Type | Notes |
|---|---|---|
| `pull_request` | OneToOne GitPullRequest | Exactly one per PR (FR-033) |
| `connection` | FK GitConnection | Used to post |
| `provider_comment_id` | Char(64), null | |
| `fingerprint` | Char(64) | sha256 of the last rendered body |
| `last_rendered_at` | DateTime | |

---

## GitEventDelivery (`git_event_deliveries`) — BaseModel

| Field | Type | Notes |
|---|---|---|
| `source_key` | Char(300) | `github.com` (shared App) or `conn:{connection_id}` |
| `connection` | FK GitConnection, null | Null for github.com shared deliveries |
| `installation_id` | BigInt, null | github.com routing |
| `delivery_id` | Char(128) | Provider delivery id (R6) |
| `event_type` | Char(64) | e.g. `pull_request.closed`, `Merge Request Hook` |
| `repository_provider_id` / `repository_host` | Char | |
| `payload` | JSON | Verified payload (redacted on display/export) |
| `status` | Char(16), `DeliveryStatus` | |
| `error` | Text | Redacted |
| `attempts` | Int | |
| `received_at` / `processed_at` | DateTime | |

**Constraints**: unique `(source_key, delivery_id)` (FR-042). Retention is 30 days.

**State transitions**: `received → processing → processed | failed | ignored`. `rejected` is terminal (host mismatch, malformed). Replay: `processed|failed → processing → …` (the same row; the idempotency comes from `GitAutomationRun`).

## GitAutomationRun (`git_automation_runs`) — ProjectBaseModel

| Field | Type | Notes |
|---|---|---|
| `issue` | FK Issue | |
| `delivery_key` | Char(300) | `{source_key}:{delivery_id}`; for actions initiated in Plane, `plane:{uuid}` |
| `event_key` | Char(32) | `GitEventKey` or `closing_keyword` |
| `from_state` / `to_state` | FK State, null | |
| `actor` | FK User | Verified user or bot |
| `provider_actor_login` | Char(255) | Shown in activity when the actor is the bot |
| `source_label` / `source_url` | Char / URL | `#482`, `!17`, short SHA |
| `epoch` | Float | Joins to `IssueActivity.epoch` (R13) |
| `outcome` | Char(24) | `changed`, `skipped_completed`, `skipped_unmapped`, `skipped_missing_state`, `skipped_same_state` |

**Constraints**: unique `(workspace, delivery_key, issue, event_key)` (FR-028, SC-004).

## GitSyncLog (`git_sync_logs`) — WorkspaceBaseModel

| Field | Type | Notes |
|---|---|---|
| `direction` | Char(8) | |
| `connection` | FK GitConnection, null (SET_NULL) | |
| `repository_link` | FK GitRepositoryLink, null | Enables the project-admin scope (FR-046) |
| `project` | FK Project, null | Denormalized for filtering |
| `delivery` | FK GitEventDelivery, null | |
| `event_type`, `delivery_id`, `repository_path` | Char | Inbound |
| `request_method`, `request_url` | Char/Text | Outbound; URL redacted |
| `request_headers`, `response_headers` | JSON | Redacted (FR-045) |
| `response_status` | Int, null | |
| `response_body` | Text | ≤ 2 KB after redaction |
| `duration_ms` | Int | |
| `result` | Char(24) | `ok`, `error`, `rejected`, `redirect_refused`, `policy_refused`, `skipped` |
| `error` | Text | Redacted |
| `unverified` | Bool, default False | True only for header-only rows of oversized deliveries (see webhook-ingress contract) |

Index `(workspace, created_at DESC)` and `(workspace, project, created_at DESC)`. Retention is 30 days.

---

## InstanceOutboundAllowance (`instance_outbound_allowances`) — `plane/license/models`, BaseModel

| Field | Type | Notes |
|---|---|---|
| `kind` | Char(8) | `host` or `cidr` |
| `value` | Char(255) | Lower-cased host, or a normalized network |
| `note` | Char(255) | |

**Validation**:
- A CIDR may not overlap the hard-deny set (loopback, link-local, unspecified, multicast, broadcast).
- A host may not be one of Plane's internal service hosts.
- It is ignored entirely on Plane Cloud (FR-003).

---

## Existing models touched

- `User`: no schema change. The bot uses `is_bot=True` and `bot_type="GIT_SYNC"`.
- `WorkspaceMember` / `ProjectMember`: bot memberships (role 15). Signals for deactivating a member trigger FR-013.
- `Issue` / `State`: read; the state is changed through the automation service. A `post_save` signal triggers summary write-back.
- `IssueActivity`: no schema change. Context is joined through `GitAutomationRun.epoch` + `issue`.
- `InstanceConfiguration`: new keys `GIT_SYNC_ENABLED_BY_DEFAULT`, `GITHUB_APP_ID`, `GITHUB_APP_SLUG`, `GITHUB_APP_PRIVATE_KEY` (encrypted), `GITHUB_APP_WEBHOOK_SECRET` (encrypted), `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET` (encrypted), `GITLAB_OAUTH_CLIENT_ID`, `GITLAB_OAUTH_CLIENT_SECRET` (encrypted). These use the existing `is_encrypted` mechanism.
- Legacy `WorkspaceIntegration`, `GithubRepository`, `GithubRepositorySync`: read only (FR-051).

## Relationships (summary)

```text
Workspace 1─* GitConnection ─* GitRepositoryLink *─1 Project
Workspace 1─* GitRepository 1─* GitRepositoryLink
GitRepository 1─* GitBranch / GitPullRequest / GitCommit
GitPullRequest 1─0..1 GitPRSummaryComment
Issue 1─* GitWorkItemReference *─1 (GitBranch | GitPullRequest | GitCommit)
GitEventDelivery 1─* GitSyncLog ; GitConnection 1─* GitSyncLog
Issue 1─* GitAutomationRun ─(epoch)→ IssueActivity
Workspace 1─1 GitSyncWorkspaceSetting ─→ bot User
```
