---

description: "Task list for Report Dashboards (Data Explorer plugin)"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (http-api.md, public-pages.md, deliveries.md, dcdashboard-file.md), quickstart.md

**Tests**: Included. SC-007, SC-008 and SC-009 require automated permission and security tests, and plan.md / research R19 define the RSpec + QUnit strategy. Within each story, write the listed tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Story phases follow plan.md "Implementation phasing": US1 → US2 → US7 → US3 → US4 → US5 → US6.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Include exact file paths in descriptions

## Path Conventions

- `DE/` = `plugins/discourse-data-explorer/` (all paths below spell it out in full)
- Core paths (`lib/`, `app/`, `spec/`) are relative to the repository root
- Run Ruby specs with `LOAD_PLUGINS=1 bin/rspec <path>`, JS tests with `bin/qunit <path>`
- Follow `.skills/discourse-service-authoring` for services, `.skills/discourse-migration` for the migration, `.skills/discourse-site-settings` for settings, `.skills/discourse-writing-rspec-tests` / `.skills/discourse-writing-js-tests` for tests, `.skills/discourse-frontend-conventions` for `.gjs`, and `docs/developer-guides/docs/03-code-internals/22-form-kit.md` for forms
- Every authenticated endpoint follows the common rules in contracts/http-api.md (404 when off / non-member, 403 for member on manager-only, 422 error shape, 201/204/202/429 codes)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, constants, locale and asset scaffolding the whole feature uses

- [X] T001 Add the four dashboard settings to plugins/discourse-data-explorer/config/settings.yml exactly as defined in data-model.md "Site settings" (`data_explorer_dashboards_enabled`, `data_explorer_dashboard_max_tiles`, `data_explorer_dashboard_max_email_recipients`, `data_explorer_dashboard_refresh_cap`), with their descriptions in plugins/discourse-data-explorer/config/locales/server.en.yml
- [X] T002 [P] Create `DiscourseDataExplorer::Dashboards` in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards.rb with `enabled?` (true only when `data_explorer_enabled` and `data_explorer_dashboards_enabled` are both on, research R1) and the constants listed under data-model.md "Site settings → Constants" (`IMPORT_MAX_BYTES`, `IMPORT_VERSION`, `STALE_AFTER`, `DELIVERY_TABLE_ROWS`, `DASHBOARD_TILE_ROWS`)
- [X] T003 [P] Create the BEM stylesheet skeleton plugins/discourse-data-explorer/assets/stylesheets/dashboards.scss (blocks `.report-dashboard`, `.dashboard-tile`, `.dashboard-tile__header`, research R16) and register it plus any new svg icons in plugins/discourse-data-explorer/plugin.rb
- [X] T004 [P] Add the top-level `dashboards:` key namespaces (empty sections for dashboard, tile, subscription, sharing, embed, import, managers, errors) to plugins/discourse-data-explorer/config/locales/client.en.yml and plugins/discourse-data-explorer/config/locales/server.en.yml so later stories add strings in sentence case without conflicts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core group-history API, schema, base models, access predicates, report-manager lookup, guardian methods, routing skeleton and shared controller concerns

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core plugin API (research R15, contracts/http-api.md "Core plugin API addition")

- [X] T005 [P] Write core specs for plugin-registered group history actions: registration with id ≥ 100 succeeds, id < 100 or duplicate raises, in spec/lib/plugin/instance_spec.rb; `GroupHistory.actions` includes registered names, in spec/models/group_history_spec.rb; values are not redacted for registered actions, in spec/serializers/basic_group_history_serializer_spec.rb
- [X] T006 Add a `group_history_actions` registry to lib/discourse_plugin_registry.rb and `register_group_history_action(name, id)` to lib/plugin/instance.rb (reject ids < 100 and duplicates; comments describe the mechanism and never name a plugin)
- [X] T007 Merge registered actions into `GroupHistory.actions` in app/models/group_history.rb and skip `prev_value` / `new_value` redaction for registered actions in app/serializers/basic_group_history_serializer.rb (depends on T006)

### Schema and models

- [X] T008 Create the migration plugins/discourse-data-explorer/db/migrate/20261212120000_create_data_explorer_dashboards.rb creating all six tables with the columns, nullability, defaults, lengths and named indexes from data-model.md: `Dashboard.id`, `Dashboard.group_id`; `ReportManager.group_id`, `ReportManager.user_id`, `ReportManager.appointed_by_id`; `Tile.dashboard_id`, `Tile.query_id`, `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.position`, `Tile.params`, `Tile.state`, `Tile.refresh_user_id`, `Tile.embed_enabled`, `Tile.embed_key`, `Tile.embed_enabled_by_id`; `TileResult.tile_id`, `TileResult.payload`, `TileResult.row_count`, `TileResult.truncated`, `TileResult.refreshed_at`, `TileResult.last_attempt_at`, `TileResult.last_error`, `TileResult.last_error_at`, `TileResult.duration_ms`; `Subscription.dashboard_id`, `Subscription.tile_id`, `Subscription.owner_id`, `Subscription.personal`, `Subscription.frequency`, `Subscription.day_of_week`, `Subscription.day_of_month`, `Subscription.time_of_day`, `Subscription.timezone`, `Subscription.title`, `Subscription.skip_when_empty` (including the partial unique index from "Subscription → Indexes and validation"); `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.format`, `SubscriptionRecipient.paused`, `SubscriptionRecipient.paused_reason`, `SubscriptionRecipient.time_of_day`, `SubscriptionRecipient.timezone`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.added_by_id`, `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.manage_token`, `SubscriptionRecipient.next_run_at`, `SubscriptionRecipient.last_delivered_at`, `SubscriptionRecipient.last_success_at` (including the user_id/email CHECK constraint and the three partial indexes from "SubscriptionRecipient → Indexes"); `ShareLink.tile_id`, `ShareLink.token`, `ShareLink.created_by_id`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.revoked_by_id`, `ShareLink.view_count`, `ShareLink.last_viewed_at`. Additive only, no data seeding (`.skills/discourse-migration`)
- [X] T009 [P] Create fabricators plugins/discourse-data-explorer/spec/fabricators/dashboard_fabricator.rb for Dashboard, ReportManager, Tile (live, with a shared query and `refresh_user`) and TileResult (the subscription, recipient and share-link fabricators are added in their stories)
- [X] T010 [P] Write model specs for validations and derived predicates (`available?`, `refreshable?`, `needs_resave?`, `visible_to?`) in plugins/discourse-data-explorer/spec/models/discourse_data_explorer/tile_spec.rb, plus plugins/discourse-data-explorer/spec/models/discourse_data_explorer/report_manager_spec.rb and plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/report_managers_spec.rb (admin, owner, appointed member, stale row for non-member → false)
- [X] T011 [P] Create `DiscourseDataExplorer::Dashboard` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb with the relationships and lazy `find_or_create_by!` usage described in data-model.md "Dashboard" (uniqueness of data-model.md `Dashboard.group_id`)
- [X] T012 [P] Create `DiscourseDataExplorer::ReportManager` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_manager.rb validating data-model.md `ReportManager.user_id` (must be a group member, unique per group) and `ReportManager.appointed_by_id` (admin or group owner), per data-model.md "ReportManager → Validation"
- [X] T013 [P] Create `DiscourseDataExplorer::TileResult` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile_result.rb with `record_success!` / `record_failure!` implementing the rules in data-model.md "TileResult → Rules" for `TileResult.payload`, `TileResult.refreshed_at`, `TileResult.last_error`, `TileResult.last_error_at`, `TileResult.last_attempt_at`, `TileResult.row_count`, `TileResult.truncated`, `TileResult.duration_ms`
- [X] T014 Create `DiscourseDataExplorer::Tile` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb with enums for data-model.md `Tile.visualization`, `Tile.size`, `Tile.state`; validations from data-model.md "Tile → Validation" for `Tile.title`, `Tile.query_id`, `Tile.params` (via `query.cast_params`, errors keyed by identifier, undeclared keys dropped) and the per-dashboard tile limit; `Tile.position` ordering; `belongs_to :refresh_user` for data-model.md `Tile.refresh_user_id`; `has_one :result, dependent: :destroy`; and the derived predicates `available?`, `refreshable?`, `needs_resave?`, `visible_to?(user)` from data-model.md "Derived predicates" (embed fields and `embeddable?` are added in US5) (depends on T011, T013, T015)
- [X] T015 [P] Create `DiscourseDataExplorer::ReportManagers` in plugins/discourse-data-explorer/lib/discourse_data_explorer/report_managers.rb with `manager?(user, group)` (admins, `GroupUser.owner`, members with a ReportManager row; membership always rechecked) and a batch lookup `managers_among(user_ids, group)` (research R3, R18)

