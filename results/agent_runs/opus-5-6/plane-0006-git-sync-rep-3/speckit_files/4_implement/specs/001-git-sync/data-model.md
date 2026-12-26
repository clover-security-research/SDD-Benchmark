# Data Model: Git Sync

Phase 1 output for [plan.md](./plan.md). Models live in `apps/api/plane/db/models/git_sync/` and are exported from `plane/db/models/__init__.py`.

**Conventions**: unless noted, models extend `BaseModel` (UUID key, audit fields, soft delete) and have a `workspace` foreign key. "Unique" means a `UniqueConstraint` with `condition=Q(deleted_at__isnull=True)`, as elsewhere in the repository. Every query filters by workspace. Secrets are never on a model that a serializer uses.

## Overview

```text
Workspace ─┬─ GitSyncWorkspaceConfig
           ├─ GitConnection ─┬─ GitConnectionSecret
           │                 ├─ GitSharedRepository      (personal only)
           │                 ├─ GitWebhookRegistration
           │                 └─ GitWebhookDelivery ── GitSyncLog
           ├─ GitRepository ─┬─ GitRepositoryLink ─┬─ GitStateMapping
           │                 │   (Project, Connection) └─ GitAutomationRecord
           │                 ├─ GitBranch ──────┐
           │                 ├─ GitPullRequest ─┼─ GitWorkItemReference ── Issue
           │                 │   └─ GitSummaryComment
           │                 └─ GitCommit ──────┘
           └─ GitIdentity ── User
Project ───── GitSyncProjectConfig
```

## Configuration

### GitSyncWorkspaceConfig (`git_sync_workspace_configs`)

| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne | |
| is_enabled | Boolean, null | Null: use the instance default (R15). Set only by the management command. |
| is_summary_comment_enabled | Boolean, default true | FR-050 |
| default_state_groups | JSON | Trigger to state group. Default: `pr_opened` and `pr_ready` to `started`, `pr_merged` to `completed`. States are per project, so defaults name a group and resolve to the project's first state in it. |
| bot | FK User, null, SET_NULL | FR-056 |
| legacy_migration_status | `not_needed`, `pending`, `running`, `completed`, `failed` | |
| legacy_migrated_at | DateTime, null | |

### GitSyncProjectConfig (`git_sync_project_configs`)

`project` (OneToOne), `show_draft_pull_requests` (Boolean, default true; FR-037).

## Connections

### GitConnection (`git_connections`)

| Field | Type | Notes |
|---|---|---|
| provider | `github`, `gitlab` | |
| kind | `github_app`, `github_enterprise_app`, `gitlab_token`, `personal_oauth` | |
| owner | FK User, null | Set only for `personal_oauth` (check constraint) |
| base_url | URL(500) | Normalized: lower-case scheme and host, no default port, path prefix kept, no trailing slash, credentials, query or fragment |
| account_id, account_name, account_type | Char | Provider account, group or organization |
| installation_id | Char, blank | |
| app_id | Char, blank | GitHub Enterprise Server |
| ca_bundle | Text, blank | PEM certificates, up to 256 KB |
| webhook_auth_mode | `github_hmac`, `gitlab_signing`, `gitlab_token`, blank | R6; never downgraded by a request |
| status | see below | |
| status_reason | Char(64) | Error code, not provider text |
| provider_version | Char(64), blank | |
| last_verified_at, last_event_at | DateTime, null | |
| last_refused_event_at | DateTime, null | Last event refused for a bad signature; updated at most once a minute |
| legacy_source_id | UUID, null | Unique per workspace |

`connected_by` in the API is `created_by`.

**Unique**: `(workspace, provider, base_url, installation_id)` for `github_app`; `(workspace, provider, base_url, account_id)` for `personal_oauth` (FR-022).

**Status**

```text
active ──credential refused / cannot decrypt──▶ needs_reauthorization ──new credential or proof──▶ active
active ──installation suspended──▶ suspended ──unsuspended──▶ active
any ──deleted / owner left──▶ removed (soft-deleted, secret erased)
```

Migrated github.com connections start in `needs_reauthorization`. Only `active` connections accept events or make calls, except verification calls. A temporary provider failure does not change status.

