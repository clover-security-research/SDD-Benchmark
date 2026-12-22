# Data Model: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by a new migration function `addAccessRequestMigrations(mg)` in `pkg/services/sqlstore/migrations/accessrequests_mig.go`. It is appended to the end of `(*OSSMigrations).AddMigration` and recorded in the migration-ID golden file (`migration_ids_golden_test.go` / `testdata`). Column types use the `migrator` package (`DB_BigInt`, `DB_NVarchar`, `DB_Text`, `DB_Bool`, `DB_DateTime`, `DB_Int`) so SQLite, MySQL and Postgres are all supported. JSON payloads are `DB_Text` (MediumText where they can grow), following existing Grafana tables. Times are stored in UTC.

## Enumerations

| Enum | Values |
|------|--------|
| `Kind` | `resource_access`, `team_membership`, `role_elevation` |
| `TargetType` | `dashboard`, `folder`, `datasource`, `team`, `org` |
| `Level` | resource: `View`, `Edit`, `Admin` (dashboard/folder) · `Query`, `Edit`, `Admin` (datasource) · team: `Member` · role: `Editor`, `Admin` |
| `HomeType` | `folder`, `datasource`, `team`, `org` |
| `RequestState` | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` |
| `GrantState` | `applying`, `active`, `ended`, `revoked`, `failed` |
| `DecisionType` | `approve`, `deny` |
| `Channel` | `web`, `email_link`, `slack`, `oncall`, `api` |
| `OnCallSourceType` | `irm`, `pagerduty`, `opsgenie`, `custom` |
| `EventType` | `created`, `notified`, `decision`, `approved`, `denied`, `auto_approved`, `grant_applied`, `grant_apply_failed`, `extension_requested`, `extended`, `reminder_sent`, `revoked`, `expired`, `cancelled`, `rerouted` |

`Grafana Server Admin` and the `Viewer`/`None` roles can never be a `Level` (FR-001). `Channel=email_link` is set when the web decision request carries `?via=email` from the email link. It is informational only and grants no extra authority.

---

## 1. `access_request` (Access request)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt PK autoincr | no | |
| `uid` | NVarchar(40) | no | Public identifier. Unique `(org_id, uid)` and globally unique `uid` (cross-org detail lookups by requester) |
| `org_id` | BigInt | no | Owning org (org B for cross-org) |
| `kind` | NVarchar(32) | no | `Kind` |
| `target_type` | NVarchar(32) | no | `TargetType` |
| `target_uid` | NVarchar(128) | no | dashboard/folder/datasource UID, team UID, or `""` for org |
| `level` | NVarchar(16) | no | `Level` |
| `home_type` | NVarchar(16) | no | Derived server-side (FR-009/010) |
| `home_uid` | NVarchar(128) | no | Folder UID / DS UID / team UID / `""` for org |
| `requester_user_id` | BigInt | no | |
| `justification` | NVarchar(1024) | no | Required, 1–1024 chars, plain text (rendered escaped) |
| `duration_seconds` | BigInt | yes | NULL only when `permanent=true` |
| `permanent` | Bool | no | Only `team_membership` and only if the policy allows it (FR-022) |
| `state` | NVarchar(16) | no | `RequestState` |
| `version` | BigInt | no | Optimistic concurrency (research R7) |
| `pending_key` | NVarchar(255) | yes | `<requester>:<kind>:<targetType>:<targetUID>` while pending, else NULL. Unique `(org_id, pending_key)` (FR-007) |
| `required_approvals` | Int | no | 1 or 2, snapshotted from policy; re-evaluated on policy change while pending (FR-035) |
| `policy_uid` | NVarchar(40) | yes | Governing policy, NULL = built-in defaults |
| `summary` | MediumText (JSON) | no | Approver-level resource summary captured at submission (FR-004). See *ResourceSummary* |
| `approvers_snapshot` | Text (JSON) | no | Display names (+ user IDs) of the people asked. Emails never stored here |
| `context_dashboard_uid` | NVarchar(128) | yes | Role elevation context (FR-011) |
| `context_folder_uid` | NVarchar(128) | yes | |
| `extends_grant_id` | BigInt | yes | FK → `access_request_grant.id` (FR-024) |
| `cross_org` | Bool | no | True when requester was not a member of `org_id` at submission (FR-006) |
| `slack_ref` | Text (JSON) | yes | `{contactPointUid, channelId, ts, updatable, interactive}` |
| `decided_at` | DateTime | yes | When state left `pending` |
| `created` | DateTime | no | |
| `updated` | DateTime | no | |

**Indexes**: unique `uid`; unique `(org_id, pending_key)`; `(org_id, state)`; `(requester_user_id, created)`; `(org_id, home_type, home_uid, state)`; `(org_id, target_type, target_uid)`.

**Validation (on create)**:
- `kind`/`target_type`/`level` must be a valid combination (table above). Datasource targets need user-level DS permissions to be supported (research R6).
- Client `home` (if sent) must equal the derived home, else `homeMismatch` (FR-010).
- `kind` must be in the governing policy's `allowed_kinds`. Role elevation also needs `role_elevation_enabled` (FR-014, US3-5).
- `duration_seconds` must satisfy 60 ≤ d ≤ `policy.max_duration_seconds` ≤ `cfg.AccessRequests.MaxGrantDuration` (≤ 24h). The error names the maximum (US1-6, FR-022).
- The requester must not already hold the level or higher, otherwise `alreadyGranted` and the UI redirects to the item (US1-7).
- The approver set, with the requester excluded, must not be empty after the org-admin fallback (FR-013).
- No other pending request may exist with the same `pending_key`, otherwise `409 duplicate` with the existing UID (FR-007).

### State transitions

```text
                  ┌──────────── cancel (requester) / target deleted / requester removed / org disabled ──► cancelled
                  │
 (create) ──► pending ──► approve (N distinct approvers reached, or on-call) ──► approved
                  │                                                                │
                  └──► deny (any approver) ──► denied                              │
                                                                                   ▼
                                       grant.ends_at passed (sweeper) ──► expired
                                       revoke (approver/org admin)    ──► revoked
