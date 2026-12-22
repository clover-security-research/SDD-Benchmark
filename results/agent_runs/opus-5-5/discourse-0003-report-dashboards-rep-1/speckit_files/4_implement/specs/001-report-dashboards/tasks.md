---

description: "Task list for Report Dashboards (team dashboards, subscriptions and sharing for Data Explorer reports)"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (http-api.md, dcdashboard-file.md), quickstart.md

**Tests**: Included. The spec has mandatory acceptance scenarios, and plan.md (Testing, gate G14), research.md R18 and quickstart.md name the RSpec and QUnit suites explicitly, including the `security_spec.rb` gate for SC-008/SC-009. Test tasks are written first in each story phase and should fail before implementation. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Decisions taken while generating tasks** (nobody was available to confirm):

- **Story order**: P1 stories first (US1, US2), then the P2 stories in the order plan.md "Implementation phasing" gives (US8, then US3, US4, US5), then P3 (US6, US7). US8 comes first among the P2 stories because it is small and every non-owner manager flow needs it.
- **Shared tables**: the plan specifies one migration for all 7 tables, so the migration lives in Phase 2. Models that only one story uses (share links, subscriptions, the reviewable) are created in that story's phase.
- **Route collision**: the existing `get "/g/:group_name/reports/:id"` route would capture `/reports/dashboard`, `/reports/managers` and `/reports/list`. Phase 2 adds a numeric `id` constraint to the existing group report routes rather than relying only on declaration order.
- **US3/US4 split**: subscription models, the next-delivery calculator, the delivery scheduler and the PM channel belong to US3 (the first story that delivers). Team subscriptions, email-only recipients, the mailer, manage pages, add a colleague and bounces belong to US4.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Every task names exact file paths

## Path Conventions

- `P/` below is shorthand only in this section; **task descriptions use full repo-relative paths**.
- Plugin: `plugins/discourse-data-explorer/` (`app/`, `lib/discourse_data_explorer/`, `config/`, `db/migrate/`, `assets/`, `spec/`, `test/javascripts/`)
- Core (generic extension point only, R12): `app/models/group_history.rb`, `lib/discourse_plugin_registry.rb`, `lib/plugin/instance.rb`, `spec/`
- Dashboard code is grouped under `dashboards/` sub-namespaces (`DiscourseDataExplorer::Dashboards::…`) except ActiveRecord models, which live directly under `app/models/discourse_data_explorer/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, strings, stylesheets and directories that every story uses

- [X] T001 Add the six settings from research.md R16 (`data_explorer_dashboards_enabled`, `_max_tiles`, `_max_outside_recipients`, `_embed_hosts` as `host_list`, hidden `_refresh_cap`, hidden `_max_import_bytes`) with the defaults, min/max, client flags and `area: "data_explorer"` given there, following `.skills/discourse-site-settings`, in plugins/discourse-data-explorer/config/settings.yml
- [X] T002 [P] Add sentence-case setting descriptions for the six settings and an empty `data_explorer.dashboards` key tree (to be filled by each story) in plugins/discourse-data-explorer/config/locales/server.en.yml
- [X] T003 [P] Add an empty `js.data_explorer.dashboards` key tree and `groups.manage.logs.data_explorer_*` labels for the 16 GroupHistory actions listed in data-model.md "GroupHistory actions" in plugins/discourse-data-explorer/config/locales/client.en.yml
- [X] T004 [P] Create plugins/discourse-data-explorer/assets/stylesheets/report-dashboards.scss with the `.report-dashboard` BEM block root (per docs/developer-guides/docs/03-code-internals/26-css-guidelines-bem.md) and register it with `register_asset` in plugins/discourse-data-explorer/plugin.rb
- [X] T005 [P] Create the empty directories with `.gitkeep` only where nothing else lands yet: plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/, plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/, plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/, plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboards/, plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/, plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/, plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, core models, the core group-history extension point, authorization, eligibility and the feature-flag guard

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T006 [P] Write core specs for plugin-registered group-history actions (merge into `GroupHistory.actions`, ids < 1000 raise, duplicate name or id raises at registration) in spec/models/group_history_spec.rb and spec/lib/plugin/instance_spec.rb
- [X] T007 [P] Write guardian specs for `can_see_group_dashboard?`, `can_manage_group_dashboard?` (admin, owner, designated member, designated user who left the group, plain member, outsider) and `can_designate_report_managers?` (admin, owner, non-owner manager) in plugins/discourse-data-explorer/spec/lib/dashboards/guardian_extension_spec.rb
- [X] T008 [P] Write `TileEligibility` specs covering every rule in data-model.md "Eligibility" (setting off, each non-active `status`, derived-unavailable via NULL/hidden/unshared query, refresh user inactive/suspended/staged/not a manager), `member_visible?` vs `public?`, and the share-link creator check, in plugins/discourse-data-explorer/spec/lib/dashboards/tile_eligibility_spec.rb
- [X] T009 [P] Write `Token` specs (deterministic token for the same purpose/id/nonce, different purposes never collide, lookup by digest only, tampered token finds nothing) in plugins/discourse-data-explorer/spec/lib/dashboards/token_spec.rb
- [X] T010 [P] Write model specs for `ReportManager`, `Dashboard`, `DashboardTile` and `DashboardTileResult` validations and enums in plugins/discourse-data-explorer/spec/models/dashboard_models_spec.rb

### Core extension point (R12)

- [X] T011 Add a `group_history_actions` registry set in lib/discourse_plugin_registry.rb and `Plugin::Instance#register_group_history_action(name, id)` (raises for id < 1000 or a duplicate; comments describe only the mechanism, never the plugin) in lib/plugin/instance.rb
- [X] T012 Merge plugin-registered actions into the `GroupHistory.actions` enum in app/models/group_history.rb (depends on T011)

### Schema and models

- [X] T013 Create one migration with the 7 tables, columns, nullability, defaults and indexes exactly as specified in data-model.md for `ReportManager`, `Dashboard`, `Tile`, `TileResult`, `ShareLink`, `Subscription` and `SubscriptionRecipient` (no foreign keys; `timestamptz`; partial unique indexes on `Tile.embed_key`, `SubscriptionRecipient.user_id`/`.email` per subscription; partial index on `Tile.status` and `SubscriptionRecipient.next_delivery_at`), using `.skills/discourse-migration`, in plugins/discourse-data-explorer/db/migrate/20261212000000_create_data_explorer_dashboards.rb
- [X] T014 [P] Create `DiscourseDataExplorer::ReportManager` with `belongs_to :group/:user/:designated_by`, the unique `(group_id, user_id)` validation and the membership-at-designation rule (data-model.md `ReportManager.group_id`, `ReportManager.user_id`, `ReportManager.designated_by_id`) in plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_manager.rb
- [X] T015 [P] Create `DiscourseDataExplorer::Dashboard` (`belongs_to :group`, `has_many :tiles, -> { order(:position) }, dependent: :destroy`, uniqueness of data-model.md `Dashboard.group_id`, `Dashboard.layout_version` default 0, `find_or_create_for!(group)` for lazy creation) in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb
- [X] T016 [P] Create `DiscourseDataExplorer::DashboardTile` with enums and validations for data-model.md `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.status` (stored states only; `unavailable` is derived), `Tile.params`, `Tile.position`, `Tile.refresh_user_id`, `Tile.embed_key`; `belongs_to :dashboard, :query (optional), :refresh_user`; `has_one :result, dependent: :destroy`; API string mapping for sizes (`1x1`/`2x1`/`2x2`) in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb
- [X] T017 [P] Create `DiscourseDataExplorer::DashboardTileResult` (`belongs_to :tile`, uniqueness of data-model.md `TileResult.tile_id`, `TileResult.columns`, `TileResult.column_types`, `TileResult.rows`, `TileResult.row_count`, `TileResult.refreshed_at` nullable meaning "waiting for first refresh", `record_success!` and `record_failure!` following the data-model.md TileResult rules) in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_result.rb
- [X] T018 [P] Create plugins/discourse-data-explorer/spec/fabricators/dashboard_fabricator.rb with fabricators for report manager, dashboard, tile (with a shared query) and tile result (extend in later stories for share links, subscriptions and recipients)

### Authorization, eligibility, tokens, guards

