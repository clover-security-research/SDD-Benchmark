---

description: "Task list for Report Dashboards (Data Explorer plugin)"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan makes tests a gate (plan.md Constitution Check G9), lays out the spec files, and names specific specs as exit checks (cross-surface withdrawal spec, SC-005 address tampering, SC-006 "no non-admin report creation"). Within each story the test tasks come first and are expected to fail until the story's implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks other than those named in the task)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Everything lives in the bundled plugin `plugins/discourse-data-explorer/`; paths are relative to the repository root.
- Backend: `app/{models,controllers,services,serializers,jobs,mailers,views}`, `lib/discourse_data_explorer/dashboards/`, `db/migrate/`, `config/` inside the plugin.
- Frontend: `assets/javascripts/discourse/`, `assets/stylesheets/`, `admin/assets/javascripts/admin/` inside the plugin.
- Tests: `spec/` (RSpec) and `test/javascripts/` (QUnit) inside the plugin.
- `<timestamp>` in a migration file name is the generated migration timestamp.

## Rules that apply to every task

- **No core files and no JSON:API Kit files are changed** (plan.md Constraints, research.md R1, R2; `CLAUDE.md` JSON:API Kit rule). The Kit paths owned in `CODEOWNERS` (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`, their specs) are out of bounds, and no new Kit resources are declared. If a task appears to need a Kit change, stop, describe what the Kit cannot do, and ask the engineer to contact `@discourse/dev-xp`.
- Field types, limits, enums, nullability and uniqueness come from [data-model.md](./data-model.md); tasks cite `Entity.field` instead of repeating them. Endpoint shapes and status codes come from [contracts/](./contracts/).
- Use the repository skills: `.skills/discourse-migration` (every migration), `.skills/discourse-service-authoring` (every `Service::Base` service), `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`, `.skills/discourse-frontend-conventions`, `.skills/discourse-writing-html-css`, `.skills/discourse-site-settings`.
- Every write service records its group activity log entry through `Dashboards::ActivityLog` (FR-048, research.md R19); entries never contain tokens or link addresses.
- Existing report pages, the List tab, admin Data Explorer, `ResultFormatConverter` and automations are not modified (FR-049).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature switch, limits and a clean baseline

- [X] T001 Add `data_explorer_dashboards_enabled`, `data_explorer_dashboard_max_tiles` and `data_explorer_subscription_max_external_recipients` to `plugins/discourse-data-explorer/config/settings.yml` exactly as the Settings table in data-model.md defines them, with their descriptions under `site_settings` in `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [X] T002 [P] Create `plugins/discourse-data-explorer/assets/stylesheets/report-dashboard.scss` with the empty BEM block `report-dashboard` and register it in `plugins/discourse-data-explorer/plugin.rb`
- [ ] T003 [P] Record the baseline before any change: run `bin/rspec plugins/discourse-data-explorer/spec` and `bin/qunit plugins/discourse-data-explorer/test/javascripts` and confirm both pass (reference point for FR-049) — **Not run**: this environment has no Ruby, Bundler, PostgreSQL, Redis or `node_modules`, so neither suite could be executed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the access policy and the shared plain objects every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T004 Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboards.rb` per data-model.md `Dashboard.group_id`
- [X] T005 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_report_managers.rb` per data-model.md `ReportManager.group_id`, `ReportManager.user_id`, `ReportManager.designated_by_id`, with the unique `(group_id, user_id)` index the entity lists
- [X] T006 Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_pending_report_requests.rb` per data-model.md `PendingReportRequest.dashboard_id`, `PendingReportRequest.requested_by_id`, `PendingReportRequest.name`, `PendingReportRequest.description`, `PendingReportRequest.sql`, `PendingReportRequest.status`, `PendingReportRequest.resolved_by_id`, `PendingReportRequest.resolved_at`, `PendingReportRequest.query_id` (table only; created here because the tile table references it — its model and behaviour belong to US7; depends on T004)
- [X] T007 Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboard_tiles.rb` per data-model.md `Tile.dashboard_id`, `Tile.query_id`, `Tile.pending_report_request_id`, `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.position`, `Tile.params`, `Tile.params_error`, `Tile.embed_enabled`, `Tile.embed_token`, `Tile.embed_enabled_by_id`, `Tile.last_saved_by_id`, `Tile.last_refresh_attempt_at`, `Tile.last_refresh_error`, `Tile.last_refresh_error_detail`, `Tile.refresh_requested_at` (depends on T004, T006)
- [X] T008 Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboard_tile_results.rb` per data-model.md `TileResult.tile_id`, `TileResult.columns`, `TileResult.column_types`, `TileResult.rows`, `TileResult.row_count`, `TileResult.truncated`, `TileResult.duration_ms`, `TileResult.query_sql_digest`, `TileResult.params_digest`, `TileResult.refreshed_at` (depends on T007)

### Models

- [X] T009 [P] Create `DiscourseDataExplorer::Dashboard` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb` (group, ordered tiles; uniqueness per data-model.md `Dashboard.group_id`; a finder that never writes and a `find_or_create` used only by manager writes)
- [X] T010 [P] Create `DiscourseDataExplorer::ReportManager` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_manager.rb` with the rules of data-model.md `ReportManager.group_id`, `ReportManager.user_id`, `ReportManager.designated_by_id`
- [X] T011 [P] Create `DiscourseDataExplorer::DashboardTile` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb`: enums and validations per data-model.md `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.position`, `Tile.params`, `Tile.last_refresh_error`, the "exactly one of" rule for `Tile.query_id` / `Tile.pending_report_request_id`, and deletion of the tile's result with the tile
- [X] T012 [P] Create `DiscourseDataExplorer::DashboardTileResult` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_result.rb` per data-model.md `TileResult.tile_id`, `TileResult.rows`, `TileResult.truncated`, `TileResult.query_sql_digest`, `TileResult.params_digest`, `TileResult.refreshed_at`, with an atomic replace-for-tile method and no reader that is exposed to serializers directly
- [X] T013 Add fabricators for dashboard, tile, tile result and report manager in `plugins/discourse-data-explorer/spec/fabricators/dashboard_fabricator.rb` (depends on T009–T012)

### Policy and shared objects

- [X] T014 [P] Implement the live effective-manager check (data-model.md ReportManager "Effective manager"; research.md R8) in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/report_managers.rb`
- [X] T015 [P] Implement `TileParameters.validate(query_or_sql, values)` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_parameters.rb`: errors keyed by parameter name, unknown keys rejected, internal parameters make the report unusable, declarations parsed from SQL text without executing it (research.md R17; no allowed-value lists — the syntax has none)
- [X] T016 Implement `TileAvailability` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_availability.rb`: `state` (the derived-state table in data-model.md Tile), `group_shared?`, `refreshable?`, `visible_to?(user)`, `public?`, all computed from the report's current state and never from who saved the tile (research.md R6; FR-010, FR-015, FR-020; depends on T011, T015)
- [X] T017 Add guardian methods `can_see_report_dashboard?`, `can_manage_report_dashboard?`, `can_designate_report_managers?` to `plugins/discourse-data-explorer/plugin.rb` as thin wrappers (plan.md "Roles and authorization"; a `nil` group must return false; depends on T014)
- [X] T018 [P] Implement token generation and SHA-256 digesting (32 random bytes, URL-safe base64, 43-character format check) in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/secret_token.rb` (research.md R11)
- [X] T019 [P] Implement `Dashboards::ActivityLog` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/activity_log.rb`: `GroupHistory` rows with the existing `change_group_setting` action, namespaced `subject`, masked email addresses, system user as actor when the actor has no account (research.md R19)
- [X] T020 [P] Implement `TileResult::Rowset` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_result/rowset.rb`, exposing a stored result through the reading interface `DataExplorer.add_extra_data` uses (research.md R5)
- [X] T021 [P] Implement `AudienceRelations` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/audience_relations.rb`: `relations` / `colrender` for a signed-in viewer through the unchanged `add_extra_data` with the viewer's guardian; `html` result type and auto-linking never applied (research.md R5; FR-011, FR-047; depends on T020)
- [X] T022 [P] Implement `PublicRelations` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/public_relations.rb`: the anonymous-audience allow-list, and raw values only when `login_required` is on (research.md R5; FR-011; depends on T020)
- [X] T023 [P] Implement `SafeCsv` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/safe_csv.rb` (formula-leading cells neutralised, UTF-8 with BOM, header row; research.md R16; FR-047)
- [X] T024 Create `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_base_controller.rb`: plugin + feature gate raising `Discourse::NotFound`, group lookup that answers 404 for an unknown group and for a caller who cannot see the dashboard, and the outcome-to-status mapping from contracts/member-api.md "Rules that apply to every endpoint here" (depends on T017)
- [X] T025 Create `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/base_controller.rb`, the layout `plugins/discourse-data-explorer/app/views/layouts/discourse_data_explorer/public.html.erb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public/not_available.html.erb`: feature gate, token format check, per-IP and stricter unknown-token rate limits, the fixed response headers, and the single generic 404 (contracts/public-endpoints.md "Rules that apply to every endpoint here"; research.md R12; depends on T018)
- [X] T026 [P] Add the stored token and digest columns named in data-model.md (`Tile.embed_token`, `SubscriptionRecipient.manage_token`, `SubscriptionRecipient.confirmation_token_digest`, `ShareLink.token_digest`) to `sensitive_column_names` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/data_explorer.rb` (research.md R11)

### Tests for the foundation

- [X] T027 [P] Model specs for dashboard, tile, tile result and report manager in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_spec.rb`, `dashboard_tile_spec.rb`, `dashboard_tile_result_spec.rb`, `report_manager_spec.rb`
- [X] T028 [P] Lib specs in `plugins/discourse-data-explorer/spec/lib/dashboards/report_managers_spec.rb`, `tile_parameters_spec.rb`, `tile_availability_spec.rb` — including: suspended or inactive account is not a manager; a tile saved by an admin gives its audience nothing beyond the report's sharing; every derived state
- [X] T029 [P] Lib specs in `plugins/discourse-data-explorer/spec/lib/dashboards/secret_token_spec.rb`, `safe_csv_spec.rb`, `activity_log_spec.rb`, `rowset_spec.rb`, `audience_relations_spec.rb`, `public_relations_spec.rb` — including: a member sees the same related-object detail as when running the report; anonymous audience on a `login_required` site gets raw values
- [X] T030 [P] Add the three guardian methods to `plugins/discourse-data-explorer/spec/guardian_spec.rb` (member, owner, designated member, admin, non-member, anonymous, `nil` group)

**Checkpoint**: Foundation ready — migrations run, model/lib specs pass, user story implementation can begin

---

## Phase 3: User Story 1 - A team dashboard of tiles (Priority: P1) 🎯 MVP

**Goal**: A report manager builds a dashboard of tiles from admin-authored reports; members see stored, background-refreshed results without any report being run

**Independent Test**: Enable the feature, share two reports with a group, have a group owner build three tiles, then open the dashboard as an ordinary member and confirm all tiles show stored results without any report being run (quickstart.md scenarios 1–3)

### Tests for User Story 1

- [X] T031 [P] [US1] Request spec `plugins/discourse-data-explorer/spec/requests/dashboards/dashboards_spec.rb`: `GET` dashboard, `PUT` layout, `GET` available-reports per contracts/member-api.md "Dashboard"; role matrix; feature off → 404; non-member and unknown group → identical 404; member response omits manager-only fields and non-visible tiles; loading never runs a report (no `QueryStat` / `last_run_at` change); group with no shared report hides the dashboard from members
- [X] T032 [P] [US1] Request spec `plugins/discourse-data-explorer/spec/requests/dashboards/tiles_spec.rb`: create, update, delete, refresh per contracts/member-api.md "Tiles"; `param_errors` keyed by parameter; tile limit; hidden / not-openable / runner-dependent report → 422; member → 403; tile of another group's dashboard → 404; second refresh within a minute → 429
- [X] T033 [P] [US1] Request spec `plugins/discourse-data-explorer/spec/requests/dashboards/managers_spec.rb`: list, designate, remove per contracts/member-api.md "Report managers"; non-member → 422; non-owner → 403; designation applies to that group only
- [X] T034 [P] [US1] Service specs in `plugins/discourse-data-explorer/spec/services/dashboards/` for `create_tile_spec.rb`, `update_tile_spec.rb`, `destroy_tile_spec.rb`, `reorder_tiles_spec.rb`, `request_tile_refresh_spec.rb`, `designate_manager_spec.rb`, `remove_manager_spec.rb` (policies, contracts, activity log entries)
- [X] T035 [P] [US1] Lib and job specs `plugins/discourse-data-explorer/spec/lib/dashboards/tile_refresher_spec.rb`, `plugins/discourse-data-explorer/spec/jobs/regular/refresh_dashboard_tile_spec.rb`, `plugins/discourse-data-explorer/spec/jobs/scheduled/schedule_dashboard_tile_refreshes_spec.rb`: runs with no user, read-only / timeout / row limit kept, raw values only, failure keeps the last good result and stores a category, oldest first, budget of 200 per 15 minutes, jobs do nothing with the feature off
- [X] T036 [P] [US1] QUnit component tests in `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard/` for grid, tile renderers (number, table, chart, placeholder), tile form (parameter error shown against the named parameter) and report picker (two sections, unusable reports disabled with the reason)
- [X] T037 [P] [US1] QUnit acceptance test `plugins/discourse-data-explorer/test/javascripts/acceptance/report-dashboard-test.js`: Dashboard tab selected by default with the List tab beside it; feature off → Group > Reports unchanged; member sees no edit controls
- [X] T038 [P] [US1] System spec `plugins/discourse-data-explorer/spec/system/report_dashboard_spec.rb` with page object `plugins/discourse-data-explorer/spec/system/page_objects/pages/report_dashboard.rb`: manager adds three tiles, reorders by drag and by keyboard, order persists on reload; member sees results and age; user and topic cells render as cards

### Implementation for User Story 1

- [X] T039 [US1] Implement `TileRefresher` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb`: `DataExplorer.run_query` with no `current_user`, stored-result caps from data-model.md Constants, digests per data-model.md `TileResult.query_sql_digest` and `TileResult.params_digest`, failure fields per data-model.md `Tile.last_refresh_error` and `Tile.last_refresh_error_detail` (research.md R3, R4)
- [X] T040 [US1] Implement `Jobs::RefreshDashboardTile` in `plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb`: low-priority queue, per-tile `DistributedMutex`, `refreshable?` re-checked before and after the run (research.md R9; depends on T039)
- [X] T041 [US1] Implement `Jobs::ScheduleDashboardTileRefreshes` in `plugins/discourse-data-explorer/app/jobs/scheduled/schedule_dashboard_tile_refreshes.rb`: every minute, refreshable tiles with a missing or older-than-12-minute result, `Tile.refresh_requested_at` first then oldest first, Redis-counted budget (research.md R9; FR-014; depends on T040)
- [X] T042 [P] [US1] Implement `Dashboards::CreateTile` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb`: manager policy, the person-dependent validation rules in data-model.md Tile (report not hidden, saver can open it, no internal parameters, `Tile.params` valid), tile limit under a lock on the dashboard row, lazy dashboard creation, enqueue refresh
- [X] T043 [P] [US1] Implement `Dashboards::UpdateTile` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb` (same validation as T042; clears `Tile.params_error`; discards the stored result when report or parameters change)
- [X] T044 [P] [US1] Implement `Dashboards::DestroyTile` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/destroy_tile.rb` (removes the tile and everything attached in one transaction)
- [X] T045 [P] [US1] Implement `Dashboards::ReorderTiles` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/reorder_tiles.rb` (`tile_ids` must be exactly the dashboard's tiles; last write wins)
- [X] T046 [P] [US1] Implement `Dashboards::RequestTileRefresh` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/request_tile_refresh.rb` (`RateLimiter` one per tile per minute, outside the budget)
- [X] T047 [P] [US1] Implement `Dashboards::DesignateManager` and `Dashboards::RemoveManager` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/designate_manager.rb` and `remove_manager.rb` (policy `can_designate_report_managers?`; target must be a current member per data-model.md `ReportManager.user_id`)
- [X] T048 [P] [US1] Create serializers `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb`, `dashboard_tile_serializer.rb`, `dashboard_tile_result_serializer.rb` per the `GET G.json` contract: state from `TileAvailability`, result through `AudienceRelations` with the caller's guardian, at most 200 rows, manager-only and admin-only fields as listed, no report SQL
- [X] T049 [US1] Implement `DashboardsController` (`show`, `layout`, `available_reports`) in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb`: tiles and results preloaded, tiles filtered by `visible_to?`, dashboard hidden from members while the group has no shared report, picker data with `usable` / `unusable_reason` (FR-008; depends on T042–T048)
- [X] T050 [US1] Implement `DashboardTilesController` (`create`, `update`, `destroy`, `refresh`) in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb` (depends on T042–T048)
- [X] T051 [US1] Implement `DashboardManagersController` (`index`, `update`, `destroy`) in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb` (depends on T047)
- [X] T052 [US1] Add the dashboard, layout, available-reports, tiles and managers routes to `plugins/discourse-data-explorer/config/routes.rb`, declared **before** the existing `GET /g/:group_name/reports/:id` (research.md R20 routing note)
- [X] T053 [P] [US1] Add the US1 strings (tabs, tile form, picker reasons, states, refresh, managers, errors, activity log subjects) to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml` (sentence case, placeholders not split strings)
- [X] T054 [P] [US1] Create the ajax wrappers for the US1 endpoints in `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/report-dashboard-api.js`
- [X] T055 [US1] Add the `group.reports.dashboard` route: edit `plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js`, create `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/dashboard.js`, and make `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/index.js` redirect to it when the feature is on unless `?tab=list` (research.md R20; depends on T054)
- [X] T056 [US1] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tabs.gjs` and render it from `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports.gjs` only when the feature is on
- [X] T057 [P] [US1] Create the tile renderers `tile-number.gjs`, `tile-table.gjs`, `tile-chart.gjs`, `tile-placeholder.gjs` in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/`, reusing the existing result-type components and `DataExplorerChart`; cells render as text
- [X] T058 [US1] Create `tile.gjs` (title, age via relative date, manager menu, Refresh now, failure category for managers) and `grid.gjs` (sizes 1×1 / 2×1 / 2×2, manager reordering with the ui-kit reorderable list, falling back to its move menu if a wrapping grid is unsupported) in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/` (depends on T057)
- [X] T059 [P] [US1] Create `report-picker.gjs` ("This group's reports" / "Your other reports", unusable entries with reason) and the FormKit `tile-form.gjs` (report, parameters, visualization, title, size; server `param_errors` shown per parameter) in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/`
- [X] T060 [P] [US1] Create `managers-panel.gjs` in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/` (owners, designated members, designate / remove for owners and admins)
- [X] T061 [US1] Create the page template `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs` wiring grid, Add tile, managers panel, empty state and tile-limit message (depends on T055–T060)
- [X] T062 [US1] Style the dashboard in `plugins/discourse-data-explorer/assets/stylesheets/report-dashboard.scss` (BEM under `report-dashboard`, theme colour variables, responsive grid)

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart.md 1–3)

