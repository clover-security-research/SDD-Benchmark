# Research: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each entry records a decision, why it was made, and the alternatives considered. No reviewer was available, so every open point was decided here and should be reviewed with the Data Explorer maintainer.

Paths are relative to the repository root. `DE/` stands for `plugins/discourse-data-explorer/`.

---

## R1. Where the feature lives and how it is gated

- **Decision**: Build everything inside the bundled Data Explorer plugin (`DE/`). Gate it with a new site setting, `data_explorer_dashboards_enabled` (default `false`, `client: true`). Add a `DiscourseDataExplorer::Dashboards.enabled?` helper that is true only when both `data_explorer_enabled` and the new setting are on. Every new controller, job and event handler checks this helper first. Public pages return 404 when it is false. Jobs return early and do **not** advance `next_run_at`, so deliveries resume on schedule when the setting is turned back on (FR-001, edge case "Feature setting turned off").
- **Rationale**: The spec says the feature ships in the bundled plugin, off by default. `requires_plugin PLUGIN_NAME` already covers `data_explorer_enabled`.
- **Alternatives**: A separate plugin was rejected because it would duplicate the query runner, guardians and result rendering. An upcoming-change flag was rejected because the spec asks for a normal site setting.

## R2. API style: classic controllers rather than JSON:API Kit resources

- **Decision**: New authenticated endpoints are classic Rails controllers under `/g/:group_name/reports/...`, next to the existing `group_reports_*` actions. They use `Service::Base` services and ActiveModel serializers. No `JsonApiKit::Resource` is added and the Kit is not changed.
- **Rationale**: The group reports surface already uses classic controllers. Several dashboard operations are commands rather than CRUD on a resource: refresh now, import preview and confirm, take ownership, toggle embedding with acknowledgement. Tokenised public pages are server-rendered HTML. `CLAUDE.md` forbids Kit changes without approval from the listed owner, and nothing here needs one.
- **Alternatives**: Exposing tiles and subscriptions as Kit resources under `/api/data-explorer/...` was rejected. It would need per-group scoping and custom actions that the current Kit API does not express cleanly, and pursuing that would block the feature on `@discourse/dev-xp` coordination. This can be revisited if the Kit gains nested and command endpoints.
- **Consequence**: Frontend code uses `ajax` in routes and controllers, like the existing `group/reports` routes. No WarpDrive model is added, so the WarpDrive and model-types rules do not apply. `QueryResource` output is unchanged, so `model-types.ts` needs no update.

## R3. Who is a report manager

- **Decision**: Add a new table, `data_explorer_report_managers (group_id, user_id, appointed_by_id)`. `DiscourseDataExplorer::ReportManagers.manager?(user, group)` returns true for admins, group owners (`GroupUser.owner`) and members with a row. Membership is always rechecked, so a stale row for a non-member is never honoured. A `:user_removed_from_group` event handler deletes the user's row and writes an audit entry.
- **Rationale**: FR-003 and FR-004. Owners are always managers and cannot be unmarked (spec "Other assumptions"). Recomputing at use time means losing ownership also removes the role, even though core fires no event for owner removal.
- **Alternatives**: A column on `group_users` was rejected because it is a core table and would be a plugin concern stored in core. Group custom fields were rejected because they cannot be indexed per user and lose the appointer.

## R4. Access removal: compute at use time instead of cascading

- **Decision**: Every read path evaluates the access predicates (data model §Derived predicates) at the moment of use:
  - `Tile#available?`: the setting is on, the tile is `live`, the query is not hidden, and a `QueryGroup(query, group)` row exists.
  - `Tile#refreshable?`: the tile is available, its refresh user is still an admin or a manager of the group, and the report has no `current_user_id` parameter.
  - `ShareLink#usable?`: not revoked, not expired, the tile is available, and the creator is still an admin or a manager.
  - `Tile#embeddable?`: embedding is enabled, `EmbeddableHost.exists?`, the tile is available, and the user who enabled embedding is still an admin or a manager.
  - For deliveries, `Recipient#deliverable?` rechecks the recipient's membership, or for email-only recipients the subscription owner's manager status.

  Event handlers (`:user_removed_from_group`, report manager unmarked, query un-shared, hidden or destroyed) also persist the effect. They turn off `embed_enabled`, write audit entries and delete stored tile results. They are housekeeping only; correctness does not depend on them.
