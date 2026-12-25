# Data Model: Workspace Dashboards

New models are in `apps/api/plane/db/models/dashboard.py` and extend `BaseModel` (UUID key, audit fields, soft delete) unless noted. Uniqueness rules apply to rows with `deleted_at IS NULL`, following the repository's constraint pattern. One migration is generated with `makemigrations db -n workspace_dashboards`.

## Relationships

```text
Workspace 1─1 WorkspaceDashboardSettings
          1─* DashboardInternalSource
          1─* DashboardAuditLog            (dashboard kept as plain ID + name)
          1─* DashboardUsageDaily
          1─* Dashboard 1─* DashboardMember
                        1─* DashboardWidget 1─1 DashboardExternalMetric
                        1─* DashboardView
                        1─* DashboardPublication 1─* DashboardEmbed
                        1─* DashboardDigest 1─* DashboardDigestRecipient
                                            1─* DashboardDigestRun 1─* DashboardDigestDelivery
```

## Dashboard — `dashboards`

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace | Cascade |
| owner | FK User, null | `SET_NULL`. Must be an active admin or member when set |
| name | Char(255) | Required, trimmed |
| description | Text | Plain text |
| logo_props | JSON | Icon |
| sharing_level | `private` / `specific` / `workspace` | Default `private` |
| filters | JSON | `date_range`, `priority`, `label_ids`, `assignee_ids` |
| version | PositiveInteger | Raised by edits to name, filters or layout |
| last_viewed_at | DateTime, null, indexed | Selects dashboards to refresh |

**Derived**: `needs_owner` is true when the owner is null, deactivated, not an active workspace member, or a guest.

## DashboardMember — `dashboard_members`

`dashboard` FK, `member` FK User, `role` (`editor` / `viewer`). Unique (dashboard, member). The owner has no row. Editors must be active admins or members, viewers any active workspace member. Rows are deleted when the person is removed from or leaves the workspace.

**Effective role**, evaluated on every request (first match):

1. Feature off, dashboard deleted, or person not active in the workspace → none
2. Owner with an eligible role → `owner`; owner who is now a guest → `viewer`
3. Editor row → `editor`, or `viewer` if the person is now a guest
4. Viewer row and level `specific` → `viewer`
5. Level `workspace` → `viewer`
6. Otherwise none

Workspace admins have management rights separately, without a viewing role.

## DashboardWidget — `dashboard_widgets`

| Field | Type | Rules |
|---|---|---|
| dashboard | FK | At most 24 live widgets, checked while the dashboard row is locked |
| type | `number` / `bar` / `line` / `pie` / `table` / `external_metric` | Fixed after creation |
| title | Char(255) | Required |
| config | JSON | Plane-data settings, below. Empty for external metrics |
| display | JSON | Palette, legend, donut, unit position. Safe for every reader |
| x, y, w, h | PositiveSmallInteger | `w ≥ 1`, `h ≥ 1`, `x + w ≤ 12`, no overlaps |
| version | PositiveInteger | Raised by each settings change |

**`config`**

| Key | Values |
|---|---|
| project_ids | 1 to 50 project IDs in this workspace. May be empty after duplication ("needs a project") |
| measure | `count`, `estimate_points`, `cycle_progress` |
| group_by | `state`, `state_group`, `priority`, `assignee`, `label`, `cycle`, `module`, `created_date`, `completed_date`. Required for bar, line and pie; line needs a date |
| date_unit | `day`, `week`, `month`; date groups only |
| filters | `priority`, `state_ids`, `state_group`, `label_ids`, `assignee_ids`, `cycle_ids`, `module_ids`, `date_range`, `overdue`, `open_only` |
| columns, order_by | Table only, from a fixed list |

Unknown keys are rejected. New IDs must exist in the workspace and be visible to the editor; an ID that fails gives the same error as one that does not exist. Hidden IDs already saved are kept. IDs of items deleted later are ignored when computing and reported to editors as needing attention.

`date_range` is a preset (`today`, `last_7_days`, `last_30_days`, `last_3_months`, `this_month`) or a start and end date. It applies to `created_at` unless the group is `completed_date`. A dashboard filter and a widget filter on the same field both apply.

## DashboardExternalMetric — `dashboard_external_metrics`

One-to-one with an `external_metric` widget.

| Field | Type | Sent to |
|---|---|---|
| url | Text | Owner and editors |
| header_name | Char(255) | Owner and editors |
| header_value_encrypted | Text | Nobody. Only `has_header_value` |
| header_binding | Char | Internal: scheme, host, port and header name the value is tied to |
| json_path | Char(500) | Owner and editors |
| refresh_minutes | 5 / 15 / 60 | Owner and editors |
| unit, show_sparkline | Char(32), Boolean | Everyone |
| last_value, last_success_at | Decimal, DateTime | Everyone |
| history | JSON, last 96 points | Everyone, if the sparkline is on |
| last_status, last_error_code, last_http_status, last_error_excerpt, failing_since | — | Owner and editors. Others get `is_stale` and `stale_since` |
| next_fetch_at | DateTime, indexed | Internal |
| config_version | PositiveInteger | Internal |

**States**: `needs_setup` (no address or path, or the value must be entered again) → `pending` → `ok` ⇄ `stale`. A failure never clears `last_value`. A change of address, header or path returns to `pending` and clears results.

