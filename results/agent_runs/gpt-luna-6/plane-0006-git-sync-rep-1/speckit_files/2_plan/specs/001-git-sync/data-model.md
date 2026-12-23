# Git Sync Data Model

This model is provider-neutral and lives alongside the current Django integration models. Plane workspace/project/user/state/work-item records remain the source of truth for authorization and planning data. Provider credentials and raw delivery bodies are treated as sensitive data.

## Entities

### GitSyncSettings

Workspace-level Git Sync configuration; one record per workspace.

| Field | Meaning / validation |
|---|---|
| `workspace` | Unique FK to `Workspace`; cascade with workspace deletion. |
| `enabled` | Per-workspace feature switch, gated by instance/release eligibility. |
| `summaries_enabled` | Boolean; defaults to true. |
| `default_state_groups` | Mapping from supported event key to a Plane state group (backlog, unstarted, started, completed, cancelled). Unmapped events stay unmapped. |
| `git_sync_actor` | FK to the workspace Git Sync system/member actor used when no provider actor maps to a Plane member. |

Workspace defaults use state groups because Plane states belong to individual projects. On link creation, each configured group resolves to an available state in the linked project's state set; missing groups remain unset. Project administrators can then select exact project states.

### GitConnection

An authorization to access a Git provider for a workspace or a workspace member.

| Field | Meaning / validation |
|---|---|
| `workspace` | FK to `Workspace`; scopes access and feature entitlement. |
| `owner` | Nullable FK to `User`; null means workspace connection, non-null means personal connection. Owner must be an active workspace member. |
| `provider` | `github` or `gitlab`. |
| `provider_kind` | `github_cloud`, `github_enterprise`, `gitlab_cloud`, or `gitlab_self_managed`. |
| `base_url` | Normalized HTTPS provider origin/API base. Required for self-managed; cloud uses fixed provider origins. Reject user/password/query/fragment components and invalid schemes/ports. |
| `provider_account_id`, `account_name` | Stable remote account identity and display name; unique by provider instance and account identity within scope. |
| `credential_ciphertext` | Encrypted JSON credential bundle. Never included in serializers, logs, diagnostics, or API errors. Encryption/decryption failure aborts the operation. |
| `status` | `pending`, `active`, `reauthorization_required`, `revoked`, or `error`. |
| `connected_by`, `last_tested_at`, `last_error_code` | Audit/test state; no secret values in error fields. |
| `created_at`, `updated_at`, `deleted_at` | Standard model lifecycle timestamps. |

Only workspace admins can create/manage workspace connections. A member can manage their own personal connection; project admins may select an available personal connection for linking and outbound operations. Personal connection selection never grants access to a work item.

### GitRepository

Canonical remote repository identity. It can be granted through more than one connection and linked to more than one Plane project.

| Field | Meaning / validation |
|---|---|
| `provider`, `provider_instance` | Provider and normalized origin; distinguishes separate Enterprise/self-managed instances. |
| `provider_repository_id` | Stable provider ID, unique with provider and instance. |
| `owner_path`, `name`, `web_url`, `api_url` | Provider identifiers/addresses; URLs must match the configured provider instance. |
| `default_branch` | Most recently fetched default branch; may be unset if provider does not report one. |
| `is_private`, `is_archived` | Current provider flags. |
| `last_fetched_at` | Repository metadata refresh time. |

### GitRepositoryGrant

Join between a connection and a repository proving which connection can access that remote repository.

| Field | Meaning / validation |
|---|---|
| `connection` | FK to `GitConnection`. |
| `repository` | FK to `GitRepository`. |
| `permission_summary` | Normalized non-secret access/capability summary. |
| `last_verified_at` | Last successful access verification. |

Unique constraint: `(connection, repository)`. A revoked connection removes or disables its grants, without deleting activity history.

### ProjectRepositoryLink

Relationship between a Plane project and a repository, including the connection used for provider calls and project-specific automation.

| Field | Meaning / validation |
|---|---|
| `project` | FK to `Project`; project must belong to the same workspace as the connection. |
| `repository` | FK to `GitRepository`. |
| `connection` | FK to `GitConnection`; must have a current `GitRepositoryGrant` for this repository. |
| `state_mappings` | Mapping from supported event keys to exact `State` IDs in this project. Only non-deleted states in the link's project are valid. |
| `linked_by`, `linked_at`, `unlinked_at` | Audit/lifecycle. An unlinked record remains available for historical access and is not used to associate new events. |

Unique active link: `(project, repository)`. One repository may have active links to any number of projects. New links copy workspace default state groups by resolving each to the project's state; admins can override those mappings.

### GitActivity

Normalized branch, pull/merge request, or commit, keyed by provider identity and repository.

| Field | Meaning / validation |
|---|---|
| `repository` | FK to `GitRepository`. |
| `kind` | `branch`, `pull_request` (includes GitLab merge requests), or `commit`. |
| `provider_activity_id` | Stable provider ID or normalized key (branch ref, pull/merge request number, commit SHA); unique with repository and kind. |
| `title`, `branch_name`, `state`, `is_draft`, `ci_status` | Normalized display and lifecycle fields; optional where not meaningful. Draft requests remain stored for automation but are omitted from the Development panel until ready. |
| `author_provider_id`, `author_name`, `author_email` | Provider actor metadata; do not assume event sender always equals activity actor. |
| `provider_url`, `target_branch`, `head_sha`, `opened_at`, `updated_at`, `merged_at` | Provider link, branch context, and event timestamps. |
| `last_delivery_at`, `payload_version` | Reconciliation metadata for out-of-order deliveries. |

