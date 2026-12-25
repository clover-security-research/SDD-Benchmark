# Phase 1 Data Model: Git Sync

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All models live in `apps/api/plane/db/models/git_sync/` and are exported from `plane/db/models/__init__.py`. They extend `BaseModel` (UUID key, audit fields, soft delete) unless noted. `workspace` is a foreign key on **every** table, and every query filters by it. Unique constraints apply where `deleted_at IS NULL`.

```text
Workspace ─┬─ GitWorkspaceSettings (1:1)
           ├─ GitProviderAccount ── mapped member
           └─ GitConnection ─┬─ GitConnectionSecret
                             ├─ GitEventDelivery / GitProviderCall
                             └─ GitRepository ─┬─ GitRepositoryLink ── Project
                                               ├─ GitBranch ──────┐
                                               ├─ GitPullRequest ─┼─ GitWorkItemReference ── Issue
                                               └─ GitCommit ──────┘
GitPullRequestComment: one per workspace and PR identity
```

## Configuration

### GitWorkspaceSettings (`git_workspace_settings`)

| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne | |
| is_enabled | bool, null | Empty = deployment default (FR-063) |
| is_comment_enabled | bool, default true | FR-051 |
| default_state_mappings | JSON | `{event: {group, name}}`, see [R18](./research.md#r18-defaults-for-new-links) |
| bot_user | FK User, null | Created on first use |
| legacy_migrated_at | datetime, null | FR-065 |

### GitConnection (`git_connections`)

| Field | Type | Notes |
|---|---|---|
| provider | `github` \| `gitlab` | |
| kind | `workspace` \| `personal` | |
| owner | FK User, null, SET_NULL | Required if personal; without an owner it is unusable |
| name | char(255) | |
| base_url | char(1024) | Normalized; no credentials, query or fragment (FR-003) |
| server_key | char(1024), indexed | See [R5](./research.md#r5-data-ownership-and-removal) |
| auth_type | `github_app` \| `gitlab_group_token` \| `gitlab_personal_token` \| `oauth` | |
| account_external_id, account_name, account_type | char | From the provider, never from the request |
| app_id | char, null | GHES only |
| installation_external_id | char, null, indexed | GitHub |
| ca_bundle | text | PEM, public data; validated on save |
| allows_insecure_http | bool, default false | Set only after the warning is accepted |
| repository_access | `all` \| `selected` | No default; the admin must choose (FR-014) |
| status | see below | |
| status_reason | char(100) | Code, not free text |
| webhook_mode | `app` \| `group` \| `project` \| `manual` | |
| webhook_external_id | char, null | For later removal |
| token_expires_at, last_checked_at, last_delivery_at | datetime, null | |

Constraints:
- unique `(workspace, server_key, account_external_id)` where `kind=personal` and not removed (FR-017)
- unique `(workspace, owner, server_key)` where `kind=personal` and not removed
- unique `(workspace, installation_external_id, server_key)` where `kind=workspace`, not removed and not empty

Status:

```text
active ──401 / revoked / expired──► needs_reauth ──new credentials──► active
active ──unreachable, blocked, bad secret──► error ──successful check──► active
any ──removed by admin or owner──► removed (final; secrets deleted)
```

Changing `base_url` requires new credentials in the same request (FR-008).

**`is_usable`** is evaluated on every use: feature enabled, status `active`, secrets readable and, if personal, owner active, an active non-guest workspace member.

### GitConnectionSecret (`git_connection_secrets`)

`connection` FK, `kind` (`access_token`, `refresh_token`, `private_key`, `webhook_secret`, `signing_token`), `encrypted_value` text. Unique `(connection, kind)`. No serializer exists for it. Rows are **hard-deleted** on removal. The app-wide github.com App secrets are instance configuration, not rows here.

### GitConnectionAllowedRepository (`git_connection_allowed_repositories`)

`connection` FK, `external_id`, `full_name`, `shared_by` FK User null, `installation_external_id` null. Unique `(connection, external_id)`.
Holds the selected list for `workspace` connections and the shared repositories for `personal` ones. A personal connection always behaves as `selected`.

### GitProviderAccount (`git_provider_accounts`)

A provider account seen in linked repositories, and its mapping (FR-043, FR-045).

| Field | Type | Notes |
|---|---|---|
| server_key, external_id | char | Unique with workspace |
| username, display_name, avatar_url | char | Display only |
| is_bot | bool | |
| suggested_member, suggestion_reason | FK User null, char | Never used for attribution |
| mapped_member | FK User, null | Confirmed by a workspace admin |
| mapped_by, mapped_at | FK User, datetime, null | |

### GitAuditLog (`git_audit_logs`)

`actor`, `action`, `object_type`, `object_id`, `before` JSON, `after` JSON. Records changes to connections, repository access, sharing, links, public-detail consent and mappings. Never holds secrets. Not subject to the 30-day deletion.

## Repositories

### GitRepository (`git_repositories`)

| Field | Type | Notes |
|---|---|---|
| connection | FK | |
| external_id | char(64) | Unique with connection |
| server_key | char(1024) | Copied, for merging duplicates |
| full_name, name, web_url, default_branch | char | Refreshed from the provider |
| visibility | `private` \| `internal` \| `public` \| `unknown` | Only `private` counts as private |
| access_status | `ok` \| `lost` \| `deleted` | |
| installation_external_id | char, null | Set for shared GitHub repositories |
| webhook_external_id | char, null | Project-level webhook |
| last_checked_at | datetime | 15-minute check |

### GitRepositoryLink (`git_repository_links`)

Extends `ProjectBaseModel`.

| Field | Type | Notes |
|---|---|---|
| repository | FK | Unique with project |
| state_branch_created, state_pr_opened, state_pr_ready, state_pr_merged, state_pr_closed | FK State, null, SET_NULL | Must belong to the link's project |
| needs_attention | char(50) | For example `mapped_state_deleted` |
| allow_outside_contributor_events | bool, default false | FR-040 |
| allow_public_details | bool, default false | FR-048 |
| public_details_confirmed_by, _at | FK User, datetime, null | Required when the above is true |
| show_drafts | bool, default true | FR-034 |
| confirmed_at | datetime, null | Empty on migrated links: no automation or comment |

States are soft-deleted in Plane, so `SET_NULL` alone is not enough: a mapping whose state has `deleted_at` counts as cleared.

**`is_operational`**: not deleted, project not archived, repository `access_status=ok`, connection `is_usable`, and repository allowed under `repository_access` or still shared.

### GitProjectSettings (`git_project_settings`)

`project` OneToOne, `show_unlinked_references` bool, default true (FR-033). Per project rather than per link, because it concerns repositories the project has *not* linked.

## Activity

### GitBranch (`git_branches`)

`repository`, `name` char(255), `web_url`, `head_sha`, `is_deleted`, `incarnation` int default 1, `created_by_account` FK GitProviderAccount null. Unique `(repository, name)`. Stored only if it has a reference or was created from Plane.

### GitPullRequest (`git_pull_requests`)

| Field | Type | Notes |
|---|---|---|
| repository, number | FK, int | Unique together |
| external_id, title, web_url | char / text | Title shown as plain text |
| head_branch, base_branch, head_sha | char | |
| state | `open` \| `closed` \| `merged` | |
| is_draft | bool | |
| ci_status | `none` \| `pending` \| `success` \| `failed` \| `cancelled` | For `head_sha` only; reset when it changes |
| author, merged_by | FK GitProviderAccount, null | |
| is_outside_contributor | bool, default true | Fails safe |
| provider_created_at, provider_updated_at, merged_at, closed_at | datetime | `provider_updated_at` rejects stale data |
| skipped_reference_count | int | Identifiers over the limit of 50 |

Descriptions are not stored; they are scanned and discarded. PRs without references are stored too, as the metric in FR-067 needs the total.

```text
open(draft) ⇄ open ──► merged (final)
     open ⇄ closed
```

### GitCommit (`git_commits`)

`repository`, `sha` (unique together), `message_headline` char(500), `web_url`, `author_name`, `author_email` (display only, never used for attribution), `pushed_by` FK GitProviderAccount null, `committed_at`. Stored only if it references an item.

### GitWorkItemReference (`git_work_item_references`)

Extends `ProjectBaseModel`; the project is the item's.

| Field | Type | Notes |
|---|---|---|
| issue | FK | |
| branch / pull_request / commit | FK, null | Exactly one set (check constraint) |
| locations | array | `branch`, `title`, `description`, `message` |
| is_closing | bool | |
| is_linked_project | bool | False = display only |

Unique per source and issue. Re-scanning a PR soft-deletes references that disappeared.
**Acts on state** if found in the branch name or title, or closing (FR-038), and the project is linked.

### GitAutomationRun (`git_automation_runs`)

Not soft-deletable: it guarantees each change happens once.

| Field | Type | Notes |
|---|---|---|
| issue | FK | |
| source_type, source_key | char | For example `pr`, `{server_key}#{repo external ID}#{number}` |
| event | `branch_created`, `pr_opened`, `pr_ready`, `pr_merged`, `pr_closed`, `commit_closing` | |
| occurrence_key | char | See [R12](./research.md#r12-state-automation) |
| event_received_at | datetime | First receipt; used to order changes |
| result | `applied` \| `skipped` | |
| skip_reason | char(50) | |
| from_state, to_state | FK State, null, SET_NULL | |
| activity | FK IssueActivity, null, SET_NULL | |

Unique `(workspace, issue, source_type, source_key, event, occurrence_key)`. The key uses the repository's identity rather than its row, so two connections to one repository cannot apply an event twice.

A skip is recorded only when final (state is completed, a later manual change, no mapping). If processing **fails**, the transaction rolls back and a retry can still apply it.

### GitActionRequest (`git_action_requests`)

`link`, `issue`, `requested_by`, `action` (`branch` \| `draft_pr`), `branch_name`, `status` (`pending` \| `succeeded` \| `failed`), `error_code`. Committed before the provider call, for attribution ([R13](./research.md#r13-attribution)).

### GitPullRequestComment (`git_pr_comments`)

| Field | Type | Notes |
|---|---|---|
| server_key, repository_external_id, number | | Unique with workspace |
| link | FK, null, SET_NULL | The one used; oldest operational link, kept while it works |
| external_id | char, null | |
| body_hash | char(64) | |
| audience | `private` \| `limited` \| `detailed_public` | As last posted |
| dirty_at, posted_at | datetime, null | |
| edit_count | int | FR-067 |
| last_error | char(100) | |

## Log

Neither table keeps soft-deleted rows; both are hard-deleted after 30 days.

### GitEventDelivery (`git_event_deliveries`)

`connection`, `repository` null, `delivery_key` char(255), `event_type`, `headers` JSON (redacted), `payload` JSON, `status` (`pending` \| `processing` \| `succeeded` \| `failed` \| `ignored`), `error`, `attempts`, `received_at`, `processed_at`, `replayed_by`, `replayed_at`.

Unique `(connection, delivery_key)`. Indexes: `(workspace, -received_at)`, and a partial index on `received_at` where status is `pending` or `processing`. A github.com delivery creates one row per bound connection.

A redelivery of a `failed` row re-queues it; otherwise it is acknowledged and ignored.

### GitProviderCall (`git_provider_calls`)

`connection` null (tests before saving), `repository` null, `delivery` null, `actor` null, `method`, `url` (masked), `request_headers`, `response_headers` (redacted), `status_code` null, `duration_ms`, `response_excerpt` (2 KB), `error_code`, `is_body_withheld` bool, `has_item_details` bool.

Index `(workspace, -created_at)`.

## Changes to existing models

| Model | Change |
|---|---|
| `IssueActivity` | `origin` char(30) null; `origin_data` JSON null. Both nullable without a database default, so no table rewrite. |
| `BotTypeEnum` | `GIT_SYNC` |

`origin_data` for `origin="git_sync"` holds only: `provider`, `source_type`, `label` (`!482`, `#17`, short SHA), `url`, and `provider_account` when the bot acted. It holds no PR title, as activity is exposed by several endpoints.

## Migration

One migration, `0126_git_sync`, made with `uv run python manage.py makemigrations db -n git_sync`, together with the regenerated `migrations_lockfile.txt`. Legacy data is moved by the task in [R20](./research.md#r20-legacy-migration), not in the schema migration.

## Requirement coverage

| Requirements | Where |
|---|---|
| FR-001–015 | GitConnection, GitConnectionSecret, GitConnectionAllowedRepository |
| FR-016–021 | GitConnection (`personal`), GitConnectionAllowedRepository |
| FR-022–025 | GitRepositoryLink, GitRepository |
| FR-026–030 | GitEventDelivery |
| FR-031–035 | GitWorkItemReference, GitProjectSettings, activity tables |
| FR-036–042 | GitRepositoryLink mappings, GitAutomationRun, IssueActivity |
| FR-043–046 | GitProviderAccount, GitWorkspaceSettings.bot_user |
| FR-047–052 | GitPullRequestComment, GitRepositoryLink |
| FR-053–055 | GitActionRequest |
| FR-056–059 | GitEventDelivery, GitProviderCall |
| FR-063–067 | GitWorkspaceSettings, telemetry |
