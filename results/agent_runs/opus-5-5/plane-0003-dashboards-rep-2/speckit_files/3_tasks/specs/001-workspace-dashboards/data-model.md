# Data Model: Workspace Dashboards, Scheduled Digests & Sharing

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/dashboard.py`, are exported from `plane/db/models/__init__.py`, and inherit the repository's base classes:

- `BaseModel` provides `id` (UUID pk), `created_at`, `updated_at`, `created_by`, `updated_by` and `deleted_at` (soft delete).
- `WorkspaceBaseModel` adds `workspace` FK and `project` FK (nullable). Dashboard models leave `project` null.

Soft-deleted rows are excluded by the default manager. Uniqueness constraints are conditional on `deleted_at IS NULL`, following the existing `DeployBoard` pattern. Migrations are generated with `uv run python manage.py makemigrations db -n workspace_dashboards`, and `migrations_lockfile.txt` is committed with them.

---

## Dashboard (`workspace_dashboards`)

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace (CASCADE) | from `WorkspaceBaseModel` |
| name | Char(255) | required; trimmed; 1–255 chars |
| description | Text | optional; ≤ 2,000 chars |
| logo_props | JSON | `{in_use: "emoji"\|"icon", emoji?: {value}, icon?: {name, color}}`, the same shape as project/cycle `logo_props` |
| owner | FK User (PROTECT) | must be an active workspace ADMIN or MEMBER when set (FR-001, FR-002) |
| access | Char(16) | `private` \| `specific` \| `workspace`; default `private` (FR-003) |
| saved_filters | JSON | see [Saved filters](#saved-filters-schema); default `{}` (FR-008) |
| layout_version | PositiveInteger | bumped on every layout or widget add/remove; used for last-write-wins refresh (R-07) |
| last_opened_at | DateTime null | updated at most once per minute per dashboard; selects warm targets (R-05) |
| owner_inactive_notified_at | DateTime null | set when admins are told to transfer ownership; cleared on transfer (R-11) |

**Indexes**: `(workspace, deleted_at)`, `(workspace, owner)`, `(last_opened_at)`.

**Validation**

- A guest cannot be the owner: create and transfer check the `WorkspaceMember.role ≥ MEMBER` of the new owner.
- When ownership moves, the previous owner becomes an `editor` `DashboardMember`, unless the request sets `remove_previous_owner: true`. Any existing `DashboardMember` row for the new owner is deleted (one role per person).

**Derived state** (computed, not stored)

- `owner_active` = owner's `WorkspaceMember.is_active` and `role ≥ MEMBER` and `User.is_active`.
- When `owner_active` is false, all owner-view outputs (digest, public page, embed) are paused.

**Lifecycle**

```text
created(private) ─▶ access changed (private ⇄ specific ⇄ workspace)
      │
      ├─▶ owner becomes inactive ─▶ paused owner-view outputs ─▶ transfer ─▶ active
      │
      └─▶ deleted (soft): share row soft-deleted, digests deactivated, share cache key deleted,
                          unsubscribe endpoints answer "no longer active" (FR-011)
