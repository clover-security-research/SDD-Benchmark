# Data Model: Git Sync

Git Sync records live in PostgreSQL through Django models. All records are workspace-scoped directly or through their parent repository/project link. UUID primary keys and audit timestamps should follow the existing `BaseModel`/`ProjectBaseModel` conventions. Provider credentials and webhook secrets are encrypted at rest and excluded from API serializers.

## ProviderConnection

Represents a workspace authorization or a member's personal authorization for one provider account or installation.

| Field | Type / rule | Notes |
|---|---|---|
| `id` | UUID, primary key | Public identifier |
| `workspace` | FK, required | Tenant boundary |
| `provider` | enum: `github` / `gitlab` | Provider family |
| `scope` | enum: `workspace` / `personal` | Determines owner and permissions |
| `owner` | nullable user FK | Required for personal connections |
| `created_by` | user FK | Actor who added workspace connection |
| `account_id`, `account_login`, `account_name` | provider identity | Avoid using mutable display name as identity key |
| `base_url` | normalized HTTPS URL | Canonical provider API/web URL; public cloud defaults are normalized |
| `credential_ciphertext` | encrypted text/JSON | Access/refresh token or installation credential material; never returned |
| `certificate_bundle` | protected text/blob reference, nullable | Optional CA bundle for self-managed installations |
| `status` | enum: active, needs_attention, revoked, disconnected | Updated after permission/expiry checks |
| `last_verified_at` | nullable timestamp | Most recent successful test |
| `webhook_secret_ciphertext` | encrypted nullable text | Displayed only in the creation response |
| `webhook_secret_created_at` | nullable timestamp | Distinguishes first-time display from later retrieval |

**Validation**: personal scope requires `owner`; workspace scope requires workspace-admin management. `(workspace, provider, scope, owner, base_url, account_id)` must be unique for active connections. URLs reject embedded credentials and non-HTTPS schemes in production. Secrets are only decrypted inside provider adapter calls.

## GitRepository

Canonical provider repository identity, independent of any Plane project.

| Field | Type / rule | Notes |
|---|---|---|
| `id` | UUID, primary key | Plane identifier |
| `workspace` | FK, required | Repository and history tenant boundary |
| `provider` | enum | GitHub or GitLab |
| `host` | normalized hostname/base URL | Separates self-managed instances |
| `provider_repository_id` | string, required | Provider-stable ID; string supports provider ID formats |
| `owner_path`, `repository_path`, `name` | strings | Current human-readable identity |
| `web_url`, `default_branch` | nullable strings | Provider link and branch action base |
| `visibility` | nullable string | Provider-reported visibility |
| `last_synced_at` | nullable timestamp | Last successful metadata refresh |

**Validation**: unique `(workspace, provider, host, provider_repository_id)`. Display URL is data only; it is never used as an outbound request target.

## ProjectRepositoryLink

Associates a project with a shared repository and records which connection authorizes provider actions for that project.

| Field | Type / rule | Notes |
|---|---|---|
| `id` | UUID, primary key | |
| `project` | FK, required | Existing Plane project |
| `repository` | FK, required | Canonical repository |
| `connection` | FK, required | Must authorize the repository |
| `linked_by` | user FK | Audit actor |
| `linked_at`, `unlinked_at` | timestamps | Soft unlink preserves development history |
| `event_state_mappings` | JSON or normalized child rows | Optional mapping for branch-created, PR/MR-opened, ready, merged and closed-unmerged |
| `closing_keywords` | JSON/text array, default provider-compatible set | Used for title/description/commit reference resolution |

**Validation**: at most one active link for `(project, repository)`. The selected connection must belong to the same workspace and have read/action access. Mapping state IDs must belong to the linked project; absent mappings mean no transition.

## DevelopmentRecord

Normalized provider object snapshot: branch, pull/merge request, or commit.

