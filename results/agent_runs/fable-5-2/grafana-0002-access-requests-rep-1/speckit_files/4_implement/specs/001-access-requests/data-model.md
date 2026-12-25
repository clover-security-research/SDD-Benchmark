# Phase 1 Data Model: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-24 | Decisions referenced as R*n* are in [research.md](./research.md).

All tables are new, created by migrations in `pkg/services/sqlstore/migrations/accessrequest/` and must work on SQLite, MySQL and PostgreSQL. Every table carries `org_id` (the **owning** org) and every query filters on it. IDs are `BIGINT` auto-increment; `uid` columns are random, unguessable strings (128 bits). Times are UTC.

## Enumerations

| Enum | Values |
|---|---|
| `kind` | `resource`, `team`, `elevation` |
| `target_kind` | `dashboard`, `folder`, `datasource`, `team`, `org_role` |
| `level` | dashboards/folders: `View` < `Edit` < `Admin`; data sources: `Query` < `Edit` < `Admin`; team: `Member`; elevation: `Editor` < `Admin` |
| `home_kind` | `folder`, `datasource`, `team`, `org` |
| request `state` | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` |
| grant `state` | `applying`, `active`, `ended`, `revoked` |
| grant `end_reason` | `expired`, `revoked`, `superseded`, `target_deleted`, `requester_removed`, `extended_into` |
| decision `verdict` | `approve`, `deny` |
| `channel` | `grafana`, `slack`, `oncall` |
| `actor_kind` | `user`, `oncall`, `system` |
| on-call `source_type` | `grafana_irm`, `pagerduty`, `opsgenie_us`, `opsgenie_eu`, `custom` |

Server-wide administration is not a value of any enum (FR-001).

## Entities

### `access_request`

| Field | Type | Notes |
|---|---|---|
| `id`, `uid` | | `uid` unique |
| `org_id` | int | owning org (from the link for cross-org) |
| `kind`, `target_kind` | enum | |
| `target_ref` | string(190) | reference exactly as supplied by the requester (dashboard/folder/data source/team UID; empty for elevation) |
| `requested_level` | enum | |
| `resolved` | bool | false ⇒ target/org did not exist or request is not routable; never routed, visible to requester only (R5) |
| `home_kind`, `home_ref` | | system-derived at creation, re-derived at each decision (R4); empty when unresolved |
| `requester_user_id` | int | always the authenticated caller (FR-004) |
| `requester_external` | bool | requester was not a member of `org_id` at creation |
| `justification` | text | 1–1000 chars, plain text |
| `duration_seconds` | int | 0 = permanent (team only, policy must allow) |
| `state` | enum | |
| `state_reason` | string | machine code, e.g. `auto_cancelled`, `target_deleted`, `requester_removed`, `no_eligible_approver`, `exceeds_max_duration` |
| `origin_dashboard_uid`, `origin_folder_uid` | string, nullable | elevation only; server-validated (R7) |
| `extends_grant_id` | int, nullable | extension link (FR-038) |
| `pending_key` | string, nullable, **unique** | hash(requester, org, kind, target_ref, level) while pending, NULL otherwise (duplicate guard) |
| `announce_receiver_uid`, `slack_channel_id`, `slack_message_ts` | nullable | where it was announced; used to bind Slack clicks and update the message |
| `routed_at`, `decided_at`, `created`, `updated` | time | |
| `version` | int | optimistic concurrency for decisions |

Indexes: (`org_id`, `state`), (`requester_user_id`, `state`), (`org_id`, `home_kind`, `home_ref`, `state`), (`state`, `created`).

**Validation** (create): kind/target/level combination valid; requester is a signed-in, enabled human; justification length; duration within instance maximum (always) and policy maximum (see R5 for when this is reported); not already holding ≥ level (only evaluated/reported when the requester can see the target); pending cap, rate limit, cool-down, duplicate (before resolution); kind allowed by policy and org settings; elevation/team not externally managed (R15); non-members: `resource` only and cross-org enabled.

**State transitions**

```text
            create
              │
              ▼
          ┌────────┐  deny (any eligible approver)          ┌────────┐
          │pending │ ──────────────────────────────────────▶│ denied │
          └────────┘                                        └────────┘
            │  │  requester cancels / 7 days / target deleted / requester removed
            │  └───────────────────────────────────────────▶ cancelled
            │ required approvals reached, or on-call match; re-validation passes
            ▼
        ┌──────────┐  grant window closes        ┌─────────┐
        │ approved │ ───────────────────────────▶│ expired │
        └──────────┘                             └─────────┘
            │ approver / org admin revokes       ┌─────────┐
            └───────────────────────────────────▶│ revoked │
                                                 └─────────┘