```

### Saved filters schema

```json
{
  "date_range": { "preset": "last_7_days|last_30_days|this_month|last_month|this_quarter|custom|none",
                  "from": "YYYY-MM-DD", "to": "YYYY-MM-DD", "field": "created_at|completed_at|target_date" },
  "priority": ["urgent", "high", "medium", "low", "none"],
  "label_ids": ["uuid"],
  "assignee_ids": ["uuid"]
}
```

- Unknown keys are rejected. `from`/`to` are required only for `custom`.
- Ids are validated against the workspace.
- Viewer overrides use the same schema, are sent as query parameters, and are never stored.

---

## DashboardMember (`workspace_dashboard_members`)

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace | |
| dashboard | FK Dashboard (CASCADE) | |
| member | FK User (CASCADE) | must be an active workspace member |
| role | Char(8) | `editor` \| `viewer` |

**Constraints**

- Unique `(dashboard, member)` where `deleted_at IS NULL`. A person holds at most one role per dashboard.
- `editor` requires workspace role ≥ MEMBER when added (FR-004).
- `viewer` rows matter only when `access = specific`. They are kept, but have no effect, under the other modes.
- The owner cannot also be a member.

**Effective role** is resolved per request by `resolve_dashboard_role` (research R-17), never cached. An editor later downgraded to guest is effectively a viewer.

---

## DashboardWidget (`workspace_dashboard_widgets`)

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace | |
| dashboard | FK Dashboard (CASCADE) | ≤ 24 non-deleted widgets per dashboard, checked under `select_for_update` on the dashboard (FR-007) |
| widget_type | Char(16) | `number` \| `bar` \| `line` \| `pie` \| `table` \| `external` (FR-012, FR-019) |
| title | Char(255) | required |
| config | JSON | type-specific, see below |
| config_version | PositiveInteger | starts at 1; +1 on every `config` change; part of the cache key (FR-016) |
| x, y, w, h | PositiveSmallInteger | `0 ≤ x ≤ 11`, `1 ≤ w ≤ 12`, `x + w ≤ 12`, `y ≥ 0`, `1 ≤ h ≤ 12` |

**Index**: `(dashboard, deleted_at)`.

### Plane-data widget `config` (number, bar, line, pie, table)

```json
{
  "project_ids": ["uuid", "..."],
  "measure": "work_item_count|estimate_points|cycle_progress",
  "group_by": "state|state_group|priority|assignee|label|cycle|module|created_date|completed_date",
  "date_interval": "day|week|month",
  "filters": {
    "state_groups": ["backlog|unstarted|started|completed|cancelled"],
    "state_ids": ["uuid"], "priority": ["..."], "label_ids": ["uuid"],
    "assignee_ids": ["uuid"], "cycle_ids": ["uuid"], "module_ids": ["uuid"],
    "is_overdue": true
  },
  "display": { "donut": false, "stacked": false, "show_legend": true, "show_values": false },
  "table": { "columns": ["id","title","state","assignees","priority","target_date","created_at"],
             "order_by": "created_at|-created_at|target_date|-target_date|priority",
             "limit": 10 }
}
```

**Validation** (`plane/app/serializers/dashboard.py`)

- `project_ids`: 1–50 projects. Every id belongs to the workspace.
  - On save, each id that was **not already in the stored config** must be in `eligible_projects(owner, requester)` (FR-014). Otherwise the save fails with 400 `project_not_allowed`.
  - Stored ids the requester cannot see are preserved on save. The requester's payload never contains them; the server re-adds them on save.
- `measure`:
  - `cycle_progress` forces `group_by = cycle`.
  - `number` ignores `group_by`.
  - `table` ignores `measure` and `group_by`, and requires `table`.
- `date_interval` is required only when `group_by` is `created_date` or `completed_date`.
- `table.limit` is 1–50. `table.columns` and `order_by` come from fixed allow-lists.
- `filters` ids are validated against the workspace. Unknown keys are rejected.
- A project that is deleted or archived is ignored at query time. A widget with no remaining projects returns `{"empty": true, "reason": "no_projects"}`.

### External metric widget `config` (`widget_type = external`)

```json
{ "unit": "ms", "refresh_minutes": 5, "show_sparkline": true, "decimals": 2 }
```

- `refresh_minutes` ∈ {5, 15, 60}.
- `unit` ≤ 16 chars.
- Source settings are stored in `DashboardExternalSource`, not in `config`.

---

## DashboardExternalSource (`workspace_dashboard_external_sources`)

This is a one-to-one with an `external` widget. It is kept separate so that general widget serializers never touch secrets.

| Field | Type | Rules |
|---|---|---|
| widget | OneToOne DashboardWidget (CASCADE) | |
| url | URL(2048) | http/https only; validated on save against destination rules (FR-022) |
| header_name | Char(128) null | RFC 7230 token. `Host`, `Content-Length`, `Transfer-Encoding` and `Connection` are refused |
| header_value_encrypted | Text null | `encrypt_data(value)`. Write-only and **never serialized** (FR-020) |
| json_path | Char(512) | parsed by `json_path.compile` on save |
| status | Char(24) | `never_fetched` \| `ok` \| `stale` \| `credentials_needed` \| `disabled` |
| last_value | Decimal(20,6) null | last good value |
| history | JSON | `[[iso_ts, value], …]`, max 30 entries (sparkline) |
| last_success_at | DateTime null | |
| last_attempt_at | DateTime null | |
| last_error | JSON null | `{code, http_status?, excerpt? (≤4096 chars), message}`. Owners and editors only (FR-025) |
| next_fetch_at | DateTime | `now` on create or config change; `last_attempt_at + refresh_minutes` after each attempt |

**Index**: `(next_fetch_at)`.

### Fetch state transitions

```text
never_fetched ──success──▶ ok ──failure──▶ stale ──success──▶ ok
      │                                       ▲
      └──────────────failure──────────────────┘   (no last_value: shows error placeholder)