| Field | Type / rule | Notes |
|---|---|---|
| `id` | UUID, primary key | |
| `repository` | FK, required | Preserved when project link is removed |
| `kind` | enum: branch, pull_request, merge_request, commit | Provider terminology normalized for UI |
| `provider_object_id` | string, required | Provider stable ID or commit SHA/ref key |
| `head_ref`, `base_ref` | nullable strings | Branch names where applicable |
| `title`, `description`, `message` | text | Provider snapshot used for resolution and display |
| `url` | URL, required when provider supplies it | Opens provider page |
| `author_provider_id`, `author_login`, `author_email` | nullable strings | Used for identity matching; email is access-controlled |
| `state`, `is_draft`, `ci_status` | nullable enum/boolean | Provider status snapshot |
| `provider_updated_at`, `observed_at` | timestamps | Ordering and freshness |
| `summary_comment_id`, `summary_comment_connection_id` | nullable strings/FK | Stable target for in-place comment updates |
| `unlinked_cleanup_at` | nullable timestamp | Supports 90-day history cleanup when no active link remains |

**Validation**: unique `(repository, kind, provider_object_id)`. PR/MR draft records remain stored but are excluded from default panel responses. Item responses return at most 20 recent commits.

## WorkItemReference

Many-to-many association between a development record and a Plane issue/work item.

| Field | Type / rule | Notes |
|---|---|---|
| `id` | UUID, primary key | |
| `development_record` | FK, required | |
| `issue` | FK, required | Plane `Issue` |
| `source_text` | text | Matched identifier text; omit or redact from restricted API payloads if needed |
| `source_field` | enum: branch, title, description, commit_message | Diagnostic provenance |
| `closing_intent` | boolean | Whether a configured closing keyword matched |
| `first_seen_at`, `last_seen_at` | timestamps | Reprocessing updates last-seen value |

**Validation**: unique `(development_record, issue)`. Identifier matching is case-insensitive and workspace-wide. Ignore malformed, deleted, duplicate and unauthorized references; resolve valid identifiers once per record.

## SyncDelivery and SyncAttempt

Durable inbound receipt and append-only processing/provider-operation attempts.

**SyncDelivery fields**: workspace, connection, provider, host, provider delivery ID, event type, received timestamp, payload ciphertext or minimized normalized payload, status (`received`, `queued`, `processed`, `failed`, `ignored`), replay count, processed timestamp, linked repository/project references, error category. Unique `(provider, host, provider_delivery_id)` prevents duplicate effects.

**SyncAttempt fields**: delivery or outbound operation, attempt number, started/finished timestamps, outcome, provider HTTP status, safe error code/message, redacted diagnostic excerpt (maximum 2 KB), replay actor, and request correlation ID. Never store authorization/cookie/signature headers or raw secret values. Retain delivery and attempts for 30 days, then delete with the scheduled cleanup job.

## WorkspaceGitSyncSettings and GitSyncBot

- `WorkspaceGitSyncSettings`: one row per workspace; `summary_comments_enabled` defaults true for newly created workspaces; includes legacy migration status and completion timestamp.
- `GitSyncBot`: workspace actor used when provider identity cannot be matched to a member. Reuse the existing workspace bot/user representation where available; do not create one bot per delivery.

## State and Automation Transitions

1. A provider delivery is authenticated and deduplicated before processing.
2. The delivery resolves to a repository, then only its active `ProjectRepositoryLink` rows receive new project activity.
3. Provider object snapshots are upserted. Work-item references are replaced/upserted idempotently from the latest relevant text.
4. For each linked project, apply only configured event mappings. A closing keyword maps to the configured merged state only on a merged PR/MR or a default-branch commit.
5. Do not transition a completed item backwards. Persist state and emit activity/notifications through the existing issue activity task with matched member or Git Sync bot attribution.
6. When summary comments are enabled, update the stored single provider comment for that PR/MR using the repository link's connection. If references disappear, update the existing comment to the current set rather than creating another.

## Legacy Data Mapping

`GithubRepository` becomes one canonical `GitRepository` per workspace/provider host/repository ID. Each legacy `GithubRepositorySync` becomes an active `ProjectRepositoryLink` with the original project and existing workspace connection where recoverable. Preserve old rows and issue/comment sync history; the migration marker makes repeat first-open requests safe. If no usable connection is recoverable, keep the repository/link visible as requiring attention and do not claim provider actions are available.
