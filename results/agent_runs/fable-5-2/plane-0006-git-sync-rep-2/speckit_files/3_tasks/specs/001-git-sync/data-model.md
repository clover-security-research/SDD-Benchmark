# Phase 1 Data Model: Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models live in `apps/api/plane/db/models/git_sync.py`, are exported from `plane/db/models/__init__.py`, and arrive in one migration generated with `uv run python manage.py makemigrations db -n git_sync` (which also rewrites `apps/api/migrations_lockfile.txt`). Unless noted they extend `BaseModel` (UUID pk, audit columns, soft delete). Tables are prefixed `git_`.

## Isolation rule (FR-024, FR-025)

Every Git Sync row carries `workspace`. A repository belongs to exactly **one connection**; branches, PRs and commits belong to exactly one repository. There is no instance-wide repository record. Every query that starts from an inbound event starts from `connection_id`; every query that starts from an API request starts from the workspace in the URL **and** re-checks that each referenced id belongs to it.

```text
Workspace ─┬─ GitSyncWorkspaceSetting (1:1)
           ├─ GitConnection ──┬─ GitRepository ──┬─ GitBranch
           │                  │                  ├─ GitPullRequest ── GitSummaryComment (1:1)
           │                  │                  └─ GitCommit
           │                  ├─ GitEventDelivery
           │                  └─ GitOutboundCall
           └─ Project ── GitRepositoryLink ──► GitRepository
                                    Issue ── GitWorkItemReference ──► branch | pull request | commit
                                    Issue ── GitAutomationEvent
```

## GitSyncWorkspaceSetting

One row per workspace; created lazily. Also the lock row for bot creation and legacy migration.

| Field | Type | Notes |
|---|---|---|
| `workspace` | OneToOne → Workspace | |
| `is_enabled` | Boolean, null | `null` = follow instance default `GIT_SYNC_DEFAULT_ENABLED` (FR-055). Writable only through the instance-admin API. |
| `summary_comment_enabled` | Boolean, default true | FR-046 |
| `default_mappings` | JSON | `{trigger: state_group}` applied to new links; stored as state **groups**, resolved to the project's default state of that group when a link is created (a workspace default cannot name a project's state id). |
| `bot_user` | FK → User, null | The workspace's Git Sync bot (FR-041) |
| `legacy_migrated_at` | DateTime, null | FR-058 exactly-once marker |

## GitConnection

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → Workspace | |
| `kind` | `workspace` \| `personal` | |
| `provider` | `github` \| `github_enterprise` \| `gitlab` \| `gitlab_self_managed` | |
| `owner` | FK → User, null | Required for `personal`, null for `workspace` |
| `connected_by` | FK → User, null (SET_NULL) | Shown as "connected by" |
| `base_url` | URL(512) | Fixed constants for github.com / gitlab.com; user-entered otherwise |
| `host` | Char(255) | Normalised lower-case host of `base_url`; indexed |
| `credential_origin` | Char(300) | `scheme://host:port` the stored credentials were saved for (FR-010) |
| `insecure_http_acknowledged` | Boolean | FR-005 |
| `ca_bundle` | Text, blank | Validated PEM certificates, ≤ 64 KB (FR-003) |
| `external_account_id` | Char(64) | Org/group/user id on the host |
| `external_account_login` | Char(255) | Display only |
| `installation_id` | BigInteger, null | GitHub App installation; indexed |
| `app_id` | Char(64), blank | GHES app id |
| `status` | `active` \| `degraded` \| `needs_reauth` \| `disconnected` | See transitions |
| `status_reason` | Char(255), blank | Fixed codes, never provider text |
| `is_shared` | Boolean, default false | Personal only (FR-016) |
| `shared_at` | DateTime, null | |
| `trust_host_emails` | Boolean, default false | Workspace connections on self-managed hosts (FR-039 rule 2) |
| `webhook_id` | UUID, unique, null | Path component of the per-connection webhook address; null for github.com |
| `webhook_registered` | Boolean | FR-008 |
| **`access_token_encrypted`** | Text, blank | 🔒 |
| **`refresh_token_encrypted`** | Text, blank | 🔒 |
| **`private_key_encrypted`** | Text, blank | 🔒 GHES app key |
| **`oauth_client_id`** / **`oauth_client_secret_encrypted`** | Char / Text | 🔒 secret; enables personal connections on this host |
| **`webhook_secret_encrypted`** | Text, blank | 🔒 |
| `token_expires_at` | DateTime, null | |
| `legacy_workspace_integration_id` | UUID, null, unique | Migration idempotency |

🔒 = write-only. Never in a serializer, `__str__`, log line, Celery argument or export (FR-009).

**Constraints**
- `CHECK (kind = 'personal') = (owner IS NOT NULL)`.
- Unique `(workspace, host, external_account_id)` where `kind = 'personal'` and `status <> 'disconnected'` (FR-018).
- Unique `(workspace, provider, host, installation_id)` where `installation_id IS NOT NULL` and `status <> 'disconnected'`.
- Unique `(workspace, provider, host, external_account_id)` where `kind = 'workspace'` and `status <> 'disconnected'`.

