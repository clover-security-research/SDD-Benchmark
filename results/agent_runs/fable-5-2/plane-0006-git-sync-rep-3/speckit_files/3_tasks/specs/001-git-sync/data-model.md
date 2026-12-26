# Phase 1 Data Model: Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Unless noted, models live in `apps/api/plane/db/models/git_sync.py`, extend the repository's `BaseModel` (UUID primary key, `created_at`/`updated_at`, `created_by`/`updated_by`, soft-delete `deleted_at`) and follow the existing convention of partial unique constraints `WHERE deleted_at IS NULL`. Table names use the `git_` prefix. Field types are indicative; the generated migration is authoritative.

## Relationship overview

```text
Workspace ─┬─ GitSyncWorkspaceSetting (1:1)
           ├─ GitLegacyMigration (1:1)
           └─ GitConnection (kind: workspace | personal) ──┬─ GitRepository ──┬─ GitRepositoryLink ── Project
                                                            │                  ├─ GitBranch ───────┐
                                                            │                  ├─ GitPullRequest ──┼─ GitWorkItemReference ── Issue
                                                            │                  └─ GitCommit ───────┘
                                                            ├─ GitEventDelivery
                                                            └─ GitSyncLog
GitPullRequestComment  (workspace + provider PR identity, written through one GitConnection)
GitAutomationRun       (issue + trigger + object, idempotency ledger)
InstanceAllowedDestination (license app, instance-level)
```

Isolation invariant: every row of code activity is reachable from exactly one `GitConnection`, and therefore one workspace. No query joins code activity across connections except the read-time collapse of duplicates inside one workspace (research R-4).

---

## GitConnection

A workspace's authorization to a code host (spec: *Connection*).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `kind` | enum `workspace` / `personal` | |
| `provider` | enum `github` / `github_enterprise` / `gitlab` / `gitlab_self_managed` | |
| `base_url` | URL (≤ 1024) | normalised (scheme, lower-case host, port, no trailing slash); fixed public value for cloud providers |
| `host` | char | derived from `base_url`; used for matching and uniqueness |
| `account_login`, `account_id`, `account_type` | char | org/group/user the connection represents, as reported by the provider |
| `installation_id` | bigint, null | GitHub App installations |
| `owner` | FK User, null | required when `kind=personal` |
| `connected_by` | FK User, SET_NULL | |
| `status` | enum `active` / `needs_reauth` / `needs_attention` / `disabled` | |
| `status_reason` | char, blank | fixed codes only, never provider text |
| `credentials_encrypted` | text | **write-only**; Fernet blob of a JSON object (token / refresh token / app id + private key) |
| `webhook_key` | char(64), unique | random; path segment of the inbound address; null for github.com app connections |
| `webhook_secret_encrypted` | text | **write-only** |
| `provider_webhook_id` | char, blank | for removal |
| `ca_bundle` | text, blank | PEM certificates only, ≤ 256 KB; not returned by the API (only `has_ca_bundle`) |
| `allow_insecure_http` | bool | true only with explicit acknowledgement on self-managed Plane |
| `insecure_http_acknowledged_by` / `_at` | FK User / datetime, null | |
| `token_expires_at` | datetime, null | OAuth refresh scheduling |
| `last_synced_at`, `last_error_at` | datetime, null | |

**Constraints**

- Unique (`workspace`, `provider`, `host`, `account_id`) where `kind='workspace'` and not deleted.
- Unique (`workspace`, `provider`, `host`, `account_id`) where `kind='personal'` and not deleted — one provider account ↔ one Plane user per workspace (FR-014).
- Unique (`workspace`, `owner`, `provider`, `host`) where `kind='personal'` and not deleted.
- Check: `kind='personal'` ⇔ `owner IS NOT NULL`.
- Check: `base_url` starts with `https://` unless `allow_insecure_http`.

**Validation rules**

