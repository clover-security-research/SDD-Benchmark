# Data Model: Workspace Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models extend the repository's existing base classes: `WorkspaceBaseModel` for workspace-scoped rows (`plane/db/models/workspace.py`) and `BaseModel` for soft-deletable rows. Every table has `created_at`, `updated_at`, `created_by`, `updated_by`, and `deleted_at` from the base. Table names follow the `db_table` convention used by `deploy_boards`.

## Entity overview

```text
Workspace 1─┬─1 WorkspaceDashboardSettings
            │
            └─* Dashboard ──┬─* DashboardMember (editor | viewer) ─→ WorkspaceMember
                            ├─* DashboardWidget ──┬─ (Plane-data source) embedded JSON spec
                            │                     └─ (External source)  ─→ ExternalMetricSample *
                            ├─* DashboardDigest ──┬─* DashboardDigestRecipient (member | external)
                            │                     └─* DashboardDigestSend
                            └─0..1 DashboardPublicLink ─* DashboardEmbedCode (issued, not stored by value)
```

## Entities

### Dashboard (`dashboards`)

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | PK (base) |
| `workspace` | FK → Workspace | required, `on_delete=CASCADE` |
| `owner` | FK → User | required; must be an active workspace admin or member at write time |
| `name` | CharField(120) | required, trimmed, non-empty |
| `description` | TextField | optional, max 2,000 chars |
| `icon` | CharField(64) | optional emoji or icon key |
| `sharing` | CharField choices | `private` (default), `specific` (members and guests in `DashboardMember`), `workspace` |
| `saved_filters` | JSONField | keys limited to `date_range`, `priority`, `label_ids`, `assignee_ids`; saved defaults only |
| `config_version` | PositiveIntegerField | starts at 1; incremented on any widget, layout, or filter change (cache key input, D4) |
| `last_viewed_at` | DateTimeField, null | updated at most once per 5 minutes; drives background refresh (7-day window) |
| `is_archived` | BooleanField | default False; reserved, not in v1 UI |

**Constraints**:
- Creating: any active workspace admin or member (Assumption 19). Guests cannot create (FR-001, Assumption 19).
- Unique per workspace by `name` is **not** required; duplicates allowed.
- Deleting: owner or workspace admin (FR-037, FR-038). Soft delete via `deleted_at`; digests stop and public links are disabled on delete.

### DashboardMember (`dashboard_members`)

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK → Dashboard | `CASCADE` |
| `member` | FK → WorkspaceMember | must be a workspace admin, member, or guest |
| `role` | CharField choices | `editor` or `viewer` |

**Constraints**:
- Unique on (`dashboard`, `member`) where `deleted_at` is null.
- Editors: workspace admins or members only (FR-004). Guests may be viewers only when `sharing = specific` (FR-003, FR-004).
- A `viewer` row is meaningful only when `sharing = specific`. For `private`, only owner and editors have access. For `workspace`, every workspace member and guest can view.
- Removing a member row or removing a workspace member revokes access on the next request (User Story 2, scenario 5).

### DashboardWidget (`dashboard_widgets`)

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK → Dashboard | `CASCADE` |
| `widget_type` | CharField choices | `number`, `bar`, `line`, `pie`, `table`, `external_metric` |
| `title` | CharField(120) | required |
| `layout` | JSONField | `{x, y, w, h}` on a 12-column grid; `x + w <= 12`; `w >= 1`, `h >= 1` |
| `position` | PositiveSmallIntegerField | stable ordering for widgets with the same layout position |
| `data_source` | JSONField | present for Plane-data widgets; see **PlaneDataSource** below |
| `external_source` | JSONField | present for `external_metric`; see **ExternalSource** below; `header_value` stored outside this field |
| `external_header_value_encrypted` | TextField, null | encrypted with `plane/license/utils/encryption.py`; never returned by any serializer outside the editor scope |
| `needs_credentials` | BooleanField | default False; set True on non-editor duplicate when a header existed (FR-008) |
| `last_good_value` | DecimalField, null | external only |
| `last_good_at` | DateTimeField, null | external only |
| `last_error_status` | IntegerField, null | external only; HTTP status or internal code, editor scope only |
| `last_error_excerpt` | CharField(4096), null | external only; first 4 KB of the last failed response, editor and owner scope only |
| `next_fetch_at` | DateTimeField, null | external only; set from `refresh_interval_minutes` |

