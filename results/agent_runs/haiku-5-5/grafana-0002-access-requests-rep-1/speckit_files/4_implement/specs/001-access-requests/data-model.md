# Data Model: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Storage is the Grafana SQL database (SQLite, MySQL, Postgres). Table and column names are planned, not final, and follow the existing snake_case convention. Each table carries `org_id` so every query is org-scoped. IDs are integer surrogate keys plus a random `uid` string for API use.

## Entities

### Access Request (`access_request`)

A single request by a user for one kind of access to one target.

| Field | Type | Notes |
|-------|------|-------|
| `id`, `uid` | int, string | Surrogate key; `uid` used in URLs and Slack button values |
| `org_id` | int | Owning org (the org of the resource; FR-004) |
| `kind` | enum | `resource_access`, `team_membership`, `role_elevation` (FR-001) |
| `target_type` | enum | `dashboard`, `folder`, `data_source`, `team`, `org` |
| `target_uid` | string | UID of the dashboard, folder or data source; team ID for teams; empty for org |
| `level` | string | `View`/`Edit`/`Admin` for folder and dashboard; `Query`/`Edit`/`Admin` for data source; `Member` for team; `Editor`/`Admin` for role elevation |
| `home_type` | enum | `folder`, `data_source`, `team`, `org` (FR-005) |
| `home_uid` | string | UID of the home; empty for org |
| `policy_id` | int, null | Policy applied at submission (inherited or own; FR-034) |
| `requester_id` | int | Grafana user ID |
| `duration_seconds` | int | Requested duration; must be at most policy max and instance ceiling (FR-022) |
| `justification` | text | At least 10 characters for resource access and role elevation; may be empty for team membership |
| `required_approvals` | int | Snapshot of 1 or 2 (FR-011) |
| `state` | enum | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled`, `failed` (see state machine) |
| `needs_attention` | bool | True when the only org admin is the requester (FR-012) |
| `resource_card` | json | Snapshot of title, folder path, description, tags and Admin holders at submission (FR-003) |
| `parent_request_id` | int, null | Set for extensions (FR-024) |
| `grant_id` | int, null | Set once a grant is created |
| `created_at`, `updated_at` | timestamp | |
| `decided_at` | timestamp, null | |
| `slack_channel_id`, `slack_message_ts` | string, null | Slack message reference, set when the policy has a Slack contact point (contracts/slack-interactions.md, `slackMessage`). Added by T015 |
| `pending_key` | string, null | Set to `requester|kind|level|target_type|target_uid` while `state = pending`, otherwise null. Unique, so a duplicate open request is refused by the database on every SQL backend (R-08). Added by T014 |

**Indexes**: `(org_id, state)`; `(requester_id, state)`; `(org_id, target_type, target_uid)`; unique `pending_key` (duplicate pending requests). Null values do not collide, so requests that are no longer pending never block a new one.

**Validation rules**:
- `duration_seconds` > 0 and ≤ `min(policy.max_duration, instance.max_grant_duration)` (FR-022). Team membership may be permanent when the team policy allows it; then `duration_seconds` is null (FR-023).
- `justification` length ≥ 10 for `resource_access` and `role_elevation` (spec edge case).
- `level` must be valid for the target type and kind.
- Org-role `level` cannot be `Server Admin`; Server Admin is not requestable (FR-038, FR-045).
- The requester must have a user record that is not disabled (spec edge case).

### Approver Snapshot (`access_request_approver`)

Stores the approvers resolved at submission (FR-009).

| Field | Type | Notes |
|-------|------|-------|
| `request_id` | int | FK to `access_request` |
| `user_id` | int, null | Resolved user approver |
| `team_id` | int, null | Resolved team approver (members notified; any member may decide) |
| `source` | enum | `policy`, `home_admin`, `org_admin_fallback` |

Constraint: exactly one of `user_id` or `team_id` is set. The requester is never inserted (FR-012).

### Decision (`access_request_decision`)

A recorded approve or deny (FR-014).

| Field | Type | Notes |
|-------|------|-------|
| `id` | int | |
| `request_id` | int | FK |
| `actor_user_id` | int, null | Null only for the on-call rule |
| `actor_label` | string | `On-call schedule` for auto-approval (FR-021); otherwise the user's login |
| `action` | enum | `approve`, `deny` |
| `channel` | enum | `web`, `email`, `slack`, `on_call` |
| `decided_at` | timestamp | |

**Constraints**: Unique on `(request_id, actor_user_id)` so one approver cannot approve twice (second approval counts once, FR-011). The requester can never be an actor (FR-012, enforced in service code and tested).

### Grant (`access_grant`)

The applied access for an approved request, with the snapshot needed to revert exactly (FR-017).

| Field | Type | Notes |
|-------|------|-------|
| `id`, `uid` | int, string | |
| `org_id` | int | |
| `request_id` | int | FK, unique |
| `user_id` | int | Grantee |
| `kind` | enum | `resource_access`, `team_membership`, `role_elevation`, `cross_org` |
| `target_type`, `target_uid` | | As on the request |
| `applied_level` | string | Managed permission level or role set by the grant |
| `prior_state` | json | Snapshot before apply: previous managed permission level (or none), previous basic role, previous team membership (`was_member` bool), previous org membership (`created_org_membership` bool) |
| `start_at` | timestamp | When applied |
| `end_at` | timestamp | Enforced by sweeper (FR-019) |
| `state` | enum | `active`, `ended`, `revoked`, `revert_failed` |
| `reverted_at` | timestamp, null | |
| `revert_skipped_reason` | string, null | Set when a conflicting change was kept (R-02, R-03) |
| `reminder_sent_at` | timestamp, null | FR-025 |
| `created_at`, `updated_at` | timestamp | |

**Indexes**: `(state, end_at)` for the sweeper; `(org_id, user_id, state)`.

**Invariants**:
- A grant row exists only after the decision that authorises it is recorded (FR-016).
- `prior_state` is written in the same transaction as the state change to `active`.
- Revert changes only the fields named in `prior_state` and the applied change (FR-017).
- A grant's `end_at` is moved, not duplicated, by an approved extension (FR-024).

### Approval Policy (`approval_policy`)

Rules attached to a home (FR-034, FR-035).

| Field | Type | Notes |
|-------|------|-------|
| `id`, `uid` | int, string | |
| `org_id` | int | |
| `home_type` | enum | `org`, `folder`, `team`, `data_source` |
| `home_uid` | string | Empty for `org` home; exactly one org default policy per org |
| `required_approvals` | int | 1 or 2 |
| `default_duration_seconds` | int | Default 3600 (spec assumption) |
| `max_duration_seconds` | int | Default instance ceiling; capped at `max_grant_duration` on save (FR-037 related, spec US10 scenario 4) |
| `allowed_kinds` | json array | Subset of request kinds |
| `slack_contact_point_uid` | string, null | Must reference an existing Slack contact point (spec assumptions) |
| `on_call_source_id` | int, null | FK to `on_call_source` |
| `team_permanent_allowed` | bool | Team policies only (FR-023) |
| `updated_by`, `updated_at` | | |

**Invariants**:
- Unique `(org_id, home_type, home_uid)`.
- Folder policy inherited by subfolders with no own policy (FR-034); resolution is performed at submission and stored on the request.
- `max_duration_seconds` ≤ instance ceiling (24 hours hard cap; default 8 hours configurable).

### Approval Policy Approvers (`approval_policy_approver`)

| Field | Type | Notes |
|-------|------|-------|
| `policy_id` | int | FK |
| `user_id` | int, null | |
| `team_id` | int, null | |

Constraint: exactly one of `user_id` or `team_id` is set. An empty set means "the Admins of the home" (FR-035).

### On-call Source (`on_call_source`)

| Field | Type | Notes |
|-------|------|-------|
| `id`, `uid` | int, string | |
| `org_id` | int | |
| `provider` | enum | `grafana_irm`, `pagerduty`, `opsgenie_us`, `opsgenie_eu`, `http_json` |
| `endpoint` | string | For custom HTTP; validated URL (HTTP or HTTPS) |
| `json_path` | string | For `http_json`; selects emails from the response |
| `secure_settings` | encrypted blob | API keys, header values (FR-032); never returned after save |

**Notes**: A source is referenced by one or more policies. Deleting a source in use is refused.

### Slack Signing Secret (extension of Slack contact point)

Not a new table. An optional `signing_secret` is stored as a secret on the Slack contact point's settings, through the existing secrets path, per research.md R-06. It is never returned after save.

### Home (conceptual, not stored)

Derived at submission from the target and request kind (FR-005): folder for folder and dashboard resource access; the data source itself for data source access; the team for team membership; the folder of the dashboard for role elevation requested from a dashboard; the org for role elevation requested elsewhere. The home is recorded on the request as `home_type` and `home_uid`.

### Timeline Event (`access_request_event`)

Stores creates, applies, reverts, reminders and policy changes shown in the request timeline (FR-041) and feeding logs and metrics.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int | |
| `request_id` | int, null | Null for policy events |
| `org_id` | int | |
| `event` | enum | `created`, `decided`, `approved_on_call`, `applied`, `reverted`, `revert_skipped_conflict`, `revert_failed`, `reminder_sent`, `extended`, `expired`, `revoked`, `cancelled`, `failed`, `policy_changed`, `slack_message_posted`, `slack_message_updated` |
| `actor_user_id` | int, null | |
| `detail` | json | Non-secret detail only |
| `created_at` | timestamp | |

Timeline visibility is limited to requester, resolved approvers and org admins (FR-044).

### Org Access Settings (`access_request_org_setting`)

Per-org switches for FR-037 (added by T016; no entity was defined for them before).

| Field | Type | Notes |
|-------|------|-------|
| `org_id` | int | Unique |
| `enabled` | bool | Turns the feature off for the org; routes return 404 (T130) |
| `role_elevation_enabled` | bool | Allows Viewer or None users to request Editor or Admin (US6) |
| `updated_by`, `updated_at` | | |

## State Machine: Access Request

```text
            submit
  (none) ───────────► pending
                        │
     ┌──────────────────┼──────────────────────┬──────────────────┬────────────┐
     │ approvals met    │ any deny              │ requester         │ on-call     │ apply fails
     ▼                  ▼                       │ cancels or        │ eligible    │
 approved            denied                    │ feature off       │ (auto)      │
     │                  (terminal)              ▼                   ▼             ▼
     │ grant ends        cancelled (terminal)  cancelled          approved     failed (terminal; reason shown to approvers)
     ▼
  expired (terminal)          revoked (terminal, by approver or org admin)
