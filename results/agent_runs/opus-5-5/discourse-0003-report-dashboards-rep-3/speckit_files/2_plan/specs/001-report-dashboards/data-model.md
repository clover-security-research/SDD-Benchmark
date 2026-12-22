# Data Model: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All tables belong to the Data Explorer plugin (`plugins/discourse-data-explorer/db/migrate/`), are prefixed `data_explorer_`, and their models live in the `DiscourseDataExplorer` namespace. Migrations follow `.skills/discourse-migration`:

- Only additive `create_table` and `add_index` calls; nothing is dropped or renamed.
- Seeding creates no application rows.
- Foreign keys follow existing plugin practice: integer columns plus indexes, with cleanup through `dependent:` or event handlers.
- Enums are integer columns mapped with Rails `enum`.

Timestamps (`created_at`, `updated_at`) are on every table and are omitted below.

## Entity overview

```text
Group 1───1 Dashboard 1───* Tile *───0..1 Query (existing, data_explorer_queries)
  │                          │  └──1 TileResult
  │                          ├──* ShareLink
  │                          └──0..1 ReviewableDashboardReport (core reviewables table)
  ├──* ReportManager ──1 User
  └── Dashboard 1───* Subscription 1───* SubscriptionRecipient ──0..1 User
                       └──0..1 Tile (tile subscription) / NULL (whole dashboard)
```

---

## Dashboard — `data_explorer_dashboards`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | bigint | PK | |
| group_id | integer | NOT NULL, unique index | One per group (Key Entities) |

- The dashboard is created lazily, through `Dashboard.find_or_create_by!(group_id:)`, on the first manager write or import.
- A group with no row and at least one report shows the empty dashboard (FR-002).
- The layout is the set of `(position, size)` on its tiles. No separate layout blob is stored, so layout and tiles cannot drift apart.
- Relationships: `belongs_to :group`, `has_many :tiles, -> { order(:position) }, dependent: :destroy` and `has_many :subscriptions, dependent: :destroy`.

## ReportManager — `data_explorer_report_managers`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | bigint | PK | |
| group_id | integer | NOT NULL | |
| user_id | integer | NOT NULL | |
| appointed_by_id | integer | NOT NULL | Owner or admin who marked them |

- **Indexes**: unique `(group_id, user_id)` and `(user_id)`.
- **Validation**: When a row is created, the user must be a member of the group (FR-004, US7-AS3). The appointer must be an admin or a group owner (US7-AS2).
- **Lifecycle**: The row is deleted when the user leaves the group (`:user_removed_from_group`) or when they are unmarked. Owners never get a row, because they are managers implicitly and cannot be unmarked.

## Tile — `data_explorer_dashboard_tiles`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | bigint | PK | Never exposed in public URLs |
| dashboard_id | bigint | NOT NULL, index | |
| query_id | bigint | NULL, index | NULL only while `awaiting_review` |
| title | string(120) | NOT NULL | FR-006 |
| visualization | integer | NOT NULL | enum: `table: 0, number: 1, bar: 2, line: 3` |
| size | integer | NOT NULL, default 0 | enum: `one_by_one: 0, two_by_one: 1, two_by_two: 2` |
| position | integer | NOT NULL | 0-based, dense, unique per dashboard after each layout save |
| params | jsonb | NOT NULL, default `{}` | Saved parameter values (raw strings, keyed by identifier) |
| state | integer | NOT NULL, default 0 | enum: `live: 0, awaiting_review: 1` |
| refresh_user_id | integer | NULL | Last saver; the identity used for refresh (FR-016) |
| embed_enabled | boolean | NOT NULL, default false | |
| embed_key | string | NULL, unique index | 256-bit urlsafe token, created on first enable |
| embed_enabled_by_id | integer | NULL | Whose manager status keeps the embed alive (FR-021) |

### Validation (on save and on import)

- `title`: present, 1–120 characters after strip.
- The dashboard's tile count is at most `SiteSetting.data_explorer_dashboard_max_tiles` (FR-007, edge case "Tile limit reached").
- **When `live`**:
  - `query_id` is present.
  - The query is not hidden.
  - A `QueryGroup(query_id, dashboard.group_id)` row exists (FR-008).
  - The query has no `current_user_id` parameter (FR-009).
  - `query.cast_params(params)` succeeds. Each failure maps to `errors.add(:params, identifier: ..., message: ...)` so the UI can point at the offending field (US1-AS3, FR-010).
  - `params` keys not declared by the report are dropped.
- **When `awaiting_review`**: `query_id` is NULL, and a pending `ReviewableDashboardReport` targets the tile.

### State transitions

```text
          (import, non-admin, missing report)
 [none] ──────────────────────────────────▶ awaiting_review
   │                                          │       │
   │ (create / import attach / admin import)  │approve│reject
   ▼                                          ▼       ▼
  live ◀──────────────────────────────────────┘    [destroyed]
   │ (remove / import replace)
   ▼
[destroyed]  — cascades TileResult, ShareLinks, tile-scoped Subscriptions
```

### Derived predicates (evaluated at use time, never stored; see research R4)

