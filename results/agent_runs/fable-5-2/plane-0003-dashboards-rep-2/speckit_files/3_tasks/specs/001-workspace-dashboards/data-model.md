# Data Model: Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new tables live in the `db` app (`apps/api/plane/db/models/dashboard.py`, exported from `plane/db/models/__init__.py`), extend the existing `BaseModel` (uuid `id`, `created_at`, `updated_at`, `created_by`, `updated_by`, soft-delete `deleted_at`) and are created by one generated migration (`makemigrations db -n workspace_dashboards`, which also rewrites `apps/api/migrations_lockfile.txt`). Only new data is introduced.

## Relationships

```text
Workspace 1 ── 1 WorkspaceDashboardSettings
Workspace 1 ── * Dashboard ── * DashboardMember ── 1 User
                    │
                    ├── * DashboardWidget ── * DashboardWidgetProject ── 1 Project
                    ├── * DashboardDigest ── * DashboardDigestRecipient
                    │           └── * DashboardDigestSend
                    └── 0..1 DeployBoard (entity_name="dashboard")   [existing table]
Workspace 1 ── * WorkspaceActivity
(instance)  ── InstanceConfiguration keys (category DASHBOARDS)       [existing table]
(instance)  ── * DashboardDailyMetric
```

## Dashboard — `dashboards`

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace, cascade | Every lookup filters by it |
| `name` | char(255) | Required, trimmed, not blank |
| `description` | text, blank | Plain text |
| `logo_props` | JSON | Emoji/icon, same shape as other entities |
| `owner` | FK User, `SET_NULL`, nullable | Must be an active workspace admin/member when set. A dashboard whose owner is missing or inactive is treated as "owner inactive" (digests, public page and embeds paused) until a workspace admin transfers it |
| `access` | small int: `0` private, `1` specific people, `2` workspace | Default `0` |
| `filters` | JSON | Saved dashboard filters: `date_range`, `priority[]`, `label_ids[]`, `assignee_ids[]`; validated against an allow-list of keys and value shapes |
| `last_opened_at` | datetime, null, indexed | Written at most hourly |
| `owner_paused_notified_at` | datetime, null | When workspace admins were last told the owner is inactive |

Rules:
- Created only by workspace admins/members; creator becomes `owner`; `access` starts private (FR-001, FR-003).
- At most 24 widgets (checked under a row lock on the dashboard when adding or duplicating) and 5 digests (FR-005, FR-030).
- Transfer: new owner must be an active admin/member of the same workspace; if they were an editor/viewer row, that row is removed; the previous owner gets no row (FR-002).
- Delete: soft-deletes the dashboard, its members, widgets, digests and recipients, disables and soft-deletes its `DeployBoard`, and clears its public state cache in the same transaction/commit hook.
- Duplicate: new private dashboard owned by the caller with copies of widgets (definition, layout), `filters`; no members, digests, deploy board; external widgets copied without `header_value_encrypted` and with empty value/history/error (FR-008). The copy's widget projects are limited to projects the caller is in.

## DashboardMember — `dashboard_members`

| Field | Type | Notes |
|---|---|---|
| `dashboard` | FK Dashboard, cascade | |
| `member` | FK User, cascade | Must be an active member of the dashboard's workspace |
| `role` | small int: `1` editor, `2` viewer | Editors must be workspace admin/member; guests can only be viewers |

Unique `(dashboard, member)` where `deleted_at` is null. The owner never has a row. Rows are ignored at request time if the person is no longer an active workspace member, or (for editors) is now a guest.

## DashboardWidget — `dashboard_widgets`

| Field | Type | Notes |
|---|---|---|
| `dashboard` | FK Dashboard, cascade | |
| `type` | char: `number`, `bar`, `line`, `pie`, `table`, `external` | Immutable after creation |
| `title` | char(255) | |
| `x`, `y`, `w`, `h` | small ints | 12-column grid; `0 ≤ x`, `1 ≤ w`, `x + w ≤ 12`, `h ≥ 1` |
| `config` | JSON | See below; validated per type by a serializer with an explicit schema; unknown keys rejected |
| `version` | positive int, default 1 | Incremented whenever `type`-relevant definition (`config` or projects) changes; not on title/layout changes |
| `header_value_encrypted` | text, blank | External only. Fernet ciphertext. Never serialized, never copied |
| `source_origin` | char(300), blank | External only. `scheme://host:port` the stored header value belongs to |
| `last_value` | decimal/float, null | External only. Last good value |
| `last_success_at` | datetime, null | External only |
| `history` | JSON list | External only. Up to 30 `{t, v}` points |
| `last_error` | JSON, null | External only. `{kind, status, excerpt (≤512 bytes), at}`; editors only |
| `next_fetch_at` | datetime, null, indexed | External only |

