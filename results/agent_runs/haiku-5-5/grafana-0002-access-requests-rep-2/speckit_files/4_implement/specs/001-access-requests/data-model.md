# Data Model: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Tables are created by the migration package `pkg/services/sqlstore/migrations/accessrequests/` (R2). Column names are snake_case. Every table carries `org_id`, and every query is scoped by it. Timestamps are UTC `BIGINT` epoch milliseconds, matching the repository's other tables. `uid` is a generated string used in URLs; `id` is the internal key.

---

## 1. Access request (`access_request`)

A single ask for access. Maps to spec entity *Access request*.

| Field | Type | Notes |
|---|---|---|
| `id`, `uid`, `org_id` | int / string / int | `uid` is used in URLs. |
| `kind` | enum | `resource_access`, `team_membership`, `role_elevation` (FR-001). |
| `target_type` | enum | `dashboard`, `folder`, `datasource`, `team`, `org`. |
| `target_uid` | string | UID of the dashboard, folder or data source; team id for teams; empty for org. |
| `target_org_id` | int | Owning organization. Differs from `org_id` only for cross-org requests (FR-004). |
| `level` | enum | Resource: `View`, `Edit`, `Admin` (dashboard/folder) or `Query`, `Edit`, `Admin` (data source). Team: `Member`. Elevation: `Editor`, `Admin`. |
| `home_type` | enum | `folder`, `datasource`, `team`, `org`. Derived server-side (R7). |
| `home_uid` | string | UID of the folder, data source or team; empty for org. |
| `requester_user_id` | int | |
| `justification` | string | Short free text, at most 500 characters. Enforced by validation (see §8). |
| `requested_duration_seconds` | int | Must be `<= policy.max_duration_seconds` and `<= instance max grant duration`. |
| `state` | enum | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` (see §7). |
| `resource_snapshot` | JSON | Summary of the target at submission (title, folder path, description, tags, dashboard list for folders, data source type/URL/database/user, Admin holders). Used by the request card (FR-039). |
| `approvers_notified` | JSON | Resolved approver ids and channels at routing time (FR-039, FR-041). |
| `parent_grant_id` | int, nullable | Set when this request is an extension of a grant (FR-021). |
| `created_at`, `updated_at`, `decided_at` | BIGINT | |

**Indexes**: `(org_id, state)`; `(org_id, requester_user_id, target_type, target_uid, level, state)` for the duplicate-open check (edge case: second open request refused, pointing at the first); `(org_id, home_type, home_uid, state)` for the approver inbox.

**Unique constraint (partial, where supported)**: at most one open (`pending`) request per requester, target and level. Enforced in the service and by the index where the database supports it.

---

## 2. Decision (`access_request_decision`)

One approve or deny recorded against a request. Maps to spec entity *Decision*.

| Field | Type | Notes |
|---|---|---|
| `id`, `org_id` | int | |
| `request_id` | int, FK | |
| `decider_user_id` | int, nullable | Empty for on-call decisions (spec entity definition). |
| `decider_label` | string | `On-call schedule` for on-call decisions; otherwise empty. |
| `outcome` | enum | `approve`, `deny`. |
| `channel` | enum | `web`, `email`, `slack`, `oncall` (FR-013). |
| `created_at` | BIGINT | |

**Unique constraint**: `(request_id, decider_user_id)` where `decider_user_id` is set. Prevents double-counting one approver toward two required approvals (FR-011). Research R5 names this key `approver_user_id`; the key is `decider_user_id`, as in this table.

---

## 3. Access grant (`access_grant`)

The active window created by an approved request. Maps to spec entity *Access grant*.

| Field | Type | Notes |
|---|---|---|
| `id`, `uid`, `org_id` | | |
| `request_id` | int, FK, unique | One grant per request. Extensions move this grant's end time instead of creating a second one (FR-021). |
| `user_id` | int | Requester. |
| `target_org_id` | int | Org in which access is applied. |
| `starts_at`, `ends_at` | BIGINT | `ends_at - starts_at` must not exceed the approved duration or the instance maximum (FR-016). |
| `state` | enum | `active`, `ended`, `revoked`. |
| `changes` | JSON | **What the grant changed**, recorded before application, used by revert (FR-017). See below. |
| `reverted_at` | BIGINT, nullable | |
| `revert_reason` | enum, nullable | `expired`, `revoked`, `cancelled`, `target_removed`. |
| `reminder_sent_at` | BIGINT, nullable | Set when the 15-minute Extend reminder is sent (FR-022). |

`changes` shape (one entry per applied change; revert walks this list):

```json
{
  "permissions": [{"resource_type": "dashboards", "resource_uid": "abc", "user_id": 42, "level": "Edit", "created": true}],
  "team_memberships": [{"team_id": 7, "user_id": 42, "created": true, "permanent_before": false}],
  "org_role": {"org_id": 1, "user_id": 42, "previous_role": "Viewer", "applied_role": "Editor"},
  "org_membership": {"org_id": 3, "user_id": 42, "created": true}
}
```

Each entry carries a `created` (or equivalent) flag so that a membership or permission that already existed before the grant is left alone (spec Assumption: team memberships held before the request stay).

**Index**: `(state, ends_at)` for the sweeper (R4).

---

## 4. Approval policy (`access_approval_policy`)

The rules attached to a folder, team, data source or the organization. Maps to spec entity *Approval policy*.

| Field | Type | Notes |
|---|---|---|
| `id`, `org_id` | | |
| `home_type` | enum | `folder`, `team`, `datasource`, `org`. |
| `home_uid` | string | Empty for `org` (the org default policy, FR-024). |
| `approver_user_ids` | JSON array | Explicit user approvers. Empty means the admins of the home (FR-025). |
| `approver_team_ids` | JSON array | Team approvers. A deleted team is dropped at routing time (edge case). |
| `required_approvals` | int | `1` or `2` (FR-011). |
| `default_duration_seconds` | int | Must be `<= max_duration_seconds`. |
| `max_duration_seconds` | int | Capped at the instance maximum on save (FR-028, User Story 6 scenario 4). |
| `allowed_kinds` | JSON array | Subset of `resource_access`, `team_membership`, `role_elevation`. A request of a disallowed kind is refused naming the allowed kinds (FR-027). |
| `slack_contact_point_uid` | string, nullable | Contact point to notify (FR-025). |
| `oncall_source_id` | int, nullable | Reference to §5. |
| `allow_permanent_membership` | bool, default `false` | Team policies only. Lets a team membership request be permanent (FR-020). Other homes ignore it. |
| `created_by`, `updated_by`, `updated_at` | | Written to the log on change (FR-041). |

**Unique constraint**: `(org_id, home_type, home_uid)`.

**Inheritance (FR-024)**: a folder policy applies to its subfolders. Resolution walks from the request's folder up through its ancestors, takes the first policy found, and falls back to the org default. The walk uses the folder's parent chain from the folder service.

---

## 5. On-call source (`access_oncall_source`)

The external schedule consulted for a policy. Maps to spec entity *On-call source*.

| Field | Type | Notes |
|---|---|---|
| `id`, `org_id` | | |
| `type` | enum | `irm`, `pagerduty`, `opsgenie`, `http`. |
| `endpoint` | string | Base URL for `http`; region key for `opsgenie` (`us`, `eu`); schedule id for `irm` and `pagerduty`. |
| `email_path` | string, nullable | JSON path selecting emails from the response (for `http`). |
| `secrets_encrypted` | blob | API key, bearer token or header values. Encrypted through the secrets service (FR-038). Never returned to the browser. |
| `created_at`, `updated_at` | BIGINT | |

Validation: `http` endpoints must be `https` unless the operator sets an explicit allowance (R12). `email_path` must parse as a JSON path.

---

## 6. Notification record (`access_request_notification`)

The in-app notification for a requester or approver (R11, FR-014). Not a spec entity; added by research.

| Field | Type | Notes |
|---|---|---|
| `id`, `org_id`, `user_id` | | Recipient. |
| `request_id` | int, FK | |
| `kind` | enum | `request_arrived`, `request_decided`, `grant_expiring`, `grant_ended`, `grant_revoked`, `no_eligible_approver`. |
| `read_at` | BIGINT, nullable | |
| `created_at` | BIGINT | |

---

## 7. State transitions

### Access request

```text
            approve (quorum met)
  pending ─────────────────────────▶ approved ──(grant ends)──▶ expired
     │ │                                 │
     │ └── deny (any approver) ──▶ denied  └──(early revoke)──▶ revoked
     │
     ├── requester cancels, or target deleted/moved ──▶ cancelled
     └── (no transition out of terminal states)
