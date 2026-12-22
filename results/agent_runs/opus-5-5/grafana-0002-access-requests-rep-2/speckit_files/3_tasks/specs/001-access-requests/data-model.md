# Data Model: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

The tables are created by SQL migrations in `pkg/services/sqlstore/migrations/accessrequest/` and must work on SQLite, MySQL and Postgres. All times are UTC `DATETIME`. `uid` values are short UIDs (`util.GenerateShortUID`) that are exposed through the API; `id` values are internal. Go models live in `pkg/services/accessrequest/models.go`.

## Enumerations

| Name | Values |
|------|--------|
| `Kind` | `resource_access`, `team_membership`, `role_elevation` |
| `TargetType` | `dashboard`, `folder`, `datasource`, `team`, `org` (for elevation the target is the org) |
| `Level` | resource: `View`, `Edit`, `Admin`; data source: `Query`, `Edit`, `Admin`; team: `Member`; elevation: `Editor`, `Admin` |
| `HomeType` | `folder`, `team`, `datasource`, `org` |
| `RequestState` | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` |
| `DecisionType` | `approve`, `deny` |
| `Channel` | `web`, `api`, `slack`, `oncall` (`api` is `web` when the call used a service-account token, so the two can be told apart in audit and metrics) |
| `GrantState` | `active`, `ended`, `revoked` |
| `GrantEndReason` | `expired`, `revoked_by_approver`, `relinquished`, `superseded`, `target_gone`, `requester_gone` |
| `RevertOutcome` | `reverted`, `skipped_changed`, `target_gone`, `partial` |
| `CancelReason` | `requester`, `feature_disabled`, `target_gone`, `requester_gone`, `kind_disallowed` |
| `OnCallSourceType` | `irm`, `pagerduty`, `opsgenie`, `custom` |

## Entity: AccessRequest — table `access_request`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK auto | |
| `uid` | varchar(40) | unique |
| `org_id` | bigint | owning org of the target (cross-org: not necessarily the requester's current org) |
| `kind` | varchar(32) | `Kind` |
| `target_type` | varchar(32) | `TargetType` |
| `target_uid` | varchar(64) | dashboard/folder/datasource UID, team UID, or empty for org |
| `level` | varchar(16) | `Level`, validated against kind and target type |
| `home_type` | varchar(16) | `HomeType`, derived by the server (FR-012/013) |
| `home_uid` | varchar(64) | empty for org home |
| `requester_user_id` | bigint | |
| `justification` | varchar(500 runes; column 2048 bytes) | plain text |
| `duration_seconds` | bigint NULL | NULL = permanent (team only, if policy allows) |
| `state` | varchar(16) | `RequestState` |
| `version` | int | optimistic concurrency (R-05) |
| `required_approvals` | int | 1 or 2, copied from policy at creation |
| `policy_uid` | varchar(40) NULL | effective policy at creation; NULL = implicit Admins-of-home |
| `no_eligible_approver` | bool | edge case "No eligible approver" |
| `summary_json` | text | snapshot `{public:{…}, restricted:{…}}` (FR-010); see Summary below |
| `extends_grant_id` | bigint NULL | FK → `access_grant.id` for extensions (FR-038) |
| `cross_org` | bool | requester was not a member of `org_id` at creation |
| `pending_key` | varchar(255) NULL | `"<requester>:<org>:<kind>:<target_type>:<target_uid>"` while pending, NULL otherwise; **unique** (FR-015) |
| `cancel_reason` | varchar(32) NULL | `CancelReason` |
| `created` | datetime | |
| `updated` | datetime | |
| `decided_at` | datetime NULL | time of final decision / terminal transition |

**Indexes**: `UQE(uid)`, `UQE(pending_key)`, `IDX(org_id, state)`, `IDX(requester_user_id, state)`, `IDX(state, created)` (pending timeout sweep), `IDX(home_type, home_uid, org_id)`.

**Validation**:
- `justification` is 1–500 runes after trimming, with control characters stripped.
- `duration_seconds` is between 900 and `min(policy.max_duration, cfg.max_grant_duration)` (FR-037). It may be NULL only when `kind=team_membership` and `policy.allow_permanent`.
- `kind=role_elevation` ⇒ `target_type=org` and `level ∈ {Editor, Admin}`, and the level must be higher than the requester's current basic role.
- `kind=team_membership` ⇒ `target_type=team`, `level=Member`, `home_type=team`.
- `kind=resource_access` ⇒ `target_type ∈ {dashboard, folder, datasource}`. The level set depends on the type.
- The kind must be in the effective policy's `allowed_kinds`. Elevation additionally needs `role_elevation_enabled` on the org. On a folder home, the effective policy must allow elevation: built-in default, org default, or a folder policy with `updated_by_org_admin=true` (FR-028). Otherwise the request is re-homed to the org (research R-08).
- At most 10 rows with `state=pending` per `requester_user_id` (checked in the transaction).

### State transitions

```text
                ┌──────────── cancel (requester | feature off | target/requester gone) ──► cancelled
                │
 (create) ──► pending ──── approve (count reaches required_approvals | on-call) ──► approved ──► [grant created]
                │  │
                │  └── deny (any eligible approver) ──► denied
                │
                └── 7 days without final decision (sweeper) ──► expired

 approved ──── grant revoked (approver/org admin/requester) ──► revoked
 approved ──── grant ended by expiry ──► expired   (request mirrors grant end, US1 AS5)
