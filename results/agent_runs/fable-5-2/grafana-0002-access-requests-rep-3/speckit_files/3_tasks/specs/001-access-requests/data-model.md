# Data Model: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are created by one migration file,
`pkg/services/sqlstore/migrations/accessrequests/` (registered in `migrations.go`), and must work on
SQLite, MySQL and PostgreSQL. Times are UTC. `uid` columns are short UIDs generated with the
repository's UID helper. No table stores a secret in clear text.

## Entity overview

```text
access_request_org_settings (1 per org)
access_policy (1 per home) ──┐
                             │ resolved at request and decision time
access_request ──< access_request_decision
      │ 0..1
      ▼
access_grant >── access_grant_effect   (many grants may share one effect)
access_request_slack_binding (1 per org + contact point)
access_request_notification (per user)
```

## 1. `access_request`

One ask by one user for one piece of access in one org.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40), unique | Public identifier |
| `org_id` | bigint | Org that owns the target (for cross-org: the owning org) |
| `requester_user_id` | bigint | Human user |
| `requester_org_member` | bool | False for a cross-org request |
| `kind` | varchar | `resource` \| `team` \| `role` |
| `target_kind` | varchar | `dashboard` \| `folder` \| `datasource` \| `team` \| `org` |
| `target_uid` | varchar | UID of the target; for `role` the org id as string |
| `level` | varchar | `View`/`Edit`/`Admin`, `Query`/`Edit`/`Admin`, `Member`, or role `Editor`/`Admin` |
| `home_kind`, `home_uid` | varchar | Derived by the system at creation (FR-011); re-derived at decision time |
| `context_dashboard_uid` | varchar, null | For `role`: dashboard the user was looking at |
| `justification` | text | 1–1000 chars, plain text |
| `duration_seconds` | int | 0 = permanent (team only, when policy allows) |
| `required_approvals` | smallint | 1 or 2, from the policy at creation; re-read at decision time |
| `state` | varchar | See state machine |
| `close_reason` | varchar, null | e.g. `lapsed`, `cancelled_by_requester`, `target_deleted`, `requester_disabled` |
| `summary` | text (JSON) | Sanitised **full** resource summary (FR-006, FR-008) |
| `announce_binding_id` | bigint, null | Slack binding used, if any |
| `announce_receiver_name`, `announce_channel_name` | varchar, null | Shown to requester |
| `announce_channel_id`, `announce_message_ts` | varchar, null | Approver-only; used to update the message |
| `extends_grant_id` | bigint, null | Grant this request seeks to extend |
| `pending_key` | varchar, null, **unique** | hash(org, requester, kind, target, level) while pending, NULL once closed |
| `lapses_at` | datetime | created + 7 days |
| `decided_at` | datetime, null | |
| `version` | int | Optimistic concurrency |
| `created`, `updated` | datetime | |

Indexes: (`org_id`, `state`), (`requester_user_id`, `created`), (`org_id`, `home_kind`, `home_uid`,
`state`), (`state`, `lapses_at`).

**Validation** (FR-001, FR-004, FR-024): kind/target/level combination must be valid; Server Admin is
not a level; requester must not already hold the access; kind allowed by the applicable policy;
`duration_seconds` ≤ policy max ≤ instance max ≤ 24h; permanent only for `team` with
`allow_permanent_membership`; non-members may only create `resource` requests; stated home must equal
the derived home; rate limits (R-19).

**State machine**

```text
            ┌──────────── cancel by requester / lapse after 7 days /
            │             target deleted / requester disabled
            ▼
Pending ──► Cancelled
   │
   ├─ deny by any eligible approver ──────────────► Denied
   │
   └─ required approvals reached / on-call match ─► Approved ──► Expired  (window closed, reversal done)
                                                        │
                                                        └──────► Revoked  (ended early: approver, org admin,
                                                                           holder, admin change, target/user gone)
```

Approved, Denied, Cancelled, Expired and Revoked accept no further decisions. A request approved as
an extension of an active grant goes to Approved and then follows the state of the grant it
extended.

## 2. `access_request_decision`

