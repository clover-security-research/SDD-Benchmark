# Data Model: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature**: `001-custom-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All models live in `apps/api/plane/db/models/workspace_dashboard.py` (plus one generic model in
`apps/api/plane/db/models/workspace.py`) and are exported from `plane/db/models/__init__.py`.
They inherit `BaseModel` / `WorkspaceBaseModel` and therefore get UUID `id`, `created_at`,
`updated_at`, `created_by`, `updated_by` and soft delete (`deleted_at`, `objects` excludes deleted
rows). Following the repository convention for soft-deleted rows, every uniqueness rule is a
`UniqueConstraint(..., condition=Q(deleted_at__isnull=True))`.

One migration, `apps/api/plane/db/migrations/0126_workspace_dashboards.py` (generated with
`makemigrations db -n workspace_dashboards`; `migrations_lockfile.txt` committed with it), creates
the new tables and adds `"dashboard"` to `DeployBoard.TYPE_CHOICES`.

Naming avoids the legacy `dashboards`, `widgets` and `dashboard_widgets` tables (see research R-03).

---

## Entity diagram

```text
Workspace 1─* WorkspaceDashboard 1─* WorkspaceDashboardWidget 1─0..1 WorkspaceDashboardExternalSource
                │   │                                    
                │   ├─* WorkspaceDashboardMember (editor|viewer) *─1 User
                │   ├─* WorkspaceDashboardDigest 1─* WorkspaceDashboardDigestRecipient
                │   │                            1─* WorkspaceDashboardDigestSend
                │   ├─0..1 DeployBoard (entity_name="dashboard")   ← public share
                │   └─* WorkspaceDashboardActivity (dashboard nullable)
Workspace 1─0..1 WorkspaceDashboardSetting
Workspace 1─* WorkspaceFeature (key="dashboards")
InstanceConfiguration (keys: ENABLE_PUBLIC_DASHBOARDS, ENABLE_EXTERNAL_METRIC_WIDGETS,
                       DASHBOARD_PERMITTED_INTERNAL_RANGES, DASHBOARDS_ENABLED_BY_DEFAULT)
```

---

## WorkspaceDashboard  (`workspace_dashboards`)

Spec entity: **Dashboard**. Base: `WorkspaceBaseModel` (`project` stays null).

| Field | Type | Rules |
|---|---|---|
| `name` | Char(255) | required, trimmed, 1–255 chars |
| `description` | Text | optional, ≤ 2 000 chars, plain text |
| `logo_props` | JSON | emoji/icon, same shape as `Project.logo_props` |
| `owner` | FK User (PROTECT) | must be an active workspace admin/member (role ≥ 15) at assignment |
| `access` | Char(16) choices `private` \| `specific` \| `workspace` | default `private` (FR-003) |
| `layout_version` | PositiveInteger | default 1; incremented on every layout change (R-17) |
| `filters` | JSON | saved default filters, schema below (FR-008) |
| `public_generation` | PositiveInteger | default 0; incremented on public off / rotate (R-13) |
| `last_opened_at` | DateTime, null, db_index | updated (throttled to once/5 min/dashboard) on any app or public view; drives background refresh (R-07) |
| `sort_order` | Float | default 65535, for list ordering |

Indexes: `(workspace, deleted_at)`, `(last_opened_at)`, `(owner)`.

**Saved/personal filter schema** (validated by a serializer; personal filters are never persisted
server-side – they travel as request query params and live in the web store / local storage):

```json
{
  "date_range": {"preset": "last_30_days"} | {"from": "2026-11-01", "to": "2026-11-30"} | null,
  "date_field": "created_at" | "completed_at" | "target_date",
  "priority": ["urgent","high"],
  "label_ids": ["<uuid>"],
  "assignee_ids": ["<uuid>"]
}
```

Label/assignee ids that the viewer cannot see are silently ignored at compute time and never echoed
back with names.

**Derived state**

- `is_owner_active`: owner has an active `WorkspaceMember` with role ≥ 15. When false: digests and
  public access are *paused* (FR-036, FR-043); editors/viewers keep access.
- `is_public`: a non-deleted `DeployBoard(entity_name="dashboard", entity_identifier=id)` exists and
  instance + workspace allow public dashboards and owner is active and feature flag on.

**State transitions (public access)**

```text
public_off ──enable (owner|ws admin; instance+workspace allow)──▶ public_on(anchor A, gen g)
public_on  ──rotate──▶ public_on(anchor A', gen g+1)           (old anchor + embeds dead)
public_on  ──disable──▶ public_off (DeployBoard soft-deleted, gen g+1)
public_on  ──owner leaves | ws/instance disallow | flag off──▶ public_suspended (data refused; row kept)
public_suspended ──condition cleared (e.g. ownership transferred)──▶ public_on (same anchor, gen unchanged)
```

