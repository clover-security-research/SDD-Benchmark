---

description: "Task list for Report Dashboards (Data Explorer plugin)"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec has a mandatory "User Scenarios & Testing" section, research R-20 sets out the testing strategy, and quickstart.md says the security specs "must be present and green" as evidence for SC-008 and SC-009. Write RSpec tests with `.skills/discourse-writing-rspec-tests` and QUnit tests with `.skills/discourse-writing-js-tests`. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1 to US8)
- Every task gives exact file paths

## Path Conventions

- Plugin root: `plugins/discourse-data-explorer/` (written as `PLUGIN/` below to keep lines short; always expand it to the full path)
- Ruby namespace: `DiscourseDataExplorer::` for models, `DiscourseDataExplorer::Dashboards::` for services and lib objects, `Jobs::` for jobs
- Core files are given relative to the repository root

## Decisions made while generating tasks (no one was available to ask)

- **Tests included**: see "Tests" above.
- **Phase order follows spec priority** (US1, US2, US3 P1; US4, US5, US6 P2; US7, US8 P3). The plan's delivery slices pull US8 forward. US8 depends only on Foundational, so it can be pulled forward without reordering task IDs (see Dependencies).
- **Shared public-page plumbing goes in Foundational**: the public layout, the generic unavailable page, `PublicRateLimiter` and a public base controller serve US2 (manage link), US5 (share link) and US6 (embed). Putting them in Foundational keeps those stories independent of each other.
- **`TileAuthority` goes in Foundational**: every surface reads through it (plan Summary, R-03).
- **A shared `DashboardBaseController`** (`PLUGIN/app/controllers/discourse_data_explorer/dashboard_base_controller.rb`) holds `ensure_dashboards_enabled`, group lookup and the 404/403 rules from contracts/http-api.md. The plan's controller list does not name it. It avoids copying the same checks into six controllers.
- **EmbedPayload serializer**: `PLUGIN/app/serializers/discourse_data_explorer/tile_embed_serializer.rb` is added for `EmbedPayload` (contracts/http-api.md). The plan does not list it.
- **QUnit paths follow the plugin's existing layout** (`PLUGIN/test/javascripts/components/` and `PLUGIN/test/javascripts/acceptance/`) rather than the plan's `integration/components/`.
- **The existing group reports list moves** from `templates/group/reports/index.gjs` / `routes/group/reports/index.js` to `.../list.*`. `index` becomes a redirect (R-13).
- **Custom group-history subjects are translated in core** with a generic lookup (`group_histories.custom_subjects.<subject>`, falling back to the raw subject) in `frontend/discourse/app/components/group-manage-logs-row.gjs`. This is the client half of R-09 and names no plugin.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, locale namespaces and stylesheet registration used by every story

- [X] T001 Add the seven settings from contracts/site-settings.md (`data_explorer_dashboards_enabled` with `depends_on: data_explorer_enabled`, `data_explorer_dashboards_allow_public_sharing`, `data_explorer_dashboard_max_tiles`, `data_explorer_dashboard_max_external_recipients`, `data_explorer_dashboard_daily_external_recipient_cap`, hidden `data_explorer_dashboard_refresh_batch_size`, hidden `data_explorer_dashboard_import_max_size_kb`) with the listed types, defaults, min/max and client flags in PLUGIN/config/settings.yml, following `.skills/discourse-site-settings`
- [X] T002 [P] Add sentence-case setting descriptions for the seven settings in PLUGIN/config/locales/server.en.yml. The `allow_public_sharing` description must say it covers share links, embeds and email-only recipients, and that approved embedding hosts are the same hosts used for embedded comments. Also add an empty `explorer.dashboard` key tree for server strings
- [X] T003 [P] Add an empty `js.explorer.dashboard` key tree in PLUGIN/config/locales/client.en.yml for the frontend strings added by later tasks
- [X] T004 [P] Create PLUGIN/assets/stylesheets/report-dashboard.scss with the BEM block `.report-dashboard` (empty rules for `__grid`, `.report-dashboard-tile`, `__header`) and register it with `register_asset "stylesheets/report-dashboard.scss"` in PLUGIN/plugin.rb

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core group-history extension point, all tables and models, secret keys, tile authority, guardian methods, logging and shared public-page plumbing

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core extension point (generic, no plugin naming; research R-09)

- [X] T005 [P] Add `custom: 6` to `GroupHistory.actions` in app/models/group_history.rb and cover it in spec/models/group_history_spec.rb
- [X] T006 Add a `group_history_custom_subjects` registry to lib/discourse_plugin_registry.rb and a `register_group_history_custom_subjects(subjects)` method to lib/plugin/instance.rb
- [X] T007 Make `BasicGroupHistorySerializer` merge `DiscoursePluginRegistry.group_history_custom_subjects` into the owner-visible allowlist for `custom` rows in app/serializers/basic_group_history_serializer.rb, with specs (registered subject visible to owners, unregistered subject redacted) in spec/serializers/basic_group_history_serializer_spec.rb (depends on T005, T006)
- [X] T008 [P] Add `group_histories.actions.custom: "Other"` in config/locales/client.en.yml, and render a `custom` log's subject through `i18n("group_histories.custom_subjects.<subject>")` with fallback to the raw subject in frontend/discourse/app/components/group-manage-logs-row.gjs

### Migrations (follow `.skills/discourse-migration`; additive `create_table` only, no foreign keys)

