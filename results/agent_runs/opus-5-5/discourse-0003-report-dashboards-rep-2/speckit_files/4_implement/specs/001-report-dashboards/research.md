# Research: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning, so each decision below was made by the planner. Each one is based on the code as it exists on this branch. File references are relative to the repository root.

---

## R-00 Governing principles (constitution)

- **Decision**: `.specify/memory/constitution.md` is the unfilled template. The plan's gates are taken from `CLAUDE.md` and the `.skills/*` it references, which are the binding project rules.
- **Rationale**: These are the rules reviewers enforce in this repository. Leaving the gate empty would skip the check entirely.
- **Alternatives considered**: (a) Run `/speckit-constitution` first. That is out of scope ("do only this step"). (b) Treat the gate as vacuous. Rejected because it hides real constraints, such as the JSON:API Kit ownership rule.

## R-01 Where the feature lives

- **Decision**: All feature code lives in `plugins/discourse-data-explorer`, behind a new `data_explorer_dashboards_enabled` setting (default `false`). That setting itself requires `data_explorer_enabled`.
- **Rationale**: The spec says it ships in the bundled plugin (Assumptions). Group reports (`/g/:group_name/reports`), `QueryGroup`, the `Parameter` model, chart components and the recurring-PM generator all live there already.
- **Alternatives considered**: A separate plugin. Rejected because it would duplicate access logic and need cross-plugin internals.

## R-02 API style: classic controllers vs JSON:API Kit

- **Decision**: Use classic `ApplicationController` subclasses with `Service::Base` services and ActiveModel serializers, nested under the existing `/g/:group_name/reports` routes. Do **not** use or extend the JSON:API Kit for this feature.
- **Rationale**: The Kit is currently used only for the admin `/api/data-explorer/*` surface (`app/resources/discourse_data_explorer/*`). The dashboard needs group-scoped nesting, non-admin authorization that depends on the group and on manager status, order-sensitive bulk layout writes, multipart import and HTML public pages. Supporting nested group-scoped writes in the Kit would probably need framework changes, and CLAUDE.md forbids those without approval from the `CODEOWNERS` owner (`@Flink`). The existing group-reports endpoints (`QueryController#group_reports_*`) are classic, so this follows local precedent.
- **Alternatives considered**: Read-only Kit resources for tiles. These are possible later because `scope` receives a guardian, but they would split one feature across two API styles. Recorded as a follow-up, not v1. If the team later wants dashboards on `/api/data-explorer`, coordinate with `@discourse/dev-xp`.

## R-03 Tile authority (FR-013, FR-022, US3, SC-003)

- **Decision**: Add a single evaluator, `DiscourseDataExplorer::Dashboards::TileAuthority`. For a set of tiles it bulk-loads, in three queries: `QueryGroup` rows for `(query_id, dashboard.group_id)`, `Query` `hidden`/existence, and the set of current report managers for the involved groups (owners, appointed managers who are still members, and admins). It returns a status per tile: `ok`, `report_unavailable` (fails a or b), `needs_new_owner` (fails c) or `parameters_invalid`. **Every** read path checks it at read time: dashboard JSON, share page, embed, CSV download and delivery. The refresh job checks it before running SQL.
- **Rationale**: Evaluating at read time makes access removal immediate (SC-003 "within 1 minute", here 0 s) with no reliance on events, caches or jobs. It keeps one source of truth.
- **Discarding stored rows** (FR-013 "MUST be discarded" on a or b): (1) at read, when status is `report_unavailable`, the presenter shows nothing and enqueues `DiscardTileResultsForQuery`; (2) the plugin's existing `RemoveQueryGroups`, `ReplaceQueryGroups`, `UpdateQuery` (group or hidden change) and `DestroyQuery` services gain a final step that enqueues the same job; (3) the refresh job deletes results for tiles found `report_unavailable`.
- **Alternatives considered**: Event-driven invalidation only. Rejected because owner changes (`GroupUser#owner`) emit no event, so a missed event would leak data.

## R-04 Report managers (FR-003, US8)

- **Decision**: Add a `data_explorer_report_managers` table `(group_id, user_id, appointed_by_id)`. A user is a manager of group G if they are an admin, an owner (`group_users.owner = true`) of G, or an appointed row exists **and** they are still a `group_users` member. On `:user_removed_from_group` the appointment row is deleted, so a member who rejoins is not a manager (US8-3). The membership join at read time covers any missed event.
- **Rationale**: Owners are implicit managers, so no row is needed. The join guarantees that a member who leaves loses the role.
- **Guardian methods** (via `add_to_class(:guardian, …)` in `plugin.rb`): `can_view_report_dashboard?(group)` (feature on, group has at least one visible query, and member or admin); `can_manage_report_dashboard?(group)`; `can_appoint_report_managers?(group)` (admin, or `group_users.owner`).
- **Alternatives considered**: A group custom field holding a user-id list. Rejected because it cannot be indexed and is hard to clean up.