`config` for Plane-data widgets:

| Key | Values |
|---|---|
| `measure` | `work_item_count`, `estimate_points`, `cycle_progress` |
| `group_by` | `state`, `state_group`, `priority`, `assignee`, `label`, `cycle`, `module`, `created_at`, `completed_at`; null for `number` |
| `filters` | allow-listed keys: `priority[]`, `state_group[]`, `state_ids[]`, `label_ids[]`, `assignee_ids[]`, `cycle_ids[]`, `module_ids[]`, `date_range` |
| `columns` | table only; subset of a fixed column list |
| `display` | chart options (donut, palette, legend) — presentation only |

`config` for external widgets: `url`, `header_name` (optional), `value_path`, `unit`, `interval_minutes` ∈ {5, 15, 60}, `show_sparkline`.

Rules:
- Identifier-valued filters are checked at save to belong to the dashboard's workspace.
- Changing `url` so that its scheme/host/port differ from `source_origin` clears `header_value_encrypted` unless a new value is supplied in the same request (FR-022).
- External widgets cannot be created or refreshed while the instance switch for external widgets is off; they show "disabled".

## DashboardWidgetProject — `dashboard_widget_projects`

| Field | Type | Notes |
|---|---|---|
| `widget` | FK DashboardWidget, cascade | |
| `project` | FK Project, cascade | Must belong to the dashboard's workspace |

Unique `(widget, project)`. Write rule: resulting set = `(submitted ∩ projects where both owner and caller are active members) ∪ (existing rows whose project the caller is not in)`; a submitted project outside the allowed set is rejected (FR-013). Deleted/archived projects and projects the principal has left are excluded when the scope is computed, not by deleting rows.

## Widget result (not a table)

Redis entry, TTL 600 s.

| Part | Content |
|---|---|
| Key | `dash:r:{widget_id}:{version}:{filters_hash}:{entitlement_key}` |
| Value | `{series, totals, row_count, rows (table, in-app only), computed_at}` |

`entitlement_key` is defined in research.md §4. Table rows are stored only under in-app keys; the public payload is built from `row_count`.

## DashboardDigest — `dashboard_digests`

| Field | Type | Notes |
|---|---|---|
| `dashboard` | FK Dashboard, cascade | |
| `subject` | char(255) | Single line |
| `frequency` | char: `daily`, `weekly`, `monthly` | |
| `weekdays` | JSON list of 0–6 | Required, non-empty for weekly |
| `month_day` | small int 1–31, null | Required for monthly; clamps to month end |
| `time_of_day` | time | Local time, minute precision |
| `timezone` | char(64) | Must be a valid IANA zone |
| `saved_by` | FK User | Set to the caller on every create/update |
| `next_run_at` | datetime (UTC), indexed | Recomputed on save and on each claim |
| `last_sent_at` | datetime, null | |
| `last_status` | char | `sent`, `skipped_no_recipients`, `skipped_owner_inactive`, `failed` |

Lifecycle: `scheduled → claimed (next_run_at advanced) → sent | skipped | failed → scheduled`. Deleting the dashboard, or the workspace feature being off, stops claims.

## DashboardDigestRecipient — `dashboard_digest_recipients`

| Field | Type | Notes |
|---|---|---|
| `digest` | FK DashboardDigest, cascade | |
| `member` | FK User, null | Workspace member recipient |
| `email` | char(255), null | Outside address, lower-cased; exactly one of `member`/`email` is set |
| `status` | char: `active`, `unsubscribed` | |
| `unsubscribe_token_hash` | char(64), unique | SHA-256 of a 256-bit random token; the raw token exists only in emails |
| `unsubscribed_at` | datetime, null | |

Unique `(digest, member)` and `(digest, email)`. At most 20 `active` outside addresses per digest. State transitions:
- `active → unsubscribed` by the token holder (no sign-in).
- `unsubscribed → active` only for member rows and only by a request from that member.
- Editors can remove `active` rows; removing or re-adding an `unsubscribed` outside address leaves it `unsubscribed`.
- Member rows whose person is not an active workspace member are skipped at send time.

## DashboardDigestSend — `dashboard_digest_sends`