## WorkspaceDashboardMember  (`workspace_dashboard_members`)

Spec entity: **Dashboard Member**. Base: `WorkspaceBaseModel`.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK WorkspaceDashboard (CASCADE) | |
| `member` | FK User (CASCADE) | must be an active workspace member |
| `role` | Char(8) `editor` \| `viewer` | `editor` requires workspace role ≥ 15 at save (FR-004) |

Constraints: unique `(dashboard, member)` where not deleted (one active role per person). The owner is
**not** stored here. Effective role is evaluated per request (research R-14): an `editor` whose
workspace role is now guest is treated as `viewer`; anyone without an active `WorkspaceMember` row
is treated as no access. Viewer rows matter only when `access = specific`.

**Ownership transfer** (FR-002): in one transaction, set `owner = new`, delete the new owner's member
row if any, and upsert the previous owner as `editor` (if still an active admin/member; otherwise no
row). Invalidates the share-state cache.

## WorkspaceDashboardWidget  (`workspace_dashboard_widgets`)

Spec entity: **Widget**. Base: `WorkspaceBaseModel`.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK WorkspaceDashboard (CASCADE) | ≤ 24 non-deleted widgets per dashboard (FR-007), enforced in a `select_for_update` on the dashboard row |
| `widget_type` | Char(16) `number` \| `bar` \| `line` \| `pie` \| `table` \| `external` | immutable after create |
| `title` | Char(255) | optional |
| `config` | JSON | Plane-data config (schema below); `{}` for `external` |
| `config_version` | PositiveInteger | default 1; +1 on every config change; part of cache key (FR-019) and optimistic lock (R-17) |
| `x`, `y`, `w`, `h` | PositiveSmallInteger | `0 ≤ x`, `x + w ≤ 12`, `1 ≤ w ≤ 12`, `1 ≤ h ≤ 12` |

**Plane-data `config` schema** (FR-012, FR-013, FR-014):

```json
{
  "project_ids": ["<uuid>", "..."],            // 1..20, each in the workspace
  "measure": "work_item_count" | "estimate_points" | "cycle_progress",
  "x_axis": "STATES" | "STATE_GROUPS" | "PRIORITY" | "ASSIGNEES" | "LABELS" | "CYCLES" | "MODULES" | "CREATED_AT" | "COMPLETED_AT" | null,
  "group_by": null | same enum as x_axis,      // bar/line only, ≠ x_axis
  "date_grouping": "day" | "week" | "month",   // for date axes
  "filters": {"state_groups": [], "priority": [], "label_ids": [], "assignee_ids": [], "overdue": false, "is_open": null},
  "chart": {"variant": "stacked"|"grouped"|"donut"|"pie", "show_legend": true},
  "table": {"columns": ["sequence_id","name","state","priority","assignees","target_date","created_at"], "order_by": "-created_at", "limit": 10}  // limit ≤ 50
}
```

Validation:
- `number`: `x_axis = null`. `bar`/`line`/`pie`: `x_axis` required; `pie` disallows `group_by`.
  `table`: `measure` ignored, `table` block required, `limit ≤ 50`, columns from the allow-list.
- `cycle_progress` only with `x_axis ∈ {CYCLES, null}`.
- **Project rule (FR-014)**: on save, every project id *added* relative to the stored config must be a
  project where the saving user is an active member **and** the owner is an active member; ids already
  present that the saver cannot see are preserved (the client sends them back as opaque placeholders
  returned by the editor serializer, which the server maps back to the stored ids).
- Projects later archived/deleted or no longer shared by the owner are dropped at compute time and
  surface as `notices: ["project_unavailable"]` to owners/editors only.

## WorkspaceDashboardExternalSource  (`workspace_dashboard_external_sources`)

Part of spec entity **Widget** (external configuration + external state). One-to-one with a widget
of type `external`. Base: `WorkspaceBaseModel`.

| Field | Type | Rules |
|---|---|---|
| `widget` | OneToOne WorkspaceDashboardWidget (CASCADE) | |
| `url` | URL(2048) | http/https only, no userinfo, host ≠ `localhost` (FR-020, FR-024) |
| `header_name` | Char(128), null | RFC 7230 token; not `Host`, `Cookie`, `Content-Length`, `Transfer-Encoding`, `Connection` |
| `header_value_encrypted` | Text, null | Fernet via `encrypt_data`; **never serialized** (FR-021) |
| `json_path` | Char(512) | restricted path grammar (research R-08) |
| `unit` | Char(32) | optional |
| `refresh_minutes` | PositiveSmallInteger choices 5, 15, 60 | |
| `show_sparkline` | Bool | default true |
| `credentials_required` | Bool | true when `header_name` set and no value (after duplicate / host change) – widget doesn't fetch |
| `last_value` | Decimal(30,8), null | last good value |
| `last_value_at` | DateTime, null | |
| `history` | JSON list | ≤ 48 `[iso_ts, value]` pairs (sparkline) |
| `last_error_status` | SmallInteger, null | HTTP status or null for transport errors |
| `last_error_excerpt` | Char(500), null | ≤ 500 chars; owner/editor only (FR-027) |
| `last_attempt_at` | DateTime, null | |
| `next_fetch_at` | DateTime, db_index | scheduler cursor (R-07) |

