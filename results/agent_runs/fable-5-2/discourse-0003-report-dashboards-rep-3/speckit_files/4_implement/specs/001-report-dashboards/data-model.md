# Data Model: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new, owned by the Data Explorer plugin, and prefixed `data_explorer_`. Existing tables (`data_explorer_queries`, `data_explorer_query_groups`, `groups`, `group_users`, `users`) are read, never altered. Every table has `created_at` / `updated_at`. Models live in `DiscourseDataExplorer`. Write migrations with the `.skills/discourse-migration` skill.

```text
Group 1───1 Dashboard 1───* DashboardTile *───1 Query (existing; null while waiting)
                │                 │ 1───0..1 TileResult
                │                 │ 1───0..1 TileEmbed
                │                 │ 1───*    ShareLink
                │                 │ *───0..1 ReportProposal
                │                 └ 1───*    Subscription (tile target)
                └ 1───* Subscription (dashboard target) 1───* SubscriptionRecipient
Group 1───* ReportManager *───1 User
Group 1───* ReportProposal
```

---

## Dashboard — `data_explorer_dashboards`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | integer, not null | unique index |

- One per group, created lazily by the first write (tile, subscription, import). A group without a row is read as an empty dashboard.
- Removed with everything below it when the group is destroyed (`group_destroyed` event).

## ReportManager — `data_explorer_report_managers`

| Column | Type | Notes |
|---|---|---|
| `group_id` | integer, not null | |
| `user_id` | integer, not null | |
| `created_by_id` | integer, not null | owner or admin who marked them |

- Unique index `(group_id, user_id)`; index on `user_id`.
- **Validation**: the user must be a current member of the group; group owners are managers without a row (marking an owner is a no-op success).
- **Lifecycle**: deleted when the user leaves the group (FR-003), is destroyed or anonymised.

## DashboardTile — `data_explorer_dashboard_tiles`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dashboard_id` | bigint, not null | index `(dashboard_id, position)` |
| `query_id` | bigint, null | the report; null only while `waiting_for_report` / `declined`; index |
| `report_proposal_id` | bigint, null | set while waiting / declined; index |
| `title` | string(120), not null | plain text |
| `visualization` | integer, not null | enum: `table` 0, `number` 1, `bar` 2, `line` 3 |
| `size` | integer, not null | enum: `1x1` 0, `2x1` 1, `2x2` 2 |
| `params` | jsonb, not null, default `{}` | identifier → string value |
| `position` | integer, not null | order on the dashboard |
| `state` | integer, not null, default 0 | enum: `active` 0, `waiting_for_report` 1, `declined` 2 |
| `created_by_id` | integer, not null | FR-019 |
| `updated_by_id` | integer, not null | FR-019 |

**Validation**

- `title` present, ≤ 120 characters.
- Tile count per dashboard ≤ `data_explorer_dashboard_max_tiles` (checked in the service inside the transaction, with a row lock on the dashboard).
- `active` tiles: report exists, not hidden, and is either shared with the dashboard's group or openable by the acting manager (FR-011); report has no `current_user_id` parameter; `params` pass `TileParams.validate`.
- `waiting_for_report` tiles: `params` validated against the declarations parsed from the proposal's SQL text.

**Derived, not stored**

- `group_shared?` — the report is currently shared with the dashboard's group. When false on an active tile whose report still exists and is visible, the tile is an "other reports" tile (FR-012): restricted per viewer and ineligible for links, embeds and external delivery.
- `definition_digest` — SHA-256 of report SQL + canonical JSON of `params`.

**State transitions**

```text
(create/edit)            ──► active
(import, no match)       ──► waiting_for_report ──approve──► active
                                               └─reject───► declined
active/declined          ──destroy──► (row deleted; result, links, embed, tile subscriptions deleted)
```

Editing `query_id` or `params` deletes the stored result (tile shows "Waiting for first refresh") and enqueues a refresh. Editing title, size, visualization or position keeps the result, links and embed (FR-041).