```

Rules:
- Only `pending` can change to `approved`, `denied` or `cancelled`. Any later decision is refused and the existing state stands (FR-013).
- `approved` moves to `expired` when its grant ends normally, or to `revoked` on early end (FR-017, US9).
- An `approved` request with a failed apply is `failed`, not `approved` (spec edge case).
- `failed` and `denied` never move on. A new request must be created.
- A deny from any approver is terminal even with two required approvals (US2 scenario 6).

## State Machine: Grant

```text
   created (pending apply)
      │ apply succeeds
      ▼
    active ──── end_at passes (sweeper) ──► ended
      │
      ├────── approver or org admin revokes ──► revoked
      │
      └────── revert fails ──► revert_failed (retried each sweep; reported to org admin after N failures)
```

Rules:
- `active` → `ended` or `revoked` is a single conditional update (`WHERE state = 'active'`) so only one instance can revert (research.md R-05).
- `revert_failed` is retried each sweep until it succeeds or is reported (spec edge case, target deleted or moved).
- Extension keeps the same grant and moves `end_at` (FR-024). No second grant row is created.

## Relationships

- Access Request 1 — 0..1 Grant (one grant per approved request)
- Access Request 1 — N Decision
- Access Request 1 — N Approver Snapshot row
- Access Request 1 — N Timeline Event
- Access Request 0..1 — 1 Parent Access Request (for extensions)
- Approval Policy 0..N — 1 On-call Source (optional)
- Approval Policy 1 — N Approver rows
- Approval Policy 0..1 — Home (folder, team, data source or org; org has exactly one default policy)

## Data Volume and Retention

- Requests and decisions are retained with the grant history. Retention follows the org's audit retention when Enterprise audit is on; OSS keeps them indefinitely unless purged by a later release. Purge policy is out of scope for this plan and recorded as a follow-up.
- Timeline events for a request are bounded by the request lifecycle (a few rows per request).