- [X] T009 [P] Create PLUGIN/db/migrate/20261212000001_create_data_explorer_dashboards.rb with the columns and unique index from data-model.md `Dashboard.group_id`
- [X] T010 [P] Create PLUGIN/db/migrate/20261212000002_create_data_explorer_report_managers.rb with data-model.md `ReportManager.group_id`, `ReportManager.user_id`, `ReportManager.appointed_by_id`, the unique `(group_id, user_id)` index and the `(user_id)` index
- [X] T011 [P] Create PLUGIN/db/migrate/20261212000003_create_data_explorer_dashboard_tiles.rb with data-model.md `DashboardTile.dashboard_id`, `DashboardTile.query_id`, `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.position`, `DashboardTile.params`, `DashboardTile.creator_id`, `DashboardTile.embed_enabled`, `DashboardTile.embed_owner_id`, `DashboardTile.embed_key_nonce`, `DashboardTile.embed_key_digest` and `DashboardTile.refresh_enqueued_at`, including the `(dashboard_id, position)` index, the `query_id` index and the unique partial index on `embed_key_digest`
- [X] T012 [P] Create PLUGIN/db/migrate/20261212000004_create_data_explorer_dashboard_tile_results.rb with data-model.md `TileResult.tile_id`, `TileResult.columns`, `TileResult.column_types`, `TileResult.rows`, `TileResult.row_count`, `TileResult.truncated`, `TileResult.duration_ms`, `TileResult.refreshed_at`, `TileResult.last_failed_at` and `TileResult.last_error`, including the unique `tile_id` index and the `refreshed_at` index
- [X] T013 [P] Create PLUGIN/db/migrate/20261212000005_create_data_explorer_dashboard_subscriptions.rb with data-model.md `DashboardSubscription.dashboard_id`, `DashboardSubscription.tile_id`, `DashboardSubscription.frequency`, `DashboardSubscription.time_of_day_minutes`, `DashboardSubscription.timezone`, `DashboardSubscription.day_of_week`, `DashboardSubscription.day_of_month`, `DashboardSubscription.skip_when_empty` and `DashboardSubscription.creator_id`, including the `dashboard_id` and `tile_id` indexes
- [X] T014 [P] Create PLUGIN/db/migrate/20261212000006_create_data_explorer_dashboard_subscription_recipients.rb with data-model.md `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.added_by_id`, `SubscriptionRecipient.format`, `SubscriptionRecipient.time_override_minutes`, `SubscriptionRecipient.timezone_override`, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.paused_reason`, `SubscriptionRecipient.confirmed_at`, `SubscriptionRecipient.manage_key_nonce`, `SubscriptionRecipient.manage_key_digest`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.last_delivered_at` and `SubscriptionRecipient.bounce_score`, including the `CHECK (num_nonnulls(user_id, email) = 1)` constraint, the unique `manage_key_digest` index, both unique partial `(subscription_id, user_id|email)` indexes and the partial `next_delivery_at` index
- [X] T015 [P] Create PLUGIN/db/migrate/20261212000007_create_data_explorer_dashboard_share_links.rb with data-model.md `ShareLink.tile_id`, `ShareLink.key_nonce`, `ShareLink.key_digest`, `ShareLink.creator_id`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.views_count` and `ShareLink.last_viewed_at`, including the `tile_id` index and the unique `key_digest` index
- [X] T016 [P] Create PLUGIN/db/migrate/20261212000008_create_data_explorer_dashboard_deliveries.rb with data-model.md `DashboardDelivery.recipient_id`, `DashboardDelivery.scheduled_for`, `DashboardDelivery.status`, `DashboardDelivery.reason`, `DashboardDelivery.topic_id`, `DashboardDelivery.email_log_id` and `DashboardDelivery.delivered_at`, including the unique `(recipient_id, scheduled_for)` index
- [X] T017 [P] Create PLUGIN/db/migrate/20261212000009_create_data_explorer_dashboard_views.rb with data-model.md `DashboardView.dashboard_id`, `DashboardView.user_id` and `DashboardView.viewed_on`, including the unique `(dashboard_id, user_id, viewed_on)` index

### Models (one file each; associations and validations from data-model.md)

- [X] T018 [P] Create `DiscourseDataExplorer::Dashboard` in PLUGIN/app/models/discourse_data_explorer/dashboard.rb with the associations listed under data-model.md "Dashboard" and a `Dashboard.for_group!(group)` find-or-create helper (data-model.md `Dashboard.group_id`)
- [X] T019 [P] Create `DiscourseDataExplorer::ReportManager` in PLUGIN/app/models/discourse_data_explorer/report_manager.rb with the validations for data-model.md `ReportManager.user_id` (current member, not an owner, not a bot) and `ReportManager.appointed_by_id`
- [X] T020 [P] Create `DiscourseDataExplorer::DashboardTile` in PLUGIN/app/models/discourse_data_explorer/dashboard_tile.rb with enums and validations for data-model.md `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.position` and `DashboardTile.params` (undeclared keys dropped), the `has_one :result, dependent: :delete` and `has_many :share_links, dependent: :delete_all` associations, and tile subscriptions `dependent: :destroy`. Leave `query_id` and limit validation to the services (US1)
- [X] T021 [P] Create `DiscourseDataExplorer::TileResult` in PLUGIN/app/models/discourse_data_explorer/tile_result.rb with an `upsert_for(tile, …)` helper keyed on data-model.md `TileResult.tile_id`, `last_error` truncation per data-model.md `TileResult.last_error`, and `waiting?`/`failed?` display sub-states derived from data-model.md `TileResult.refreshed_at` and `TileResult.last_failed_at`
- [X] T022 [P] Create `DiscourseDataExplorer::DashboardSubscription` in PLUGIN/app/models/discourse_data_explorer/dashboard_subscription.rb with the enum and validations for data-model.md `DashboardSubscription.frequency`, `DashboardSubscription.time_of_day_minutes`, `DashboardSubscription.timezone`, `DashboardSubscription.day_of_week`, `DashboardSubscription.day_of_month` and `DashboardSubscription.tile_id` (tile must belong to the dashboard), plus `title` (tile title or "<group> dashboard", contracts/deliveries.md)
- [X] T023 [P] Create `DiscourseDataExplorer::SubscriptionRecipient` in PLUGIN/app/models/discourse_data_explorer/subscription_recipient.rb with enums and validations for data-model.md `SubscriptionRecipient.added_via`, `SubscriptionRecipient.format`, `SubscriptionRecipient.paused_reason`, the exactly-one rule for `SubscriptionRecipient.user_id` / `SubscriptionRecipient.email` (email normalized with `Email.downcase` and checked with `EmailAddressValidator`), and an `effective_time_and_zone` helper using `SubscriptionRecipient.time_override_minutes` and `SubscriptionRecipient.timezone_override`
- [X] T024 [P] Create `DiscourseDataExplorer::ShareLink` in PLUGIN/app/models/discourse_data_explorer/share_link.rb with an `active` scope over data-model.md `ShareLink.revoked_at` and `ShareLink.expires_at`, and an `increment_views!` method using `update_all` on data-model.md `ShareLink.views_count` and `ShareLink.last_viewed_at`
- [X] T025 [P] Create `DiscourseDataExplorer::DashboardDelivery` in PLUGIN/app/models/discourse_data_explorer/dashboard_delivery.rb with the enum for data-model.md `DashboardDelivery.status` and the reason values listed under data-model.md `DashboardDelivery.reason`
- [X] T026 [P] Create `DiscourseDataExplorer::DashboardView` in PLUGIN/app/models/discourse_data_explorer/dashboard_view.rb with a `record!(dashboard, user)` upsert on the unique triple of data-model.md `DashboardView.dashboard_id`, `DashboardView.user_id` and `DashboardView.viewed_on`
- [X] T027 [P] Create fabricators for all nine models in PLUGIN/spec/fabricators/dashboard_fabricator.rb
- [X] T028 [P] Write model specs for validations, enums and associations in PLUGIN/spec/models/discourse_data_explorer/dashboard_tile_spec.rb, subscription_recipient_spec.rb, dashboard_subscription_spec.rb and report_manager_spec.rb (same directory)

### Shared lib objects

- [X] T029 [P] Implement `Dashboards::SecretKey` (nonce via `SecureRandom.hex(16)`, HMAC-SHA256 key derived per purpose `share`/`embed`/`manage`, SHA-256 digest, `find_by_key` digest lookup, 64-hex key shape check) per research R-08 in PLUGIN/lib/discourse_data_explorer/dashboards/secret_key.rb, with specs (keys differ by purpose, not derivable from ids, lookup by digest, bad shape rejected without a query) in PLUGIN/spec/lib/discourse_data_explorer/dashboards/secret_key_spec.rb
- [X] T030 Implement `Dashboards::TileAuthority` per research R-03 and data-model.md "Derived status" in PLUGIN/lib/discourse_data_explorer/dashboards/tile_authority.rb: `for_tiles(tiles)` returning `ok | report_unavailable | needs_new_owner | parameters_invalid` per tile in three bulk queries, `manager_ids_for(group_ids)` (admins, owners, and appointed managers who are still members, from data-model.md `ReportManager.user_id`), and `manager?(group, user)`. Tiles whose query declares an internal parameter count as unavailable (R-05)
- [X] T031 Write TileAuthority specs (each status; owner demoted; appointed manager removed from group; report unshared, hidden or deleted; admin creator; params invalid after SQL edit; constant query count for 1 vs 20 tiles) in PLUGIN/spec/lib/discourse_data_explorer/dashboards/tile_authority_spec.rb
- [X] T032 [P] Implement `Dashboards::GroupLogger` (writes `GroupHistory` `custom` rows with the subjects from data-model.md "GroupHistory entries", masks emails as `j***@example.com`, uses `Discourse.system_user` with a "via manage link" prefix for anonymous actions, never writes keys) in PLUGIN/lib/discourse_data_explorer/dashboards/group_logger.rb, with a spec in PLUGIN/spec/lib/discourse_data_explorer/dashboards/group_logger_spec.rb
- [X] T033 In PLUGIN/plugin.rb add guardian methods `can_view_report_dashboard?(group)`, `can_manage_report_dashboard?(group)` and `can_appoint_report_managers?(group)` via `add_to_class(:guardian, …)` per research R-04 (all false while either feature setting is off), and call `register_group_history_custom_subjects` with every subject in data-model.md "GroupHistory entries" (depends on T006, T030)
- [X] T034 [P] Add guardian specs for the three methods across anonymous, non-member, member, appointed manager, owner and admin, with the feature on and off, in PLUGIN/spec/guardian_spec.rb
- [X] T035 Create `DashboardBaseController` in PLUGIN/app/controllers/discourse_data_explorer/dashboard_base_controller.rb: `requires_plugin`, `before_action :ensure_dashboards_enabled` (404), group lookup by `:group_name`, `ensure_can_view` (404 per contracts/http-api.md), `ensure_can_manage` (403), `ensure_can_appoint` (403), `RateLimiter::LimitExceeded` → 429 with `extras`

### Shared public-page plumbing (research R-15; used by US2, US5, US6)

- [X] T036 [P] Implement `Dashboards::PublicRateLimiter` (per IP: 60/min and 600/hour across public dashboard routes, 10/min for manage-page POSTs, 20/min for failed key lookups) in PLUGIN/lib/discourse_data_explorer/dashboards/public_rate_limiter.rb
- [X] T037 [P] Create the minimal public layout (no Ember, nonce-based inline styles for the light and dark schemes) in PLUGIN/app/views/layouts/discourse_data_explorer/public.html.erb and the generic "This link is no longer available" page with no tile, group or reason detail (FR-031) in PLUGIN/app/views/discourse_data_explorer/public/unavailable.html.erb
- [X] T038 Create `Public::BaseController` in PLUGIN/app/controllers/discourse_data_explorer/public/base_controller.rb: skip `check_xhr`, `redirect_to_login_if_required` and `preload_json`; set `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow` and `Referrer-Policy: no-referrer`; apply `PublicRateLimiter` (429 renders a plain page); `render_unavailable` (404) when either feature setting is off; add `:key` to filtered parameters (contracts/security-matrix.md "Secrets") (depends on T036, T037)

**Checkpoint**: Foundation ready. User stories can start.

---

## Phase 3: User Story 1 - Manager builds a team dashboard (Priority: P1) 🎯 MVP

**Goal**: A report manager builds a dashboard of tiles from reports shared with the group. Members open it instantly, with stored results refreshed in the background and related-object cards filtered for the viewer.

**Independent Test**: Enable the feature, share three reports with a group, build a three-tile dashboard as the owner, then as a plain member confirm every tile shows its stored result and that the page view runs no report (quickstart scenarios 1–7).

### Tests for User Story 1 ⚠️

- [X] T039 [P] [US1] Spec that `StoredResult` matches `PG::Result` for everything `DataExplorer.add_extra_data` uses (`fields`, `ftype`, `column_values`, `values`, `each_row`, `ntuples`), including JSON column detection, in PLUGIN/spec/lib/discourse_data_explorer/dashboards/stored_result_spec.rb
- [X] T040 [P] [US1] Spec `ResultPresenter#as_json`: a private-category post excerpt and title are hidden for a member and shown for an admin; an anonymous guardian sees no private relations; payload shape matches `TilePayload.result` in contracts/http-api.md. Put it in PLUGIN/spec/lib/discourse_data_explorer/dashboards/result_presenter_spec.rb
- [X] T041 [P] [US1] Spec `TileRefresher`: runs with `current_user: nil`; stores rows, OIDs, duration and `refreshed_at`; keeps the previous rows and sets `last_failed_at`/`last_error` on error or timeout; truncates over 1 MB; skips on `parameters_invalid`; calls `record_run!`. Put it in PLUGIN/spec/lib/discourse_data_explorer/dashboards/tile_refresher_spec.rb
- [X] T042 [P] [US1] Service specs for CreateTile and UpdateTile (query not shared with group, internal-param query refused, `days = "abc"` and missing required param rejected, title over 120 characters, 24-tile limit message names the limit, over-limit dashboard cannot add, UpdateTile sets creator to actor, GroupHistory logged) in PLUGIN/spec/services/discourse_data_explorer/dashboards/create_tile_spec.rb and update_tile_spec.rb (same directory)
- [X] T043 [P] [US1] Service specs for DestroyTile, UpdateLayout (dense positions, foreign tile ids rejected), RefreshTileNow (second call within 1 minute refused with `available_at`; 20/hour per manager) and RequestReportAccess (PM to admins, 5/hour per user, logged) in PLUGIN/spec/services/discourse_data_explorer/dashboards/destroy_tile_spec.rb, update_layout_spec.rb, refresh_tile_now_spec.rb and request_report_access_spec.rb (same directory)
- [X] T044 [P] [US1] Job specs: RefreshDashboardTiles respects the 200-per-15-min budget, picks oldest first (`refreshed_at NULLS FIRST, id`), skips non-`ok` tiles, dedupes through `refresh_enqueued_at`, and returns early when the feature is off. RefreshDashboardTile calls the refresher. Put them in PLUGIN/spec/jobs/scheduled/refresh_dashboard_tiles_spec.rb and PLUGIN/spec/jobs/regular/refresh_dashboard_tile_spec.rb
- [X] T045 [P] [US1] Request spec for DashboardsController: the role matrix from contracts/security-matrix.md (non-member and anonymous 404, member 200 with only `ok` tiles and no `creator`/`last_error`, RM sees every status); the report picker returns `this_group` plus read-only `other_groups` without SQL; layout returns 403 for members; zero `DataExplorer.run_query` calls on GET; constant query count from 3 to 12 tiles (`track_sql_queries`); `DashboardView` upsert. Put it in PLUGIN/spec/requests/dashboards/dashboards_controller_spec.rb
- [X] T046 [P] [US1] Request spec for DashboardTilesController create, update, destroy and refresh (201/200/204/202; 422 error types from contracts/http-api.md; 403 member; 429 with `available_at`) in PLUGIN/spec/requests/dashboards/dashboard_tiles_controller_spec.rb
- [X] T047 [P] [US1] Page object PLUGIN/spec/system/page_objects/pages/report_dashboard.rb and system spec PLUGIN/spec/system/report_dashboard_spec.rb: the Dashboard tab is default next to List, the owner adds three tiles through the picker, a parameter error is shown, the member sees tiles with "Refreshed N min ago" and no manager controls
- [X] T048 [P] [US1] QUnit component tests for the tile visualizations (table, number, bar, line), status badges and the absence of manager controls for members in PLUGIN/test/javascripts/components/report-dashboard/tile-test.gjs, and an acceptance test for the default Dashboard tab and the List tab in PLUGIN/test/javascripts/acceptance/report-dashboard-test.js