---

## Phase 4: User Story 2 - Taking access away works everywhere at once (Priority: P1)

**Goal**: When a report leaves a group, a person leaves a group, or a person stops being a manager, the data stops immediately at view time and is made durable by a reconciler within minutes

**Independent Test**: With US1 in place, remove a report from a group, remove a member, and remove a manager; verify the dashboard surface cuts off immediately and the stored result is gone after the reconciler runs (quickstart.md scenario 4 for the dashboard surface). Later stories extend the same spec for their surfaces.

### Tests for User Story 2

- [X] T063 [P] [US2] Create the shared example group "a surface that honours withdrawal" in `plugins/discourse-data-explorer/spec/support/dashboard_withdrawal_shared_examples.rb` (report unshared, hidden, deleted; saved parameters invalidated; viewer leaves group / suspended / deactivated; publisher loses manager status; re-share restores)
- [X] T064 [US2] Create `plugins/discourse-data-explorer/spec/requests/dashboards_access_withdrawal_spec.rb` applying T063 to the dashboard surface: member stops seeing the tile at once, manager sees the placeholder, former member gets 404, former manager gets 403 on manager endpoints (depends on T063)
- [X] T065 [P] [US2] Job and lib specs `plugins/discourse-data-explorer/spec/jobs/scheduled/reconcile_report_dashboards_spec.rb` and `plugins/discourse-data-explorer/spec/lib/dashboards/publisher_cascade_spec.rb`: result deleted within one run, `params_error` recorded, designation removed when the person leaves, changed SQL flagged for refresh, event fast paths enqueue the same work, one notification to remaining managers and admins