## TileResult — `data_explorer_tile_results`

| Column | Type | Notes |
|---|---|---|
| `tile_id` | bigint, not null | unique index |
| `status` | integer, not null | enum: `ok` 0, `failed` 1, `needs_attention` 2 |
| `columns` | jsonb, null | array of column names |
| `column_types` | jsonb, null | array of PostgreSQL type ids, same order |
| `rows` | jsonb, null | array of arrays of strings / nulls |
| `row_count` | integer, not null, default 0 | |
| `definition_digest` | string(64), null | digest the rows were produced from |
| `refreshed_at` | datetime, null | time of the last **successful** refresh (FR-017, FR-024); index (for "oldest first") |
| `last_attempt_at` | datetime, not null | |
| `error_message` | text, null | managers and admins only |
| `duration_ms` | integer, null | |

- One row per tile, replaced on refresh. Serialized size ≤ 2 MB, otherwise the refresh is recorded as failed.
- Contains no detail cards and no per-viewer data.
- Deleted when: the tile is deleted (FR-050); the tile's report or parameters change; the tile is found unavailable (R4); status is `failed` and `refreshed_at` is older than 24 hours (daily clean-up; also enforced live).

## TileEmbed — `data_explorer_tile_embeds`

| Column | Type | Notes |
|---|---|---|
| `tile_id` | bigint, not null | unique index — at most one embed per tile |
| `code_nonce` | string, not null | random; input to the derived code |
| `code_digest` | string(64), not null | unique index; lookup key |
| `created_by_id` | integer, not null | owner for FR-049 |
| `suspended_at` | datetime, null | |

- Row exists ⇔ Allow embedding is on. Turning it off deletes the row; turning it on creates a new row and therefore a new code (FR-046).
- **Create rules**: tile is `active` and `group_shared?`; at least one `EmbeddableHost` exists; acknowledgement given.

## ShareLink — `data_explorer_share_links`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `tile_id` | bigint, not null | index |
| `code_nonce` | string, not null | |
| `code_digest` | string(64), not null | unique index |
| `created_by_id` | integer, not null | owner for FR-049; index |
| `expires_at` | datetime, null | null = never |
| `revoked_at` | datetime, null | irreversible (FR-043) |
| `revoked_by_id` | integer, null | |
| `suspended_at` | datetime, null | |
| `view_count` | integer, not null, default 0 | incremented atomically on each successful page view |
| `last_viewed_at` | datetime, null | |

- **Create rules**: tile `active` and `group_shared?`; `expires_in_days` ∈ {7, 30, 90, null}; acknowledgement given.
- **Serves** only when: not revoked, not expired, not suspended, creator standing is active, and `TileAccess` is `ok` for the Outside audience.
- Revoked and expired rows are kept for the listing; all rows go with the tile.

## Subscription — `data_explorer_subscriptions`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dashboard_id` | bigint, not null | index |
| `tile_id` | bigint, null | null = whole dashboard; index |
| `created_by_id` | integer, not null | index |
| `team` | boolean, not null, default false | false = self-subscription (exactly one recipient, the creator) |
| `frequency` | integer, not null | enum: `daily` 0, `weekdays` 1, `weekly` 2, `monthly` 3 |
| `weekday` | integer, null | 0–6; required when `weekly` |
| `minute_of_day` | integer, not null | 0–1439, local time |
| `timezone` | string, not null | IANA name known to `ActiveSupport::TimeZone` / TZInfo |
| `skip_empty` | boolean, not null, default false | |
| `suspended_at` | datetime, null | team subscriptions only (FR-049) |

- **Validation**: creator is a group member (self) or manager/admin (team); a tile target belongs to the dashboard; one self-subscription per user per target.
- **Lifecycle**: deleted with its tile (tile target), with its dashboard, on import (all subscriptions of the dashboard), when its last recipient is removed, or — for a self-subscription — when the creator leaves the group.

