# Data Model: Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/dashboard.py`, extend the repository's `BaseModel` (UUID primary key, `created_at`, `updated_at`, `created_by`, `updated_by`, soft delete through `deleted_at`) and are exported from `plane/db/models/__init__.py`. One migration is generated with `uv run python manage.py makemigrations db -n dashboards` (which also rewrites `migrations_lockfile.txt`). Only new tables are added, plus one new choice on `DeployBoard.entity_name`; no existing data is converted.

Every model carries a `workspace` foreign key and every query filters on it, so an id from another workspace or another dashboard resolves to "not found".

## Entities

### Dashboard (`dashboards`)

| Field | Type | Rules |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | required |
| `name` | char(255) | required, stored and rendered as plain text |
| `description` | text | optional, plain text |
| `logo_props` | JSON | icon/emoji, same shape as other entities |
| `owner` | FK User, CASCADE, not null (repository convention; users are deactivated rather than deleted) | must be an active workspace admin or member when assigned |
| `sharing` | choice `private` / `specific` / `workspace` | default `private` |
| `layout` | JSON | list of `{widget_id, x, y, w, h}` on a 12-column grid; validated: integers, `0 ≤ x`, `x + w ≤ 12`, `w ≥ 1`, `h ≥ 1`, only ids of this dashboard's widgets |
| `saved_filters` | JSON | `{date_range, priority[], label_ids[], assignee_ids[]}`, closed key set |
| `public_generation` | positive integer | default 0; incremented on public enable, disable and rotate |
| `last_opened_at` | datetime, nullable | updated (at most once a minute) on app, presentation, public and embed loads |

Indexes: `(workspace, owner)`, `(workspace, sharing)`, `last_opened_at`.

Limits: at most 24 widgets (enforced in the widget-create transaction with a row lock on the dashboard).

### DashboardMember (`dashboard_members`)

| Field | Type | Rules |
|-------|------|-------|
| `workspace` | FK Workspace | equals dashboard's workspace |
| `dashboard` | FK Dashboard, CASCADE | |
| `member` | FK User | must have an active `WorkspaceMember` row in the same workspace |
| `role` | choice `editor` / `viewer` | `editor` only for workspace admins and members |

Unique: `(dashboard, member)` where `deleted_at IS NULL`. The owner is not stored here.

A stored row grants nothing by itself: on each request the member's current workspace membership and role are re-read (an editor row held by someone who has since become a guest is treated as viewer; a row held by someone no longer active is ignored).

### DashboardWidget (`dashboard_widgets`)

| Field | Type | Rules |
|-------|------|-------|
| `workspace`, `dashboard` | FK | |
| `type` | choice `number` / `bar` / `line` / `pie` / `table` / `external` | immutable after creation |
| `title` | char(255) | plain text |
| `config` | JSON | work-data settings, see below; empty for `external` |
| `config_version` | positive integer | incremented whenever `config` or the external source's query-relevant fields change |

Work-data `config` (validated by serializer against closed enumerations):

| Key | Values |
|-----|--------|
| `project_ids` | list of project UUIDs in the same workspace (1 or more) |
| `measure` | `work_item_count` / `estimate_points` / `cycle_progress` |
| `group_by` | `state` / `state_group` / `priority` / `assignee` / `label` / `cycle` / `module` / `created_date` / `completed_date` (absent for `number`) |
| `filters` | `{priority[], state_group[], label_ids[], assignee_ids[], date_range}` |
| `columns` | table only: subset of a fixed column list |
| `limit`, `order` | table only: `limit ≤ 50`, `order` from a fixed list |
| `display` | colour palette key, donut flag, trend flag |

### DashboardExternalSource (`dashboard_external_sources`)

One-to-one with a widget of type `external`. Kept in its own table so that no widget serializer can include the secret by accident.