```

- `pending → approved`: one approval when `required_approvals = 1`; a second, different approver when `required_approvals = 2` (FR-011). The first approval of a two-approver request records a decision but leaves the state `pending`.
- `pending → denied`: any approver denies (FR-011). Terminal.
- `approved → expired`: the grant's end time passes and revert completes (FR-018).
- `approved → revoked`: an approver or org admin ends the grant early (FR-023).
- `pending → cancelled`: the requester withdraws, or the target is deleted or moved while pending (edge case).
- Terminal states refuse further decisions (FR-012).

On-call approval moves `pending → approved` immediately, with a decision whose `channel = oncall` and `decider_label = "On-call schedule"` (FR-033).

### Access grant

```text
  active ──(ends_at passed, revert ok)──▶ ended
    └────────(early revoke, revert ok)──▶ revoked
```

A grant is moved to `ended` or `revoked` by a conditional update before its `changes` are reverted (R4). If a revert fails partway, the grant stays in its state with the failure logged, and the next sweep retries the remaining items. Revert is idempotent per item.

---

## 8. Validation rules (from requirements)

| Rule | Source |
|---|---|
| Requested level must belong to the kind and target type (e.g. `Query` is only valid for data sources). | FR-001 |
| `requested_duration_seconds` `<= policy.max_duration_seconds` and `<= instance max grant duration`. The refusal message states the maximum. | FR-016, FR-028, User Story 1 scenario 4 |
| `kind` must be in `policy.allowed_kinds`. The refusal names the allowed kinds. | FR-027 |
| Requester cannot decide, deny or revoke their own request. | FR-009 |
| `role_elevation` never targets the Server Admin role. | FR-044 |
| Requests are refused for a cross-org target when `cross_org_enabled` is off. | FR-004, User Story 8 scenario 3 |
| Justification is capped at 500 characters. Free text is stored and rendered as text, never as HTML (XSS rule in `AGENTS.md`). | AGENTS.md security principle, T008 |
| A policy's `required_approvals` is 1 or 2. | FR-011 |
| A policy's maximum is capped at the instance maximum on save. | FR-028 |
| `email_path` is a valid JSON path; `http` endpoints are `https` unless allowed by configuration. | FR-034, R12 |

---

## 9. Relationships

- A **policy** belongs to one home (folder, team, data source or org). A folder policy covers its subfolders until overridden (FR-024).
- A **request** has one home (derived, R7), zero or more **decisions**, and at most one **grant** (created on approval).
- A **grant** has zero or more reverted **changes**, recorded in its `changes` JSON.
- A **policy** optionally references one **on-call source** and one Slack contact point (by UID, resolved through the existing alerting contact point configuration).
- A **request** may reference a parent **grant** when it is an extension (FR-021).