**Validation**
- `base_url`: `http`/`https` only, no user-info, no query/fragment, path limited to an optional sub-path prefix; passes the outbound policy at save time and again on every call (FR-004).
- Changing `base_url` requires all credentials for the provider in the same request (FR-010).
- `is_shared` may be true only for `personal` and only when the sharing authorization has stored a token.

**State transitions**

```text
(create + test ok) ─► active ─┬─ provider 429/5xx ─► degraded ─ success ─► active
                              ├─ provider 401 / token revoked / base_url changed w/o creds ─► needs_reauth ─ re-authorize ─► active
                              └─ delete / owner leaves workspace / owner unshares(*) ─► disconnected (terminal)
legacy migration ─► needs_reauth
```

`disconnected` (FR-013, FR-019): in one transaction all 🔒 fields are blanked, `webhook_id` is set to null (the address stops resolving), `is_shared=false`, and every `GitRepositoryLink` whose repository belongs to the connection gets `needs_connection=true`. Removing the webhook on the provider is attempted **before** the credentials are erased, best-effort. The row is kept (not soft-deleted) so panel history survives; it is excluded from listings.
(*) Unsharing keeps the personal connection `active` for attribution, erases its tokens and flags its links.

**Who may use a connection** (`can_use(connection, user)`, the single function every view calls — FR-012, FR-016, FR-021):
- `workspace` kind: any active workspace member with role ≥ MEMBER may *see* it; linking through it additionally needs project-admin rights on the target project.
- `personal` kind: the owner; anyone else only while `is_shared` and the owner is still an active workspace member.
- Never across workspaces.

## GitRepository

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK | Denormalised from the connection; must match |
| `connection` | FK → GitConnection (PROTECT) | |
| `external_id` | Char(64) | Provider's numeric repository/project id |
| `full_path` | Char(512) | `owner/name` or `group/sub/project`; updated on rename/transfer |
| `default_branch` | Char(255) | |
| `visibility` | `private` \| `internal` \| `public` \| `unknown` | As last reported by the provider; `unknown` is treated as public (FR-044) |
| `visibility_checked_at` | DateTime | |
| `web_url` | URL(1024) | Same-origin as the connection's web origin, else blank (FR-033) |
| `is_missing` | Boolean | Set when the provider reports deletion / 404 |
| `repository_hook_id` | Char(64), blank | Hook created at link time, if any |

Unique `(connection, external_id)`. Rows are created only by the link endpoint after the provider confirmed the connection can access the repository (FR-021) — never from an event payload.

## GitRepositoryLink (extends `ProjectBaseModel`)

| Field | Type | Notes |
|---|---|---|
| `project`, `workspace` | FK | |
| `repository` | FK → GitRepository | Must be in the same workspace |
| `created_by` | (audit) | Shown in listings |
| `state_mappings` | JSON | `{branch_created, pr_opened, pr_ready_for_review, pr_merged, pr_closed: <state uuid> \| null}` |
| `merged_requires_closing_keyword` | Boolean, default true | See research R13 |
| `public_details_opt_in` | Boolean, default false | FR-044; set only with `acknowledge_public=true` in the request |
| `needs_connection` | Boolean | Connection disconnected / unshared |
| `mapping_error` | Char(64), blank | e.g. `state_deleted` |
| `legacy_repository_sync_id` | UUID, null, unique | Migration idempotency |

Unique `(project, repository)` where `deleted_at IS NULL`. Unlinking soft-deletes the row; references and activity stay (FR-020).

**Validation**: every state id in `state_mappings` must satisfy `State.objects.filter(project_id=<link.project_id>, id=…)` (FR-035); unknown trigger keys are rejected. Create re-verifies workspace match, `can_use`, and live repository access through the connection.

## GitBranch / GitPullRequest / GitCommit

Common: `workspace`, `repository` (FK), `web_url` (same-origin or blank), `author_login` (Char 255, text as stated by the host), `author_external_id` (Char 64).

| Model | Extra fields | Unique |
|---|---|---|
| `GitBranch` | `name` (Char 255), `head_sha`, `is_deleted` | `(repository, name)` |
| `GitPullRequest` | `external_id`, `number`, `title` (Char 1024), `state` (`open` \| `draft` \| `merged` \| `closed`), `is_draft`, `ci_status` (`pending` \| `success` \| `failure` \| `unknown`), `source_branch`, `target_branch`, `head_sha`, `merged_at`, `merged_by_login`, `provider_updated_at` | `(repository, number)` |
| `GitCommit` | `sha` (Char 64), `message_summary` (first line, ≤ 255), `committed_at`, `on_default_branch` | `(repository, sha)` |

PR descriptions and full commit messages are parsed and discarded, not stored. An update whose `provider_updated_at` is older than the stored one is ignored (out-of-order deliveries). `GitPullRequest.state` transitions: `draft ⇄ open → merged | closed`, `closed → open` (reopen).

