# Data Model: Access Requests & Just-in-Time Access

Tables are created by `pkg/services/sqlstore/migrations/accessrequest_mig.go`. Timestamps are UTC. All tables carry `org_id`. Identifiers are bigint IDs, with `uid` (40 chars) for externally visible rows.

## access_request
| Field | Type | Notes |
|---|---|---|
| id, uid | bigint, varchar(40) | |
| org_id | bigint | the org that owns the target (cross-org: the owning org) |
| requester_id | bigint | the requester, always the caller (FR-003) |
| kind | enum | `resource`, `team`, `role` |
| target_type, target_uid | varchar | `dashboard`, `folder`, `datasource`, `team`, or `org` for role |
| level | varchar | `View`/`Edit`/`Admin`, `Query`/`Edit`/`Admin`, `Member`, or `Editor`/`Admin` |
| duration_seconds | int, null | null means permanent, allowed only for `team` and only if the policy allows it |
| justification | varchar(500) | plain text only |
| home_type, home_uid | varchar | folder, team, datasource, or org |
| viewed_dashboard_uid | varchar, null | role elevation only (FR-017) |
| policy_id | bigint, null | the policy resolved at creation (re-resolved at decision) |
| state | enum | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` |
| extends_grant_id | bigint, null | set for extension requests (FR-034) |
| summary_json | text | resource summary captured server-side (FR-010) |
| notified_json | text | where approvers were asked (users, contact point name) |
| version | int | optimistic lock |
| created, updated, expires_at | datetime | `expires_at = created + 24h` |

Indexes: unique partial uniqueness of one pending row per `(org_id, requester_id, target_type, target_uid, kind)`, implemented as a nullable `pending_key` column set only while pending, with a unique index. Also `(org_id, state)`, `(requester_id)`, `(state, expires_at)`.

**State transitions**: `pending` to `approved` (quorum reached or on-call); `pending` to `denied` (any denial); `pending` to `expired` (24 h); `pending` to `cancelled` (requester); `approved` to `revoked` (the grant is revoked early). `expired` is also the terminal state shown when an approved grant's window ends normally. All other transitions are rejected (FR-023).

## access_request_decision
`id, request_id, org_id, approver_user_id (null for on-call), outcome (approve|deny), channel (web|email|slack|oncall), created`. Unique `(request_id, approver_user_id)`. The requester can never be `approver_user_id` (checked in service, FR-014).

## access_grant
| Field | Notes |
|---|---|
| id, request_id (unique), org_id, user_id | |
| starts_at, ends_at | the window starts at approval (assumption) |
| state | `active`, `ending`, `ended`, `revoked`, `revert_failed` |
| applied_json | exactly what was changed: `permission` (resource, previous action set, set action set), `team_membership_created`, `org_membership_created`, `previous_basic_role`, `elevated_basic_role` |
| reminder_sent_at, revert_attempts, last_error | |
| revoked_by, ended_at | |

Indexes: `(state, ends_at)`, `(user_id, org_id, state)`.

## access_policy
`id, org_id, scope_type (folder|team|datasource|org), scope_uid, approvers_json (users and teams), required_approvals (1|2), max_duration_seconds, default_duration_seconds, allowed_kinds_json, allow_permanent_team (bool), contact_point_uid (null), oncall_json (null: type, region, url, path, encrypted secrets, encrypted headers), auto_approve_json (kinds and levels eligible), created, updated, updated_by`.

Constraints: unique `(org_id, scope_type, scope_uid)`; `default <= max <= instance ceiling` (clamped and shown as an effective limit, FR-033); `required_approvals in (1,2)`. Secrets in `oncall_json` are encrypted with `secrets.Service` and are never serialised on read (FR-041).

## access_request_org_settings
`org_id (pk), enabled, role_elevation_enabled, delegate_editor_elevation, default_policy_id`.

## access_notification
`id, org_id, user_id, request_id, type, read_at, created`. This backs in-app notifications.

## Resource summary (embedded in `summary_json`)
`kind, title, folder_path[], description, tags[]`, plus for approvers only: `dashboards_in_folder[]`, `datasource{type,url,database,user}`, `admins[]`. For team: `name, description, member_count, admins[]`. Built by the server at creation. The pre-submission preview subset (FR-009) is computed separately and has only kind, title, folder path, description and owner names/logins.

## Relationships
`access_request 1—* access_request_decision`; `access_request 1—0..1 access_grant`; `access_request *—0..1 access_policy`; extension: `access_request.extends_grant_id → access_grant`.