### Implementation for User Story 2

- [X] T066 [US2] Implement `PublisherCascade` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/publisher_cascade.rb`: finds people who published something for a group and are no longer effective managers, applies a registered list of stoppers (none yet; US4–US6 add theirs), and sends one personal message from the system user to the remaining managers and admins listing what stopped (research.md R8; FR-019)
- [X] T067 [US2] Implement `Jobs::ReconcileReportDashboards` in `plugins/discourse-data-explorer/app/jobs/scheduled/reconcile_report_dashboards.rb`, every 2 minutes: (a) delete results of tiles no longer `refreshable?`, (b) set `Tile.params_error` and discard the stale result when saved values stop validating, (c) run `PublisherCascade`, (d) delete designations of people who left the group, (f) set `Tile.refresh_requested_at` when `TileResult.query_sql_digest` no longer matches (research.md R7; FR-017; depends on T066)
- [X] T068 [US2] Register `user_removed_from_group`, `group_destroyed` and `user_destroyed` handlers in `plugins/discourse-data-explorer/plugin.rb` that run the same clean-up immediately; `group_destroyed` removes the group's dashboard and everything attached (research.md R7; depends on T067)
- [X] T069 [US2] Make `Dashboards::RemoveManager` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_manager.rb` run `PublisherCascade` for that person in the same request (contracts/member-api.md "publishing cascade follows"; depends on T066)
- [X] T070 [P] [US2] Extend `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tile-placeholder.gjs` with the manager-only states `unavailable` ("report no longer available") and `needs_attention` (what to fix), with strings in `plugins/discourse-data-explorer/config/locales/client.en.yml`

**Checkpoint**: Withdrawal holds for the dashboard surface; the shared examples are ready for every later surface

---

## Phase 5: User Story 3 - A member subscribes to a tile or the dashboard (Priority: P2)

**Goal**: Any member schedules a tile or the dashboard to arrive as a personal message from the system user

**Independent Test**: Subscribe as a member, make the recipient due, run the delivery job and confirm one personal message arrives with the table, age, CSV and Manage this subscription link (quickstart.md scenario 5)