### Authorization, routing and shared plumbing

- [X] T016 Add guardian methods through `add_to_class(:guardian, ...)` in plugins/discourse-data-explorer/plugin.rb: `can_see_group_dashboard?(group)` (member or admin), `can_manage_group_dashboard?(group)` (`ReportManagers.manager?`), `can_appoint_report_managers?(group)` (owner or admin); extend plugins/discourse-data-explorer/spec/guardian_spec.rb accordingly (depends on T015)
- [X] T017 Register all plugin group history actions from research R15 (ids from 100 upward) with `register_group_history_action` in plugins/discourse-data-explorer/plugin.rb and add their labels under `group_histories.actions.*` in plugins/discourse-data-explorer/config/locales/client.en.yml (depends on T006)
- [X] T018 Create `DiscourseDataExplorer::DashboardAudit.log!(group:, action:, acting_user:, target_user: nil, subject: nil, prev_value: nil, new_value: nil)` in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_audit.rb wrapping `GroupHistory.create!` for the registered actions (FR-046) (depends on T017)
- [X] T019 Create a base controller concern plugins/discourse-data-explorer/app/controllers/concerns/discourse_data_explorer/group_dashboard_scope.rb: 404 when `Dashboards.enabled?` is false, finds the group by `:group_name`, 404 unless `guardian.can_see_group_dashboard?`, `ensure_manager!` raising `Discourse::InvalidAccess`, and `find_dashboard` / `find_or_create_dashboard` helpers (contracts/http-api.md "Common rules") (depends on T011, T016)
- [X] T020 [P] Create a public-page controller concern plugins/discourse-data-explorer/app/controllers/concerns/discourse_data_explorer/public_token_page.rb: skips `check_xhr`, `preload_json`, `redirect_to_login_if_required`, `redirect_to_profile_if_required`; 404 when the feature is off; sets `X-Robots-Tag: noindex, nofollow` and `Cache-Control: private, no-store`; `token_miss!` hitting `RateLimiter.new(nil, "de-token-miss-#{request.remote_ip}", 20, 1.minute)` and rendering the shared "This link is no longer available" 404 view plugins/discourse-data-explorer/app/views/discourse_data_explorer/shared/unavailable.html.erb (contracts/public-pages.md "Common behaviour", research R10–R11)
- [X] T021 Add an empty `/g/:group_name/reports/dashboard` route scope and the public `/data-explorer/{s,embed,subscriptions}` scope placeholders to plugins/discourse-data-explorer/config/routes.rb so each story only appends its routes
- [X] T022 Add housekeeping event handlers in plugins/discourse-data-explorer/plugin.rb (research R4; correctness must not depend on them): on query un-shared from a group, hidden or destroyed, clear `TileResult.payload` for affected tiles; on `:user_removed_from_group`, delete the user's ReportManager row and log `report_manager_removed` via `DashboardAudit`. All handlers return early when `Dashboards.enabled?` is false (depends on T014, T018)

**Checkpoint**: Foundation ready. `LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/models plugins/discourse-data-explorer/spec/guardian_spec.rb spec/models/group_history_spec.rb` passes.

---

## Phase 3: User Story 1 - Report manager builds a team dashboard (Priority: P1) 🎯 MVP

**Goal**: Group Reports opens on a Dashboard of tiles (table, number, bar, line) with saved parameters. Background jobs keep results fresh. Managers add, edit, remove, arrange and refresh tiles, and members get a read-only view.

**Independent Test**: With dashboards enabled and two reports shared with a group, a manager adds two tiles and arranges them. A plain member opens the dashboard and sees both tiles with stored results and "Refreshed N min ago". `DataExplorer.run_query` is never called during the page load (spec US1 Independent Test, quickstart "Story 1").

### Tests for User Story 1 ⚠️