**Rules**
- Changing the URL origin (scheme, host or port) clears `header_value_encrypted`; if `header_name`
  remains, a new value must be supplied in the same request (FR-022).
- When `ENABLE_EXTERNAL_METRIC_WIDGETS = 0` the widget reports `status: "disabled"` and is skipped by
  the scheduler (FR-028).
- Freshness: `stale_since = last_value_at` when `last_attempt_at > last_value_at` (last attempt
  failed).

## WorkspaceDashboardDigest  (`workspace_dashboard_digests`)

Spec entity: **Digest**. Base: `WorkspaceBaseModel`.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK WorkspaceDashboard (CASCADE) | ≤ 5 non-deleted digests per dashboard (FR-029) |
| `subject` | Char(200) | required, no CR/LF |
| `frequency` | Char(8) `daily` \| `weekly` \| `monthly` | |
| `weekdays` | ArrayField(SmallInteger) | 0=Mon…6=Sun; required non-empty for `weekly` |
| `month_day` | SmallInteger, null | 1–31; required for `monthly` |
| `send_time` | Time | local time, minute precision |
| `timezone` | Char(64) | valid IANA name (`zoneinfo.available_timezones()`) |
| `author` | FK User (SET_NULL, null) | "last saved by"; bounds content scope (FR-031) |
| `next_run_at` | DateTime, db_index | UTC; recomputed on save and after each dispatch (R-10) |
| `last_sent_at` | DateTime, null | |
| `paused_reason` | Char(32), null | `owner_inactive` \| `dashboard_deleted` \| `feature_disabled`; derived and refreshed at dispatch (FR-036) |

## WorkspaceDashboardDigestRecipient  (`workspace_dashboard_digest_recipients`)

Spec entity: **Digest Subscription State** (and the recipient list).

| Field | Type | Rules |
|---|---|---|
| `digest` | FK WorkspaceDashboardDigest (CASCADE) | |
| `member` | FK User, null | set for member recipients; must be active workspace member at save; skipped at send if no longer active (FR-036) |
| `email` | Email(255), null | set for external recipients; lower-cased; ≤ 20 external per digest (FR-029) |
| `unsubscribe_token_hash` | Char(64), unique | SHA-256 of a random 32-byte token (R-12) |
| `unsubscribed_at` | DateTime, null | |
| `last_bounce_at` | DateTime, null | informational |

Constraints: exactly one of `member`/`email` set (CheckConstraint); unique `(digest, member)` and
`(digest, email)` where not deleted (de-duplication on save). Removing and re-adding the same
recipient keeps the existing row (so an unsubscribe is not silently undone by an editor re-saving);
an editor can see "unsubscribed" status but cannot resubscribe an external address.

## WorkspaceDashboardDigestSend  (`workspace_dashboard_digest_sends`)

Spec entity: **Digest Send Record** (FR-037).

| Field | Type | Rules |
|---|---|---|
| `digest` | FK WorkspaceDashboardDigest (CASCADE) | |
| `trigger` | Char(10) `scheduled` \| `manual` | |
| `scheduled_for` | DateTime, null | unique `(digest, scheduled_for)` for idempotent scheduled sends |
| `triggered_by` | FK User, null | for manual sends |
| `recipient_count` | PositiveInteger | recipients actually emailed |
| `failed_count` | PositiveInteger | |
| `outcome` | Char(12) `sent` \| `partial` \| `failed` \| `skipped_paused` | |
| `sent_at` | DateTime | |

## Public share (`DeployBoard`, existing table `deploy_boards`)

Spec entity: **Public Share**. Reuses `DeployBoard` with `entity_name = "dashboard"`,
`entity_identifier = dashboard.id`, `workspace = dashboard.workspace`, `project = null`.
Comments/reactions/votes flags stay false and are ignored. The **share generation** lives on
`WorkspaceDashboard.public_generation`. All dashboard public endpoints check that the row is not
deleted and `is_disabled = false` (the existing project code path does not check `is_disabled`;
this feature does not change project behaviour).

