# Data Model: Access Requests & Just-in-Time Access

All tables are created by migrations in `pkg/services/sqlstore/migrations/accessrequest_mig.go`. Every table is org-scoped (`org_id`) and every query filters by org (the cross-org case uses the *owning* org). Times are UTC Unix seconds or `DATETIME` per the repo's migrator conventions.

## access_request
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| uid | string(40) unique | public identifier (random, unguessable) |
| org_id | bigint | owning org |
| requester_id | bigint | user id |
| kind | enum | `resource`, `team`, `role` |
| target_type | enum | `dashboard`, `folder`, `datasource`, `team`, `org` |
| target_uid | string | UID (team id for teams; org id for role) |
| level | string | `view/edit/admin` (dashboard, folder), `query/edit/admin` (data source), `member` (team), `Editor/Admin` (role) |
| home_type, home_uid | string | system-derived home (folder / team / datasource / org) |
| context_folder_uid | string null | role elevation: folder the user was viewing (informational) |
| duration_seconds | int null | null only for permanent team membership |
| justification | text | length-limited |
| state | enum | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` |
| policy_snapshot | text (JSON) | approvers, required approvals, caps and contact point ref in force at creation; no secrets |
| required_approvals | int | 1 or 2 |
| resource_summary | text (JSON) | captured at submission; shown only to approvers/org admins; never secrets |
| notify_destinations | text (JSON) | names of channels used (e.g. email, Slack channel name) |
| no_eligible_approver | bool | request pending but no one may decide it |
| extends_grant_id | bigint null | set for extensions |
| cancel_reason | string null | e.g. `pending_expired`, `target_deleted`, `by_requester` |
| created_at, updated_at, pending_until | time | |

Indexes: `uid` (unique); `(org_id, state)`; `(requester_id, state)`; `(state, pending_until)`; unique partial-style guard on `(requester_id, target_type, target_uid, level)` for pending state, enforced in the service inside the transaction (portable across DBs).

**Validation**: level valid for target type; requester isn't Server Admin or already org Admin; the level isn't already held (redundant); duration is in (0, min(policy max, instance max ≤ 24h)] (permanent only for a team when the policy allows it); the client-supplied home equals the derived home (else reject); a pending count below the per-user limit; the kind allowed by the policy; the feature on for the org.

**State transitions**
```text
pending ──approve (required approvals met)──> approved  (creates/extends grant)
pending ──deny (any approver)───────────────> denied
pending ──requester cancel / pending_until / target deleted──> cancelled
approved ──grant ends──> expired
approved ──early revoke──> revoked
```
Terminal: denied, cancelled, expired, revoked. Transitions are conditional updates (`WHERE state = ?`) so concurrent decisions resolve to one winner.

## access_request_decision
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| request_id | bigint FK | |
| decider_user_id | bigint null | null for on-call schedule |
| decider_label | string | e.g. user login or `On-call schedule` |
| decision | enum | `approve`, `deny`, `revoke` |
| channel | enum | `web`, `email`, `slack`, `oncall` |
| created_at | time | |

Unique `(request_id, decider_user_id)` when the user is non-null, so the same approver can't count twice. Never written for a decision the requester attempts on their own request. Rows are append-only: they are the audit timeline (SC-009).

## access_grant
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| org_id, user_id | bigint | |
| request_id | bigint FK | originating request |
| kind, target_type, target_uid, level | | what was granted |
| starts_at, ends_at | time | `ends_at` null only for permanent team membership |
| state | enum | `active`, `reverting`, `ended` (end reason lives on the request: expired/revoked) |
| revert_record | text (JSON) | exactly what to undo: `{previous_permission, permission_set, role_before, role_set, team_member_before, org_membership_added}` |
| reminder_sent_at | time null | |
| revert_attempts, last_error | int, text | retry bookkeeping; the error text is sanitized |

Indexes: `(state, ends_at)` (sweeper), `(org_id, user_id, state)`. A grant is marked `reverting` atomically before undo, which makes concurrent sweepers safe. Extension updates `ends_at` on the same row.

## access_policy
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| org_id | bigint | |
| scope_type | enum | `folder`, `team`, `datasource`, `org` (the default policy: one per org) |
| scope_uid | string | empty for org |
| approvers | text (JSON) | users and/or teams; empty means the home's admins |
| required_approvals | int | 1 or 2 |
| default_duration_seconds, max_duration_seconds | int | effective max = min(policy, instance ceiling) |
| allowed_kinds | text (JSON) | |
| allow_permanent | bool | team policies |
| contact_point_uid | string null | alerting contact point |
| oncall_source | text (JSON) null | `{type: irm|pagerduty|opsgenie_us|opsgenie_eu|custom, url, email_path}` without secrets |
| oncall_secret | blob null | encrypted through the secrets service; write-only |
| updated_by, updated_at | | audit |

Unique `(org_id, scope_type, scope_uid)`.

## access_org_setting
`org_id` (PK), `enabled` (bool), `role_elevation_enabled` (bool), `updated_by`, `updated_at`. This holds the per-org switches from FR-028. The default policy stays in `access_policy`.

## Relationships
- Request 1—N Decision; Request 1—0..1 Grant (an extension request points at the existing grant via `extends_grant_id` and creates none).
- Policy scope → Home (folder/team/datasource/org). The request snapshots the policy; later edits do not alter pending requests.
- Grant → Grafana primitives: managed permission (folder/dashboard/datasource), team membership, `org_user.role`, and org membership.

## Derived values (not stored)
Approver set (re-evaluated at decision time), the effective max duration, "my requests" and "awaiting me" inbox views.