- `provider` in {`github`, `gitlab`} forces the canonical base URL; a caller-supplied one is ignored.
- `http://` requires `IS_SELF_MANAGED` and `acknowledge_insecure_http=true` (FR-002).
- Changing `base_url`, `provider`, `account_id` or `installation_id` requires new credentials in the same request (FR-007).
- Personal connections: `provider` in {`github`, `gitlab`} only (v1).
- The base URL must pass the destination policy before any probe or save (FR-003).

**State transitions**

```text
(create + successful test) → active
active → needs_reauth      token revoked/expired, app uninstalled, 401 from provider
active → needs_attention   repository/permission loss, webhook registration failed
needs_* → active           re-authorization or successful re-test
any → disabled             owner left workspace / deactivated (personal); admin disabled it
any → deleted              soft delete; credentials, secret and CA bundle wiped in the same transaction
```

Only `active` connections make outbound calls or have their deliveries processed.

## GitRepository

A provider repository **as seen through one connection** (research R-4).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace | denormalised from the connection |
| `connection` | FK GitConnection, CASCADE | |
| `provider_repository_id` | char | stable provider id; the only matching key |
| `full_path` | char | `owner/name` or group path; refreshed on events |
| `default_branch` | char | |
| `visibility` | enum `private` / `internal` / `public` | as reported by the provider; never from the caller |
| `web_url` | URL | must be on the provider's web host |
| `visibility_checked_at` | datetime | |

Unique (`connection`, `provider_repository_id`) where not deleted.

## GitRepositoryLink

Joins one repository to one project through one connection.

| Field | Type | Notes |
|-------|------|-------|
| `workspace`, `project` | FK | `ProjectBaseModel` |
| `repository` | FK GitRepository | its `connection` is the link's connection |
| `status` | enum `active` / `needs_attention` / `needs_connection` | |
| `state_on_branch_created`, `state_on_pr_opened`, `state_on_pr_ready`, `state_on_pr_merged`, `state_on_pr_closed` | FK State, SET_NULL, null | each must belong to `project` (FR-031, FR-034) |
| `summary_comment` | enum `on` / `off` / `paused_public` | created `off` when the repository is public (FR-041) |
| `public_disclosure_acknowledged_by` / `_at` | FK User / datetime, null | |
| `delegated_use_acknowledged_at` | datetime, null | required for links through a personal connection (FR-013) |
| `provider_webhook_id` | char, blank | repository-level hook, when one was created for this link |
| `legacy_sync_id` | UUID, null, unique | idempotent legacy migration (FR-055) |

**Constraints**: unique (`project`, `repository`) where not deleted; check that mapped states belong to `project` (enforced in the serializer and re-checked when automation runs).

**Rules**: created only after provider verification (research R-7); created only by a project admin who may use the connection; unlinking soft-deletes the row and keeps references. Mapping precedence when a project has several links: oldest `created_at` wins.

## GitBranch / GitPullRequest / GitCommit

Code activity of one `GitRepository`.

| Model | Key fields |
|-------|-----------|
| `GitBranch` | `repository`, `name`, `web_url`, `author_login`, `provider_created_at`, `is_deleted_on_provider`. Unique (`repository`, `name`). |
| `GitPullRequest` | `repository`, `provider_pr_id`, `number`, `title`, `description_excerpt` (not exposed; used for re-parsing), `source_branch`, `target_branch`, `author_login`, `author_account_id`, `state` (`open` / `merged` / `closed`), `is_draft`, `ci_status` (`none` / `pending` / `success` / `failure`), `merged_by_login`, `merged_by_account_id`, `opened_at`, `ready_at`, `merged_at`, `closed_at`, `web_url`, `provider_updated_at`. Unique (`repository`, `number`). |
| `GitCommit` | `repository`, `sha`, `message_title` (first line, truncated), `author_login` (provider account login when known; no e-mail stored), `pusher_login`, `pusher_account_id`, `committed_at`, `on_default_branch`, `web_url`. Unique (`repository`, `sha`). Only commits with at least one resolved reference are stored. |