```

- Only `pending → *` transitions are allowed through decisions and cancellation. `approved → expired | revoked` follows the grant.
- An approved request that *extends* a grant does not get its own grant: the linked grant's `ends_at` moves, and this request becomes `approved` while the original request stays `approved` until that grant ends (US5-2). If the linked grant had already ended, a fresh grant is created (US5-4).
- A permanent team membership stays `approved` (its grant never expires) until revoked.

---

## 2. `access_request_decision` (Decision)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt PK | no | |
| `org_id` | BigInt | no | |
| `request_id` | BigInt | no | FK → `access_request.id` |
| `actor_user_id` | BigInt | no | `0` for on-call |
| `actor_key` | NVarchar(64) | no | `user:<id>` or `oncall`. Unique `(request_id, actor_key)` (research R7) |
| `decision` | NVarchar(8) | no | `DecisionType` |
| `channel` | NVarchar(16) | no | `Channel` |
| `comment` | NVarchar(1024) | yes | Optional (FR-018) |
| `valid` | Bool | no | Set false when a pending request is rerouted, or when policy change removes this actor from approvers (FR-035, Edge Case "moved") |
| `created` | DateTime | no | |

**Rules**: An approval counts toward `required_approvals` only if it is `valid` and its actor is distinct. A deny ends the request at once (FR-016). The requester can never be an actor (FR-013/017).

---

## 3. `access_request_grant` (Grant)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt PK | no | |
| `uid` | NVarchar(40) | no | unique |
| `org_id` | BigInt | no | |
| `request_id` | BigInt | no | Request that created the grant |
| `user_id` | BigInt | no | Requester |
| `kind` | NVarchar(32) | no | Copied for metrics and sweeper |
| `state` | NVarchar(16) | no | `GrantState` |
| `starts_at` | DateTime | no | Approval time |
| `ends_at` | DateTime | yes | NULL for permanent team membership |
| `reminder_sent_at` | DateTime | yes | Reset when extended |
| `changes` | Text (JSON) | no | *GrantChanges*. Written before `active` |
| `last_error` | NVarchar(255) | yes | Sanitized apply/revert error |
| `attempts` | Int | no | Apply/revert retries |
| `version` | BigInt | no | Optimistic concurrency |
| `created` / `updated` | DateTime | no | |

**Indexes**: unique `uid`; `(state, ends_at)` (sweeper); `(state, reminder_sent_at, ends_at)`; `(org_id, user_id, state)`; `(request_id)`.

**State transitions**: `applying → active` (applied) · `applying → failed` (after max attempts; request timeline shows the failure, org admins are notified) · `active → ended` (expiry, target deleted, requester removed) · `active → revoked` (early revoke). Revert runs before the move to `ended`/`revoked` is committed. Revert is idempotent.

### GrantChanges (JSON)

```json
{
  "resourcePermission": { "resource": "folders|dashboards|datasources", "uid": "abc",
                          "previousLevel": "View|\"\"", "grantedLevel": "Edit", "applied": true },
  "teamMembership":     { "teamId": 12, "teamUid": "t-uid", "existedBefore": false, "applied": true },
  "basicRole":          { "previousRole": "Viewer", "grantedRole": "Editor", "applied": true },
  "orgMembership":      { "orgId": 3, "existedBefore": false, "applied": true }
}
```

Only the keys relevant to the kind are present. `applied:false` means nothing was applied because the user already had equal or higher access, so revert does nothing (Edge Case "Revert conflicts"). Revert rules (FR-020):
- `resourcePermission`: restore `previousLevel` only if the user's current *managed user* permission equals `grantedLevel`.
- `teamMembership`: remove only if `existedBefore=false` and the user is still a plain Member.
- `basicRole`: restore `previousRole` only if the current role equals `grantedRole`.
- `orgMembership`: remove only if `existedBefore=false` and the user's role in that org is still `None`. Otherwise the membership is kept.

---

## 4. `access_request_policy` (Approval policy)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt PK | no | |
| `uid` | NVarchar(40) | no | unique |
| `org_id` | BigInt | no | |
| `home_type` | NVarchar(16) | no | `folder`, `team`, `datasource`, `org` (org default) |
| `home_uid` | NVarchar(128) | no | `""` for org default. Unique `(org_id, home_type, home_uid)` |
| `approvers` | Text (JSON) | no | `[{ "type": "user|team", "uid": "…" }]`. Empty = "Admins of the home" |
| `required_approvals` | Int | no | 1 or 2 |
| `default_duration_seconds` | BigInt | no | ≤ `max_duration_seconds` |
| `max_duration_seconds` | BigInt | no | ≤ instance `max_grant_duration`. Rejected on save if higher (US4-2) |
| `allowed_kinds` | Text (JSON) | no | Subset of `Kind` valid for the home type (org default may include `role_elevation`; team homes only `team_membership`; folder/DS only `resource_access`) |
| `allowed_levels` | Text (JSON) | yes | Optional subset of levels (e.g., forbid Admin). NULL = all |
| `allow_permanent_membership` | Bool | no | Team homes only |
| `contact_point_uid` | NVarchar(40) | yes | Alerting receiver UID. Must exist in org and contain a Slack integration |
| `oncall` | Text (JSON) | yes | *OnCallSource* (non-secret part) |
| `oncall_secure` | Text | yes | Encrypted with `secrets.Service` (FR-031). Never returned |
| `created` / `updated` | DateTime | no | |
| `updated_by` | BigInt | no | |

**Inheritance**: For a folder home, the governing policy is the nearest ancestor folder with a policy, else the org default, else built-in defaults (FR-012, US4-3).
**Authorization**: View and edit need Admin on the home or org admin. The org default needs org admin (FR-033).
**On change**: Pending requests under the policy are re-evaluated: `required_approvals` is refreshed, decisions from actors no longer approvers are set `valid=false`, and if the approvals are now enough the request becomes approved (FR-035).

### OnCallSource (JSON)

```json
{ "type": "pagerduty|opsgenie|irm|custom",
  "scheduleIds": ["P123"],
  "region": "us|eu",
  "url": "https://oncall.example.com/now",
  "emailsPath": "data[].user.email",
  "headerNames": ["X-Api-Key"],
  "secureFieldsConfigured": ["apiKey", "header:X-Api-Key"] }
