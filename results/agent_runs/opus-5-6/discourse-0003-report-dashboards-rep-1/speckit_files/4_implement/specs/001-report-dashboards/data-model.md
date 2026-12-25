# Data Model: Report Dashboards

Phase 1 output for [plan.md](./plan.md). All tables belong to the Data Explorer plugin. Ids and references are `bigint`; all tables have timestamps unless noted. "Report" in the spec is `DiscourseDataExplorer::Query` in code.

## Overview

```text
groups ─1:1─ dashboard ─1:N─ tile ─1:1─ tile_result
   │             │             ├─1:N─ share_link
   │             │             ├─N:1─ query            (null while waiting)
   │             │             └─N:1─ import_request   (null unless imported)
   │             └─1:N─ subscription ─1:N─ recipient ─1:N─ delivery
   │                        └─ optional tile
   ├─ group_users ─1:1─ report_manager
   └─1:N─ dashboard_visit
```

## Tables

### `data_explorer_queries` (existing)

| New column | Type | Notes |
|---|---|---|
| `exportable_by_managers` | boolean, not null, default false | Admin only (FR-046) |

### `data_explorer_dashboards`

| Column | Type | Notes |
|---|---|---|
| `group_id` | integer, not null, unique | Created when the first tile is added or a file imported |
| `layout_version` | integer, not null, default 0 | Incremented when tiles are added, removed, reordered or imported |

### `data_explorer_report_managers`