`provider_updated_at` guards against out-of-order events: an older snapshot never overwrites a newer one.

## GitWorkItemReference

Connects a work item to one code object.

| Field | Type | Notes |
|-------|------|-------|
| `workspace`, `project` | FK | the issue's project |
| `issue` | FK Issue, CASCADE | entries disappear with the item, follow it if it moves |
| `link` | FK GitRepositoryLink, SET_NULL | the link that made the reference eligible |
| `branch` / `pull_request` / `commit` | FK, exactly one non-null (check constraint) | |
| `found_in` | set of `branch_name` / `title` / `description` / `commit_message` | |
| `is_closing` | bool | closing keyword present |

Unique (`issue`, `branch`), (`issue`, `pull_request`), (`issue`, `commit`).
Created only when the issue's project has an active link to the object's repository (FR-027). At most 50 per object (FR-028).

## GitPullRequestComment

The single Plane comment on a PR for a workspace.

| Field | Notes |
|-------|-------|
| `workspace` | |
| `provider`, `provider_host`, `provider_repository_id`, `pr_number` | provider identity of the PR, independent of which connection row saw it |
| `connection` | FK, SET_NULL — connection that wrote it (FR-042) |
| `provider_comment_id` | used for in-place edits |
| `body_fingerprint` | SHA-256 of last rendered body |
| `edit_count`, `last_rendered_at` | metrics (FR-050) |

Unique (`workspace`, `provider`, `provider_host`, `provider_repository_id`, `pr_number`).

## GitAutomationRun

Idempotency ledger for automated state changes.

| Field | Notes |
|-------|-------|
| `workspace`, `project`, `issue` | |
| `trigger` | `branch_created` / `pr_opened` / `pr_ready` / `pr_merged` / `pr_closed` / `commit_closing` |
| `object_kind`, `object_id` | branch / pull request / commit row |
| `occurrence_key` | provider timestamp or sha of the triggering transition |
| `from_state`, `to_state` | FK State, SET_NULL |
| `actor` | FK User — credited user or the bot |
| `attribution` | `personal_connection` / `verified_email` / `bot` |
| `provider_login` | shown when the bot acted |
| `delivery` | FK GitEventDelivery, SET_NULL |
| `outcome` | `applied` / `skipped_completed` / `skipped_no_mapping` / `skipped_no_write_access` / `skipped_same_state` |

Unique (`issue`, `trigger`, `object_kind`, `object_id`, `occurrence_key`).

## GitEventDelivery

One authenticated inbound event.

| Field | Notes |
|-------|-------|
| `workspace`, `connection` | the **receiving** connection |
| `delivery_id` | provider delivery id (or body hash) |
| `event_type`, `action` | normalised |
| `provider_repository_id` | claimed in the payload |
| `repository` | FK, null until matched to a repository of this connection |
| `payload` | JSON, masked; removed with the row after retention |
| `status` | `received` → `processing` → `processed` / `ignored` / `rejected` / `retrying` → `failed` |
| `error_code`, `attempts`, `received_at`, `processed_at` | |
| `replayed_by`, `replayed_at` | last replay |

Unique (`connection`, `delivery_id`) — never global (FR-024). Rows exist only for deliveries that passed signature verification (FR-021).

## GitSyncLog

30-day diagnostic record.

| Field | Notes |
|-------|-------|
| `workspace`, `connection` | |
| `repository`, `project` | null when not attributable |
| `direction` | `inbound` / `outbound` |
| inbound | `delivery` FK, `event_type`, `delivery_id`, `result`, `error_code` |
| outbound | `method`, `url`, `request_headers`, `response_status`, `response_headers`, `duration_ms`, `response_excerpt` (≤ 2 KB) |
| `notes` | JSON, e.g. `{"references_skipped": 12}` |