```
`oncall_secure` holds `{ "apiKey": "…", "headers": { "X-Api-Key": "…" } }` encrypted. Validation: `custom.url` must be `https://`. `emailsPath` must compile as JMESPath. `region` applies only to Opsgenie. `scheduleIds` are required for pagerduty, opsgenie and irm.

---

## 5. `access_request_org_settings` (Org access-request settings)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `org_id` | BigInt PK | no | |
| `enabled` | Bool | no | Default true when instance-enabled |
| `role_elevation_enabled` | Bool | no | Default true |
| `updated` | DateTime | no | |
| `updated_by` | BigInt | no | |

A missing row means the defaults. Disabling cancels pending requests (sweeper). Active grants keep expiring normally.

---

## 6. `access_request_event` (Timeline)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt PK | no | |
| `org_id` | BigInt | no | |
| `request_id` | BigInt | no | Index `(request_id, created)` |
| `type` | NVarchar(32) | no | `EventType` |
| `actor_user_id` | BigInt | yes | NULL for system/sweeper. `0` + `channel=oncall` for on-call |
| `channel` | NVarchar(16) | yes | |
| `data` | Text (JSON) | yes | e.g., `{ "comment": "…", "endsAt": "…", "recipients": 7, "overflow": 2 }`. No secrets, no emails |
| `created` | DateTime | no | |