```

- Only `pending` requests accept decisions or cancellation. Any other state answers `409 {"state": "<state>"}` (FR-022).
- A request in `approved` moves to `expired` or `revoked` when its grant ends. For an **extension request**, the grant it extends carries the lifecycle. The extension request itself stays `approved`.
- Every transition is a conditional update on `(id, state='pending' or 'approved', version)` (R-05).

### Summary snapshot (`summary_json`)

```json
{
  "public": {
    "targetType": "dashboard",
    "title": "Payments overview",
    "folderPath": ["Payments", "Prod"],
    "orgName": "Main Org.",
    "levelLabel": "View"
  },
  "restricted": {
    "description": "…",
    "tags": ["payments"],
    "childDashboardTitles": ["…"],
    "datasource": { "type": "postgres", "url": "db:5432", "database": "payments" }
  }
}
```

`restricted` is serialized only for approvers and org admins (FR-008). It never contains a data source user, basic-auth user, `jsonData` or secure fields, and it never contains anyone's email or login (FR-009).

## Entity: Approver (resolved) — table `access_request_approver`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `request_id` | bigint | FK → `access_request.id` |
| `user_id` | bigint | resolved approver (never the requester, FR-019) |
| `source` | varchar(16) | `policy_user`, `policy_team`, `home_admin`, `org_admin_fallback` |
| `notified_at` | datetime NULL | |

**Indexes**: `UQE(request_id, user_id)` and `IDX(user_id)` (inbox query). This table decides who is listed and notified, and who can **view** the request. Whether a decision **counts** is checked again when it is made (R-08).

## Entity: Decision — table `access_request_decision`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `request_id` | bigint | FK |
| `actor_user_id` | bigint NULL | NULL ⇔ `channel=oncall` ("On-call schedule") |
| `decision` | varchar(8) | `DecisionType` |
| `channel` | varchar(8) | `Channel` |
| `created` | datetime | |

**Indexes**: `UQE(request_id, actor_user_id)`, so one decision per approver per request. On-call decisions use a NULL actor, and all three dialects allow repeated NULLs, so they don't conflict. Refused attempts are **not** stored here (they are audited, FR-050).

## Entity: Notification record — table `access_request_notification`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `request_id` | bigint | FK |
| `channel` | varchar(16) | `email`, `inapp`, `slack` |
| `contact_point_uid` | varchar(64) NULL | Slack only |
| `slack_channel_id` | varchar(64) NULL | from `chat.postMessage` response |
| `slack_channel_name` | varchar(128) NULL | shown on the card (FR-007) |
| `slack_ts` | varchar(32) NULL | message timestamp, used to update the message and match interactions |
| `slack_interactive` | bool | buttons were posted (signature verification possible) |
| `status` | varchar(16) | `sent`, `failed` |
| `error` | varchar(255) NULL | internal; never shown to the requester |
| `created` | datetime | |

**Indexes**: `IDX(request_id)`, `UQE(slack_channel_id, slack_ts)`.

## Entity: Slack replay guard — table `access_request_slack_replay`

| Column | Type | Notes |
|--------|------|-------|
| `signature_hash` | varchar(64) PK | SHA-256 of the `X-Slack-Signature` header |
| `created` | datetime | rows older than 10 min are pruned by the sweeper |

## Entity: Grant — table `access_grant`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `uid` | varchar(40) | unique |
| `request_id` | bigint | the request that created it (latest extension is tracked in `last_extension_request_id`) |
| `last_extension_request_id` | bigint NULL | |
| `org_id` | bigint | |
| `user_id` | bigint | requester |
| `kind` | varchar(32) | |
| `target_type`, `target_uid` | | as on the request |
| `applied_level` | varchar(16) | permission level / `Member` / basic role the grant set |
| `previous_level` | varchar(16) NULL | direct managed permission or basic role held before; NULL = none (FR-033) |
| `previous_team_member` | bool | team kind: membership existed before |
| `created_org_membership` | bool | cross-org: grant added the org membership |
| `role_slot` | varchar(64) NULL | `"<org>:<user>"` while an active elevation; **unique** (R-04) |
| `state` | varchar(16) | `GrantState` |
| `version` | int | optimistic concurrency |
| `starts_at` | datetime | |
| `ends_at` | datetime NULL | NULL = permanent |
| `reminder_sent_at` | datetime NULL | 15-min reminder (FR-038) |
| `ended_at` | datetime NULL | |
| `end_reason` | varchar(32) NULL | `GrantEndReason` |
| `ended_by_user_id` | bigint NULL | revoker |
| `revert_outcome` | varchar(32) NULL | `RevertOutcome` |
| `updated` | datetime | read by the HA grant-change watcher (R-07) |

**Indexes**: `UQE(uid)`, `UQE(role_slot)`, `IDX(state, ends_at)` (sweeper), `IDX(user_id, org_id, state)`, `IDX(updated)`.

### State transitions

```text
 (apply on approval) ──► active ──── ends_at ≤ now (sweeper) ──► ended (expired)
                          │   │
                          │   ├── revoke by approver/org admin ──► revoked
                          │   ├── relinquish by requester     ──► revoked (relinquished)
                          │   ├── newer elevation approved    ──► ended (superseded)
                          │   └── target/requester gone       ──► ended
                          │
                          └── approved extension: ends_at := approval_time + duration (stays active, FR-038)