## SubscriptionRecipient — `data_explorer_subscription_recipients`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `subscription_id` | bigint, not null | |
| `user_id` | integer, null | account recipient |
| `email` | string, null | external recipient, stored lower-cased |
| `format` | integer, not null | enum: `table` 0, `csv` 1, `table_csv` 2 |
| `minute_of_day` | integer, null | recipient's own time; null = subscription's (spec D5) |
| `paused_at` | datetime, null | |
| `pause_reason` | integer, null | enum: `self` 0, `bounces` 1 |
| `added_via` | integer, not null | enum: `self` 0, `manager` 1, `colleague` 2 |
| `added_by_user_id` | integer, null | |
| `added_by_recipient_id` | bigint, null | for colleagues; kept as a number even if that recipient later leaves |
| `confirmed_at` | datetime, null | null = pending colleague |
| `confirm_code_digest` | string(64), null | unique where not null; cleared on confirmation |
| `confirmation_expires_at` | datetime, null | invite time + 7 days |
| `code_nonce` | string, not null | manage code input |
| `code_digest` | string(64), not null | unique index |
| `next_delivery_at` | datetime, null | UTC; null while paused or pending; partial index where not null |
| `last_delivered_at` | datetime, null | |
| `bounce_count` | integer, not null, default 0 | |

- Check constraint: exactly one of `user_id`, `email` is set.
- Unique indexes: `(subscription_id, user_id)` where `user_id` is not null; `(subscription_id, email)` where `email` is not null.
- **Validation**: account recipients are current group members (FR-026); email passes the site's address validation and is not screened; external rows per subscription (confirmed + pending) ≤ `data_explorer_subscription_max_external_recipients`; external recipients only on team subscriptions.
- **Delivers** only when confirmed, not paused, the subscription is not suspended and — for accounts — the user is still a member with an active, non-suspended account.
- **Lifecycle**: the row is deleted on unsubscribe, removal, loss of membership, account destruction/anonymisation, lapse of a pending invite, or the end of the subscription. Deleting the row is what kills the manage link (FR-037).

## ReportProposal — `data_explorer_report_proposals`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | integer, not null | index `(group_id, status)` |
| `proposed_by_id` | integer, not null | |
| `name` | string(255), not null | plain text |
| `description` | text, null | ≤ 10 000 characters |
| `sql` | text, not null | ≤ 100 000 characters; stored, never executed |
| `sql_digest` | string(64), not null | of normalised SQL |
| `status` | integer, not null, default 0 | enum: `pending` 0, `approved` 1, `rejected` 2 |
| `decided_by_id` | integer, null | admin |
| `decided_at` | datetime, null | |
| `query_id` | bigint, null | report created or attached on approval |

- Rows are immutable after creation except for the decision columns.
- Pending proposals are deduplicated per group on `(name, sql_digest)`.

```text
pending ──approve (admin)──► approved   → report created via CreateQuery (owner: approving admin,
                                           tag imported-dashboard, shared with group); tiles → active
        └─reject (admin)───► rejected   → tiles → declined
```

---

## Existing entities used

- **Query** (`data_explorer_queries`) and **QueryGroup** (`data_explorer_query_groups`): read through `Query.for_group(group)`, `query.groups`, `query.params`. Not modified. New reports are created only by `CreateQuery`.
- **Group / GroupUser**: membership and `owner` flag.
- **GroupHistory**: activity log rows (research R16).
- **EmbeddableHost**: allowed framing hosts.
- **EmailLog**: written by `Email::Sender` for external deliveries and colleague confirmations.

## Audience (value object, not stored)

| Audience | Built from | Card visibility | "Other reports" tiles | Sees error text |
|---|---|---|---|---|
| `Member(user)` | signed-in group member or admin | the user's guardian | only if the user can open the report | managers and admins only |
| `ExternalRecipient` | email recipient | anonymous, public-only | never | no |
| `Outside` | share link / embed visitor | anonymous, public-only | never | no |
