# Data Model: Git Sync

**Feature**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All models live in `apps/api/plane/db/models/git_sync.py` and inherit `BaseModel` (UUID `id`, `created_at/updated_at`, `created_by/updated_by`, soft-delete `deleted_at`) or `ProjectBaseModel` (adds `workspace`, `project`). Uniqueness constraints that must survive soft delete use `UniqueConstraint(..., condition=Q(deleted_at__isnull=True))`, as elsewhere in `db/models`.

Scoping rule (research R4): every Git object is reachable only through **one** `GitConnection`, which belongs to exactly one workspace. Nothing is shared across workspaces or connections.

```text
Workspace ─┬─< GitConnection (workspace | personal[owner]) ─< GitRepository ─┬─< GitBranch
           │          │                                                     ├─< GitPullRequest ─< GitPullRequestComment(1)
           │          │                                                     ├─< GitCommit
           │          └─< GitSyncDelivery                                   └─< GitRepositoryLink >─ Project
           ├── GitSyncWorkspaceSettings (1)                                         │
           └── User(is_bot, bot_type=GIT_SYNC) (1)                                  ├─< GitWorkItemReference >─ Issue
                                                                                    └─< GitAutomationEvent
GitSyncLogEntry ── connection, link?, delivery?
```

---

## GitConnection (`git_connections`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | CASCADE |
| kind | char(16) | `workspace` \| `personal` |
| owner | FK User, null | required iff `kind=personal`; CASCADE |
| provider | char(24) | `github_cloud` \| `github_enterprise` \| `gitlab_cloud` \| `gitlab_self_managed` |
| base_url | text | normalized origin + optional path prefix; fixed `https://api.github.com` / `https://gitlab.com` for cloud providers; `http`/`https`, any host/port (FR-003) |
| credential_origin | char(512) | derived `scheme://host:port` of `base_url`; credentials only sent here (FR-007) |
| account_login | char(255) | org/group/user login shown in UI |
| provider_account_id | char(64) | GitHub org/user id, GitLab group/user id |
| installation_id | bigint, null | GitHub App installation (github_cloud / github_enterprise) |
| app_id | bigint, null | GHES App id |
| gitlab_group_id | bigint, null | group token target |
| token_encrypted | text | PAT / group token / OAuth access token |
| token_updated_at | datetime, null | |
| refresh_token_encrypted | text | OAuth refresh token |
| refresh_token_updated_at | datetime, null | |
| token_expires_at | datetime, null | |
| private_key_encrypted | text | GHES App private key (PEM) |
| private_key_updated_at | datetime, null | |
| oauth_client_id | char(255) | GHES App / self-managed GitLab OAuth app (enables personal connections to that host) |
| oauth_client_secret_encrypted | text | |
| oauth_client_secret_updated_at | datetime, null | |
| webhook_secret_encrypted | text | GHES/GitLab/personal; empty for github_cloud (instance secret used) |
| webhook_secret_updated_at | datetime, null | |
| webhook_token | char(64), unique | random URL token for `/api/git-sync/hooks/c/<token>/`; null for github_cloud workspace connections |
| webhook_registered | bool | auto-registration succeeded |
| ca_bundle_pem | text | public certificates only (not secret) |
| scopes | JSON list | scopes granted (personal OAuth) |
| status | char(32) | see state machine |
| status_reason | char(255) | short, credential-free |
| consecutive_failures | int | drives `degraded` |
| last_synced_at | datetime, null | |
| migrated_from | UUID, null | legacy `WorkspaceIntegration.id` (unique per workspace when set) |

**Constraints**
- `CHECK (kind='personal') = (owner IS NOT NULL)`.
- Unique `(workspace, provider, base_url, provider_account_id, kind, owner)` where not deleted.
- Unique `(workspace, migrated_from)` where not null.

**Validation**
- `base_url` parsed with `urlsplit`; scheme ∈ {http, https}; no userinfo; no fragment/query; host required. Address policy (research R2) applied at test/save **and** at every request.
- `ca_bundle_pem` must parse as ≥1 X.509 certificate; ≤ 256 KB.
- Secrets never leave the model through serializers (allow-list; see [contracts/app-api.md](./contracts/app-api.md)).