- **Rationale**: FR-019 to FR-022 and SC-007 ("within one minute", "at once, not at the next refresh"). Core has no event for losing ownership, and query un-sharing goes through several code paths: services, MCP tools and the JSON:API relationship controllers. A predicate cannot be missed by one of those paths.
- **Alternatives**: Relying only on event cascades was rejected because it is fragile and misses owner demotion and direct SQL changes. A materialised "access snapshot" was rejected because it adds a consistency problem.
- **Cost**: The dashboard endpoint loads tiles, queries and the group's `query_groups` in three queries. Manager status for the distinct creators is one `pluck`. This keeps SC-001 achievable.

## R5. Storing tile results

- **Decision**: A new table, `data_explorer_tile_results`, holds one row per tile. The result is stored as `jsonb`: columns, rows, colrender and relations. Rows are capped at `data_explorer_query_result_limit` (default 1000) and the payload at 1 MB; beyond that the result is truncated and `truncated = true`. The table also stores `refreshed_at` (last success), `last_attempt_at`, `last_error` and `last_error_at`. A failed refresh never overwrites `payload` (FR-018).
- **Rationale**: Stored results are the source of truth for dashboards, share pages, embeds, CSVs and deliveries (FR-014). They must survive Redis eviction. The existing `QueryResultCache` has a 24 h TTL, keeps 50 entries per query and is keyed per user, so it is unsuitable. A separate table keeps the tile list query narrow.
- **Alternatives**: Redis (`QueryResultCache`) was rejected because it is volatile and per-viewer. A result column on the tiles table was rejected because it bloats every tile read and layout update.
- **Result shape**: The same JSON that `ResultFormatConverter.convert(:json, ...)` produces today. This lets the existing `QueryResult` / `query-row-content` / `result-types/*` components render it unchanged (FR-012).

## R6. Running tiles as their creator

- **Decision**: `DashboardTileRefresher` calls `DataExplorer.run_query(query, tile.params, current_user: tile.refresh_user)`. It inherits the existing read-only transaction, timeout and result limit. It then calls `ResultFormatConverter.convert(:json, result, current_user: tile.refresh_user)`, so relation cards are filtered by the refresh user's guardian. Reports with a `current_user_id` parameter are rejected when a tile is saved and when it is refreshed (FR-009). Saving or editing a tile makes the saver its `refresh_user_id` (FR-016).
- **Rationale**: This matches the spec decision "Running tiles as the creator". It reuses the existing execution limits (spec assumption) without new SQL paths.
- **Public surfaces**: Share pages, embeds and external emails render the stored `rows` and `columns` as plain text only. The `relations` payload (post excerpts, user cards and so on) is stripped. Relation cards can include data beyond the report's columns, and these viewers are not entitled to it. Account PMs use labels from `relations` the way `ResultToMarkdown` already does.

## R7. Background refresh scheduling

- **Decision**:
  - `Jobs::DataExplorer::EnqueueDashboardTileRefreshes` is a scheduled job that runs every 5 minutes.
    - It selects refreshable tiles whose `refreshed_at` is null or more than 15 minutes old, oldest first (`NULLS FIRST`).
    - It takes at most `ceil(data_explorer_dashboard_refresh_cap / 3)` per run (default cap 200, so about 67 per 5 minutes and 200 per 15 minutes).
    - It enqueues one `Jobs::DataExplorer::RefreshDashboardTile` per tile on the `low` queue.
  - `RefreshDashboardTile` takes a `DistributedMutex` per tile, rechecks `refreshable?` and staleness, then runs the query.
  - Sites over the cap are naturally staggered, because the oldest results go first in each window.
  - Non-refreshable tiles are skipped and are not counted towards the cap.