## R-05 Tile query restriction and parameters (FR-007, FR-008)

- **Decision**: `CreateTile` and `UpdateTile` require `Query.for_group(group).exists?(id:)`. Parameters are validated by calling `query.cast_params(params)` inside the service contract, which raises `ValidationError` with the parameter name. The raw string values are stored in `params` jsonb and re-cast on every refresh. Reports that declare an **internal** parameter (`current_user_id`) are refused for tiles with the error "This report depends on who runs it and can't be used on a dashboard".
- **Rationale**: Reusing `cast_params` keeps exactly the same validation as running the report today. Internal parameters would make a tile show the creator's personal data to everyone.
- **Admin edits SQL** (edge case): re-casting at refresh surfaces `parameters_invalid`. The refresh is skipped, and the last valid result is kept with its true age (spec: "keeps no stale data visible beyond its last valid result"). Managers see "Parameters need updating".
- **Picker** (`GET …/dashboard/report-picker`): returns `this_group` = `Query.for_group(group)`, and `other_groups` = queries visible to the user through other groups (`QueryGroup` joined to the user's `group_ids`), minus `this_group`, with name and description only (no SQL). `RequestReportAccess` sends a PM to the `admins` auto group from the system user and logs to GroupHistory. It is rate-limited to 5 per user per hour.

## R-06 Background refresh (FR-011, FR-012, SC-001/2)

- **Decision**: `Jobs::RefreshDashboardTiles` is a scheduled job that runs every minute. It computes a rolling budget of `data_explorer_dashboard_refresh_batch_size` (200) refreshes per 15 minutes, counted in Redis with a 15-minute key. It selects due tiles, meaning `tile_results.refreshed_at` is older than 15 minutes or missing, ordered by `refreshed_at NULLS FIRST, id` (oldest first), limited to the remaining budget. Tiles of disabled features or blocked authority are excluded. Each selected tile is enqueued as `Jobs::RefreshDashboardTile`, deduplicated with a per-tile `DistributedMutex` and a `refresh_enqueued_at` guard.
- **`TileRefresher`** runs `DataExplorer.run_query(query, params, current_user: nil, limit: data_explorer_query_result_limit)`. It deliberately passes no `current_user`, so the SQL comment carries no user and no admin-only `explain` runs. The query runs in the same read-only, 10-second transaction as today. The refresher stores `columns`, `column_types` (`pg_result.ftype` OIDs), `rows` (`pg_result.values`), `row_count`, `duration_ms` and `refreshed_at`, and calls `query.record_run!`. On error it sets `last_failed_at` and `last_error` (formatted with `QueryErrorFormatter`) and keeps the previous rows. A payload over 1 MB is truncated by rows and `truncated = true` is set.
- **Refresh now**: `RefreshTileNow` uses a `RateLimiter.new(nil, "de-tile-refresh-#{tile.id}", 1, 1.minute)`, so the limit is per tile and not per user (US1-8). The error response includes `available_at`. Manual refreshes do not count against the 200 budget, but each manager is also limited to 20 per hour.
- **Rationale**: One-minute scheduling with a rolling budget spreads load, gives "oldest first" (edge case), and keeps p95 age under about 15 to 20 minutes (SC-002).
- **Alternatives considered**: Per-tile `Jobs.enqueue_in` chains. Rejected because they drift, are hard to cap per site and are lost on queue flush.

## R-07 Viewer-scoped related-object cards (FR-015, US1-7)

- **Decision**: Add `Dashboards::StoredResult`, a small adapter that exposes the subset of `PG::Result` used by `DataExplorer.add_extra_data` (`fields`, `ftype(i)`, `column_values(i)`, `values`, `each_row`, `ntuples`) over stored jsonb. `ResultPresenter.new(tile_result, guardian:)` calls `add_extra_data(stored, guardian:)` with:
  - Dashboard: `current_user.guardian`. Admins see their own view (`suppress_secured_categories_from_admin` respected).
  - PM delivery: `recipient.user.guardian`.
  - Email-only delivery, share link, embed: `Guardian.new` (anonymous).
- `ResultToMarkdown.convert` gains an optional `guardian:` keyword, defaulting to today's `nil` so existing automations are unchanged. When a guardian is passed, cells whose related object is denied are rendered as the bare id with no label, matching the dashboard behaviour.
- **Rationale**: This reuses the exact filtering code users see when they run reports today (spec Assumptions), so there is no new visibility logic to audit.
- **Note**: `add_extra_data` applies filtering only to `post` and `topic`. Users, badges and groups are public-profile data in today's report UI as well. The plan keeps parity and adds a security spec covering hidden-profile users (`hide_profile`) to confirm that `BasicUserSerializer` exposes only username and avatar, as it does today.

## R-08 Secret keys (FR-023, FR-028, FR-034, SC-009)

- **Decision**: `Dashboards::SecretKey` generates `nonce = SecureRandom.hex(16)`. It derives `key = OpenSSL::HMAC.hexdigest("SHA256", Rails.application.key_generator.generate_key("data-explorer-dashboard-#{purpose}"), nonce)`, which is 64 hex characters (256 bits), and stores `nonce` plus `key_digest = Digest::SHA256.hexdigest(key)` with a unique index. Lookup is by digest. Purposes are `share`, `embed` and `manage`.
- **Rationale**: Managers can re-display the share URL and embed snippet, and the manage link is identical in every delivery (FR-023), without storing a usable token. A database or backup leak alone cannot produce working URLs without `secret_key_base`. Keys are not derivable from record ids (US4-6).
- **Regeneration**: an embed regenerate writes a new nonce, so the old key's digest no longer matches (FR-037). Share links are revoked rather than regenerated. Manage keys never change.
- **Alternatives considered**: Plaintext tokens (simpler, but a leak is catastrophic), digest only (cannot re-display), signed ids with `MessageVerifier` (cannot be revoked per record without an extra column anyway).

## R-09 Group activity log (FR-046)

- **Decision**: Make a small, generic core change. Add `custom: 6` to `GroupHistory.actions`, and add a plugin registry `register_group_history_custom_subjects(subjects)` (backed by `DiscoursePluginRegistry`) that `BasicGroupHistorySerializer` merges into the owner-visible allowlist for `custom` rows. The frontend label is `group_histories.actions.custom` ("Other"), and the subject is translated client-side by the plugin through `group_histories.custom_subjects.<subject>`, with fallback to the raw subject. The plugin writes rows via `Dashboards::GroupLogger` with `subject` values such as `report_dashboard_tile_created` and short, non-secret `new_value`/`prev_value` (tile title, recipient display such as `j***@example.com`). The acting user for manage-link actions is `Discourse.system_user`, with `new_value` prefixed "via manage link" (spec FR-046).
- **Rationale**: `GroupHistory.actions` is a closed enum. Logging as `change_group_setting` would be redacted for owners by `BasicGroupHistorySerializer` and would be misleading. The change mirrors the `UserHistory` `custom`/`custom_staff` precedent and names no plugin feature.
- **Alternatives considered**: A plugin-owned log table. Rejected because FR-046 says "the group's activity log".

## R-10 Subscriptions and scheduling (FR-016 to FR-022, SC-004)

- **Decision**: A subscription holds `frequency` (`daily`, `weekdays`, `weekly`, `monthly`), `time_of_day_minutes`, `timezone`, `day_of_week` (weekly, default the creation weekday) and `day_of_month` (monthly, 1 to 31). Each **recipient** row stores its computed `next_delivery_at` (UTC), using its own `time_override_minutes` and `timezone_override` if present (FR-011 clarification: recipients override time and timezone, not frequency).
- `Dashboards::Schedule.next_after(now, …)` uses `ActiveSupport::TimeZone`:
  - `weekdays` means Monday to Friday in the effective timezone (clarification 3).
  - `monthly` on the 29th to 31st is clamped to the month's last day.
  - A non-existent local time during a DST gap moves to the next valid minute (`TZInfo::PeriodNotFound` is rescued and the time advanced). An ambiguous time takes the first occurrence.
- `Jobs::DeliverDashboardSubscriptions` runs every minute. It selects recipients with `next_delivery_at <= now`, not paused, confirmed and with the feature on. It advances `next_delivery_at` **before** enqueueing `Jobs::DeliverDashboardSubscription(recipient_id, scheduled_for)`, so deliveries are at most once. A `data_explorer_dashboard_deliveries` row with a unique `(recipient_id, scheduled_for)` index prevents duplicates.
- **Per-delivery checks**: authority per tile; tiles older than 15 minutes are refreshed inline through `TileRefresher` (FR-020; still read-only and time-limited); skip-when-empty; recipient eligibility (member, not suspended or deactivated, PMs from system allowed; FR-022; edge cases); external rules (confirmed, public sharing on, creator or take-over manager still a manager).
- **Self vs. managed recipients**: `added_via ∈ {self, manager, colleague}`. When the subscription creator fails FR-013(c), only `self` recipients are delivered (FR-022). Managers see "Needs a new owner" and can take over.
- **Rationale**: Storing the schedule per recipient handles overrides and DST correctly and makes the due query a single indexed range scan.
- **Alternatives considered**: Reusing the Automation plugin's `recurring` trigger. Rejected because it schedules per automation, not per recipient timezone, and it is a separate optional plugin.

## R-11 Delivery content and channels (FR-019, FR-021, FR-047, US2-5)

- **PM (account recipients)**: `PostCreator.create!(Discourse.system_user, archetype: private_message, target_usernames: recipient, title:, raw:, skip_validations: true)`. The raw body is built by `DeliveryBuilder` with `ResultToMarkdown.convert(stored, guardian: recipient.guardian)`, limited to the first 100 rows, with "Refreshed N min ago" and "Last refresh failed" notes. The CSV is created via the existing `ReportGenerator.create_csv_upload` path (`UploadCreator` with `type: "csv_export"`), which follows site upload privacy (Assumptions).
- **Email (email-only recipients)**: `DiscourseDataExplorer::DashboardMailer` (`ActionMailer::Base` + `Email::BuildEmailHelper`, as in `plugins/discourse-ai/app/mailers/ai_report_mailer.rb`), sent through `Email::Sender.new(message, :data_explorer_dashboard_delivery).send`, which writes `EmailLog` (FR-047). HTML tables are produced by `ResultPresenter#to_html_table` with ERB escaping. The CSV is an inline attachment (`message.attachments[...]`) so that anonymous readers do not need upload access.
- **Subject**: `I18n.t("…delivery.subject", site_title:, title:, date:)` gives "[site title] <title> — <date>", with the date localized to the recipient's effective timezone.
- **Footer**: "You're subscribed to <title>." plus **Manage this subscription** → `/data-explorer/subscriptions/manage/<key>`.
- **Charts** are rendered as tables in both channels (clarification 2).
- **Alternatives considered**: Reusing `ReportGenerator.generate`. Rejected because it re-runs SQL and never filters relations.

## R-12 Email-only recipients: confirmation, caps, bounces (FR-018, FR-026, edge cases)

- **Confirmation**: on creation a recipient gets one `DashboardMailer.confirmation` email, with no report data, containing the manage link. The manage page shows a **Confirm** button (POST) until `confirmed_at` is set (FR-024: GET never confirms). Unconfirmed recipients are never selected for delivery.
- **Limits**: at most `data_explorer_dashboard_max_external_recipients` (10) email recipients per subscription, counted in the service under `lock`. A per-group daily cap of `data_explorer_dashboard_daily_external_recipient_cap` (50) counts recipients created in the last 24 h across the group's subscriptions. Email addresses are normalized with `Email.downcase` and validated with `EmailAddressValidator`, and are unique per subscription (stored once).
- **Accounts**: an address that matches a forum account still stays email-only (edge case). There is no lookup and no PM.
- **Bounces**: the plugin subscribes to `DiscourseEvent.on(:email_bounce)`. When `email_log.email_type == "data_explorer_dashboard_delivery"` (or `…_confirmation`), it finds recipients by `email` and adds `SiteSetting.soft_bounce_score` or `hard_bounce_score` to `bounce_score`. At or above `SiteSetting.bounce_score_threshold` it sets `paused_at` and `paused_reason = "bounced"`. This mirrors core's per-user bounce scoring ("following the site's existing bounce handling").
- **Colleagues**: `AddColleague` (manage link) applies the same rules, notifies the subscription creator by PM, and logs a GroupHistory entry. The colleague appears in the manager's subscription panel.

## R-13 Frontend

- **Routes**: `group.reports` becomes a parent with `index` → redirect to `dashboard` when `siteSettings.data_explorer_dashboards_enabled`, otherwise to `list`. The existing list moves to `group.reports.list` and `group.reports.show` stays. The tabs use `DPageSubheader` plus `DNavItem`s, labelled "Dashboard" and "List" (clarification 1).
- **Dashboard grid**: a CSS grid with 4 columns (2 on narrow screens) and tile spans of 1×1, 2×1 or 2×2. Reordering uses the ui-kit `dDragAndDropSource`/`dDragAndDropTarget` modifiers with a keyboard-accessible "Move earlier"/"Move later" fallback menu. Layout saves are debounced and use `PUT …/layout`.
- **Tile rendering**: the Table view reuses `query-row-content` and the result-type components (so cards render the same as today), with the same `relations`/`colrender` shape that `query-result.gjs` uses. The Number view shows the first column of the first row. The Bar and Line views reuse `data-explorer-chart.gjs` (`@chartType`, `@labels`, `@datasets`) and the `chart-helpers.js` column inference.
- **Forms**: tile editor, subscribe, sharing, managers and import modals are `DModal` plus **FormKit**. Parameter inputs reuse `param-input-form.gjs`.
- **Strings**: all strings are under `js.explorer.dashboard.*` / `explorer.dashboard.*` and written in sentence case. Tile titles and values are rendered with `{{}}` only.
- **CSS**: `assets/stylesheets/report-dashboard.scss` uses BEM (`.report-dashboard`, `.report-dashboard__grid`, `.report-dashboard-tile`, `.report-dashboard-tile__header`, `--size-2x2` modifier classes as standalone modifiers per the BEM guide) and colour variables only.
- **Rationale**: Reusing the existing result components keeps card rendering identical (FR-015), and the UI kit and FormKit rules in CLAUDE.md apply.

## R-14 Model types

- **Decision**: Add `DashboardFields`, `DashboardTileFields`, `TileResultFields`, `SubscriptionFields`, `RecipientFields` and `ShareLinkFields` interfaces to `plugins/discourse-data-explorer/assets/javascripts/discourse/model-types.ts`, with a compile-time type test, as CLAUDE.md "Model types follow the server" requires.

## R-15 Public pages: share link, embed, manage link (FR-029 to FR-037, FR-045)

- **Rendering**: server-rendered ERB under a minimal plugin layout (`layouts/discourse_data_explorer/public`). There is no Ember app, and the pages work without JavaScript. Controllers inherit `ApplicationController` with `skip_before_action :check_xhr, :redirect_to_login_if_required, :preload_json` and use `requires_plugin`.
- **Login-required sites**: share, embed and manage pages remain available, because the secret key is the authorization. Admins who object can turn off `data_explorer_dashboards_allow_public_sharing`. Manage pages for **account** recipients still work, because a link in a PM is only received by that member.
- **Charts on public pages**: Number and Table render natively. Bar and Line render as a static inline SVG (`Dashboards::SvgChart`) built with escaped `<text>` nodes and no script, with a `<details>` data table for accessibility.
- **Embed framing**: the embed action removes `X-Frame-Options` and sets its **own** `Content-Security-Policy: default-src 'none'; style-src 'self' 'nonce-…'; img-src 'self' data:; frame-ancestors <EmbeddableHost.cached_frame_ancestor_urls>`. Because the header is present, `ContentSecurityPolicy::Middleware` does not overwrite it. This applies even when the site's `content_security_policy_frame_ancestors` is off or `embed_any_origin` is on, because tiles always restrict framing (FR-035). With no hosts configured, embedding cannot be turned on (FR-033), and existing embeds return the unavailable page with `frame-ancestors 'none'`.
- **Referrer check**: if `request.referer` is present and `!EmbeddableHost.url_allowed?(referer)`, the page returns the unavailable page. An absent referrer is allowed (clarification 4: the check is an extra layer).
- **Scheme**: `?scheme=light|dark` selects a fixed palette from CSS variables. Other values fall back to light.
- **"Open in Discourse"**: shown when `current_user&.guardian&.can_view_report_dashboard?(group)`. The data is still rendered with the anonymous guardian (US6-5).
- **Unavailable page**: one generic template with HTTP **404** for share, embed and manage links in every failure case (expired, revoked, deleted, blocked, feature off, public sharing off). It carries no tile details (FR-031).
- **CSV download**: `GET /data-explorer/s/:key.csv` streams the stored rows through `ResultFormatConverter`-compatible CSV generation over `StoredResult`, with all columns, after the same checks.
- **View counting**: `ShareLink.where(id:).update_all("views_count = views_count + 1, last_viewed_at = now()")`, counted once per IP per link per hour (Redis set) so that prefetchers do not inflate counts.
- **Rate limits** (`Dashboards::PublicRateLimiter`): per IP, 60 per minute and 600 per hour across all public dashboard endpoints, plus 10 per minute for manage-page POSTs. Invalid-key lookups add a further 20 per minute per IP to make brute force expensive. These values are in line with the existing anonymous limits (`AnonymousActionsController`, `InvitesController#show`).
- **Robots and caching**: `X-Robots-Tag: noindex, nofollow`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer` (keeps keys out of outbound referrers).

## R-16 Public sharing kill switch (FR-044)

- **Decision**: Add `data_explorer_dashboards_allow_public_sharing` (default `true`). When it is off: share and embed endpoints render the unavailable page; create-link and enable-embedding return 403 with an explanatory message; adding external recipients is refused; external deliveries are **skipped** (not dequeued), with `next_delivery_at` still advancing and a skipped delivery row; confirmation emails are not sent. Records are kept, so re-enabling restores them.

## R-17 Export and import (FR-038 to FR-043, US7)

- **Format**: `contracts/dashboard-export-v1.schema.json`, `format_version: 1`, served as `Content-Disposition: attachment; filename=<group.name>.dcdashboard.json`.
- **Matching** (FR-040): a report matches when `Query.for_group(group).where(name:).where(sql:)` matches exactly. Whitespace is compared byte-for-byte, because "identical SQL" is required. When several reports match, the lowest id wins.
- **Flow**: `POST …/import/preview` (multipart) parses and validates the file (size ≤ `data_explorer_dashboard_import_max_size_kb`, JSON, version, tile count ≤ limit, per-tile parameter validation against the *file's* SQL or the matched report) and returns per-tile `attach | create | missing`. `POST …/import` re-runs the same validation server-side from the re-uploaded file (no server-side stash) and applies it in one transaction: delete existing tiles and their results, then insert the new tiles with the importer as creator and `refresh_enqueued_at = nil` so the next cycle picks them up. Existing subscriptions to deleted tiles are removed, and dashboard subscriptions persist.
- **Non-admin with any missing report**: return 422 with `missing_reports`. `RequestImportReports` sends a PM to `admins` with the file attached as an upload (via `UploadCreator`, `type: "dashboard_import"`), rate-limited to 3 per group per day.
- **Admin import**: missing reports are created through the existing `CreateQuery` service (`group_ids: [group.id]`, `tags: ["imported-dashboard"]`, owned by the admin), inside the same transaction.
- **Security**: a non-admin path never calls `CreateQuery` or `UpdateQuery`, and never writes `QueryGroup`. This is asserted by spec (SC-008).

## R-18 Feature off and group deletion (FR-001, edge cases)

- **Feature off**: every dashboard controller has `before_action :ensure_dashboards_enabled` (404). Scheduled jobs return early. Public pages return the unavailable page.
- **Group deleted**: `DiscourseEvent.on(:group_destroyed)` enqueues `Jobs::DestroyGroupDashboard`, which deletes the dashboard, tiles, results, subscriptions, recipients, share links and deliveries in batches. Read-time authority already blocks everything once the group row is gone, because `QueryGroup` no longer joins.

## R-19 Observability and success metrics (SC-001, SC-004, SC-010)

- `DashboardView` stores daily unique `(dashboard_id, user_id, viewed_on)` with upsert on dashboard load, used for weekly active viewers (SC-010).
- `DashboardDelivery` rows hold `scheduled_for`, `delivered_at`, `status` (`sent`, `skipped`, `failed`) and `reason`. The lag (`delivered_at - scheduled_for`) supports SC-004. They are pruned after 90 days.
- A request spec asserts that a dashboard load performs zero `DataExplorer.run_query` calls and a bounded query count (`track_sql_queries`).

## R-20 Testing strategy

- **RSpec**: models, `TileAuthority`, `Schedule` (DST, weekdays, month end), `SecretKey`, `StoredResult` parity with `PG::Result` for `add_extra_data`, every service (contract, policy and model failures), request specs per endpoint (role matrix from `contracts/security-matrix.md`), public endpoint specs (enumeration, replay after revoke, referrer, CSP header, GET has no side effects), jobs (budget, oldest first, at most once), mailer and `EmailLog`, and system specs for US1, US2, US5 and US7 with page objects.
- **Security specs** (SC-008, SC-009): a non-admin import never creates or shares a query; cross-group query ids are rejected; manage, share and embed keys are not derivable from ids; private-category post excerpts do not appear for members, anonymous viewers or PMs.
- **QUnit**: dashboard grid, tile visualizations, tile status badges, subscribe modal validation, and an acceptance test for the tab default.