| Field | Type | Notes |
|---|---|---|
| `digest` | FK DashboardDigest, cascade | |
| `trigger` | char: `scheduled`, `manual` | |
| `triggered_by` | FK User, null | Manual only |
| `scheduled_for` | datetime, null | Unique with `digest` for scheduled sends (idempotency) |
| `recipient_count` | int | |
| `status` | char | As `last_status` |
| `omitted_project_count` | int | Owner projects left out because of the saver's access |
| `attachments_omitted` | bool | Size limit applied |

## Public link — existing `deploy_boards`

One row per dashboard: `entity_name="dashboard"`, `entity_identifier=<dashboard id>`, `workspace=<dashboard workspace>`, `project=None`. `"dashboard"` is added to `DeployBoard.TYPE_CHOICES`.

| Action | Effect |
|---|---|
| Public access on | Create the row, or set `is_disabled=False` **and assign a new `anchor`** |
| Public access off | `is_disabled=True` |
| Rotate link | Assign a new `anchor` |
| Dashboard deleted | `is_disabled=True` and soft-delete |

The existing unique constraint on `(entity_name, entity_identifier)` for live rows enforces "one per dashboard". Existing public project endpoints are changed to match `entity_name="project"` only.

## Embed code (not a table)

Signed token; fields `d` (dashboard id), `a` (anchor at issue), `w` (widget ids), `th` (theme `light`/`dark`), issue time. Valid when the signature verifies, age ≤ 365 days, `a` equals the dashboard's current enabled anchor and the public state check passes.

## Public state (not a table)

Redis entry `dash:pub:{anchor}` → `{available, dashboard_id, workspace_id}`; TTL ≤ 30 s; deleted on public toggle, rotation, dashboard delete, ownership transfer, workspace/instance setting changes and owner membership changes.

## WorkspaceDashboardSettings — `workspace_dashboard_settings`

| Field | Type | Notes |
|---|---|---|
| `workspace` | one-to-one Workspace, cascade | |
| `is_enabled` | bool | Rollout switch; instance administrators only; default from `DASHBOARDS_ENABLED_BY_DEFAULT` when no row exists |
| `allow_public` | bool, default true | Workspace admins |
| `digest_sender_name` | char(100), blank | No control characters |
| `internal_sources` | JSON list | Each entry `{type: "cidr"|"host", value}`; max 50 |

Validation of `internal_sources` (FR-026): accepted only while the instance switch is on; CIDR entries must be valid networks that do not overlap loopback, link-local, metadata, unspecified, multicast, or the machine's/infrastructure's own addresses; host entries must be plain host names (no scheme, port, path or wildcard) and are re-checked against the same never-allowed set on every fetch. Changes are recorded in the activity feed.

## Instance settings — existing `instance_configurations`

| Key | Default | Meaning |
|---|---|---|
| `DASHBOARDS_ENABLED_BY_DEFAULT` | `"0"` | Feature state for workspaces without a settings row |
| `DASHBOARDS_PUBLIC_ENABLED` | `"1"` | Public pages and embeds |
| `DASHBOARDS_EXTERNAL_WIDGETS_ENABLED` | `"1"` | External metric widgets |
| `DASHBOARDS_INTERNAL_SOURCES_ENABLED` | `"0"` | Workspace internal-source lists take effect |

Category `DASHBOARDS`, not encrypted, registered in `plane/utils/instance_config_variables/core.py`.

## WorkspaceActivity — `workspace_activities`

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace, cascade | |
| `actor` | FK User, null | |
| `verb` | char | `dashboard.created`, `dashboard.deleted`, `dashboard.ownership_transferred`, `dashboard.sharing_changed`, `dashboard.members_changed`, `dashboard.public_enabled`, `dashboard.public_disabled`, `dashboard.link_rotated`, `dashboard.embed_issued`, `dashboard.digest_created`, `dashboard.digest_updated`, `dashboard.digest_deleted`, `dashboard.internal_sources_changed` |
| `entity_type`, `entity_id`, `entity_name` | char, uuid, char | Name kept so deleted dashboards remain readable |
| `details` | JSON | Non-secret before/after values only |

Indexed `(workspace, -created_at)`. Append-only; readable by workspace admins.

## DashboardDailyMetric — `dashboard_daily_metrics`

| Field | Type | Notes |
|---|---|---|
| `date` | date | |
| `workspace` | FK Workspace, null | Null = instance total |
| `metric` | char | e.g. `viewers`, `embeds_loaded`, `cache_hit`, `cache_miss`, `calc_ms_p95`, `warm_seconds`, `fetch_ok`, `fetch_failed`, `fetch_ms_p95` |
| `value` | float | |

Unique `(date, workspace, metric)`. Numbers and ids only.