**Rules**
- Changing `provider`, `base_url` or `kind` requires a new credential in the same request.
- Setting `deleted_at` erases the secret in the same transaction, marks links `disconnected`, and queues removal of registered hooks. Because hook removal needs the credential, the request first attempts it with a 5-second limit, then erases regardless of the result.

### GitConnectionSecret (`git_connection_secrets`)

Plain `models.Model`, no soft delete. Never serialized or logged; `__str__` and `__repr__` show the ID only.

`connection` (OneToOne, CASCADE), `origin` (scheme, host, port the credential was saved for), `credential`, `webhook_secret`, `client_secret`, `refresh_token` (encrypted text, blank), `access_token_expires_at`, `granted_scopes`, `updated_at`.

### GitSharedRepository (`git_shared_repositories`)

`connection` (personal only), `external_id`, `full_name`, `consented_at`. **Unique** `(connection, external_id)`. Deleting the row stops sharing immediately and marks affected links `owner_action_required`.

### GitWebhookRegistration (`git_webhook_registrations`)

`connection`, `scope` (`group`, `project`, `repository`, `app`), `target_external_id`, `hook_external_id`, `status` (`active`, `failed`, `manual`, `removed`), `last_checked_at`, `error_code`. **Unique** `(connection, scope, target_external_id)`.

## Repositories

### GitRepository (`git_repositories`)

One workspace's record of a provider repository (FR-031).

| Field | Type | Notes |
|---|---|---|
| provider, base_url, external_id | | **Unique** with `workspace` |
| full_name, web_url, default_branch | | Updated on rename or transfer |
| visibility | `private`, `internal`, `public`, `unknown` | Only `private` counts as private |
| visibility_checked_at | DateTime, null | |
| last_unlinked_at | DateTime, null | Starts the 90-day period (FR-071) |

An event may update these records only if its connection has an active link to the repository.

### GitRepositoryLink (`git_repository_links`)

Extends `ProjectBaseModel`.

| Field | Type | Notes |
|---|---|---|
| repository | FK | **Unique** `(project, repository)` |
| connection | FK, null, SET_NULL | Must be in the same workspace |
| status | `active`, `disconnected`, `owner_action_required`, `unreachable` | |
| events_status | `receiving`, `not_receiving`, `unknown` | FR-028 |
| is_automation_enabled, is_comment_enabled | Boolean, default true | False for migrated links |
| publish_details | Boolean | Default: true if private, else false |
| publish_confirmed_at, publish_confirmed_by | null | Confirmation for a non-private repository (FR-046) |
| reviewed_at | DateTime, null | Null only for migrated links not yet reviewed |
| legacy_source_id | UUID, null | Unique per workspace |

**Effective publishing** = `publish_details` and (current visibility is `private` or `publish_confirmed_at` is set). Always computed with this function, never from `publish_details` alone. A private repository that becomes public therefore stops publishing until confirmed.

### GitStateMapping (`git_state_mappings`)

`link`, `trigger` (`branch_created`, `pr_opened`, `pr_ready`, `pr_merged`, `pr_closed`), `state` (FK, null, SET_NULL). **Unique** `(link, trigger)`. The state must belong to the link's project and not be a triage state. A row with a null state means the state was deleted: inactive, with a warning. No row means not mapped.

## Development records

All have `repository`, `web_url` and `provider_updated_at`.

| Model (table) | Fields | Unique |
|---|---|---|
| GitBranch (`git_branches`) | name, head_sha, is_deleted, created_from_plane_by | `(repository, name)` |
| GitPullRequest (`git_pull_requests`) | external_id, number, title, description, state, is_draft, source_branch, source_repository_external_id, target_branch, head_sha, author_external_id, author_login, author_name, author_avatar_url, is_author_trusted, ci_status, merged_at, closed_at | `(repository, external_id)` |
| GitCommit (`git_commits`) | sha, message (first 1,000 characters), stated_author_name, authored_at, pusher_external_id | `(repository, sha)` |

- PR states: `open` to `merged` or `closed`; `closed` to `open` on reopen; `merged` is final.
- An event with an older `provider_updated_at` never overwrites a record.
- Commits are stored only when they reference an item. The stated author's email is not stored on the commit; it is only used to create a suggestion.