credentials_needed ──owner/editor sets header_value──▶ never_fetched
any ──instance disables external metrics──▶ disabled (displayed) ──re-enabled──▶ previous status
```

`disabled` is computed at read time from the instance setting; the stored status is unchanged.

---

## DashboardDigest (`workspace_dashboard_digests`)

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace | |
| dashboard | FK Dashboard (CASCADE) | ≤ 5 non-deleted per dashboard (FR-027) |
| subject | Char(255) | required; no CR/LF (header injection) |
| frequency | Char(8) | `daily` \| `weekly` \| `monthly` |
| weekdays | JSON | list of 0–6 (Mon=0). Required and non-empty for `weekly`; empty otherwise |
| month_day | SmallInteger null | 1–28 or −1 (last day). Required for `monthly` |
| send_time | Time | minute precision |
| timezone | Char(64) | a valid IANA name (`zoneinfo.available_timezones()`) |
| is_active | Boolean | default true. Set false when the dashboard is deleted |
| next_run_at | DateTime null | UTC. Recomputed on every schedule change and after each claim (R-11) |
| last_sent_at | DateTime null | |
| last_manual_send_at | DateTime null | Send-now limit: 1 per 5 min (FR-032) |

**Index**: `(is_active, next_run_at)`.

**Permissions**

- Schedule, subject and delete: owner or editor.
- Recipients and Send now: owner or workspace admin (FR-028, FR-032).

---

## DashboardDigestRecipient (`workspace_dashboard_digest_recipients`)

| Field | Type | Rules |
|---|---|---|
| digest | FK DashboardDigest (CASCADE) | |
| kind | Char(8) | `member` \| `external` |
| member | FK User null | required for `member`; must be an active workspace member when added |
| email | Email(255) null | required for `external`; lower-cased; validated with Django `EmailValidator` |
| unsubscribe_token_hash | Char(64) | `sha256(token)` hex; unique; the token is never stored (R-13) |
| unsubscribed_at | DateTime null | set by the public unsubscribe endpoint |
| last_delivery_status | Char(16) | `pending` \| `sent` \| `failed` \| `skipped` |
| last_error | Char(512) null | SMTP error summary, shown to owner/admin |
| last_attempt_at | DateTime null | |

**Constraints**

- Unique `(digest, member)` and `(digest, email)` where `deleted_at IS NULL`.
- ≤ 20 `external` rows per digest (FR-028).

**Send-time rules**

- Skip a member whose workspace membership is inactive (status `skipped`).
- Skip a recipient whose `unsubscribed_at` is set.
- An external email that matches an active workspace member's email is still treated as `external` (no CSV).

**Lifecycle**: `subscribed ─unsubscribe─▶ unsubscribed`. Re-adding the recipient creates a new row with a new token.

---

## DashboardDigestSend (`workspace_dashboard_digest_sends`)

This is the send log (FR-042).

| Field | Type | Rules |
|---|---|---|
| digest | FK DashboardDigest (CASCADE) | |
| trigger | Char(12) | `scheduled` \| `manual` \| `preview` |
| triggered_by | FK User null | null for `scheduled` |
| recipient_count | PositiveInteger | emails actually handed to SMTP |
| status | Char(24) | `queued` \| `sent` \| `partial` \| `failed` \| `skipped_owner_inactive` \| `skipped_disabled` |
| scheduled_for | DateTime null | the `next_run_at` that was claimed |

---

## Public share: `DeployBoard` (existing table `deploy_boards`)

Reused as-is, plus one new choice.

| Field | Use for dashboards |
|---|---|
| entity_name | `"dashboard"`, a new `TYPE_CHOICES` entry (choices-only migration) |
| entity_identifier | `dashboard.id` |
| anchor | public link id. Rotation assigns a new `uuid4().hex`. The embed generation is `sha256(anchor)[:16]` |
| is_disabled | unused (always false) |
| deleted_at | set when public access is turned off |

The existing unique constraint on `(entity_name, entity_identifier)` where `deleted_at IS NULL` guarantees one live share per dashboard.

**States**

```text
off ─enable (owner/admin; instance+workspace allow)─▶ on(anchor A)
on(A) ─rotate─▶ on(anchor B)    (links/embeds for A stop working)
on(*) ─disable/delete dashboard─▶ off   (row soft-deleted)
```

Every transition deletes the cache key `wsdash:share:{dashboard_id}` (R-14).

---

## Embed code (not stored)

The embed code is a JWT, HS256, signed with a purpose-derived key (R-14).

| Claim | Meaning |
|---|---|
| `v` | token version, `1` |
| `did` | dashboard id |
| `wid` | workspace id |
| `gen` | `sha256(anchor)[:16]` at issue time. A mismatch means the link was rotated or disabled |
| `th` | `light` \| `dark` |
| `iat` | issued-at time |
| `exp` | `iat + 365 days` (FR-039) |

---

## WorkspaceDashboardSetting (`workspace_dashboard_settings`)

There is one row per workspace, created lazily.

| Field | Type | Rules |
|---|---|---|
| workspace | OneToOne Workspace (CASCADE) | |
| is_enabled | Boolean | the feature flag (FR-041). Default from instance `ENABLE_DASHBOARDS_BY_DEFAULT`. Instance admins only |
| allow_public_dashboards | Boolean | default true. Workspace admins |
| internal_sources | JSON | `[{kind: "cidr"\|"host", value}]`, ≤ 50 entries. Editable only when instance `ALLOW_INTERNAL_DASHBOARD_SOURCES = 1`. CIDRs must not overlap the hard-blocked networks and must be no wider than /8 (IPv4) or /32 (IPv6) (R-10) |
| digest_sender_name | Char(100) null | display name only. CR/LF and `<>` are stripped |

## Instance configuration keys

These are added to `plane/utils/instance_config_variables/core.py`.

| Key | Default | Purpose |
|---|---|---|
| `ENABLE_DASHBOARDS_BY_DEFAULT` | `"1"` | default for new `WorkspaceDashboardSetting.is_enabled` |
| `ENABLE_PUBLIC_DASHBOARDS` | `"1"` | when off, public pages and embeds are unavailable and enabling is refused |
| `ENABLE_EXTERNAL_METRIC_WIDGETS` | `"1"` | when off, external widgets show "disabled by administrator", cannot be added, and are not fetched |
| `ALLOW_INTERNAL_DASHBOARD_SOURCES` | `"0"` | gates the workspace `internal_sources` list |

---

## DashboardActivity (`workspace_dashboard_activities`)

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace | |
| dashboard | FK Dashboard null (SET_NULL) | |
| dashboard_name | Char(255) | snapshot at write time |
| actor | FK User null | null for system actions (e.g. "owner inactive" notice) |
| verb | Char(40) | `created`, `deleted`, `duplicated`, `ownership_transferred`, `access_changed`, `member_added`, `member_removed`, `member_role_changed`, `public_enabled`, `public_disabled`, `public_rotated`, `internal_sources_changed`, `digest_recipients_changed` |
| old_value / new_value | JSON | minimal diff. Never contains header values or unsubscribe tokens |

**Index**: `(workspace, created_at DESC)`. Rows are written in the same transaction as the change (FR-042).

---

## Cache entries (Redis, not persisted)

| Key | Value | TTL |
|---|---|---|
| `wsdash:r:{widget}:v{ver}:f{fhash}:p{vhash}` | `{computed_at, soft_expires_at, payload}` | 10 min (soft 5 min) |
| `wsdash:lock:{same key}` | lock flag | 10 s |
| `wsdash:fps:{dashboard}` | hash `vhash → representative user_id` | 7 days |
| `wsdash:share:{dashboard}` | `{enabled, gen, workspace_id, owner_active, flags_ok}` | 60 s; deleted on every change |

## Entity relationships

```text
Workspace 1─1 WorkspaceDashboardSetting
Workspace 1─* Dashboard *─1 User(owner)
Dashboard 1─* DashboardMember *─1 User
Dashboard 1─* DashboardWidget 1─0..1 DashboardExternalSource
Dashboard 1─* DashboardDigest 1─* DashboardDigestRecipient (*─0..1 User)
                         └──1─* DashboardDigestSend
Dashboard 1─0..1 DeployBoard(entity_name="dashboard")   [live row]
Workspace 1─* DashboardActivity *─0..1 Dashboard
```

## Requirement traceability (data side)

| Requirement | Where enforced |
|---|---|
| FR-001/002 | `Dashboard.owner` validation, transfer endpoint |
| FR-003/004/006 | `Dashboard.access`, `DashboardMember`, per-request `resolve_dashboard_role` |
| FR-007 | widget position bounds; 24-widget lock |
| FR-008 | `saved_filters`; viewer overrides never stored |
| FR-010 | duplicate service (R-22) |
| FR-014/015/016 | `config.project_ids` rules, `visibility.py`, cache key with `config_version` and `vhash` |
| FR-019–026 | `DashboardExternalSource`, `internal_sources`, instance keys |
| FR-027–034 | `DashboardDigest`, `…Recipient`, `…Send`, `digest_sender_name` |
| FR-035–039 | `DeployBoard(entity_name="dashboard")`, embed JWT, share cache key |
| FR-041/042 | `WorkspaceDashboardSetting`, instance keys, `DashboardActivity` |