**Manager**: `GitConnection.objects.usable_by(user, workspace)` → workspace connections (caller is active workspace member) ∪ personal connections with `owner=user`.

**State machine (`status`)**

```text
            create/test ok
  (new) ───────────────────▶ connected ◀──────────────┐
                               │   │ 5 failures/10min  │ success
                               │   └──────────▶ degraded
                  401/revoked  ▼                       │ 401
              needs_reauthorization ◀──────────────────┘
                               │ re-authorize ok → connected
     remove / owner leaves     ▼
  any ─────────────────────▶ disconnected (soft-deleted, credentials wiped)
```

## GitSyncWorkspaceSettings (`git_sync_workspace_settings`)

| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne Workspace | |
| is_enabled | bool | default `settings.GIT_SYNC_ENABLED_BY_DEFAULT` (FR-046) |
| summary_comment_enabled | bool | default `True` (FR-038) |
| default_state_mappings | JSON | `{trigger: null}` defaults copied to new links; only trigger names, values resolved per project by state *group* |
| legacy_migrated_at | datetime, null | FR-047 guard |
| bot_user | FK User, null | the workspace's Git Sync bot |

## GitRepository (`git_repositories`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | denormalized from connection for filtering |
| connection | FK GitConnection | CASCADE |
| provider_repository_id | char(64) | GitHub repo id / GitLab project id |
| full_path | char(512) | `owner/name` / `group/sub/name`, updated on rename/transfer |
| default_branch | char(255) | |
| visibility | char(16) | `public` \| `internal` \| `private` — as reported, refreshed on each delivery |
| web_url | text | |
| last_seen_at | datetime | |
| unlinked_at | datetime, null | set when last active link removed; purge after 90 days (spec OQ4) |

Unique `(connection, provider_repository_id)` where not deleted.

## GitRepositoryLink (`git_repository_links`) — `ProjectBaseModel`

| Field | Type | Notes |
|---|---|---|
| repository | FK GitRepository | |
| connection | FK GitConnection | the connection it was linked through (equals `repository.connection`; kept for re-pointing, FR-013) |
| status | char(24) | `active` \| `needs_connection` |
| state_on_branch_created | FK State, null | SET_NULL |
| state_on_pr_opened | FK State, null | |
| state_on_pr_ready | FK State, null | |
| state_on_pr_merged | FK State, null | |
| state_on_pr_closed | FK State, null | |
| publish_details_on_public_repos | bool | default `False` (FR-037) |
| provider_hook_id | char(64) | per-repo webhook registered at link time, if any |

**Constraints / validation**
- Unique `(project, repository)` where not deleted.
- Every `state_on_*` must belong to `project` (serializer check).
- On create: `connection ∈ usable_by(request.user)`; for personal connections `connection.owner == request.user`; caller is project admin (or workspace admin who is a project member, FR-018); provider confirms access to the repository via the connection (`GET /repos/{id}` / `GET /projects/:id`) (FR-015).
- Unlink = soft delete; references remain (FR-017).
- Re-pointing (`needs_connection` → `active`) requires the same provider-access verification with the new connection and re-creates `GitRepository` under that connection with the same `provider_repository_id`, moving the link.

## GitBranch (`git_branches`)

`repository` FK, `name` char(255), `head_sha` char(64), `created_by_login` char(255), `web_url`, `deleted_at_provider` datetime null. Unique `(repository, name)` where not deleted.

## GitPullRequest (`git_pull_requests`)

| Field | Type | Notes |
|---|---|---|
| repository | FK | |
| provider_pr_id | char(64) | |
| number | int | PR number / MR iid |
| title | text | |
| body_excerpt | text | first 4 KB (used for reference re-parse only) |
| state | char(16) | `open` \| `merged` \| `closed` |
| is_draft | bool | |
| source_branch, target_branch | char(255) | |
| author_login | char(255) | |
| author_provider_id | char(64) | |
| ci_status | char(16) | `pending` \| `success` \| `failure` \| `none` |
| web_url | text | |
| merged_at, closed_at | datetime null | |
| provider_updated_at | datetime | ignore deliveries older than this (out-of-order safety) |

Unique `(repository, number)`.

## GitCommit (`git_commits`)