Append-only. No update or delete code path exists (FR-020).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint | |
| `org_id` | bigint | |
| `actor_kind` | varchar | `user` \| `oncall` |
| `actor_user_id` | bigint, null | Null for `oncall` |
| `actor_label` | varchar | Display name at the time, or "On-call schedule" |
| `verdict` | varchar | `approve` \| `deny` |
| `channel` | varchar | `web` \| `email` \| `slack` \| `oncall` |
| `created` | datetime | |

Unique: (`request_id`, `actor_kind`, `actor_user_id`) — one person never counts twice.
An approval counts toward a two-approval request only while its author is still eligible (FR-016);
this is evaluated when counting, not stored.

## 3. `access_grant`

The time-boxed access resulting from an approved request. At most one per request.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40), unique | |
| `request_id` | bigint, **unique** | |
| `org_id`, `user_id` | bigint | |
| `effect_id` | bigint | Main effect (resource permission, team membership or org role) |
| `org_member_effect_id` | bigint, null | Cross-org only |
| `level` | varchar | What this grant contributes |
| `status` | varchar | `applying` \| `active` \| `ending` \| `ended` \| `revoked` |
| `starts_at` | datetime, null | Set when applied (FR-024) |
| `ends_at` | datetime, null | Null = permanent team membership |
| `end_reason` | varchar, null | `window_closed`, `revoked`, `given_up`, `superseded_by_admin_change`, `target_gone`, `user_gone` |
| `ended_by_user_id` | bigint, null | |
| `ended_at` | datetime, null | Set only after reversal succeeded |
| `reminder_sent_at` | datetime, null | |
| `revert_attempts` | int | |
| `last_error` | text, null | Last apply/revert failure (no secrets) |
| `next_attempt_at` | datetime, null | |
| `version` | int | |

Indexes: (`status`, `ends_at`), (`status`, `next_attempt_at`), (`user_id`, `org_id`, `status`).

```text
applying ─► active ─► ending ─► ended      (request → Expired)
                 └──► ending ─► revoked    (request → Revoked)
```

`ending` means "must be reverted"; the reverter keeps retrying until the reversal succeeds.

## 4. `access_grant_effect` (the ledger)