- `available?`:
  - `Dashboards.enabled?`
  - `live?`
  - `query.present? && !query.hidden`
  - `QueryGroup.exists?(query_id:, group_id: dashboard.group_id)`
- `refreshable?`:
  - `available?`
  - `refresh_user` is present and active (not suspended or staged)
  - `ReportManagers.manager?(refresh_user, group)`, which is true for admins
  - `!query.params.any?(&:internal?)`
- `needs_resave?`: `available? && !refreshable?`. Shown to managers as "Needs a report manager to re-save" (edge case "Tile creator loses access").
- `embeddable?`:
  - `embed_enabled`
  - `available?`
  - `EmbeddableHost.exists?`
  - `ReportManagers.manager?(embed_enabled_by, group)`
- `visible_to?(user)`:
  - `available?`
  - plus `user.admin?` or group membership.

  Admins also see unavailable tiles, flagged, so they can fix them. Non-admins never see them (FR-019).

## TileResult — `data_explorer_tile_results`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | bigint | PK | |
| tile_id | bigint | NOT NULL, unique index | |
| payload | jsonb | NULL | Same shape as `ResultFormatConverter` `:json` (columns, rows, colrender, relations) |
| row_count | integer | NOT NULL, default 0 | Full row count of the stored payload |
| truncated | boolean | NOT NULL, default false | True when the row or byte cap applied (research R5) |
| refreshed_at | datetime | NULL, index | Last **successful** refresh |
| last_attempt_at | datetime | NULL | |
| last_error | text | NULL | Formatted with `QueryErrorFormatter`, shown to managers only |
| last_error_at | datetime | NULL | |
| duration_ms | integer | NULL | |

- **Rules**:
  - A successful refresh replaces `payload` and sets `refreshed_at`, clearing `last_error`.
  - A failure only sets `last_error`, `last_error_at` and `last_attempt_at` (FR-018).
- **Deletion**: Deleted with its tile. Its payload is also cleared when the query is un-shared, hidden or destroyed (housekeeping, R4).
- **Read rules**: The payload is never served when `!tile.available?`.

## Subscription — `data_explorer_dashboard_subscriptions`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | bigint | PK | |
| dashboard_id | bigint | NOT NULL, index | |
| tile_id | bigint | NULL, index | NULL means the whole dashboard |
| owner_id | integer | NOT NULL, index | Creator, or the manager who took ownership (FR-031) |
| personal | boolean | NOT NULL, default false | True for member self-subscriptions (FR-023) |
| frequency | integer | NOT NULL | enum: `daily: 0, weekdays: 1, weekly: 2, monthly: 3` |
| day_of_week | integer | NULL | 0=Sunday…6=Saturday; required when `weekly` |
| day_of_month | integer | NULL | 1–28; required when `monthly` |
| time_of_day | integer | NOT NULL | Minutes after midnight, 0–1439 (default for recipients) |
| timezone | string | NOT NULL | IANA name, `TimezoneValidator` |
| title | string(120) | NOT NULL | Snapshot of the dashboard or tile title for subject and manage page; refreshed on tile rename |
| skip_when_empty | boolean | NOT NULL, default false | |

### Indexes and validation

- **Unique index**: partial unique index on `(owner_id, dashboard_id, COALESCE(tile_id, 0)) WHERE personal`. This gives at most one self-subscription per tile and one per dashboard (edge case "Same person subscribed twice").
- **Validation**:
  - `personal` subscriptions have exactly one recipient, which is the owner's account.
  - Non-personal subscriptions require the owner to be a manager when they are created (US3-AS7).
- **Next run time**: A subscription's next run time (Key Entities) is derived as `MIN(recipients.next_run_at)` over active recipients. It is displayed per recipient in that recipient's timezone (US2-AS1).

## SubscriptionRecipient — `data_explorer_subscription_recipients`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | bigint | PK | |
| subscription_id | bigint | NOT NULL, index | |
| user_id | integer | NULL | Exactly one of `user_id`/`email` (CHECK constraint) |
| email | string | NULL | Normalised lower-case; validated with `EmailAddressValidator` |
| format | integer | NOT NULL, default 0 | enum: `table: 0, csv: 1, table_and_csv: 2` |
| paused | boolean | NOT NULL, default false | |
| paused_reason | integer | NULL | enum: `recipient: 0, bounced: 1` |
| time_of_day | integer | NULL | Personal override (spec decision "Recipient time changes") |
| timezone | string | NULL | Personal override |
| added_via | integer | NOT NULL | enum: `self: 0, manager: 1, colleague: 2` |
| added_by_id | integer | NULL | Manager who added; NULL for self or colleague |
| added_by_recipient_id | bigint | NULL | Recipient who used **Add a colleague** |
| manage_token | string | NOT NULL, unique index | 256-bit urlsafe token (FR-027) |
| next_run_at | datetime | NOT NULL, index | Effective next delivery (UTC) |
| last_delivered_at | datetime | NULL | |
| last_success_at | datetime | NULL | Used for the bounce window (R9) |

### Indexes