## DashboardView — `dashboard_views`

`dashboard`, `user`, `last_viewed_at`. Unique (dashboard, user). Used for weekly viewers. Updated at most once every 5 minutes per person.

## DashboardPublication — `dashboard_publications`

| Field | Type | Rules |
|---|---|---|
| dashboard | FK | One open row per dashboard (partial unique on `ended_at IS NULL`) |
| anchor | Char(64), unique | `secrets.token_urlsafe(32)` |
| started_by | FK User, null | |
| ended_at, end_reason | DateTime, Char | `turned_off`, `rotated`, `deleted`, `transferred`, `owner_ineligible`, `workspace_disallowed`, `instance_disallowed` |

An ended row is never reopened.

## DashboardEmbed — `dashboard_embeds`

`publication` FK, `token_hash` Char(64) unique, `widget_ids` JSON, `expires_at` (365 days), `issued_by`. Usable only when the publication is open and the code has not expired. Shows the listed widgets that still exist.

## DashboardDigest — `dashboard_digests`

| Field | Type | Rules |
|---|---|---|
| dashboard | FK | At most 5 |
| frequency | `daily` / `weekly` / `monthly` | |
| weekdays | JSON list 0–6 | Weekly only, at least one |
| day_of_month | 1–31 | Monthly only. Uses the last day of shorter months |
| send_time, timezone | Time, IANA name | |
| subject | Char(255) | Control characters refused |
| status | `active` / `paused` | |
| pause_reason | `manual` / `transferred` | `transferred` can be resumed only by the owner |
| next_run_at | DateTime UTC, null, indexed | Null while paused |
| last_sent_at | DateTime, null | |

**Next run**: a skipped local time moves to the next valid time; a repeated one uses the first occurrence. Resuming calculates from now, without catch-up.

## DashboardDigestRecipient — `dashboard_digest_recipients`

| Field | Type | Rules |
|---|---|---|
| digest | FK | |
| member / email | FK User, null / Email, null | Exactly one is set. An address of an active member is stored as that member |
| is_listed | Boolean | False when removed. The row is kept |
| unsubscribe_token | Char(64), unique | Never returned by the app API |
| opted_out_at | DateTime, null | Changed only through the recipient's own link |

Unique (digest, member) and (digest, lower(email)). At most 20 listed external addresses.

## DashboardDigestRun — `dashboard_digest_runs`

`digest` FK, `trigger` (`scheduled` / `manual` / `preview`), `scheduled_for` (null unless scheduled), `triggered_by`, `status`, `skip_reason`, `recipient_count`, `snapshot` JSON, `heartbeat_at`, `finished_at`. Unique (digest, scheduled_for).

```text
pending → running → sent | partial | failed
pending → skipped      (dashboard deleted, feature off, owner not eligible, no recipients)
```

The snapshot is cleared when the run ends. A run with no heartbeat for 5 minutes is queued again and continues with deliveries still `pending`.

## DashboardDigestDelivery — `dashboard_digest_deliveries`

`run` FK, `recipient` FK (null for previews), `status`, `attempts`. Unique (run, recipient). No address is stored.

```text
pending → sending → sent
          sending → pending   (clear refusal, fewer than 3 attempts)
          sending → failed    (refused for good)
          sending → unknown   (outcome unclear; never sent again)
pending → skipped             (opted out, no longer active, duplicate address)
```

## WorkspaceDashboardSettings — `workspace_dashboard_settings`

`workspace` one-to-one, `is_enabled` (null = instance default), `digest_sender_name` Char(100), `is_public_allowed` (default true).

## DashboardInternalSource — `dashboard_internal_sources`

`workspace` FK, `kind` (`host` / `cidr`), `value`. Self-managed only. A CIDR must lie inside a permitted instance range. A host is checked when saved and at each fetch: every resolved address must be inside a permitted range. Never-allowed destinations stay refused.

## DashboardAuditLog — `dashboard_audit_logs`

`workspace` FK, `dashboard_id` UUID null (not a foreign key), `dashboard_name`, `actor` FK User null, `event`, `details` JSON, `created_at`. Append-only.

Events: `dashboard.created`, `dashboard.deleted`, `sharing.level_changed`, `member.added`, `member.role_changed`, `member.removed`, `ownership.transferred`, `public.enabled`, `public.disabled`, `public.rotated`, `embed.issued`, `internal_source.added`, `internal_source.removed`, `settings.public_allowed_changed`. `details` never holds tokens, addresses or credentials. System actions have no actor and give the reason.

## DashboardUsageDaily — `dashboard_usage_daily`

`workspace`, `date`, `metric`, `count`, `total_ms`, `buckets` JSON. Unique (workspace, date, metric). Holds embed loads, computation time, cache hits and misses, refresh time, and external fetch results and latency. Dashboards created, weekly viewers, digests sent and public share are counted from the main tables.

## Changes to existing models

- `WorkspaceUserPreference.UserPreferenceKeys`: add `DASHBOARDS`.
- `InstanceConfiguration`: four new keys (see [research R10](./research.md#r10-switches-audit-and-measurement-fr-054-to-fr-060)); no schema change.
- `hard_delete` already covers every model with `deleted_at`. Finished runs and deliveries older than 90 days are removed by a new cleanup task. Audit records are kept.