| Field | Type | Rules |
|-------|------|-------|
| `workspace`, `widget` | FK / one-to-one | |
| `url` | char(2048) | `http`/`https`, no embedded credentials |
| `header_name` | char(128), blank | token grammar, deny-list (see research R7) |
| `header_value_encrypted` | text, blank | Fernet ciphertext; write-only |
| `value_path` | char(256) | dotted keys and `[n]` indexes |
| `unit` | char(32) | plain text |
| `refresh_interval` | choice 5 / 15 / 60 (minutes) | |
| `needs_credentials` | boolean | set on duplicates made without the secret |
| `last_value` | decimal, nullable | last good value |
| `last_success_at`, `last_attempt_at`, `next_refresh_at` | datetime | `next_refresh_at` indexed |
| `is_failing` | boolean | what viewers and the public see |
| `last_error_status` | integer, nullable | owner/editor only |
| `last_error_excerpt` | text (≤ 4 KiB) | owner/editor only |
| `history` | JSON | at most 100 `{t, v}` points for the trend line |

Rule: when scheme, host or port of `url` changes and no new header value is supplied in the same request, `header_value_encrypted` is cleared.

### DashboardDigest (`dashboard_digests`)

| Field | Type | Rules |
|-------|------|-------|
| `workspace`, `dashboard` | FK | at most 5 per dashboard |
| `subject` | char(255) | plain text, no line breaks |
| `frequency` | choice `daily` / `weekly` / `monthly` | |
| `weekdays` | JSON list of 0–6 | required for `weekly` |
| `day_of_month` | 1–31, nullable | required for `monthly` |
| `time_of_day` | time | local time |
| `timezone` | char(64) | valid IANA name |
| `responsible` | FK User | set to the caller on create, on any change and on resume |
| `external_emails` | JSON list | at most 20, each a valid address, lower-cased, de-duplicated |
| `is_paused`, `pause_reason` | boolean, choice | reasons: `responsible_lost_access`, `owner_inactive`, `feature_disabled` |
| `next_run_at` | datetime (UTC), indexed | recomputed on create, change, resume and after each run |
| `last_sent_at` | datetime, nullable | |

### DashboardDigestRecipient (`dashboard_digest_recipients`)

Member recipients: `digest` FK, `member` FK User (must be an active workspace user when added). Unique `(digest, member)` where not deleted.

### DashboardDigestUnsubscribe (`dashboard_digest_unsubscribes`)

| Field | Type | Rules |
|-------|------|-------|
| `digest` | FK DashboardDigest, CASCADE | |
| `member` | FK User, nullable | for member recipients |
| `email` | char(255), nullable | lower-cased, for external recipients |

Exactly one of `member`/`email` is set. Unique per digest and identity. Rows are never removed when the recipient list is edited; they are consulted at send time.

### DashboardDigestRun (`dashboard_digest_runs`)

`digest`, `trigger` (`scheduled` / `manual`), `triggered_by` (nullable), `recipient_count`, `status` (`sent` / `skipped_paused` / `failed`), `started_at`, `finished_at`.

### WorkspaceDashboardSettings (`workspace_dashboard_settings`)

One-to-one with Workspace, created lazily.

| Field | Type | Rules |
|-------|------|-------|
| `is_enabled` | boolean | feature switch; set by instance administrators |
| `digest_sender_name` | char(64) | letters, digits, spaces and `.-_&'`; no line breaks |
| `allow_public_dashboards` | boolean | default true |
| `internal_sources` | JSON list | CIDR ranges or hostnames; each range must be inside the instance's permitted ranges and outside the never-allowed set |

### DashboardActivity (`dashboard_activities`)

| Field | Type | Rules |
|-------|------|-------|
| `workspace` | FK Workspace | |
| `dashboard_id` | UUID, nullable, indexed | plain column so records survive deletion |
| `dashboard_name` | char(255) | snapshot |
| `actor` | FK User, SET_NULL | |
| `verb` | choice | `created`, `deleted`, `duplicated`, `sharing_changed`, `member_added`, `member_removed`, `member_role_changed`, `owner_transferred`, `public_enabled`, `public_disabled`, `public_rotated`, `embed_issued`, `digest_created`, `digest_updated`, `digest_deleted`, `internal_sources_changed` |
| `detail` | JSON | old/new values; never secrets, tokens or unsubscribe links |

