# Git Sync interface contracts

Paths below are proposed additions under the existing Plane URL conventions. All IDs are opaque Plane IDs unless named as provider identifiers.

## Provider ingress

- `POST /webhooks/git-sync/github/` uses the shared GitHub.com app signature and installation scope. `POST /webhooks/git-sync/connections/{hook_id}/` selects a specific GHES or GitLab connection before verification. Ignore unsupported authenticated event types with a tracked outcome. Reject invalid authentication or mismatched scope. Return 202 for accepted or previously accepted authenticated deliveries after commit. Return a retryable service error on persistence failure.
- Normalize a delivery to provider, host, authorization scope, delivery ID, event type, repository ID, actor evidence, version/timestamp, artifact identity and changed fields. Replay reads the stored authenticated envelope and revalidates current scope. It never uses a client-supplied replacement payload.

## Session-backed API and UI

Use the existing session API under `/api/workspaces/{slug}/` and project or issue routes under that workspace.

| Resource or action | Request and result | Authorization |
|---|---|---|
| `git-sync/connections/` | List provider, account, base URL, owner and status. Create/edit/remove with write-only credential fields, optional CA and capability checks. One-time setup response may contain the new webhook secret and instructions. | Workspace admins manage workspace connections. Members see linkable connection metadata and manage their own personal authorization from profile. |
| `git-sync/connections/{id}/test/` | Test saved or submitted configuration. Return per-check status, HTTP status when present, duration, sanitized response up to 2 KB and classified error. | Workspace admin or personal owner for their own connection. |
| `git-sync/connections/{id}/repositories/` | Search by text and opaque cursor. Return repository ID, display path, capabilities and truncation indicator at 5,000 results. | Eligible project admin or workspace admin who belongs to the project, within connection owner grants. |
| `projects/{project_id}/git-sync/repository-links/` | List, create, configure or remove links. Inputs include connection, remote repository identity, and nullable current project state IDs per event. | Same project administration rule. Workspace admins manage workspace defaults separately. |
| `projects/{project_id}/issues/{issue_id}/development/` | Return branches, PRs/MRs with author, title, state, draft and CI, and up to 20 newest commits. All artifact rows include provider URLs. | Existing work-item view permission. |
| `…/development/operations/` | Branch or draft request takes operation key and selected link plus source branch when applicable. Returns operation status and provider URL on success. Report missing default branch, missing changes, conflicts, unavailable grants and retryable provider errors. | Work-item edit permission plus active link and repository write authorization. |
| `git-sync/log/` and `git-sync/log/{delivery_id}/replay/` | Paginated scoped entries and sanitized details. Replay returns accepted attempt ID for a retained delivery. | Workspace admins see workspace entries and can replay. Project admins see only authorized link details. |
| `git-sync/settings/` | Summary switch, publication approvals, workspace defaults and migration status. First settings entry invokes the resumable migration. | Workspace admin. |
| Profile authorization and instance setup | Provider/host and approved sharing grants go into a short-lived authorization session. Callback consumes state once. Instance admin settings accept app and OAuth credentials as write-only values. | Personal owner for callback and management. Instance admin for instance setup. |

Errors follow Plane’s existing response conventions. Use scoped not-found responses where records are invisible, validation errors for invalid mappings or repository selection, a conflict for conflicting operation keys or existing branches, and a retryable result for temporary provider failures. Destination and provider excerpts are sanitized before exposure.

## Public API

Extend `/api/v1/workspaces/{slug}/projects/{project_id}/` with `issues/{issue_id}/development/` (GET) and `git-sync/repository-links/` (GET, POST). Reuse the session contracts for the corresponding fields and service-level permission checks. Token permissions, membership, repository grants and rollout gate apply. Development is read-only. Link creation enforces the same active-link uniqueness and state validation as the web UI. Use existing public API pagination and error conventions.