```

Only `pending` accepts decisions; all transitions are compare-and-set on (`state`, `version`). Terminal states never change. An approved extension request moves straight to `expired` with its grant `end_reason = extended_into` once it has moved the original grant's end time (it never has an active grant of its own unless the original had already ended).

### `access_request_decision`

| Field | Notes |
|---|---|
| `id`, `request_id`, `org_id` | |
| `actor_kind` | `user` or `oncall` |
| `actor_user_id` | nullable (null for `oncall`) |
| `verdict`, `channel` | |
| `policy_ref` | policy / elevation-rule UID and version the decision was evaluated under |
| `created` | |

Unique (`request_id`, `actor_kind`, `actor_user_id`). Invariant enforced in the service **and** asserted in the store: `actor_user_id != access_request.requester_user_id`.

### `access_request_grant`

| Field | Notes |
|---|---|
| `id`, `uid`, `request_id` (unique), `org_id`, `user_id` | |
| `kind`, `target_kind`, `target_ref`, `applied_level` | copied from the validated request — never from a client |
| `starts_at`, `ends_at` | `ends_at` NULL only for permanent team membership |
| `state`, `end_reason` | |
| `prior_level` | direct managed level before the grant, NULL if none (resource) |
| `added_membership` | bool — team: was the membership created by this grant |
| `prior_org_role` | elevation |
| `added_org_membership` | cross-org: org membership created by this grant |
| `applied_fingerprint` | opaque: identity + `updated` of the rows written (R3) |
| `reminder_sent_at`, `revert_attempts`, `last_revert_error` (code only), `reverted_at` | |

Indexes: (`state`, `ends_at`), (`org_id`, `user_id`, `target_kind`, `target_ref`, `state`).

Rules: apply writes exactly one of {managed permission, team membership, org role} (+ org membership when cross-org). Revert follows R3: write only if the current fingerprint equals `applied_fingerprint`; restore `max(prior_level, other active grants)`; otherwise close as `superseded` without writing. `ended`/`revoked` are terminal; a grant whose revert fails stays `active`.

### `access_request_policy`

One per home, plus one org default (`home_kind = org`). Unique (`org_id`, `home_kind`, `home_ref`).

| Field | Notes |
|---|---|
| `uid`, `org_id`, `home_kind`, `home_ref` | |
| `approvers` | JSON list of `{kind: user\|team, id}`; same org; empty ⇒ Admins of the home |
| `required_approvals` | 1 or 2 |
| `default_duration_seconds`, `max_duration_seconds` | default ≤ max ≤ instance max |
| `allowed_kinds` | subset valid for the home kind; **never** contains `elevation` except on the org default |
| `allow_permanent` | team homes only |
| `receiver_uid`, `receiver_set_by` | optional notification destination; saver must be able to read that receiver |
| `oncall_source_type`, `oncall_config` | non-secret settings (schedule ID, URL, header name, path expression) |
| `oncall_secure` | encrypted secrets (API key, header value); write-only |
| `oncall_set_by` | user who last changed the on-call source |
| `created_by`, `updated_by`, `created`, `updated`, `version` | |

Validation on save (FR-041): durations; approvers exist in org; approvals ∈ {1,2}; receiver readable by the saver; on-call URL passes the destination rules statically (scheme, host not literal-IP-internal) and again dynamically on every call (R12); changing provider/URL/host clears `oncall_secure` unless new secrets are supplied in the same save (FR-043). On a folder/team/data source policy any elevation-related field is rejected.

### `access_request_elevation_rule`

Org-admin-managed (R7). Unique (`org_id`, `folder_uid`). Fields: `uid`, `folder_uid`, `approvers` (JSON, as above; empty ⇒ org admins), `oncall_source_type`, `oncall_config`, `oncall_secure`, `max_auto_role` (`Editor` default, or `Admin`), audit columns, `version`. Applies to elevation requests whose validated origin folder is this folder or a descendant (nearest wins).

### `access_request_org_settings`

PK `org_id`. `enabled` (default true when the instance has the feature on), `elevation_enabled`, `cross_org_enabled`, audit columns.

### `access_request_slack_integration`

Unique (`org_id`, `receiver_uid`); `uid` unique (forms the interaction URL). `signing_secret` (encrypted, write-only), `slack_team_id`, audit columns (R10).

### `access_request_event`

Append-only timeline and change record (FR-014, US4-9). `id`, `org_id`, `request_id` / `grant_id` / `policy_uid` (nullable), `type` (`created`, `routed`, `decision`, `oncall_check_failed`, `grant_applied`, `grant_extended`, `reminder_sent`, `grant_reverted`, `grant_revoked`, `revert_failed`, `cancelled`, `policy_changed`, `settings_changed`, …), `actor_kind`, `actor_user_id`, `channel`, `details` (JSON of non-secret fields; for policy changes a field-level diff with secrets shown only as "changed"), `created`.

### `access_request_notification`

In-app items (R9). `id`, `org_id`, `user_id`, `request_id`, `type`, `created`, `read_at`. Index (`user_id`, `read_at`). Rows exist only for users entitled to view the request at the time of the event and are filtered again by entitlement on read.

## Relationships

```text
org ──1:1── org_settings
org ──1:N── policy (0..1 per home, 1 org default)
org ──1:N── elevation_rule (0..1 per folder)
org ──1:N── slack_integration (0..1 per receiver)
access_request ──1:N── decision
access_request ──0..1── grant            (created on approval)
access_request ──0..1──▶ grant           (extends_grant_id)
access_request / grant / policy ──1:N── event
access_request ──1:N── notification
```

## Non-persistent / derived

- **Home** and **effective policy**: computed (R4); not stored as authority.
- **Eligible approvers**: computed at notification time (enumeration) and at decision time (membership test) (R6).
- **Trusted e-mail**: computed (R11).
- **On-call answers**: in-memory cache, TTL 30 s, per policy/rule + version.
- **Rate-limit counters** and **Slack replay markers**: `remotecache`.
- **Instance settings**: `[access_requests]` in configuration.

## Clean-up

- Org deleted → all rows for the org removed (register with `pkg/services/org/orgdelete`).
- Team deleted / data source deleted / folder deleted → policies and rules for that home removed, pending requests cancelled, grants closed (`target_deleted`) by the sweeper reconciliation (and by the team-delete hook in `pkg/services/team/teamdelete` where available).
- User deleted → pending requests cancelled, grants closed, notifications removed; decisions and events keep the numeric actor ID for the record.