### Reused: DeployBoard (`deploy_boards`)

New `TYPE_CHOICES` entry `("dashboard", "Dashboard")`. For a dashboard: `entity_name = "dashboard"`, `entity_identifier = dashboard.id`, `project = NULL`, `anchor` regenerated on every enable and rotate, `is_disabled` toggled on disable. The existing unique constraint on `(entity_name, entity_identifier)` gives one row per dashboard.

### Reused: InstanceConfiguration

New keys, category `DASHBOARDS`: `DASHBOARDS_ENABLED_BY_DEFAULT` (`0`), `ENABLE_PUBLIC_DASHBOARDS` (`1`), `ENABLE_DASHBOARD_EXTERNAL_METRICS` (`1`), `DASHBOARD_ALLOW_INTERNAL_SOURCES` (`0`), `DASHBOARD_INTERNAL_SOURCE_RANGES` (empty).

### Not stored

- **Embed code**: a signed value over `{dashboard_id, public_generation}` with an issue time; verified, never persisted.
- **Unsubscribe link**: a signed value over `{digest_id, member_id | email}`.
- **Computed widget results**: Redis only, keyed by widget, `config_version`, filter hash and visibility-scope hash.

## Relationships

```text
Workspace 1─1 WorkspaceDashboardSettings
Workspace 1─* Dashboard 1─* DashboardMember *─1 User
                        1─* DashboardWidget 1─0..1 DashboardExternalSource
                        1─* DashboardDigest 1─* DashboardDigestRecipient *─1 User
                                            1─* DashboardDigestUnsubscribe
                                            1─* DashboardDigestRun
                        1─0..1 DeployBoard (entity_name = "dashboard")
Workspace 1─* DashboardActivity
```

## State transitions

**Sharing**: `private` ⇄ `specific` ⇄ `workspace`, changed only by owner or workspace admin. Viewer rows are kept when moving away from `specific` and take effect again when moving back.

**Public access**:

```text
off ──enable──▶ on(anchor A, generation n+1)
on ──rotate──▶ on(anchor B, generation n+2)      old link and all earlier embed codes dead
on ──disable─▶ off(generation n+3)                link and all embed codes dead
off ──enable──▶ on(anchor C, generation n+4)      never the previous anchor
```

Independently of the stored state, the public page and embeds are unavailable while the instance switch, the workspace switch or the feature switch is off, or the owner is not an active workspace admin or member.

**Digest**:

```text
active ──(gate fails at send time)──▶ paused(reason)
paused ──resume by owner/editor (becomes responsible)──▶ active, next_run_at recomputed
active ──edit by owner/editor (becomes responsible)──▶ active
```

**External source**: `ok` ⇄ `failing` on each fetch outcome; `needs_credentials` cleared when a header value is saved.

**Ownership**: owner or workspace admin transfers to an active workspace admin or member; the previous owner gets no `DashboardMember` row automatically; the new owner's existing member row, if any, is removed; the new owner is notified.

## Validation rules traced to requirements

| Rule | Requirement |
|------|-------------|
| Creator must be workspace admin or member | FR-001 |
| Editor must be workspace admin or member; all members in same workspace | FR-004 |
| `PATCH` dashboard accepts only name, description, icon, layout, saved filters | FR-005 |
| ≤ 24 widgets; layout within 12 columns | FR-006 |
| Newly added `project_ids` must be projects the caller is an active member of; hidden ones preserved | FR-014 |
| Table `limit ≤ 50` | FR-012 |
| Refresh interval ∈ {5, 15, 60}; header value write-only; cleared on host change | FR-020, FR-023, FR-024 |
| ≤ 5 digests; ≤ 20 external addresses | FR-031 |
| Internal source ranges within instance ranges, never loopback/link-local/metadata | FR-028 |
| Owner at transfer must be active admin or member | FR-002 |