```

Revert is executed **before** the conditional state update commits. If the revert fails transiently, the grant stays `active` and is retried on the next sweep. Revert rules are in research R-03.

## Entity: ApprovalPolicy — table `access_request_policy`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `uid` | varchar(40) | unique |
| `org_id` | bigint | |
| `home_type` | varchar(16) | `folder`, `team`, `datasource`, or `org` (org default) |
| `home_uid` | varchar(64) | empty for org default |
| `approver_user_uids` | text (JSON array of user UIDs) | empty + no teams ⇒ Admins of the home |
| `approver_team_uids` | text (JSON array) | |
| `required_approvals` | int | 1 or 2 |
| `max_duration_seconds` | bigint | ≤ `cfg.max_grant_duration` |
| `default_duration_seconds` | bigint | ≤ `max_duration_seconds` |
| `allowed_kinds` | text (JSON array of `Kind`) | `role_elevation` on non-org homes requires an org admin (FR-028) |
| `allow_permanent` | bool | team policies only |
| `contact_point_uid` | varchar(64) NULL | alerting receiver UID with a Slack integration |
| `oncall_source_type` | varchar(16) NULL | `OnCallSourceType` |
| `oncall_settings_json` | text NULL | non-secret settings (schedule IDs, region, URL, JSON path, header names) |
| `oncall_secure_json` | text NULL | values encrypted with `secrets.Service` (API key, header values); never returned (FR-046) |
| `oncall_auto_approve_kinds` | text (JSON array of `Kind`) | `role_elevation` never auto-approves `Admin` (FR-044) |
| `created_by`, `updated_by` | bigint | user IDs (FR-029); `updated_by` is also the "named by" check in FR-020 (R-08) |
| `updated_by_org_admin` | bool | was an org admin at write time; gates elevation on non-org homes |
| `created`, `updated` | datetime | |

**Indexes**: `UQE(org_id, home_type, home_uid)`.

**Validation**:
- `required_approvals ∈ {1, 2}`.
- `0 < default ≤ max ≤ cfg.max_grant_duration`.
- `allow_permanent` only when `home_type=team`.
- `oncall_*` and `contact_point_uid` must reference existing objects in the same org.
- Only org admins may change the `oncall_*` fields, add `role_elevation` to a non-org policy, or edit the org-default row (FR-028). A non-admin editor's save preserves these fields unchanged.

**Effective policy resolution**: for a folder home, walk the folder and its ancestors until a row is found, otherwise use the org default. For team and data source homes, use their own row, otherwise the org default. If there is no org default row, the built-in default applies: approvers = Admins of home, 1 approval, max = default = `min(1h, cfg.max)`, all kinds allowed (including `role_elevation` on folder homes, since no non-admin chose it; see research R-08), no Slack, no on-call.

## Entity: OrgSettings — table `access_request_org_settings`

| Column | Type | Notes |
|--------|------|-------|
| `org_id` | bigint PK | |
| `enabled` | bool | default true (row absent ⇒ true) |
| `role_elevation_enabled` | bool | default true |
| `updated_by` | bigint | |
| `updated` | datetime | |

## Entity: Inbox watermark — table `access_request_seen`

| Column | Type | Notes |
|--------|------|-------|
| `user_id` | bigint PK | |
| `last_seen_at` | datetime | used for the "decided since last visit" badge (R-11) |

## Instance settings (not persisted; `pkg/setting`)

```ini
[access_requests]
enabled = false
max_grant_duration = 8h        ; clamped to 24h
sweep_interval = 60s           ; minimum 10s
allow_cross_org_requests = true
oncall_cache_ttl = 30s
oncall_egress_allowlist =      ; comma-separated CIDRs/hostnames
```

## Relationships

```text
access_request_policy (0..1 per home) ── governs ──► access_request (many)
access_request 1 ── * access_request_approver
access_request 1 ── * access_request_decision
access_request 1 ── * access_request_notification
access_request 1 ── 0..1 access_grant  (via access_grant.request_id)
access_grant   1 ── * access_request   (extensions via access_request.extends_grant_id)
org 1 ── 0..1 access_request_org_settings
```
