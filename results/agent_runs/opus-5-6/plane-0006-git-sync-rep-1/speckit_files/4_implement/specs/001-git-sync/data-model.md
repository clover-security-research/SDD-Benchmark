# Data Model: Git Sync

Models live in `apps/api/plane/db/models/git_sync/` and extend `BaseModel` (UUID key, audit fields, soft delete) unless noted. Tables are prefixed `git_sync_`. Unique constraints are conditional on `deleted_at IS NULL`, as elsewhere. Every row carries `workspace`, and every query filters by it.

```text
Workspace ─┬─ GitConnection ─┬─ GitConnectionCredential (1:1)
           │                 ├─ GitRepositoryGrant
           │                 └─ GitEventDelivery ── GitDeliveryOutcome
           ├─ GitRepository ─┬─ GitRepositoryLink ── GitLinkStateMapping
           │                 ├─ GitBranch / GitPullRequest / GitCommit
           │                 └─ GitIssueMirror
           ├─ GitProviderAccount ── GitAccountMatch
           └─ GitSyncWorkspaceSettings
GitWorkItemReference: Issue ↔ one of branch / PR / commit
```

## Connections

### GitConnection

| Field | Notes |
|-------|-------|
| `provider` | `github`, `gitlab` |
| `kind` | `workspace`, `personal` |
| `owner` | FK User; who connected it (the owner, for personal) |
| `base_url` | Normalized: lowercase host, explicit scheme and port, optional path prefix; no credentials, query or fragment |
| `account_id`, `account_login`, `account_type` | As reported by the provider |
| `installation_id` | github.com App only |
| `ca_bundle` | PEM certificates, at most 256 KB; private keys rejected |
| `repository_scope` | `all`, `selected`; required for workspace kind, always `selected` for personal |
| `webhook_mode` | `app`, `group`, `repository`, `manual` |
| `provider_webhook_id` | Id of the group webhook that Plane registered |
| `status`, `status_reason`, `last_success_at`, `failure_count` | See states |
| `legacy_id` | Source legacy row, if migrated |

Unique: (`workspace`, `owner`, `base_url`, `account_id`) for personal; (`workspace`, `installation_id`) for github.com; `legacy_id`.

States: `active` → `error` (5 consecutive failures) → `active` on success; `active`/`error` → `needs_reauth` (credential refused, expired, or App uninstalled) → `active` after re-authorizing; any → `removing` → deleted. A `removing` connection can be used only by its own cleanup task.

### GitConnectionCredential

Hard-deleted; never serialized. `connection` (1:1), `secret_data` (encrypted JSON: token, refresh token, private key), `webhook_secret` (encrypted), `expires_at`, `scopes`. Refreshing an OAuth token takes a row lock, because GitLab refresh tokens are single-use.

### GitRepositoryGrant

`connection`, `provider_repository_id`, `full_path`, `granted_by`. For a workspace connection: a repository selected by an admin. For a personal one: a repository its owner shared. Unique (`connection`, `provider_repository_id`).

### GitPrivateHost (instance-wide, no workspace)