### Implementation for User Story 1

- [X] T049 [P] [US1] Implement `Dashboards::StoredResult` (a `PG::Result`-compatible adapter over data-model.md `TileResult.columns`, `TileResult.column_types` and `TileResult.rows`) in PLUGIN/lib/discourse_data_explorer/dashboards/stored_result.rb
- [X] T050 [US1] Implement `Dashboards::ResultPresenter.new(tile_result, guardian:)` with `as_json` (columns, rows, `result_count`, `truncated`, and `relations`/`colrender` from `DataExplorer.add_extra_data(stored, guardian:)`) per research R-07 in PLUGIN/lib/discourse_data_explorer/dashboards/result_presenter.rb (depends on T049)
- [X] T051 [US1] Implement `Dashboards::TileRefresher` per research R-06 in PLUGIN/lib/discourse_data_explorer/dashboards/tile_refresher.rb: check TileAuthority, re-cast data-model.md `DashboardTile.params`, run the query read-only with `current_user: nil`, and upsert data-model.md `TileResult.rows`, `TileResult.row_count`, `TileResult.truncated` (1 MB cap), `TileResult.duration_ms`, `TileResult.refreshed_at`, `TileResult.last_failed_at` and `TileResult.last_error` (via `QueryErrorFormatter`)
- [X] T052 [P] [US1] Implement `CreateTile` (`Service::Base`, following `.skills/discourse-service-authoring`) in PLUGIN/app/services/discourse_data_explorer/dashboards/create_tile.rb: policy `can_manage_report_dashboard?`; checks data-model.md `DashboardTile.query_id` (`Query.for_group(group).exists?`, no internal params) and `DashboardTile.params` (`cast_params`, with the parameter name in the error); enforces the `data_explorer_dashboard_max_tiles` limit; sets data-model.md `DashboardTile.position` to the end and `DashboardTile.creator_id` to the actor; lazily creates the dashboard; logs `report_dashboard_tile_created`
- [X] T053 [P] [US1] Implement `UpdateTile` in PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb with the same query and params checks as CreateTile, setting data-model.md `DashboardTile.creator_id` to the actor (FR-014) and logging `report_dashboard_tile_updated`
- [X] T054 [P] [US1] Implement `DestroyTile` (removes the tile, its result, share links and tile subscriptions; logs `report_dashboard_tile_removed`) in PLUGIN/app/services/discourse_data_explorer/dashboards/destroy_tile.rb
- [X] T055 [P] [US1] Implement `UpdateLayout` (takes `tiles: [{ id, position, size }]`, rejects ids from other dashboards, writes dense data-model.md `DashboardTile.position` and `DashboardTile.size` in one transaction) in PLUGIN/app/services/discourse_data_explorer/dashboards/update_layout.rb
- [X] T056 [P] [US1] Implement `RefreshTileNow` (per-tile `RateLimiter` of 1/min with `available_at`, a per-manager limit of 20/hour, enqueues `Jobs::RefreshDashboardTile` outside the budget) in PLUGIN/app/services/discourse_data_explorer/dashboards/refresh_tile_now.rb
- [X] T057 [P] [US1] Implement `RequestReportAccess` (query must be visible to the user through another group; sends a system PM to the `admins` group; 5/hour per user; logs `report_dashboard_access_requested`) in PLUGIN/app/services/discourse_data_explorer/dashboards/request_report_access.rb
- [X] T058 [P] [US1] Implement `Jobs::RefreshDashboardTile` (per-tile `DistributedMutex`, calls TileRefresher, clears data-model.md `DashboardTile.refresh_enqueued_at`) in PLUGIN/app/jobs/regular/refresh_dashboard_tile.rb
- [X] T059 [US1] Implement scheduled `Jobs::RefreshDashboardTiles` (every 1 minute; rolling Redis budget of `data_explorer_dashboard_refresh_batch_size` per 15 minutes; due-tile query from data-model.md "TileResult" on `TileResult.refreshed_at`; sets data-model.md `DashboardTile.refresh_enqueued_at`; exits early when the feature is off) in PLUGIN/app/jobs/scheduled/refresh_dashboard_tiles.rb (depends on T058)
- [X] T060 [P] [US1] Create `DashboardSerializer`, `DashboardTileSerializer` (RM-only fields `creator`, `last_error`, `embed_enabled`, `refresh_available_at`; members get only `ok` tiles) and `TileResultSerializer` (via ResultPresenter with the viewer's guardian) matching `DashboardPayload`/`TilePayload` in contracts/http-api.md, in PLUGIN/app/serializers/discourse_data_explorer/dashboard_serializer.rb, dashboard_tile_serializer.rb and tile_result_serializer.rb (same directory). Preload results, queries and authority in bulk (no N+1)
- [X] T061 [US1] Implement `DashboardsController < DashboardBaseController` (`show` records a DashboardView and returns DashboardPayload; `report_picker`; `access_requests` → 204; `layout` → 204) in PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb
- [X] T062 [US1] Implement `DashboardTilesController` (`create` 201, `update` 200, `destroy` 204, `refresh` 202) in PLUGIN/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb
- [X] T063 [US1] Add the dashboard, report-picker, access-requests, layout and tile routes (JSON defaults) under `/g/:group_name/reports/dashboard` in PLUGIN/config/routes.rb
- [X] T064 [P] [US1] Add `DashboardFields`, `DashboardTileFields` and `TileResultFields` interfaces matching contracts/http-api.md, with a compile-time type test, in PLUGIN/assets/javascripts/discourse/model-types.ts (follow `.skills/discourse-writing-typescript`)
- [X] T065 [P] [US1] Create the ajax wrappers for dashboard, picker, access request, layout and tile endpoints in PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js
- [X] T066 [US1] Make `group.reports` a parent with `dashboard` and `list` children in PLUGIN/assets/javascripts/discourse/group-reports-route-map.js. Move the existing list route and template from PLUGIN/assets/javascripts/discourse/routes/group/reports/index.js and templates/group/reports/index.gjs to routes/group/reports/list.js and templates/group/reports/list.gjs. Make index.js redirect to `dashboard` when `siteSettings.data_explorer_dashboards_enabled`, otherwise to `list`. Add the Dashboard/List tabs with `DPageSubheader` and `DNavItem` in PLUGIN/assets/javascripts/discourse/templates/group/reports.gjs
- [X] T067 [US1] Create the dashboard route and template in PLUGIN/assets/javascripts/discourse/routes/group/reports/dashboard.js and PLUGIN/assets/javascripts/discourse/templates/group/reports/dashboard.gjs
- [X] T068 [P] [US1] Create the tile visualization components in PLUGIN/assets/javascripts/discourse/components/report-dashboard/: tile-table.gjs (reuses `query-row-content` and the result-type components with `relations`/`colrender`), tile-number.gjs (first cell), and tile-visualization.gjs (dispatch; bar and line through `data-explorer-chart.gjs` and the `chart-helpers.js` column inference). Render titles and values only with `{{}}`
- [X] T069 [P] [US1] Create PLUGIN/assets/javascripts/discourse/components/report-dashboard/tile-status.gjs, which shows "Refreshed N min ago", "Waiting for first refresh", "Last refresh failed" (managers), "Report no longer available to this group", "Needs a new owner" and "Parameters need updating"
- [X] T070 [P] [US1] Create the FormKit `DModal` tile editor (report, parameters via `param-input-form.gjs`, visualization, title of up to 120 characters, size, server-side parameter errors) in PLUGIN/assets/javascripts/discourse/components/report-dashboard/tile-editor-modal.gjs and the picker ("This group's reports", plus a read-only "Your other reports" list with **Request access**) in PLUGIN/assets/javascripts/discourse/components/report-dashboard/report-picker.gjs
- [X] T071 [US1] Create PLUGIN/assets/javascripts/discourse/components/report-dashboard/tile.gjs (header, menu with edit, remove and **Refresh now** with its next-available time, status, visualization) and PLUGIN/assets/javascripts/discourse/components/report-dashboard/dashboard.gjs (CSS grid; **Add tile**, disabled at the limit with a message naming it; reordering with `dDragAndDropSource`/`dDragAndDropTarget` and a keyboard "Move earlier"/"Move later" fallback; debounced layout save; manager controls only when `can_manage`) (depends on T068–T070)
- [X] T072 [P] [US1] Style the grid (4 columns, 2 on narrow screens), tile sizes as standalone modifiers, and the tile header and status with colour variables only, following `.skills/discourse-writing-html-css`, in PLUGIN/assets/stylesheets/report-dashboard.scss
- [X] T073 [US1] Add every US1 string in sentence case under `js.explorer.dashboard.*` in PLUGIN/config/locales/client.en.yml and under `explorer.dashboard.*` (errors, access-request PM, tile-limit message) in PLUGIN/config/locales/server.en.yml

**Checkpoint**: US1 works on its own as the MVP. Run T039–T048.

---

## Phase 4: User Story 2 - Member subscribes to a tile or dashboard (Priority: P1)

**Goal**: A member subscribes themselves to a tile or the whole dashboard and receives a PM on schedule, with a stable manage link that can pause, resume, change format and time, or unsubscribe.

**Independent Test**: As a member, subscribe to a tile, move `next_delivery_at` into the past, run the delivery job and confirm one correct PM arrives. Use the manage link to pause and confirm nothing is sent at the next run (quickstart scenarios 8–9).

### Tests for User Story 2 ⚠️

- [X] T074 [P] [US2] Spec `Dashboards::Schedule.next_after` for daily; weekdays (Mon–Fri in the effective timezone); weekly; monthly on the 29th–31st clamped to the month's end; a DST gap moving to the next valid minute; an ambiguous time taking the first occurrence; and recipient time and timezone overrides. Put it in PLUGIN/spec/lib/discourse_data_explorer/dashboards/schedule_spec.rb
- [X] T075 [P] [US2] Spec `ResultToMarkdown.convert` with `guardian:` (denied relations render as a bare id; output unchanged without `guardian:`) in PLUGIN/spec/result_to_markdown_spec.rb
- [X] T076 [P] [US2] Spec `Dashboards::DeliveryBuilder` PM output per contracts/deliveries.md: subject format and date in the recipient timezone; 100-row cap with "Showing 100 of N rows."; refresh-age and failed notes; a one-cell Number table; charts as tables; non-`ok` tiles omitted; "waiting for first refresh" note; `csv`-only body; CSV upload only when the format includes it; footer manage URL identical across builds; markup escaped. Put it in PLUGIN/spec/lib/discourse_data_explorer/dashboards/delivery_builder_spec.rb
- [X] T077 [P] [US2] Service specs for CreateSubscription (self path: member subscribes self; `usernames` or `emails` from a non-RM give 403; recipient `next_delivery_at` computed), UpdateSubscription and DestroySubscription (owner of the self-subscription or RM only) in PLUGIN/spec/services/discourse_data_explorer/dashboards/create_subscription_spec.rb, update_subscription_spec.rb and destroy_subscription_spec.rb (same directory)
- [X] T078 [P] [US2] Service specs for the manage-link actions pause, resume (clears `paused_reason`), update_preferences (blank clears the override; recomputes `next_delivery_at`) and unsubscribe (deletes the row and logs "via manage link") in PLUGIN/spec/services/discourse_data_explorer/dashboards/manage_link/pause_spec.rb, resume_spec.rb, update_preferences_spec.rb and unsubscribe_spec.rb (same directory)
- [X] T079 [P] [US2] Job specs: DeliverDashboardSubscriptions selects due, unpaused, confirmed recipients, advances `next_delivery_at` before enqueueing, and is at most once. DeliverDashboardSubscription skips members who left, suspended, deactivated or staged users, and users with PMs from system disabled (recording skipped rows with reasons); applies skip-when-empty; refreshes inline any tile older than 15 minutes; delivers a dashboard subscription in dashboard order; records `topic_id`. Put them in PLUGIN/spec/jobs/scheduled/deliver_dashboard_subscriptions_spec.rb and PLUGIN/spec/jobs/regular/deliver_dashboard_subscription_spec.rb
- [X] T080 [P] [US2] Request spec for DashboardSubscriptionsController (a member sees only their own subscriptions; create, update and delete permissions; 422 schedule validation) in PLUGIN/spec/requests/dashboards/dashboard_subscriptions_controller_spec.rb
- [X] T081 [P] [US2] Request spec for Public::ManageLinksController: two GETs change no state; an unknown or badly shaped key gives 404 unavailable; POSTs need a CSRF token and redirect 303; the page never lists other recipients; the feature off gives unavailable; rate limits give 429; the common headers are present. Put it in PLUGIN/spec/requests/public/manage_links_controller_spec.rb
- [X] T082 [P] [US2] Extend PLUGIN/spec/system/report_dashboard_spec.rb and its page object with a member subscribing to a tile (every weekday 08:30 Europe/Madrid, Table + CSV), and add a QUnit test for subscribe-modal validation in PLUGIN/test/javascripts/components/report-dashboard/subscribe-modal-test.gjs

### Implementation for User Story 2

- [X] T083 [P] [US2] Implement `Dashboards::Schedule.next_after(now, subscription:, recipient:)` per research R-10, using data-model.md `DashboardSubscription.frequency`, `DashboardSubscription.time_of_day_minutes`, `DashboardSubscription.timezone`, `DashboardSubscription.day_of_week` and `DashboardSubscription.day_of_month` (clamped at runtime), with overrides from data-model.md `SubscriptionRecipient.time_override_minutes` and `SubscriptionRecipient.timezone_override`, in PLUGIN/lib/discourse_data_explorer/dashboards/schedule.rb
- [X] T084 [P] [US2] Add an optional `guardian:` keyword (default `nil`, so existing automations are unchanged) to `ResultToMarkdown.convert` in PLUGIN/lib/discourse_data_explorer/result_to_markdown.rb
- [X] T085 [US2] Add `ResultPresenter#to_markdown(limit: 100)` (via `ResultToMarkdown.convert(stored, guardian:)`) and a `to_csv` that covers all stored rows, in PLUGIN/lib/discourse_data_explorer/dashboards/result_presenter.rb (depends on T084)
- [X] T086 [US2] Implement `Dashboards::DeliveryBuilder` (PM title and raw body per contracts/deliveries.md; one CSV upload per tile through `UploadCreator` with `type: "csv_export"` for `csv`/`table_and_csv` per data-model.md `SubscriptionRecipient.format`; footer with the manage URL from `SecretKey` and data-model.md `SubscriptionRecipient.manage_key_nonce`) in PLUGIN/lib/discourse_data_explorer/dashboards/delivery_builder.rb (depends on T085)
- [X] T087 [US2] Implement `CreateSubscription` (self path) in PLUGIN/app/services/discourse_data_explorer/dashboards/create_subscription.rb: parse `time_of_day` into data-model.md `DashboardSubscription.time_of_day_minutes`; default data-model.md `DashboardSubscription.day_of_week` to today's weekday when weekly; set data-model.md `DashboardSubscription.creator_id`; create one recipient with data-model.md `SubscriptionRecipient.added_via` `self`, `SubscriptionRecipient.user_id` equal to the actor, `SubscriptionRecipient.confirmed_at` set to now, a new `SubscriptionRecipient.manage_key_nonce`/`SubscriptionRecipient.manage_key_digest`, and `SubscriptionRecipient.next_delivery_at` from Schedule; refuse `usernames`/`emails` from non-RMs with 403; log `report_dashboard_subscription_created`
- [X] T088 [P] [US2] Implement `UpdateSubscription` (recomputes `next_delivery_at` for every recipient; logs) and `DestroySubscription` (logs) in PLUGIN/app/services/discourse_data_explorer/dashboards/update_subscription.rb and destroy_subscription.rb (same directory)
- [X] T089 [P] [US2] Implement the manage-link services `Pause`, `Resume`, `UpdatePreferences` and `Unsubscribe`, which look up the recipient by `SecretKey` digest of data-model.md `SubscriptionRecipient.manage_key_digest` and update data-model.md `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.paused_reason`, `SubscriptionRecipient.format`, `SubscriptionRecipient.time_override_minutes`, `SubscriptionRecipient.timezone_override` and `SubscriptionRecipient.next_delivery_at`, in PLUGIN/app/services/discourse_data_explorer/dashboards/manage_link/pause.rb, resume.rb, update_preferences.rb and unsubscribe.rb (same directory)
- [X] T090 [US2] Implement `Jobs::DeliverDashboardSubscription(recipient_id, scheduled_for)` following the decision order in contracts/deliveries.md and data-model.md "Delivery eligibility" for account recipients: insert the `DashboardDelivery` row first (unique per data-model.md `DashboardDelivery.scheduled_for`); resolve tiles with TileAuthority; refresh stale tiles inline; apply data-model.md `DashboardSubscription.skip_when_empty`; send through `PostCreator` from `Discourse.system_user`; record data-model.md `DashboardDelivery.status`, `DashboardDelivery.reason`, `DashboardDelivery.topic_id` and `DashboardDelivery.delivered_at`, and `SubscriptionRecipient.last_delivered_at`. Put it in PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb (depends on T086)
- [X] T091 [US2] Implement scheduled `Jobs::DeliverDashboardSubscriptions` (every 1 minute; exits when the feature is off; selects due recipients with the partial index on data-model.md `SubscriptionRecipient.next_delivery_at`; advances it with Schedule before enqueueing) in PLUGIN/app/jobs/scheduled/deliver_dashboard_subscriptions.rb (depends on T090)
- [X] T092 [P] [US2] Create `DashboardSubscriptionSerializer` and `SubscriptionRecipientSerializer` (`SubscriptionPayload` from contracts/http-api.md; a member's own view omits other recipients) in PLUGIN/app/serializers/discourse_data_explorer/dashboard_subscription_serializer.rb and subscription_recipient_serializer.rb (same directory)
- [X] T093 [US2] Implement `DashboardSubscriptionsController < DashboardBaseController` (`index`, `create` 201, `update` 200, `destroy` 204) in PLUGIN/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb
- [X] T094 [US2] Implement `Public::ManageLinksController < Public::BaseController` (side-effect-free `show`; `pause`, `resume`, `preferences` and `unsubscribe` POSTs with CSRF that redirect 303 with a flash, or render the unsubscribed page), plus PLUGIN/app/views/discourse_data_explorer/public/manage.html.erb (title, schedule, this recipient's settings and forms only; ERB `<%= %>` only) and PLUGIN/app/views/discourse_data_explorer/public/unsubscribed.html.erb, in PLUGIN/app/controllers/discourse_data_explorer/public/manage_links_controller.rb
- [X] T095 [US2] Add the subscription routes under `/g/:group_name/reports/dashboard/subscriptions` and the `/data-explorer/subscriptions/manage/:key` GET and POST routes in PLUGIN/config/routes.rb
- [X] T096 [P] [US2] Add `SubscriptionFields` and `RecipientFields` with a type test in PLUGIN/assets/javascripts/discourse/model-types.ts, and subscription ajax wrappers in PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js
- [X] T097 [US2] Create the FormKit `DModal` PLUGIN/assets/javascripts/discourse/components/report-dashboard/subscribe-modal.gjs (frequency, time, timezone, day of week or month, format, **Skip when empty**) and PLUGIN/assets/javascripts/discourse/components/report-dashboard/subscriptions-panel.gjs (the member's own subscriptions with edit and delete). Wire **Subscribe** into tile.gjs and dashboard.gjs in the same directory
- [X] T098 [US2] Add the US2 strings (sentence case) to PLUGIN/config/locales/client.en.yml, and the delivery subject, body notes, footer, manage page and unsubscribed page strings to PLUGIN/config/locales/server.en.yml

**Checkpoint**: US1 and US2 both work on their own.

---

## Phase 5: User Story 3 - Access removal takes effect everywhere (Priority: P1)

**Goal**: Unsharing a report, hiding or deleting it, or a creator losing the manager role immediately stops every surface from serving the affected data. Stored results are discarded where FR-013 requires, managers can take tiles over, and group deletion cleans up.

**Independent Test**: Create a tile and a subscription for one report, unshare the report from the group, then check the dashboard and run the delivery job. Demote the creator and confirm "Needs a new owner" and **Take over** (quickstart scenarios 10–11 and 19). The share-link and embed parts of this story are verified in US5 (T138) and US6 (T153) once those surfaces exist.

### Tests for User Story 3 ⚠️

- [X] T099 [P] [US3] Spec `Jobs::DiscardTileResultsForQuery` (deletes results only for tiles whose status is `report_unavailable`) in PLUGIN/spec/jobs/regular/discard_tile_results_for_query_spec.rb
- [X] T100 [P] [US3] Extend the specs for the existing services to assert that the discard job is enqueued (after group removal or replacement, after a hidden or group change, after destroy) in PLUGIN/spec/services/remove_query_groups_spec.rb, replace_query_groups_spec.rb, update_query_spec.rb and destroy_query_spec.rb (same directory)
- [X] T101 [P] [US3] Service spec for TakeOverTile (only RMs; sets creator; tile becomes `ok` and is queued for refresh; logged) in PLUGIN/spec/services/discourse_data_explorer/dashboards/take_over_tile_spec.rb
- [X] T102 [P] [US3] Spec `Jobs::DestroyGroupDashboard` (removes the dashboard, tiles, results, subscriptions, recipients, share links, deliveries and views in batches) and the `:group_destroyed` and `:user_removed_from_group` event hooks (an appointed manager's row is deleted) in PLUGIN/spec/jobs/regular/destroy_group_dashboard_spec.rb and PLUGIN/spec/integration/dashboard_events_spec.rb
- [X] T103 [P] [US3] Security request spec in PLUGIN/spec/requests/dashboards/access_removal_spec.rb covering, within the same request cycle: (a) unsharing the report hides the tile from members, shows `report_unavailable` to RMs with no `result` key, and discards the stored row; (b) demoting the creator (owner flag removed, appointment removed, user leaves the group) gives `needs_new_owner` with no data; (c) resharing plus take-over restores it; (d) the delivery job omits the tile and skips recipients who left the group; (e) with `data_explorer_dashboards_enabled` off, every dashboard endpoint returns 404 and both scheduled jobs exit
- [X] T104 [P] [US3] QUnit test that managers see "Report no longer available to this group" and "Needs a new owner" with **Take over**, and members see neither, in PLUGIN/test/javascripts/components/report-dashboard/tile-status-test.gjs

### Implementation for User Story 3

- [X] T105 [P] [US3] Implement `Jobs::DiscardTileResultsForQuery(query_id)` (finds tiles for the query, runs TileAuthority, `delete_all` results for `report_unavailable`) in PLUGIN/app/jobs/regular/discard_tile_results_for_query.rb
- [X] T106 [US3] Add a final step that enqueues `Jobs::DiscardTileResultsForQuery` to the existing services in PLUGIN/app/services/discourse_data_explorer/remove_query_groups.rb, replace_query_groups.rb, update_query.rb (only on a group or `hidden` change) and destroy_query.rb (same directory) (depends on T105)
- [X] T107 [US3] Make TileRefresher (PLUGIN/lib/discourse_data_explorer/dashboards/tile_refresher.rb) delete the result when the status is `report_unavailable`, and make DashboardsController#show (PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb) enqueue `DiscardTileResultsForQuery` when it serves a `report_unavailable` tile that still has a stored result (research R-03 discard paths 1 and 3)
- [X] T108 [P] [US3] Implement `TakeOverTile` (sets data-model.md `DashboardTile.creator_id` to the actor, clears data-model.md `DashboardTile.refresh_enqueued_at` so the tile is refreshed, logs `report_dashboard_tile_updated`) in PLUGIN/app/services/discourse_data_explorer/dashboards/take_over_tile.rb
- [X] T109 [US3] Add the `take_over` action (200 TilePayload) to PLUGIN/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb and its route `POST …/tiles/:id/take-over` to PLUGIN/config/routes.rb
- [X] T110 [P] [US3] Implement `Jobs::DestroyGroupDashboard(group_id)` (batch deletes with `in_batches`/`delete_all`) in PLUGIN/app/jobs/regular/destroy_group_dashboard.rb
- [X] T111 [US3] In PLUGIN/plugin.rb, register `DiscourseEvent.on(:group_destroyed)` to enqueue DestroyGroupDashboard and `DiscourseEvent.on(:user_removed_from_group)` to delete the matching `ReportManager` row (research R-04, R-18) (depends on T110)
- [X] T112 [US3] Add the **Take over** action to PLUGIN/assets/javascripts/discourse/components/report-dashboard/tile-status.gjs and tile.gjs (same directory), the `takeOverTile` wrapper to PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js, and the strings to PLUGIN/config/locales/client.en.yml

**Checkpoint**: P1 complete. The dashboard and self subscriptions respect access removal.

---

## Phase 6: User Story 4 - Manager subscribes the team and outside readers (Priority: P2)

**Goal**: Managers create subscriptions for group members and confirmed external email addresses. Recipients manage their own delivery, confirm, and add colleagues, within caps, through the manage link.

**Independent Test**: As a manager, create a subscription with two members and two external addresses. Each address gets only a confirmation until it confirms, then gets content at the next run. Add a colleague from a manage link and confirm the creator is notified (quickstart scenario 12).

### Tests for User Story 4 ⚠️

- [X] T113 [P] [US4] Extend PLUGIN/spec/services/discourse_data_explorer/dashboards/create_subscription_spec.rb with the manager path: `usernames` must be current members (422 `not_a_member`); emails are normalized and stored once; the per-subscription limit (422 `too_many_external_recipients`); the per-group 24-hour cap (422 `external_recipient_daily_cap`); public sharing off (403 `public_sharing_disabled`); confirmation mail sent with no report data; an address that matches a forum account stays email-only
- [X] T114 [P] [US4] Service specs for RemoveRecipient, TakeOverSubscription, manage_link/Confirm (sets `confirmed_at`; computes `next_delivery_at`; only by POST) and manage_link/AddColleague (caps; public sharing on; confirmation sent; creator notified by PM; logged "via manage link") in PLUGIN/spec/services/discourse_data_explorer/dashboards/remove_recipient_spec.rb, take_over_subscription_spec.rb, manage_link/confirm_spec.rb and manage_link/add_colleague_spec.rb (same directory)
- [X] T115 [P] [US4] Mailer spec for `DashboardMailer` (confirmation has no report data; delivery HTML table escapes markup; inline CSV attachment; text part; sent through `Email::Sender` with `data_explorer_dashboard_delivery` so an `EmailLog` exists) in PLUGIN/spec/mailers/discourse_data_explorer/dashboard_mailer_spec.rb
- [X] T116 [P] [US4] Extend PLUGIN/spec/jobs/regular/deliver_dashboard_subscription_spec.rb: email recipients get email with anonymous card filtering; unconfirmed recipients are never selected; public sharing off skips with `public_sharing_off`; a creator who is no longer a manager skips non-self recipients with `creator_not_manager` while self recipients still receive; `email_log_id` is recorded
- [X] T117 [P] [US4] Spec the bounce handling (an `:email_bounce` for a dashboard email adds soft or hard bounce score and pauses with `bounced` at the threshold) in PLUGIN/spec/integration/dashboard_bounce_spec.rb
- [X] T118 [P] [US4] Extend PLUGIN/spec/requests/dashboards/dashboard_subscriptions_controller_spec.rb (RM sees all subscriptions and recipients; take-over; recipient removal; a non-RM adding others gets 403) and PLUGIN/spec/requests/public/manage_links_controller_spec.rb (confirm and colleagues POSTs; GET never confirms; another recipient's identity never shown)

### Implementation for User Story 4

- [X] T119 [US4] Extend `CreateSubscription` with the manager path in PLUGIN/app/services/discourse_data_explorer/dashboards/create_subscription.rb: data-model.md `SubscriptionRecipient.user_id` must be a current member; data-model.md `SubscriptionRecipient.email` is normalized, unique per subscription, limited by `data_explorer_dashboard_max_external_recipients` (counted under `lock`) and by `data_explorer_dashboard_daily_external_recipient_cap` (via data-model.md `SubscriptionRecipient.created_at` across the group); data-model.md `SubscriptionRecipient.added_via` `manager` with `SubscriptionRecipient.added_by_id`; external recipients start with `SubscriptionRecipient.confirmed_at` null; send the confirmation; log `report_dashboard_recipient_added` with a masked address
- [X] T120 [P] [US4] Implement `RemoveRecipient` (RM only; logs `report_dashboard_recipient_removed`) and `TakeOverSubscription` (sets data-model.md `DashboardSubscription.creator_id` to the actor; logs `report_dashboard_subscription_updated`) in PLUGIN/app/services/discourse_data_explorer/dashboards/remove_recipient.rb and take_over_subscription.rb (same directory)
- [X] T121 [P] [US4] Implement manage_link `Confirm` (sets data-model.md `SubscriptionRecipient.confirmed_at` and computes `SubscriptionRecipient.next_delivery_at`) and `AddColleague` (data-model.md `SubscriptionRecipient.added_via` `colleague` with a null `SubscriptionRecipient.added_by_id`; the same email limits and normalization as T119; sends the confirmation; notifies the subscription creator by PM; logs "via manage link") in PLUGIN/app/services/discourse_data_explorer/dashboards/manage_link/confirm.rb and add_colleague.rb (same directory)
- [X] T122 [P] [US4] Add `ResultPresenter#to_html_table(limit: 100)` (ERB-escaped cells, anonymous-guardian relation labels) in PLUGIN/lib/discourse_data_explorer/dashboards/result_presenter.rb
- [X] T123 [US4] Implement `DashboardMailer` (`ActionMailer::Base` + `Email::BuildEmailHelper`, modelled on plugins/discourse-ai/app/mailers/ai_report_mailer.rb) with `confirmation` and `delivery` actions (inline CSV attachments) in PLUGIN/app/mailers/discourse_data_explorer/dashboard_mailer.rb, with templates in PLUGIN/app/views/discourse_data_explorer/dashboard_mailer/ (confirmation and delivery, HTML and text) following contracts/deliveries.md (depends on T122)
- [X] T124 [US4] Add the email branch to `DeliveryBuilder` (PLUGIN/lib/discourse_data_explorer/dashboards/delivery_builder.rb) and `Jobs::DeliverDashboardSubscription` (PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb): send through `Email::Sender.new(message, :data_explorer_dashboard_delivery)`; apply the external eligibility rules from data-model.md "Delivery eligibility"; skip non-self recipients while data-model.md `DashboardSubscription.creator_id` is not a manager; record data-model.md `DashboardDelivery.email_log_id` (depends on T123)
- [X] T125 [US4] In PLUGIN/plugin.rb, register `DiscourseEvent.on(:email_bounce)` for the dashboard email types. It adds `soft_bounce_score`/`hard_bounce_score` to data-model.md `SubscriptionRecipient.bounce_score` and, at `bounce_score_threshold`, sets `SubscriptionRecipient.paused_at` and `SubscriptionRecipient.paused_reason` to `bounced` (research R-12)
- [X] T126 [US4] Add the `take_over` and recipient `destroy` actions to PLUGIN/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb and their routes to PLUGIN/config/routes.rb
- [X] T127 [US4] Add the `confirm` and `colleagues` POST actions to PLUGIN/app/controllers/discourse_data_explorer/public/manage_links_controller.rb and their routes to PLUGIN/config/routes.rb. Add the **Confirm** button (until confirmed) and the **Add a colleague** form (shown only while under the limit and with public sharing on) to PLUGIN/app/views/discourse_data_explorer/public/manage.html.erb
- [X] T128 [US4] Extend PLUGIN/assets/javascripts/discourse/components/report-dashboard/subscribe-modal.gjs with manager-only member and email fields (showing the limit), and PLUGIN/assets/javascripts/discourse/components/report-dashboard/subscriptions-panel.gjs with every group subscription, its recipients (with `added_via` and confirmed or paused state), recipient removal, and "Needs a new owner" with **Take over**. Add the wrappers to PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js
- [X] T129 [US4] Add the US4 strings to PLUGIN/config/locales/client.en.yml and the confirmation email, colleague notification PM and manage-page confirm/colleague strings to PLUGIN/config/locales/server.en.yml

**Checkpoint**: Manager and external subscriptions work. US1–US4 are each testable on their own.

---

## Phase 7: User Story 5 - Share link for people without an account (Priority: P2)

**Goal**: A manager creates an expiring or permanent share link for a tile. Signed-out visitors see the tile and can download its CSV, until the link expires, is revoked or is blocked.

**Independent Test**: Create a share link, open it signed out, download the CSV, revoke the link and confirm the generic unavailable page (quickstart scenarios 13 and 15).

### Tests for User Story 5 ⚠️

- [X] T130 [P] [US5] Spec `Dashboards::SvgChart` (bar and line output; titles, labels and values escaped in `<text>` nodes; no script) in PLUGIN/spec/lib/discourse_data_explorer/dashboards/svg_chart_spec.rb
- [X] T131 [P] [US5] Service specs for CreateShareLink (expiry 7/30/90/never, default 90; public sharing off gives 403; logged without the key), RevokeShareLink and TakeOverShareLink in PLUGIN/spec/services/discourse_data_explorer/dashboards/create_share_link_spec.rb, revoke_share_link_spec.rb and take_over_share_link_spec.rb (same directory)
- [X] T132 [P] [US5] Request spec for TileSharingController share-link actions (the sharing GET lists only active links with expiry, creator, view count and status; URL re-derived; 403 for members) in PLUGIN/spec/requests/dashboards/tile_sharing_controller_spec.rb
- [X] T133 [P] [US5] Request spec for Public::ShareLinksController in PLUGIN/spec/requests/public/share_links_controller_spec.rb: the signed-out view shows title, result, refresh age and **Download CSV**; private-post relations filtered as for an anonymous visitor; the view count rises at most once per IP per hour; the CSV holds all rows; the link survives rename, resize, reorder and report edits; the same generic 404 page with no tile detail for unknown, expired, revoked, deleted-tile, non-`ok`, link-creator-demoted, feature-off and public-sharing-off cases; a malformed key gets 404 without a DB lookup; markup in titles and cells is escaped; the common headers are present
- [X] T134 [P] [US5] Extend PLUGIN/spec/system/report_dashboard_spec.rb and its page object with a manager creating a share link and opening it signed out

### Implementation for User Story 5

- [X] T135 [P] [US5] Implement `Dashboards::SvgChart` (static bar and line SVG with escaped text nodes, plus a `<details>` data table) in PLUGIN/lib/discourse_data_explorer/dashboards/svg_chart.rb
- [X] T136 [P] [US5] Implement `CreateShareLink` (sets data-model.md `ShareLink.expires_at` from `expires_in` and `ShareLink.creator_id`; generates data-model.md `ShareLink.key_nonce` and `ShareLink.key_digest` with SecretKey `share`; requires public sharing; logs `report_dashboard_share_link_created`), `RevokeShareLink` (sets data-model.md `ShareLink.revoked_at`; logs) and `TakeOverShareLink` (sets data-model.md `ShareLink.creator_id` to the actor; keeps the key) in PLUGIN/app/services/discourse_data_explorer/dashboards/create_share_link.rb, revoke_share_link.rb and take_over_share_link.rb (same directory)
- [X] T137 [P] [US5] Create `ShareLinkSerializer` (`ShareLinkPayload` from contracts/http-api.md, with `url` re-derived from the nonce and `status` `active | needs_new_owner`) in PLUGIN/app/serializers/discourse_data_explorer/share_link_serializer.rb
- [X] T138 [US5] Implement `TileSharingController < DashboardBaseController` (`show` returning share links plus `public_sharing_enabled`/`embedding_available`; share-link `create` 201, `destroy` 204, `take_over` 200) in PLUGIN/app/controllers/discourse_data_explorer/tile_sharing_controller.rb, and extend PLUGIN/spec/requests/dashboards/access_removal_spec.rb so share links of an unshared tile and of a demoted link creator return the unavailable page (US3-1, US3-2)
- [X] T139 [US5] Implement `Public::ShareLinksController < Public::BaseController` (`show` HTML and `.csv`; usable-link check from data-model.md "ShareLink"; anonymous `ResultPresenter`; once-per-IP-per-hour view counting through `ShareLink#increment_views!`) in PLUGIN/app/controllers/discourse_data_explorer/public/share_links_controller.rb, with PLUGIN/app/views/discourse_data_explorer/public/share.html.erb (Number, Table or SvgChart; refresh age; CSV link; ERB `<%= %>` only)
- [X] T140 [US5] Add the sharing and share-link routes and `/data-explorer/s/:key` (with a `.csv` format) to PLUGIN/config/routes.rb
- [X] T141 [P] [US5] Add `ShareLinkFields` with a type test to PLUGIN/assets/javascripts/discourse/model-types.ts and the sharing wrappers to PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js
- [X] T142 [US5] Create the FormKit `DModal` PLUGIN/assets/javascripts/discourse/components/report-dashboard/sharing-modal.gjs (share-links section: expiry choice defaulting to 90 days; active links with copy, expiry, creator and views; revoke; **Take over** for "Needs a new owner"; disabled with an explanation when public sharing is off), and add **Sharing** to the manager tile menu in PLUGIN/assets/javascripts/discourse/components/report-dashboard/tile.gjs
- [X] T143 [US5] Add the US5 strings to PLUGIN/config/locales/client.en.yml and the share-page strings to PLUGIN/config/locales/server.en.yml

**Checkpoint**: Share links work on their own on top of US1.

---

## Phase 8: User Story 6 - Tile embedded on an approved intranet page (Priority: P2)

**Goal**: A manager turns on embedding for a tile and gets a snippet whose address holds a regenerable secret key. Browsers frame it only on approved embedding hosts.

**Independent Test**: Approve a host, enable embedding, load the snippet on the approved host and on an unapproved host, then regenerate the key and confirm the old snippet shows nothing (quickstart scenario 14).

### Tests for User Story 6 ⚠️

- [X] T144 [P] [US6] Service specs for UpdateEmbedding (no `EmbeddableHost` gives 422 `no_embeddable_hosts`; public sharing off gives 403; first enable sets the nonce and owner; disable is logged), RegenerateEmbedKey (new nonce; old digest no longer matches) and TakeOverEmbed in PLUGIN/spec/services/discourse_data_explorer/dashboards/update_embedding_spec.rb, regenerate_embed_key_spec.rb and take_over_embed_spec.rb (same directory)
- [X] T145 [P] [US6] Request spec for Public::EmbedsController in PLUGIN/spec/requests/public/embeds_controller_spec.rb: no `X-Frame-Options`; CSP `frame-ancestors` lists the approved hosts even with `embed_any_origin` on; an unapproved `Referer` gets the unavailable page with `frame-ancestors 'none'`; a missing referrer is allowed; `scheme=dark` applies and unknown values fall back to light; "Open in Discourse" appears only for a member session and the data is identical; an old key after regenerate or disable gets the unavailable page; an embed owner who is no longer a manager gets unavailable; the tile number never works as a key
- [X] T146 [P] [US6] Extend PLUGIN/spec/requests/dashboards/tile_sharing_controller_spec.rb with the embed actions (`EmbedPayload` snippet contains the key and the notice; `embedding_available` false with no hosts)

### Implementation for User Story 6

- [X] T147 [P] [US6] Implement `UpdateEmbedding` (sets data-model.md `DashboardTile.embed_enabled`; on first enable generates data-model.md `DashboardTile.embed_key_nonce` and `DashboardTile.embed_key_digest` with SecretKey `embed`; sets data-model.md `DashboardTile.embed_owner_id`; requires `EmbeddableHost.exists?` and public sharing; logs enabled/disabled), `RegenerateEmbedKey` (replaces `DashboardTile.embed_key_nonce`/`DashboardTile.embed_key_digest` and sets `DashboardTile.embed_owner_id`; logs `report_dashboard_embedding_key_regenerated`) and `TakeOverEmbed` (sets data-model.md `DashboardTile.embed_owner_id`) in PLUGIN/app/services/discourse_data_explorer/dashboards/update_embedding.rb, regenerate_embed_key.rb and take_over_embed.rb (same directory)
- [X] T148 [P] [US6] Create `TileEmbedSerializer` (`EmbedPayload`: `enabled`, `snippet` per contracts/public-pages.md with the escaped title, `url`, `owner`, `status`) in PLUGIN/app/serializers/discourse_data_explorer/tile_embed_serializer.rb
- [X] T149 [US6] Add the `embed` (PUT), `regenerate_embed` and `take_over_embed` actions to PLUGIN/app/controllers/discourse_data_explorer/tile_sharing_controller.rb, and include `embed` in its `show` response
- [X] T150 [US6] Implement `Public::EmbedsController < Public::BaseController` (digest lookup on data-model.md `DashboardTile.embed_key_digest`; requires `embed_enabled`, an `ok` tile and an embed owner who is a manager; referrer check with `EmbeddableHost.url_allowed?`; removes `X-Frame-Options` and sets its own CSP with `EmbeddableHost` frame ancestors and a style nonce; `scheme`; "Open in Discourse" with `target="_top"` when `current_user&.guardian&.can_view_report_dashboard?`) in PLUGIN/app/controllers/discourse_data_explorer/public/embeds_controller.rb, with PLUGIN/app/views/discourse_data_explorer/public/embed.html.erb
- [X] T151 [US6] Add the tile embed routes and `/data-explorer/embed/:key` to PLUGIN/config/routes.rb
- [X] T152 [US6] Add the embedding section to PLUGIN/assets/javascripts/discourse/components/report-dashboard/sharing-modal.gjs (an **Allow embedding** toggle, disabled with "An admin must approve a host first" when no host exists; the snippet with copy; the notice "Anyone who has this address can see this tile."; **Regenerate embed key**; **Take over**), the wrappers to PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js, and the strings to PLUGIN/config/locales/client.en.yml and server.en.yml
- [X] T153 [US6] Extend PLUGIN/spec/requests/dashboards/access_removal_spec.rb so embeds of an unshared tile and of a demoted embed owner return the unavailable page (US3-1, US3-2)

**Checkpoint**: Embeds work on their own on top of US1.

---

## Phase 9: User Story 7 - Export and import a dashboard between sites (Priority: P3)

**Goal**: A manager exports a dashboard as `<group>.dcdashboard.json` and imports it elsewhere. A non-admin import only attaches tiles to matching reports already shared with the group. An admin import creates missing reports.

**Independent Test**: Export a dashboard. Import it as a non-admin manager (a) with every report present, which succeeds, and (b) with one report missing, which is blocked with a request option. Repeat (b) as an admin, which succeeds and creates the report (quickstart scenario 16).

### Tests for User Story 7 ⚠️

- [X] T154 [P] [US7] Spec `Dashboards::ExportFile` (export matches contracts/dashboard-export-v1.schema.json with each report listed once; parsing rejects malformed JSON, an unknown `format_version`, extra properties, a dangling `report_ref`, oversize files and tile-limit breaches; matching needs identical name and byte-identical SQL shared with the group, lowest id wins) in PLUGIN/spec/lib/discourse_data_explorer/dashboards/export_file_spec.rb
- [X] T155 [P] [US7] Service specs in PLUGIN/spec/services/discourse_data_explorer/dashboards/preview_import_spec.rb, import_dashboard_spec.rb and request_import_reports_spec.rb (same directory): the preview outcomes are `attach`/`create`/`missing`, with `create` for admins only; a non-admin import with a missing report changes nothing and never calls `CreateQuery`/`UpdateQuery` or writes `QueryGroup` (SC-008); an admin import creates reports tagged `imported-dashboard`, owned by the admin and shared with the group; any `invalid_params` names the tile and parameter and writes nothing; success replaces tiles atomically with the importer as creator, removes subscriptions to deleted tiles and keeps dashboard subscriptions; RequestImportReports PMs admins with the file attached, limited to 3 per group per day
- [X] T156 [P] [US7] Request spec for DashboardTransfersController (export filename and content type; a member gets 403; an RM of another group gets 403; a non-member gets 404; multipart preview, import and request-reports) in PLUGIN/spec/requests/dashboards/dashboard_transfers_controller_spec.rb
- [X] T157 [P] [US7] Extend PLUGIN/spec/system/report_dashboard_spec.rb and its page object with exporting, then importing with the confirmation list

### Implementation for User Story 7

- [X] T158 [P] [US7] Implement `Dashboards::ExportFile` (`dump(dashboard)` and `parse(io, group:, user:)` validating against contracts/dashboard-export-v1.schema.json, including the per-tile constraints that mirror data-model.md `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.position` and `DashboardTile.params`; size limit `data_explorer_dashboard_import_max_size_kb`; tile limit `data_explorer_dashboard_max_tiles`; report matching per research R-17) in PLUGIN/lib/discourse_data_explorer/dashboards/export_file.rb
- [X] T159 [US7] Implement `PreviewImport` (per-tile outcome; `can_import`; `missing_reports`; params cast against the matched report or the file's SQL) and `ImportDashboard` (re-validates; one transaction; for admins creates missing reports through the existing `CreateQuery` with `group_ids: [group.id]` and `tags: ["imported-dashboard"]`; deletes old tiles and results; inserts tiles with data-model.md `DashboardTile.creator_id` set to the importer and `DashboardTile.refresh_enqueued_at` nil; logs `report_dashboard_imported`) in PLUGIN/app/services/discourse_data_explorer/dashboards/preview_import.rb and import_dashboard.rb (same directory) (depends on T158)
- [X] T160 [P] [US7] Implement `RequestImportReports` (uploads the file with `UploadCreator`, `type: "dashboard_import"`; system PM to `admins` listing the missing reports; 3 per group per day) in PLUGIN/app/services/discourse_data_explorer/dashboards/request_import_reports.rb
- [X] T161 [US7] Implement `DashboardTransfersController < DashboardBaseController` (`export` as an attachment named `<group.name>.dcdashboard.json`; `preview`; `import` returning DashboardPayload; `request_reports` 204; 422 error types from contracts/http-api.md) in PLUGIN/app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb, and its routes in PLUGIN/config/routes.rb
- [X] T162 [US7] Create the FormKit `DModal` PLUGIN/assets/javascripts/discourse/components/report-dashboard/import-modal.gjs (file upload, preview list with outcome per tile, confirm, blocked state listing missing reports with **Request reports from admins**), add the **Export dashboard** and **Import dashboard** manager actions in PLUGIN/assets/javascripts/discourse/components/report-dashboard/dashboard.gjs, the wrappers to PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js, and the strings to PLUGIN/config/locales/client.en.yml and server.en.yml

**Checkpoint**: Export and import work on their own on top of US1.

---

## Phase 10: User Story 8 - Group owner appoints report managers (Priority: P3)

**Goal**: Group owners and admins appoint and remove report managers for their group.

**Independent Test**: As an owner, appoint a member, confirm they can add a tile, remove the role and confirm they cannot. Remove the member from the group and add them back, and confirm they are not a manager (quickstart scenario 17).

### Tests for User Story 8 ⚠️

- [X] T163 [P] [US8] Service specs for AppointReportManager (owner or admin only; target must be a member, not an owner, not a bot; idempotent; logged) and RemoveReportManager (logged) in PLUGIN/spec/services/discourse_data_explorer/dashboards/appoint_report_manager_spec.rb and remove_report_manager_spec.rb (same directory)
- [X] T164 [P] [US8] Request spec for ReportManagersController (members can GET; owners and admins can POST and DELETE; RMs who are not owners and plain members get 403; an appointed manager gains tile actions on this group only; after leaving and rejoining they are no longer a manager) in PLUGIN/spec/requests/dashboards/report_managers_controller_spec.rb

### Implementation for User Story 8

- [X] T165 [P] [US8] Implement `AppointReportManager` (creates a row with data-model.md `ReportManager.group_id`, `ReportManager.user_id` and `ReportManager.appointed_by_id`, applying the model's membership, owner and bot validations; logs `report_dashboard_manager_appointed` with `target_user_id`) and `RemoveReportManager` (logs `report_dashboard_manager_removed`) in PLUGIN/app/services/discourse_data_explorer/dashboards/appoint_report_manager.rb and remove_report_manager.rb (same directory)
- [X] T166 [US8] Implement `ReportManagersController < DashboardBaseController` (`index` returning owners and appointed managers with `appointed_by`; `create` 201; `destroy` 204) in PLUGIN/app/controllers/discourse_data_explorer/report_managers_controller.rb, and its routes in PLUGIN/config/routes.rb
- [X] T167 [US8] Create the `DModal` PLUGIN/assets/javascripts/discourse/components/report-dashboard/report-managers-modal.gjs (list owners as implicit managers; appoint with a FormKit member chooser; remove), show a **Report managers** action in PLUGIN/assets/javascripts/discourse/components/report-dashboard/dashboard.gjs when `can_appoint_managers`, and add the wrappers to PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js and the strings to PLUGIN/config/locales/client.en.yml

**Checkpoint**: Every user story works on its own.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention, cross-surface security evidence, activity-log display, and final validation

- [X] T168 [P] Implement the daily `Jobs::PruneDashboardRecords` (deletes revoked or expired share links after 30 days using data-model.md `ShareLink.revoked_at` and `ShareLink.expires_at`, deliveries after 90 days using data-model.md `DashboardDelivery.created_at`, and views after 180 days using data-model.md `DashboardView.viewed_on`) in PLUGIN/app/jobs/scheduled/prune_dashboard_records.rb, with a spec in PLUGIN/spec/jobs/scheduled/prune_dashboard_records_spec.rb
- [X] T169 [P] Add a cross-surface security spec for SC-009 and FR-045 in PLUGIN/spec/requests/public/public_security_spec.rb: sequential ids and the tile number never resolve on share, embed or manage routes; brute-force lookups hit the failed-key rate limit; replay after revoke, regenerate or unsubscribe fails; keys are absent from GroupHistory and logs; markup in tile titles and cells is inert on the dashboard JSON, share, embed and manage pages, and in emails and PMs
- [X] T170 [P] Add the FR-044 kill-switch spec (turning off `data_explorer_dashboards_allow_public_sharing` blocks share links and embeds, refuses link creation, embedding and external recipients, skips external deliveries while still advancing `next_delivery_at`, and sends no confirmations; turning it back on restores everything without data loss) in PLUGIN/spec/requests/dashboards/public_sharing_toggle_spec.rb
- [X] T171 [P] Add client translations for every subject in data-model.md "GroupHistory entries" under `js.group_histories.custom_subjects` in PLUGIN/config/locales/client.en.yml, and a spec that the owner's `/g/:group/manage/logs` shows them with "via manage link" for anonymous actions in PLUGIN/spec/system/report_dashboard_logs_spec.rb
- [X] T172 Confirm `Rails.application.config.filter_parameters` covers `:key` for the public controllers and that no key is written to `Rails.logger`, by reviewing PLUGIN/app/controllers/discourse_data_explorer/public/base_controller.rb and PLUGIN/plugin.rb
- [X] T173 Run the regression suites in quickstart.md ("Regression: existing behaviour unchanged": PLUGIN/spec/automation, PLUGIN/spec/requests/group_spec.rb, PLUGIN/spec/result_to_markdown_spec.rb) and the existing group-reports QUnit tests under PLUGIN/test/javascripts, and fix any break caused by moving the reports list route (T066)
- [X] T174 Run `bin/lint --fix` on all changed files (core files from T005–T008 and everything under PLUGIN/), including `pnpm lint:types` for PLUGIN/assets/javascripts/discourse/model-types.ts
- [X] T175 Walk through the manual scenarios 1–19 and the SC-001 performance check in specs/001-report-dashboards/quickstart.md, and record any gaps as new tasks in this file
- [X] T176 Gap from T175 (scenario 7): **Refresh now** only queued a background job, so the tile kept its old data until the page was reloaded. Poll the dashboard for a short while after a 202 and swap in the refreshed tile in PLUGIN/assets/javascripts/discourse/components/report-dashboard/tile.gjs, with a QUnit test in PLUGIN/test/javascripts/components/report-dashboard/tile-test.gjs
- [X] T177 Gap from T175 (scenario 12): `SubscriptionRecipientSerializer#time_override` called the serializer's own `format` attribute instead of `Kernel.format`, so recipients with a time override could not be serialized. Fix it and add PLUGIN/spec/serializers/subscription_recipient_serializer_spec.rb
- [X] T178 Gap from T175 (scenarios 13–14): creating a share link without `expires_in` failed the contract, and the sharing endpoint reported `embedding_available` while public sharing was off. Default the expiry in PLUGIN/app/controllers/discourse_data_explorer/tile_sharing_controller.rb, align `embedding_available` with `DashboardSerializer`, and cover both in PLUGIN/spec/requests/dashboards/tile_sharing_controller_spec.rb
- [X] T179 Gap from T175 ("Automated validation"): the spec directories listed in quickstart.md did not match the plugin layout. Point them at `spec/lib/discourse_data_explorer/dashboards` and `spec/services/discourse_data_explorer/dashboards`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start at once.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks every user story.**
- **US1 (Phase 3)**: Depends on Foundational only. It is the MVP and the base for every other story, because tiles, `ResultPresenter`, `TileRefresher` and the dashboard UI are created here.
- **US2 (Phase 4)**: Depends on US1 (tiles and results to deliver).
- **US3 (Phase 5)**: Depends on US1. Task T103(d) also needs the US2 delivery job. The share-link and embed checks for US3 are added in US5 (T138) and US6 (T153).
- **US4 (Phase 6)**: Depends on US2 (it extends CreateSubscription, the delivery job and the manage link).
- **US5 (Phase 7)**: Depends on US1 only.
- **US6 (Phase 8)**: Depends on US1. T149 and T152 extend the TileSharingController and sharing-modal created in US5, so do US5 first, or create those two files in US6 if US6 is built first.
- **US7 (Phase 9)**: Depends on US1 only.
- **US8 (Phase 10)**: Depends on Foundational only, and can be pulled forward (the plan's delivery slice 4). It is listed last because the spec ranks it P3.
- **Polish (Phase 11)**: Depends on every story you have chosen to deliver.

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─┬─▶ US1 (MVP) ─┬─▶ US2 ─┬─▶ US4
                       │              │        └─▶ US3 (delivery parts)
                       │              ├─▶ US3 (dashboard parts)
                       │              ├─▶ US5 ─▶ US6
                       │              └─▶ US7
                       └─▶ US8
All chosen stories ─▶ Polish
```

### Within Each User Story

- Write the tests first and confirm they fail.
- Order: lib objects and models, then services, then jobs and serializers, then controllers and routes, then frontend, then strings.
- Files shared across stories (`PLUGIN/config/routes.rb`, `PLUGIN/plugin.rb`, `PLUGIN/config/locales/*.yml`, `PLUGIN/assets/javascripts/discourse/lib/report-dashboard-api.js`, `model-types.ts`, `dashboard.gjs`, `tile.gjs`) are never marked [P] against each other inside a phase.

### Parallel Opportunities

- Setup: T002, T003 and T004 together after T001.
- Foundational: T005 and T008 (core); all nine migrations T009–T017; all model files T018–T026 with T027–T028; T029, T032, T034, T036 and T037.
- After US1: US5, US7 and US8 can proceed in parallel with US2 and US3, with different developers.
- Within each story, every test task marked [P] can be written at the same time.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T039 StoredResult parity spec in PLUGIN/spec/lib/discourse_data_explorer/dashboards/stored_result_spec.rb"
Task: "T040 ResultPresenter viewer-filtering spec in PLUGIN/spec/lib/discourse_data_explorer/dashboards/result_presenter_spec.rb"
Task: "T042 CreateTile/UpdateTile specs in PLUGIN/spec/services/discourse_data_explorer/dashboards/"
Task: "T045 DashboardsController request spec in PLUGIN/spec/requests/dashboards/dashboards_controller_spec.rb"

# Services for US1 together (after T049–T051):
Task: "T052 CreateTile in PLUGIN/app/services/discourse_data_explorer/dashboards/create_tile.rb"
Task: "T053 UpdateTile in PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb"
Task: "T054 DestroyTile in PLUGIN/app/services/discourse_data_explorer/dashboards/destroy_tile.rb"
Task: "T055 UpdateLayout in PLUGIN/app/services/discourse_data_explorer/dashboards/update_layout.rb"

# Frontend leaf components together:
Task: "T068 tile-table/tile-number/tile-visualization in PLUGIN/assets/javascripts/discourse/components/report-dashboard/"
Task: "T069 tile-status.gjs"
Task: "T070 tile-editor-modal.gjs and report-picker.gjs"
```

## Parallel Example: User Story 2

```bash
Task: "T083 Schedule in PLUGIN/lib/discourse_data_explorer/dashboards/schedule.rb"
Task: "T084 ResultToMarkdown guardian: in PLUGIN/lib/discourse_data_explorer/result_to_markdown.rb"
Task: "T088 UpdateSubscription/DestroySubscription"
Task: "T089 manage_link/{pause,resume,update_preferences,unsubscribe}.rb"
Task: "T092 subscription serializers"
```

## Parallel Example: User Stories 5, 7 and 8 (after US1)

```bash
Developer A: T130–T143 (US5 share links)
Developer B: T154–T162 (US7 export / import)
Developer C: T163–T167 (US8 report managers)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1).
3. **Stop and validate**: run T039–T048 and quickstart scenarios 1–7. The feature setting is off by default, so the MVP can ship dark.

### Incremental Delivery (follows plan.md "Suggested delivery slices")

1. Foundation, then US1 and US3 (the P1 dashboard with access removal). Do not enable on a real site before US3, because G5 is a hard requirement.
2. US2 (self subscriptions and PM delivery).
3. US8 (small; unblocks non-owner managers).
4. US4 (manager and external subscriptions).
5. US5, then US6 (public sharing; the kill switch is verified in T170).
6. US7 (export and import).
7. Polish.

### Parallel Team Strategy

1. The whole team completes Setup and Foundational.
2. Developer A takes US1, then US3. Once US1 lands, Developer B takes US2 then US4, Developer C takes US5 then US6, and Developer D takes US8 then US7.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to its user story for traceability.
- data-model.md is the canonical source for field constraints. Tasks cite `Entity.field` rather than restating constraints.
- Every new display string is translatable and in sentence case (FR-048). User and report text is rendered only as text (FR-045).
- Commit after each task or logical group. Stop at any checkpoint to validate a story on its own.