- **Rationale**: FR-015 and SC-002. Small batches keep refresh load even across the window and avoid a thundering herd at the start of each cycle. The 10 s statement timeout × 67 jobs spread over Sidekiq workers is acceptable.
- **Refresh now**: `RefreshDashboardTile` is enqueued with `force: true`. The once-per-minute limit is enforced with `RateLimiter.new(nil, "de-tile-refresh-#{tile.id}", 1, 1.minute)`. When it is exceeded, the endpoint answers `429` with `time_left`, which the UI shows as "can be refreshed again in under a minute" (US1-AS5). The endpoint returns `202 Accepted`. The UI polls the tile endpoint, or receives a MessageBus message on `/data-explorer/dashboards/:group_id` that is restricted to group members and admins, and updates the tile when the new result lands.
- **Alternatives**: Refreshing every 15 minutes in one job was rejected because of bursts. Refreshing on view was rejected because FR-014 forbids it.

## R8. Subscription schedule maths (frequency, timezone, DST)

- **Decision**:
  - The frequency, plus `day_of_week` (weekly) or `day_of_month` (monthly, 1–28), lives on the subscription. Each recipient row stores an effective `time_of_day` (minutes since midnight) and `timezone`, copied from the subscription defaults unless the recipient overrides them (spec decision "Recipient time changes").
  - Each recipient row stores its own `next_run_at` (UTC), computed by a pure `DiscourseDataExplorer::DeliverySchedule.next_run_at(frequency:, day_of_week:, day_of_month:, minutes:, timezone:, after:)`:
    1. Walk local calendar days in `ActiveSupport::TimeZone[timezone]` from `after` until a day matches the frequency: daily is every day, weekday is Mon–Fri local, weekly matches `day_of_week`, monthly matches `day_of_month`.
    2. Build the local wall time.
       - **Nonexistent** (spring-forward gap): use the first valid instant after the gap. For example 02:30 becomes 03:00 local.
       - **Ambiguous** (fall-back): use the first occurrence only. The next computation starts strictly after the delivered instant, and the second occurrence of the same wall time has the same local date, so it can never be chosen again.
  - `Jobs::DataExplorer::EnqueueDashboardDeliveries` runs **every minute**. It claims due recipients with `UPDATE ... SET next_run_at = <next> ... WHERE next_run_at <= now() RETURNING`, in batches, and enqueues one `Jobs::DataExplorer::DeliverDashboardSubscription` per (subscription, due recipients) group. Advancing `next_run_at` before delivery makes it at most once. A crash loses that one delivery rather than sending a duplicate.
- **Rationale**: Edge cases "Daylight saving changes" and "Monthly on a day the month doesn't have". SC-006 is 99% within 10 minutes, so a one-minute tick leaves ample room.
- **Validation**: `TimezoneValidator` (core, `lib/validators/timezone_validator.rb`). `day_of_month` must be in `1..28`, `day_of_week` in `0..6`, and `time_of_day` in `0..1439`.
- **Alternatives**: Reusing discourse-automation's `recurring` trigger was rejected. Automation is optional, has no per-recipient time override, and its scheduler is not timezone-per-recipient.

## R9. Delivery channels, email hygiene and unsubscribe

- **Account recipients**: A PM from `Discourse.system_user` via `PostCreator`, with `target_usernames: [recipient]` and `skip_validations: true`, the same as the recurring-result automation. One PM per recipient, because each footer carries a personal manage link.
- **Email-only recipients**: A new `DiscourseDataExplorer::DashboardMailer < ActionMailer::Base`, using `build_email` and the `email_template` layout, sent through `Email::Sender.new(message, :data_explorer_dashboard, nil, to_address: email).send`. `Email::Sender` writes `EmailLog` rows with `to_address` and `email_type` (FR-047). It also sets a VERP bounce key, so bounces mark `EmailLog.bounced`.
- **Suppression and bounces (FR-030)**: Before sending, skip and record if any of these hold:
  - `ScreenedEmail.should_block?(email)` is true.
  - The address belongs to a user whose `UserEmail` bounce score is over `bounce_score_threshold`.
  - `EmailLog.where(to_address: email, bounced: true).where("created_at > ?", recipient.last_success_at || recipient.created_at).count >= 3`.

  In the third case the recipient is also set to `paused_reason: bounced`, which managers see (edge case "Delivery to an email address that bounces").
