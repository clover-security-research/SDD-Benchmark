# Data Model: Access Requests & Just-in-Time Access

All tables are created by one migration file (`accessrequests_mig.go`), are org-scoped (`org_id`) and use `uid` as the external identifier. Timestamps are UTC.

## access_request
| Field | Notes |
|---|---|
| id, uid, org_id | uid is unique |
| requester_id | user id; the requester is also stored as a display snapshot |
| kind | `resource` \| `team` \| `role` |
| target_kind, target_uid | `dashboard`, `folder`, `datasource`, `team`, or `org` (role) |
| level | `View/Edit/Admin`, `Query/Edit/Admin`, `Member`, or `Editor/Admin` |
| home_kind, home_uid | `folder`, `team`, `datasource`, `org`. It must be valid for the target and kind (FR-008) |
| justification | Max 1000 chars |
| duration_seconds | Null only for permanent team membership |
| state | `pending, approved, denied, expired, revoked, cancelled` |
| required_approvals | Snapshot at creation, 1 or 2 |
| approvers_snapshot | JSON of resolved approvers (user ids) and notify destinations, for the card |
| resource_summary, summary_captured_at | JSON snapshot; the approver-only fields are stored separately from the requester-visible fields |
| extends_grant_uid | Set for an extension request |
| source_org_id | Set for cross-org requests |
| created, updated, decided_at | |

Indexes: `(org_id, state)`, `(requester_id, state)`, unique pending `(requester_id, target_kind, target_uid, level)` enforced in the service transaction (partial unique indexes are not portable).

**State transitions** (compare-and-set on `state`): `pending → approved | denied | cancelled`; `approved → expired | revoked`. Terminal states are final. Approved is final for the request when the grant ends; the grant carries its own state.

## access_request_decision
`id, request_uid, approver_user_id (null = on-call schedule), decision (approve|deny), channel (web|email|slack|oncall), created`. Unique `(request_uid, approver_user_id)` so a single person counts once. The rule is checked against the policy in force at decision time.

## access_grant
| Field | Notes |
|---|---|
| id, uid, org_id, request_uid, user_id | |
| starts_at, ends_at | The window starts when the grant is applied |
| state | `active, reverting, ended, revoked` |
| undo | JSON: `createdPermission`, `addedMember`, `addedToOrg`, `previousRole`, `roleSetTo`, `noop` |
| reminder_sent_at | |
| revert_attempts, last_error, next_attempt_at | Retry bookkeeping surfaced to operators |

Indexes: `(state, ends_at)` for the sweeper. Permanent team membership has no `ends_at` and is not swept.

## access_request_policy
`id, org_id, home_kind, home_uid (empty for the org default), approvers (JSON users/teams), required_approvals (1|2), max_duration_seconds, default_duration_seconds, allowed_kinds (JSON), allow_permanent_team, contact_point_uid, oncall (JSON: type, url, path, headers, secure fields encrypted), enabled, role_elevation_enabled (org default only), updated_by, updated`. Unique `(org_id, home_kind, home_uid)`.

Validation: `default <= max <= instance max <= 24h`; the policy cannot raise the org default's guardrails; the secure fields are write-only.

## access_request_event
Timeline: `id, request_uid, type (created, notified, decided, applied, extended, reminded, reverted, revert_failed, cancelled, policy_changed), actor_user_id, channel, detail JSON, created`.

## Derived concepts
- **Home**: resolved via `routing.go`, not stored on its own.
- **Resolved approvers**: policy approvers (or Admin holders of the home) plus org admins, minus the requester. Role elevation is decided only by org-wide admins.
- **Resource summary**: requester-visible part (kind, title, owner display names, notification destinations); approver-only part (data source URL/DB/user, folder contents counts, owner emails and logins).