- [X] T019 Implement `DiscourseDataExplorer::Dashboards::GuardianExtension` (`can_see_group_dashboard?`, `can_manage_group_dashboard?` using the effective-manager SQL in data-model.md ReportManager, `can_designate_report_managers?`; membership joined at query time so designation lapses on leave) in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/guardian_extension.rb and mix it in with `add_to_class(:guardian, …)` in plugins/discourse-data-explorer/plugin.rb (research.md R14)
- [X] T020 [P] Implement `DiscourseDataExplorer::Dashboards::TileEligibility` (`unavailable?(tile, shared_query_ids:)`, `member_visible?`, `refreshable?`, `public?`, `share_link_serving?(link)`) exactly per data-model.md "Eligibility" and "Tile states" in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_eligibility.rb
- [X] T021 [P] Implement `DiscourseDataExplorer::Dashboards::Token` (`generate_nonce`, `derive(purpose, id, nonce)` = Base64url HMAC-SHA256 over `secret_key_base`, `digest(token)` SHA-256 hex, `find_by_token(scope, token)` by digest) per research.md R6 in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/token.rb
- [X] T022 Register the 16 GroupHistory actions with ids 1001–1016 from data-model.md "GroupHistory actions" via `register_group_history_action`, and add a small `DiscourseDataExplorer::Dashboards::AuditLog.log!(action, group:, acting_user:, subject:, …)` wrapper around `GroupActionLogger`/`GroupHistory.create!` that uses `Discourse.system_user` and `subject: "manage_link"` for manage-link actions (R12), in plugins/discourse-data-explorer/plugin.rb and plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/audit_log.rb (depends on T012)
- [X] T023 Create a shared controller concern `DiscourseDataExplorer::Dashboards::GroupScoped` (`requires_plugin`, 404 when `data_explorer_dashboards_enabled` is off, find group by `:group_name`, 404 unless `can_see_group_dashboard?`, `ensure_manager!` raising `Discourse::InvalidAccess`) per contracts/http-api.md "Conventions" in plugins/discourse-data-explorer/app/controllers/concerns/discourse_data_explorer/dashboards/group_scoped.rb
- [X] T024 Add a numeric `constraints: { id: /\d+/ }` to the existing `/g/:group_name/reports/:id` and `/g/:group_name/reports/:id/run` routes so new `/reports/dashboard…`, `/reports/managers…` and `/reports/list` paths are not captured, in plugins/discourse-data-explorer/config/routes.rb, and confirm the existing specs in plugins/discourse-data-explorer/spec/requests/group_spec.rb still pass
- [X] T025 Add `:group_destroyed` handling that enqueues `Jobs::DataExplorer::PurgeGroupDashboard`, and create that job to delete the dashboard, tiles, results, share links, subscriptions, recipients and manager rows in batches (data-model.md "Lifecycle and cleanup"), in plugins/discourse-data-explorer/plugin.rb and plugins/discourse-data-explorer/app/jobs/regular/data_explorer/purge_group_dashboard.rb

**Checkpoint**: Foundation ready — migrations run, guardian/eligibility/token specs pass, user story work can begin

---

## Phase 3: User Story 1 - Report manager builds a team dashboard (Priority: P1) 🎯 MVP

**Goal**: A report manager adds, edits, arranges and removes tiles from reports shared with the group; tiles refresh in the background and show "Refreshed N min ago"; **Refresh now** is limited to once per minute per tile.

**Independent Test**: With the feature on and a group with one shared report, a group owner adds/edits/arranges/removes tiles; the dashboard shows stored results with refresh age and never runs a report on load (quickstart.md §1).

### Tests for User Story 1

- [X] T026 [P] [US1] Write `TileParamsValidator` specs (required missing, wrong int type `"abc"`, value outside allowed list, unknown key rejected, internal `current_user_id` param rejected, per-identifier error hash) in plugins/discourse-data-explorer/spec/lib/dashboards/tile_params_validator_spec.rb
- [X] T027 [P] [US1] Write `StoredResult` specs (`fields`, `ftype`, `column_values`, `values`, `ntuples`, `each` match a live `PG::Result` for the same query; works with `ResultToMarkdown`) in plugins/discourse-data-explorer/spec/lib/dashboards/stored_result_spec.rb
- [X] T028 [P] [US1] Write `TileRefresher` specs (success overwrites result and clears error; failure keeps `refreshed_at`; ineligible refresh user sets `needs_resave` without running; invalid params set `params_invalid`; runs as `refresh_user` with the result limit) in plugins/discourse-data-explorer/spec/lib/dashboards/tile_refresher_spec.rb
- [X] T029 [P] [US1] Write service specs for `CreateTile` (tile limit under lock, unshared/hidden query rejected, params invalid, enqueues refresh, audit entry), `UpdateTile` (editor becomes refresh user, status recomputed), `DestroyTile`, `SaveLayout` (must list every tile once, increments `layout_version`) and `RefreshTileNow` (rate limit per tile) in plugins/discourse-data-explorer/spec/services/dashboards/tile_services_spec.rb
- [X] T030 [P] [US1] Write job specs for `ScheduleDashboardTileRefreshes` (oldest first with NULLs first, slice = `ceil(refresh_cap / 15)`, skips non-active and when the setting is off) and `RefreshDashboardTile` (mutex, re-checks eligibility) in plugins/discourse-data-explorer/spec/jobs/dashboards/tile_refresh_jobs_spec.rb
- [X] T031 [P] [US1] Write request specs for manager endpoints: `available-reports`, `POST/PUT/DELETE tiles`, `PUT layout`, `POST tiles/:id/refresh` (202, then 429 with `wait_seconds`), plain member gets 403, outsider gets 404, setting off gives 404, in plugins/discourse-data-explorer/spec/requests/dashboards/tiles_spec.rb
- [X] T032 [P] [US1] Write the system spec for the build flow (Dashboard tab selected by default, List tab present, add tile with invalid then valid params, "Waiting for first refresh", drag to reorder persists) with a page object in plugins/discourse-data-explorer/spec/system/dashboards/build_dashboard_spec.rb and plugins/discourse-data-explorer/spec/system/page_objects/pages/group_dashboard.rb
- [X] T033 [P] [US1] Write QUnit component tests for `dashboard-grid` (renders tiles by position, drag reorder calls save) and the tile editor's per-parameter error display in plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/dashboard-grid-test.gjs and plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/tile-editor-test.gjs

### Implementation for User Story 1