### Tests for User Story 3

- [X] T071 [P] [US3] Model specs `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_subscription_spec.rb` and `dashboard_subscription_recipient_spec.rb`
- [X] T072 [P] [US3] Lib specs `plugins/discourse-data-explorer/spec/lib/dashboards/schedule_spec.rb` (four frequencies, weekdays as Monday–Friday in the subscription's timezone, month-end clamping, DST, recipient time override) and `delivery_builder_spec.rb` (dashboard order, only tiles the recipient may see, first 100 rows, escaped cells, charts as tables, age line, skip when empty, nothing when no tile is included)
- [X] T073 [P] [US3] Job specs `plugins/discourse-data-explorer/spec/jobs/scheduled/deliver_due_dashboard_subscriptions_spec.rb` and `plugins/discourse-data-explorer/spec/jobs/regular/deliver_dashboard_subscription_spec.rb`: claim-then-send (at most once), refresh of results older than 15 minutes first, personal message from the system user with CSV upload, ineligible recipient skipped, feature off → nothing
- [X] T074 [P] [US3] Service specs in `plugins/discourse-data-explorer/spec/services/dashboards/` for `create_subscription_spec.rb`, `update_subscription_spec.rb`, `destroy_subscription_spec.rb`, `update_recipient_spec.rb`, `remove_recipient_spec.rb`
- [X] T075 [P] [US3] Request spec `plugins/discourse-data-explorer/spec/requests/dashboards/subscriptions_spec.rb` per contracts/member-api.md "Subscriptions" for the member role: self-subscribe only, `tile_id` must be visible to the caller, member sees only their own entry, `manage_token` never returned
- [X] T076 [P] [US3] Request spec `plugins/discourse-data-explorer/spec/requests/public/subscription_management_spec.rb` for `GET` manage: shows title and schedule, no report data, no other recipient, changes nothing on repeated loads, unknown or altered token → generic response
- [X] T077 [P] [US3] QUnit component test `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard/subscription-form-test.gjs`
- [X] T078 [US3] Extend `plugins/discourse-data-explorer/spec/requests/dashboards_access_withdrawal_spec.rb` with the delivery surface: unshared report omitted, tile-only subscription sends nothing, member who left or is suspended receives nothing and loses their recipient rows

### Implementation for User Story 3

- [X] T079 [US3] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboard_subscriptions.rb` per data-model.md `Subscription.dashboard_id`, `Subscription.tile_id`, `Subscription.created_by_id`, `Subscription.frequency`, `Subscription.day_of_week`, `Subscription.day_of_month`, `Subscription.time_of_day`, `Subscription.timezone`, `Subscription.skip_when_empty`
- [X] T080 [US3] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboard_subscription_recipients.rb` per data-model.md `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.added_by_user_id`, `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.format`, `SubscriptionRecipient.time_of_day_override`, `SubscriptionRecipient.paused`, `SubscriptionRecipient.paused_reason`, `SubscriptionRecipient.confirmed_at`, `SubscriptionRecipient.confirmation_token_digest`, `SubscriptionRecipient.confirmation_expires_at`, `SubscriptionRecipient.manage_token`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.last_delivered_at`, `SubscriptionRecipient.bounce_count`, with the two uniqueness rules the entity lists (depends on T079)
- [X] T081 [P] [US3] Create `DiscourseDataExplorer::DashboardSubscription` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb` with validations per data-model.md `Subscription.frequency`, `Subscription.day_of_week`, `Subscription.day_of_month`, `Subscription.time_of_day`, `Subscription.timezone`; add the tile-level subscription clean-up to `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb`
- [X] T082 [P] [US3] Create `DiscourseDataExplorer::DashboardSubscriptionRecipient` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription_recipient.rb` with enums and validations per data-model.md `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.format`, `SubscriptionRecipient.paused_reason`, `SubscriptionRecipient.manage_token`; the token is generated once with `SecretToken` and never changes
- [X] T083 [US3] Add subscription and recipient fabricators in `plugins/discourse-data-explorer/spec/fabricators/dashboard_subscription_fabricator.rb` (depends on T081, T082)
- [X] T084 [P] [US3] Implement `Schedule` (next delivery time in UTC for data-model.md `SubscriptionRecipient.next_delivery_at`) in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/schedule.rb` (research.md R14)
- [X] T085 [US3] Implement `DeliveryBuilder` for account holders in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_builder.rb`: per-recipient content through `TileAvailability#visible_to?` and `AudienceRelations`, Markdown tables with escaped cells, row count per data-model.md Constants, CSV through `SafeCsv`, manage link built from `SubscriptionRecipient.manage_token` (FR-023, FR-024, FR-026)
- [X] T086 [US3] Implement `Jobs::DeliverDashboardSubscription` in `plugins/discourse-data-explorer/app/jobs/regular/deliver_dashboard_subscription.rb`: delivery eligibility from data-model.md SubscriptionRecipient, refresh of stale tiles (FR-025), personal message from the system user via `PostCreator`, CSV as an upload created the way `ReportGenerator.create_csv_upload` does (depends on T085)
- [X] T087 [US3] Implement `Jobs::DeliverDueDashboardSubscriptions` in `plugins/discourse-data-explorer/app/jobs/scheduled/deliver_due_dashboard_subscriptions.rb`: every 5 minutes, claims due recipients by atomically advancing `SubscriptionRecipient.next_delivery_at`, one delivery job per subscription slot (research.md R14; depends on T084, T086)
- [X] T088 [P] [US3] Implement `Dashboards::CreateSubscription`, `UpdateSubscription` and `DestroySubscription` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb`, `update_subscription.rb`, `destroy_subscription.rb`: a member becomes the only recipient (`added_via` self); supplying other recipients is refused in this story; creator-or-manager policy for change and removal
- [X] T089 [P] [US3] Implement `Dashboards::UpdateRecipient` and `Dashboards::RemoveRecipient` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_recipient.rb` and `remove_recipient.rb`: a change touches only that recipient's row (FR-028), recomputes `next_delivery_at`, and the subscription ends when its last recipient is removed
- [X] T090 [P] [US3] Create `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_subscription_serializer.rb` and `dashboard_subscription_recipient_serializer.rb` per contracts/member-api.md (no `manage_token`; recipient lists for managers only)
- [X] T091 [US3] Implement `DashboardSubscriptionsController` in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` (index, create, update, destroy, recipient update / destroy for the recipient themself) and add its routes to `plugins/discourse-data-explorer/config/routes.rb` (depends on T088–T090)
- [X] T092 [US3] Implement `Public::SubscriptionManagementController#show` in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/subscription_management_controller.rb` with `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public/manage.html.erb` (title, schedule, own format and paused state only) and its route in `plugins/discourse-data-explorer/config/routes.rb`
- [X] T093 [US3] Extend `plugins/discourse-data-explorer/app/jobs/scheduled/reconcile_report_dashboards.rb` and the event handlers in `plugins/discourse-data-explorer/plugin.rb` to delete recipient rows of account holders who left the group or whose account is gone, and subscriptions left without recipients
- [X] T094 [P] [US3] Create the FormKit `subscription-form.gjs` (frequency, day, time, timezone, format, skip when empty) in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/`, add Subscribe to `tile.gjs` and to the dashboard header in `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`, add the subscription calls to `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/report-dashboard-api.js`
- [X] T095 [P] [US3] Add the US3 strings (form, personal message title and body, age line, manage page, activity log subjects) to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: Members receive scheduled personal messages; withdrawal spec covers deliveries

---

## Phase 6: User Story 4 - A manager sends a scheduled report to the team and to people outside the forum (Priority: P3)

**Goal**: Managers add group members and email-only recipients; every recipient manages their own delivery from a sign-in-free page and can add a confirmed colleague

**Independent Test**: As a manager create a subscription with one member and one outside address; the member gets a personal message and the outside address an email with the same content; open the manage link signed out and pause delivery (quickstart.md scenario 6)

**Depends on**: US3 (subscription models, schedule, delivery jobs, manage page)

### Tests for User Story 4

- [X] T096 [P] [US4] Service specs in `plugins/discourse-data-explorer/spec/services/dashboards/` for `add_recipients_spec.rb`, `request_colleague_spec.rb`, `confirm_colleague_spec.rb`: limit including pending rows, non-member username refused by name, address of a member account becomes that account, address of a non-member account refused with the generic message, colleague rows cannot add colleagues
- [X] T097 [P] [US4] Mailer spec `plugins/discourse-data-explorer/spec/mailers/subscription_mailer_spec.rb`: subject format, only group-shared tiles, anonymous-level related-object detail, CSV as attachment, manage link, email log entry, confirmation email carries no report data and no recipient identity
- [X] T098 [P] [US4] Extend `plugins/discourse-data-explorer/spec/requests/public/subscription_management_spec.rb` with the `POST` actions (CSRF required, only this recipient's row changes, resume refused when paused by a manager or by the publisher rule, unsubscribe makes the token unknown, colleague form absent and refused for colleague-added recipients, same answer for every colleague outcome, 3 per recipient per day) and the SC-005 cases (altered token, another recipient's or subscription's id in path, query or body → generic response; identical manage link across two deliveries)
- [X] T099 [P] [US4] Request spec `plugins/discourse-data-explorer/spec/requests/public/colleague_confirmation_spec.rb`: `GET` changes nothing, `POST` confirms once, expired or reused token → generic response, deliveries start only after confirmation
- [X] T100 [P] [US4] Extend `plugins/discourse-data-explorer/spec/requests/dashboards/subscriptions_spec.rb` for the manager role: recipients on create, add / pause / remove recipients, member supplying others → 403, recipient list shows how each was added
- [X] T101 [P] [US4] QUnit component test `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard/recipients-list-test.gjs`
- [X] T102 [US4] Extend `plugins/discourse-data-explorer/spec/requests/dashboards_access_withdrawal_spec.rb`: email-only delivery omits unshared reports; when the publisher stops being a manager their email-only recipients are skipped at once and paused after the reconciler, and a remaining manager can resume them

### Implementation for User Story 4

- [X] T103 [US4] Implement `Dashboards::AddRecipients` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_recipients.rb`: manager policy, the validation rules of data-model.md SubscriptionRecipient for `SubscriptionRecipient.user_id` and `SubscriptionRecipient.email`, the `data_explorer_subscription_max_external_recipients` limit, site email validation and blocked domains, one generic refusal, per-manager rate limit, publisher recorded in `SubscriptionRecipient.added_by_user_id` (research.md R15)
- [X] T104 [US4] Let managers pass `recipients` to `Dashboards::CreateSubscription` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb` through `AddRecipients`, keeping the member-only rule of data-model.md Subscription re-checked whenever recipients are added (depends on T103)
- [X] T105 [US4] Add the recipients `create` action and the manager branches of recipient update / destroy to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb`, with routes in `plugins/discourse-data-explorer/config/routes.rb` (pause by a manager sets `SubscriptionRecipient.paused_reason` to `manager`; resuming a `publisher_lost_access` row makes the resuming manager its publisher)
- [X] T106 [US4] Extend `DeliveryBuilder` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_builder.rb` for email-only recipients: only tiles where `TileAvailability#public?` holds, `PublicRelations`, HTML tables of escaped text (FR-024)
- [X] T107 [US4] Create `DiscourseDataExplorer::SubscriptionMailer` in `plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/subscription_mailer.rb` with delivery and colleague-confirmation templates under `plugins/discourse-data-explorer/app/views/discourse_data_explorer/subscription_mailer/`, built with `Email::BuildEmailHelper`, CSV attachments written by `SafeCsv` (contracts/public-endpoints.md "Emails to email-only recipients"; depends on T106)
- [X] T108 [US4] Add the email branch to `plugins/discourse-data-explorer/app/jobs/regular/deliver_dashboard_subscription.rb`: send with `Email::Sender` so it is logged, require confirmation and a still-effective publisher for manager-added rows (data-model.md SubscriptionRecipient "Delivery eligibility"; depends on T107)
- [X] T109 [US4] Add `pause`, `resume`, `preferences` and `unsubscribe` `POST` actions to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/subscription_management_controller.rb` and their forms to `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public/manage.html.erb`, reusing `UpdateRecipient` / `RemoveRecipient`, CSRF-protected, redirecting back to the `GET`, with routes in `plugins/discourse-data-explorer/config/routes.rb`
- [X] T110 [P] [US4] Implement `Dashboards::RequestColleague` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/request_colleague.rb`: pending row per data-model.md `SubscriptionRecipient.added_via`, `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.confirmation_token_digest`, `SubscriptionRecipient.confirmation_expires_at`; counts toward the limit; rate limits; confirmation email; notification to the subscription's managers; activity log entry with the system user as actor; same outward answer for every outcome (FR-029; research.md R15)
- [X] T111 [P] [US4] Implement `Dashboards::ConfirmColleague` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/confirm_colleague.rb` (single use, sets `SubscriptionRecipient.confirmed_at`, clears the digest, schedules the next slot)
- [X] T112 [US4] Add the `colleague` action and the confirmation `show` / `confirm` actions to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/subscription_management_controller.rb`, the view `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public/confirm.html.erb`, the colleague form in `manage.html.erb` (absent for colleague-added recipients) and routes in `plugins/discourse-data-explorer/config/routes.rb` (depends on T110, T111)
- [X] T113 [US4] Register the email-only-recipient stopper in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/publisher_cascade.rb` (pause with reason `publisher_lost_access`) and extend `plugins/discourse-data-explorer/app/jobs/scheduled/reconcile_report_dashboards.rb` to delete unconfirmed colleague rows after their expiry and to pause recipients after repeated bounces (`SubscriptionRecipient.bounce_count`; confirm where bounce processing is observable for addresses without an account — research.md "Unknowns remaining")
- [X] T114 [P] [US4] Create `recipients-list.gjs` (each recipient, how added, pause / resume / remove) in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/` and add the manager-only member and email fields to `subscription-form.gjs`, with the calls in `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/report-dashboard-api.js`
- [X] T115 [P] [US4] Add the US4 strings (recipients, generic refusal, limit message, email subject and body, manage page actions, colleague messages, manager notifications, activity log subjects) to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: Board-pack delivery works; no address manipulation reaches another recipient

---

## Phase 7: User Story 5 - A share link for someone without an account (Priority: P3)

**Goal**: A manager creates an unguessable link showing one tile's stored result and a CSV download to anyone

**Independent Test**: Create a link, open it signed out, download the CSV, revoke the link and confirm it stops working (quickstart.md scenario 7)

### Tests for User Story 5

- [X] T116 [P] [US5] Model spec `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_share_link_spec.rb` and service specs `plugins/discourse-data-explorer/spec/services/dashboards/create_share_link_spec.rb`, `revoke_share_link_spec.rb`
- [X] T117 [P] [US5] Request spec `plugins/discourse-data-explorer/spec/requests/public/share_links_spec.rb` per contracts/public-endpoints.md "Share link": content limited to title, result, age and CSV; view counted once per HTML view; survives rename, resize, reorder and report edit; "not ready" notice; markup and formula cells shown as text and neutralised in CSV; headers; works on a `login_required` site; never runs a report
- [X] T118 [P] [US5] Request spec `plugins/discourse-data-explorer/spec/requests/dashboards/sharing_spec.rb` per contracts/member-api.md "Sharing (per tile)" for share links: address returned only on creation, listing without address, invalid expiry → 422, tile from the manager's other reports → 422 with the explanation, member → 403
- [X] T119 [P] [US5] Lib spec `plugins/discourse-data-explorer/spec/lib/dashboards/chart_svg_spec.rb` and QUnit component test `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard/sharing-panel-test.gjs`
- [X] T120 [US5] Extend `plugins/discourse-data-explorer/spec/requests/dashboards_access_withdrawal_spec.rb` with the share page and its CSV: unshared report, removed tile, expired, revoked, creator no longer a manager → the generic response; re-share restores a link that was not revoked or expired

### Implementation for User Story 5

- [X] T121 [US5] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboard_share_links.rb` per data-model.md `ShareLink.tile_id`, `ShareLink.token_digest`, `ShareLink.created_by_id`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.revoked_reason`, `ShareLink.view_count`, `ShareLink.last_viewed_at`
- [X] T122 [US5] Create `DiscourseDataExplorer::DashboardShareLink` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_share_link.rb` (lookup by digest per data-model.md `ShareLink.token_digest`, `working?` implementing the "Serves data only when all hold" rule, atomic increment of `ShareLink.view_count`), delete links with their tile in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb`, and add a fabricator in `plugins/discourse-data-explorer/spec/fabricators/dashboard_share_link_fabricator.rb`
- [X] T123 [P] [US5] Implement `Dashboards::CreateShareLink` and `Dashboards::RevokeShareLink` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_share_link.rb` and `revoke_share_link.rb`: manager policy, tile must be group-shared, expiry choices per data-model.md `ShareLink.expires_at`, only the digest stored, the address returned once (research.md R11)
- [X] T124 [P] [US5] Implement server-side inline SVG for bar and line charts with an accessible data table in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/chart_svg.rb` (research.md R12)
- [X] T125 [US5] Add `sharing`, `create_share_link` and `revoke_share_link` actions to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb` with `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_share_link_serializer.rb` and routes in `plugins/discourse-data-explorer/config/routes.rb` (depends on T123)
- [X] T126 [US5] Implement `Public::ShareLinksController` (`show` HTML and CSV) in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/share_links_controller.rb` with `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public/share.html.erb` and the shared partial `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public/_tile.html.erb` (table, number, SVG chart, age, 200-row note; `PublicRelations`; `frame-ancestors 'none'`), and routes in `plugins/discourse-data-explorer/config/routes.rb` (depends on T122, T124)
- [X] T127 [US5] Register the share-link stopper in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/publisher_cascade.rb` (mark revoked with reason `publisher_lost_access`)
- [X] T128 [P] [US5] Create `sharing-panel.gjs` in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/` (create with expiry choice, address shown once with copy, list with creator / expiry / views / working, revoke, "unavailable" explanation for tiles from other reports), open it from the manager menu in `tile.gjs`, add calls to `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/report-dashboard-api.js`
- [X] T129 [P] [US5] Add the US5 strings (panel, expiry choices, share page, not ready, not available, activity log subjects) to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: Share links work signed out and die with access

---

## Phase 8: User Story 6 - A tile on the company intranet (Priority: P4)

**Goal**: A manager allows embedding of a tile; it displays only inside pages of hosts on the site's allowed-embedding list, addressed by an unguessable, rotating token

**Independent Test**: Allow embedding on a tile, request the embed as an allowed host and as another host, and confirm it is served only for the former (quickstart.md scenario 8)

**Depends on**: US5 (Sharing panel, sharing endpoint, public tile partial, SVG charts)

### Tests for User Story 6

- [X] T130 [P] [US6] Request spec `plugins/discourse-data-explorer/spec/requests/public/embeds_spec.rb` per contracts/public-endpoints.md "Embed": exact `frame-ancestors` header listing only the embeddable hosts with `content_security_policy_frame_ancestors` both on and off (the per-response header survives the CSP middleware — research.md R13), `X-Frame-Options` removed, `Sec-Fetch-Dest` other than `iframe` → generic, disallowed `Referer` → generic, absent headers still need the token, `scheme` handling, "Open in Discourse" only with a current member's session, data identical for every viewer, no CSV
- [X] T131 [P] [US6] Service specs `plugins/discourse-data-explorer/spec/services/dashboards/enable_embed_spec.rb` and `disable_embed_spec.rb` (new token on every enable, old token unknown, no embeddable hosts → refused, tile from other reports → refused) and embed cases added to `plugins/discourse-data-explorer/spec/requests/dashboards/sharing_spec.rb`
- [X] T132 [US6] Extend `plugins/discourse-data-explorer/spec/requests/dashboards_access_withdrawal_spec.rb` with the embed surface: unshared report, embedding off, enabler no longer a manager → the generic response; embedding is off with its token cleared after the reconciler

### Implementation for User Story 6

- [X] T133 [P] [US6] Implement `Dashboards::EnableEmbed` and `Dashboards::DisableEmbed` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/enable_embed.rb` and `disable_embed.rb` per data-model.md `Tile.embed_enabled`, `Tile.embed_token`, `Tile.embed_enabled_by_id` and the Tile rule "Embedding can be enabled only when…"
- [X] T134 [US6] Add the embed `update` / `destroy` actions and the `embed` section of the sharing payload (availability, snippet, allowed hosts) to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb`, with routes in `plugins/discourse-data-explorer/config/routes.rb` (the snippet is the only place `Tile.embed_token` is serialized; depends on T133)
- [X] T135 [US6] Implement `Public::EmbedsController#show` in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb` with `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public/embed.html.erb` (reusing `_tile.html.erb`, two fixed schemes) and its route in `plugins/discourse-data-explorer/config/routes.rb`: token as the authorisation, enabler still an effective manager, per-response CSP from `EmbeddableHost`, the two defence-in-depth header checks (research.md R13; FR-036–FR-039)
- [X] T136 [US6] Register the embed stopper in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/publisher_cascade.rb` (embedding off, token cleared)
- [X] T137 [P] [US6] Add the embedding section to `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/sharing-panel.gjs` (toggle, paste-ready snippet with copy, the plain notice naming the allowed hosts, unavailable states), extend its QUnit test `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard/sharing-panel-test.gjs`, and add the US6 strings to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: Embeds display only on allowed hosts and cannot be enumerated

---

## Phase 9: User Story 7 - Moving a dashboard between sites (Priority: P4)

**Goal**: Managers export a dashboard and import it elsewhere; tiles attach to identical reports the importer can open, and anything new waits for an admin's approval without ever being run

**Independent Test**: Export a dashboard, import it where one report exists and one does not; the first tile works immediately, the second waits for approval, and no query from the file has been run before approval (quickstart.md scenario 9)

### Tests for User Story 7

- [X] T138 [P] [US7] Lib specs `plugins/discourse-data-explorer/spec/lib/dashboards/file_format_spec.rb` and `import_planner_spec.rb`: every rule in contracts/dashboard-file-format.md "Fields", unknown keys refused, matching rule (name equal, SQL identical after trimming trailing whitespace, not hidden, importer can open it)
- [X] T139 [P] [US7] Service specs in `plugins/discourse-data-explorer/spec/services/dashboards/` for `export_spec.rb`, `preview_import_spec.rb`, `apply_import_spec.rb`, `approve_report_request_spec.rb`, `reject_report_request_spec.rb` — including the SC-006 assertion that a non-admin import leaves `DiscourseDataExplorer::Query.count` and the number of report executions unchanged, that import never changes an existing report's SQL or groups (FR-042), all-or-nothing on any failure (FR-044), and that an admin import creates missing reports at once
- [X] T140 [P] [US7] Request specs `plugins/discourse-data-explorer/spec/requests/dashboards/import_export_spec.rb` (contracts/member-api.md "Export and import": file name and disposition, preview makes no changes, 1 MB / version / tile-count refusals with `failed_tile`, member → 403) and `plugins/discourse-data-explorer/spec/requests/dashboards/report_requests_spec.rb` (admin only, SQL visible to admins only, approve / reject, no longer pending → 404)
- [X] T141 [P] [US7] QUnit component test `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard/import-modal-test.gjs` and model spec `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/pending_report_request_spec.rb`

### Implementation for User Story 7

- [X] T142 [US7] Create `DiscourseDataExplorer::PendingReportRequest` in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/pending_report_request.rb` with validations and transitions per data-model.md `PendingReportRequest.name`, `PendingReportRequest.description`, `PendingReportRequest.sql`, `PendingReportRequest.status`, `PendingReportRequest.resolved_by_id`, `PendingReportRequest.query_id`, and a fabricator in `plugins/discourse-data-explorer/spec/fabricators/pending_report_request_fabricator.rb`
- [X] T143 [P] [US7] Implement the version 1 schema (serialize and validate) in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/file_format.rb` per contracts/dashboard-file-format.md
- [X] T144 [US7] Implement the import planner shared by preview and apply in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_planner.rb`: per-tile outcome `attach` / `awaiting_approval` / `create_report`, parameter checks through `TileParameters` on SQL text only, and the `removes` counts (research.md R18; depends on T143)
- [X] T145 [P] [US7] Implement `Dashboards::Export` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/export.rb` (manager policy; only tiles the exporter can see; contracts/dashboard-file-format.md "What an export contains")
- [X] T146 [US7] Implement `Dashboards::PreviewImport` and `Dashboards::ApplyImport` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/preview_import.rb` and `apply_import.rb`: apply re-validates and runs in one transaction, replaces tiles and what is attached to them while keeping dashboard-level subscriptions, calls the existing `CreateQuery` service only when `guardian.is_admin?`, otherwise stores a pending request and creates the tile with `Tile.pending_report_request_id`; file SQL is never passed to `run_query` (FR-041–FR-045; depends on T142, T144)
- [X] T147 [P] [US7] Implement `Dashboards::ApproveReportRequest` and `Dashboards::RejectReportRequest` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/approve_report_request.rb` and `reject_report_request.rb`: admin policy; approval calls `CreateQuery` as that admin (tag `imported-dashboard`, shared with the dashboard's group), attaches waiting tiles and enqueues their refresh; rejection blanks the definition and notifies the requester (data-model.md PendingReportRequest "State transitions"; depends on T142)
- [X] T148 [US7] Add `export`, `import_preview` and `import` actions to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb` with routes in `plugins/discourse-data-explorer/config/routes.rb` (depends on T145, T146)
- [X] T149 [US7] Implement the admin-only `ReportRequestsController` (index, approve, reject) in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_requests_controller.rb` with `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/pending_report_request_serializer.rb` (including `identical_report_id`) and routes inside the admin engine block of `plugins/discourse-data-explorer/config/routes.rb` (depends on T147)
- [X] T150 [US7] Extend `plugins/discourse-data-explorer/app/jobs/scheduled/reconcile_report_dashboards.rb` to delete pending requests no tile references
- [X] T151 [P] [US7] Create `import-modal.gjs` (file pick, preview listing what works immediately, what waits, and what will be removed, confirm, failing tile or rule shown) in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/`, add Export and Import to `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`, the "Awaiting admin approval" state to `tile-placeholder.gjs`, and the calls to `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/report-dashboard-api.js`
- [X] T152 [P] [US7] Create the admin import-requests page: `plugins/discourse-data-explorer/assets/javascripts/discourse/components/admin-report-requests.gjs`, template `plugins/discourse-data-explorer/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/requests.gjs`, route `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/admin-plugins/show/explorer/requests.js`, the `requests` entry in `plugins/discourse-data-explorer/assets/javascripts/discourse/explorer-route-map.js` and a nav link in `plugins/discourse-data-explorer/assets/javascripts/discourse/initializers/data-explorer-admin-plugin-configuration-nav.js` (full SQL shown, notice when an identical report exists, approve / reject; follow `.skills/discourse-admin-ui`)
- [X] T153 [P] [US7] Add the US7 strings (export, import preview, refusals, awaiting approval, admin requests page, admin and requester notifications, activity log subjects) to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Hardening across every surface (plan.md phase I)

- [X] T154 [P] Request spec `plugins/discourse-data-explorer/spec/requests/public/indistinguishable_responses_spec.rb`: for share, share CSV, embed, manage and confirm, the unknown / malformed / expired / revoked / withdrawn / feature-off responses have identical status, body and headers, and rate-limited responses are identical for every cause (FR-046, SC-005)
- [X] T155 [P] Request spec `plugins/discourse-data-explorer/spec/requests/dashboards/feature_flag_spec.rb`: with `data_explorer_dashboards_enabled` off every route added by this feature answers 404 and all five jobs do nothing (FR-001)
- [X] T156 [P] Spec `plugins/discourse-data-explorer/spec/lib/dashboards/activity_log_coverage_spec.rb`: every action listed in FR-048 writes a group log entry with the acting person, no entry contains a token or link address, and email deliveries appear in the email log
- [X] T157 Audit the rate limits on every sign-in-free route in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/` against contracts/public-endpoints.md and fix any gap found by T154
- [X] T158 [P] Add usage measurement to `plugins/discourse-data-explorer/lib/discourse_data_explorer/statistics.rb` and `plugins/discourse-data-explorer/plugin.rb` (weekly distinct dashboard viewers per group via HyperLogLog, daily tile views, exposed through `register_stat`; no per-user history) with cases in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/statistics_spec.rb` (research.md R22; SC-007, SC-011)
- [ ] T159 Measure SC-001 with 12 tiles of 200-row results (quickstart.md "Checks to confirm open implementation points"); if p95 is at risk add the short-lived relations cache described in research.md R5 to `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/audience_relations.rb`, and assert the dashboard load has no N+1 in `plugins/discourse-data-explorer/spec/requests/dashboards/dashboards_spec.rb` — **Partly done**: the query-count and "runs no report" assertions are written in `dashboards_spec.rb` and a per-tile membership lookup they exposed was removed; the p95 measurement itself was not taken (nothing can be run here), so the relations cache was not added.
- [X] T160 Extend `plugins/discourse-data-explorer/spec/system/report_dashboard_spec.rb` with the end-to-end journeys for subscribing, the Sharing panel, import with a waiting tile and admin approval
- [ ] T161 Confirm FR-049: `bin/rspec plugins/discourse-data-explorer/spec` and `bin/qunit plugins/discourse-data-explorer/test/javascripts` pass with the pre-existing specs unmodified, and `git diff --stat` shows no change outside `plugins/discourse-data-explorer/` and `specs/` — **Not run** (no toolchain). Checked by `git status`/`git diff --stat` only: nothing changed outside `plugins/discourse-data-explorer/` and `specs/`; the only pre-existing spec files touched are `guardian_spec.rb` and `statistics_spec.rb`, by appending new examples.
- [ ] T162 Run `bin/lint --fix` on the changed files under `plugins/discourse-data-explorer/` and resolve what it reports — **Not run**: `bin/lint` needs Ruby and `node_modules`.
- [ ] T163 Run every manual scenario in `specs/001-report-dashboards/quickstart.md` (1–10) and record deviations — **Not run**: no running site is possible here.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (it withdraws what US1 serves). Scheduled directly after US1 on purpose: every later story adds an outward route and must extend the withdrawal spec in the same change (plan.md "Implementation phases")
- **US3 (Phase 5)**: Depends on US1 and US2 (tiles, stored results, reconciler)
- **US4 (Phase 6)**: Depends on US3
- **US5 (Phase 7)**: Depends on US1 and US2; independent of US3 and US4
- **US6 (Phase 8)**: Depends on US5 (Sharing panel, sharing endpoint, public tile partial, SVG charts)
- **US7 (Phase 9)**: Depends on US1 and US2; independent of US3–US6 (import removes share links, embeds and tile subscriptions only where those tables exist)
- **Polish (Phase 10)**: Depends on all stories that are being shipped

### Story completion order

```text
Setup → Foundational → US1 → US2 ─┬─▶ US3 ─▶ US4
                                  ├─▶ US5 ─▶ US6
                                  └─▶ US7
                                              └──▶ Polish
```

### Within Each User Story

- Test tasks first; they fail until the implementation tasks are done
- Migrations → models → lib objects → services → serializers → controllers and routes → frontend
- Each story's extension of `dashboards_access_withdrawal_spec.rb` lands with the story, not afterwards
- `config/routes.rb`, `plugin.rb`, the locale files, `publisher_cascade.rb`, `reconcile_report_dashboards.rb`, `delivery_builder.rb` and `report-dashboard-api.js` are touched by several tasks; tasks on the same file run one after another

### Parallel Opportunities

- Phase 1: T002 and T003 alongside T001
- Phase 2: T005 alongside T004; models T009–T012 together once the migrations exist; T014, T015, T018, T019, T020, T023, T026 together; T021 and T022 together after T020; specs T027–T030 together
- US1: all test tasks T031–T038 together; services T042–T047 with serializers T048; frontend T054, T057, T059, T060 alongside the backend controllers
- After US2: the three tracks US3 → US4, US5 → US6 and US7 can be staffed in parallel, coordinating on the shared files listed above
- Within each later story, tasks marked [P] touch different files

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Request spec plugins/discourse-data-explorer/spec/requests/dashboards/dashboards_spec.rb"
Task: "Request spec plugins/discourse-data-explorer/spec/requests/dashboards/tiles_spec.rb"
Task: "Request spec plugins/discourse-data-explorer/spec/requests/dashboards/managers_spec.rb"
Task: "Service specs in plugins/discourse-data-explorer/spec/services/dashboards/"
Task: "QUnit component tests in plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard/"

# Services for User Story 1 together:
Task: "Dashboards::CreateTile in app/services/discourse_data_explorer/dashboards/create_tile.rb"
Task: "Dashboards::UpdateTile in app/services/discourse_data_explorer/dashboards/update_tile.rb"
Task: "Dashboards::DestroyTile in app/services/discourse_data_explorer/dashboards/destroy_tile.rb"
Task: "Dashboards::ReorderTiles in app/services/discourse_data_explorer/dashboards/reorder_tiles.rb"
Task: "Dashboards::RequestTileRefresh in app/services/discourse_data_explorer/dashboards/request_tile_refresh.rb"
Task: "Dashboards::DesignateManager / RemoveManager"

# Frontend pieces for User Story 1 together:
Task: "Tile renderers tile-number.gjs, tile-table.gjs, tile-chart.gjs, tile-placeholder.gjs"
Task: "report-picker.gjs and tile-form.gjs"
Task: "managers-panel.gjs"
```

## Parallel Example: User Story 5

```bash
Task: "Dashboards::CreateShareLink / RevokeShareLink"
Task: "chart_svg.rb"
Task: "sharing-panel.gjs"
Task: "US5 strings in the locale files"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 — validate with quickstart.md 1–3
4. Complete Phase 4: User Story 2 — validate with quickstart.md 4 (dashboard surface)
5. **STOP and VALIDATE**. US1 alone is demonstrable, but both are P1 and the spec calls US2 a release blocker: do not enable the feature on a real site without it

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 → internal dashboard, safe to beta (MVP)
3. US3 → member subscriptions
4. US4 → outside recipients (first story that sends data out of the forum)
5. US5 → share links; US6 → embeds
6. US7 → export / import
7. Polish → hardening before general availability

Each story extends the withdrawal spec, so no increment weakens the access model.

### Parallel Team Strategy

After US2: one developer on US3 → US4, one on US5 → US6, one on US7, agreeing on the order of edits to the shared files.

---

## Notes

- [P] tasks = different files, no dependencies beyond those named
- [Story] label maps a task to its user story for traceability
- Decisions made while generating these tasks (nobody was available to ask):
  - **Tests are included**, because plan.md treats them as a gate and names specific specs as exit checks.
  - **The pending-report-requests table is created in Foundational** (T006) because the tile table references it; its model, services and UI stay in US7.
  - **Shared public-page plumbing and audience filters are Foundational** (T018, T022, T023, T025) so US3, US5 and US7 do not depend on each other. US4 → US3 and US6 → US5 remain real dependencies and are stated.
  - **Two files not listed in plan.md's tree are added**: `dashboard_base_controller.rb` (T024; the per-controller gate from research.md R21 in one place) and `import_planner.rb` (T144; the "one planner" plan.md says preview and apply share). A shared-examples file and a public `_tile.html.erb` partial are added for the same reason.
  - **Parameter validation covers type and required-ness only** (T015), as research.md R17 records; spec scenario 1.4's "value outside a declared list" has no syntax to check against. This is one of the sign-off items.
- Decisions and deviations recorded during implementation (nobody was available to ask):
  - **Nothing was executed.** The implementation environment has no Ruby, Bundler, PostgreSQL, Redis or `node_modules`. No spec, QUnit test, migration or linter was run; all code and all tests are unrun. T003, T161, T162, T163 and the measurement in T159 stay open for that reason and must be done on a working checkout before merge.
  - **Migration timestamps were written by hand** (`20261225120001`–`20261225120008`) because the generator could not run, and **`db/structure.sql` was not regenerated**; run the migrations to refresh it.
  - **Per-tile refresh rate limit lives in the controller**, not in `RequestTileRefresh`, following the service-authoring rule that services do not rate limit.
  - **Recipient updates are sent as `{ recipient: { … } }`** on the member API, and the manage page posts `delivery_format`, because a top-level `format` parameter changes the Rails request format.
  - **Delivery tables in personal messages are escaped HTML tables**, not Markdown tables, so cell text can never be interpreted as markup (FR-047).
  - **Bounces**: a bounced subscription email increments the address's `bounce_count` via the `email_bounce` event; the reconciler pauses the address at three.
  - **Suspended or deactivated account holders lose their recipient rows** at the next reconcile (T078); admins may receive deliveries without group membership.
  - **Resolved import requests are not kept**: the reconciler deletes every request no tile references, approved ones included (T150 as written); the group activity log keeps the approval.
  - **Helper files beyond plan.md's tree**: `dashboards.rb`, `tile_view.rb`, `tile_report.rb`, `recipient_planner.rb`, `schedule_validations.rb`, `refresh_budget.rb`, `notifier.rb`, `usage.rb`, `reconciler.rb` under `lib/discourse_data_explorer/`.
  - **Test gaps known at hand-off**: no system coverage of drag/keyboard reordering or relation cards (T038); the manage-page CSRF requirement is not asserted because request specs do not enforce forgery protection (T098); no "timeout" refresh example (T035); `destroy_tile`, `update_subscription`, `destroy_subscription` and `disable_embed` are covered through request specs only.
  - **No JSON:API Kit file was touched** and no Kit resource was added.
- Open sign-off items are unchanged by task generation: spec.md "Decisions that depart from the PRD" 1–8 and research.md "Decisions needing sign-off" 1–9 still need the PM and the Data Explorer maintainer. Each is isolated behind one service or policy method.
- Commit after each task or logical group; stop at any checkpoint to validate the story independently
