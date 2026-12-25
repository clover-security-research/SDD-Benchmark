# Data Model: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables are created by one migration in `pkg/services/sqlstore/migrations/accessrequest_mig.go`. All rows are scoped by `org_id`. Column names are proposals for implementation. Constraints and state rules are the binding part.

## Entities

### Home

Not stored as its own table. A home is a reference `(home_type, home_uid)` where `home_type` is one of `folder`, `team`, `datasource`, `org`. Resolved at request time from the target (FR-008).

| Requested kind | Home |
|---|---|
| Dashboard or folder access | Folder containing the item (a folder is its own home) |
| Data source access | The data source |
| Team membership | The team |
| Elevation (Editor or Admin role) | Folder of the dashboard the user was viewing, or `org` |

### ApprovalPolicy

One row per home (FR-032), plus one default row per organization (`home_type = 'org'`).

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | Required |
| `home_type` | varchar(16) | `folder`, `team`, `datasource`, `org` |
| `home_uid` | varchar(40) | Folder UID, team UID, data source UID, or `org` for the default |
| `required_approvals` | smallint | 1 or 2 (FR-033) |
| `default_duration_seconds` | int | ≥ 900 (15 min), ≤ `max_duration_seconds` |
| `max_duration_seconds` | int | ≥ 900; capped to instance maximum (default 28800, hard ceiling 86400) (FR-021, FR-035) |
| `allowed_kinds` | varchar(128) | Subset of `view`, `edit`, `admin`, `query`, `member`, `role_editor`, `role_admin` |
| `team_permanent_allowed` | bool | Team policies only (FR-022) |
| `slack_contact_point_uid` | varchar(40) NULL | Reference to an alerting contact point |
| `oncall_source_id` | bigint NULL | Reference to `access_request_oncall_source` |
| `created_by`, `updated_by`, `created`, `updated` | | Audit fields |

Constraints:
- Unique `(org_id, home_type, home_uid)`.
- `required_approvals IN (1, 2)`.
- `default_duration_seconds <= max_duration_seconds`.
- Approver list is stored in `access_request_policy_approver` (below), not as a column.

### ApprovalPolicyApprover

| Field | Type | Rules |
|---|---|---|
| `policy_id` | bigint FK | |
| `principal_type` | varchar(8) | `user` or `team` (FR-033) |
| `principal_id` | bigint | |

Unique `(policy_id, principal_type, principal_id)`. Empty set means "the home's Admins" (FR-009).

### OnCallSource

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | |
| `name` | varchar(190) | Unique per org |
| `kind` | varchar(16) | `irm`, `pagerduty`, `opsgenie`, `custom` |
| `config` | text (JSON) | Non-secret settings: schedule ID, custom endpoint, JSON path for emails |
| `secret_encrypted` | blob/text NULL | Encrypted credentials via the secrets service (FR-030). Write-only in the API. |
| `created`, `updated`, `created_by`, `updated_by` | | |

Rules:
- Custom endpoints are validated at save time (scheme, host policy from R-8) and re-checked at call time.
- Secret fields never appear in responses (FR-029, FR-030).

