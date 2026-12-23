# Git Sync Data Model

This design maps the specification's “work item” to Plane's existing `Issue` model. Workspace ownership is explicit on shared/provider records; project links and issue-related activity use existing workspace/project relations. Secret fields are encrypted and excluded from response serializers.

## Entities

### ProviderConnection

One workspace-owned or member-owned authorization to a provider account or instance.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID, primary key | Stable connection identifier |
| `workspace` | FK → Workspace | Required tenant boundary |
| `owner_type` | enum: workspace/member | Determines management rules |
| `owner_member` | nullable FK → WorkspaceMember | Required only for member-owned connections |
| `provider` | enum: github/gitlab | Provider adapter selection |
| `host_url` | URL | Canonical provider base URL; public SaaS defaults to its official host |
| `account_id` | string | Provider account, installation, organization, group, or user ID |
| `account_name` | string | Display name for settings and picker |
| `auth_mode` | enum | GitHub App, OAuth user, group token, personal token, or host OAuth app |
| `credentials_ciphertext` | encrypted text/JSON | Access/refresh token, App private key, client secret; never serialized |
| `ca_bundle_ciphertext` | nullable encrypted text | Optional custom CA bundle |
| `webhook_secret_ciphertext` | nullable encrypted text | Used only by provider verification; plaintext shown once at provisioning only |
| `webhook_route_key` | opaque random string | Non-secret routing component, independently revocable |
| `status` | enum: pending/active/degraded/revoked/error | Connection health |
| `capabilities` | JSON object | Detected repository, webhook, PR, CI, and action capabilities |
| `last_tested_at`, `last_success_at` | nullable datetime | Diagnostics/health metadata |
| `created_by`, `updated_by` | nullable FK → User | Audit metadata |

**Relationships and constraints**: belongs to one workspace and exactly one owner scope. Member-owned connection owner must be a workspace member in the same workspace. `(workspace, provider, host_url, account_id, owner scope)` is unique where account identity is known. Status updates never alter encrypted credentials as a side effect.

### CodeRepository

Canonical code-host repository record, shared between project links.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID, primary key | Plane identifier |
| `workspace` | FK → Workspace | Prevent cross-workspace resolution |
| `provider` | enum | GitHub or GitLab |
| `host_url` | URL | Host used for provider API and links |
| `provider_repository_id` | string | Stable ID supplied by provider |
| `namespace`, `name` | strings | Current display path |
| `default_branch` | nullable string | Used as branch action base |
| `visibility` | nullable enum/string | Provider-reported visibility |
| `web_url` | URL | Canonical repository browser URL |
| `last_seen_at` | nullable datetime | Provider refresh metadata |

**Constraints**: unique `(workspace, provider, host_url, provider_repository_id)`. Repository identity is not the connection identity; multiple eligible connections can expose the same repository.

### RepositoryProjectLink

Connects one repository to one project, along with the connection and that project's event mappings.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID, primary key | Link identifier |
| `workspace` | FK → Workspace | Denormalized tenant scope |
| `project` | FK → Project | Project receiving activity and mappings |
| `repository` | FK → CodeRepository | Shared canonical repository |
| `connection` | FK → ProviderConnection | Connection used to browse and perform actions |
| `event_state_map` | JSON or nullable State FKs | Independent targets for branch-created, PR-opened, PR-ready, PR-merged, PR-closed-unmerged |
| `linked_by` | FK → User | Audit actor |
| `linked_at`, `unlinked_at` | datetime | Unlink is a soft transition to preserve history |

**Constraints**: unique active `(project, repository)`. Project, repository, and connection must share a workspace; the connection must be authorized to access the repository. A state target must belong to the linked project. On unlink, existing activity/reference rows remain and future deliveries ignore the inactive link.

### DevelopmentActivity

Normalized external branch, pull/merge request, or commit displayed on a work item.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID, primary key | Plane identifier |
| `workspace` | FK → Workspace | Tenant scope |
| `repository` | FK → CodeRepository | Source repository |
| `object_type` | enum: branch/pull_request/commit | Normalized activity type |
| `provider_object_id` | string | Provider PR/commit identifier; branch identity is repository + ref |
| `head_ref`, `base_ref` | nullable strings | Branch and PR refs |
| `title`, `description` | nullable text | PR title/body or commit message (bounded) |
| `web_url` | URL | Provider URL |
| `author_provider_id`, `author_name`, `author_email` | nullable strings | Provider identity for matching and display |
| `author_member` | nullable FK → User | Matched personal connection/member if known |
| `state` | nullable string | Open, draft, merged, closed, etc. |
| `ci_status` | nullable string | Provider check/CI summary |
| `occurred_at`, `updated_at` | datetimes | Provider timestamps |
| `unlinked_expire_at` | nullable datetime | Set after last project link disappears; default 90-day retention |