### GitWorkItemReference (`git_work_item_references`)

Extends `ProjectBaseModel` (the item's project).

`issue`, one of `branch`, `pull_request`, `commit` (check constraint: exactly one), `source` (`branch_name`, `pr_title`, `pr_description`, `commit_message`, `plane_action`), `is_closing`. **Unique** per issue, target and source. Index `(issue, -created_at)`.

The set for an open PR is recalculated on each edit. References freeze when a PR is merged or closed.

### GitAutomationRecord (`git_automation_records`)

Prevents repeated automation (R8). `link`, `issue`, `trigger`, `occurrence_key` (for example `pr:<external_id>:merged`), `outcome` (`moved`, `skipped`), `reason`, `actor`, `delivery`. **Unique** `(link, issue, trigger, occurrence_key)`, not conditional.

`reason`: `not_mapped`, `already_in_state`, `final_state`, `archived`, `untrusted_actor`, `newer_change`, `automation_off`, `not_reviewed`. Records with reasons caused by settings do not make a later trigger ineligible, because each occurrence has its own key.

### GitSummaryComment (`git_summary_comments`)

`pull_request` (**unique**), `connection` (writes the comment), `external_id` (blank until created), `content_hash`, `contains_details`, `detail_project_ids` (the projects whose details the comment shows, so that it can be withdrawn when one of them stops publishing), `refresh_requested_at`, `last_written_at`, `edit_count`, `status` (`pending`, `published`, `withdrawn`, `failed`). One per PR record, therefore one per workspace.

## Identity

### GitIdentity (`git_identities`)

| Field | Notes |
|---|---|
| provider, base_url, account_id | **Unique** with workspace |
| login, display_name | |
| member | FK User, null |
| method | `personal_connection`, `admin_confirmed`, `verified_email`; blank for suggestions |
| status | `unmatched`, `suggested`, `confirmed`, `rejected` |
| suggested_member, suggestion_reason | From commit emails or unverified addresses |
| confirmed_by, confirmed_at | |

`personal_connection` outranks `admin_confirmed`, which outranks `verified_email`. Only `confirmed` rows are used, and the member must be active at that moment. Suggestions are visible to workspace admins only.

## Events and log

### GitWebhookDelivery (`git_webhook_deliveries`)

| Field | Notes |
|---|---|
| connection, delivery_id | **Unique**, not conditional |
| event_type, action, repository_external_id | |
| payload | Binary: gzip of the **masked** body |
| status | `queued`, `processing`, `processed`, `ignored`, `failed` |
| attempts, next_attempt_at, lease_expires_at | |
| received_at, processed_at | Delay metric (FR-072) |
| error_code | |
| outcomes | JSON list `{project_id, issue_id, result, reason}`, filtered by project on read |
| last_replayed_by, last_replayed_at | |

Index `(status, next_attempt_at)`, `(created_at)`.

### GitSyncLog (`git_sync_logs`)

`connection` (null, SET_NULL), `repository` (null), `delivery` (null), `direction` (`inbound`, `outbound`), `method`, `url`, `request_headers`, `response_status`, `response_headers`, `duration_ms`, `response_excerpt` (2 KB), `is_response_restricted`, `error_code`. Written after masking and never updated. Indexes `(workspace, -created_at)`, `(repository, -created_at)`, `(created_at)`.

## Changes to existing models

| Model | Change |
|---|---|
| `IssueActivity` | `source` JSON, null. For Git Sync: `{type, trigger, provider, reference, url, account_login}`. Adding a nullable column does not rewrite the table. Read-only in the API. |
| `BotTypeEnum` | `GIT_SYNC` |

Legacy integration models do not change; the migration only erases their credentials.

## Retention

| Data | Rule | Task |
|---|---|---|
| Deliveries, logs | Hard-deleted after 30 days | Daily |
| Branches, PRs, commits | Hard-deleted 90 days after `last_unlinked_at` when unreferenced and the repository has no link | Daily |
| Secrets | Hard-deleted with the connection, or when the owner leaves | Immediate, plus five-minute sweep |

A duplicate older than 30 days is no longer recognized by ID; the timestamp comparison and `GitAutomationRecord` still make it harmless.