The Development query returns linked branches and non-draft pull/merge requests, plus at most 20 most recent commits per work item. Ordering uses provider update time then stable provider identity.

### WorkItemGitReference

Association between a Git activity and a Plane `Issue`.

| Field | Meaning / validation |
|---|---|
| `activity` | FK to `GitActivity`. |
| `issue` | FK to `Issue`; its workspace must equal the repository link workspace used for association. |
| `source_field` | `branch_name`, `request_title`, `request_description`, or `commit_message`. |
| `matched_identifier` | Case-preserving provider text that matched the normalized Plane identifier. |
| `is_closing_reference` | Whether supported closing-keyword syntax preceded the identifier. |
| `first_seen_at`, `last_seen_at` | Reference lifecycle. |

Unique constraint: `(activity, issue)`. Identifier matching is case-insensitive and resolves against all projects in the workspace, not only the project that linked the repository. Work-item permissions are applied when reading this association.

### GitSummaryComment

Tracks the single Plane-authored summary comment maintained on one pull/merge request.

| Field | Meaning / validation |
|---|---|
| `activity` | One-to-one FK to a pull/merge-request `GitActivity`. |
| `connection` | FK to the connection used for provider writes; must have repository grant. |
| `provider_comment_id` | Remote comment ID; unique for provider instance. |
| `body_hash`, `last_published_at`, `last_error_code` | Update/idempotency metadata; errors contain no credentials. |

The summary body is rendered from currently resolved references and the Plane item identifier, title, state, priority, assignees, and authorized Plane link. More than 10 references are rendered in a provider-supported collapsible section when available.

### GitSyncDelivery

Durable inbox entry for each accepted inbound provider event.

| Field | Meaning / validation |
|---|---|
| `provider`, `provider_instance`, `delivery_key` | Provider identity and delivery ID; unique together to prevent duplicate processing. |
| `connection`, `repository` | Nullable until identity resolution; resolved connection/repository when known. |
| `event_type`, `action` | Normalized event classification. |
| `encrypted_payload`, `sanitized_payload` | Encrypted original body for authorized replay and a redacted structured view for diagnostics. |
| `status` | `accepted`, `queued`, `processing`, `succeeded`, `ignored`, or `failed`. |
| `attempt_count`, `received_at`, `processed_at`, `replayed_at` | Retry and replay audit. |
| `result_summary`, `error_code` | Safe operational result; exclude credential values and unfiltered provider response content. |

Authentication is verified against original raw bytes before a delivery is stored. Replay reuses the normal idempotency key and processing service; it does not create another delivery or bypass link/permission rules.

### GitSyncProviderCall

Outbound provider request diagnostics, associated with a delivery or user action.

| Field | Meaning / validation |
|---|---|
| `workspace`, `connection`, `repository_link`, `delivery` | Scope for authorization and project filtering. |
| `method`, `address` | HTTP method and normalized provider URL; never include credentials/query secrets. |
| `request_headers`, `response_status`, `response_headers` | Allowlisted/redacted non-secret metadata. |
| `response_excerpt` | At most the first 2 KB after secret redaction. |
| `duration_ms`, `result_code`, `created_at` | Timing and result classification. |

Workspace admins can see all workspace calls. Project admins can see only calls associated with links in their project. Remove diagnostics after 30 days.

## Relationships

```text
Workspace ──1:1── GitSyncSettings
Workspace ──1:N── GitConnection ──N:M── GitRepository
GitConnection ──1:N── GitRepositoryGrant ──N:1── GitRepository
Project ──N:M── GitRepository (through ProjectRepositoryLink and selected connection)
GitRepository ──1:N── GitActivity ──N:M── Issue (through WorkItemGitReference)
GitActivity ──0:1── GitSummaryComment
GitConnection / GitRepository / ProjectRepositoryLink ──1:N── GitSyncDelivery / GitSyncProviderCall
```

## Lifecycle and invariants

1. Connection setup validates identity and permissions before activation. Credentials are encrypted on write and never included in regular reads, errors, or logs. Self-managed network policy and CA bundle are connection-scoped.
2. Repository discovery creates or refreshes canonical repository metadata and a connection grant. Linking requires an active grant and a same-workspace project.
3. A webhook is authenticated, uniquely persisted, then queued. Only active project links may add new references, activity, or automation effects. Duplicate deliveries and duplicate normalized activities are no-ops.
4. A work-item reference can target any matching item in the same workspace. State automation uses the project's exact mapped state; it never moves an item from a completed state to a non-completed state. Actor resolution order is matching personal connection, matching provider/public or commit-author email, then workspace Git Sync actor.
5. Unlinking stops new associations through that link but keeps previously recorded references and visible history. A repository with no active links retains its history; commit-only activity is eligible for deletion after 90 days.
6. Delivery and provider-call diagnostics are retained for at least the 30-day inspection window and then purged by scheduled cleanup. Raw event bodies are encrypted at rest and exposed only through a redacted view.
7. Disabling Git Sync for a workspace blocks settings and user-facing Git Sync actions while preserving historical data. Re-enabling restores access to retained records.