**Constraints**: unique `(repository, object_type, provider_object_id)`; update normalized data idempotently. Retain last known activity after unlink. Delete only after the configured orphan retention expires and no retained reference requires it.

### WorkItemReference

Association between a Plane issue and provider activity, including where and how the identifier matched.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID, primary key | Plane identifier |
| `workspace` | FK → Workspace | Tenant scope |
| `issue` | FK → Issue | Resolved Plane item |
| `activity` | FK → DevelopmentActivity | Source code activity |
| `source_field` | enum: branch/title/description/commit_message | Match location |
| `matched_identifier` | string | Case-preserving text found in provider content |
| `is_closing_reference` | boolean | Closing keyword preceded reference |
| `created_at` | datetime | First association time |

**Constraints**: unique `(issue, activity, source_field, matched_identifier)`; matching is case-insensitive and identifier parsing must enforce Plane identifier token boundaries. A closing reference in a PR only applies on merge; commit closing references apply only when the commit reaches the default branch.

### SyncDelivery and SyncLogEntry

Durable inbound delivery state and queryable diagnostics for inbound events and outbound provider calls.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID, primary key | Entry identifier |
| `workspace` | FK → Workspace | Tenant scope |
| `connection` | FK → ProviderConnection | Provider endpoint/auth context |
| `repository` | nullable FK → CodeRepository | Set when known |
| `direction` | enum: inbound/outbound | Request direction |
| `delivery_id` | nullable string | Provider idempotency ID for inbound events |
| `event_type` | nullable string | Provider event/action |
| `request_method`, `request_url` | nullable strings | Outbound request diagnostics |
| `request_headers_redacted`, `response_headers_redacted` | JSON | Explicit allowlist/redaction before storage |
| `payload` | nullable JSON | Inbound provider payload needed for processing/replay; exclude secrets and bound size |
| `response_status` | nullable integer | HTTP result |
| `response_excerpt` | nullable text | First 2 KB only, after redaction |
| `result` | enum: received/processing/succeeded/failed/replayed | Processing lifecycle |
| `error_code`, `error_message` | nullable strings | Safe actionable diagnostics |
| `duration_ms` | nullable integer | Provider/request or processing duration |
| `created_at`, `expires_at` | datetimes | `expires_at` defaults to 30 days |

**Constraints and behavior**: unique `(connection, delivery_id)` for inbound provider deliveries. Project-admin queries are scoped through active or historical repository links; workspace admins can query all entries. Replay creates an auditable replay attempt referencing the original delivery and uses the same idempotent processor. Cleanup deletes expired entries in batches. Full payloads are not attached to error-reporting breadcrumbs.

### SummaryComment

Tracks the single Plane-authored comment for one provider pull/merge request.

| Field | Type | Notes |
| --- | --- | --- |
| `repository` | FK → CodeRepository | Provider repository |
| `pull_request_activity` | FK → DevelopmentActivity | PR object |
| `provider_comment_id` | string | Existing comment ID to edit on refresh |
| `last_rendered_hash` | string | Avoid unnecessary updates |
| `last_synced_at` | datetime | Last successful update |

**Constraints**: unique `(repository, pull_request_activity)` and unique provider comment ID within repository. Store no duplicate comment body when it can be regenerated from current issue data.

### WorkspaceGitSyncSettings and GitSyncBot

`WorkspaceGitSyncSettings` stores workspace availability and summary-comment enablement (summary comments default on). Availability is controlled by the rollout feature flag described in FR-021. The Git Sync bot is a workspace-scoped Plane `User` identity, created/reused through existing bot identity conventions and referenced as `IssueActivity.actor` when no member match is available.

## Relationships

```text
Workspace ──< ProviderConnection ──< RepositoryProjectLink >── Project
    │                 │                       │
    ├──< CodeRepository ──────────────────────┘
    │          │
    │          └──< DevelopmentActivity ──< WorkItemReference >── Issue
    │                         │
    │                         └── SummaryComment (PR activities only)
    └──< SyncLogEntry / SyncDelivery
```

## State transitions and validation

- Connection lifecycle: `pending → active | degraded | error`; active connections may become `degraded`, `revoked`, or `error` after provider responses. A successful explicit test refreshes status and timestamps.
- Delivery lifecycle: `received → processing → succeeded | failed`; replay records a separate attempt, and the unique provider delivery key prevents duplicated state changes.
- Link lifecycle: active link (`unlinked_at = null`) → unlinked (`unlinked_at` set). The state mapping and linked connection remain queryable for history but stop controlling new activity.
- Item automation: map the event to a target state only if the issue's own project has an active link to this repository; skip when unmapped. Never transition from the Completed state group to a non-Completed group. A duplicate delivery or already-applied transition produces no duplicate issue activity.
- Personal connection management: only the owner may read/manage connection metadata or revoke it; workspace admins manage workspace connections. No role receives stored secrets after creation.
- Work-item activity visibility: query within the same workspace and apply the existing issue permission/guest visibility checks before returning activity or item details.