`repository` FK, `sha` char(64), `message` text (≤ 8 KB), `author_name`, `author_email_display` (display-only metadata, FR-030), `author_login` (only when provider-verified), `is_verified` bool, `committed_at`, `web_url`, `branch_names` JSON list. Unique `(repository, sha)`. Panel shows the last 20 per item (FR-021).

## GitWorkItemReference (`git_work_item_references`) — `ProjectBaseModel`

| Field | Type | Notes |
|---|---|---|
| link | FK GitRepositoryLink | the link the event was processed for |
| issue | FK Issue | CASCADE (deleted items drop out, edge case) |
| object_type | char(12) | `branch` \| `pull_request` \| `commit` |
| branch / pull_request / commit | FK null | exactly one set (CHECK) |
| found_in | char(16) | `branch_name` \| `title` \| `description` \| `commit_message` |
| is_closing | bool | closing keyword present |

Unique `(link, issue, object_type, branch, pull_request, commit)` where not deleted. Reads always join through the issue's visibility check (FR-022).

## GitPullRequestComment (`git_pull_request_comments`)

`pull_request` OneToOne, `connection` FK (writer), `provider_comment_id` char(64), `content_hash` char(64), `last_rendered_at`. One per PR (FR-035).

## GitAutomationEvent (`git_automation_events`) — idempotency ledger

`link` FK, `issue` FK, `trigger` char(24) (`branch_created`, `pr_opened`, `pr_ready`, `pr_merged`, `pr_closed`, `push_closing`), `object_key` char(128) (e.g. `pr:482`, `commit:<sha>`), `from_state` / `to_state` FK null, `actor` FK User, `delivery` FK null, `applied` bool (false if skipped by completed/cancelled rule). Unique `(link, issue, trigger, object_key)` (FR-026, SC-003).

## GitSyncDelivery (`git_sync_deliveries`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK null | null for github.com deliveries until routed |
| connection | FK null | receiving connection (null for github.com App endpoint) |
| scope_key | char(80) | `connection:<uuid>` or `gh-installation:<id>` |
| provider_delivery_id | char(128) | |
| event_type | char(64) | `pull_request`, `push`, `Merge Request Hook`, … |
| payload | JSONB | verified body |
| status | char(16) | `received` → `processing` → `processed` \| `ignored` \| `failed` |
| attempts | int | |
| error | text | credential-free |
| processed_at | datetime null | |

Unique `(scope_key, provider_delivery_id)` (FR-033). Retained 30 days.

## GitSyncLogEntry (`git_sync_log_entries`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| connection | FK null | |
| link | FK null | set when the call/delivery concerns one link (project-admin filtering) |
| repository | FK null | |
| delivery | FK null | for inbound |
| direction | char(8) | `inbound` \| `outbound` |
| method | char(8) | |
| url | text | query credentials redacted |
| request_headers | JSON | redacted |
| response_status | int null | |
| response_headers | JSON | redacted |
| response_excerpt | text | ≤ 2 KB, redacted; empty for credential-issuing endpoints |
| duration_ms | int | |
| result | char(16) | `ok` \| `error` \| `refused` |
| error | text | |

Index `(workspace, created_at)`, `(link, created_at)`. Retained 30 days (FR-043).

## Changes to existing models

- `plane/db/models/user.py` — `BotTypeEnum.GIT_SYNC = "GIT_SYNC"`.
- `IssueActivity` — no schema change; Git Sync rows use `field="git_sync"`, `verb="updated"`, `comment` + `new_value` (PR/commit URL), and `epoch`.
- Legacy `GithubRepository`, `GithubRepositorySync`, `WorkspaceIntegration` — read-only source for migration; unchanged.

## Derived read model: `development` (work item)

Returned by the app and public API ([contracts/app-api.md](./contracts/app-api.md), [contracts/public-api.md](./contracts/public-api.md)):

```json
{
  "branches": [{"name": "...", "repository": "org/repo", "url": "...", "provider": "github_cloud"}],
  "pull_requests": [{"number": 482, "title": "...", "state": "open", "is_draft": false, "author_login": "...", "ci_status": "success", "url": "...", "repository": "org/repo"}],
  "commits": [{"sha": "...", "message": "...", "author_login": null, "author_name": "...", "is_verified": false, "committed_at": "...", "url": "..."}]
}
```

Only references whose `link.workspace` equals the item's workspace (always true by construction) and only for callers who can see the item.