### AccessRequest

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40) | Public identifier used in URLs, Slack payloads and email links |
| `org_id` | bigint | Owning org (FR-044) |
| `requester_user_id` | bigint | Must be an active user (edge case: disabled accounts are refused) |
| `kind` | varchar(16) | `view`, `edit`, `admin`, `query`, `member`, `role_editor`, `role_admin` |
| `target_type` | varchar(16) | `dashboard`, `folder`, `datasource`, `team`, `org` |
| `target_uid` | varchar(40) | Item identifier at submission. Team ID for `member`. |
| `home_type`, `home_uid` | | Routing home (FR-007, FR-008) |
| `requested_duration_seconds` | int | As submitted |
| `granted_duration_seconds` | int | After cap (FR-021) |
| `duration_capped` | bool | Shown on the request page (US3 scenario 5) |
| `justification` | text | Plain text, max length validated server-side (FR-054). Never rendered as markup (FR-055). |
| `item_summary` | text (JSON) | Snapshot of title, folder path, description, tags, Admin holders, dashboards in folder, or data source type/URL/database/user at submission |
| `state` | varchar(16) | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` |
| `decided_by_user_id` | bigint NULL | NULL for on-call decisions |
| `decided_channel` | varchar(16) NULL | `web`, `email`, `slack`, `oncall` |
| `decided_at` | datetime NULL | |
| `cancel_reason` | varchar(64) NULL | Set only when `state = cancelled`: `requester_cancelled`, `target_moved`, `target_deleted`, `lapsed_7d`, `user_disabled`. "No eligible approver" is not a state; it is a display status derived from routing (see rules below). |
| `slack_channel_id`, `slack_message_ts` | varchar NULL | Set when a Slack message is posted; used to validate clicks (FR-041) |
| `created`, `updated` | | |

Constraints and rules:
- Unique partial index on `(org_id, requester_user_id, target_type, target_uid, kind)` where `state = 'pending'` (FR-005). Enforce with a conditional insert in the service and an index where the dialect supports partial indexes; otherwise enforce in the service under a transaction and the index on the non-unique columns.
- `state` transitions are conditional updates from `pending` only (R-4). Terminal states never change except `expired` / `revoked` from `approved`.
- `no_eligible_approver` is a *display status* derived from routing (pending with zero resolved approvers), not a stored state (FR-011).
- Lapse: `pending` older than 7 days → `cancelled` with `cancel_reason = lapsed_7d` (Assumptions).

State machine:

```text
pending --approve (quorum met)--> approved --grant ends--> expired
pending --approve (quorum met, on-call)--> approved
pending --deny--> denied
pending --requester cancel / lapse / target gone--> cancelled
approved --approver or org admin ends early--> revoked
```

### Decision

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint FK | |
| `decider_user_id` | bigint NULL | NULL only for on-call decisions |
| `outcome` | varchar(8) | `approve`, `deny` |
| `channel` | varchar(16) | `web`, `email`, `slack`, `oncall` |
| `created` | datetime | |

Constraints:
- Unique `(request_id, decider_user_id)` where decider is not NULL. A second approval by the same person counts once (edge case).
- A decider cannot be the requester (FR-011, SC-004). Enforced in the service; on-call is the only exception.

### Grant

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint UNIQUE | One grant per request (R-4) |
| `org_id` | bigint | |
| `user_id` | bigint | Requester |
| `kind` | varchar(16) | Mirrors request |
| `target_type`, `target_uid` | | |
| `starts_at`, `ends_at` | datetime | `ends_at = starts_at + granted_duration` |
| `state` | varchar(16) | `applying`, `active`, `ended` |
| `end_reason` | varchar(16) NULL | `expired`, `revoked`, `target_gone`, `user_gone` |
| `reminded_at` | datetime NULL | Set once, 15 minutes before `ends_at` (FR-023) |
| `applied` | text (JSON) | Pre-state snapshot (R-2): e.g. `{"permission": {"existed": false}}`, `{"team_member": {"was_member": true}}`, `{"basic_role": {"before": "Viewer", "granted": "Editor"}, "org_member_before": false}` |
| `applied_value` | varchar(32) | Level or role that was applied, used for the reversal equality check (R-2) |
| `revert_status` | varchar(16) | `pending`, `done`, `failed` |
| `revert_attempts` | int | Retry counter |
| `last_error` | text NULL | Logged and shown to approvers |
| `created`, `updated` | | |

Rules:
- Apply sets `state = applying`, then applies, then sets `active`. A crash in between leaves `applying`; the sweep re-applies idempotently or reverts (R-4, edge case "decision while grant applied").
- Reversal sets `state = ended`, `end_reason`, and `revert_status`. Failures keep `revert_status = failed` and are retried on later ticks (edge case "grant reversal fails").
- Extension (FR-023) updates `ends_at` on the existing grant. It does not insert a row.

Indexes:
- `(state, ends_at)` for the sweep.
- `(state, reminded_at, ends_at)` for reminders.
- `(org_id, user_id)` for "my access" views.

### Timeline

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint FK | |
| `event` | varchar(24) | `created`, `auto_approved_oncall`, `oncall_error`, `notified`, `decided`, `granted`, `reminded`, `extended`, `reverted`, `revert_failed`, `cancelled`, `policy_changed`, `oncall_decision` |
| `actor_user_id` | bigint NULL | |
| `channel` | varchar(16) NULL | |
| `detail` | text (JSON) NULL | Non-sensitive detail only, no secrets, no justification echo beyond the request |
| `created` | datetime | |

Used for the request timeline (FR-051) and mirrored to the server log.

## Relationships

- `ApprovalPolicy` 1 — * `ApprovalPolicyApprover`
- `ApprovalPolicy` * — 0..1 `OnCallSource`
- `AccessRequest` 1 — * `Decision`
- `AccessRequest` 1 — 0..1 `Grant`
- `AccessRequest` 1 — * `Timeline`
- `AccessRequest` * — 1 `Home` (by reference; resolved at request time)

## Validation rules from requirements

| Rule | Source | Where enforced |
|---|---|---|
| Duration ≥ 15 min and ≤ min(policy max, instance max, 24 h) | FR-021 | Service, before insert; cap recorded |
| Level allowed by policy kinds | FR-035 | Service |
| Item already held at or above level → refuse | FR-004 | Service, via permission lookup |
| One pending per (requester, item, level) | FR-005 | Unique index and service check; returns existing request |
| Justification plain text, length-capped | FR-054, FR-055 | API input validation |
| Team permanent only if policy allows | FR-022 | Service |
| Policy edit only by item admin or org admin | FR-034 | Service |
| Policy max ≤ instance max | FR-035, US6 scenario 4 | Service (capped on save) |
| Org admins decide any request | FR-010 | Service |
| Decider is not requester (except on-call) | FR-011, SC-004 | Service |

## State transitions for Grant and Request together

| Event | Request state | Grant state | Effect |
|---|---|---|---|
| Quorum approval | pending → approved | (new) applying → active | Apply snapshot, grant access |
| Window ends | approved → expired | active → ended (`expired`) | Revert; retry on failure |
| Approver ends early | approved → revoked | active → ended (`revoked`) | Revert |
| Target deleted during grant | approved → expired (or revoked) | active → ended (`target_gone`) | Revert what was applied |
| User removed from org during grant | approved → expired | active → ended (`user_gone`) | Revert; mark failure if not reversible (edge case) |
| Extension approved | approved (unchanged) | active (`ends_at` moved) | No new grant |
