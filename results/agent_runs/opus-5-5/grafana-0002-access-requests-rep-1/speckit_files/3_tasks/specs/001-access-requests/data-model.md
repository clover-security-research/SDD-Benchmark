# Data Model: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by `pkg/services/sqlstore/migrations/accessrequests_mig.go` using the xorm `migrator` (portable across SQLite, MySQL, Postgres). Times are stored as `DateTime` in UTC. Every table carries `org_id`; all queries are org-scoped except "my requests" (requester across orgs, needed for cross-org requests, FR-007).

Go types live in `pkg/services/accessrequests/models.go`; API DTOs are defined in [contracts/rest-api.md](./contracts/rest-api.md).

---

## Enumerations

| Enum | Values | Notes |
|---|---|---|
| `RequestKind` | `resource`, `team`, `elevation` | FR-001 |
| `TargetKind` | `dashboard`, `folder`, `datasource`, `team`, `org` | `org` only for elevation |
| `Level` | dashboard/folder: `View`, `Edit`, `Admin`; datasource: `Query`, `Edit`, `Admin`; team: `Member`; elevation: `Editor`, `Admin` | Names match managed-permission levels / basic roles; `GrafanaAdmin` never accepted |
| `HomeKind` | `folder`, `datasource`, `team`, `org` | Derived server-side (FR-009) |
| `RequestState` | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` | FR-047 |
| `GrantState` | `pending_apply`, `active`, `ended`, `revoked`, `revert_failed` | `revert_failed` = "ending overdue" |
| `DecisionOutcome` | `approve`, `deny` | |
| `Channel` | `web`, `email`, `slack`, `oncall`, `system` | `email` = decision made on the page reached from an email link (`?via=email`) |
| `CancelReason` | `requester`, `timeout`, `target_removed`, `requester_removed` | Disabling the feature never cancels requests or grants |
| `OnCallSourceType` | `irm`, `pagerduty`, `opsgenie`, `custom` | FR-030 |

---

## Entity: Access Request — table `access_request`

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | BIGINT PK autoincr | |
| `uid` | VARCHAR(40) | unique; generated `util.GenerateShortUID()` |
| `org_id` | BIGINT | owning org of the target (cross-org: the target's org) |
| `kind` | VARCHAR(20) | `RequestKind` |
| `target_kind` | VARCHAR(20) | `TargetKind` |
| `target_uid` | VARCHAR(40) | dashboard/folder/datasource UID, team UID, or `""` for org |
| `target_id` | BIGINT NULL | team numeric ID (resolved at create; managed perms use team ID) |
| `level` | VARCHAR(20) | `Level` |
| `home_kind` / `home_uid` | VARCHAR(20) / VARCHAR(40) | derived server-side (FR-009) |
| `context_kind` / `context_uid` | VARCHAR(20) / VARCHAR(40) | elevation only: `folder`+UID of dashboard's folder, else `org` (FR-010) |
| `context_dashboard_uid` | VARCHAR(40) NULL | elevation only, informational |
| `policy_id` | BIGINT NULL | effective policy at creation (NULL = built-in defaults) |
| `required_approvals` | INT | frozen from policy at creation (1 or 2) — edge case "policy changes while pending" |
| `max_duration_seconds` | INT | frozen from policy at creation |
| `requester_user_id` | BIGINT | |
| `justification` | VARCHAR(500) | required, 1–500 chars (FR-003); stored raw, rendered as plain text everywhere |
| `duration_seconds` | INT NULL | NULL only for permanent team membership (FR-025) |
| `state` | VARCHAR(20) | `RequestState`, default `pending` |
| `pending_key` | VARCHAR(40) | `'pending'` while pending, else `uid` — used for the duplicate unique index (research R19) |
| `cancel_reason` | VARCHAR(30) NULL | `CancelReason` |
| `no_approver_available` | BOOL | edge case: no eligible approver resolved |
| `oncall_status` | VARCHAR(20) NULL | `not_configured`, `matched`, `not_on_call`, `unavailable` (scenario 3.3) |
| `summary_snapshot` | TEXT (JSON) | approver-level summary at submission (FR-045); see *Resource Summary* below |
| `notified_approver_ids` | TEXT (JSON array of int64) | approvers notified at creation (for "who was asked", FR-004) |
| `notified_channels` | TEXT (JSON array) | e.g. `["in_app","email","slack:#payments-access"]` |
| `contact_point_uid` | VARCHAR(40) NULL | from policy at creation |
| `slack_channel_id` / `slack_message_ts` | VARCHAR(40) NULL | for update + action verification (FR-039) |
| `slack_buttons_enabled` | BOOL | whether Approve/Deny buttons were posted (vs. *Open in Grafana*, FR-040) |
| `extends_grant_id` | BIGINT NULL | FK → `access_request_grant.id` (FR-029) |
| `version` | INT | optimistic concurrency (research R6) |
| `created` / `updated` / `decided_at` | DATETIME | `decided_at` NULL until decided |

**Indexes**: unique `(uid)`; unique `(org_id, requester_user_id, kind, target_kind, target_uid, pending_key)` (duplicate rule FR-006); `(org_id, state, created)`; `(org_id, home_kind, home_uid, state)`; `(requester_user_id, state)`.

**Validation rules**:
- `kind`/`target_kind`/`level` combination must be one of FR-001's; `elevation` level ∈ {`Editor`,`Admin`} and must be *higher* than the requester's current basic role.
- `duration_seconds` ≤ `max_duration_seconds` ≤ instance `max_grant_duration` (≤ 24h hard ceiling); NULL only if `kind=team` and the policy allows permanent membership (FR-025, Story 6.2).
- Kind must be in the effective policy's `allowed_kinds` (Story 2.5); elevation additionally requires org setting `elevation_enabled` (Story 8.2).
- Cross-org (`org_id` ≠ requester's current org) only for `kind=resource` and only when `cross_org_requests` is on (FR-008).
- Requester holds < 20 pending requests (FR-048); requester is a `user` identity (not SA/anon).
- Refused if requester already has the access or an `active` grant covers it (FR-006).

### State transitions

```text
                 ┌──────────── cancel (requester) / 7-day timeout / target_removed ───────────┐
                 │                                                                             ▼
 [create] ──► pending ──approve (N distinct eligible approvals or on-call match)──► approved ──┐   cancelled
                 │                                                                   │         │
                 └──deny (any eligible approver)──► denied                           │         │
                                                                                     ▼         │
                                              grant end time reached ──► expired    revoke ──► revoked
