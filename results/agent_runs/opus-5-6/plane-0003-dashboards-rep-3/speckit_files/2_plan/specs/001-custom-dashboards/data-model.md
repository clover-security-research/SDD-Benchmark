# Data Model: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Models live in `apps/api/plane/db/models/dashboard.py` and extend `BaseModel` (UUID key, audit fields, soft delete). One migration follows `0125`; `makemigrations` also updates `migrations_lockfile.txt`. Unique constraints apply where `deleted_at IS NULL`, as elsewhere in the repository. No existing data is migrated.

```text
Workspace ─┬─ WorkspaceDashboardSettings (1:1)
           ├─ DashboardMetricDaily
           ├─ DashboardActivity
           └─ Dashboard ─┬─ DashboardMember
                         ├─ DashboardVisit
                         ├─ DashboardPublicShare
                         ├─ DashboardWidget ─┬─ DashboardWidgetProject ─ Project
                         │                   └─ DashboardExternalSource (1:1)
                         └─ DashboardDigest ─┬─ DigestRecipient
                                             └─ DigestSend ─ DigestDelivery
```

## Dashboard — `dashboards`

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace | |
| owner | FK User, null, SET_NULL | Active workspace admin or member when set. Null counts as "no eligible owner". |
| name | char(255) | Required after trimming |
| description | text | Plain text, up to 2,000 characters |
| logo_props | JSON | Icon, same shape as other entities |
| sharing_level | `private` \| `specific` \| `workspace` | Default `private` |
| saved_filters | JSON | [Dashboard filters](#dashboard-filters) |
| last_opened_at | datetime, null, indexed | Updated at most every 10 minutes; selects active dashboards |

**Deleting**: in one transaction, soft-delete the row, close the active share, erase header values and disable digests. The cascade task runs later, so nothing may depend on it. Every background and public path checks `dashboard.deleted_at`.

## DashboardMember — `dashboard_members`

| Field | Type | Rules |
|---|---|---|
| dashboard | FK Dashboard | Unique with `member` |
| member | FK User | Must be active in the workspace; the owner has no row |
| role | `editor` \| `viewer` | Editor requires workspace role admin or member |

Viewer rows are kept but have no effect while the level is `private`. Roles are re-evaluated on each request (R1).

## DashboardWidget — `dashboard_widgets`

| Field | Type | Rules |
|---|---|---|
| dashboard | FK Dashboard | At most 24, checked with the dashboard row locked |
| type | `number` \| `bar` \| `line` \| `pie` \| `table` \| `external_metric` | Cannot change after creation |
| title | char(255) | |
| x, y, w, h | small int | 0 ≤ x, 1 ≤ w, x + w ≤ 12, 1 ≤ h ≤ 20, 0 ≤ y ≤ 1000 |
| display | JSON | Colour scheme, legend, donut, stacked, bucket labels. Allow-listed keys; delivered to viewers and the public. |
| config | JSON | [Plane-data configuration](#plane-data-configuration); empty for external metrics |
| config_version | int | Incremented when config, projects or source change |
| needs_attention | bool | Set by duplication; also computed when references no longer resolve |

## DashboardWidgetProject — `dashboard_widget_projects`

`widget` FK and `project` FK, unique together. A table instead of a JSON list, so deleting a project removes it. No rows means no data, never all projects.

### Plane-data configuration

| Key | Values |
|---|---|
| measure | `work_item_count` \| `estimate_points` \| `cycle_progress` |
| group_by | null, `state`, `state_group`, `priority`, `assignee`, `label`, `cycle`, `module`, `created_at`, `completed_at` |
| date_bucket | `day` \| `week` \| `month`; date groupings only |
| cycle_scope | `active` or a list of cycle ids; `cycle_progress` only |
| filters | `state_ids`, `state_groups`, `priorities`, `assignee_ids`, `label_ids`, `cycle_ids`, `module_ids`, `created_at`, `completed_at`, `target_date` |
| columns | Table only: subset of `id`, `title`, `state`, `priority`, `assignee`, `labels`, `due_date`, `created_at` |
| sort, limit | Table only: allow-listed field; 1–50 |

Validation:

- Unknown keys are refused.
- Bar, line and pie need `group_by`; line needs a date grouping; number and table refuse it.
- `cycle_progress` refuses state, state group and date groupings.
- Projects must belong to the workspace and to both the owner's and the editor's active memberships (FR-016).
- Every referenced label, state, cycle or module must belong to a selected project, or be a workspace label.
- If the stored widget has a project the editor cannot access, changes to projects or config are refused (FR-017). Title, position and display may still change.
- The refusal is the same for an unknown project and an inaccessible one.

### Dashboard filters

`date_range` (preset or from/to), `priority`, `label_ids`, `assignee_ids`. The date range applies to created date in the workspace timezone.

## DashboardExternalSource — `dashboard_external_sources`

| Field | Type | Rules |
|---|---|---|
| widget | OneToOne DashboardWidget | |
| url | text, up to 2,048 | `http`/`https`, no sign-in details |
| header_name | char(128), blank | Valid token, not a reserved name |
| header_secret | text, blank | Encrypted `{origin, value}`. Never serialized. |
| json_path | char(512) | Restricted grammar (R9) |
| unit | char(32) | |
| show_sparkline | bool | |
| interval_minutes | 5 \| 15 \| 60 | |
| last_value, last_value_at | double, datetime, null | Last good value |
| history | JSON | Last 96 `{at, value}` points |
| last_status | `never` \| `ok` \| `failed` | |
| last_error | JSON, null | `code`, `http_status`, scrubbed excerpt; owner and editors only |
| next_fetch_at, lease_until | datetime, null, indexed | Scheduling |

Changing `url` or `json_path` clears the value, history and error, and schedules a fetch. A result is saved only if `config_version` is unchanged since the fetch began.

```text
never ──ok──▶ ok ◀──ok── failed      value replaced, history extended
  └───fail──▶ failed ◀──fail── ok    last value kept, shown as out of date
```

## DashboardPublicShare — `dashboard_public_shares`

| Field | Type | Rules |
|---|---|---|
| dashboard | FK Dashboard | One row per dashboard where `ended_at IS NULL` |
| link_key | char(64), unique | `secrets.token_urlsafe(32)`, never reused |
| started_by, ended_by | FK User, null | |
| ended_at | datetime, null | |
| end_reason | `turned_off` \| `rotated` \| `dashboard_deleted` | |

```text
(none) ──turn on──▶ active ──turn off / delete──▶ ended (permanent)
                      └──rotate──▶ ended + new active row
```

An active row alone does not permit access. The full gate is in R7, and an ineligible owner or a disabled switch pauses it without changing the row.

**Embed code** (not stored): signed `{share_id, widget_ids, exp}` with `exp` ≤ 365 days.

## DashboardDigest — `dashboard_digests`

| Field | Type | Rules |
|---|---|---|
| dashboard | FK Dashboard | At most 5, checked with the dashboard row locked |
| subject | char(255) | No control characters |
| frequency | `daily` \| `weekly` \| `monthly` | |
| weekdays | JSON list of 0–6 | Weekly only, at least one |
| month_day | 1–31, null | Monthly only |
| send_time | time | |
| timezone | char(64) | Valid IANA name |
| is_enabled | bool | |
| next_run_at | datetime, null, indexed | Recalculated on every schedule change |
| last_sent_at | datetime, null | |

## DigestRecipient — `dashboard_digest_recipients`

| Field | Type | Rules |
|---|---|---|
| digest | FK DashboardDigest | |
| member | FK User, null | Exactly one of `member` and `email` is set |
| email | char(255), null | Validated, stored in lower case; at most 20 active per digest |
| is_active | bool | False when an editor removes the recipient |
| unsubscribed_at | datetime, null | Changed only through the recipient's own link |

Unique on `(digest, member)` and `(digest, email)`. Removing a recipient sets `is_active` to false and keeps the row, so adding them again keeps the unsubscribe. An external address that matches an active workspace member is saved as that member. Suppression compares the final address, so an unsubscribe also holds when the same person is added in the other form.

## DigestSend — `dashboard_digest_sends`

| Field | Type | Rules |
|---|---|---|
| digest | FK DashboardDigest | Unique `(digest, scheduled_for)` |
| trigger | `scheduled` \| `manual` | |
| scheduled_for | datetime | The occurrence; request time for manual sends |
| triggered_by | FK User, null | Manual only |
| status | `pending` \| `building` \| `sending` \| `completed` \| `skipped` \| `failed` | |
| skip_reason | char(64) | e.g. `owner_ineligible`, `feature_disabled`, `too_late` |
| recipient_count, failure_count | int | |
| images_failed | bool | |
| snapshot | binary, null | Erased on completion or after 24 hours |

## DigestDelivery — `dashboard_digest_deliveries`

`send` FK, `recipient` FK, `status` (`pending` → `sending` → `sent` \| `failed` \| `skipped`), `attempts`, `error_code`. Unique `(send, recipient)`. Addresses are deduplicated before rows are created. Only the update from `pending` to `sending` permits an SMTP attempt.

## WorkspaceDashboardSettings — `workspace_dashboard_settings`

| Field | Type | Rules |
|---|---|---|
| workspace | OneToOne Workspace | No row means defaults |
| is_enabled | bool, null | Null uses the instance default; operators only |
| allow_public | bool | Default true |
| digest_sender_name | char(80), blank | No control characters |
| internal_sources | JSON list | Host names or CIDR ranges, up to 50; self-managed only |

## Instance configuration — existing `instance_configurations`

| Key | Default |
|---|---|
| `ENABLE_PUBLIC_DASHBOARDS` | `1` |
| `ENABLE_EXTERNAL_METRICS` | `1` |
| `DASHBOARD_INTERNAL_NETWORKS` | empty; comma-separated CIDR ranges |
| `DASHBOARDS_DEFAULT_ENABLED` | `1` |

## DashboardActivity — `dashboard_activities`

`workspace` FK, `dashboard_id` (plain UUID, null for workspace settings), `dashboard_name` (copy), `actor` FK null, `action`, `detail` JSON (allow-listed per action), `created_at`.

Actions: `dashboard.created`, `dashboard.deleted`, `sharing.changed`, `member.added`, `member.role_changed`, `member.removed`, `ownership.transferred`, `public.turned_on`, `public.turned_off`, `public.rotated`, `embed.issued`, `digest.created`, `digest.changed`, `digest.deleted`, `internal_sources.changed`.

## DashboardVisit — `dashboard_visits`

`dashboard` FK, `user` FK, `last_visited_at`. Unique `(dashboard, user)`. Used for the weekly viewer count.

## DashboardMetricDaily — `dashboard_metrics_daily`

`workspace` FK, `date`, `metric` char(64), `bucket` char(16) blank, `value` bigint. Unique on all but `value`. Kept for 400 days by a cleanup task.

## Redis (rebuildable only)

| Key | Lifetime |
|---|---|
| `dash:result:*` | 10 min |
| `dash:lock:*` | 30 s |
| `dash:scopes:<dashboard_id>` | 7 days |
| `dash:public:<share_id>`, `dash:link:<hash of link key>` | 10 s |
| `dash:test:<id>` | 5 min |
| `dash:metrics:*` | until written to the database |