- Unique `(subscription_id, user_id) WHERE user_id IS NOT NULL`.
- Unique `(subscription_id, email) WHERE email IS NOT NULL`. A manager adding an existing recipient is therefore a no-op.
- `(next_run_at) WHERE NOT paused`, for the delivery scan.

### Validation

- Email-only recipients per subscription are at most `SiteSetting.data_explorer_dashboard_max_email_recipients`. This applies to both managers and colleagues (US3-AS2, FR-024, FR-028).
- Account recipients must be group members when added.
- The email must not belong to a staged or suspended account. If the email matches an existing active user, it is stored as `user_id`, so they receive PMs.

### Effective schedule

- The effective time of day is `time_of_day || subscription.time_of_day`, and the effective timezone is `timezone || subscription.timezone`.
- `next_run_at` is recomputed with `DeliverySchedule` on create, after each delivery claim, on resume, and on any schedule change.

### `deliverable?` (evaluated at delivery time)

- `Dashboards.enabled? && !paused`.
- **Account recipient**: the user is active and not suspended, and is a group member or an admin (FR-020).
- **Email-only recipient**: the subscription owner is a current manager or an admin (FR-021, spec decision "External recipients vs G5"), and the address is not suppressed or bounced (R9).

### Lifecycle

- Unsubscribe or removal deletes the row, which kills the manage token (FR-027).
- When the last recipient of a non-personal subscription is removed, the subscription stays so managers can add more. A personal subscription is deleted with its recipient.

## ShareLink — `data_explorer_share_links`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | bigint | PK | |
| tile_id | bigint | NOT NULL, index | |
| token | string | NOT NULL, unique index | 256-bit urlsafe token |
| created_by_id | integer | NOT NULL | |
| expires_at | datetime | NULL | NULL means Never; otherwise now + 7, 30 or 90 days (default 90) |
| revoked_at | datetime | NULL | |
| revoked_by_id | integer | NULL | |
| view_count | integer | NOT NULL, default 0 | Incremented with `update_counters` (FR-035) |
| last_viewed_at | datetime | NULL | |

- **`usable?`**:
  - `revoked_at.nil?`
  - `expires_at.nil? || expires_at.future?`
  - `tile.available?`
  - `ReportManagers.manager?(created_by, group)` (FR-034)
- **Lifecycle**: Destroyed with the tile. Revocation is a soft state, kept for the Sharing panel history.

## ReviewableDashboardReport — core `reviewables` table (STI)

- `type`: `DiscourseDataExplorer::ReviewableDashboardReport`.
- `target`: the pending Tile (`target_type: "DiscourseDataExplorer::Tile"`).
- `created_by`: the importer.
- `topic`: none.
- `payload`: `{ "name", "description", "sql", "group_id", "dashboard_id" }`.
- `reviewable_by_moderator`: false, so only admins review it (FR-043).
- **Actions**:
  - `approve_report` creates the query (owned by the approving admin, tagged `imported-dashboard`, shared with the group), sets the tile to `live` with `refresh_user_id = admin`, and enqueues a refresh.
  - `reject_report` destroys the tile.
- **Lifecycle**: If the tile is deleted first (import replaced, tile removed), the reviewable is auto-rejected by a `before_destroy` hook on Tile.

## GroupHistory entries — core `group_histories` table

These are plugin-registered actions (research R15) with `group_id`, `acting_user_id` (the system user for colleague additions), an optional `target_user_id`, `subject` (for example the tile ID) and `new_value` / `prev_value` (titles, emails, expiry). They are append-only and no new table is needed.

## Site settings — `plugins/discourse-data-explorer/config/settings.yml`

| Setting | Type | Default | Notes |
|---|---|---|---|
| `data_explorer_dashboards_enabled` | bool | false | `client: true`; FR-001 |
| `data_explorer_dashboard_max_tiles` | integer | 24 | min 1, max 100; `client: true`; FR-007 |
| `data_explorer_dashboard_max_email_recipients` | integer | 10 | min 0, max 100; FR-024 |
| `data_explorer_dashboard_refresh_cap` | integer | 200 | `hidden: true`; tiles per site per 15 min; FR-015 |

Constants (not settings):

- `IMPORT_MAX_BYTES = 1.megabyte`
- `IMPORT_VERSION = 1`
- `STALE_AFTER = 15.minutes`
- `DELIVERY_TABLE_ROWS = 100`
- `DASHBOARD_TILE_ROWS = 100`

## Requirement → entity traceability

| Requirement | Entity / rule |
|---|---|
| FR-003/004 | ReportManager, `ReportManagers.manager?` |
| FR-006–010 | Tile validation |
| FR-014–018 | TileResult, `refreshable?` |
| FR-019–022 | Derived predicates on Tile, ShareLink, Recipient |
| FR-023–031 | Subscription, SubscriptionRecipient |
| FR-032–035 | ShareLink |
| FR-036–039 | Tile `embed_*`, `embeddable?` |
| FR-040–045 | Tile `state`, ReviewableDashboardReport |
| FR-046 | GroupHistory plugin actions |