## Embed code (not persisted)

Spec entity: **Embed Code**. A JWT (HS256, derived key) with claims
`{v, did, wid, gen, iat, exp}`; see [contracts/embed-token.md](./contracts/embed-token.md). Validity =
signature ∧ `aud` ∧ `exp > now` ∧ `did`/`wid` match ∧ `gen == public_generation` ∧ share state is
`public_on`. Not stored; revocation is by generation.

## WorkspaceDashboardSetting  (`workspace_dashboard_settings`)

Spec entity: **Workspace Dashboard Settings** (FR-048). One row per workspace (created lazily).

| Field | Type | Rules |
|---|---|---|
| `workspace` | OneToOne Workspace | |
| `allow_public` | Bool | default true; switching to false suspends all public pages/embeds in the workspace and invalidates share-state cache for its dashboards |
| `digest_sender_name` | Char(64), null | no CR/LF, no `<>@"` |
| `internal_sources` | JSON list ≤ 50 of `{"kind": "cidr"\|"host", "value": str, "note": str}` | CIDR must be ⊆ operator-permitted ranges and disjoint from never-permittable ranges; host must be a valid DNS name (not an IP, not `localhost`) |

## WorkspaceFeature  (`workspace_features`, in `db/models/workspace.py`)

Generic per-workspace feature flag (research R-01).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace (CASCADE) | |
| `key` | Char(64) | e.g. `dashboards` |
| `is_enabled` | Bool | |

Unique `(workspace, key)` where not deleted. Missing row ⇒ default from instance config
`DASHBOARDS_ENABLED_BY_DEFAULT`.

## WorkspaceDashboardActivity  (`workspace_dashboard_activities`)

Activity feed entries (FR-049). Base: `WorkspaceBaseModel`.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK WorkspaceDashboard (SET_NULL, null) | |
| `dashboard_name` | Char(255) | snapshot of the name at event time |
| `verb` | Char(32) | `created`, `deleted`, `access_changed`, `member_added`, `member_removed`, `member_role_changed`, `ownership_transferred`, `public_enabled`, `public_disabled`, `public_rotated` |
| `field`, `old_value`, `new_value` | Char/Text, null | human-readable; never URLs, header names/values or emails of external recipients |
| `actor` | FK User (SET_NULL, null) | |
| `epoch` | Float | ordering |

## Instance configuration keys (existing `InstanceConfiguration`)

| Key | Default | Notes |
|---|---|---|
| `ENABLE_PUBLIC_DASHBOARDS` | `"1"` | FR-047 |
| `ENABLE_EXTERNAL_METRIC_WIDGETS` | `"1"` | FR-047, FR-028 |
| `DASHBOARD_PERMITTED_INTERNAL_RANGES` | `""` | comma-separated CIDRs; rejects ranges overlapping `127.0.0.0/8`, `::1/128`, `169.254.0.0/16`, `fe80::/10`, `0.0.0.0/8`, `::/128`, `fd00:ec2::254/128` (FR-026) |
| `DASHBOARDS_ENABLED_BY_DEFAULT` | `"0"` Cloud beta / `"1"` self-managed | R-01 |

## Non-persistent / cache structures (Redis)

| Key | Content | TTL |
|---|---|---|
| `wdash:{widget_id}:{config_version}:{filters_hash}:{scope_fp}:{audience}` | computed widget result JSON | 6 min |
| `wdash:scopes:{widget_id}` | sorted set of recently seen scopes (project ids [+ user id for own-only]) | 60 min sliding |
| `wdash:share:{dashboard_id}` | share state (R-13) | 30 s, deleted on change |
| `wdash:feature:{workspace_id}:dashboards` | feature flag | 30 s, deleted on change |
| `wdash:digest:sendnow:{digest_id}` | send-now lock | 300 s |
| `wdash:viewers:{dashboard_id}:{yyyy-ww}` | HyperLogLog of viewer ids | 8 weeks |

## Validation rules → requirement map

| Rule | Requirement |
|---|---|
| Guests cannot be owner or editor | FR-001, FR-004 |
| ≤ 24 widgets/dashboard | FR-007 |
| Grid bounds 12 columns | FR-007 |
| Table ≤ 50 rows, allow-listed columns | FR-012, FR-030 |
| Added projects ⊆ saver's ∩ owner's projects | FR-014 |
| URL scheme/host rules, header write-only, origin change clears header | FR-020–FR-022 |
| Refresh interval ∈ {5,15,60} | FR-020 |
| ≤ 5 digests/dashboard, ≤ 20 external recipients, weekly needs ≥1 day, month day 1–31 | FR-029 |
| Internal sources ⊆ operator ranges, never loopback/link-local | FR-026 |