One row per thing Access Requests is currently holding changed for a user.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id`, `user_id` | bigint | |
| `effect_kind` | varchar | `resource_permission` \| `team_member` \| `org_role` \| `org_member` |
| `target_kind`, `target_uid` | varchar | Empty for `org_role` / `org_member` |
| `baseline` | varchar | What the user has without any grant (`""` = nothing / not a member) |
| `applied` | varchar | What Access Requests last wrote |
| `version` | int | |
| `updated` | datetime | |

Unique: (`org_id`, `user_id`, `effect_kind`, `target_kind`, `target_uid`).

**Invariants** (FR-025, R-10, R-11)

1. `applied = max(baseline, levels of all grants in applying/active on this effect)`.
2. The stored Grafana state equals `applied` whenever Access Requests was the last writer.
3. A write by anybody else to the covered state sets `baseline` to that value in the same
   transaction; if it is below `applied`, the remaining grants on the effect are moved to `ending`
   with reason `superseded_by_admin_change` and nothing is written back over the administrator's
   value.
4. When the last grant on an effect ends, `baseline` is written back (unless rule 3 already made it
   the stored value) and the row is deleted.
5. `org_member` effects are removed, and the membership dropped, only when the user holds nothing
   else in that org (R-16).
6. `StandingAccess` (R-06) reads `baseline`, never `applied`.

Level order used by `max`: resource `"" < View < Edit < Admin` (data source `"" < Query < Edit <
Admin`); role `None < Viewer < Editor < Admin`; membership `"" < Member`.

## 5. `access_policy`

Rules for one home.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40), unique | |
| `org_id` | bigint | |
| `home_kind` | varchar | `org` \| `folder` \| `team` \| `datasource` |
| `home_uid` | varchar | Empty for the org default |
| `approver_user_ids`, `approver_team_ids` | text (JSON arrays) | Empty = Admins of the home |
| `required_approvals` | smallint | 1 (default) or 2 |
| `default_duration_seconds`, `max_duration_seconds` | int | max ≤ instance max; default ≤ max |
| `allowed_kinds` | text (JSON array) | Subset of `resource`, `team`, `role` |
| `allow_permanent_membership` | bool | Team homes only |
| `receiver_uid` | varchar, null | Alerting Slack contact point |
| `oncall_type` | varchar, null | `irm` \| `pagerduty` \| `opsgenie_us` \| `opsgenie_eu` \| `custom` |
| `oncall_settings` | text (JSON), null | Non-secret: schedule ids, URL, header names, JMESPath |
| `oncall_secure_settings` | blob, null | Encrypted with `secrets.Service` |
| `oncall_destination_fp` | varchar, null | Fingerprint the secrets are bound to (FR-033) |
| `elevation_enabled` | bool | Folder homes only; org-admin only (FR-013) |
| `elevation_max_auto_role` | varchar | `Editor` (default) or `Admin` |
| `version` | int | |
| `created`, `updated`, `updated_by` | | |

Unique: (`org_id`, `home_kind`, `home_uid`).

**Validation**: approvers must be users/teams of the org; contact point must exist in the org and be
a Slack integration; custom URL passes the destination guard; secrets required when the destination
fingerprint changes; fields locked by FR-013/R-08 rejected for non-org-admins when
`elevation_enabled` is (or would become) true; `role` in `allowed_kinds` is meaningful only for the
org policy and elevation-enabled folders.

**Resolution** (FR-012): policy on the home → for folders, nearest ancestor policy → org default →
built-in defaults (1 approval, default 1h, max = instance max, all kinds allowed, no contact point,
no on-call source). Role elevation resolves from the elevation-enabled folder only (R-08).

## 6. `access_request_org_settings`

| Field | Type | Notes |
|---|---|---|
| `org_id` | bigint PK | |
| `enabled` | bool | Default true (effective only if toggle and instance setting are on) |
| `role_elevation_enabled` | bool | Default true |
| `allow_non_member_requests` | bool | Default true |
| `updated`, `updated_by` | | |

A missing row means defaults.

## 7. `access_request_slack_binding`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `public_id` | varchar(40), unique | Random; used in the Slack request URL |
| `org_id` | bigint | |
| `receiver_uid` | varchar | Alerting contact point |
| `signing_secret` | blob | Encrypted with `secrets.Service`; never returned |
| `settings_fp` | varchar | Fingerprint of the Slack settings the secret was approved for |
| `created_by`, `updated_by`, `created`, `updated` | | Org admin only |

Unique: (`org_id`, `receiver_uid`). Buttons are offered only when a binding exists and `settings_fp`
matches the contact point's current settings.

## 8. `access_request_notification`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id`, `user_id` | bigint | Recipient |
| `request_uid` | varchar | |
| `type` | varchar | `new_request`, `approved`, `denied`, `revoked`, `expired`, `cancelled`, `expiring_soon` |
| `created` | datetime | |
| `read_at` | datetime, null | |

Index: (`user_id`, `read_at`, `created`). Rows older than 30 days are removed by the sweep. The row
holds no resource details; the client fetches the request, which applies the viewer's view (FR-007).

## 9. Non-persisted shapes

- **ResourceSummary (full)**: `kind`, `title`, `folderPath`, `description`, `tags`; folders:
  `dashboardCount`, `dashboardTitles`; data sources: `type`, `url` (credentials stripped),
  `database`, `user`; `admins[] {name, login, email}`; `approvers[] {name, login, email}`;
  `announcement {contactPointName, channelName, channelId}`.
- **ResourceSummary (limited)**: `kind`, `title`, `approverNames[]`, `channelName`. Built by
  allow-list (R-18).
- **Home**: `{kind, uid}`; **Eligibility result**: `{canView, view: full|limited, canDecide,
  canRevoke, canCancel, canGiveUp, reason}`.

## 10. Retention

Requests, decisions and grants are kept (administrative records, spec assumption) and are deleted
only with their org or, for the requester's personal data, by the existing user-deletion path, which
must also end that user's active grants first.