- **Unsubscribe header**: `List-Unsubscribe: <{base}/data-explorer/subscriptions/unsubscribe/{manage_token}>` plus `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058). The POST endpoint skips CSRF for one-click requests only, following the `EmailController#perform_unsubscribe` precedent.
- **Subject**: `[<site title>] <title> — <date>` (FR-025). The date is in the recipient's timezone.
- **Body**: One Markdown table per tile, built by a new `StoredResultToMarkdown` that reuses `ResultToMarkdown.escape_cell`. Each table holds the first 100 rows and is followed by "Refreshed N min ago". The footer contains the manage link. PMs are cooked as Markdown. Emails render the same Markdown through `PrettyText.cook`, which escapes cell values, so no raw HTML gets through (FR-013).
- **CSV**: Generated from the stored rows (the full result). Every cell starting with `=`, `+`, `-`, `@`, tab or CR gets a leading `'` (edge case "CSV values starting with ..."). PMs attach the CSV with `UploadCreator(type: "csv_export")`, as `ReportGenerator` does. Emails attach it directly to the mail message.
- **Alternatives**: Reusing `ReportGenerator` was rejected because it re-runs the query and filters by `user_can_access_query?` rather than group membership. Group PMs were rejected because a group PM cannot carry per-recipient manage links.

## R10. Tokens: share links, embed keys and manage links

- **Decision**: Every token comes from `SecureRandom.urlsafe_base64(32)` (256 bits), is stored in a unique-indexed `string` column, and is looked up by exact match. No token is derived from sequential IDs (FR-027, FR-033, FR-037, SC-008).
  - Manage tokens are created with the recipient and never change. They are deleted with the recipient on unsubscribe or removal, so the same link appears in every delivery and stops working afterwards.
  - Embed keys are created the first time embedding is turned on and kept afterwards. Turning embedding off makes the key inert.
- **Storage choice**: Tokens are stored in plaintext. The manage link must be identical in every delivery and the Sharing panel must show copyable links, so both need the plaintext. This follows core precedent (`UnsubscribeKey#key`, `Invite#invite_key`).
- **Brute-force mitigation**: Failed lookups on any of the three public endpoints hit `RateLimiter.new(nil, "de-token-miss-#{request.remote_ip}", 20, 1.minute)` (edge case "Share link or manage link guessing"). Successful lookups are not limited.
- **Link scanners (FR-029, US3-AS4)**: `GET` on the manage page is pure. Every change is a `POST` with an authenticity token from the rendered form. The only CSRF-free POST is the RFC 8058 one-click unsubscribe, which scanners do not trigger because it requires `List-Unsubscribe=One-Click` in the body.
- **Alternatives**: HMAC-signed `(subscription_id, recipient_id)` was rejected. It is still derived from sequential IDs and cannot be revoked per recipient without a stored nonce. Storing only digests was rejected because links could not be re-shown.

## R11. Public pages: server-rendered and JavaScript-free

- **Decision**: Share, embed and manage pages are server-rendered ERB views in `DE/app/views/discourse_data_explorer/...`. Controllers inherit from `ApplicationController`, skip `check_xhr`, `preload_json`, `redirect_to_login_if_required` and `redirect_to_profile_if_required`, and set `X-Robots-Tag: noindex, nofollow` plus `<meta name="robots" content="noindex">` (FR-035).
  - Share and manage pages use the core `no_ember` layout, like `EmailController`.
  - The embed page uses a minimal plugin layout, `data_explorer_embed`, with a `light` or `dark` body class taken from the `scheme` param (allowlisted) and styles from a small plugin stylesheet that uses CSS custom properties (FR-039).
