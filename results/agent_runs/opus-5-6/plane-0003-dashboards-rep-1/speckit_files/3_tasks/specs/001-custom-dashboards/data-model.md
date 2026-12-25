# Data Model: Custom Workspace Dashboards

**Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All models live in `apps/api/plane/db/models/dashboard.py`, extend `BaseModel` (UUID key, audit fields, soft delete) and ship in one migration generated as `0126_dashboards`. Uniqueness follows the repository pattern: a `UniqueConstraint` with `deleted_at IS NULL`.

Soft-deleting a parent marks children asynchronously. Every query that starts from a child must therefore also require the dashboard and workspace to be undeleted.

## Dashboard (`dashboards`)

| Field | Type | Rules |
|---|---|---|
| workspace | FK Workspace, cascade | |
| name | varchar(255) | Required, trimmed, not blank |
| description | text | Plain text, max 2,000 |
| logo_props | JSON | Same shape as views |
| owner | FK User, null, `SET_NULL` | Active workspace admin or member when set |
| access | smallint | 0 Private (default), 1 Specific people, 2 Workspace |
| filters | JSON | [Saved filters](#dashboard-filters) |
| version | int | Incremented on detail or filter changes |
| last_opened_at | datetime, null, indexed | Written at most hourly |
| owner_notice_sent_at | datetime, null | Admins told about a missing owner; cleared on transfer |

`owner`, `access`, collaborators and public state are read-only in the general update serializer (FR-005).

## DashboardCollaborator (`dashboard_collaborators`)

`dashboard` FK, `user` FK, `role` (`editor` or `viewer`). Unique `(dashboard, user)`.

- The owner is never a collaborator. Transfer removes the new owner's row and makes the previous owner an editor if still eligible.
- Editors must be active admins or members. Viewers may be guests.
- A stored editor who is now a guest is treated as a viewer.
- Viewer rows grant access only while access is *Specific people* or *Workspace*. Editor rows always do.

## DashboardWidget (`dashboard_widgets`)

| Field | Type | Rules |
|---|---|---|
| dashboard | FK, cascade | At most 24 undeleted, counted while holding a lock on the dashboard row |
| type | varchar | `number`, `bar`, `line`, `pie`, `table`, `external` |
| title | varchar(255) | |
| x, y, w, h | smallint | Check: `x >= 0`, `w >= 1`, `x + w <= 12`, `y >= 0`, `1 <= h <= 20` |
| project_ids | UUID array | 1 to 50 for Plane-data widgets; empty only when setup is needed |
| config | JSON | [Widget settings](#widget-settings) |
| version | int | Any change; used to detect conflicting saves |
| config_version | int | Data-setting changes only; part of the result key |

### Widget settings

```text
measure     count | estimate_points | cycle_progress
group_by    null | state | state_group | priority | assignee | label | cycle | module | created_date | completed_date
filters     rich filter expression, limited to: state, state group, priority, assignee,
            label, cycle, module, created by, start date, target date, created date
columns     table only: id, title, state, priority, assignees, labels, due_date, estimate, project
display     donut (bool), color_scheme
```

Unknown keys are refused. Ids in filters must belong to the chosen projects.

### Supported combinations

| Type | count | estimate_points | cycle_progress |
|---|---|---|---|
| number | No grouping | No grouping | No grouping |
| bar | Any grouping | Any grouping | `cycle` only |
| line | `created_date`, `completed_date` | `created_date`, `completed_date` | Refused |
| pie | Any except dates | Any except dates | Refused |
| table | No grouping | Refused | Refused |

## DashboardExternalSource (`dashboard_external_sources`)

One-to-one with an `external` widget. Separate from the widget so that ordinary widget queries never load secrets.

| Field | Type | Rules |
|---|---|---|
| url | text, blank | `http`/`https`, no username or password, max 2,000 |
| header_name | varchar(128), blank | See [contract](./contracts/external-metrics.md#request-header-rules) |
| header_value_encrypted | text, blank | Never serialized. Empty means none stored |
| header_origin | varchar, blank | Normalised `scheme://host:port` the value was saved for |
| value_path | varchar(500) | |
| unit | varchar(32) | |
| show_trend | bool | |
| interval_minutes | smallint | 5, 15 or 60 |
| next_refresh_at | datetime, indexed | |
| last_value, last_success_at | double, datetime, null | Kept when a refresh fails |
| history | JSON | Last 100 successful `[time, value]` pairs |
| last_error_code, last_error_status, last_error_excerpt, last_error_at | | Owner and editors only; excerpt masked, max 4 KB |

Changing `url`, `header_name`, the header value or `value_path` increments the widget's `config_version`, clears value, history and error, and makes a refresh due. Changing to another origin without a new header value is refused while a value is stored.

## DashboardDigest (`dashboard_digests`)

| Field | Type | Rules |
|---|---|---|
| dashboard | FK, cascade | At most 5 undeleted, counted under the dashboard lock |
| subject | varchar(200) | Control characters refused |
| frequency | varchar | `daily`, `weekly`, `monthly` |
| weekdays | smallint array | Weekly only, 1 to 7 values, ISO weekday |
| day_of_month | smallint, null | Monthly only, 1 to 31 |
| local_time | time | Minute precision |
| timezone | varchar | IANA name |
| next_run_at | datetime, null, indexed | Null while paused |
| paused_reason | varchar, blank | `manual`, `ownership_transferred`, `owner_ineligible` |
| last_sent_at | datetime, null | |

The creator is `created_by`.

## DashboardDigestRecipient (`dashboard_digest_recipients`)

| Field | Type | Rules |
|---|---|---|
| digest | FK, cascade | |
| user | FK, null | Workspace member recipient |
| email | varchar(255), blank | External recipient, trimmed and lower-cased |
| is_active | bool | False when removed from the digest |
| unsubscribed_at | datetime, null | Cleared only through the recipient's own link |
| token | varchar(64), unique | `secrets.token_urlsafe(32)` |

- Exactly one of `user` and `email` is set. Unique `(digest, user)` and `(digest, email)`.
- Removing a recipient sets `is_active=False`. Rows are never deleted while the digest exists.
- At most 20 active external rows.
- On sending, addresses are de-duplicated. If any row for an address is unsubscribed, that address is excluded.

## DashboardDigestRun and DashboardDigestDelivery

**Run** (`dashboard_digest_runs`): `digest`, `trigger` (`scheduled`/`manual`), `scheduled_for`, `triggered_by`, `status`, `recipient_count`, `started_at`, `finished_at`. Unique `(digest, scheduled_for)` for scheduled runs. No addresses (FR-065).

**Delivery** (`dashboard_digest_deliveries`): `run`, `recipient`, `status`, `attempts`, `sent_at`, `error_code`. Unique `(run, recipient)`. Deleted after 30 days.

```text
Run:       pending → sending → completed | partial | failed        pending → missed | skipped
Delivery:  pending → sending → sent
                     sending → pending     refused before acceptance, up to 3 attempts
                     sending → failed      permanent refusal or attempts used up
                     sending → uncertain   outcome unknown, or stuck for 15 minutes; never resent
```

## DashboardPublicShare (`dashboard_public_shares`)

`dashboard` FK, `token` varchar(64) unique, `issued_for` FK User (owner at issue), `is_active`, `revoked_at`, `revoked_reason` (`turned_off`, `rotated`, `transferred`, `owner_ineligible`). At most one active row per dashboard (partial unique constraint).

```text
none/revoked ── turn on ──► active(new token)
active ── rotate ──► revoked + active(new token), in one transaction
active ── off | transfer | owner ineligible ──► revoked (final)
```

**Servable** when all hold: active share; `issued_for` is the current owner; dashboard and workspace undeleted; owner eligible; workspace feature on and public dashboards allowed; instance switch on. Embed codes additionally need a valid signature and expiry.

## WorkspaceDashboardSettings (`workspace_dashboard_settings`)

One per workspace; a missing row means defaults.

| Field | Default | Changed by |
|---|---|---|
| is_enabled (nullable) | Null: follow `DASHBOARDS_DEFAULT_ENABLED` | Instance admin |
| allow_public_dashboards | True | Workspace admin |
| digest_sender_name varchar(80) | Blank: "Plane" | Workspace admin |
| internal_sources JSON | `[]`, max 50 | Workspace admin, self-managed only |

Each internal source is `{type: "host" | "range", value}`. Hosts are exact names without wildcards. Ranges must lie inside a permitted instance range when saved, and are checked again on every connection.

## Instance configuration (existing `InstanceConfiguration`)

| Key | Default |
|---|---|
| `ENABLE_PUBLIC_DASHBOARDS` | `1` |
| `ENABLE_DASHBOARD_EXTERNAL_METRICS` | `1` |
| `DASHBOARD_PERMITTED_INTERNAL_RANGES` | empty |

## Supporting records

- **DashboardVisit** (`dashboard_visits`): `dashboard`, `user`, `last_viewed_at`; unique pair, written at most hourly. Used for warming and weekly viewers.
- **DashboardActivity** (`dashboard_activities`): `workspace`, `dashboard_ref` (plain UUID, so the record outlives the dashboard), `dashboard_name`, `actor`, `verb`, `metadata`. Verbs: created, deleted, access changed, collaborator added/changed/removed, ownership transferred, public on/off, link rotated, internal sources changed. Metadata never holds secrets, tokens or external addresses.
- **DashboardMetricDaily** (`dashboard_metrics_daily`): `date`, `metric`, `count`, `sum`; unique `(date, metric)`.

## Not stored in the database

**Widget result** (Redis, 600 s): `computed_at`, `groups` or `value`, `rows`, `row_count`, `notes`. Key and rules in [research.md §3](./research.md#3-stored-results-fr-014-fr-022-sc-002-to-sc-005).

### Dashboard filters

```text
date_range   null | {preset: last_7_days | last_30_days | last_3_months | this_month | this_quarter}
             | {from: YYYY-MM-DD, to: YYYY-MM-DD}
priority     list of urgent | high | medium | low | none
labels       list of label ids (max 50)
assignees    list of user ids (max 50)
```

## Effective role

| Condition, first match wins | Role |
|---|---|
| Not an active workspace member | None |
| Is owner, and admin or member | owner |
| Has an editor row, and admin or member | editor |
| Is owner or editor but now a guest | viewer |
| Access is Workspace, or Specific people with a viewer row | viewer |
| Otherwise | None |

`is_admin` (workspace admin) is separate and adds only administrative actions.

## Other changes

- `WorkspaceUserPreference.UserPreferenceKeys` gains `DASHBOARDS`.
- Reserved workspace slugs gain `dashboards`, `embed` and `digests` in `plane/utils/constants.py` and `packages/constants`, so slugs cannot collide with new `apps/space` routes.