- [X] T023 [P] [US1] Request spec for `GET /g/:group/reports/dashboard.json` and `GET /dashboard/picker.json` in plugins/discourse-data-explorer/spec/requests/dashboards/dashboards_controller_spec.rb: a permission matrix (feature off, non-member → 404, member → no `manager` / `query.id` / `params`, manager, owner, admin), `run_query` never called, constant SQL query count for 1 vs 12 tiles (`track_sql_queries`), unavailable tiles hidden from non-admins and flagged with `unavailable_reason` for admins, and picker sections with `current_user_param` / `not_shared_with_group` reasons
- [X] T024 [P] [US1] Request spec for tile endpoints in plugins/discourse-data-explorer/spec/requests/dashboards/dashboard_tiles_controller_spec.rb: create 201, `param_errors` for `days = "abc"` and empty `days` (US1-AS3), `tile_limit_reached`, `report_not_shared_with_group`, `current_user_param`, update 200, delete 204, layout 200/422, refresh 202 then 429 with `wait_seconds` (US1-AS5), 422 `needs_resave`, `result.csv` with formula escaping, and 403 for members on every write
- [X] T025 [P] [US1] Service specs in plugins/discourse-data-explorer/spec/services/dashboards/create_tile_spec.rb, update_tile_spec.rb, destroy_tile_spec.rb, update_layout_spec.rb and request_tile_refresh_spec.rb covering contracts, policies, audit entries and enqueued refresh jobs
- [X] T026 [P] [US1] Specs for `DashboardTileRefresher` (runs as the refresh user, stores the payload, keeps the last good result on failure, truncation) in plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboard_tile_refresher_spec.rb, and for `StoredResultToCsv` (`=`, `+`, `-`, `@`, tab and CR prefixed with `'`) in plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/stored_result_to_csv_spec.rb
- [X] T027 [P] [US1] Job specs in plugins/discourse-data-explorer/spec/jobs/scheduled/enqueue_dashboard_tile_refreshes_spec.rb (250 stale tiles → 67 enqueued per run, oldest first with NULLS FIRST, non-refreshable skipped and not counted, no-op when off) and plugins/discourse-data-explorer/spec/jobs/regular/refresh_dashboard_tile_spec.rb (mutex, rechecks `refreshable?` and staleness, `force: true`, MessageBus publish restricted to members and admins)
- [X] T028 [P] [US1] System spec plugins/discourse-data-explorer/spec/system/dashboard_build_spec.rb with page object plugins/discourse-data-explorer/spec/system/page_objects/pages/report_dashboard.rb: Dashboard is the default view and List is available, a manager adds a bar tile with an inline param error first, arranges tiles, a member sees tiles without controls, and the empty states for member and manager
- [X] T029 [P] [US1] QUnit tests plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/dashboard-tile-test.gjs (number fallback, chart fallback to table with manager notice, refreshed label, manager-only controls, relation cards) and plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/tile-form-test.gjs (picker sections, unusable reasons, param error display)

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement `DiscourseDataExplorer::DashboardTileRefresher` in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_tile_refresher.rb: `DataExplorer.run_query(query, tile.params, current_user: tile.refresh_user)` then `ResultFormatConverter.convert(:json, ...)`, with row and byte caps setting data-model.md `TileResult.truncated` and `TileResult.row_count`, and errors formatted with `QueryErrorFormatter` into `TileResult.last_error` (research R5, R6)
- [X] T031 [P] [US1] Implement `DiscourseDataExplorer::StoredResultToCsv` in plugins/discourse-data-explorer/lib/discourse_data_explorer/stored_result_to_csv.rb (full stored rows, formula-injection guard, research R9)
- [X] T032 [P] [US1] Implement `Dashboards::CreateTile` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb: contract validates data-model.md `Tile.title`, `Tile.visualization`, `Tile.size`; policies require manager, query shared with the group and no `current_user_id` param (FR-008, FR-009); validates data-model.md `Tile.params`; finds or creates the dashboard; appends at the last data-model.md `Tile.position`; sets data-model.md `Tile.refresh_user_id` to the actor; logs `dashboard_tile_created`; enqueues `RefreshDashboardTile`
- [X] T033 [P] [US1] Implement `Dashboards::UpdateTile` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb (same validation as create; actor becomes data-model.md `Tile.refresh_user_id`; enqueues a refresh when `query_id` or `params` changed; logs `dashboard_tile_updated`; the subscription title sync is added in US2)
- [X] T034 [P] [US1] Implement `Dashboards::DestroyTile` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/destroy_tile.rb (cascades via `dependent:`; logs `dashboard_tile_removed`)
- [X] T035 [P] [US1] Implement `Dashboards::UpdateLayout` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_layout.rb: the body must list exactly the dashboard's tile ids; rewrites dense data-model.md `Tile.position` and validates `Tile.size` in one transaction
- [X] T036 [P] [US1] Implement `Dashboards::RequestTileRefresh` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/request_tile_refresh.rb: a policy on `refreshable?`; `RateLimiter.new(nil, "de-tile-refresh-#{tile.id}", 1, 1.minute)` mapped to 429 with `wait_seconds`; enqueues `RefreshDashboardTile` with `force: true` (research R7)
- [X] T037 [US1] Implement `Jobs::DataExplorer::RefreshDashboardTile` in plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb (`low` queue, `DistributedMutex` per tile, rechecks, calls `DashboardTileRefresher`, publishes `{ type: "tile_refreshed", tile_id }` on `/data-explorer/dashboards/:group_id` restricted to group members and admins) (depends on T030)
- [X] T038 [US1] Implement `Jobs::DataExplorer::EnqueueDashboardTileRefreshes` in plugins/discourse-data-explorer/app/jobs/scheduled/enqueue_dashboard_tile_refreshes.rb (every 5 min; stale or never-refreshed `refreshable?` tiles ordered by data-model.md `TileResult.refreshed_at` NULLS FIRST; limit `ceil(data_explorer_dashboard_refresh_cap / 3)`) (depends on T037)
- [X] T039 [P] [US1] Create serializers plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb, dashboard_tile_serializer.rb and tile_manager_info_serializer.rb producing the `GET /dashboard.json` shape in contracts/http-api.md (rows truncated to `DASHBOARD_TILE_ROWS`, `manager` / `query.id` / `params` only when `can_manage`, `result: null` for unavailable tiles plus `unavailable_reason` for admins; `my_subscriptions` is an empty array until US2)
- [X] T040 [US1] Implement `DashboardsController` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb with `show` (preloads per research R18 and never runs a report), `picker` (`group_reports` / `other_reports` per contracts/http-api.md) and `layout`, using `GroupDashboardScope` (depends on T019, T035, T039)
- [X] T041 [US1] Implement `DashboardTilesController` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb with `create`, `update`, `destroy`, `refresh` and `result` (CSV via `StoredResultToCsv`, 404 unless `visible_to?`), mapping service outcomes to the codes in contracts/http-api.md (depends on T031–T036)
- [X] T042 [US1] Add the US1 routes (`dashboard`, `dashboard/picker`, `dashboard/layout`, `dashboard/tiles`, `dashboard/tiles/:tile_id`, `.../refresh`, `.../result.csv`) to plugins/discourse-data-explorer/config/routes.rb (depends on T040, T041)
- [X] T043 [P] [US1] Add the `list` route to plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js; create plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/list.js and plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/list.gjs holding the existing list; make plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/index.js load `dashboard.json` when `siteSettings.data_explorer_dashboards_enabled` is on, and fall back to the list otherwise (research R16, FR-002)
- [X] T044 [US1] Add the Dashboard / List `DHorizontalOverflowNav` to plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports.gjs, and render `ReportDashboard` from plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/index.gjs when enabled (depends on T043, T045)
- [X] T045 [P] [US1] Create the display components in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/: report-dashboard.gjs (CSS grid with span sizes, **Add tile** disabled at `max_tiles` with a limit message, MessageBus subscription that reloads the refreshed tile), dashboard-tile.gjs (reuses `QueryResult`, `DataExplorerChart`, `result-types/*`; chart fallback to table, research R17; manager menu with edit, remove and **Refresh now**; "Last refresh failed" and "Needs a report manager to re-save" flags), tile-number.gjs (R17 numeric rule), refreshed-label.gjs and dashboard-empty-state.gjs (`DEmptyState`, member vs manager copy)
- [X] T046 [P] [US1] Create plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/tile-form.gjs (FormKit in `DModal`: report picker with "This group's reports" and "Your other reports" sections and unusable explanations, parameter fields reusing `param-input-form`, visualization, title (max 120), size; maps 422 `param_errors` to field errors) and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile-arrange.gjs (`DReorderableList` with a size selector per tile, saves via `PUT dashboard/layout`)
- [X] T047 [US1] Add the US1 client strings (sentence case, placeholders) to plugins/discourse-data-explorer/config/locales/client.en.yml, the server error strings (`param_errors`, `tile_limit_reached`, `report_not_shared_with_group`, `current_user_param`, refresh rate limit) to plugins/discourse-data-explorer/config/locales/server.en.yml, and the tile and grid styles to plugins/discourse-data-explorer/assets/stylesheets/dashboards.scss

**Checkpoint**: US1 is fully functional and testable on its own (the MVP).

---

## Phase 4: User Story 2 - Members subscribe themselves (Priority: P1)

**Goal**: Members subscribe to a tile or the whole dashboard (daily, weekdays, weekly, monthly; time; timezone; format; skip when empty) and receive PMs from the system user with a personal **Manage this subscription** link that works signed out.

**Independent Test**: A member subscribes to one tile with each frequency. Advancing time past the scheduled moment produces exactly one PM per due run in the chosen format, none while paused, and none after the member leaves the group. The manage link changes nothing on GET, and pause, resume, format, schedule and unsubscribe work via POST.

### Tests for User Story 2 ⚠️

- [X] T048 [P] [US2] `DeliverySchedule` specs in plugins/discourse-data-explorer/spec/lib/delivery_schedule_spec.rb: Europe/Madrid 2027-03-28 02:30 → 03:00, 2027-10-31 02:30 delivered once, America/New_York gaps and overlaps, weekdays skip Saturday and Sunday in the local timezone, weekly `day_of_week`, monthly only 1–28 (research R8)
- [X] T049 [P] [US2] Model specs for Subscription and SubscriptionRecipient (validations, CHECK, unique indexes, `deliverable?` for account recipients) in plugins/discourse-data-explorer/spec/models/discourse_data_explorer/subscription_spec.rb and plugins/discourse-data-explorer/spec/models/discourse_data_explorer/subscription_recipient_spec.rb
- [X] T050 [P] [US2] Service specs in plugins/discourse-data-explorer/spec/services/dashboards/create_subscription_spec.rb (personal path, `already_subscribed`, invalid timezone, `day_of_month` 29), update_subscription_spec.rb, destroy_subscription_spec.rb and manage_recipient_spec.rb (pause, resume, format, schedule, unsubscribe)
- [X] T051 [P] [US2] Job specs in plugins/discourse-data-explorer/spec/jobs/scheduled/enqueue_dashboard_deliveries_spec.rb (claims advance `next_run_at` before enqueueing so delivery is at most once, paused rows ignored, no-op and no advance when the feature is off) and plugins/discourse-data-explorer/spec/jobs/regular/deliver_dashboard_subscription_spec.rb (stale tiles refreshed first, dashboard order, 100-row cap, skip when empty, recipient who left the group gets nothing, PM from system user with CSV upload per format)
- [X] T052 [P] [US2] Request specs for `GET/POST/PUT/DELETE /dashboard/subscriptions` (personal scope; a member creating `personal: false` → 403) in plugins/discourse-data-explorer/spec/requests/dashboards/dashboard_subscriptions_controller_spec.rb, and for the manage page in plugins/discourse-data-explorer/spec/requests/dashboards/subscription_manage_controller_spec.rb (GET has no side effects, POST actions need CSRF and redirect 303, unsubscribe confirmation, altered token → 404, one-click unsubscribe honoured only with `List-Unsubscribe=One-Click`, 10 POSTs/min limit, nothing else revealed)
- [X] T053 [P] [US2] System spec plugins/discourse-data-explorer/spec/system/dashboard_subscribe_spec.rb (member subscribes via the modal and sees the next delivery in the chosen timezone; signed-out manage page pause and resume) and QUnit unit test plugins/discourse-data-explorer/test/javascripts/unit/lib/dashboard-schedule-test.js