- **Rationale**: These pages work on `login_required` sites (the spec requires no sign-in). They need no Ember boot, which keeps the CSP strict and makes them fast. A link scanner fetching them runs no JavaScript.
- **Charts on public pages**: Bar and line tiles render as a small server-side SVG built by `DiscourseDataExplorer::TileSvgChart`. It uses only numeric coordinates and escaped text labels, needs no script, and is followed by an accessible data table in a `<details>` element. Number tiles render the number, and table tiles render a table limited to 100 rows with a note pointing to **Download CSV**.
- **Alternatives**: An Ember route for public pages was rejected. It would need anonymous access on login-required sites and would load the whole app inside an intranet iframe. Rendering charts with Chart.js was rejected because it would need script in the embed CSP.

## R12. Embedding controls (FR-036–FR-039)

- **Decision**: `EmbedTilesController#show` (`GET /data-explorer/embed/:embed_key`):
  1. Look up the tile by `embed_key` and require `embeddable?`. Otherwise render the same "not available" page with no data (FR-038).
  2. Require `EmbeddableHost.url_allowed?(request.referer)`. A missing or foreign `Referer` gets a 403 with no data.
  3. Remove `X-Frame-Options` and set our own full `Content-Security-Policy`. Because the core CSP middleware returns early when a CSP header is already present, the plugin controls it:
     ```text
     default-src 'none'; style-src <base_url>; img-src <base_url> data:; frame-ancestors <EmbeddableHost.cached_frame_ancestor_urls>; base-uri 'none'; form-action 'none'
     ```
     Browsers then refuse to frame the page on non-allowed hosts (US5-AS4).
  4. Show **Open in Discourse** to `/g/:group/reports` with `target="_blank" rel="noopener"`. The response is not personalised and sets `Cache-Control: private, no-store`.
- **Enable flow**: `PUT /g/:group/reports/dashboard/tiles/:tile_id/embedding` with `enabled: true` requires `acknowledged: true`. The UI sends it only after a `dialog.confirm` with the notice (US5-AS1). It returns 422 when `!EmbeddableHost.exists?` (US5-AS2). The response returns the snippet:
  ```html
  <iframe src="{base}/data-explorer/embed/{key}?scheme=light" ...>
  ```
- **Alternatives**: Relying on `SiteSetting.content_security_policy_frame_ancestors` was rejected. It is site-wide and admin-toggleable, and embed safety must not depend on it.

## R13. Import and export

- **File format**: `<group>.dcdashboard.json`, `{"version": 1, "exported_at", "dashboard": {"tiles": [...]}}`. See [contracts/dcdashboard-file.md](./contracts/dcdashboard-file.md). It is generated by `DashboardExporter`.
- **Two-step import, all-or-nothing (FR-041, FR-045)**:
  - **Preview**: The client reads the file. It rejects files over 1 MB or with invalid JSON before upload, and the server checks again (edge case). The client posts the parsed JSON to `POST .../dashboard/import/preview`, which runs `DashboardImport::Plan`. That validates the schema, version, tile limit and parameters against each report's declared parameters, and classifies each tile as `attach` (with `query_id`), `create` (admin only) or `review`. It returns per-tile outcomes or per-tile errors and changes nothing.
  - **Confirm**: The client re-posts the same JSON to `POST .../dashboard/import`. The server re-runs the plan inside one transaction. If any tile fails, it rolls back and returns per-tile errors. Otherwise it replaces all tiles (which deletes their share links, results and tile subscriptions; the UI confirmation says so) and creates the new tiles.
