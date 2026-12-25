# Data Model: Git Sync

All models live in `apps/api/plane/db/models/git_sync/`, inherit Plane's `BaseModel` (UUID pk, `created_at/updated_at`,
`created_by/updated_by`) unless noted, and are workspace-scoped through an explicit `workspace` FK (soft-delete via
`SoftDeletionModel` is used only where history must survive unlinking). Table names are prefixed `git_sync_`.

## GitSyncWorkspaceSettings
One row per workspace.
| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne Workspace | |
| enabled | bool, default True | FR-043 flag |
| summary_comment_enabled | bool, default True | FR-034 |
| default_mappings | JSON | keys per `MAPPING_KEYS`; used to prefill new links (FR-024) |
| bot | FK User, null | Git Sync bot (FR-030) |
| legacy_migrated_at | datetime, null | FR-044 guard |

## GitSyncConnection
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| provider | enum `github` \| `gitlab` | |
| kind | enum `workspace` \| `personal` | |
| owner | FK User, null | required iff `kind=personal` |
| shared_with_workspace | bool, default False | only meaningful for personal (FR-010) |
| base_url | URL | `https://github.com`, `https://gitlab.com`, or admin-entered; HTTP allowed |
| insecure_transport | bool | derived: scheme is `http` (UI warning) |
| account_name | str | org/group/user |
| provider_account_id | str | for personal: attribution match (FR-027) |
| installation_id | str, null | GitHub App installation |
| app_id | str, null | GHES only |
| status | enum `active` \| `needs_reauthorization` \| `error` \| `revoked` | |
| status_detail | str | non-secret reason |
| credentials_encrypted | text | token / private key / refresh token JSON, Fernet |
| webhook_secret_encrypted | text | |
| webhook_registration_status | enum `registered` \| `manual_required` \| `failed` \| `n/a` | |
| ca_bundle | text, null | PEM (public data; not secret) |
| last_synced_at | datetime, null | |

Constraints: unique `(workspace, provider, base_url, installation_id)` for workspace kind where installation present;
unique `(workspace, owner, provider, base_url, provider_account_id)` for personal. Webhook URL is derived from `id`.
**Never serialized**: `credentials_encrypted`, `webhook_secret_encrypted`. The plaintext webhook secret is returned
exactly once in the create / regenerate response.

## GitRepository
Stored once per instance (not workspace scoped, FR-012 / Key Entities); contains no workspace activity.
| Field | Type |
|---|---|
| host | str (normalised host[:port]) |
| provider_id | str |
| full_name | str |
| default_branch | str |
| visibility | enum `public` \| `private` \| `internal` |
| html_url | URL |

Unique `(host, provider_id)`. Not exposed directly: API returns it only joined through a link of the caller's workspace.
Visibility/default branch are refreshed from events received per workspace but are non-sensitive provider metadata.

## GitRepositoryLink
Repository ↔ project ↔ connection.
| Field | Type | Notes |
|---|---|---|
| workspace, project | FK | |
| repository | FK GitRepository | |
| connection | FK GitSyncConnection | connection the link was made through (FR-012) |
| mappings | JSON | `{branch_created, pr_opened, pr_ready, pr_merged, pr_closed}` → State id or null (FR-024) |
| hide_drafts | bool, default False | FR-023 |
| deleted_at | datetime, null | soft delete = unlink (FR-013) |

Unique `(project, repository, connection)` where `deleted_at is null`. Validation: every mapped state belongs to the
project; connection belongs to the workspace and `usable_by(request.user)`.

## GitBranch / GitPullRequest / GitCommit
Scoped to the **receiving** workspace and repository (FR-014).
- **GitBranch**: workspace, repository, name, url, head_sha, is_default, `provider_updated_at`. Unique `(workspace, repository, name)`.
- **GitPullRequest**: workspace, repository, number, provider_id, title, body_excerpt (≤ 2 KB), author_login, author_provider_id, author_public_email, state (`open`/`merged`/`closed`), is_draft, ci_status (`pending`/`success`/`failure`/`none`), url, head_branch, base_branch, merged_at, `provider_updated_at`. Unique `(workspace, repository, number)`.
- **GitCommit**: workspace, repository, sha, message (≤ 2 KB), author_name, author_email, authored_at, url, on_default_branch, `last_seen_at`. Unique `(workspace, repository, sha)`.

## GitWorkItemReference
Ties a work item to exactly one of branch/PR/commit.
| Field | Type | Notes |
|---|---|---|
| workspace, issue | FK | |
| branch / pull_request / commit | nullable FKs, CHECK exactly one | |
| found_in | enum `branch` \| `title` \| `description` \| `message` | |
| is_closing | bool | closing keyword present |
| is_current | bool | False when identifier removed by edit (history kept) |
| applied_events | JSON list | event kinds already applied (idempotency, R-07) |

Unique `(issue, branch)`, `(issue, pull_request)`, `(issue, commit)` (partial, each where the FK is set).

## GitSummaryComment
| Field | Type |
|---|---|
| workspace, pull_request | FK |
| connection | FK (connection used to write) |
| provider_comment_id | str, null |
| fingerprint | char(64) |
| last_written_at | datetime |

Unique `(workspace, pull_request)` — enforces exactly one comment (FR-031, SC-006).

## GitSyncDelivery (inbound; also the intake store)
| Field | Type | Notes |
|---|---|---|
| connection | FK | |
| delivery_id | str | provider id or body hash |
| event_type | str | |
| repository_full_name | str | |
| payload | JSON | secrets masked; ≤ 5 MiB, oversized rejected |
| status | enum `received` \| `processed` \| `ignored` \| `failed` \| `skipped_disabled` | |
| error | text | |
| received_at / processed_at | datetime | latency metric |
| replay_count | int | |

Unique `(connection, delivery_id)`. Retained 30 days.

## GitSyncOutboundLog
connection, method, url (masked), request_headers (masked JSON), response_status, response_headers (masked JSON),
duration_ms, response_body (first 2048 bytes, masked), error, `repository_link` FK null (for project-admin filtering),
`created_at`. Retained 30 days; indexed on `(connection, created_at)`.

## State transitions

- **Connection.status**: `active → needs_reauthorization | error | revoked` (token expiry / 401 / uninstall webhook,
  notifies owner and, for workspace connections, workspace admins); `needs_reauthorization → active` after
  re-authorization or successful *Test connection*.
- **GitPullRequest.state**: `open → merged | closed`; `closed → open` (reopen); draft flag toggles independently.
  Out-of-order updates are ignored when `event.updated_at < provider_updated_at`.
- **Delivery.status**: `received → processed | ignored | failed | skipped_disabled`; replay sets it back to `received`.
- **Link**: `active → unlinked (soft delete)`; new events ignored thereafter, panel history retained.

## Relationships (summary)
Workspace 1—1 Settings; Workspace 1—* Connection; Connection 1—* Link *—1 Repository; Project 1—* Link;
Repository 1—* Branch/PR/Commit (per workspace); Issue *—* (Branch|PR|Commit) via Reference; PR 1—1 SummaryComment;
Connection 1—* Delivery, OutboundLog.

## Legacy mapping (FR-044)
`WorkspaceIntegration(github)` → Connection (`needs_reauthorization`), `GithubRepository` → GitRepository (de-duplicated by
`(github.com, repository_id)`), `GithubRepositorySync` → GitRepositoryLink (default mappings empty). `GithubIssueSync` and
`GithubCommentSync` are left intact and not migrated (they track the old issue-import sync, which is out of scope).
