# Data Model: Access Requests & Just-in-Time Access

Tables are created in the main SQL database (SQLite, MySQL, PostgreSQL). All have `id` (bigint, auto-increment), `created` and `updated` unless noted. Times are UTC epoch seconds. No foreign keys, following repository practice; history must survive deletion of users and resources (FR-061), so names are copied.

## Overview

```text
access_policy (home) ──governs──▶ access_request ──1:n──▶ access_request_decision
                                       │ 1:n ─▶ access_request_event
                                       │ 1:n ─▶ access_request_notification
                                       └ 1:0..1 ─▶ access_grant ──1:n──▶ access_grant_effect
                                                        │ n:1
                                                        ▼
                                                 access_standing
```

An approved extension points at the original grant through `extends_grant_id`; it does not create one.

## access_request

| Column | Type | Notes |
|---|---|---|
| uid | varchar(40) | unique |
| org_id | bigint | owning org |
| requester_id, requester_uid, requester_login, requester_name | | copied |
| requester_org_id | bigint | differs from `org_id` for cross-org |
| kind | varchar(20) | `resource`, `team`, `role` |
| target_kind | varchar(20) | `dashboard`, `folder`, `datasource`, `team`, `org_role` |
| target_uid | varchar(190) | empty for `org_role` |
| target_title | nvarchar(255) | copied |
| level | varchar(20) | see below |
| duration_seconds | bigint | 0 only when `permanent` |
| permanent | bool | teams only |
| justification | text | 1 to 500 characters after trimming |
| home_kind, home_uid | | `folder`, `team`, `datasource`, `org` |
| context_dashboard_uid | varchar(40) null | role elevation only |
| state | varchar(20) | see transitions |
| version | bigint | compare-and-set |
| pending_key | varchar(64) null | unique; hash of org, requester, target, is-extension; null once not pending |
| extends_grant_id | bigint null | |
| resource_snapshot | text | JSON for the approver view, sanitized before storage |
| expires_at | bigint | created + 7 days |
| decided_at | bigint null | |

Indexes: unique `uid`; unique `pending_key`; `(org_id, state)`; `(requester_id, state)`; `(requester_id, created)` for the hourly limit; `(state, expires_at)`.

**Levels**: dashboard and folder `View|Edit|Admin`; data source `Query|Edit|Admin`; team `Member`; org role `Editor|Admin`.

**Transitions**

```text
pending ──▶ approved ──▶ expired   (grant window closed)
   │            └──────▶ revoked   (ended early)
   ├──▶ denied
   ├──▶ cancelled   (requester, or target deleted)
   └──▶ expired     (7 days)
```

While the feature is off, pending requests cannot be decided but still expire.

All others are refused. An approved extension stays `approved` and follows its grant. "Could not be applied" is a grant status, not a request state.

## access_request_decision

| Column | Notes |
|---|---|
| request_id | |
| author_kind | `user`, `oncall` |
| author_id | user ID; 0 for on-call |
| author_name, author_login | copied |
| decision | `approve`, `deny` |
| channel | `web`, `email`, `slack`, `oncall` |
| source_type | on-call source used, if any |
| comment | optional, up to 500 characters |

Unique `(request_id, author_kind, author_id)`: one person cannot supply two approvals. `author_id` must differ from the requester, checked in the store as well as the service. `email` is recorded when a signed-in user decides after arriving from the emailed link.

## access_request_event

Append-only timeline: `request_id`, `type`, `actor_kind`, `actor_id`, `actor_name`, `channel`, `data` (JSON, no secrets). Types: `created`, `apply_failed`, `applied`, `extended`, `reminded`, `role_reset_by_idp`, `rerouted`, `revoked`, `ended`, `revert_failed`, `cancelled`, `expired`, `effects_listed`. Index `(request_id, created)`.

## access_grant

| Column | Notes |
|---|---|
| uid | unique |
| request_id | unique; applying twice is impossible |
| org_id, user_id | |
| target_kind, target_uid, level | copied from the request |
| status | `applying`, `active`, `reverting`, `ended`, `revoked`, `apply_failed`, `permanent` |
| added_org_membership | bool; cross-org only |
| starts_at, ends_at | set when applied; `ends_at` null only when permanent |
| end_reason | `window`, `revoked`, `idp_reset`, `user_removed`, `admin_changed` |
| reminded_at | null until sent |
| attempts, next_attempt_at, last_error | retry state |
| lease_until, version | one worker at a time |