## GitWorkItemReference

| Field | Type | Notes |
|---|---|---|
| `workspace`, `project` | FK | The work item's project |
| `issue` | FK → Issue (CASCADE) | |
| `link` | FK → GitRepositoryLink (SET_NULL) | The link that made the identifier resolvable (FR-029) |
| `target_type` | `branch` \| `pull_request` \| `commit` | |
| `branch` / `pull_request` / `commit` | FK, exactly one non-null (CHECK) | |
| `sources` | Array of `branch_name` \| `title` \| `description` \| `commit_message` | |
| `is_closing` | Boolean | Closing keyword present |

Unique `(issue, pull_request)`, `(issue, branch)`, `(issue, commit)` (partial). Index `(issue, target_type, -created_at)` serves the panel, including "20 most recent commits". References found for a PR are reconciled on each PR edit: added ones are inserted, ones no longer mentioned are removed unless the PR is merged.

## GitAutomationEvent — idempotency ledger

| Field | Type |
|---|---|
| `workspace`, `project`, `issue` | FK |
| `trigger` | `branch_created` \| `pr_opened` \| `pr_ready_for_review` \| `pr_merged` \| `pr_closed` \| `commit_on_default_branch` |
| `source_type`, `source_key` | `pull_request` + provider PR id \| `commit` + sha \| `branch` + name |
| `repository` | FK |
| `from_state`, `to_state` | FK → State (SET_NULL) |
| `actor` | FK → User |
| `actor_resolution` | `personal_connection` \| `attested_email` \| `bot` |
| `external_actor_login` | Char(255) |
| `delivery` | FK → GitEventDelivery (SET_NULL) |

Unique `(issue, trigger, source_type, source_key)`. Inserted in the same transaction as the state change (FR-037, SC-010). Also the source for the "automated transitions per week" metric.

## GitSummaryComment

`pull_request` (OneToOne), `connection` (FK, the one that posted), `external_comment_id` (Char 64, blank until posted), `rendered_hash` (Char 64), `edit_count` (Integer), `last_error` (Char 64).

## GitEventDelivery — inbound sync log

| Field | Type | Notes |
|---|---|---|
| `workspace`, `connection` | FK | The connection that **authenticated** the delivery |
| `delivery_id` | Char(128) | Provider id or body hash |
| `event_type` | Char(64) | e.g. `pull_request`, `push`, `Merge Request Hook` |
| `repository` | FK, null | Resolved within the connection only |
| `repository_label` | Char(512) | Path as text for display when unresolved |
| `payload` | JSON | Removed with the row after 30 days |
| `status` | `received` \| `processing` \| `processed` \| `ignored` \| `failed` | |
| `error` | Char(255) | Fixed code + short safe detail |
| `notes` | JSON | e.g. `{"references_truncated": true}` (FR-030) |
| `received_at`, `processed_at` | DateTime | Latency metric |
| `replay_of` | FK self, null | |
| `replayed_by` | FK → User, null | |

Unique `(connection, delivery_id)` where `replay_of IS NULL` (FR-026; collisions across connections are impossible by construction). Index `(workspace, -received_at)`, `(repository, -received_at)`.

## GitOutboundCall — outbound sync log

`workspace`, `connection`, `purpose` (`test` \| `browse` \| `link` \| `webhook_register` \| `comment` \| `create_branch` \| `create_pr` \| `permission_check` \| `identity` \| `token`), `requested_by` (FK → User, null — FR-049), `method`, `url` (redacted), `request_headers` (JSON, redacted), `response_status`, `response_headers` (JSON, redacted), `duration_ms`, `response_excerpt` (≤ 2 KB, scrubbed; empty for `token`), `error_code`.

Rows are built only by the outbound client from already-redacted values (FR-051). Both log tables use plain hard deletes for retention.

## Changes to existing models

| Model | Change | Why |
|---|---|---|
| `IssueActivity` | add `source` Char(32) null, `source_data` JSON null | FR-042 (research R12) |
| `BotTypeEnum` | add `GIT_SYNC` | FR-041 (choices only; column has no DB-level choices) |
| `InstanceConfiguration` | new keys only (no schema change) | FR-056 |
| Legacy `Integration`, `WorkspaceIntegration`, `Github*` | **unchanged**, read once | FR-058; removal is release 1.17 |

## Spec entity → model map

| Spec entity | Model(s) |
|---|---|
| Connection | `GitConnection` |
| Repository | `GitRepository` |
| Repository Link | `GitRepositoryLink` |
| Branch / Pull Request / Commit | `GitBranch`, `GitPullRequest`, `GitCommit` |
| Work-Item Reference | `GitWorkItemReference` |
| PR Summary Comment | `GitSummaryComment` |
| Event Delivery | `GitEventDelivery` |
| Sync Log Entry | `GitEventDelivery` + `GitOutboundCall` |
| Git Sync Bot | `User(is_bot, bot_type=GIT_SYNC)` via `GitSyncWorkspaceSetting.bot_user` |
| Legacy integration records | existing models, untouched |
