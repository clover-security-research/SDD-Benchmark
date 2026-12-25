# Data Model: Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models live in `apps/api/plane/db/models/dashboard.py` and follow the repository's existing base-model conventions (confirm the exact base class in `plane/db/models/base.py` during foundation; audit fields are expected from it). `deleted_at` is set explicitly only where the spec requires recovery. Table names use the `dashboard_` prefix so they do not collide with the historical `DeprecatedDashboard*` tables (migrations 0090–0093). Every model carries `workspace` (FK) and is filtered by it on every query.

## Entity overview

```text
Workspace ──< WorkspaceFeatureFlag            (key "dashboards")
Workspace ──1 DashboardWorkspaceSettings      (internal sources, sender name, allow public)
Workspace ──< Dashboard ──< DashboardMember   (editor | viewer; owner is Dashboard.owner)
                  │ ──< DashboardWidget ──1 (external metric state inline)
                  │ ──< DashboardSnapshot    (owner-view payload per widget, for public/embed/digest)
                  │ ──< DashboardDigest ──< DashboardDigestRecipient
                  │                    └──< DashboardDigestDelivery
                  │ ──1 DashboardPublicLink  (slug, is_enabled, link_version)
                  └──< DashboardActivity     (workspace activity feed records)
```

## 1. Dashboard

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `workspace` | FK Workspace | |
| `name` | varchar(255) | required |
| `description` | text | optional |
| `icon` | varchar(64) | emoji or icon key (FR-001) |
| `owner` | FK User | exactly one; changes only through ownership transfer (FR-002) |
| `access` | enum: `private`, `specific`, `workspace` | default `private` (FR-003) |
| `default_filters` | JSON | saved dashboard-level filters: `date_range`, `priority[]`, `label_ids[]`, `assignee_ids[]` (FR-006, FR-007) |
| `layout` | JSON | 12-column grid positions are stored on each widget; this field holds grid settings only (`{"columns": 12}`) |
| `last_opened_at` | datetime, nullable | drives the refresh set (research R-8) |
| `deleted_at` | datetime, nullable | recoverable soft delete, proposed 30 days (spec Assumptions) |

**Validation**
- `name` required; `owner` must be a current workspace admin or member (guests cannot own, per spec Assumptions and PRD §4).
- Creation records a `DashboardActivity` row (`dashboard.created`, FR-045).
- Duplicate creates a new row with `owner = requester`, and copies `DashboardWidget` rows (including external settings) only. It does not copy `DashboardDigest`, `DashboardPublicLink`, or `DashboardMember` rows (FR-008).

**State transitions**
- `access`: any value to any value. Only the owner and workspace admins may change `access` or membership; editors may not (FR-044). Each change records `dashboard.sharing_changed`.
- `owner`: transfer by owner or workspace admin to an eligible person (workspace admin or member). The previous owner becomes a `DashboardMember` with role `editor` in the same transaction (FR-002, US2 scenario 6).
- Soft delete: `deleted_at` set; public link disabled; digests stopped; activity `dashboard.deleted` recorded (FR-010).

## 2. DashboardMember

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `dashboard` | FK Dashboard | |
| `member` | FK User | workspace member or guest |
| `role` | enum: `editor`, `viewer` | |

**Constraints**
- Unique (`dashboard`, `member`): a person appears at most once per dashboard (spec Key Entities).
- A guest cannot have `role = editor` (spec Assumptions; PRD §4). Enforced in serializer and in the policy module.
- Access is re-checked on every request; removing a row takes effect on the next request (FR-043).

## 3. DashboardWidget

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `dashboard` | FK Dashboard | |
| `type` | enum: `number`, `bar`, `line`, `pie`, `table`, `external_metric` | FR-011, FR-018 |
| `title` | varchar(255) | |
| `position` | JSON `{x, y, w, h}` | 12-column grid (FR-005) |
| `settings` | JSON | type-specific; see below |
| `version` | integer, default 1 | incremented on every settings change; part of the cache key (FR-017) |
| `last_good_value` | JSON, nullable | external metric only |
| `value_history` | JSON list, max 48 entries | external metric only; short history for trend line |
| `last_error` | JSON, nullable | external metric only: `{status, body_excerpt, reason, at}` (FR-024) |
| `last_fetched_at` | datetime, nullable | external metric only |
| `deleted_at` | datetime, nullable | |