- [X] T034 [P] [US1] Implement `DiscourseDataExplorer::Dashboards::TileParamsValidator` using `Parameter.create_from_sql`/`query.params` and `cast_to_ruby`, enforcing data-model.md `Tile.params` (string values keyed by identifier; unknown keys and internal params rejected), returning `{ identifier => message }`, in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_params_validator.rb
- [X] T035 [P] [US1] Implement `DiscourseDataExplorer::Dashboards::StoredResult` (PG::Result-compatible adapter over a `DashboardTileResult`, with `limit(n)` for the 100-row display cap) per research.md R5 in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/stored_result.rb
- [X] T036 [US1] Implement `DiscourseDataExplorer::Dashboards::TileRefresher.refresh!(tile)` (eligibility via `TileEligibility.refreshable?`, params via `TileParamsValidator`, `DataExplorer.run_query(query, params, current_user: tile.refresh_user, limit: SiteSetting.data_explorer_query_result_limit)`, write data-model.md `TileResult.columns`, `TileResult.column_types`, `TileResult.rows`, `TileResult.truncated`, `TileResult.last_error` via `QueryErrorFormatter`; set `Tile.status` to `needs_resave`/`params_invalid` on failure) in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb (depends on T034)
- [X] T037 [P] [US1] Create `Jobs::DataExplorer::RefreshDashboardTile` (per-tile `DistributedMutex`, setting guard, calls `TileRefresher`) in plugins/discourse-data-explorer/app/jobs/regular/data_explorer/refresh_dashboard_tile.rb
- [X] T038 [P] [US1] Create `Jobs::DataExplorer::ScheduleDashboardTileRefreshes` (`every 1.minute`, active tiles with stale or NULL `refreshed_at`, `ORDER BY refreshed_at ASC NULLS FIRST`, `LIMIT ceil(refresh_cap/15)`, enqueue refresh jobs) per research.md R3 in plugins/discourse-data-explorer/app/jobs/scheduled/data_explorer/schedule_dashboard_tile_refreshes.rb
- [X] T039 [P] [US1] Implement `Dashboards::CreateTile` service (contract on data-model.md `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.params`; policy `can_manage_group_dashboard?`; query in `Query.for_group(group)` and without internal params; tile limit `data_explorer_dashboards_max_tiles` under `dashboard.lock!`; append position; `refresh_user = guardian.user`; enqueue refresh; audit `data_explorer_tile_created`) following `.skills/discourse-service-authoring` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb
- [X] T040 [P] [US1] Implement `Dashboards::UpdateTile` (optional fields with the same data-model.md `Tile.*` constraints, editor becomes `Tile.refresh_user_id` (FR-016), recompute `Tile.status`, enqueue refresh when query or params change, audit `data_explorer_tile_edited` with a changed-field summary) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb
- [X] T041 [P] [US1] Implement `Dashboards::DestroyTile` (destroy with cascades, re-number positions, audit `data_explorer_tile_removed`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/destroy_tile.rb
- [X] T042 [P] [US1] Implement `Dashboards::SaveLayout` (body lists every tile exactly once, sets `Tile.position` and `Tile.size`, increments data-model.md `Dashboard.layout_version`, last save wins) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/save_layout.rb
- [X] T043 [P] [US1] Implement `Dashboards::RefreshTileNow` (`RateLimiter` keyed by tile, 1 per minute, 429 `wait_seconds`; sets data-model.md `Tile.last_manual_refresh_at`; enqueues the refresh job) per research.md R7 in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile_now.rb
- [X] T044 [P] [US1] Create `TileSerializer` (shape in contracts/http-api.md "Tile": `availability` derived, `result` null when unavailable/pending/rejected/waiting, max 100 rows, `manager` object only when `can_manage`, `last_error` never to non-managers) and `DashboardSerializer` in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/tile_serializer.rb and plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/dashboard_serializer.rb
- [X] T045 [US1] Implement `DashboardsController#show` (no dashboard → empty tiles, `layout_version: 0`; never runs a report), `#available_reports` (only `Query.for_group(group)`, excluding internal-param reports, with `Parameter#to_hash`), `#layout` and `TilesController#create/#update/#destroy/#refresh` calling the services with standard 201/200/204/202/422/429 handling, in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/dashboards_controller.rb and plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/tiles_controller.rb (depends on T023, T039–T044)
- [X] T046 [US1] Add the US1 routes from contracts/http-api.md "Group dashboard" (`dashboard.json`, `dashboard/available-reports.json`, `dashboard/tiles` CRUD, `dashboard/layout`, `dashboard/tiles/:id/refresh`) in plugins/discourse-data-explorer/config/routes.rb
- [X] T047 [P] [US1] Add US1 server strings (tile limit "This dashboard already has the maximum of %{count} tiles", params errors, "This report can't be used on a dashboard", refresh retry message) in plugins/discourse-data-explorer/config/locales/server.en.yml
- [X] T048 [P] [US1] Create the `ajax` wrapper `lib/dashboard-api.js` (load dashboard, available reports, create/update/delete tile, save layout, refresh now) in plugins/discourse-data-explorer/assets/javascripts/discourse/lib/dashboard-api.js
- [X] T049 [US1] Update the route map: `group.reports.index` becomes the dashboard when `siteSettings.data_explorer_dashboards_enabled`, add `group.reports.list` (`/list`) declared before `show`, keep `show` (`/:query_id`) with its numeric check in the model hook, in plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js
- [X] T050 [US1] Create the list route and template by moving today's index list into plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/list.js and plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/list.gjs, and make plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/index.js load the dashboard (or the list when the setting is off) with plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/index.gjs rendering Dashboard/List tabs using ui-kit horizontal nav
- [X] T051 [P] [US1] Create `refresh-age.gjs` (template-only, uses `dAgeWithTooltip`; "Waiting for first refresh" when null) and `tile-status.gjs` (status/availability messages, error indicator for managers) in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/refresh-age.gjs and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile-status.gjs
- [X] T052 [P] [US1] Create `tile-body.gjs` (table via existing `query-result` rendering, number = first column of first row, bar/line via `data-explorer-chart.gjs`, "Showing 100 of N rows" note) in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile-body.gjs
- [X] T053 [US1] Create `dashboard-tile.gjs` (title, body, refresh age, status, manager menu with Edit, Remove, Refresh now) in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/dashboard-tile.gjs (depends on T051, T052)
- [X] T054 [US1] Create `dashboard-grid.gjs` (CSS grid with `--size-*` modifiers; reordering with `dDragAndDropSource`/`dDragAndDropTarget` from `discourse/ui-kit/modifiers`, saves layout; **Add tile** button for managers) in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/dashboard-grid.gjs (depends on T053)
- [X] T055 [US1] Create the FormKit tile editor modal (report picker from `available-reports`, title max 120, visualization, size, parameter fields reusing `param-input-form.gjs` definitions, server per-parameter errors mapped to fields; **Request a report for this group** entry point hidden until US1 T057 lands) in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/tile-editor.gjs
- [X] T056 [P] [US1] Add US1 client strings (tabs, Add tile, editor labels, visualization and size names, Refresh now, retry message, waiting/unavailable/needs re-save/parameters need updating messages) in plugins/discourse-data-explorer/config/locales/client.en.yml, and grid/tile styles in plugins/discourse-data-explorer/assets/stylesheets/report-dashboards.scss
- [X] T057 [US1] Implement **Request a report for this group** (D1): `Dashboards::RequestReport` service (description 10–2000 chars, PM from system user to `admins` group, `RateLimiter` 3/day per user per group), `DashboardsController#report_requests` returning 204, route `POST /g/:group_name/reports/dashboard/report-requests`, and `modal/request-report.gjs`, in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/request_report.rb, plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/dashboards_controller.rb, plugins/discourse-data-explorer/config/routes.rb and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/request-report.gjs

**Checkpoint**: A group owner can build a dashboard end to end; US1 specs and QUnit tests pass

---

## Phase 4: User Story 2 - Members view the dashboard (Priority: P1)

**Goal**: Members see every tile with its latest stored result and related-object cards limited to their own visibility, with no manager controls, within the performance target and without running reports.

**Independent Test**: Seed a dashboard with stored results via fabricators; a plain member loads it, sees all tiles and no manager controls; an outsider gets 404; query count is constant and `DataExplorer.run_query` is never called (quickstart.md §2).

### Tests for User Story 2

- [X] T058 [P] [US2] Write request specs for member reads: member sees all tiles and no `manager` objects; outsider and anonymous get the same 404 as `/g/:group/reports.json`; unshared/hidden report shows `availability: "unavailable"` with `result: null`; relations for a post in a category the member cannot see expose no title/excerpt; `GET tiles/:id.csv` returns stored rows; in plugins/discourse-data-explorer/spec/requests/dashboards/member_view_spec.rb
- [X] T059 [P] [US2] Write the performance request spec: SQL query count for 1 vs 12 tiles is equal (`track_sql_queries`), and `DataExplorer.run_query` is never called by dashboard show or CSV, in plugins/discourse-data-explorer/spec/requests/dashboards/performance_spec.rb
- [X] T060 [P] [US2] Write the member system spec (no Add tile, edit, sharing, export or import controls; tiles and refresh ages visible) in plugins/discourse-data-explorer/spec/system/dashboards/member_view_spec.rb
- [X] T061 [P] [US2] Write a QUnit component test for `dashboard-tile` (member vs manager controls, unavailable and waiting states, number/table rendering) in plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/dashboard-tile-test.gjs

### Implementation for User Story 2

- [X] T062 [US2] Resolve related-object cards at read time with the viewer's guardian: run `DataExplorer.add_extra_data` on `StoredResult.limit(100)` per tile and expose `relations`, `colrender`, `hidden_relations` in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/tile_serializer.rb (research.md R5, D2)
- [X] T063 [US2] Make dashboard show run a constant number of queries: `includes(:query, :result)`, one `pluck` of shared query ids passed to `TileEligibility.unavailable?(…, shared_query_ids:)`, one effective-manager check, in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/dashboards_controller.rb (research.md R17)
- [X] T064 [US2] Add `TilesController#csv` (member or admin; stored rows only; `text/csv` with filename `<tile-slug>-<date>.csv`) and the route `GET /g/:group_name/reports/dashboard/tiles/:id.csv` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/tiles_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T065 [US2] Hide every manager control unless `dashboard.can_manage` / `tile.can_manage`, add a **Download CSV** tile action for members, and render related-object cards through the existing `query-result` row rendering in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/dashboard-tile.gjs and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile-body.gjs
- [X] T066 [US2] Show the **Dashboard** tab only for groups with at least one shared report (otherwise land on the list) per FR-001 in plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/index.js

**Checkpoint**: US1 + US2 deliver the P1 MVP: managers build, members view

---

## Phase 5: User Story 8 - Group owner designates report managers (Priority: P2)

**Goal**: Owners and admins designate and remove report managers on the Reports tab; designation lapses when the user leaves the group.

**Independent Test**: Owner designates a member → member gets manager controls and a group log entry appears; non-owner manager gets 403; removing the member from the group removes them from the list (quickstart.md §8).

### Tests for User Story 8

- [X] T067 [P] [US8] Write service specs for `DesignateReportManager` (must be a member, owner/admin only, idempotent, audit `data_explorer_report_manager_added`) and `RemoveReportManager` (owners cannot be removed, audit `…_removed`) in plugins/discourse-data-explorer/spec/services/dashboards/report_manager_services_spec.rb
- [X] T068 [P] [US8] Write request specs for `GET/POST/DELETE /g/:group_name/reports/managers` (owner 201/204, non-owner manager 403, member list shows owners with `owner: true`, user removed from group disappears) in plugins/discourse-data-explorer/spec/requests/dashboards/report_managers_spec.rb
- [X] T069 [P] [US8] Write the system spec for designating and removing a manager in plugins/discourse-data-explorer/spec/system/dashboards/report_managers_spec.rb

### Implementation for User Story 8

- [X] T070 [P] [US8] Implement `Dashboards::DesignateReportManager` (contract `username`; policies `can_designate_report_managers?`, target is a member; creates a row per data-model.md `ReportManager.user_id`, `ReportManager.designated_by_id`; audit) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/designate_report_manager.rb
- [X] T071 [P] [US8] Implement `Dashboards::RemoveReportManager` (owners refused; destroys the row; audit) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_report_manager.rb
- [X] T072 [US8] Implement `ReportManagersController` (`index` listing owners plus designated current members with `designated_by`; `create` 201; `destroy` 204) and routes `GET/POST /g/:group_name/reports/managers(.json)`, `DELETE /g/:group_name/reports/managers/:username`, in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/report_managers_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T073 [US8] Add a `:user_removed_from_group` handler deleting the user's `ReportManager` row for that group in plugins/discourse-data-explorer/plugin.rb
- [X] T074 [US8] Create `modal/report-managers.gjs` (list with owner badge, FormKit user chooser limited to group members, remove action; only shown when `can_designate_managers`) and a **Managers** button on the dashboard, with client strings, in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/report-managers.gjs, plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/index.gjs and plugins/discourse-data-explorer/config/locales/client.en.yml

**Checkpoint**: Non-owner team leads can be made managers; revocation is immediate

---

## Phase 6: User Story 3 - Member subscribes themselves (Priority: P2)

**Goal**: A member subscribes to a tile or the whole dashboard and receives a PM from the system user on the chosen schedule, format and timezone, with a stable manage link.

**Independent Test**: A member creates a subscription; making it due and running the delivery job produces exactly one PM with the chosen format; running again sends nothing; removing the member from the group stops delivery (quickstart.md §3).

### Tests for User Story 3

- [X] T075 [P] [US3] Write `NextDeliveryCalculator` specs (daily, weekdays Mon–Fri in the subscription timezone, weekly on `day_of_week`, monthly on the 1st, recipient `time_of_day` override, spring-forward gap → first valid minute, fall-back ambiguity → sent once, Europe/Madrid case) in plugins/discourse-data-explorer/spec/lib/dashboards/next_delivery_calculator_spec.rb
- [X] T076 [P] [US3] Write `DeliveryRenderer` specs (subject `[<site title>] <title> — <date>`, one table per tile up to 100 rows, "Showing 100 of N rows", refresh age, footer with manage link, anonymous guardian for relations, CSV omitted with a note when `csv` is not authorized) in plugins/discourse-data-explorer/spec/lib/dashboards/delivery_renderer_spec.rb
- [X] T077 [P] [US3] Write service specs for `CreateSubscription` (self kind: member only, single owner recipient, `emails`/`member_usernames`/`kind: team` refused for non-managers), `UpdateSubscription` and `DestroySubscription` in plugins/discourse-data-explorer/spec/services/dashboards/subscription_services_spec.rb
- [X] T078 [P] [US3] Write job specs for `DeliverDueSubscriptions` (atomic claim, no double send on re-run, skips paused, setting off does nothing) and `DeliverSubscription` (PM per account recipient, dashboard order, skip-when-empty, ineligible member skipped, unavailable tile omitted, stale tile refreshed once before delivery) in plugins/discourse-data-explorer/spec/jobs/dashboards/delivery_jobs_spec.rb
- [X] T079 [P] [US3] Write request specs for `GET/POST/PUT/DELETE /g/:group_name/reports/dashboard/subscriptions` as a member (201 with `next_delivery_at`, 403 for emails) in plugins/discourse-data-explorer/spec/requests/dashboards/subscriptions_spec.rb
- [X] T080 [P] [US3] Write a QUnit component test for the subscribe modal (frequency options, weekly day picker, time/timezone, format, skip when empty) in plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard/subscribe-modal-test.gjs

### Implementation for User Story 3

- [X] T081 [P] [US3] Create `DiscourseDataExplorer::DashboardSubscription` with enums and validations for data-model.md `Subscription.kind`, `Subscription.frequency`, `Subscription.time_of_day`, `Subscription.day_of_week` (required for weekly), `Subscription.timezone`, `Subscription.name`, `Subscription.allow_colleague_additions` (always false for `self`), `Subscription.owner_id`, `Subscription.tile_id` (NULL = whole dashboard); `has_many :recipients, dependent: :destroy` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb
- [X] T082 [P] [US3] Create `DiscourseDataExplorer::DashboardSubscriptionRecipient` with enums and validations for data-model.md `SubscriptionRecipient.user_id`/`SubscriptionRecipient.email` (exactly one set; email lowercased, `EmailValidator`, unique per subscription), `SubscriptionRecipient.added_via`, `SubscriptionRecipient.format`, `SubscriptionRecipient.time_of_day`, `SubscriptionRecipient.paused`, `SubscriptionRecipient.paused_reason`, `SubscriptionRecipient.nonce`, `SubscriptionRecipient.token_digest` (set via `Dashboards::Token` with purpose `manage` after create), `SubscriptionRecipient.next_delivery_at`; `#manage_token` and `#manage_url` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription_recipient.rb
- [X] T083 [US3] Add `has_many :subscriptions, dependent: :destroy` to plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb and `has_many :subscriptions, dependent: :destroy` (tile-scoped) to plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb, and extend plugins/discourse-data-explorer/spec/fabricators/dashboard_fabricator.rb with subscription and recipient fabricators
- [X] T084 [P] [US3] Implement `DiscourseDataExplorer::Dashboards::NextDeliveryCalculator.next_after(time, subscription, recipient)` with `TZInfo` per research.md R10 and data-model.md `Subscription.frequency`, `Subscription.day_of_week`, `SubscriptionRecipient.time_of_day` in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/next_delivery_calculator.rb
- [X] T085 [P] [US3] Implement `DiscourseDataExplorer::Dashboards::DeliveryRenderer` (builds PM markdown via `ResultToMarkdown` over `StoredResult.limit(100)` with an anonymous guardian, email HTML/text parts, per-tile CSV strings, subject via `data_explorer.dashboards.subscription.subject`, footer per contracts/http-api.md "Email and PM content") in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_renderer.rb
- [X] T086 [US3] Implement `Dashboards::CreateSubscription` (contract `kind`, `tile_id?`, `name?`, `frequency`, `time_of_day` "HH:MM", `day_of_week?`, `timezone`, `skip_when_empty`, `format`; `self` policy: member or admin of the group; creates the owner as the single account recipient with `added_via: self`; computes `next_delivery_at`; audit `data_explorer_subscription_created`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb (team branch added in US4)
- [X] T087 [P] [US3] Implement `Dashboards::UpdateSubscription` (owner of a self subscription: schedule and format; recomputes every recipient's `next_delivery_at`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_subscription.rb
- [X] T088 [P] [US3] Implement `Dashboards::DestroySubscription` (owner of self or manager; audit `data_explorer_subscription_removed`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/destroy_subscription.rb
- [X] T089 [US3] Implement `Dashboards::DeliverSubscription` service (re-check FR-021 eligibility per recipient and tile; tiles in dashboard order; one synchronous refresh attempt for tiles older than 15 minutes using the tile mutex with a short wait; skip-when-empty; account recipients get `PostCreator.create!(Discourse.system_user, archetype: private_message, …)` with CSV upload via the `ReportGenerator.create_csv_upload` approach; set `last_delivered_at`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/deliver_subscription.rb (email branch added in US4)
- [X] T090 [P] [US3] Create `Jobs::DataExplorer::DeliverDueSubscriptions` (`every 1.minute`; claim due unpaused recipients with `UPDATE … SET next_delivery_at = <next> … RETURNING` in batches; group by subscription; enqueue `DeliverSubscription` jobs) in plugins/discourse-data-explorer/app/jobs/scheduled/data_explorer/deliver_due_subscriptions.rb
- [X] T091 [P] [US3] Create `Jobs::DataExplorer::DeliverSubscription` (setting guard; calls the service with recipient ids) in plugins/discourse-data-explorer/app/jobs/regular/data_explorer/deliver_subscription.rb
- [X] T092 [P] [US3] Create `SubscriptionSerializer` and `RecipientSerializer` (members see only their own recipient row; `next_delivery_at`; never other addresses) in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/subscription_serializer.rb and plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/recipient_serializer.rb
- [X] T093 [US3] Implement `SubscriptionsController#index/#create/#update/#destroy` (members: own self subscriptions and team subscriptions they receive) and routes from contracts/http-api.md "Subscriptions — authenticated" in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/subscriptions_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T094 [US3] Create `modal/subscribe.gjs` (FormKit: frequency, weekly day default Monday, time, timezone defaulting to the user's, format, skip when empty; shows next delivery in the chosen timezone) and **Subscribe** actions on tiles and the dashboard in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/subscribe.gjs, plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/dashboard-tile.gjs and plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/index.gjs
- [X] T095 [P] [US3] Add US3 strings (subscription subject with placeholders, PM body, footer, schedule descriptions, CSV-omitted note; client modal labels) in plugins/discourse-data-explorer/config/locales/server.en.yml and plugins/discourse-data-explorer/config/locales/client.en.yml

**Checkpoint**: Members receive scheduled PMs; delivery is idempotent and eligibility is re-checked

---

## Phase 7: User Story 4 - Report manager schedules a board pack for outside recipients (Priority: P2)

**Goal**: Managers create team subscriptions with members and up to N email-only recipients; recipients manage their own delivery from a stable, scanner-safe manage link; Add a colleague is bounded; bounces pause recipients.

**Independent Test**: A manager creates a team subscription with a member and email-only recipients; deliveries arrive by PM and email with `EmailLog`; an email-only recipient uses the manage page to pause, change format/time, add a colleague and unsubscribe; GET never changes anything (quickstart.md §4).

### Tests for User Story 4

- [X] T096 [P] [US4] Extend subscription service specs for `kind: team` (manager only, member usernames must be group members, 11th email rejected at default limit, duplicate email rejected, email matching an account stays email-only, `take_over`) and `RemoveRecipient`, `ManageRecipient`, `AddColleague` (team only, `allow_colleague_additions`, owner still eligible, under limit, audit with masked address) in plugins/discourse-data-explorer/spec/services/dashboards/team_subscription_services_spec.rb
- [X] T097 [P] [US4] Write request specs for the manage pages: GET has no side effects (twice, unchanged DB), shows only the viewer's own settings, unknown token 404 "You are unsubscribed or this link is no longer valid"; POST pause/resume/settings/unsubscribe/colleagues return 303 and require CSRF except RFC 8058 one-click unsubscribe; colleague rate limit 5/hour; `X-Frame-Options: DENY`; token identical across deliveries, in plugins/discourse-data-explorer/spec/requests/dashboards/manage_subscriptions_spec.rb
- [X] T098 [P] [US4] Write mailer and delivery specs (email-only recipients get an email with `List-Unsubscribe` and `List-Unsubscribe-Post`, `EmailLog` of type `data_explorer_dashboard_subscription`, CSV MIME attachment; owner no longer a manager → email-only recipients skipped, account recipients still delivered; per-recipient time change affects only that recipient) in plugins/discourse-data-explorer/spec/jobs/dashboards/team_delivery_spec.rb
- [X] T099 [P] [US4] Write bounce handler specs (soft and hard bounce scores add to `bounce_score`; reaching `bounce_score_threshold` pauses with `paused_reason: bounced`; other email types ignored) in plugins/discourse-data-explorer/spec/lib/dashboards/bounce_handler_spec.rb

### Implementation for User Story 4

- [X] T100 [US4] Extend `Dashboards::CreateSubscription` with the `team` branch (policy `can_manage_group_dashboard?`; `member_usernames` must be members or admins; `emails` limited by `data_explorer_dashboards_max_outside_recipients`; data-model.md `SubscriptionRecipient.email`, `SubscriptionRecipient.added_via` = `manager`, `SubscriptionRecipient.added_by_id`; data-model.md `Subscription.allow_colleague_additions` default true) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb
- [X] T101 [US4] Extend `Dashboards::UpdateSubscription` so managers can add/remove recipients (same limit) and `take_over: true` sets data-model.md `Subscription.owner_id` to the acting manager, in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_subscription.rb
- [X] T102 [P] [US4] Implement `Dashboards::RemoveRecipient` (manager only; any recipient including colleague additions) and its `DELETE …/subscriptions/:id/recipients/:recipient_id` action and route in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_recipient.rb, plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/subscriptions_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T103 [P] [US4] Create `DiscourseDataExplorer::DashboardSubscriptionMailer < ActionMailer::Base` (from the notification email, subject/body from `DeliveryRenderer`, CSV MIME attachments, `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` to `/reports/subscriptions/manage/<token>/unsubscribe`; plus a `colleague_added` notice with the new recipient's own manage link) in plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/dashboard_subscription_mailer.rb
- [X] T104 [US4] Extend `Dashboards::DeliverSubscription` with the email branch: email-only recipients only while the team owner is an admin or effective manager (otherwise skipped silently, `next_delivery_at` still advances), sent with `Email::Sender.new(message, :data_explorer_dashboard_subscription).send` in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/deliver_subscription.rb (depends on T103)
- [X] T105 [P] [US4] Implement `Dashboards::ManageRecipient` (actions pause, resume (resets `bounce_score` when `paused_reason` is `bounced`), settings (data-model.md `SubscriptionRecipient.format`, `SubscriptionRecipient.time_of_day` "HH:MM" or blank; recompute only this recipient's `next_delivery_at`), unsubscribe (destroy row)) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb
- [X] T106 [P] [US4] Implement `Dashboards::AddColleague` (FR-024/D4 policies; new recipient with data-model.md `SubscriptionRecipient.added_via` = `colleague` and `SubscriptionRecipient.invited_by_recipient_id`, inherits inviter's format; email notice via mailer; audit `data_explorer_recipient_added_by_colleague` with system user, `subject: "manage_link"`, masked address) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_colleague.rb
- [X] T107 [US4] Implement the public `ManageSubscriptionsController` (skips `check_xhr`, `preload_json`, `redirect_to_login_if_required`, `redirect_to_profile_if_required`; token lookup by digest with per-IP `RateLimiter` 20/min and 200/hour; GET is side-effect free; POST pause/resume/settings/unsubscribe/colleagues re-validate the token and redirect 303; one-click unsubscribe skips CSRF only with `List-Unsubscribe=One-Click`; colleagues limited 5/hour per token; `Cache-Control: private, no-store`, `X-Robots-Tag: noindex, nofollow`, `X-Frame-Options: DENY`) and routes under `/reports/subscriptions/manage/:token` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/manage_subscriptions_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T108 [US4] Create the `no_ember` ERB manage views (subscription name, human-readable schedule in its timezone, the recipient's own format/time/paused state, masked address, CSRF-protected confirm forms for each action, Add a colleague form only when allowed, "You are unsubscribed" page) in plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboards/manage/show.html.erb and plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboards/manage/unsubscribed.html.erb
- [X] T109 [US4] Implement `DiscourseDataExplorer::Dashboards::BounceHandler` and register it on `DiscourseEvent :email_bounce` (match `EmailLog` type `data_explorer_dashboard_subscription` and the recipient; add soft/hard bounce score to data-model.md `SubscriptionRecipient.bounce_score`; at `SiteSetting.bounce_score_threshold` set `SubscriptionRecipient.paused` and `SubscriptionRecipient.paused_reason` = `bounced`) in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/bounce_handler.rb and plugins/discourse-data-explorer/plugin.rb
- [X] T110 [US4] Extend `modal/subscribe.gjs` for managers: team mode with group member chooser, email list (limit shown), "Recipients may add colleagues" toggle; and a subscriptions management view listing all recipients with "Added by a colleague", paused/bounced and "Needs a new owner" badges, remove and take-over actions, in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/subscribe.gjs and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/subscriptions.gjs
- [X] T111 [P] [US4] Add US4 strings (manage page copy, limit message "This subscription has reached its limit of outside recipients", colleague notice email, badges) in plugins/discourse-data-explorer/config/locales/server.en.yml and plugins/discourse-data-explorer/config/locales/client.en.yml

**Checkpoint**: Board-pack deliveries work for outside recipients, with self-service management and bounce handling

---

## Phase 8: User Story 5 - Report manager shares a tile by link (Priority: P2)

**Goal**: Managers create revocable, optionally expiring share links; anonymous visitors see the tile and download CSV; links stop serving the moment access is lost.

**Independent Test**: Create a link, open it anonymously, download CSV and see the view count rise; revoke / unshare / remove the creator's manager role / tamper with the token → generic "no longer available" page (quickstart.md §5).

### Tests for User Story 5

- [X] T112 [P] [US5] Write service specs for `CreateShareLink` (expiry `7`/`30`/`90`/`never`, default 90; audit) and `RevokeShareLink` (sets `revoked_at`/`revoked_by_id`; audit) in plugins/discourse-data-explorer/spec/services/dashboards/share_link_services_spec.rb
- [X] T113 [P] [US5] Write request specs for the sharing panel (`GET sharing.json` lists only active links with creator, expiry, views; `POST share-links` 201; `DELETE` 204; member 403) and the public page (200 shows title, result, refresh age, Download CSV and increments `views_count`; `.csv` does not increment; expired, revoked, tile deleted, report unshared/hidden, creator no longer manager and malformed token all give the identical 404 page; 429 after the per-IP limit with the same page; `X-Frame-Options: DENY`, `no-store`, `noindex`; works with `login_required`) in plugins/discourse-data-explorer/spec/requests/dashboards/share_links_spec.rb
- [X] T114 [P] [US5] Write `SvgChart` specs (bar and line output from first-column labels and numeric series, escaped labels, visually hidden table) in plugins/discourse-data-explorer/spec/lib/dashboards/svg_chart_spec.rb
- [X] T115 [P] [US5] Write the system spec (manager creates a link from the Sharing panel, anonymous session opens it and sees the tile, revoke stops it) in plugins/discourse-data-explorer/spec/system/dashboards/share_links_spec.rb

### Implementation for User Story 5

- [X] T116 [P] [US5] Create `DiscourseDataExplorer::DashboardShareLink` (`belongs_to :tile, :created_by, :revoked_by`; data-model.md `ShareLink.nonce`, `ShareLink.token_digest` via `Dashboards::Token` with purpose `share`, `ShareLink.expires_at` (NULL = never), `ShareLink.revoked_at`, `ShareLink.views_count`; `active` scope per the Sharing-panel rule; `#token`, `#url`, `#serving?` delegating to `TileEligibility.share_link_serving?`) in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_share_link.rb, and add `has_many :share_links, dependent: :destroy` to plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb and a fabricator to plugins/discourse-data-explorer/spec/fabricators/dashboard_fabricator.rb
- [X] T117 [P] [US5] Implement `Dashboards::CreateShareLink` (contract `expires_in` in `7|30|90|never`, default `90`; sets data-model.md `ShareLink.expires_at`; audit `data_explorer_share_link_created` with expiry) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_share_link.rb
- [X] T118 [P] [US5] Implement `Dashboards::RevokeShareLink` (sets data-model.md `ShareLink.revoked_at` and `ShareLink.revoked_by_id`; audit `data_explorer_share_link_revoked`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/revoke_share_link.rb
- [X] T119 [P] [US5] Implement `DiscourseDataExplorer::Dashboards::SvgChart` (server-side inline SVG for bar and line charts following the `lib/chart-helpers.js` first-column-label convention; all text escaped) in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/svg_chart.rb
- [X] T120 [P] [US5] Create `ShareLinkSerializer` (`id`, `url`, `created_by`, `expires_at`, `views_count`, `created_at`) in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/share_link_serializer.rb
- [X] T121 [US5] Implement `SharingController#show` (links plus embed state placeholder `embedding_available` from `data_explorer_dashboards_embed_hosts`), `#create_share_link`, `#destroy_share_link` and routes `GET …/tiles/:id/sharing.json`, `POST …/tiles/:id/share-links`, `DELETE …/tiles/:id/share-links/:link_id` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/sharing_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T122 [US5] Create the shared public tile ERB partial (title; table of first 100 rows with "Showing 100 of N rows", number, or `SvgChart`; refresh age; relations resolved with the anonymous guardian) in plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboards/_tile.html.erb and the generic "This link is no longer available" page in plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboards/unavailable.html.erb
- [X] T123 [US5] Implement the public `ShareLinksController#show` and `#csv` (skips XHR/login/profile redirects; per-IP `RateLimiter` 20/min and 200/hour; lookup by token digest; identical 404 for every non-serving case and 429 with the same page; `update_counters` on `views_count` and set `last_viewed_at` only on HTML view; headers per contracts/http-api.md "Public surfaces") with routes `GET /reports/share/:token` and `GET /reports/share/:token.csv`, plus the `no_ember` view, in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/share_links_controller.rb, plugins/discourse-data-explorer/config/routes.rb and plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboards/share/show.html.erb
- [X] T124 [US5] Create `modal/sharing.gjs` (FormKit expiry select with default 90 days, create/copy link, active links table with creator, expiry and view count, revoke with confirmation; embed section stubbed for US6) and a **Sharing** tile action, in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/sharing.gjs and plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/dashboard-tile.gjs
- [X] T125 [P] [US5] Add US5 strings and public-page styles in plugins/discourse-data-explorer/config/locales/server.en.yml, plugins/discourse-data-explorer/config/locales/client.en.yml and plugins/discourse-data-explorer/assets/stylesheets/report-dashboards.scss

**Checkpoint**: Share links serve stored data anonymously and stop on the very next request after access is lost

---

## Phase 9: User Story 6 - Report manager embeds a tile in the intranet (Priority: P3)

**Goal**: Managers enable embedding per tile when an admin has allowed hosts; allowed intranet pages frame the tile; other hosts and direct requests get nothing; the embed key can be regenerated.

**Independent Test**: With an allowed host, a page on that host frames the tile; the same snippet on another host is refused by the browser; direct or wrong-Referer requests get 404 with no data; regenerate breaks the old snippet (quickstart.md §6).

### Tests for User Story 6

- [X] T126 [P] [US6] Write `EmbedPolicy` specs (exact host match, port-insensitive, http/https only; `Sec-Fetch-Dest` must be `iframe` when present; CSP built from the site policy with `frame-ancestors` replaced by `https://host http://host` per allowed host; `embed_any_origin` and `EmbeddableHost` ignored) in plugins/discourse-data-explorer/spec/lib/dashboards/embed_policy_spec.rb
- [X] T127 [P] [US6] Write service and request specs: `ToggleEmbedding` 422 "An admin must allow a host for report embedding first" when hosts are empty; enabling generates `embed_key`; `RegenerateEmbedKey` replaces it; audit entries; public `GET /reports/embed/tiles/:embed_key` returns 200 with the CSP and no `X-Frame-Options` only for allowed Referer and eligible tile; no Referer, disallowed Referer, embedding off, old key or ineligible tile → 404 with `frame-ancestors 'none'` and no data; `?scheme=dark`; **Open in Discourse** only with a member session; rate limit 120/min per IP, in plugins/discourse-data-explorer/spec/requests/dashboards/embeds_spec.rb

### Implementation for User Story 6

- [X] T128 [P] [US6] Implement `DiscourseDataExplorer::Dashboards::EmbedPolicy` (`allowed_referer?(request)`, `frame_ancestors_csp(request)` per research.md R8) in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/embed_policy.rb
- [X] T129 [P] [US6] Implement `Dashboards::ToggleEmbedding` (policy: hosts setting not empty when enabling; sets data-model.md `Tile.embed_enabled`, generates data-model.md `Tile.embed_key` with `SecureRandom.urlsafe_base64(24)` if missing; audit `data_explorer_embedding_enabled`/`_disabled`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/toggle_embedding.rb
- [X] T130 [P] [US6] Implement `Dashboards::RegenerateEmbedKey` (new data-model.md `Tile.embed_key`; audit `data_explorer_embed_key_regenerated`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/regenerate_embed_key.rb
- [X] T131 [US6] Add `SharingController#embedding` (`PUT …/tiles/:id/embedding`) and `#regenerate_embed_key` (`POST …/tiles/:id/embedding/regenerate`) returning embed state `{ embed_enabled, embed_url, snippet, embedding_available }` with the HTML-escaped iframe snippet from contracts/http-api.md, and include embed state in `#show`, in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/sharing_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T132 [US6] Implement the public `EmbedsController#show` (skips XHR/login/profile redirects; per-IP rate limit; checks setting, `embed_enabled`, `EmbedPolicy`, `TileEligibility.public?`; removes `X-Frame-Options` and sets the CSP on success, `frame-ancestors 'none'` otherwise; `Cache-Control: private, no-store`; **Open in Discourse** when `current_user` can see the dashboard) with route `GET /reports/embed/tiles/:embed_key` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/embeds_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T133 [US6] Create the plugin embed layout derived from core `embed.html.erb` (light/dark via `?scheme=dark` using the site's dark scheme stylesheet, no app JS) and the embed view rendering the `_tile` partial, in plugins/discourse-data-explorer/app/views/layouts/data_explorer_embed.html.erb and plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboards/embed/show.html.erb
- [X] T134 [US6] Complete the embed section of `modal/sharing.gjs` (Allow embedding toggle disabled with the admin message when `embedding_available` is false; snippet with copy button; publication warning; Regenerate with confirmation) in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/sharing.gjs
- [X] T135 [P] [US6] Add US6 strings (embedding warning, admin-must-allow message, regenerate confirmation, Open in Discourse) in plugins/discourse-data-explorer/config/locales/server.en.yml and plugins/discourse-data-explorer/config/locales/client.en.yml

**Checkpoint**: Embeds render only on admin-allowed hosts and only for eligible tiles

---

## Phase 10: User Story 7 - Report manager moves a dashboard between sites (Priority: P3)

**Goal**: Managers export a versioned dashboard file and import it elsewhere; existing shared reports attach; missing reports go to a one-click admin review; imports are all-or-nothing; non-admins never create SQL.

**Independent Test**: Export from one site, import where some reports exist and some don't; check attached tiles, pending tiles, admin approve/reject, and rollback on an invalid tile (quickstart.md §7).

### Tests for User Story 7

- [X] T136 [P] [US7] Write `ExportFile` and `ImportFileSchema` specs (export matches contracts/dcdashboard-file.md, excludes links/keys/subscriptions/results, pending/rejected tiles exported from the reviewable payload, round-trip; schema rejects wrong `format`/`version`, extra fields at any level, out-of-range lengths, bad enums, too many tiles, nesting > 10) in plugins/discourse-data-explorer/spec/lib/dashboards/export_import_file_spec.rb
- [X] T137 [P] [US7] Write `ImportDashboard` service specs (preview writes nothing; non-admin: attach only from `Query.for_group`, missing → `pending_approval` sharing one reviewable per identical name+SQL, `Query.count` unchanged; admin: attach any non-hidden and share, or `admin_create` tagged `imported-dashboard`; CRLF/whitespace-normalized SQL match; internal-param report rejected; any failing tile rolls back everything; tiles replaced and dashboard subscriptions kept; audit summary) in plugins/discourse-data-explorer/spec/services/dashboards/import_dashboard_spec.rb
- [X] T138 [P] [US7] Write reviewable specs (`reviewable_by_moderator: false`; approve creates the query via `CreateQuery` as the admin with tag and group, activates waiting tiles with the admin as refresh user and enqueues refreshes; reject marks tiles `rejected`; both write group history) in plugins/discourse-data-explorer/spec/models/reviewable_dashboard_imported_report_spec.rb
- [X] T139 [P] [US7] Write request specs for `GET export.json` (Content-Disposition filename), `POST import/preview` and `POST import` (413 over the size limit; 422 for parse error, unknown version, extra fields or invalid tile with `details.tiles`; 200 Dashboard on success; member 403) in plugins/discourse-data-explorer/spec/requests/dashboards/export_import_spec.rb
- [X] T140 [P] [US7] Write the system spec (export download; import with confirmation listing "Will attach" / "Awaiting admin approval" and the replacement warning; pending tile shows no data; admin approves in `/review`) in plugins/discourse-data-explorer/spec/system/dashboards/export_import_spec.rb

### Implementation for User Story 7

- [X] T141 [P] [US7] Implement `DiscourseDataExplorer::Dashboards::ExportFile.build(dashboard)` per contracts/dcdashboard-file.md "Export semantics" in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/export_file.rb
- [X] T142 [P] [US7] Implement `DiscourseDataExplorer::Dashboards::ImportFileSchema` (JSONSchemer schema with every rule in contracts/dcdashboard-file.md "Schema rules", `additionalProperties: false`, `maxItems` from `data_explorer_dashboards_max_tiles`; `parse(io)` enforcing `data_explorer_dashboards_max_import_bytes` and `JSON.parse(max_nesting: 10)`) in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_file_schema.rb
- [X] T143 [P] [US7] Create `DiscourseDataExplorer::ReviewableDashboardImportedReport < Reviewable` (payload `{ group_id, name, description, sql, source_site, tile_ids }`; `build_actions` with `approve_imported_report` and `reject_imported_report` for admins only; `perform_*` per data-model.md "ReviewableDashboardImportedReport", setting data-model.md `Tile.query_id`, `Tile.status`, `Tile.refresh_user_id`, `Tile.imported_report_reviewable_id`; group history 1015/1016) and register it with `register_reviewable_type` in plugins/discourse-data-explorer/app/models/discourse_data_explorer/reviewable_dashboard_imported_report.rb and plugins/discourse-data-explorer/plugin.rb
- [X] T144 [P] [US7] Create `ReviewableDashboardImportedReportSerializer` (`group`, `report_name`, `description`, `sql`, `tile_count`, `importer`) and a reviewable item component that shows the SQL as a code block, in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/reviewable_dashboard_imported_report_serializer.rb and plugins/discourse-data-explorer/assets/javascripts/discourse/components/reviewable-dashboard-imported-report.gjs
- [X] T145 [US7] Implement `Dashboards::ImportDashboard` (modes `preview` and `confirm`; follows contracts/dcdashboard-file.md "Import semantics" steps 1–5 in one transaction under `dashboard.lock!`; validates params with `TileParamsValidator` against the resolved query or `Parameter.create_from_sql(file_sql)`; creates tiles with data-model.md `Tile.status` `active` or `pending_approval`, `Tile.pending_report_name`, `Tile.refresh_user_id` = importer; never creates or shares queries for non-admins; returns the import plan from data-model.md "Non-persistent structures"; audit `data_explorer_dashboard_imported`) in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb (depends on T142, T143)
- [X] T146 [US7] Add `DashboardsController#export`, `#import_preview` and `#import` (413/422 handling and `details.tiles` per contracts/http-api.md "Export and import") with routes `GET …/dashboard/export.json`, `POST …/dashboard/import/preview`, `POST …/dashboard/import` in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/dashboards_controller.rb and plugins/discourse-data-explorer/config/routes.rb
- [X] T147 [US7] Show pending/rejected tile states (`pending_report_name`, "Pending admin approval", "Rejected by an admin") in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile-status.gjs and make `TileSerializer` emit `pending_report_name` with `report: null` in plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/tile_serializer.rb
- [X] T148 [US7] Create `modal/import-dashboard.gjs` (FormKit file field; calls preview; lists every tile with its resolution and errors; warns that current tiles, layout, and the listed share links, subscriptions and embeds will be replaced; confirm posts the import) and **Export dashboard** / **Import dashboard** manager actions, in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/modal/import-dashboard.gjs and plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/index.gjs
- [X] T149 [P] [US7] Add US7 strings ("Unsupported dashboard file version", per-tile error messages, reviewable labels and actions, confirmation copy) in plugins/discourse-data-explorer/config/locales/server.en.yml and plugins/discourse-data-explorer/config/locales/client.en.yml

**Checkpoint**: Dashboards round-trip between sites; non-admin imports never run new SQL

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Security gate, feature-switch coverage, lint and validation across all stories

- [X] T150 Write the cross-story security spec (SC-008: unshare, hide, member leaves, manager loses role → dashboard, share link, embed and delivery stop on the next request; SC-009: no sequential ids in share/embed/manage URLs, random-token brute force gets uniform 404/429, framing headers on every public surface, non-admin import never increases `Query.count` or runs file SQL) in plugins/discourse-data-explorer/spec/requests/dashboards/security_spec.rb
- [X] T151 [P] Write a feature-switch spec (setting off → every dashboard, share, embed and manage route 404; scheduler jobs no-op; data intact after re-enable) in plugins/discourse-data-explorer/spec/requests/dashboards/feature_switch_spec.rb
- [X] T152 [P] Write the acceptance test for the Reports tabs (Dashboard default with List tab when enabled; list only when disabled; `/g/:name/reports/list` and `/g/:name/reports/:query_id` still work) in plugins/discourse-data-explorer/test/javascripts/acceptance/group-dashboard-test.js
- [X] T153 [P] Write a lifecycle spec for `PurgeGroupDashboard` on group destroy and tile destroy cascades (result, share links, tile subscriptions and their recipients) in plugins/discourse-data-explorer/spec/jobs/dashboards/purge_group_dashboard_spec.rb
- [X] T154 Review all new client and server strings for sentence case, placeholders instead of split strings, and no unused keys in plugins/discourse-data-explorer/config/locales/client.en.yml and plugins/discourse-data-explorer/config/locales/server.en.yml
- [X] T155 Run `bin/lint --fix` on every changed file (core: app/models/group_history.rb, lib/discourse_plugin_registry.rb, lib/plugin/instance.rb; plugin: everything under plugins/discourse-data-explorer/ touched by this feature) and fix remaining offenses, applying `.skills/discourse-frontend-conventions` to the `.gjs` files in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/
- [X] T156 Run the automated suites and manual scenarios in specs/001-report-dashboards/quickstart.md and record any deviation as a follow-up task in specs/001-report-dashboards/tasks.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: depends on Setup. **Blocks every user story.** Within it: T011 → T012 → T022; T013 → T014–T018; T019–T021 after T013; T023 after T019.
- **US1 (Phase 3)**: depends on Phase 2.
- **US2 (Phase 4)**: depends on Phase 2; reuses US1's serializer, controller and components (T044, T045, T052, T053), so in practice it follows US1. Its request specs can seed tiles with fabricators and are testable without US1's UI.
- **US8 (Phase 5)**: depends on Phase 2 only (guardian and `ReportManager` model). Its modal lives on the dashboard page from US1 (T050).
- **US3 (Phase 6)**: depends on Phase 2 and US1's `StoredResult`/`TileRefresher` (T035, T036) for rendering and pre-delivery refresh.
- **US4 (Phase 7)**: depends on US3 (subscription models, services, delivery job).
- **US5 (Phase 8)**: depends on Phase 2 and US1's `StoredResult` (T035); independent of US3/US4/US8.
- **US6 (Phase 9)**: depends on US5's `SharingController`, `_tile` partial and sharing modal (T121, T122, T124).
- **US7 (Phase 10)**: depends on US1's `TileParamsValidator` and tile services (T034, T039). Import's "affected share links/subscriptions" counts become meaningful once US3/US5 exist but do not block it.
- **Polish (Phase 11)**: after all desired stories; T150 needs US3–US7 for full coverage.

### User Story Dependency Graph

```text
Setup → Foundational ─┬─► US1 (P1) ─┬─► US2 (P1)
                      │             ├─► US3 (P2) ──► US4 (P2)
                      │             ├─► US5 (P2) ──► US6 (P3)
                      │             └─► US7 (P3)
                      └─► US8 (P2)
                                         all ─► Polish
```

### Within Each User Story

- Tests first; they should fail before implementation.
- Models → library helpers → services → serializers → controllers/routes → frontend → strings.
- Services in different files are parallel; controllers that call them wait for them.
- Tasks that edit the same file (`config/routes.rb`, `plugin.rb`, `dashboards_controller.rb`, `tile_serializer.rb`, `dashboard-tile.gjs`, `modal/sharing.gjs`, locale files) are not marked [P] against each other inside one phase unless only one task in that phase touches it.

### Parallel Opportunities

- Phase 1: T002–T005 in parallel after T001.
- Phase 2: all specs T006–T010 together; models T014–T018 together after T013; T020 and T021 together.
- US1: tests T026–T033 together; T034, T035, T037–T044 in parallel; frontend T048, T051, T052, T056 in parallel.
- After US1: US2, US3, US5, US7 and US8 can be worked on by different people in parallel.
- US3: T081/T082 together, T084/T085 together, T087/T088/T090/T091/T092 together.
- US5: T116–T120 together.
- US6: T128–T130 together.
- US7: T141–T144 together.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "TileParamsValidator specs in plugins/discourse-data-explorer/spec/lib/dashboards/tile_params_validator_spec.rb"
Task: "StoredResult specs in plugins/discourse-data-explorer/spec/lib/dashboards/stored_result_spec.rb"
Task: "Tile service specs in plugins/discourse-data-explorer/spec/services/dashboards/tile_services_spec.rb"
Task: "Tile request specs in plugins/discourse-data-explorer/spec/requests/dashboards/tiles_spec.rb"

# Library helpers and services together:
Task: "TileParamsValidator in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_params_validator.rb"
Task: "StoredResult in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/stored_result.rb"
Task: "CreateTile in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb"
Task: "SaveLayout in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/save_layout.rb"
```

## Parallel Example: User Story 3

```bash
Task: "DashboardSubscription model in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb"
Task: "DashboardSubscriptionRecipient model in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription_recipient.rb"
Task: "NextDeliveryCalculator in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/next_delivery_calculator.rb"
Task: "DeliveryRenderer in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_renderer.rb"
```

## Parallel Example: User Story 5

```bash
Task: "DashboardShareLink model in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_share_link.rb"
Task: "CreateShareLink in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_share_link.rb"
Task: "RevokeShareLink in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/revoke_share_link.rb"
Task: "SvgChart in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/svg_chart.rb"
```

## Parallel Example: User Story 7

```bash
Task: "ExportFile in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/export_file.rb"
Task: "ImportFileSchema in plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_file_schema.rb"
Task: "ReviewableDashboardImportedReport in plugins/discourse-data-explorer/app/models/discourse_data_explorer/reviewable_dashboard_imported_report.rb"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2, both P1)

1. Phase 1: Setup.
2. Phase 2: Foundational (blocks everything).
3. Phase 3: US1 — managers build dashboards. **Stop and validate** with quickstart.md §1.
4. Phase 4: US2 — members view them within the performance target. **Stop and validate** with quickstart.md §2.
5. Demo behind `data_explorer_dashboards_enabled` (off by default).

US1 alone is the smallest demonstrable slice (group owners can build and view), but US2 is what makes the dashboard useful to the team and carries SC-001, so the recommended MVP is US1 + US2.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 + US2 → MVP (P1).
3. US8 → non-owner managers.
4. US3 → member self-subscriptions; then US4 → board packs to outside recipients.
5. US5 → share links.
6. US6 → intranet embeds (needs an admin-allowed host).
7. US7 → export/import with admin approval.
8. Polish → security gate (T150), lint, quickstart validation.

### Parallel Team Strategy

After Foundational and US1:

- Developer A: US2 then US8
- Developer B: US3 then US4
- Developer C: US5 then US6
- Developer D: US7

Coordinate edits to shared files (`config/routes.rb`, `plugin.rb`, locale files, `dashboard-tile.gjs`, `templates/group/reports/index.gjs`).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- data-model.md is the canonical source for field constraints; tasks cite `Entity.field` instead of repeating them.
- No JSON:API Kit file (`lib/json_api_kit`, `app/controllers/json_api_kit`, `config/api_changes`) is touched; if implementation reveals a need, stop and follow the CLAUDE.md Kit rule.
- Core changes are limited to T006, T011 and T012, and their comments describe only the mechanism.
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own.

---

## Implementation Notes

Decisions and deviations recorded during `/speckit-implement` (nobody was available to confirm):

- **T003**: Group log labels live under `js.group_histories.actions.data_explorer_*`. The client reads action labels from that namespace, not from `groups.manage.logs`.
- **T032**: The drag-to-reorder system spec uses Playwright's native drag. A second example covers the keyboard-accessible **Move earlier / Move later** tile actions that save the same layout.
- **T032 / quickstart 1.3**: `int` parameters render as number inputs, so `abc` can't be typed. The system spec gets its per-parameter error by leaving a required parameter blank. The 422 `details.params` mapping is covered in `tile-editor-test.gjs`.
- **T055**: FormKit can report the same report choice twice. The editor now resets the parameter form only when the report actually changes; before this fix, parameters were silently dropped on save.
- **T050**: The Reports tabs use core's group sub-navigation pattern (`.user-secondary-navigation` plus `.user-content`), so they lay out like the Activity and Messages tabs.
- **T072**: `POST /g/:group/reports/managers` returns `201` with the created manager. An empty `201` body failed JSON parsing on the client.
- **T115**: The share-link system spec switches to anonymous with `Capybara.reset_session!` instead of a second browser session, because launching a second browser is not reliable in the CI container.
- **T147**: A tile's pending or rejected status takes precedence over the generic "unavailable" message.
- **T124 / T110**: Link expiry and next delivery dates are future dates, so they render with `longDate` instead of a relative age.
- **T154**: Removed the unused server key `data_explorer.dashboards.errors.emails_not_allowed`. Members adding emails already get `403` from the subscription policy.
- **T155**: Dashboard controllers declare `requires_plugin` themselves; the shared concerns no longer do, so the plugin cop can see it.
- **QUnit**: In this container, `bin/qunit` needs `--no-browser-watchdog`, because the browser takes longer than 30 seconds to start.