`host`, `port`, `status` (`pending`, `approved`, `revoked`), `resolved_addresses`, `networks` (CIDRs), `requested_by`, `requested_workspace`, `approved_by`, `approved_at`, `revoked_by`, `revoked_at`. Unique (`host`, `port`). `networks` must fall inside the approvable private ranges ([research R2](./research.md#r2-outbound-requests)).

### GitSyncWorkspaceSettings

`workspace` (1:1), `is_enabled` (null = edition default), `pr_comments_enabled` (default true).

### GitSyncProjectSettings

`project` (1:1), `show_draft_prs` (default true).

## Repositories and links

### GitRepository

`base_url`, `provider_repository_id`, `full_path`, `web_url`, `default_branch`, `visibility` (`private`, `internal`, `public`, `unknown`), `visibility_checked_at`, `unlinked_at`. Unique (`workspace`, `base_url`, `provider_repository_id`). A rename changes `full_path` only. Anything but `private` is treated as non-private.

### GitRepositoryLink (`ProjectBaseModel`)

| Field | Notes |
|-------|-------|
| `repository` | FK, CASCADE |
| `connection` | FK, SET_NULL; null shows as `needs_connection` |
| `provider_webhook_id` | When Plane registered a repository webhook |
| `automation_enabled` | Default true; false on migrated links |
| `comments_enabled` | Default true; false on migrated links |
| `public_details_enabled` | Default false |
| `outside_contributor_automation` | Default false |
| `legacy_id` | Source legacy row |

Unique (`project`, `repository`). The connection, repository and project must share one workspace. Usability is computed on each use ([R6](./research.md#r6-deciding-whether-a-connection-may-be-used)), not stored.

### GitLinkStateMapping

`link`, `trigger` (`branch_created`, `pr_opened`, `pr_ready`, `pr_merged`, `pr_closed`), `state` (FK, SET_NULL). Unique (`link`, `trigger`). No row means unset. A row whose state is null or deleted also acts as unset, and is flagged to project admins. The state must belong to the link's project and not be a triage state.

## Activity

### GitPullRequest

`repository`, `number`, `provider_id`, `title`, `web_url`, `author` (FK GitProviderAccount), `author_has_write_access`, `state` (`open`, `closed`, `merged`), `is_draft`, `head_branch`, `base_branch`, `head_sha`, `ci_status` (`none`, `pending`, `success`, `failure`), `provider_updated_at`, `ignored_reference_count`, `created_via_plane_by`. Unique (`repository`, `number`). The description is parsed and not stored. An update older than `provider_updated_at` is discarded.

### GitBranch

`repository`, `name`, `web_url`, `head_sha`, `is_deleted`, `created_via_plane_by`. Unique (`repository`, `name`). Deleted branches are hidden from the panel.

### GitCommit

`repository`, `sha`, `message` (first 1,000 characters), `web_url`, `author_name` (display only), `pusher` (FK GitProviderAccount), `committed_at`. Unique (`repository`, `sha`). Stored only when it references an item.

### GitWorkItemReference (`ProjectBaseModel`, project = the item's)

`issue`, exactly one of `pull_request` / `branch` / `commit` (check constraint), `sources` (subset of `branch`, `title`, `description`, `commit`), `is_working`, `is_closing`. Unique per (`issue`, target). Rewritten as a set each time the target is processed.

### GitStateTransition (append-only)

`issue`, `cause` (such as `pr:<uuid>:merged` or `commit:<sha>`), `from_state`, `to_state`, `credited_to`, `account`, `credit_basis` (`personal`, `match`, `email`, `bot`), `result` (`moved`, `skipped`), `reason`, `delivery` (FK, SET_NULL). Unique (`issue`, `cause`), without the soft-delete condition.

### GitPullRequestComment

`pull_request` (1:1), `connection` (FK, SET_NULL; the author), `provider_comment_id`, `body_hash`, `detail_level`, `refresh_requested_at`, `last_written_at`. With several links to one repository, the oldest usable link's connection writes it.

## People

### GitProviderAccount

`base_url`, `provider_account_id`, `login`, `display_name`, `email` (as reported by the provider for that account), `is_bot`, `fetched_at` (24-hour cache). Unique (`workspace`, `base_url`, `provider_account_id`).

### GitAccountMatch

`account` (1:1), `member` (FK User), `confirmed_by`, `confirmed_at`. Suggestions are computed when requested from provider email, names and commit author emails, and are never used for credit until confirmed.

## Log

Both are hard-deleted after 30 days, and masked before insert.

### GitEventDelivery

`connection` (SET_NULL), `repository` (nullable), `delivery_key`, `event_type`, `headers`, `payload` (JSON), `status` (`pending`, `processing`, `processed`, `ignored`, `failed`), `error`, `attempts`, `received_at`, `due_at` (earliest time of the next attempt), `processed_at`, `replay_of`. Unique (`connection`, `delivery_key`). A replay is a new row whose key is derived from its own id.

### GitDeliveryOutcome

`delivery`, `project`, `summary`, `error`. Kept apart so that a project admin sees only their own projects' outcomes.

### GitApiCallLog

`connection`, `repository` (nullable), `purpose` (`test`, `list_repositories`, `sync`, `comment`, `action`, `webhook_admin`, `auth`), `method`, `url`, `request_headers`, `response_status`, `response_headers`, `response_body` (first 2 KB; null for `auth`), `duration_ms`, `error`, `private_to` (the owner, for personal repository listings).

## Legacy

### GitIssueMirror

`issue`, `repository`, `provider_issue_id`, `provider_issue_number`, `web_url`, `comments` (JSON pairs of provider and Plane comment ids), `legacy_id` (unique).

### GitLegacyMigration

`workspace` (1:1), `status` (`pending`, `copied`, `verified`, `failed`), `counts` (expected and copied), `error`, `verified_at`, `scrubbed_at`.

## Changes to existing models

| Model | Change |
|-------|--------|
| `IssueActivity` | Add nullable `source_metadata` JSON |
| `BotTypeEnum` | Add `GIT_SYNC` |
| `InstanceConfiguration` | New `GIT_SYNC` rows: `GIT_SYNC_GITHUB_APP_ID`, `_APP_SLUG`, `_APP_CLIENT_ID`, `_APP_CLIENT_SECRET`\*, `_APP_PRIVATE_KEY`\*, `_APP_WEBHOOK_SECRET`\*, `_OAUTH_CLIENT_ID`, `_OAUTH_CLIENT_SECRET`\*; `GIT_SYNC_GITLAB_HOST`, `_CLIENT_ID`, `_CLIENT_SECRET`\* (\* encrypted, write-only) |

Migrations are additive. Legacy tables are dropped in 1.17, outside this plan.