- **Matching (FR-042)**: A tile matches a query with the same `name` (case-sensitive, trimmed) whose `sql` is byte-identical after normalising line endings to `\n` and stripping trailing whitespace. The query must be visible and shared with the group. For admins, any visible query with that name and SQL matches, and it is shared with the group if it is not already.
- **Non-admin missing report (FR-043)**: The tile is created with `state: awaiting_review` and `query_id: NULL`, and a `ReviewableDashboardReport` is created (R14). No query or `QueryGroup` row is created.
- **Admin missing report (FR-044)**: A query is created through the existing `CreateQuery` service with `group_ids: [group.id]` and the tag `imported-dashboard`. The tag uses the existing `QueryTag` system, normalised.
- **Parameter checks**: `query.cast_params(tile.params)`, rescuing `ValidationError` to report the error per tile. For `review` tiles, parameters are checked against the declared parameters parsed from the file's SQL (`Parameter.create_from_sql(sql, strict: true)`).

## R14. Admin review of reports from imports

- **Decision**: A new `ReviewableDashboardReport < Reviewable`, registered with `register_reviewable_type`.
  - `target` is the pending tile, `created_by` is the importer, and the `payload` holds `{name, description, sql}`.
  - Only admins can review it: `reviewable_by_moderator: false`, and the `build_actions` guard is `guardian.is_admin?`.
  - **Approve** creates the query through `CreateQuery` (owned by the approving admin, tagged `imported-dashboard`, `group_ids: [dashboard.group_id]`), attaches it to the tile, sets `state: live`, sets `refresh_user_id` to the approving admin and enqueues a refresh.
  - **Reject** destroys the pending tile.
  - Both outcomes are audited in the group log.
- **Rationale**: Reviewables are the existing admin "one-click review" queue, with notifications and a reminder job. FR-043 asks for a request that shows the name, description and SQL. A custom reviewable serializer and component render the SQL with `HighlightedCode`.
- **Alternatives**: A PM to admins with a link was rejected because it has no approve or reject state machine. A custom admin page was rejected because it duplicates the review queue.

## R15. Group activity log entries (FR-046)

- **Finding**: `GroupHistory.actions` is a closed core enum. `BasicGroupHistorySerializer` redacts `prev_value` and `new_value` unless the subject is allowlisted, and the client labels actions via `group_histories.actions.<name>`.
- **Decision**: Add a small, generic core plugin API:
  - `Plugin::Instance#register_group_history_action(name, id)` stores the action in `DiscoursePluginRegistry.group_history_actions`. `GroupHistory.actions` merges registered actions, and IDs below 100 are rejected to avoid clashes with core.
  - `BasicGroupHistorySerializer` does not redact values for plugin-registered actions. The plugin only writes non-sensitive values there: tile titles, usernames, email addresses for colleague additions, and link expiry.
- **Actions**: The plugin registers these action names, with IDs from 100 upward:
  - `report_manager_added`, `report_manager_removed`
  - `dashboard_tile_created`, `dashboard_tile_updated`, `dashboard_tile_removed`
  - `dashboard_subscription_created`, `dashboard_subscription_removed`, `dashboard_subscription_owner_changed`, `dashboard_subscription_recipient_added`
  - `dashboard_share_link_created`, `dashboard_share_link_revoked`
  - `dashboard_embed_enabled`, `dashboard_embed_disabled`
  - `dashboard_imported`, `dashboard_import_review_approved`, `dashboard_import_review_rejected`

  Client labels go in the plugin's `client.en.yml` under `group_histories.actions.*`.
- **Colleague actor**: `acting_user_id` is `NOT NULL`, so colleague additions log `acting_user: Discourse.system_user` with `new_value` set to the recipient's email address, as FR-046 requires.
- **Comment rule**: The core code describes this as a plugin-registered group history action. It names no plugin (CLAUDE.md "In core, never name plugin features").
- **Alternatives**: Using `change_group_setting` with custom subjects was rejected. Its values are redacted for owners unless core allowlists plugin subjects, and the filter UI would show "Change group setting". Adding values to the core enum directly was rejected because it puts plugin knowledge into core.

## R16. Frontend structure and UI primitives

- **Decision**: These are Ember routes in the plugin:
  - `group.reports.index` becomes the Dashboard view when `siteSettings.data_explorer_dashboards_enabled` is on, and the existing list otherwise.
  - A new `group.reports.list` route holds the existing list. A `DHorizontalOverflowNav` switches between Dashboard and List (FR-002, Q1).