```

- `pending → approved`: approvals count reaches `required_approvals` (distinct actor IDs) or on-call auto-approval (actor = system "On-call schedule"). Grant created in the same transaction (`pending_apply`), applied after commit.
- `pending → denied`: first eligible deny (FR-019).
- `pending → cancelled`: requester cancel, 7-day timeout, target/requester removed.
- `approved → expired`: grant end passes and revert succeeds (or nothing left to revert).
- `approved → revoked`: eligible approver/org admin revokes (FR-028).
- Extension requests (`extends_grant_id` set) on approval move the *existing* grant's `end_at` and the extension request ends in `approved`; it never creates a second grant (FR-029). The original request remains `approved` until its (extended) grant ends.
- Permanent team membership grants stay `approved` indefinitely (no expiry), revocable.
- All terminal states are immutable; transitions use `UPDATE … WHERE state='pending' AND version=?` (research R6).

---

## Entity: Decision — table `access_request_decision`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `org_id` | BIGINT | |
| `request_id` | BIGINT | FK → `access_request.id` |
| `outcome` | VARCHAR(10) | `approve` / `deny` |
| `actor_user_id` | BIGINT NULL | NULL when actor is the on-call system |
| `actor_kind` | VARCHAR(20) | `user` or `oncall` (display "On-call schedule") |
| `channel` | VARCHAR(10) | `Channel` |
| `note` | VARCHAR(500) NULL | optional deny note (plain text) |
| `created` | DATETIME | |

**Indexes**: unique `(request_id, actor_user_id, actor_kind)` — the same approver cannot count twice (FR-019); `(request_id)`.

**Rules**: `actor_user_id ≠ request.requester_user_id` (FR-020, enforced in service and asserted in tests for SC-004); eligibility re-evaluated at insert time (FR-013); for elevation to `Admin`, actor must be an org admin or an org-admin-named elevation approver, and `oncall` only when `oncall_allow_admin_elevation` (FR-016).

---

## Entity: Grant — table `access_request_grant`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `org_id` | BIGINT | |
| `request_id` | BIGINT | FK → `access_request.id` (the original request) |
| `user_id` | BIGINT | requester |
| `change_kind` | VARCHAR(30) | `managed_permission`, `team_membership`, `basic_role` |
| `resource_kind` / `resource_id` | VARCHAR(20) / VARCHAR(40) | `dashboards`/`folders`/`datasources`/`teams` + UID or team ID |
| `previous_level` | VARCHAR(20) | user's direct managed level before apply, `""` if none (research R3) |
| `granted_level` | VARCHAR(20) | level set by the grant |
| `previous_role` / `granted_role` | VARCHAR(20) NULL | elevation only |
| `added_org_membership` | BOOL | cross-org: grant added the org membership (FR-007) |
| `start_at` | DATETIME | time of apply |
| `end_at` | DATETIME NULL | NULL = permanent team membership |
| `state` | VARCHAR(20) | `GrantState` |
| `reminder_sent_at` | DATETIME NULL | FR-029 |
| `revert_attempts` | INT | FR-027 |
| `last_error` | VARCHAR(255) NULL | sanitised error text for admins (no secrets) |
| `revoked_by_user_id` | BIGINT NULL | FR-028 |
| `ended_at` | DATETIME NULL | |
| `created` / `updated` | DATETIME | |

**Indexes**: `(state, end_at)` (sweeper); `(state, reminder_sent_at, end_at)`; `(org_id, user_id, resource_kind, resource_id, state)` (coverage checks); `(request_id)`.

**Revert rules** (FR-026, research R3):
- `managed_permission` / `team_membership`: if current direct level == `granted_level` → set `previous_level` (empty → remove); else record `revert_skipped_changed` and leave.
- `basic_role`: if current role == `granted_role` → set `previous_role`; else leave and note in timeline (Story 3.4).
- `added_org_membership`: remove the org membership only if role is `None` and the user has no other direct managed permission or team membership in that org.
- Target, user or org already gone → mark `ended` with nothing to revert.
- Failure → `revert_failed`, `revert_attempts++`, retried each sweep until success; never silently dropped.

**State transitions**: `pending_apply → active` (apply succeeded) · `active → ended` (expiry, target/user removed) · `active → revoked` · `active|revoked-in-progress → revert_failed → ended|revoked` (retry succeeded). Extension: `end_at` updated in place while `active`, bounded by `approval_time + max_duration_seconds` (FR-029).

---

## Entity: Timeline event — table `access_request_event`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `org_id` | BIGINT | |
| `request_id` | BIGINT | |
| `type` | VARCHAR(40) | `created`, `notified`, `approved_partial`, `approved`, `denied`, `auto_approved`, `oncall_unavailable`, `applied`, `apply_failed`, `extension_requested`, `extended`, `reminder_sent`, `revoked`, `expired`, `revert_failed`, `revert_skipped_changed`, `cancelled` |
| `actor_user_id` | BIGINT NULL | |
| `actor_kind` | VARCHAR(20) | `user`, `oncall`, `system` |
| `channel` | VARCHAR(10) NULL | |
| `data` | TEXT (JSON) NULL | small structured details (e.g., new end time); never secrets/on-call bodies |
| `created` | DATETIME | |

Index `(request_id, created)`. Satisfies FR-046 timeline.

---

## Entity: Approval Policy — table `access_request_policy`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `uid` | VARCHAR(40) | unique |
| `org_id` | BIGINT | |
| `owner_kind` / `owner_uid` | VARCHAR(20) / VARCHAR(40) | `folder`/`team`/`datasource` + UID, or `org` + `""` (org default) |
| `approver_user_ids` | TEXT (JSON int64[]) | empty + empty teams = "Admins of the home" |
| `approver_team_ids` | TEXT (JSON int64[]) | |
| `required_approvals` | INT | 1 or 2, default 1 |
| `default_duration_seconds` | INT | ≤ max |
| `max_duration_seconds` | INT | ≤ instance `max_grant_duration` |
| `allowed_kinds` | TEXT (JSON) | subset of `["resource","team","elevation"]` valid for the owner kind; empty = all |
| `allowed_levels` | TEXT (JSON) | e.g. `["View","Edit"]`; empty = all levels for the owner kind |
| `allow_permanent_membership` | BOOL | teams only (FR-025) |
| `contact_point_uid` | VARCHAR(40) NULL | Slack-capable contact point (FR-036, FR-038) |
| `oncall_type` | VARCHAR(20) NULL | `OnCallSourceType`; applies to resource/team requests homed here |
| `oncall_json` | TEXT (JSON) NULL | non-secret settings: schedule ID, region, URL, method, emails selector, header names |
| **Elevation fields (org-admin-only, FR-015/FR-016)** | | |
| `elevation_enabled_here` | BOOL | folder policies: "elevation from this folder" routing active |
| `elevation_approver_user_ids` / `elevation_approver_team_ids` | TEXT (JSON) | |
| `elevation_required_approvals` | INT NULL | |
| `elevation_oncall_type` / `elevation_oncall_json` | VARCHAR(20) / TEXT NULL | |
| `oncall_allow_admin_elevation` | BOOL | default false (FR-016) |
| `secure_json_data` | BLOB NULL | encrypted map: `apiKey`, `headers.<name>`, `elevation.apiKey`, … (FR-035) |
| `version` | INT | optimistic concurrency on edit |
| `created` / `updated` / `updated_by` | DATETIME / DATETIME / BIGINT | |

**Indexes**: unique `(org_id, owner_kind, owner_uid)`; unique `(uid)`.

**Validation rules**:
- Writing non-elevation fields requires `accessrequests.policies:write` on the owner scope (Admins of the home, org admins). Writing any elevation field requires `accessrequests.elevation:write` (org admins only); a non-org-admin save that changes elevation fields → `403` (FR-015). Saves without elevation fields keep stored values.
- `required_approvals ∈ {1,2}`; `default ≤ max ≤ cfg.MaxGrantDuration ≤ 24h`.
- `allowed_levels` must be valid for the owner kind; `allow_permanent_membership` only for teams.
- Approver users/teams must belong to `org_id`.
- `contact_point_uid` must exist in the org and contain a Slack integration.
- Custom on-call URL must be `http(s)` and allowed by `oncall_allowed_destinations` (FR-033).
- Secure fields are write-only: API input `null` keeps, `""` clears, value replaces; output only `secureFieldsSet` (FR-035).
- Deleting a folder/team/data source deletes its policy (lazy: sweeper / on read).

**Inheritance**: folder policy applies to the folder and all descendants until a descendant has its own (FR-014). Effective policy resolution order: home's own → nearest ancestor folder → org default → built-in defaults (1 approval, default 1h, max = instance max, all kinds).

---

## Entity: Org Access Requests Settings — table `access_request_org_settings`

| Column | Type | Notes |
|---|---|---|
| `org_id` | BIGINT PK | |
| `enabled` | BOOL | default true (instance setting still gates) — FR-050 |
| `elevation_enabled` | BOOL | default true |
| `updated` / `updated_by` | DATETIME / BIGINT | |

The org default policy is the `access_request_policy` row with `owner_kind='org'`. Missing row = defaults.

---

## Entity: In-app notification — table `access_request_notification`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `org_id` | BIGINT | |
| `user_id` | BIGINT | recipient |
| `request_id` | BIGINT | |
| `type` | VARCHAR(30) | `new_request`, `decided`, `expiring`, `cancelled`, `revoked`, `oncall_unavailable` |
| `created` | DATETIME | |
| `read_at` | DATETIME NULL | |

Index `(user_id, read_at, created)`. Rows older than 30 days are deleted by the sweeper.

---

## Value object: Resource Summary (stored in `summary_snapshot`, returned per viewer)

| Field | Requester view | Approver / org admin view |
|---|---|---|
| `kind`, `title`, `folderPath` (titles) | ✓ | ✓ |
| `approvers[]` (display names) and `notifiedChannels[]` | ✓ | ✓ |
| `description`, `tags` | — | ✓ |
| Folder: `dashboardCount`, `dashboardTitles[]` (direct children, max 50) | — | ✓ |
| Data source: `type`, `name`, `urlHost`, `database` | — | ✓ |
| `admins[]` (`login`, `email`, `name`) of the target | — | ✓ |
| Data source user name, credentials, secure fields | never | never |

FR-044/FR-045. The requester view is computed live from the target (and from the snapshot if the target has changed); the approver view is served from the snapshot.

---

## Relationships

```text
access_request_org_settings 1─1 org
access_request_policy  *─1 org            (owner = folder | team | datasource | org)
access_request         *─1 org
access_request         *─0..1 access_request_policy  (effective policy at creation)
access_request         1─* access_request_decision
access_request         1─* access_request_event
access_request         1─0..1 access_request_grant   (original request)
access_request         *─0..1 access_request_grant   (extension → extends_grant_id)
access_request_notification *─1 access_request
```