| Column | Type | Notes |
|---|---|---|
| `group_user_id` | integer, not null, unique | The exact membership row; see [research R3](./research.md#r3-report-manager-designation-that-dies-with-membership) |
| `group_id`, `user_id` | integer, not null | For listing; `group_user_id` decides |
| `created_by_id` | integer | Who marked them |

### `data_explorer_dashboard_tiles`

| Column | Type | Notes |
|---|---|---|
| `dashboard_id` | not null | Index with `position` |
| `query_id` | nullable | Null while waiting. May be negative (built-in reports). Cannot change once set |
| `import_request_id` | nullable | Set for tiles that needed approval |
| `title` | string(120), not null | |
| `params` | jsonb, not null, default `{}` | Strings keyed by declared parameter |
| `visualization` | integer enum | `table` 0, `number` 1, `bar` 2, `line` 3 |
| `size` | integer enum | `1x1` 0, `2x1` 1, `2x2` 2 |
| `position` | integer, not null | Contiguous from 0 |
| `embed_enabled` | boolean, not null, default false | |
| `embed_key` | string(64), unique, nullable | Generated when first enabled; replaceable |
| `created_by_id`, `updated_by_id` | integer, nullable | Records only; never used for access |
| `lock_version` | integer, not null, default 0 | |

Check: at least one of `query_id` and `import_request_id` is present.

### `data_explorer_tile_results`

| Column | Type | Notes |
|---|---|---|
| `tile_id` | not null, unique | |
| `source_digest` | string(64) | SHA-256 of query id and parameters that produced the rows |
| `columns` | jsonb | Array of `{name, render, oid}` |
| `preview_rows` | jsonb | First 100 rows |
| `rows` | jsonb | All rows, plain values, up to 2 MB |
| `row_count` | integer | |
| `refreshed_at` | datetime, nullable | Last success; null means "Not refreshed yet" |
| `last_attempted_at`, `claimed_at` | datetime | Indexes on both, for the refresh queue and rolling cap |
| `consecutive_failures` | integer, not null, default 0 | Drives back-off |
| `error_code` | integer enum, nullable | `invalid_params`, `needs_current_user`, `timeout`, `query_error`, `too_large` |
| `error_message` | text | Shown to admins only |

### `data_explorer_subscriptions`

| Column | Type | Notes |
|---|---|---|
| `dashboard_id` | not null | |
| `tile_id` | nullable | Null means the whole dashboard |
| `kind` | integer enum | `personal` 0, `team` 1 |
| `user_id` | nullable | Member (personal) or responsible manager (team) |
| `frequency` | integer enum | `daily`, `weekdays`, `weekly`, `monthly` |
| `weekday` | smallint, nullable | 0–6; required only when weekly |
| `delivery_minute` | smallint, not null | Minutes after local midnight, 0–1439 |
| `timezone` | string, not null | IANA name |
| `format` | integer enum | `table`, `csv`, `table_and_csv` |
| `skip_when_empty` | boolean, not null, default false | |
| `lock_version` | integer, not null, default 0 | |

Unique partial indexes for `personal`: `(user_id, dashboard_id)` where `tile_id` is null, and `(user_id, tile_id)` where it is not.

### `data_explorer_subscription_recipients`

| Column | Type | Notes |
|---|---|---|
| `subscription_id` | not null | |
| `user_id` | nullable | Account holder |
| `email` | string(513), nullable | Email-only; trimmed and lowercased |
| `status` | integer enum | See [transitions](#recipient) |
| `format` | integer enum, nullable | Null uses the subscription's |
| `delivery_minute`, `timezone` | nullable | Own time, both or neither |
| `manage_token` | string(64), unique, nullable | Null once removed |
| `added_by_user_id`, `added_by_recipient_id` | nullable | Who added this person |
| `invitation_sent_at`, `invitation_expires_at` | datetime, nullable | Colleague invitations; expiry is 7 days |
| `next_delivery_at` | datetime, nullable | Partial index where status is `active` |

Check: exactly one of `user_id` and `email`. Unique on `(subscription_id, user_id)` and `(subscription_id, email)`, including removed rows, which act as the "do not re-add" record.

### `data_explorer_deliveries`

| Column | Type | Notes |
|---|---|---|
| `recipient_id` | not null | |
| `occurrence_on` | date, not null | Local date; unique with `recipient_id` |
| `scheduled_for` | datetime, not null | |
| `status` | integer enum | `pending`, `sending`, `sent`, `skipped`, `failed` |
| `reason` | integer enum, nullable | `not_eligible`, `empty`, `too_late`, `email_disabled`, `send_error` |
| `attempts` | integer, not null, default 0 | |
| `post_id`, `email_log_id` | nullable | What was sent |

Kept 90 days. Contains no result data.

### `data_explorer_share_links`

| Column | Type | Notes |
|---|---|---|
| `tile_id` | not null | |
| `token_digest` | string(64), not null, unique | SHA-256; the token itself is not stored |
| `created_by_id` | nullable | Null (deleted account) means the link does not work |
| `expires_at` | datetime, nullable | Null means Never |
| `revoked_at`, `revoked_by_id` | nullable | |
| `view_count` | integer, not null, default 0 | Incremented in SQL on page views, not CSV downloads |

### `data_explorer_import_requests`

| Column | Type | Notes |
|---|---|---|
| `dashboard_id` | not null | |
| `requested_by_id` | integer, nullable | |
| `name`, `description`, `sql` | `sql` nullable | Written once, never updated |
| `declared_params` | jsonb | From the SQL when present |
| `sql_fingerprint` | string(64), not null | |
| `status` | integer enum | `pending`, `approved`, `rejected` |
| `decided_by_id`, `decided_at`, `query_id` | nullable | |

Unique on `(dashboard_id, sql_fingerprint, name)` while pending.

### `data_explorer_dashboard_visits`

`group_id`, `user_id`, `visited_on` (unique together) and `tile_views`. No timestamps.

## Validation

- **Title**: 1 to 120 characters after trimming.
- **Parameters** (`TileParameters`): keys must be declared; each value is cast with `Parameter#cast_to_ruby`. Any error, including the non-validation errors some list types raise for unknown names, becomes an error for that parameter. Empty values are allowed only for nullable parameters or those with a default. Checked on save and before every run.
- **Current-user parameters**: any `internal?` parameter disqualifies a report, even a nullable one (FR-013). A report edited to add one gives `needs_current_user`.
- **Visualization**: always saveable; the preview reports a mismatch. Number needs one row with a numeric value. Charts need a label column and a numeric column.
- **Tile count**: checked with the dashboard row locked.
- **Email limit**: the subscription row is locked, then `active`, `paused` and unexpired `invited` email recipients are counted.
- **Email address**: `EmailAddressValidator`. No response says whether it belongs to an account.
- **Schedule**: `TimezoneValidator`; weekday present only for weekly.
- **Personal subscription**: exactly one recipient, its own user.
- **Share expiry**: 7, 30, 90 days or never; 90 when not given.

## Access rules

`ReportDashboards::Access`, evaluated on current rows for every request and delivery.

| Name | True when |
|---|---|
| `enabled?` | Plugin and feature settings are on |
| `dashboard_available?` | `enabled?` and the group has at least one visible report |
| `can_view?(user)` | `dashboard_available?` and the user is a member or admin |
| `manager?(user)` | Active user who is an admin, a group owner, or has a designation matching their current membership row |
| `can_designate?(user)` | Admin or group owner |
| `shared_with_group?(tile)` | The query is not hidden and is shared with the dashboard's group |
| `can_see_result?(user, tile)` | `can_view?` and (`shared_with_group?`, or the query is visible and the user can open it) |
| `link_works?(link)` | `dashboard_available?`, not revoked or expired, `shared_with_group?`, creator is a `manager?` |
| `embed_works?(tile)` | `dashboard_available?`, embedding on, `shared_with_group?` |
| `deliverable?(recipient, tile)` | Account holder: active, not suspended, `can_see_result?`. Email-only: `shared_with_group?` and the subscription's user is a `manager?` |

A tile that fails `can_see_result?` is returned as a placeholder without title, report, parameters or result. Managers may move or remove it but not edit it.

## State transitions

### Tile (derived, not stored)

| State | Condition | Members see | Managers also see |
|---|---|---|---|
| `restricted` | Not allowed by `can_see_result?` | Neutral placeholder | Remove, move |
| `waiting` | Import request pending | "Waiting for admin approval" | Title, remove, move |
| `rejected` | Import request rejected | Neutral placeholder | "Not approved", remove, move |
| `not_refreshed` | No result matching the current digest | "Not refreshed yet" | Refresh now |
| `needs_attention` | `invalid_params` or `needs_current_user` | Last result, if any | Which parameter is wrong |
| `refresh_failed` | Other error after an attempt | Last result and "couldn't refresh" | Kind of failure; admins see the message |
| `ready` | Otherwise | Result and refresh time | |

### Recipient

```text
added by manager ─────────────────────────────► active ◄──► paused
added by colleague ──► invited ──(confirm)────► active
                          │
                          └──(7 days)──► row deleted
active | paused | invited ──(own action)──► unsubscribed
any ──(manager removes)──► removed   (manage_token cleared)
```

- `unsubscribed` and `removed` can be reactivated only by a manager, with a new manage link. A colleague's attempt is refused.
- Resuming, or changing the time, recomputes `next_delivery_at`.

### Delivery

`pending` → `sending` → `sent`, `skipped` or `failed`. `sending` → `pending` only after a failure that proves nothing was sent, at most 3 attempts.

### Import request

`pending` → `approved` or `rejected`, once, with the row locked. Deleted with its last waiting tile.

## Cleanup

| When | Effect |
|---|---|
| Tile removed or replaced by import | Its result, share links, tile subscriptions, recipients and deliveries are deleted; positions are closed up |
| Group destroyed | Dashboard and everything under it, designations and visits are deleted |
| User destroyed | Designations, personal subscriptions and their recipient rows are deleted; `user_id` and creator references are cleared, so their links and team email deliveries stop |
| Users merged | Rows move to the target user, dropping duplicates. Designations are not moved; the target needs their own membership and mark |
| Report hidden, unshared or purged | Nothing is deleted; the access rules stop it |
| Daily job | Removes orphaned designations, invitations more than 7 days old, and deliveries over 90 days old |

A lapsed invitation is deleted, so a colleague may be invited again; `unsubscribed` and `removed` rows are kept.