- **Components** (in `DE/assets/javascripts/discourse/components/dashboard/`):
  - `report-dashboard` is the grid. It uses CSS grid with `grid-column: span 1|2` and `grid-row: span 1|2`, so 1×1, 2×1 and 2×2 tiles fit.
  - `dashboard-tile` reuses `QueryResult`, `DataExplorerChart` and `result-types/*`.
  - `tile-number` is the Number visualisation.
  - These modals use FormKit: `modal/tile-form` (report picker with two sections, parameter fields from `param-input-form`, visualisation, title, size), `modal/subscription-form`, `modal/sharing-panel`, `modal/import-dashboard` and `modal/report-managers`.
  - `tile-arrange` reorders tiles with `DReorderableList`, which is keyboard accessible, with a size selector per tile.
  - Other primitives used: `DButton`, `DModal`, `DEmptyState`, `DCopyButton`, `DPickFilesButton`, `DDropdownMenu`, `DRelativeDate` / `dAgeWithTooltip`.
- **CSS**: BEM blocks `.report-dashboard`, `.dashboard-tile` and `.dashboard-tile__header` in `DE/assets/stylesheets/dashboards.scss`, registered in `plugin.rb`.
- **i18n**: All strings live in `DE/config/locales/client.en.yml` and `server.en.yml`, in sentence case.
- **Alternatives**: A free-form drag-and-resize grid was rejected. It is too much UI for three fixed sizes and is hard to make accessible.

## R17. Number and chart fallbacks

- **Number**: Use the first column of the first row when it parses as numeric (`/\A-?\d+(\.\d+)?\z/` or a numeric PG type). Otherwise managers see "This report doesn't return a single number" with a "Use Table" suggestion, and members see an empty-state message.
- **Bar and line charts**: Reuse `chart-helpers.js` dataset detection. If no numeric column exists, render a table, and show managers a notice.
- **Server SVG** (R11): Uses the same detection rules, ported in `TileSvgChart.dataset_for(result)`, and is covered by unit tests on both sides.

## R18. Performance (SC-001: 12 tiles in under 400 ms at p95)

- **Query budget**: The dashboard endpoint does a fixed number of queries no matter how many tiles there are. It loads:
  - the dashboard
  - tiles with `includes(:query, :result, :refresh_user)`
  - the group's `query_groups` IDs
  - `ReportManagers` for the distinct refresh and creator users (one query)
  - the current user's subscriptions (one query)
- **Payload**: Results are serialised from `jsonb` without re-running anything. Each tile's rows are truncated to 100 in the dashboard payload, and the full result is available through CSV.
- **Verification**: A request spec asserts the query count is constant (`track_sql_queries`) and that the dashboard GET never calls `DataExplorer.run_query`.

## R19. Testing strategy

- **RSpec**:
  - Model specs (validations, derived predicates).
  - Service specs (every `Service::Base`).
  - `DeliverySchedule` unit specs (DST gaps and overlaps in `Europe/Madrid` and `America/New_York`, the 28-day rule, weekdays).
  - Request specs for every endpoint, covering permission matrices (non-member → 404, member → read-only, manager, owner, admin).
  - Job specs (refresh cap and order, delivery at most once, skip empty, paused, setting off).
  - Mailer spec (headers including List-Unsubscribe).
  - Security specs for SC-007, SC-008 and SC-009: a parameterised "access removal" matrix covering every surface × every removal path, token tampering, and the guarantee that non-admin import never creates a query or `QueryGroup`.
- **System specs**: Building a dashboard, the member view, subscribing, the manage page signed out, the share page signed out, the embed with a referer, and import confirmation. Page objects live in `DE/spec/system/page_objects/`.
- **QUnit**: Component tests for `dashboard-tile` (number fallback, chart fallback, refresh label), `tile-form` validation display, and the schedule preview helper.
- **Rationale**: Follows `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.