Indexes: `(status, ends_at)`, `(status, next_attempt_at)`, `(org_id, user_id, status)`, `(updated)`.

- **Open** means `applying`, `active` or `reverting`.
- `permanent` counts as standing access everywhere (FR-024).
- Extension: `ends_at = max(ends_at, approved_at + duration)`, only while `active`. Otherwise a new grant is created. `reminded_at` is cleared.

## access_standing

What a user holds on a target without any grant. Exists only while a grant on that target is open.

| Column | Notes |
|---|---|
| org_id, user_id, target_kind, target_uid | unique together |
| level | empty = nothing; for `org_role`, the standing role |
| is_member | teams and cross-org membership |
| version | compare-and-set |

Effective access = highest of `level` and all active grants on the target. Created on the first grant, updated when someone else changes the target, deleted after the last revert.

## access_grant_effect

What the grantee did using the grant (research R4).

| Column | Notes |
|---|---|
| grant_id, org_id, actor_id | |
| effect_kind | `resource_permission`, `team_member`, `org_role`, `org_member`, `service_account`, `token`, `role_assignment` |
| target_kind, target_uid | what was changed |
| principal_kind, principal_id | who gained |
| previous, applied | levels |
| benefits_grantee | bool |
| disposition | `open`, `kept`, `reverted`, `listed`, `failed` |
| kept_by_id | org admin with standing access |

Indexes: `(grant_id, disposition)`; `(effect_kind, principal_id)`.

## access_policy

| Column | Notes |
|---|---|
| org_id, home_kind, home_uid | unique together; `home_kind = org`, empty UID is the org default |
| approvers | JSON list of `{kind: user\|team, uid}`; empty means standing Admins of the home |
| required_approvals | 1 or 2 |
| max_duration_seconds, default_duration_seconds | default ≤ max ≤ instance ceiling |
| allowed_kinds | JSON subset of `resource`, `team`, `role` |
| allow_permanent | teams only |
| contact_point_uid | null or a Slack contact point the editor may view |
| oncall_type, oncall_settings | settings are JSON with no secrets |
| oncall_secrets | encrypted blob; never returned |
| elevation_state | `off`, `enabled`, `suspended`; folders only |
| slack_state | `off`, `verified`, `suspended` |
| slack_fingerprint, slack_team_id, slack_channel_id | set by verification |
| version | returned as an ETag; stale writes are refused; keys the on-call cache |
| updated_by_id, updated_by_name | |

**Rules**

- Lookup: nearest folder upwards, then the org default, then built-in defaults (standing Admins, 1 approval, 4 h or the ceiling if lower).
- `elevation_state = enabled` requires an org admin with standing access and at least one explicit approver. A subfolder with its own policy never inherits it.
- When someone other than an org admin changes approvers, required approvals, on-call source or contact point, `enabled` becomes `suspended`.
- Changing the on-call type or destination clears `oncall_secrets`, which must be sent again.
- With fewer than two eligible approvers for two approvals, saving succeeds with a warning.

## access_request_notification

Outbox and Slack message record, written in the same transaction as the change it announces.

| Column | Notes |
|---|---|
| request_id, event_type | |
| channel | `email`, `slack` |
| recipient | user ID or contact point UID |
| dedupe_key | unique |
| status, attempts, next_attempt_at, last_error | `pending`, `sent`, `failed` |
| slack_integration_uid, slack_token_hash, slack_channel_id, slack_message_ts | Slack only |

Index `(slack_token_hash)`. In-app notification is the inbox query itself, so it has no row.

## access_asserted_email

`user_id` (unique), `email` (lowercase), `auth_module`, `asserted_at`. Written by the post-auth hook only when changed.

## Org settings

`kvstore`, namespace `accessrequests`, key `settings`, per org: `{enabled: true, roleElevationEnabled: true}`. The default policy is the `access_policy` row with `home_kind = org`.