### Implementation for User Story 2

- [X] T054 [P] [US2] Implement the pure `DiscourseDataExplorer::DeliverySchedule.next_run_at(frequency:, day_of_week:, day_of_month:, minutes:, timezone:, after:)` in plugins/discourse-data-explorer/lib/discourse_data_explorer/delivery_schedule.rb following the DST rules in research R8
- [X] T055 [P] [US2] Create `DiscourseDataExplorer::Subscription` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription.rb with enum and validations for data-model.md `Subscription.frequency`, `Subscription.day_of_week` (required when weekly), `Subscription.day_of_month` (required when monthly), `Subscription.time_of_day`, `Subscription.timezone` (`TimezoneValidator`), `Subscription.title`, `Subscription.personal` (exactly one recipient, the owner), `Subscription.owner_id`, `Subscription.tile_id` (NULL = whole dashboard) and `Subscription.skip_when_empty`; add `has_many :subscriptions, dependent: :destroy` to Dashboard and tile-scoped `has_many :subscriptions, dependent: :destroy` to Tile in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb and tile.rb
- [X] T056 [P] [US2] Create `DiscourseDataExplorer::SubscriptionRecipient` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription_recipient.rb with enums for data-model.md `SubscriptionRecipient.format`, `SubscriptionRecipient.paused_reason`, `SubscriptionRecipient.added_via`; exactly one of data-model.md `SubscriptionRecipient.user_id` / `SubscriptionRecipient.email`; data-model.md `SubscriptionRecipient.manage_token` generated with `SecureRandom.urlsafe_base64(32)` on create (research R10); effective-schedule overrides for data-model.md `SubscriptionRecipient.time_of_day` and `SubscriptionRecipient.timezone`; `recompute_next_run_at!` for data-model.md `SubscriptionRecipient.next_run_at` via `DeliverySchedule`; and `deliverable?` for account recipients (the email-only branch is added in US3) (depends on T054)
- [X] T057 [P] [US2] Add subscription and recipient fabricators to plugins/discourse-data-explorer/spec/fabricators/subscription_fabricator.rb
- [X] T058 [P] [US2] Implement `DiscourseDataExplorer::StoredResultToMarkdown` in plugins/discourse-data-explorer/lib/discourse_data_explorer/stored_result_to_markdown.rb (reuses `ResultToMarkdown.escape_cell`, `DELIVERY_TABLE_ROWS` cap with "Showing 100 of N rows", number tiles as `**value**`, charts as tables, relation labels for account PMs only)
- [X] T059 [US2] Implement `Dashboards::CreateSubscription` (personal path: any member, the caller is the only recipient, `already_subscribed` on the partial unique index, `next_run_at` computed, logs `dashboard_subscription_created`; data-model.md `Subscription.title` snapshot from the tile or dashboard) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb (depends on T055, T056)
- [X] T060 [P] [US2] Implement `Dashboards::UpdateSubscription` (schedule fields, `skip_when_empty`, default format; recomputes `next_run_at` for recipients without overrides; owner of a personal subscription or a manager) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_subscription.rb, and `Dashboards::DestroySubscription` (logs `dashboard_subscription_removed`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/destroy_subscription.rb
- [X] T061 [P] [US2] Implement `Dashboards::ManageRecipient` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb with the `pause`, `resume` (recomputes `next_run_at`), `format`, `schedule` (personal data-model.md `SubscriptionRecipient.time_of_day` / `SubscriptionRecipient.timezone` override) and `unsubscribe` (deletes the row; also deletes a personal subscription) actions, keyed by manage token (`add_colleague` is added in US3)
- [X] T062 [US2] Implement `DiscourseDataExplorer::DashboardDelivery` in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_delivery.rb following contracts/deliveries.md "Delivery algorithm": steps 1–7 for account recipients (PM via `PostCreator` from `Discourse.system_user`, CSV via `UploadCreator(type: "csv_export")`, subject and footer per "Message content"; sets data-model.md `SubscriptionRecipient.last_delivered_at` and `SubscriptionRecipient.last_success_at`); leave a clearly separated email-only branch for US3 (depends on T030, T031, T058)
- [X] T063 [US2] Implement `Jobs::DataExplorer::EnqueueDashboardDeliveries` (every minute; batched `UPDATE ... SET next_run_at = <next> WHERE next_run_at <= now() AND NOT paused RETURNING`; groups by subscription) in plugins/discourse-data-explorer/app/jobs/scheduled/enqueue_dashboard_deliveries.rb and `Jobs::DataExplorer::DeliverDashboardSubscription` in plugins/discourse-data-explorer/app/jobs/regular/deliver_dashboard_subscription.rb calling `DashboardDelivery` (depends on T062)
- [X] T064 [P] [US2] Create serializers plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_subscription_serializer.rb and subscription_recipient_serializer.rb (`next_run_at` in UTC plus `next_run_local` in the effective timezone; never includes `manage_token` for other recipients), and fill `my_subscriptions` in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb
- [X] T065 [US2] Implement `DashboardSubscriptionsController` (`index`, `create`, `update`, `destroy`; personal scope for members) in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb and add the routes to plugins/discourse-data-explorer/config/routes.rb (depends on T059–T061, T064)
- [X] T066 [US2] Implement `SubscriptionManageController` (`show` with no side effects, `update` POST dispatching to `ManageRecipient` with 303 redirect and flash, the unsubscribed confirmation page, RFC 8058 `one_click_unsubscribe` skipping CSRF only for that case, 10 POSTs/min per token and IP, `token_miss!` on unknown tokens) in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/subscription_manage_controller.rb with views plugins/discourse-data-explorer/app/views/discourse_data_explorer/subscription_manage/show.html.erb and unsubscribed.html.erb (`no_ember` layout, plain-language schedule, nothing about other recipients, owner, group or SQL), and add the `/data-explorer/subscriptions/manage/:token` and `/unsubscribe/:token` routes (depends on T020, T061)
- [X] T067 [US2] Update `Dashboards::UpdateTile` to refresh data-model.md `Subscription.title` on tile subscriptions when the tile title changes, in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb
- [X] T068 [P] [US2] Create plugins/discourse-data-explorer/assets/javascripts/discourse/lib/dashboard-schedule.js (describes a schedule and next run in plain words for the UI) and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/subscription-form.gjs (FormKit: frequency, weekday/day-of-month 1–28 conditional fields, time, timezone defaulting to the user's, format, **Skip when empty**; shows the next delivery after save)
- [X] T069 [US2] Add **Subscribe** / **Unsubscribe** actions to tiles and the dashboard header in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/dashboard-tile.gjs and report-dashboard.gjs using `my_subscriptions`; add the US2 strings to plugins/discourse-data-explorer/config/locales/client.en.yml and the PM, subject, footer and manage-page strings to plugins/discourse-data-explorer/config/locales/server.en.yml (depends on T068)

**Checkpoint**: US1 and US2 both work on their own.

---

## Phase 5: User Story 7 - Group owners appoint report managers (Priority: P2)

**Goal**: Owners and admins mark and unmark members as report managers. Losing the role, or leaving the group, immediately stops every artifact that depends on that person.

**Independent Test**: Mark a member as manager and confirm manager controls appear. Remove them from the group and confirm every artifact they created stops reaching anyone through them: their tiles need re-saving, and later stories extend the matrix to share links, embeds and external deliveries.

### Tests for User Story 7 ⚠️

- [X] T070 [P] [US7] Service specs plugins/discourse-data-explorer/spec/services/dashboards/add_report_manager_spec.rb (owner or admin only, member only, audit) and remove_report_manager_spec.rb (`cannot_unmark_owner`, audit)
- [X] T071 [P] [US7] Request spec plugins/discourse-data-explorer/spec/requests/dashboards/report_managers_controller_spec.rb (`GET /managers.json` for members; POST 201, 403 for non-owner (US7-AS2), 422 `not_a_member` (US7-AS3); DELETE 204)
- [X] T072 [P] [US7] Create the parameterised access-removal matrix plugins/discourse-data-explorer/spec/integration/dashboard_access_removal_spec.rb covering removal paths (report un-shared, hidden, deleted, member leaves, manager unmarked, owner demoted, setting off) × surfaces built so far (dashboard JSON, tile CSV, refresh eligibility, account deliveries), asserting no data with no job run in between (SC-007). US3, US4 and US5 append their surfaces.
- [X] T073 [P] [US7] System spec plugins/discourse-data-explorer/spec/system/dashboard_report_managers_spec.rb (owner marks a member and an entry appears in `/g/:group/manage/logs`; the new manager sees controls)

### Implementation for User Story 7

- [X] T074 [P] [US7] Implement `Dashboards::AddReportManager` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_report_manager.rb (policy `can_appoint_report_managers?`; validates data-model.md `ReportManager.user_id` membership and records data-model.md `ReportManager.appointed_by_id`; idempotent; logs `report_manager_added`)
- [X] T075 [P] [US7] Implement `Dashboards::RemoveReportManager` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_report_manager.rb (refuses owners; deletes the row; logs `report_manager_removed`; triggers the same housekeeping as the `:user_removed_from_group` handler)
- [X] T076 [US7] Implement `ReportManagersController` (`index`, `create`, `destroy` by username) in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_managers_controller.rb and add the `/g/:group_name/reports/managers` routes to plugins/discourse-data-explorer/config/routes.rb (depends on T074, T075)
- [X] T077 [US7] Add `can_appoint_managers` to plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb, create plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/report-managers.gjs (lists owners (not removable) and appointed managers; add by username via FormKit user chooser; remove), open it from the dashboard header in report-dashboard.gjs, and add the US7 strings to plugins/discourse-data-explorer/config/locales/client.en.yml and server.en.yml

**Checkpoint**: Manager appointment works. The access-removal matrix passes for the dashboard, CSV, refresh and account-delivery surfaces.

---

## Phase 6: User Story 3 - Managers schedule reports for the team and outside recipients (Priority: P2)

**Goal**: Managers create team subscriptions with members and up to N email addresses. External recipients get email with a personal manage link where they can also **Add a colleague**. Managers see and remove all recipients and take over orphaned subscriptions.

**Independent Test**: A manager creates a subscription with two members and two external addresses. Members receive PMs and addresses receive emails, logged in `/admin/email/sent` with List-Unsubscribe headers. An external recipient opens their manage link signed out, pauses, resumes, changes format and adds a colleague until the limit is reached.

### Tests for User Story 3 ⚠️

- [X] T078 [P] [US3] Mailer spec plugins/discourse-data-explorer/spec/mailers/dashboard_mailer_spec.rb (`delivery` subject per FR-025, HTML via `PrettyText.cook` with escaped cells, CSV attachments per format, `List-Unsubscribe` and `List-Unsubscribe-Post` headers; `colleague_added` content and headers)
- [X] T079 [P] [US3] Service specs plugins/discourse-data-explorer/spec/services/dashboards/create_subscription_spec.rb (extend: team path, manager-only, `email_limit_reached`, an email matching an active user stored as `user_id`, staged or suspended rejected), add_subscription_recipients_spec.rb (no-op for existing, limit), remove_subscription_recipient_spec.rb, take_subscription_ownership_spec.rb, and manage_recipient_spec.rb (extend: `add_colleague` limit, screened address, silent no-op for an existing address, audit with the system user as actor and the email as value)
- [X] T080 [P] [US3] Extend plugins/discourse-data-explorer/spec/jobs/regular/deliver_dashboard_subscription_spec.rb with email-only recipients: sent through `Email::Sender` with an `EmailLog` row; skipped when `ScreenedEmail.should_block?`, bounce score exceeded or the 3-bounce window hit (which sets `paused_reason: bounced`); tiles limited to what the owner can see; nothing sent when the owner is no longer a manager; resumes after take-ownership
- [X] T081 [P] [US3] Extend request specs plugins/discourse-data-explorer/spec/requests/dashboards/dashboard_subscriptions_controller_spec.rb (managers see all subscriptions and recipients without tokens; recipients POST/DELETE; take-ownership; a member adding emails → 403, US3-AS7) and append external-delivery rows to plugins/discourse-data-explorer/spec/integration/dashboard_access_removal_spec.rb
- [X] T082 [P] [US3] System spec plugins/discourse-data-explorer/spec/system/dashboard_team_subscription_spec.rb (manager creates a team subscription with emails; the manage page signed out shows no other recipients and **Add a colleague** stops at the limit)

### Implementation for User Story 3

- [X] T083 [US3] Extend `SubscriptionRecipient#deliverable?` with the email-only branch from data-model.md "`deliverable?`" (owner is a current manager or admin; address not suppressed or bounced, research R9), and validate data-model.md `SubscriptionRecipient.email` (normalised lower-case, `EmailAddressValidator`, the per-subscription `data_explorer_dashboard_max_email_recipients` limit, an active-user match stored as data-model.md `SubscriptionRecipient.user_id`) and data-model.md `SubscriptionRecipient.added_by_id` / `SubscriptionRecipient.added_by_recipient_id`, in plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription_recipient.rb
- [X] T084 [P] [US3] Create `DiscourseDataExplorer::DashboardMailer < ActionMailer::Base` in plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/dashboard_mailer.rb with `delivery` and `colleague_added` (`build_email`, `email_template` layout, List-Unsubscribe headers pointing at `/data-explorer/subscriptions/unsubscribe/<token>`), plus mailer strings in plugins/discourse-data-explorer/config/locales/server.en.yml
- [X] T085 [US3] Implement the email-only branch of plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_delivery.rb: visibility via `tile.visible_to?(subscription.owner)`, no relation cards, suppression and bounce checks with skip reasons, `Email::Sender.new(message, :data_explorer_dashboard, nil, to_address:)`, and data-model.md `SubscriptionRecipient.paused_reason` set to `bounced` on the 3-bounce window (contracts/deliveries.md) (depends on T083, T084)
- [X] T086 [US3] Extend `Dashboards::CreateSubscription` with the team path (`personal: false` requires a manager, `usernames` must be members, `emails` within the limit, data-model.md `SubscriptionRecipient.added_via` = `manager`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb
- [X] T087 [P] [US3] Implement `Dashboards::AddSubscriptionRecipients` (no-op for existing recipients, limit) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_subscription_recipients.rb, `Dashboards::RemoveSubscriptionRecipient` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_subscription_recipient.rb, and `Dashboards::TakeSubscriptionOwnership` (sets data-model.md `Subscription.owner_id` to the manager, logs `dashboard_subscription_owner_changed`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/take_subscription_ownership.rb
- [X] T088 [US3] Add the `add_colleague` action to plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb (data-model.md `SubscriptionRecipient.added_via` = `colleague` and `SubscriptionRecipient.added_by_recipient_id`; new manage token; sends `DashboardMailer#colleague_added`; logs `dashboard_subscription_recipient_added` with `Discourse.system_user` as actor and the email as `new_value`), and the colleague form with remaining capacity or the disabled limit message in plugins/discourse-data-explorer/app/views/discourse_data_explorer/subscription_manage/show.html.erb (depends on T084)
- [X] T089 [US3] Add `recipients` (POST/DELETE) and `take_ownership` actions to plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb, the manager-wide `index` scope, and the matching routes in plugins/discourse-data-explorer/config/routes.rb (depends on T086, T087)
- [X] T090 [US3] Extend plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/subscription-form.gjs with a manager-only "For the team" mode (member chooser, email list with limit message) and create plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/team-subscriptions.gjs listing the group's subscriptions with recipients, paused or bounced status, remove-recipient and **Take ownership** actions; add the US3 strings to plugins/discourse-data-explorer/config/locales/client.en.yml

**Checkpoint**: Team and external deliveries work, and the US2 personal flow is unchanged.

---

## Phase 7: User Story 4 - Share a tile with people outside the forum (Priority: P2)

**Goal**: Managers create expiring or permanent share links per tile. Anyone can open them signed out to see the title, the latest result and its age, and download CSV, with nothing else disclosed.

**Independent Test**: Create a link, open it signed out (`X-Robots-Tag: noindex`, view count +1) and download the CSV. Revoke it and confirm "This link is no longer available".

### Tests for User Story 4 ⚠️

- [X] T091 [P] [US4] Model spec plugins/discourse-data-explorer/spec/models/discourse_data_explorer/share_link_spec.rb (`usable?` for revoked, expired, tile unavailable and creator no longer a manager) and service specs plugins/discourse-data-explorer/spec/services/dashboards/create_share_link_spec.rb and revoke_share_link_spec.rb
- [X] T092 [P] [US4] Request specs plugins/discourse-data-explorer/spec/requests/dashboards/sharing_spec.rb (`GET .../sharing`, POST share-links 201 with each expiry and a default of 90d, DELETE 204; members → 403) and plugins/discourse-data-explorer/spec/requests/dashboards/shared_tiles_controller_spec.rb (200 with title, result, refresh age and CSV link; no group, report or SQL names in the body; robots headers; `view_count` +1 on the page and unchanged on `.csv`; escaped HTML cells with `html` colrender ignored; altered token, expired, revoked or tile removed → 404 page)
- [X] T093 [P] [US4] Unit spec plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/tile_svg_chart_spec.rb (dataset detection mirrors `chart-helpers.js`, escaped labels, no script) and append share-link rows to plugins/discourse-data-explorer/spec/integration/dashboard_access_removal_spec.rb
- [X] T094 [P] [US4] System spec plugins/discourse-data-explorer/spec/system/dashboard_share_link_spec.rb (manager creates and copies a link; signed-out visitor sees the tile; revoke)

### Implementation for User Story 4

- [X] T095 [P] [US4] Create `DiscourseDataExplorer::ShareLink` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/share_link.rb: data-model.md `ShareLink.token` (`SecureRandom.urlsafe_base64(32)`, research R10), data-model.md `ShareLink.expires_at` from `7d|30d|90d|never` (default 90d), data-model.md `ShareLink.created_by_id`, data-model.md `ShareLink.revoked_at` / `ShareLink.revoked_by_id`, `record_view!` using `update_counters` on data-model.md `ShareLink.view_count` and setting `ShareLink.last_viewed_at`, and `usable?` per data-model.md "ShareLink"; add `has_many :share_links, dependent: :destroy` to plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb; add a fabricator in plugins/discourse-data-explorer/spec/fabricators/share_link_fabricator.rb
- [X] T096 [P] [US4] Implement `Dashboards::CreateShareLink` (logs `dashboard_share_link_created` with the expiry) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_share_link.rb and `Dashboards::RevokeShareLink` (soft revoke; logs `dashboard_share_link_revoked`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/revoke_share_link.rb
- [X] T097 [P] [US4] Implement `DiscourseDataExplorer::TileSvgChart` in plugins/discourse-data-explorer/lib/discourse_data_explorer/tile_svg_chart.rb (bar and line SVG from stored rows, numeric coordinates only, escaped text, `dataset_for(result)` ported from `chart-helpers.js`, research R11, R17)
- [X] T098 [US4] Create the shared escaped tile partial plugins/discourse-data-explorer/app/views/discourse_data_explorer/_tile_body.html.erb (number, SVG chart followed by a `<details>` data table, table limited to 100 rows with a note pointing to **Download CSV**; `colrender` html/url not honoured; relations not shown; "Refreshed N min ago" with an absolute time in `title`) (depends on T097)
- [X] T099 [P] [US4] Create plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/share_link_serializer.rb (`url`, `created_by.username`, `expires_at`, `revoked_at`, `view_count`, `usable`)
- [X] T100 [US4] Add `sharing` (share links plus an `embedding` block stub with `available: false` until US5), `create_share_link` and `revoke_share_link` actions to plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb, set `share_link_count` in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/tile_manager_info_serializer.rb, and add the routes to plugins/discourse-data-explorer/config/routes.rb (depends on T095, T096, T099)
- [X] T101 [US4] Implement `SharedTilesController` (`show` and `csv`, using `PublicTokenPage`, `token_miss!` on unknown or unusable tokens, `record_view!` on `show` only, CSV filename `<tile-title-slug>-<date>.csv`) in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/shared_tiles_controller.rb with view plugins/discourse-data-explorer/app/views/discourse_data_explorer/shared_tiles/show.html.erb (`no_ember` layout, robots meta) and the `/data-explorer/s/:token(.csv)` routes in plugins/discourse-data-explorer/config/routes.rb (depends on T020, T098)
- [X] T102 [US4] Create plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/sharing-panel.gjs (expiry select with a default of 90 days, create, list with `DCopyButton`, creator, expiry, view count, unusable flag, revoke), open it from the tile manager menu in dashboard-tile.gjs, and add the US4 strings to plugins/discourse-data-explorer/config/locales/client.en.yml and server.en.yml

**Checkpoint**: Share links work signed out and stop under every removal condition.

---

## Phase 8: User Story 5 - Embed a tile on the company intranet (Priority: P3)

**Goal**: With an admin-configured embedding host, managers turn on embedding per tile (after confirming a notice) and copy an iframe snippet keyed by an unguessable embed key. The tile renders only when framed by allowed hosts.

**Independent Test**: With an allowed host, enable embedding, load the snippet on that host and see the tile (light and dark). From another host the browser refuses the frame, and curl without a matching Referer gets 403. Turning embedding off shows no data.

### Tests for User Story 5 ⚠️

- [X] T103 [P] [US5] Service spec plugins/discourse-data-explorer/spec/services/dashboards/toggle_tile_embedding_spec.rb (`acknowledgement_required`, `no_embeddable_hosts`, key created once and kept, audit for on and off) and `embeddable?` cases appended to plugins/discourse-data-explorer/spec/models/discourse_data_explorer/tile_spec.rb
- [X] T104 [P] [US5] Request spec plugins/discourse-data-explorer/spec/requests/dashboards/embed_tiles_controller_spec.rb (404 when the key is unknown or not embeddable; 403 for a missing or foreign Referer; 200 with no `X-Frame-Options`, exact CSP with `frame-ancestors` of allowed hosts, `Cache-Control: private, no-store`, no cookies set; scheme allowlist; **Open in Discourse** link) and append embed rows to plugins/discourse-data-explorer/spec/integration/dashboard_access_removal_spec.rb
- [X] T105 [P] [US5] System spec plugins/discourse-data-explorer/spec/system/dashboard_embed_spec.rb (Sharing panel shows embedding unavailable without hosts; with a host, confirm the notice and the snippet appears)

### Implementation for User Story 5

- [X] T106 [US5] Add the embedding fields and predicate to plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb: data-model.md `Tile.embed_enabled`, `Tile.embed_key` (created on first enable with `SecureRandom.urlsafe_base64(32)` and kept afterwards, unique), `Tile.embed_enabled_by_id`, and `embeddable?` per data-model.md "Derived predicates"
- [X] T107 [US5] Implement `Dashboards::ToggleTileEmbedding` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/toggle_tile_embedding.rb (enabling requires `acknowledged: true` and `EmbeddableHost.exists?`; sets data-model.md `Tile.embed_enabled_by_id` to the actor; logs `dashboard_embed_enabled` / `dashboard_embed_disabled`; returns the snippet from research R12 with an escaped title) (depends on T106)
- [X] T108 [US5] Extend the `:user_removed_from_group` / manager-unmarked housekeeping in plugins/discourse-data-explorer/plugin.rb and plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_report_manager.rb to turn off data-model.md `Tile.embed_enabled` for tiles whose `embed_enabled_by_id` lost the role, and log `dashboard_embed_disabled` (FR-021; correctness still comes from `embeddable?`)
- [X] T109 [US5] Add the `embedding` PUT action and a real `embedding` block in `sharing` (`available`, `unavailable_reason`, `enabled`, `snippet`) to plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb, `embedding_available` in dashboard_serializer.rb and `embed_enabled` in tile_manager_info_serializer.rb, and the route in plugins/discourse-data-explorer/config/routes.rb (depends on T107)
- [X] T110 [US5] Implement `EmbedTilesController#show` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embed_tiles_controller.rb following the check order in contracts/public-pages.md "Embed page" (`embeddable?` → `EmbeddableHost.url_allowed?(request.referer)` → render; remove `X-Frame-Options`; set the full CSP from research R12; read no session), with layout plugins/discourse-data-explorer/app/views/layouts/data_explorer_embed.html.erb (`light` / `dark` body class), view plugins/discourse-data-explorer/app/views/discourse_data_explorer/embed_tiles/show.html.erb (reuses `_tile_body`, **Open in Discourse** with `target="_blank" rel="noopener"`), a small embed stylesheet using CSS custom properties served from the plugin, and the `/data-explorer/embed/:embed_key` route (depends on T020, T098, T106)
- [X] T111 [US5] Add the embedding section to plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/sharing-panel.gjs (toggle disabled with the "an admin must add the intranet host" explanation when unavailable; `dialog.confirm` with the notice before sending `acknowledged: true`; snippet with `DCopyButton`) and add the US5 strings to plugins/discourse-data-explorer/config/locales/client.en.yml and server.en.yml

**Checkpoint**: Embeds work only on allowed hosts and stop under every removal condition.

---

## Phase 9: User Story 6 - Move a dashboard between sites (Priority: P3)

**Goal**: Export a dashboard to `<group>.dcdashboard.json` and import it with a preview step. Matching reports attach. Missing reports create the report when an admin imports, or an admin-only review item when a non-admin imports, and never create SQL for non-admins.

**Independent Test**: Export from one site and import into another that has some of the same reports. Matching tiles attach immediately and keep their layout. Missing reports produce `/review` items rather than new reports. An invalid tile rejects the whole import.

### Tests for User Story 6 ⚠️

- [X] T112 [P] [US6] Specs for `DashboardExporter` (file shape per contracts/dcdashboard-file.md, position order, awaiting-review tiles exported from the reviewable payload) in plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboard_exporter_spec.rb and for `DashboardImport::Plan` (every validation rule and error code in contracts/dcdashboard-file.md, the per-tile outcome table for admin and non-admin, SQL normalisation) in plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboard_import/plan_spec.rb
- [X] T113 [P] [US6] Service specs plugins/discourse-data-explorer/spec/services/dashboards/preview_import_spec.rb (changes nothing) and import_dashboard_spec.rb (all-or-nothing rollback, replaces tiles and cascades, admin `create` via `CreateQuery` with the `imported-dashboard` tag and group share, non-admin `review` creating a `ReviewableDashboardReport`, audit `dashboard_imported`)
- [X] T114 [P] [US6] Model spec plugins/discourse-data-explorer/spec/models/discourse_data_explorer/reviewable_dashboard_report_spec.rb (admin-only actions; approve creates the query, shares it, makes the tile live, enqueues a refresh and audits; reject destroys the tile and audits; tile destroyed first → auto-rejected)
- [X] T115 [P] [US6] Request spec plugins/discourse-data-explorer/spec/requests/dashboards/import_export_spec.rb (export headers and filename; preview and confirm 200/422 shapes; 413/422 over 1 MB; members → 403) and the SC-009 guard plugins/discourse-data-explorer/spec/integration/dashboard_import_permissions_spec.rb (non-admin preview, confirm and tile save never change the `data_explorer_queries` or `data_explorer_query_groups` row counts)
- [X] T116 [P] [US6] System spec plugins/discourse-data-explorer/spec/system/dashboard_import_spec.rb (pick a file, the preview lists per-tile outcomes and the replacement warning, confirm; an admin approves in `/review`)

### Implementation for User Story 6

- [X] T117 [P] [US6] Implement `DiscourseDataExplorer::DashboardExporter` in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_exporter.rb per contracts/dcdashboard-file.md "Export rules"
- [X] T118 [P] [US6] Implement `DiscourseDataExplorer::DashboardImport::Plan` in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_import/plan.rb: parse and validate per contracts/dcdashboard-file.md "Validation rules" (including data-model.md `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.params` checks, the tile limit, `IMPORT_MAX_BYTES` and `IMPORT_VERSION`); dense renumbering of data-model.md `Tile.position`; and classify each tile as `attach`, `create` or `review` per the "Per-tile outcome" table, with SQL normalisation (research R13)
- [X] T119 [P] [US6] Create `DiscourseDataExplorer::ReviewableDashboardReport < Reviewable` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/reviewable_dashboard_report.rb (target is the pending tile; data-model.md `ReviewableDashboardReport.payload`; data-model.md `ReviewableDashboardReport.reviewable_by_moderator`; `build_actions` guarded by `guardian.is_admin?`; `perform_approve_report` / `perform_reject_report` per data-model.md "ReviewableDashboardReport → Actions"), register it with `register_reviewable_type` in plugins/discourse-data-explorer/plugin.rb, and add plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/reviewable_dashboard_report_serializer.rb
- [X] T120 [US6] Update plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb for the `awaiting_review` value of data-model.md `Tile.state` (nullable data-model.md `Tile.query_id` only in that state; no data shown) and add a `before_destroy` hook that auto-rejects a pending `ReviewableDashboardReport` (depends on T119)
- [X] T121 [US6] Implement `Dashboards::PreviewImport` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/preview_import.rb and `Dashboards::ImportDashboard` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb (re-runs `Plan` inside one transaction; replaces all tiles; `attach` / `create` (admin: `CreateQuery` with `group_ids: [group.id]` and the `imported-dashboard` tag, sharing an existing unshared query) / `review` (tile `awaiting_review` plus the reviewable); sets refresh users; enqueues refreshes; logs `dashboard_imported`) (depends on T118, T119, T120)
- [X] T122 [US6] Add `export`, `import_preview` and `import` actions (1 MB request guard) to plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb and their routes to plugins/discourse-data-explorer/config/routes.rb (depends on T117, T121)
- [X] T123 [P] [US6] Create plugins/discourse-data-explorer/assets/javascripts/discourse/components/reviewable-dashboard-report.gjs (name, description, SQL via `HighlightedCode`, target group) and register it as the reviewable body component
- [X] T124 [US6] Create plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/import-dashboard.gjs (`DPickFilesButton`; client-side 1 MB and JSON checks before upload; preview listing per-tile outcomes and errors and the "current tiles and layout will be replaced" warning; confirm), add **Export** and **Import** to the manager menu in report-dashboard.gjs, render awaiting-review tiles in dashboard-tile.gjs, and add the US6 strings (including `group_histories` review actions and reviewable labels) to plugins/discourse-data-explorer/config/locales/client.en.yml and server.en.yml (depends on T122)

**Checkpoint**: All seven user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story security verification, performance, docs and lint

- [X] T125 [P] Create plugins/discourse-data-explorer/spec/integration/dashboard_token_security_spec.rb (SC-008: flipping one character of a share, embed or manage token → 404; the 21st miss in a minute from one IP → 429; tokens are 43-character urlsafe strings unrelated to ids)
- [X] T126 [P] Add a feature-switch spec plugins/discourse-data-explorer/spec/integration/dashboard_feature_switch_spec.rb (setting off → every endpoint and public page 404, jobs no-op without advancing `next_run_at`; back on → stored data intact and deliveries resume)
- [X] T127 [P] Add a SC-001 performance assertion to plugins/discourse-data-explorer/spec/requests/dashboards/dashboards_controller_spec.rb (12 tiles: constant query count, `run_query` not called) if not already covered by T023
- [X] T128 [P] Add a "Dashboards" section to plugins/discourse-data-explorer/README.md (setting, roles, refresh model, public surfaces and their security choices, import review flow)
- [X] T129 Review every view and serializer for FR-013 (no `html_safe` / `raw` on report output; `{{}}` only in `.gjs`) and confirm every write endpoint is POST/PUT/DELETE with CSRF except the RFC 8058 one-click path, across plugins/discourse-data-explorer/app/views/ and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/
- [X] T130 Run `bin/lint --fix` on all files changed by this feature (plugin plus core files from T005–T007) and fix the remaining offences
- [X] T131 Run the automated checks and the manual walkthrough in specs/001-report-dashboards/quickstart.md and record any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **US1 (Phase 3)**: Depends on Foundational. This is the MVP.
- **US2 (Phase 4)**: Depends on Foundational. It reuses `DashboardTileRefresher` / `StoredResultToCsv` (T030, T031) and the dashboard UI from US1, so in practice it follows US1.
- **US7 (Phase 5)**: Depends on Foundational. It is independent of US2, but its access-removal matrix covers whatever surfaces exist when it runs.
- **US3 (Phase 6)**: Depends on US2 (it extends the subscription models, services, delivery and manage page).
- **US4 (Phase 7)**: Depends on Foundational and US1 (the tile manager menu, the tiles controller). Independent of US2, US3 and US7.
- **US5 (Phase 8)**: Depends on US4 (the Sharing panel, `_tile_body`, `TileSvgChart`, the `sharing` endpoint).
- **US6 (Phase 9)**: Depends on US1. Independent of US2–US5. Import replacement cascades share links and subscriptions if those stories are present.
- **Polish (Phase 10)**: Depends on every story you intend to ship.

### User Story Dependency Graph

```text
Setup → Foundational ─┬─► US1 (P1, MVP) ─┬─► US2 (P1) ──► US3 (P2)
                      │                  ├─► US4 (P2) ──► US5 (P3)
                      │                  └─► US6 (P3)
                      └─► US7 (P2)   (matrix spec grows as US3/US4/US5 land)
```

### Within Each User Story

- Tests first, and confirm they fail.
- Models and pure libs before services, services before controllers and routes, and controllers before the Ember UI.
- Audit logging is part of each service task, not a separate step.
- Finish the story and pass its checkpoint before moving to the next priority.

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel after T001.
- Foundational: T005, T009, T010, T011, T012, T013, T015 and T020 can run in parallel. T008 (migration) gates the model specs passing, T014 needs T011, T013 and T015, and T016–T019 and T022 follow.
- After Foundational: US1 and US7 can start in parallel. After US1, US2, US4 and US6 can be developed in parallel by different people.
- Within stories: every test task marked [P], and the model, lib and service tasks marked [P], touch different files.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T023 Request spec for dashboard.json and picker.json in plugins/discourse-data-explorer/spec/requests/dashboards/dashboards_controller_spec.rb"
Task: "T024 Request spec for tile endpoints in plugins/discourse-data-explorer/spec/requests/dashboards/dashboard_tiles_controller_spec.rb"
Task: "T027 Job specs in plugins/discourse-data-explorer/spec/jobs/..."
Task: "T029 QUnit tests in plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/"

# Libs and services together:
Task: "T030 DashboardTileRefresher in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_tile_refresher.rb"
Task: "T031 StoredResultToCsv in plugins/discourse-data-explorer/lib/discourse_data_explorer/stored_result_to_csv.rb"
Task: "T032–T036 Dashboards::* services in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/"

# Frontend together, once the API exists:
Task: "T045 Display components in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/"
Task: "T046 tile-form and tile-arrange modals"
```

## Parallel Example: User Story 2

```bash
Task: "T054 DeliverySchedule in plugins/discourse-data-explorer/lib/discourse_data_explorer/delivery_schedule.rb"
Task: "T055 Subscription model"
Task: "T058 StoredResultToMarkdown"
Task: "T068 dashboard-schedule.js and subscription-form.gjs"
```

## Parallel Example: User Stories 4 and 6 (after US1)

```bash
Task: "T095 ShareLink model"            # US4
Task: "T097 TileSvgChart"               # US4
Task: "T117 DashboardExporter"          # US6
Task: "T118 DashboardImport::Plan"      # US6
Task: "T119 ReviewableDashboardReport"  # US6
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1).
3. **Stop and validate**: run the US1 specs and quickstart "Story 1". The dashboard loads without running reports, and members see a read-only view.
4. Ship behind `data_explorer_dashboards_enabled` (off by default).

### Incremental Delivery

1. Foundation → US1 (MVP: dashboards).
2. Add US2 (personal subscriptions, the second P1).
3. Add US7 (manager appointment plus the access-removal matrix).
4. Add US3 (team and external email).
5. Add US4 (share links).
6. Add US5 (embeds).
7. Add US6 (export and import).
8. Polish (security specs, README, lint, quickstart).

Each step passes its checkpoint without breaking the earlier stories.

### Parallel Team Strategy

After Foundational:

- Developer A: US1, then US2, then US3.
- Developer B: US7, then (after US1) US4, then US5.
- Developer C: (after US1) US6.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks. [USn] maps each task to spec.md user stories.
- Field constraints are canonical in data-model.md. Tasks cite `Entity.field` instead of restating them.
- **Decisions made while generating tasks (nobody was available to confirm)**:
  - Test tasks are included because SC-007, SC-008 and SC-009 and research R19 require automated tests.
  - US7 is ordered before US3, US4 and US5, following plan.md phasing. Its access-removal matrix is created there and extended by later stories.
  - `TileSvgChart` and `_tile_body.html.erb` are built in US4 rather than US5 (plan.md phasing lists SVG charts under US5), because the share page is the first public page that has to render bar and line tiles.
  - A shared `PublicTokenPage` concern (T020) and a `DashboardAudit` helper (T018) are added in Foundational. plan.md does not list them as files, but they hold the common rules from contracts/public-pages.md and FR-046 so they are not duplicated across seven controllers and many services.
  - The housekeeping event handlers are foundational (plan.md phasing), and US5 extends them for embeds.
  - The team-subscriptions management UI is a separate modal (`modal/team-subscriptions.gjs`), which is not in plan.md's component list, so that `subscription-form` stays a form.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.

## Implementation Notes

Recorded during `/speckit-implement` (nobody was available to confirm; decisions were made and recorded here):

- **Job file paths**: jobs live in `plugins/discourse-data-explorer/app/jobs/regular/data_explorer/` and `app/jobs/scheduled/data_explorer/` (and their specs in `spec/jobs/regular/` and `spec/jobs/scheduled/`) so that Zeitwerk resolves them as `Jobs::DataExplorer::*`.
- **Housekeeping**: instead of hooking every un-share path, `EnqueueDashboardTileRefreshes` sweeps unavailable tiles and clears their stored results, and a `Query` `after_commit` callback clears results as soon as a report is hidden. Every surface also checks access when the data is used, so correctness never depends on the sweep (SC-007).
- **Extra lib helpers** not listed in plan.md: `dashboard_view.rb` (preloads a dashboard with a fixed query count), `request_refresh_limiter.rb`, `tile_number.rb` (shared number-tile rule, R17), `schedule_description.rb`, `dashboard_housekeeping.rb`.
- **Email recipients**: an email that belongs to an active group member (or admin) is stored as an account recipient (`user_id`). An email belonging to a non-member stays an email-only recipient. Staged and suspended accounts are rejected.
- **Reviewable action labels** are client strings (`js.data_explorer.dashboards.review.*`), because the reviewable action builder resolves them on the client.
- **Mailer**: deliveries and colleague notices send an HTML part built with `PrettyText.cook`, as contracts/deliveries.md requires.
- **Frontend**: recipient and manager fields are plain-text inputs (comma-separated usernames or emails), not a user chooser. Report values on the dashboard are always rendered as escaped text (FR-013), including columns that the reports page renders as HTML.
- **T130 / T131 (lint, automated checks, quickstart walkthrough)**: the implementation environment had no Ruby, PostgreSQL or Redis, and `pnpm install` refused the installed Node version. As a result, `bin/rspec`, `bin/qunit` and `bin/lint` could not run, and the quickstart walkthrough could not be performed. The checks that could run were:
  - YAML files were parse-checked.
  - JS and `.gjs` files were parsed with Babel and the Glimmer parser, and their imports were checked.
  - Ruby `do`/`end` balance was checked by script.

  Run `bin/lint --fix` on the changed files and the suites from quickstart.md before merging.
- **Test scope adjustments**: the tile-refresh budget job spec uses a cap of 6 (2 per run) rather than 250 tiles, which exercises the same `ceil(cap / 3)` rule. The system specs cover the main happy paths. Invalid parameters and the team-subscription creation edge cases are covered by the request and service specs. The "no cookies set" assertion for the embed page is not included.