**Constraints**
- At most 24 active widgets per dashboard (FR-005, spec Assumptions). Enforced on create and on duplicate.
- `position` fits the 12-column grid: `0 ≤ x`, `x + w ≤ 12`, `w ≥ 1`, `h ≥ 1`.

**`settings` for Plane-data widgets** (`number`, `bar`, `line`, `pie`, `table`)
- `project_ids[]` (one or more; chosen from projects the dashboard owner belongs to, FR-013)
- `measure`: `work_item_count` | `estimate_points` | `cycle_progress`
- `group_by`: `state` | `state_group` | `priority` | `assignee` | `label` | `cycle` | `module` | `created_date` | `completed_date` (FR-012). Not used by `number`.
- `filters` (widget-level): same shape as `default_filters`
- `table_columns[]` and `table_limit` (Table only; limit ≤ 50; FR-011)

**`settings` for External metric**
- `url`: http(s) only, no localhost (FR-021)
- `header_name` (optional) and `header_value_encrypted` (write-only from viewers; research R-10 #8)
- `json_path` (dot path to the number)
- `unit` (display string)
- `refresh_minutes`: `5` | `15` | `60` (FR-018)
- `show_trend`: boolean

**Rules**
- Editing `settings` or `position` changes `version` only for `settings`; position changes do not invalidate results (keeps the cache useful).
- Viewer-facing serializers never include `header_name`, `header_value_encrypted` or the header value; owner and editor serializers include `header_name` and a masked value (FR-025).
- Header value is retained on duplicate for the new owner's editors (US6 scenario 2).

## 4. DashboardSnapshot

Owner-view computed payload of one widget, used by the public page, embeds and digests (research R-8). Not used for in-app viewing, which uses Redis.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `dashboard` | FK Dashboard | |
| `widget` | FK DashboardWidget | |
| `widget_version` | integer | snapshot is valid only for the matching version |
| `payload` | JSON | `{labels[], values[], total, row_count, rows?}`; `rows` present only for owner/digest CSV path and never in public responses |
| `computed_at` | datetime | |
| `expires_at` | datetime | `computed_at + 10 min` |

**Constraints**: Unique (`widget`, `widget_version`). Old versions are deleted by the refresher.

## 5. DashboardPublicLink

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `dashboard` | OneToOne Dashboard | at most one link per dashboard |
| `slug` | varchar(32), unique | `secrets.token_urlsafe(16)`; changes on rotate (FR-039) |
| `is_enabled` | boolean | off stops page and all embeds immediately (FR-040) |
| `link_version` | integer | incremented on rotate and on disable; embed tokens carry it (FR-041) |
| `enabled_by` | FK User | the owner or workspace admin who turned it on |
| `enabled_at` | datetime | |

**Rules**
- Turning on requires `DashboardWorkspaceSettings.allow_public_dashboards = true` and the instance switch `ENABLE_PUBLIC_DASHBOARDS` (FR-035, FR-046). Otherwise the option is unavailable with an explanation (US5 scenario 8).
- Turning on shows a confirmation that public totals include the owner's projects (spec Assumptions).
- Each change records a `DashboardActivity` row (`dashboard.public_enabled`, `.public_disabled`, `.public_rotated`; FR-045).

**Embed codes** are not stored. An embed code is a signed token (salt `dashboards.embed`) of `{dashboard_id, link_version}`. It is valid only if its age is ≤ 365 days, `is_enabled` is true and its `link_version` matches (FR-041). See contracts/public-and-embed.md.

## 6. DashboardDigest

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `dashboard` | FK Dashboard | at most 5 per dashboard (FR-026) |
| `subject` | varchar(255) | |
| `frequency` | enum: `daily`, `weekly`, `monthly` | FR-026 |
| `weekdays` | JSON list of 0–6 | weekly only |
| `day_of_month` | smallint 1–31 | monthly only; months shorter than the day send on the last day |
| `send_time` | time | local time in `time_zone` |
| `time_zone` | varchar(64) | IANA name; defaults to workspace time zone (spec Assumptions) |
| `next_run_at` | datetime (UTC) | computed from schedule; used by dispatcher |
| `last_sent_at` | datetime, nullable | |
| `created_by` | FK User | |
| `is_paused` | boolean, default false | |

**Constraints**: At most 5 digests per dashboard, checked on create (US4 scenario 6). Add a row-level lock on the dashboard when creating to avoid races.

## 7. DashboardDigestRecipient

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `digest` | FK DashboardDigest | |
| `member` | FK User, nullable | workspace member recipient |
| `email` | varchar(254) | always set (members use their account email) |
| `is_external` | boolean | true when there is no workspace membership |
| `unsubscribed_at` | datetime, nullable | per-recipient unsubscribe (FR-032) |
| `bounced_at` | datetime, nullable | set from SMTP refusal (R-7) |

**Constraints**
- Up to 20 external recipients per digest (FR-027; US4 scenario 5). Counted over rows where `is_external = true`.
- Unique (`digest`, `email`).
- Recipients come from a list of workspace members plus external addresses (FR-027).

## 8. DashboardDigestDelivery

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `digest` | FK DashboardDigest | |
| `trigger` | enum: `scheduled`, `manual` | FR-033 |
| `triggered_by` | FK User, nullable | set for manual |
| `recipient_count` | integer | FR-033 |
| `sent_count` | integer | |
| `failed_count` | integer | bounces and SMTP errors |
| `started_at`, `finished_at` | datetime | |
| `status` | enum: `running`, `sent`, `partial`, `failed` | |

Every digest send is recorded here, including Send now (FR-031, FR-033).

## 9. DashboardActivity

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `workspace` | FK Workspace | the activity feed is workspace-scoped |
| `dashboard` | FK Dashboard, nullable | null after hard delete, kept for audit |
| `actor` | FK User, nullable | |
| `verb` | varchar(64) | e.g. `dashboard.created`, `dashboard.deleted`, `dashboard.sharing_changed`, `dashboard.public_enabled`, `dashboard.public_disabled`, `dashboard.public_rotated` (FR-010, FR-045) |
| `payload` | JSON | small, non-sensitive details; never header values or work-item titles |
| `created_at` | datetime | |

## 10. DashboardWorkspaceSettings

| Field | Type | Notes |
|---|---|---|
| `workspace` | OneToOne Workspace | |
| `internal_sources` | JSON list of strings | hosts and CIDR ranges; validated with `ipaddress.ip_network` and host syntax (FR-022) |
| `digest_sender_name` | varchar(255), nullable | defaults to workspace name (spec Assumptions) |
| `allow_public_dashboards` | boolean, default true | workspace admin switch (FR-035) |

Internal sources are validated on save. A loopback or link-local entry is rejected with a clear error (see research R-5).

## 11. WorkspaceFeatureFlag

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `key` | varchar(64) | `dashboards` for this feature |
| `is_enabled` | boolean | default true (research R-6) |

Unique (`workspace`, `key`).

## Ownership transfer on workspace removal

When the owner is removed from the workspace before transferring (spec Edge Cases and Assumptions), each of their dashboards is moved to the workspace admin who performed the removal. The member-removal path must call a single service function `transfer_dashboards_on_removal(workspace, removed_user, admin)`. The previous owner is removed from `DashboardMember`. Public links and digests keep working. An activity row is recorded.

## Validation summary (from requirements)

| Rule | Where enforced | Ref |
|---|---|---|
| ≤ 24 widgets per dashboard | serializer + create/duplicate service | FR-005 |
| ≤ 5 digests per dashboard | serializer + locked create | FR-026 |
| ≤ 20 external recipients per digest | serializer | FR-027 |
| Table ≤ 50 rows | query + serializer | FR-011 |
| External URL http(s), no localhost, ≤ 1 MB, 10 s | serializer + fetch module | FR-021, FR-023 |
| Guest not an editor | serializer + policy | spec Assumptions |
| One membership per person per dashboard | unique constraint | Key Entities |
| Embed ≤ 365 days | token check | FR-041 |
| No titles on public or embed | serializer allow-list | FR-038 |

## Migration notes

- One migration set in the `db` app: `makemigrations db -n dashboards_init`. The command rewrites `apps/api/migrations_lockfile.txt`, which is committed with the migration and never edited by hand (AGENTS.md).
- No data backfill. Existing Analytics data is unchanged (spec Assumptions).
- Existing `DeprecatedDashboard*` tables are left as they are; the new tables do not reuse their names.