**Constraints**:
- At most 24 widgets per dashboard (FR-005, Assumption 24). Enforced in the serializer on create and duplicate. Error: `widget_limit_reached` with a clear message.
- `layout` must not overlap another widget's rectangle on the same dashboard (validated on save).
- Table widgets: `data_source.limit` in 1..50 (FR-009, User Story 1 scenario 4).

#### PlaneDataSource (embedded in `data_source`)

```json
{
  "project_ids": ["uuid", "..."],
  "measure": "work_item_count | estimate_points | cycle_progress",
  "grouping": "state | state_group | priority | assignee | label | cycle | module | created_date | completed_date",
  "filters": {
    "priority": ["urgent", "high"],
    "label_ids": [], "assignee_ids": [], "state_ids": [],
    "created_after": null, "completed_before": null
  },
  "columns": ["id", "title", "state", "assignee", "due_date"],
  "sort": "priority_desc | created_at_desc | due_date_asc",
  "limit": 50
}
```

**Rules**:
- `project_ids` must come from the dashboard owner's projects at save time (FR-011). Any editor may pick from that same list.
- `measure` and `grouping` must come from the closed sets above (FR-010). No free-form query text.
- `columns` only applies to `table`; allowed values are the closed set above.
- Projects that are archived or deleted after save are dropped at query time and surfaced as a notice on the widget (Edge Cases).

#### ExternalSource (embedded in `external_source`)

```json
{
  "url": "https://example.com/api/metric",
  "header_name": "Authorization",
  "json_path": "data.items.0.value",
  "unit": "tickets",
  "sparkline": true,
  "refresh_interval_minutes": 15
}
```

**Rules**:
- `url` scheme `http` or `https`; host must not be `localhost` or resolve to a blocked address at save time (FR-020). Save-time check uses `validate_url`.
- `refresh_interval_minutes` in {5, 15, 60} (FR-015).
- `header_name` optional; `header_value` only through the write-only field (FR-016).
- Query-string secrets are redacted in every response for non-editors (FR-023).

### ExternalMetricSample (`external_metric_samples`)

| Field | Type | Rules |
|---|---|---|
| `widget` | FK → DashboardWidget | `CASCADE` |
| `fetched_at` | DateTimeField | indexed with `widget` |
| `ok` | BooleanField | success or failure |
| `value` | DecimalField, null | only when `ok` |
| `status_code` | IntegerField, null | HTTP status |
| `latency_ms` | IntegerField | required (FR-043) |
| `error_kind` | CharField(32), null | `timeout`, `non_json`, `too_large`, `blocked_address`, `redirect_limit`, `http_error`, `path_missing` |

**Retention**: deleted after 30 days (Assumption 16). A daily task removes older rows.

### DashboardPublicLink (`dashboard_public_links`)

| Field | Type | Rules |
|---|---|---|
| `dashboard` | OneToOne → Dashboard | one row per dashboard |
| `anchor` | CharField(255), unique | random uuid hex; public URL key (like `DeployBoard.anchor`) |
| `is_enabled` | BooleanField | default False; set by owner or workspace admin (FR-030) |
| `public_version` | PositiveIntegerField | starts at 1; incremented on rotate and on disable (FR-034, FR-035) |
| `enabled_at` | DateTimeField, null | |
| `disabled_at` | DateTimeField, null | |

**Constraints**:
- Turning on requires workspace and instance switches both on (FR-030, FR-039).
- Rotating creates a new `anchor` and increments `public_version`, which invalidates every outstanding embed code (FR-034).
- Disabling sets `is_enabled = False` and increments `public_version` (FR-035).
- Public page and embeds are unavailable when the owner has no access to a project or is no longer a workspace member (Assumption 8).

### DashboardEmbedCode (not a table)

Embed codes are signed values, not rows. Payload: `{dashboard_id, public_version, issued_at}` signed with `django.core.signing` (D5). Valid for 365 days from `issued_at` (FR-036). An embed request is refused when `public_version` no longer matches, when the link is disabled, or when the signature or age is invalid. Editors can copy a fresh code at any time (FR-031, FR-036).

### DashboardDigest (`dashboard_digests`)

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK → Dashboard | `CASCADE` |
| `subject` | CharField(200) | required |
| `frequency` | CharField choices | `daily`, `weekly`, `monthly` |
| `weekdays` | ArrayField(int), null | for `weekly`: values 0 (Monday) to 6 (Sunday), at least one |
| `month_day` | PositiveSmallIntegerField, null | for `monthly`: 1 to 28 (to avoid month-length gaps) |
| `send_time` | TimeField | local time in `timezone` |
| `timezone` | CharField(64) | IANA name, validated with `zoneinfo` |
| `is_active` | BooleanField | default True |
| `next_run_at` | DateTimeField, null | UTC; computed from the schedule and `timezone` |
| `last_sent_at` | DateTimeField, null | |

