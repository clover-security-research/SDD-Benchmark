# Data Model: Git Sync

All models extend the repo's `BaseModel` (UUID pk, audit fields, soft delete) unless noted; workspace-scoped models extend a workspace-owned base. Tables use the `git_sync_` prefix. Credentials are Fernet-encrypted text and never serialized.

## GitSyncSettings (per workspace)
- `workspace` (1:1), `enabled` (bool, default = instance is self-managed), `summary_comment_enabled` (bool, default true), `bot_user` (FK User, null), `legacy_migrated_at` (datetime, null), `default_state_mappings` (JSON; per-event state-group defaults applied to new links).

## Connection
- `workspace` (FK), `provider` (github | gitlab), `kind` (github_app_cloud | github_app_ghes | gitlab_token | personal_github | personal_gitlab), `scope` (workspace | personal), `owner` (FK User, null; required for personal), `shared_with_workspace` (bool, personal only, default false)
- `base_url` (URL; provider default for cloud), `allow_insecure_http_ack` (bool, must be true when scheme is http), `ca_bundle` (text, null; PEM, validated)
- `account_login`, `external_account_id`, `installation_id` (GitHub App), `app_id`
- Encrypted write-only: `access_token`, `refresh_token`, `private_key`, `webhook_secret`; `webhook_token` (opaque URL token, unique, not secret-equivalent to the signing secret)
- `status` (healthy | needs_reauth | error), `status_message`, `last_checked_at`, `token_expires_at`
- Constraints: personal ⇒ owner not null; unique `(workspace, provider, base_url, external_account_id, owner)` where not deleted. Index `(provider, installation_id)` for the shared github.com endpoint.

## Repository (global, one per host+external id)
- `provider`, `host` (normalized from the connection), `external_id` (string), `full_name`, `html_url`, `default_branch`, `is_public` (bool), `unlinked_at` (datetime, null)
- Unique `(provider, host, external_id)`. Holds no workspace data.

## RepositoryLink
- `workspace`, `project` (FK), `repository` (FK), `connection` (FK), `created_by`, `status` (active | disconnected)
- Mappings (nullable FK State each, same project): `state_on_branch_created`, `state_on_pr_opened`, `state_on_pr_ready`, `state_on_pr_merged`, `state_on_pr_closed`
- Options: `hide_drafts` (bool), `show_details_on_public` (bool)
- `legacy_source_id` (string, null) for idempotent migration
- Unique `(project, repository)` where not deleted. Multiple projects per repository allowed. Workspace defaults for mappings live in `GitSyncSettings.default_state_mappings` (JSON of state-group → applied at link creation) .

## Branch
- `workspace`, `connection`, `repository`, `name`, `url`, `head_sha`, `deleted_on_provider` (bool). Unique `(workspace, repository, name)`.

## PullRequest
- `workspace`, `connection`, `repository`, `external_id`, `number`, `title`, `description`, `author_login`, `author_external_id`, `state` (open | merged | closed), `is_draft`, `ci_status` (pending | success | failure | none), `head_branch`, `base_branch`, `url`, `merged_at`, `actor_user` (FK User, null; resolved attribution)
- Unique `(workspace, repository, external_id)`.

## Commit
- `workspace`, `connection`, `repository`, `sha`, `message`, `author_name`, `author_login`, `author_email_verified` (bool), `authored_at`, `url`, `branch_name`. Unique `(workspace, repository, sha)`. Retention: delete when repository `unlinked_at` older than 90 days.

## WorkItemReference
- `workspace`, `issue` (FK Issue), exactly one of `branch` | `pull_request` | `commit` (check constraint), `sources` (array: branch_name | title | description | commit_message), `is_closing` (bool), `active` (bool; false when reference removed from PR text)
- Unique per `(issue, target)`.

## GitSyncTransition (idempotency guard)
- `issue`, `source_kind` (pr | commit | branch), `source_id` (uuid), `event_kind` (branch_created | pr_opened | pr_ready | pr_merged | pr_closed | closing_commit), `from_state`, `to_state`, `actor`. Unique `(issue, source_kind, source_id, event_kind)`.

## PRSummaryComment
- `workspace`, `connection`, `pull_request` (1:1), `provider_comment_id`, `fingerprint` (sha256), `last_rendered_at`.

## EventDelivery
- `workspace` (from connection), `connection`, `delivery_id`, `event_type`, `repository_external_id`, `payload` (JSON, secret keys masked), `status` (received | processed | ignored | failed), `error`, `received_at`, `processed_at`, `attempt_count`. Unique `(connection, delivery_id)`.

## SyncLogEntry
- `workspace`, `connection` (null-able), `link` (FK RepositoryLink null; used for project-admin scoping), `direction` (inbound | outbound), `delivery` (FK, inbound), `method`, `url`, `request_headers` (masked), `response_status`, `response_headers` (masked), `duration_ms`, `body_excerpt` (≤2 KB, masked), `result`, `error`, `created_at`. Hard-deleted after 30 days. Indexes on `(workspace, created_at)`, `(link, created_at)`.

## Relationships
Workspace 1—1 GitSyncSettings; Workspace 1—* Connection; Connection 1—* RepositoryLink *—1 Repository; Project 1—* RepositoryLink; Repository 1—* Branch/PullRequest/Commit (scoped by workspace); Issue *—* (Branch|PullRequest|Commit) via WorkItemReference.

## State transitions
- Connection.status: healthy ⇄ error; any → needs_reauth on 401/403 or undecryptable credential; needs_reauth → healthy after credential replace + passing test.
- RepositoryLink.status: active → disconnected (connection deleted, access lost, personal sharing withdrawn) → active when restored.
- PullRequest.state: open → merged | closed; closed → open (reopen); draft toggles `is_draft`. Item state moves only via `GitSyncTransition` and never out of the Completed group.
- EventDelivery.status: received → processed | ignored | failed; failed → received on replay.