All text fields are written through the redactor (FR-047). Index on (`workspace`, `created_at`), (`connection`, `created_at`), (`repository`, `created_at`).

## GitSyncWorkspaceSetting

| Field | Notes |
|-------|-------|
| `workspace` | one-to-one |
| `is_enabled` | null = follow instance default (FR-052) |
| `summary_comment_enabled` | default true (FR-041) |
| `default_automation` | JSON: event → state group, applied to new links (FR-031) |
| `bot_user` | FK User, null — the workspace's Git Sync bot (FR-038) |

## GitLegacyMigration

| Field | Notes |
|-------|-------|
| `workspace` | one-to-one |
| `status` | `completed` / `completed_with_reauth` |
| `migrated_connections`, `migrated_links`, `needs_reauth` | counts |
| `run_by`, `run_at` | |

## InstanceAllowedDestination (license app)

`apps/api/plane/license/models/instance.py`; instance-level, managed only by instance administrators.

| Field | Notes |
|-------|-------|
| `kind` | `host` / `network` |
| `value` | lower-case hostname (exact match) or canonical CIDR |
| `note` | free text for the administrator |
| `created_by` | FK User |

Unique (`kind`, `value`). Validation: hostnames must be syntactically valid and not wildcards; CIDRs parse with `ipaddress.ip_network(strict=False)`; `0.0.0.0/0` and `::/0` are refused. Ignored entirely when `IS_SELF_MANAGED` is false.

## Changes to existing models

| Model | Change |
|-------|--------|
| `IssueActivity` (`db/models/issue.py`) | add nullable `source` (char 30) and `source_data` (JSON) — marks Git Sync origin and carries the PR/commit link (FR-037). Nullable columns: no table rewrite. |
| `BotTypeEnum` (`db/models/user.py`) | add `GIT_SYNC` (choices only; no schema change) |
| `InstanceConfiguration` rows | new keys, category `GIT_SYNC`: `GIT_SYNC_DEFAULT_ENABLED`, `GIT_SYNC_GITHUB_APP_ID`, `GIT_SYNC_GITHUB_APP_SLUG`, `GIT_SYNC_GITHUB_APP_CLIENT_ID`, and encrypted/write-only `GIT_SYNC_GITHUB_APP_PRIVATE_KEY`, `GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET`, `GIT_SYNC_GITHUB_APP_CLIENT_SECRET`, `GIT_SYNC_GITLAB_OAUTH_CLIENT_ID`, `GIT_SYNC_GITLAB_OAUTH_CLIENT_SECRET` (encrypted/write-only) |

Legacy tables (`integrations`, `workspace_integrations`, `github_*`) are read by the migration and otherwise untouched.

## Entity ↔ spec mapping

| Spec entity | Model(s) |
|-------------|----------|
| Connection | `GitConnection` |
| Repository | `GitRepository` |
| Repository Link | `GitRepositoryLink` |
| Branch / Pull Request / Commit | `GitBranch`, `GitPullRequest`, `GitCommit` |
| Work-Item Reference | `GitWorkItemReference` |
| PR Summary Comment | `GitPullRequestComment` |
| Event Delivery | `GitEventDelivery` |
| Sync Log Entry | `GitSyncLog` |
| Git Sync Bot | `User` (`is_bot`, `bot_type=GIT_SYNC`) referenced by `GitSyncWorkspaceSetting.bot_user` |
| Approved Internal Destination | `InstanceAllowedDestination` |

## Retention

| Data | Kept |
|------|------|
| `GitSyncLog`, `GitEventDelivery` (incl. payload) | 30 days (`GIT_SYNC_LOG_RETENTION_DAYS`) |
| References and their code objects | while the work item exists (history survives unlinking) |
| Code objects with no reference, in repositories with no active link | 90 days |
| OAuth state, comment debounce keys, installation tokens (Redis) | 10 min / 5 s / until shortly before provider expiry |