**Constraints**:
- Up to 5 active or inactive digests per dashboard (FR-024, Assumption 24). Enforced on create.
- Owners and editors create and edit (FR-024). Guests cannot.
- Owner-view snapshot is used for every send (FR-026, D12).

### DashboardDigestRecipient (`dashboard_digest_recipients`)

| Field | Type | Rules |
|---|---|---|
| `digest` | FK → DashboardDigest | `CASCADE` |
| `kind` | CharField choices | `member` or `external` |
| `member` | FK → WorkspaceMember, null | required when `kind = member` |
| `email` | EmailField, null | required when `kind = external`; max 20 per digest (FR-024) |
| `unsubscribe_token` | CharField(64), unique | random; per recipient per digest; no sign-in (FR-028) |
| `unsubscribed_at` | DateTimeField, null | set by the unsubscribe endpoint |

**Constraints**:
- A `member` recipient must still be an active workspace member at send time; removed members are skipped (Edge Cases).
- Bounced external addresses are not removed automatically (Assumption 15).
- Unsubscribe removes one recipient from one digest only (Assumption 14).

### DashboardDigestSend (`dashboard_digest_sends`)

| Field | Type | Rules |
|---|---|---|
| `digest` | FK → DashboardDigest | `CASCADE` |
| `trigger` | CharField choices | `scheduled` or `manual` (FR-042) |
| `started_at` / `finished_at` | DateTimeField | |
| `recipient_count` | PositiveIntegerField | required (FR-042) |
| `status` | CharField choices | `running`, `sent`, `partial`, `failed` |

**Retention**: 90 days (Assumption 21).

### WorkspaceDashboardSettings (`workspace_dashboard_settings`)

| Field | Type | Rules |
|---|---|---|
| `workspace` | OneToOne → Workspace | created on first read |
| `dashboards_enabled` | BooleanField | default True (Assumption 18) |
| `public_dashboards_enabled` | BooleanField | default True; FR-030 |
| `internal_sources` | JSONField | list of hosts and CIDR ranges; admin only; loopback, link-local, and metadata addresses are never allowed even when listed (FR-021) |
| `digest_sender_name` | CharField(120), null | display name for digest email |

Instance-level keys (`dashboards_enabled`, `public_dashboards_enabled`, `external_metrics_enabled`) live in `InstanceConfiguration` and override workspace values (FR-039, FR-040, D10).

## State transitions

### Dashboard sharing

```text
private ──(owner/admin sets specific)──▶ specific ──(owner/admin sets workspace)──▶ workspace
   ▲                                          │                                        │
   └────────────────────(set private)─────────┴────────────────────(set private)────────┘
```

Changing sharing takes effect on the next request (User Story 2, scenario 4). Each change writes an activity entry (FR-041).

### Public link

```text
off ──(enable)──▶ on(version n) ──(rotate)──▶ on(version n+1, new anchor)
 ▲                    │
 └──(disable: version n+1)┘
```

Rotate and disable both increment `public_version`. Any embed code with an older version is refused (SC-004 within 1 minute).

### Digest

```text
active ──(schedule elapsed)──▶ running ──▶ sent | partial | failed ──▶ active (next_run_at advanced)
   │
   └──(owner or editor disables)──▶ inactive
```

Manual "Send now" creates a `DashboardDigestSend` with `trigger = manual` and does not change `next_run_at`.

### External widget fetch

```text
scheduled(next_fetch_at) ──fetch──▶ ok (value stored, last_good_at set)
                              └──▶ error (last_good_value kept, badge shown, last_error_* set)
```

## Validation summary

| Rule | Source | Enforced in |
|---|---|---|
| ≤ 24 widgets per dashboard | FR-005, Assumption 24 | Widget serializer on create and duplicate |
| ≤ 5 digests per dashboard | FR-024, Assumption 24 | Digest serializer on create |
| ≤ 20 external addresses per digest | FR-024, Assumption 24 | Recipient serializer on create and update |
| Table rows 1..50 | FR-009 | Widget serializer |
| Refresh interval ∈ {5, 15, 60} | FR-015 | External source serializer |
| http/https only; no localhost | FR-020 | External source serializer with `validate_url` |
| Header value write-only | FR-018, FR-023 | Serializer field with `write_only=True`; non-editor responses omit it |
| Projects from owner's list | FR-011 | Data source serializer |
