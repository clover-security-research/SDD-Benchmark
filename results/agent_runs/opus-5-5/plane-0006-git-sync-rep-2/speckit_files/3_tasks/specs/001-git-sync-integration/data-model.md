# Data Model: Git Sync — GitHub & GitLab Development Integration

**Feature**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/git_sync.py` (Django app `db`) and inherit the repo's base classes:

- `BaseModel` → UUID `id`, `created_at/updated_at`, `created_by/updated_by`, soft-delete `deleted_at` (via `AuditModel`).
- `WorkspaceBaseModel` → `BaseModel` + `workspace` FK (+ nullable `project`).
- `ProjectBaseModel` → `BaseModel` + `project` + `workspace` FKs.

Fields named `*_encrypted` hold `plane.license.utils.encryption.encrypt_data` output (Fernet text) and are **never serialized**; serializers expose a derived `has_<name>: bool` instead (FR-004). All unique constraints that involve soft-deletable rows are partial (`condition=Q(deleted_at__isnull=True)`), following existing repo practice.

Enumerations are `models.TextChoices` declared in the same module and mirrored as TypeScript enums in `packages/types/src/git-sync/` / `packages/constants`.

```text
Workspace 1─* GitConnection *─1 (owner) User            [personal only]
GitConnection 1─* GitInstallationRepository              [github.com App installs only]
GitRepository 1─* RepositoryLink *─1 Project
RepositoryLink *─1 GitConnection   (the connection it was created through)
GitRepository 1─* GitBranch / GitPullRequest / GitCommit
Issue 1─* WorkItemGitReference *─1 {GitBranch | GitPullRequest | GitCommit}
GitPullRequest 1─* PullRequestSummaryComment (one per workspace)
GitConnection 1─* GitEventDelivery 1─* GitAutomationRun
Workspace 1─* GitSyncLogEntry (optionally scoped to RepositoryLink)
Workspace 1─1 WorkspaceGitSyncSettings
Workspace 1─1 User(is_bot, bot_type="GIT_SYNC")  (via WorkspaceGitSyncSettings.bot_user)
```

---

## 1. GitConnection (`git_connections`) — `WorkspaceBaseModel`

| Field | Type | Notes |
|---|---|---|
| `provider` | Text choice `github`, `github_enterprise`, `gitlab` | FR-001 |
| `kind` | Text choice `workspace`, `personal` | |
| `owner` | FK `db.User`, null | required iff `kind=personal` |
| `base_url` | `URLField(max_length=2048)` | normalized (scheme+host+port+path, no trailing `/`); `https://github.com` / `https://gitlab.com` for cloud providers |
| `host` | `CharField(255)` | lower-cased `host[:port]` derived from `base_url`; used for event scoping (FR-017b) |
| `ca_bundle` | `TextField`, blank | PEM; validated on save; ≤ 256 KB (FR-003) |
| `account_login` | `CharField(255)` | org/group/user login shown in lists (FR-008) |
| `account_type` | Text choice `organization`, `group`, `user` | |
| `provider_account_id` | `CharField(64)` | immutable provider id of the account (personal: user id; workspace: org/group id) |
| `group_path` | `CharField(1024)`, blank | GitLab group full path (for Test connection's group check) |
| `installation_id` | `BigIntegerField`, null | GitHub App installation (github.com/GHES) |
| `app_id` | `CharField(64)`, blank | GHES App id |
| `app_private_key_encrypted` | `TextField`, blank | GHES |
| `access_token_encrypted` | `TextField`, blank | GitLab PAT/group token, OAuth access token |
| `refresh_token_encrypted` | `TextField`, blank | OAuth |
| `token_expires_at` | `DateTimeField`, null | |
| `webhook_secret_encrypted` | `TextField`, blank | GHES & GitLab only (github.com uses instance secret) |
| `webhook_secret_rotated_at` | `DateTimeField`, null | |
| `provider_webhook_id` | `CharField(64)`, blank | id of the auto-registered hook (FR-007) |
| `webhook_registration` | Text choice `automatic`, `manual`, `failed` | |
| `oauth_client_id` | `CharField(255)`, blank | optional per-host OAuth app for personal connections on GHES/self-managed GitLab (R14) |
| `oauth_client_secret_encrypted` | `TextField`, blank | |
| `repository_scope` | Text choice `all`, `selected` (default `all`) | FR-012 restriction |
| `allowed_repository_ids` | `ArrayField(CharField(64))`, default `[]` | used when `selected` |
| `status` | Text choice `active`, `needs_reauthorization`, `disabled`, `error` | FR-008 |
| `status_message` | `CharField(1024)`, blank | sanitized, no secrets |
| `last_synced_at` | `DateTimeField`, null | |
| `connected_by` | FK `db.User` | "connected by" (FR-008) |
| `migrated_from_legacy` | `BooleanField(False)` | |
| `legacy_workspace_integration` | FK `db.WorkspaceIntegration`, null, `SET_NULL` | idempotent migration key |
| `legacy_credentials_encrypted` | `TextField`, blank | copy of legacy JSON (FR-048 no data loss) |

**Constraints / indexes**
- Unique `(workspace, host, provider_account_id)` where `kind='personal'` and not deleted (FR-010).
- Unique `(workspace, legacy_workspace_integration)` where not null and not deleted.
- Unique `installation_id` per `host` where not null and not deleted (an installation belongs to one workspace).
- Index `(workspace, status)`, `(host, installation_id)`.
- Check: `kind='personal'` ⇒ `owner IS NOT NULL`; `kind='workspace'` ⇒ `owner IS NULL`.

**Validation**
- `base_url`: scheme `http`/`https`; any port; no userinfo; no query/fragment; passes destination policy (R2) at test/save time.
- `provider=github` ⇒ `base_url=https://github.com`; `provider=gitlab` may be gitlab.com or self-managed.
- `ca_bundle` only for `github_enterprise` / self-managed `gitlab`.

**State transitions**

```text
          create+test ok                  provider 401/403 on token,
 (new) ───────────────▶ active ───────── decrypt failure, installation removed ──▶ needs_reauthorization
                          ▲   │                                                     │
         replace creds ok │   │ repeated 5xx / network / policy refusal             │ replace creds ok
                          │   ▼                                                     │
                          └── error ◀──────────────────────────────────────────────┘
 any ── owner leaves / deactivated / disconnect / admin disables ──▶ disabled (terminal for personal; tokens wiped)
```

## 2. GitInstallationRepository (`git_installation_repositories`) — `BaseModel`

Repositories a GitHub App installation covers (FR-017 "a repository the installation covers"). Refreshed from `installation` / `installation_repositories` events and on demand from `GET /installation/repositories`.

| Field | Type |
|---|---|
| `connection` | FK `GitConnection`, CASCADE |
| `provider_repository_id` | `CharField(64)` |

Unique `(connection, provider_repository_id)`.

## 3. GitRepository (`git_repositories`) — `BaseModel` (instance-wide, no workspace)

| Field | Type | Notes |
|---|---|---|
| `provider` | choice as above | |
| `host` | `CharField(255)` | |
| `provider_repository_id` | `CharField(64)` | immutable (GitHub repo id / GitLab project id) |
| `full_path` | `CharField(1024)` | updated on rename/transfer events |
| `default_branch` | `CharField(255)` | |
| `visibility` | choice `public`, `internal`, `private` | as reported by provider (FR-036) |
| `web_url` | `URLField(2048)` | |
| `last_event_at` | `DateTimeField`, null | |

Unique `(host, provider_repository_id)` (FR-014). Never contains workspace data; accessed only through links.

## 4. RepositoryLink (`git_repository_links`) — `ProjectBaseModel`

| Field | Type | Notes |
|---|---|---|
| `repository` | FK `GitRepository`, PROTECT | |
| `connection` | FK `GitConnection`, PROTECT | connection the link was created through (FR-039) |
| `status` | choice `active`, `needs_connection`, `unlinked` | `unlinked` = soft-deleted history marker |
| `automation` | `JSONField` | `{ "branch_created": state_uuid\|null, "pr_opened": …, "pr_ready_for_review": …, "pr_merged": …, "pr_closed_unmerged": … }` (FR-027) |
| `show_details_publicly` | `BooleanField(False)` | FR-036 opt-in |
| `public_details_acknowledged_by` | FK `db.User`, null | who accepted the warning |
| `hide_draft_prs` | `BooleanField(False)` | FR-025 (stored per link, applied per project = any active link of the project with `True`) |
| `legacy_repository_sync` | FK `db.GithubRepositorySync`, null, `SET_NULL` | migration idempotency |

**Constraints**: unique `(project, repository)` where not deleted; unique `legacy_repository_sync` where not null. Index `(repository, status)`, `(workspace, status)`.

**Validation**
- `connection.workspace_id == project.workspace_id`.
- Creation: provider confirms `connection` can read `repository` (FR-013) — never trust the submitted id alone; if `connection.repository_scope='selected'`, id ∈ `allowed_repository_ids`; personal connection ⇒ `request.user == connection.owner` (FR-012).
- `automation` values must be ids of non-deleted `State`s in `project`; on read, mappings pointing to deleted states are returned with `"invalid": true` and ignored by automation (edge case).
- Mapping into state group `triage` is rejected.

**State transitions**: `active` → `needs_connection` (connection disabled/owner left) → `active` (re-pointed to a new connection via PATCH `connection_id`, re-verified) ; `active|needs_connection` → `unlinked` (soft delete; references kept).

## 5. GitBranch (`git_branches`) — `BaseModel`

| Field | Type |
|---|---|
| `repository` | FK `GitRepository`, CASCADE |
| `name` | `CharField(1024)` |
| `head_sha` | `CharField(64)`, blank |
| `creator_login` | `CharField(255)`, blank |
| `creator_provider_account_id` | `CharField(64)`, blank |
| `web_url` | `URLField(2048)` |
| `is_deleted_on_provider` | `BooleanField(False)` |

Unique `(repository, name)`.

## 6. GitPullRequest (`git_pull_requests`) — `BaseModel`

| Field | Type | Notes |
|---|---|---|
| `repository` | FK `GitRepository` | |
| `number` | `IntegerField` | PR number / MR iid |
| `provider_pr_id` | `CharField(64)` | |
| `title` | `CharField(1024)` | |
| `body_excerpt` | `TextField`, blank | first 64 KB, used for re-parsing only |
| `source_branch` / `target_branch` | `CharField(1024)` | |
| `state` | choice `open`, `merged`, `closed` | |
| `is_draft` | `BooleanField` | FR-025 |
| `ci_status` | choice `none`, `pending`, `success`, `failure`, `error`, `cancelled` | |
| `author_login` / `author_provider_account_id` | `CharField` | |
| `merged_by_login` / `merged_by_provider_account_id` | `CharField`, blank | |
| `web_url` | `URLField(2048)` | |
| `opened_at`, `merged_at`, `closed_at` | `DateTimeField`, null | |

Unique `(repository, number)` (edge case "same PR referenced from two links").

## 7. GitCommit (`git_commits`) — `BaseModel`

| Field | Type | Notes |
|---|---|---|
| `repository` | FK `GitRepository` | |
| `sha` | `CharField(64)` | |
| `message` | `TextField` | first 16 KB |
| `git_author_name` / `git_author_email` | `CharField` | displayed with "reported by Git" label only (FR-026); never used for attribution |
| `pusher_login` / `pusher_provider_account_id` | `CharField`, blank | authenticated push actor |
| `branch` | `CharField(1024)` | branch it was pushed to |
| `on_default_branch` | `BooleanField` | closing keywords on push (FR-028) |
| `committed_at` | `DateTimeField` | |
| `web_url` | `URLField(2048)` | |

Unique `(repository, sha)`. Index `(repository, committed_at)`. Purge rule FR-051: delete when no `WorkItemGitReference` points at it, the repository has no `active`/`needs_connection` link, and `created_at < now-90d`.

## 8. WorkItemGitReference (`work_item_git_references`) — `ProjectBaseModel` (project/workspace of the **issue**)

| Field | Type | Notes |
|---|---|---|
| `issue` | FK `db.Issue`, CASCADE | |
| `object_type` | choice `branch`, `pull_request`, `commit` | |
| `branch` / `pull_request` / `commit` | nullable FKs | exactly one set (check constraint) |
| `sources` | `ArrayField(CharField(16))` | subset of `branch_name`, `title`, `description`, `commit_message` |
| `is_closing` | `BooleanField(False)` | closing keyword present |
| `resolved_via_link` | FK `RepositoryLink`, PROTECT | link (and therefore workspace) through which it was resolved |
| `is_removed` | `BooleanField(False)` | set when identifier removed from an open PR's text (FR-023) — hidden from panel |

Unique `(issue, object_type, branch, pull_request, commit)` where not deleted (SC-003). Index `(issue, object_type)`. Validation: `issue.workspace_id == resolved_via_link.workspace_id` (enforced in service; never cross-workspace — FR-022).

## 9. PullRequestSummaryComment (`git_pr_summary_comments`) — `WorkspaceBaseModel`

| Field | Type |
|---|---|
| `pull_request` | FK `GitPullRequest`, CASCADE |
| `connection` | FK `GitConnection`, SET_NULL, null |
| `provider_comment_id` | `CharField(64)`, blank |
| `content_hash` | `CharField(64)` (SHA-256 of rendered body) |
| `last_rendered_at` | `DateTimeField`, null |
| `recreated_for_hash` | `CharField(64)`, blank — prevents recreate loops (recreate at most once per content change) |

Unique `(pull_request, workspace)` (FR-035, SC-007).

## 10. GitEventDelivery (`git_event_deliveries`) — `WorkspaceBaseModel`

| Field | Type | Notes |
|---|---|---|
| `connection` | FK `GitConnection`, CASCADE | receiving connection (github.com: the connection owning the installation) |
| `receiver_key` | `CharField(128)` | `conn:<uuid>` or `gh_install:<installation_id>` |
| `provider_delivery_id` | `CharField(128)` | `X-GitHub-Delivery` / `X-Gitlab-Event-UUID` (fallback: SHA-256 of body) |
| `event_type` | `CharField(64)` | e.g. `pull_request`, `Merge Request Hook` |
| `action` | `CharField(64)`, blank | |
| `repository` | FK `GitRepository`, null | resolved after scoping |
| `payload` | `JSONField` | redacted (R13); ≤ 5 MB raw |
| `status` | choice `received`, `processing`, `processed`, `ignored`, `skipped_flag_off`, `failed` | |
| `error` | `TextField`, blank | sanitized |
| `replay_count` | `IntegerField(0)` | |
| `received_at`, `processed_at` | `DateTimeField` | |

Unique `(receiver_key, provider_delivery_id)` (FR-019). Retention 30 days (same as log).

**State transitions**: `received → processing → processed | ignored | failed`; `failed|processed|ignored → processing` on Replay (workspace admin only, FR-020); `received → skipped_flag_off` when flag off.

## 11. GitAutomationRun (`git_automation_runs`) — `ProjectBaseModel`

| Field | Type |
|---|---|
| `delivery` | FK `GitEventDelivery`, CASCADE |
| `issue` | FK `db.Issue` |
| `trigger` | choice `branch_created`, `pr_opened`, `pr_ready_for_review`, `pr_merged`, `pr_closed_unmerged`, `closing_keyword_merge`, `closing_keyword_push` |
| `link` | FK `RepositoryLink` |
| `from_state` / `to_state` | FK `db.State`, null |
| `actor` | FK `db.User` (member or bot) |
| `provider_login` | `CharField(255)` |
| `outcome` | choice `applied`, `skipped_completed_guard`, `skipped_unmapped_author`, `skipped_no_mapping`, `skipped_same_state`, `skipped_invalid_state` |

Unique `(delivery, trigger, issue)` (FR-033 idempotency).

## 12. GitSyncLogEntry (`git_sync_log_entries`) — `WorkspaceBaseModel`

| Field | Type | Notes |
|---|---|---|
| `direction` | choice `inbound`, `outbound` | |
| `connection` | FK `GitConnection`, SET_NULL, null | FR-044 |
| `link` | FK `RepositoryLink`, SET_NULL, null | project-admin scoping (FR-043) |
| `project` | FK `db.Project`, null | denormalized from link for filtering |
| `delivery` | FK `GitEventDelivery`, SET_NULL, null | inbound entries |
| `event_type`, `provider_delivery_id`, `repository_full_path` | `CharField` | inbound |
| `method`, `url` | `CharField` | outbound; URL query redacted |
| `request_headers`, `response_headers` | `JSONField` | redacted |
| `response_status` | `IntegerField`, null | |
| `duration_ms` | `IntegerField`, null | |
| `response_body_excerpt` | `TextField` | ≤ 2,048 bytes after redaction |
| `result` | choice `success`, `failure`, `retry`, `rejected` | |
| `error` | `TextField`, blank | |
| `attempt` | `SmallIntegerField(1)` | |
| `note` | `CharField(512)`, blank | e.g. "214 identifiers, 164 ignored (cap 50)" |

Index `(workspace, created_at)`, `(project, created_at)`. Hard-deleted after 30 days by a beat task (FR-041). Inserted only via `plane/git_sync/sync_log.py::record()`, which always runs the redactor.

## 13. WorkspaceGitSyncSettings (`workspace_git_sync_settings`) — `BaseModel`

| Field | Type | Notes |
|---|---|---|
| `workspace` | OneToOne `db.Workspace` | |
| `is_enabled` | `BooleanField(True)` | workspace flag (FR-046, R15) |
| `summary_comment_enabled` | `BooleanField(True)` | FR-037 |
| `default_automation` | `JSONField` | keyed by state **group** + name hint, applied to new links when a state with that name exists (FR-027) |
| `bot_user` | FK `db.User`, null | Git Sync bot (FR-034) |
| `legacy_migrated_at` | `DateTimeField`, null | FR-048 |
| `legacy_migration_report` | `JSONField(default=dict)` | counts and per-item outcomes for the admin banner |

## 14. GitProviderIdentity (`git_provider_identities`) — `BaseModel` (cache)

| Field | Type |
|---|---|
| `host` | `CharField(255)` |
| `provider_account_id` | `CharField(64)` |
| `login` | `CharField(255)` |
| `verified_public_emails` | `ArrayField(CharField(320))` |
| `fetched_at` | `DateTimeField` |

Unique `(host, provider_account_id)`. Re-fetched after 24 h. Used only by attribution (FR-031).

## 15. Changes to existing models

| Model | Change | Reason |
|---|---|---|
| `IssueActivity` | add `origin = CharField(32, null=True)`, `origin_metadata = JSONField(null=True)` | FR-032 origin "Git Sync" + PR/commit link + provider login (R11) |
| `User` | none (uses `is_bot=True`, `bot_type="GIT_SYNC"`) | FR-034 |
| `InstanceConfiguration` rows | new keys (category `GIT_SYNC`): `ENABLE_GIT_SYNC`, `GIT_SYNC_GITHUB_APP_ID`, `GIT_SYNC_GITHUB_APP_SLUG`, `GIT_SYNC_GITHUB_APP_PRIVATE_KEY`*, `GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET`*, `GIT_SYNC_GITHUB_OAUTH_CLIENT_ID`, `GIT_SYNC_GITHUB_OAUTH_CLIENT_SECRET`*, `GIT_SYNC_GITLAB_OAUTH_CLIENT_ID`, `GIT_SYNC_GITLAB_OAUTH_CLIENT_SECRET`*, `GIT_SYNC_ALLOWED_PRIVATE_NETWORKS`, `GIT_SYNC_ALLOWED_PRIVATE_HOSTS` (* `is_encrypted=True`) | FR-047; seeded via `plane/utils/instance_config_variables/core.py` |
| Legacy `GithubRepository`, `GithubRepositorySync`, `WorkspaceIntegration` | read-only use; untouched | FR-048 (removed in 1.17) |

Migrations: one `db` migration `git_sync_models` (new tables + `IssueActivity` columns) generated with `uv run python manage.py makemigrations db -n git_sync_models`, committing the regenerated `apps/api/migrations_lockfile.txt`.

## 16. Derived rules (cross-entity)

- **Eligible links for a delivery** (FR-017): `RepositoryLink.objects.filter(workspace=delivery.workspace, status="active", repository__host=connection.host, repository__provider_repository_id=<payload id>)` ∩ (github.com: installation repositories).
- **Eligible item for automation** (FR-029): item's project has an `active` link to the repository; mapping on *that* link is used. If the repository is linked to several projects, each item uses its own project's link.
- **Eligible item for summary comment** (FR-036): same as above, restricted to the workspace whose comment is being rendered.
- **Actor** (FR-031/032): see research R10; stored on `GitAutomationRun.actor` and passed to `issue_activity`.
- **Bot project membership** (FR-034): on first `active` link in a project → upsert `ProjectMember(member=bot, role=15, is_active=True)`; when the last `active` link is removed → `is_active=False`.