Satisfies FR-042. The timeline is written in the same transaction as the state change it describes.

---

## 7. `access_request_notification` (In-app notifications)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt PK | no | |
| `org_id` | BigInt | no | |
| `user_id` | BigInt | no | Recipient |
| `request_id` | BigInt | no | |
| `type` | NVarchar(32) | no | `new_request`, `decided`, `reminder`, `revoked`, `expired`, `cancelled` |
| `read_at` | DateTime | yes | |
| `created` | DateTime | no | |

**Indexes**: `(user_id, read_at, created)`. Rows older than 30 days are deleted by the sweeper.

---

## Derived/read models (not tables)

- **ResourceSummary** (stored in `access_request.summary`, approver-only, FR-004): `kind`, `title`, `folderPath[]` (titles), `description`, `tags[]`; folders: `dashboardCount`, `dashboardTitles[]` (first 50, direct children); datasources: `type`, `url`, `database` (never `user`, `basicAuthUser`, secure JSON); `adminHolders[]` (display names); `approvers[]` (display names); `notificationDestination` (contact point name).
- **RequestPreview** (pre-submission, FR-003/005): `kind`, `title`, `folderPath[]`, `requestableLevels[]`, `durationDefaultSeconds`, `durationMaxSeconds`, `allowPermanent`, `approverNames[]`, `alreadyHeld` (bool, in-org only).
- **RequestView**: the request plus decisions and timeline. `summary` is present only for approvers and org admins. Approver entries contain names only for requesters (FR-041).

## Relationships

```text
access_request_policy (0..1 per home) ──governs──► access_request (N)
access_request (1) ──► access_request_decision (N)
access_request (1) ──► access_request_event (N)
access_request (1) ──► access_request_grant (0..1)   [extension requests: extends_grant_id → existing grant]
access_request (1) ──► access_request_notification (N)
access_request_org_settings (1 per org)
External: user, org_user, team/team_member (managed permissions), folder/dashboard (unified storage),
          data_source, alerting receivers (contact points), secrets
```
