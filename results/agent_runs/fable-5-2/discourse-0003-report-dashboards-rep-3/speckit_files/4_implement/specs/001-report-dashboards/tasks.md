---

description: "Task list for Report Dashboards (Data Explorer plugin)"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan names RSpec and QUnit as part of the deliverable, lists the spec files in its project structure, and quickstart.md relies on three request-spec matrices (feature off, no execution on read, revocation). Write each story's tests first and see them fail before implementing. Use `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **All paths are relative to `plugins/discourse-data-explorer/`** unless they start with `specs/` or `.skills/`. Nothing outside the plugin is changed.
- Server code is namespaced `DiscourseDataExplorer`; dashboard services and libs live in `dashboards/` subfolders (plan.md, Project Structure).
- `<ts>` in a migration file name is the timestamp the generator gives it.
- `R<n>` refers to a decision in `specs/001-report-dashboards/research.md`; `FR-…`/`SC-…`/`D<n>` to `spec.md`; "design note <n>" to plan.md "Design notes for implementers".

## Rules that apply to every task

- **JSON:API Kit**: no file under the JSON:API Kit paths in `CODEOWNERS` is changed, and `QueryResource`, `QueriesController` and the query-group relationship controllers stay as they are (R1). `CreateQuery` and `AddQueryGroups` are only *called* through their existing interface. If a task turns out to need a Kit change: stop, describe what the Kit cannot do and how that affects the task, and ask the engineer to contact `@discourse/dev-xp`. Do not patch the Kit.
- **Shared files**: `plugin.rb`, `config/routes.rb`, `config/locales/client.en.yml` and `config/locales/server.en.yml` are edited by one dedicated wiring task per story, so `[P]` tasks never touch them. UI and server tasks use string keys under `discourse_data_explorer.report_dashboard.*`; the story's wiring task adds them (sentence case, placeholders, no split strings).
- **Skills**: migrations with `.skills/discourse-migration`; services with `.skills/discourse-service-authoring`; frontend with `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css`; settings with `.skills/discourse-site-settings`; admin UI with `.skills/discourse-admin-ui`.
- Every new controller checks the feature setting first, every job returns early when it is off (design note 1). No GET action calls `DataExplorer.run_query` (design note 3). No serializer, view or mailer reads `TileResult` directly (design note 4).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, folders and asset registration the rest of the work hangs on

- [X] T001 Add the three site settings from R18 (`data_explorer_dashboards_enabled`, `data_explorer_dashboard_max_tiles`, `data_explorer_subscription_max_external_recipients`, with their defaults, bounds and `client: true`) to `config/settings.yml`, and their descriptions to `config/locales/server.en.yml`
- [X] T002 [P] Create `assets/stylesheets/report-dashboard.scss` and `assets/stylesheets/report-dashboard-public.scss` with the BEM block skeletons `report-dashboard` and `report-dashboard-public` (no rules yet)
- [X] T003 Wire the new code into `plugin.rb`: register `stylesheets/report-dashboard.scss` (the public sheet is *not* registered for the forum app; it is linked by the public layout only), make the new `lib/discourse_data_explorer/dashboards/`, `app/services/discourse_data_explorer/dashboards/`, `app/controllers/discourse_data_explorer/public/` and `app/mailers/` folders load the same way the existing plugin folders do (see `lib/discourse_data_explorer/engine.rb` and the require list in `plugin.rb`), and add `code` to the request-log parameter filter (R6)
- [X] T004 [P] Add the empty key namespaces `discourse_data_explorer.report_dashboard` (client) and `discourse_data_explorer.report_dashboard` + `discourse_data_explorer.errors.report_dashboard` (server) to `config/locales/client.en.yml` and `config/locales/server.en.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The dashboard record, roles, the feature gate and the helpers every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Migration `db/migrate/<ts>_create_data_explorer_dashboards.rb` creating the table for data-model.md `Dashboard.group_id` with its unique index and timestamps
- [X] T006 [P] Migration `db/migrate/<ts>_create_data_explorer_report_managers.rb` creating the table for data-model.md `ReportManager.group_id`, `ReportManager.user_id`, `ReportManager.created_by_id` with the indexes listed there
- [X] T007 [P] Model `app/models/discourse_data_explorer/dashboard.rb` (data-model.md `Dashboard.group_id`): `belongs_to :group`, a `for_group(group)` reader that treats a missing row as an empty dashboard, and a lazy `find_or_create_for!(group)` used only by writes
- [X] T008 [P] Model `app/models/discourse_data_explorer/report_manager.rb` (data-model.md `ReportManager.group_id`, `ReportManager.user_id`, `ReportManager.created_by_id`) with the "current member of the group" validation from the data-model.md ReportManager section
- [X] T009 [P] Value object `lib/discourse_data_explorer/dashboards/audience.rb` with `Member(user)`, `ExternalRecipient` and `Outside` exactly as the data-model.md "Audience" table defines them (guardian to use, public-only flag, may see "other reports" tiles, may see error text)
- [X] T010 [P] `lib/discourse_data_explorer/dashboards/activity_log.rb`: `ActivityLog.record(group:, actor:, event:, prev_value: nil, new_value: nil)` writing `GroupHistory` rows as R16 describes (existing `change_group_setting` action, subject `report_dashboard.<event>`, system user as actor for account-less actions, masked emails, never a secret code); define the event names for every item in FR-059
- [X] T011 Add guardian methods to `plugin.rb` next to the existing `add_to_class(:guardian, …)` calls: `can_see_report_dashboard?(group)`, `can_manage_report_dashboard?(group)`, `can_assign_report_managers?(group)` per design note 6 and the Roles line in `contracts/http-api.md` (moderators get no special standing)
- [X] T012 Base class `app/controllers/discourse_data_explorer/dashboard_base_controller.rb` for all signed-in dashboard controllers: `requires_plugin`, `requires_login`, feature gate raising `Discourse::NotFound`, group lookup by `:group_name` answering the same 404 for an unknown group and for a non-member (FR-006), `ensure_manager!` → 403, and the common `422` / `param_errors` / `429` rendering from "Rules common to every endpoint" in `contracts/http-api.md`
- [X] T013 [P] Fabricators `spec/fabricators/dashboard_fabricator.rb` for `Dashboard` and `ReportManager`
- [X] T014 [P] Model specs `spec/models/discourse_data_explorer/dashboard_spec.rb` and `spec/models/discourse_data_explorer/report_manager_spec.rb`
- [X] T015 [P] Guardian spec `spec/lib/dashboards/guardian_spec.rb` covering admin, owner, marked member, plain member, moderator and outsider for the three methods from T011
- [X] T016 [P] Lib specs `spec/lib/dashboards/audience_spec.rb` and `spec/lib/dashboards/activity_log_spec.rb`
- [X] T017 Feature-off matrix `spec/requests/dashboards/feature_off_spec.rb`: enumerate every route whose controller is under `DiscourseDataExplorer` and was added by this feature (derive the list from the route set so later stories are covered without editing the spec) and assert `404` with the setting off; assert each new job class does nothing with the setting off (FR-001, design note 1)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Build and view a team dashboard (Priority: P1) 🎯 MVP

**Goal**: A report manager adds, edits, arranges and refreshes tiles; every member sees them with a refresh time; opening the dashboard runs no report.

**Independent Test**: quickstart.md scenarios 1 and 2 — an owner adds three tiles of different visualizations and arranges them; a plain member loads the dashboard and sees all three with "Refreshed N min ago" and no report execution.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T018 [P] [US1] `spec/lib/dashboards/tile_params_spec.rb`: unknown identifier, missing required value, wrong type, value outside a declared list, defaults, nullable, `current_user_id` refused (R10, FR-014)
- [X] T019 [P] [US1] `spec/lib/dashboards/tile_access_spec.rb`: every outcome of R4 for each audience, including "other reports" tiles (FR-012), digest mismatch → `needs_attention`, failed result older than 24 h → `failed_stale`
- [X] T020 [P] [US1] `spec/lib/dashboards/card_builder_spec.rb` and `spec/lib/dashboards/stored_result_set_spec.rb`: cards differ per viewer guardian, withheld cards fall back to the plain value, Outside gets public content only and nothing on a login-required site (R3, FR-016)
- [X] T021 [P] [US1] `spec/lib/dashboards/tile_refresher_spec.rb` and `spec/lib/dashboards/refresh_budget_spec.rb`: no `current_user`, no `record_run!`, failure keeps the last good rows, > 2 MB recorded as failed, unavailable tile deletes its result, budget of 200 per 15 minutes (R9, FR-021–FR-024)
- [X] T022 [P] [US1] `spec/lib/dashboards/tile_presenter_spec.rb`: payload per state and per role exactly as the `GET …/dashboard` notes in `contracts/http-api.md` (restricted placeholder, member vs manager fields, row caps, `truncated`, `hint`)
- [X] T023 [P] [US1] Service specs `spec/services/dashboards/create_tile_spec.rb`, `update_tile_spec.rb`, `destroy_tile_spec.rb`, `save_layout_spec.rb`, `request_tile_refresh_spec.rb`, `set_report_manager_spec.rb` (same folder), including tile limit under concurrency, layout merge from R14 and activity-log rows
- [X] T024 [P] [US1] Request specs `spec/requests/dashboards/dashboards_controller_spec.rb`, `spec/requests/dashboards/dashboard_tiles_controller_spec.rb`, `spec/requests/dashboards/report_managers_controller_spec.rb` for every row of the Dashboard, Tiles and Report managers sections of `contracts/http-api.md` (status codes, 404 uniformity, 403 for members, 429 on second refresh)
- [X] T025 [P] [US1] No-execution matrix `spec/requests/dashboards/no_execution_on_read_spec.rb`: stub `DiscourseDataExplorer::DataExplorer.run_query` to raise and request every GET route of this feature (derived from the route set, as in T017) (FR-020, SC-002)
- [X] T026 [P] [US1] Job specs `spec/jobs/scheduled/data_explorer_refresh_tiles_spec.rb` and `spec/jobs/regular/data_explorer_refresh_tile_spec.rb`: oldest first, never-refreshed first, budget respected, per-tile mutex
- [X] T027 [P] [US1] QUnit component tests `test/javascripts/integration/components/report-dashboard/grid-test.gjs`, `tile-test.gjs`, `tile-state-test.gjs`, `number-tile-test.gjs` (same folder): each state's rendering, manager controls hidden for members, empty state, dash for an empty Number tile, chart fallback to table
- [X] T028 [US1] System spec `spec/system/report_dashboard_spec.rb` with page objects `spec/system/page_objects/pages/report_dashboard.rb` and `spec/system/page_objects/modals/report_dashboard_tile_form.rb`: Dashboard tab default, add tile with a parameter error then success, reorder with the keyboard buttons, member view without controls, feature off shows today's page

### Implementation for User Story 1

- [X] T029 [P] [US1] Migration `db/migrate/<ts>_create_data_explorer_dashboard_tiles.rb` for data-model.md `DashboardTile.dashboard_id`, `DashboardTile.query_id`, `DashboardTile.report_proposal_id`, `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.params`, `DashboardTile.position`, `DashboardTile.state`, `DashboardTile.created_by_id`, `DashboardTile.updated_by_id`, with the indexes listed there
- [X] T030 [P] [US1] Migration `db/migrate/<ts>_create_data_explorer_tile_results.rb` for data-model.md `TileResult.tile_id`, `TileResult.status`, `TileResult.columns`, `TileResult.column_types`, `TileResult.rows`, `TileResult.row_count`, `TileResult.definition_digest`, `TileResult.refreshed_at`, `TileResult.last_attempt_at`, `TileResult.error_message`, `TileResult.duration_ms`, with the indexes listed there
- [X] T031 [P] [US1] Model `app/models/discourse_data_explorer/dashboard_tile.rb`: enums and validations for data-model.md `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.state`, `DashboardTile.params`, `DashboardTile.position`, `DashboardTile.query_id`, `DashboardTile.report_proposal_id`, `DashboardTile.created_by_id`, `DashboardTile.updated_by_id`; the derived `group_shared?` and `definition_digest`; `has_one :result` with dependent delete; add `has_many :tiles` (ordered by position, dependent destroy) to `app/models/discourse_data_explorer/dashboard.rb`
- [X] T032 [P] [US1] Model `app/models/discourse_data_explorer/tile_result.rb` with the enum and constraints of data-model.md `TileResult.status`, `TileResult.tile_id`, `TileResult.columns`, `TileResult.column_types`, `TileResult.rows`, `TileResult.row_count`, `TileResult.definition_digest`, `TileResult.refreshed_at`, `TileResult.last_attempt_at`, `TileResult.error_message`, `TileResult.duration_ms` and the 2 MB serialized-size rule from that section
- [X] T033 [P] [US1] Add `DashboardTile` (active, waiting, declined traits) and `TileResult` (ok, failed, stale traits) fabricators to `spec/fabricators/dashboard_tile_fabricator.rb`
- [X] T034 [P] [US1] `lib/discourse_data_explorer/dashboards/tile_params.rb`: `TileParams.validate(query, values)` and a variant taking declarations parsed from SQL text with `Parameter.create_from_sql`, returning per-identifier errors (R10)
- [X] T035 [P] [US1] `lib/discourse_data_explorer/dashboards/stored_result_set.rb` exposing `fields`, `ftype(idx)`, `column_values(idx)` and `values` over a `TileResult` so `DataExplorer.add_extra_data` can be reused unchanged (R3)
- [X] T036 [P] [US1] `lib/discourse_data_explorer/dashboards/creator_standing.rb`: `CreatorStanding.active?(user, group)` = admin, current owner, or current member with a `ReportManager` row (R5; ships now so later slices inherit it, design note 8)
- [X] T037 [P] [US1] `lib/discourse_data_explorer/dashboards/refresh_budget.rb`: Redis counter per 15-minute window with capacity 200, `remaining` and `consume!(n)` (R9)
- [X] T038 [US1] `lib/discourse_data_explorer/dashboards/card_builder.rb`: per-audience `relations` / `colrender` for at most the displayed rows, using `StoredResultSet` + `add_extra_data` with the audience's guardian, the extra guardian checks for users, groups, categories, badges and tag groups, and the public-only rule for outside audiences (R3, FR-015, FR-016)
- [X] T039 [US1] `lib/discourse_data_explorer/dashboards/tile_access.rb`: `TileAccess.check(tile, audience)` implementing the five ordered checks and eight outcomes of R4; this is the only place that decides whether a stored result may be shown
- [X] T040 [US1] `lib/discourse_data_explorer/dashboards/tile_refresher.rb`: re-check `TileAccess` preconditions, validate params, run `DataExplorer.run_query(query, params)` without a user and without `record_run!`, store rows/columns/type ids/digest/duration, apply the failure and oversize rules, delete the result of an unavailable tile (R9, R2, R4)
- [X] T041 [US1] `lib/discourse_data_explorer/dashboards/tile_presenter.rb`: for a tile and an audience return state, title, refresh time, capped rows (100 table / 500 chart), `truncated`, cards and the manager-only `manage` block; map `TileAccess` `failed_stale` to API state `failed` without a result and a failed-but-fresh result to `failed` with one; expose the full stored rows for CSV (used from US3 on)
- [X] T042 [P] [US1] Regular job `app/jobs/regular/data_explorer_refresh_tile.rb`: per-tile `DistributedMutex`, low-priority queue, calls `TileRefresher` (R9)
- [X] T043 [US1] Scheduled job `app/jobs/scheduled/data_explorer_refresh_tiles.rb`: every minute, take the remaining `RefreshBudget`, pick active tiles with a missing or > 15-minute-old result (never refreshed first, then oldest `refreshed_at`), enqueue one T042 job each (R9, FR-021)
- [X] T044 [P] [US1] Service `app/services/discourse_data_explorer/dashboards/create_tile.rb`: manager policy, report must be visible and shared with the group or openable by the actor, no per-viewer parameter, `TileParams`, tile limit inside the transaction with a row lock on the dashboard, sets creator/editor, enqueues a refresh, logs `tile_created` (data-model.md DashboardTile "Validation")
- [X] T045 [P] [US1] Service `app/services/discourse_data_explorer/dashboards/update_tile.rb`: same checks; changing report or params deletes the stored result and enqueues a refresh, other edits keep it (data-model.md DashboardTile "State transitions"); sets `updated_by`; logs `tile_edited`
- [X] T046 [P] [US1] Service `app/services/discourse_data_explorer/dashboards/destroy_tile.rb`: deletes the tile and its stored result through model dependents so later stories' links, embed and tile subscriptions go with it (FR-050); logs `tile_removed`
- [X] T047 [P] [US1] Service `app/services/discourse_data_explorer/dashboards/save_layout.rb`: reorder by the given ids, unlisted tiles keep their relative order after the listed ones, unknown ids ignored (R14)
- [X] T048 [P] [US1] Service `app/services/discourse_data_explorer/dashboards/request_tile_refresh.rb`: manager policy, active tiles only, `RateLimiter` of 1 per minute per tile applying to staff too, consumes budget without being blocked by it (FR-018, R9)
- [X] T049 [P] [US1] Service `app/services/discourse_data_explorer/dashboards/set_report_manager.rb`: mark / unmark by an owner or admin, non-member → failure, marking an owner is a no-op success, logs `manager_marked` / `manager_unmarked` (FR-003, FR-004)
- [X] T050 [P] [US1] Serializers `app/serializers/discourse_data_explorer/dashboard_serializer.rb`, `app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb`, `app/serializers/discourse_data_explorer/tile_result_serializer.rb` producing the `GET …/dashboard` shape in `contracts/http-api.md` from `TilePresenter` output only
- [X] T051 [US1] Controller `app/controllers/discourse_data_explorer/dashboards_controller.rb` (inherits T012): `show`, `layout`, `available_reports` (two sections; never hidden reports, per-viewer-parameter reports or SQL; FR-011)
- [X] T052 [P] [US1] Controller `app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb`: `create` (201), `update` (200), `destroy` (204), `refresh` (204 / 429 / 422) calling the services
- [X] T053 [P] [US1] Controller `app/controllers/discourse_data_explorer/report_managers_controller.rb`: `index` (manager), `update` and `destroy` (owner), 204 on success
- [X] T054 [US1] Story wiring: declare the US1 routes in `config/routes.rb` **before** `get "/g/:group_name/reports/:id"` (design note 7); in `plugin.rb` add handlers that delete `ReportManager` rows on `user_removed_from_group`, `user_destroyed` and `user_anonymized` and delete the dashboard and everything below it on `group_destroyed`; add all US1 strings (tabs, tile states, tile form, picker sections and the FR-012 warning, manager list, errors) to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T055 [P] [US1] `assets/javascripts/discourse/lib/report-dashboard-api.js`: `ajax` wrappers for the Dashboard, Tiles and Report managers endpoints (R17)
- [X] T056 [US1] Routing: add `dashboard` before `show` in `assets/javascripts/discourse/group-reports-route-map.js`; create `assets/javascripts/discourse/routes/group/reports/dashboard.js`; update `assets/javascripts/discourse/routes/group/reports.js` and `assets/javascripts/discourse/routes/group/reports/index.js` so entering `group.reports` lands on the dashboard when the feature is on and the group has shared reports, and the dashboard route redirects to the List when it is off (R17, FR-002)
- [X] T057 [US1] Tabs in `assets/javascripts/discourse/templates/group/reports.gjs` (Dashboard | List from ui-kit, rendered only when the feature is on) and the page template `assets/javascripts/discourse/templates/group/reports/dashboard.gjs`
- [X] T058 [P] [US1] Component `assets/javascripts/discourse/components/report-dashboard/grid.gjs`: 4-column CSS grid (1 on mobile), ui-kit drag-and-drop for managers, saves through `save layout`, empty states for members and managers (R14)
- [X] T059 [P] [US1] Components `assets/javascripts/discourse/components/report-dashboard/tile.gjs` (title, "Refreshed N min ago", manager menu with edit / remove / refresh now / move earlier / move later) and `assets/javascripts/discourse/components/report-dashboard/tile-state.gjs` (pending, unavailable, restricted, waiting for report, declined, needs attention, failed with reason for managers only)
- [X] T060 [P] [US1] Components `assets/javascripts/discourse/components/report-dashboard/tile-body.gjs` (table through the existing `QueryResult` / `result-types`, bar and line through `DataExplorerChart`, fallback to table with a manager hint) and `assets/javascripts/discourse/components/report-dashboard/number-tile.gjs` (first value of first row, dash when empty)
- [X] T061 [P] [US1] Modal `assets/javascripts/discourse/components/report-dashboard/modal/tile-form.gjs`: FormKit form with the two-section report picker, the FR-012 notice before saving, `ParamInputForm` for parameters, visualization, title (120) and size; shows `param_errors` per parameter
- [X] T062 [P] [US1] Component `assets/javascripts/discourse/components/report-dashboard/manager-list.gjs`: owners and marked members, mark / unmark for owners and admins (FR-004)
- [X] T063 [P] [US1] Styles for grid, tile sizes, states and number tile in `assets/stylesheets/report-dashboard.scss` (BEM, theme color variables, mobile stacking)

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart.md scenarios 1, 2 and 8)

---

## Phase 4: User Story 2 - Taking access away works everywhere at once (Priority: P1)

**Goal**: Removing a report from a group, changing it incompatibly, or a creator losing the role takes effect on every surface at once; stored results of unavailable tiles are not kept; current managers can reinstate or remove suspended items.

**Independent Test**: quickstart.md scenario 3. With only US1 shipped the surface is the dashboard; the matrix spec (T064) is extended by one task in each of US3–US6 so the guarantee is proven for every surface as it ships.

### Tests for User Story 2 ⚠️

- [X] T064 [P] [US2] Revocation matrix `spec/requests/dashboards/revocation_spec.rb`: for a tile, remove access by (a) unsharing the report from the group, (b) hiding it, (c) deleting it, (d) changing SQL / parameters so saved values are invalid, each through the model **and** through a direct SQL update (no hooks); assert the dashboard payload has state and no `result`; restore and assert it works after the next refresh. Build it around a shared list of "surface" checks so later stories append to it
- [X] T065 [P] [US2] `spec/jobs/scheduled/data_explorer_reconcile_dashboard_access_spec.rb` and `spec/jobs/scheduled/data_explorer_cleanup_dashboards_spec.rb`: results of unavailable tiles purged, failed results older than 24 h purged, suspensions persisted for creators without standing, nothing done with the feature off
- [X] T066 [P] [US2] `spec/services/dashboards/reinstate_item_spec.rb` and `spec/services/dashboards/remove_suspended_item_spec.rb`, and `spec/lib/dashboards/creator_standing_spec.rb` covering `suspend_items_for` staying suspended after the person regains the role (R5)

### Implementation for User Story 2

- [X] T067 [P] [US2] Concern `app/models/concerns/discourse_data_explorer/suspendable.rb`: `suspended?`, `suspend!`, `reinstate!(new_owner)`, scope `suspended`, and a registry of including classes with a `group` accessor each; item models of US4–US6 include it
- [X] T068 [US2] Extend `lib/discourse_data_explorer/dashboards/creator_standing.rb` with `suspend_items_for(user, group)` and `reconcile!(group)` iterating the `Suspendable` registry, logging `item_suspended` (R5 "Persisted")
- [X] T069 [P] [US2] Scheduled job `app/jobs/scheduled/data_explorer_reconcile_dashboard_access.rb`: every 5 minutes, delete stored results of tiles `TileAccess` finds unavailable and run `CreatorStanding.reconcile!` per dashboard (R4 clean-up, R5)
- [X] T070 [P] [US2] Scheduled job `app/jobs/scheduled/data_explorer_cleanup_dashboards.rb`: daily, delete `failed` results whose `refreshed_at` is older than 24 hours (FR-024); later stories add their clean-ups here
- [X] T071 [P] [US2] Service `app/services/discourse_data_explorer/dashboards/reinstate_item.rb`: manager policy, refuses revoked items, clears the suspension, makes the caller the owner, logs `item_reinstated` (FR-049)
- [X] T072 [P] [US2] Service `app/services/discourse_data_explorer/dashboards/remove_suspended_item.rb`: manager policy, removes a suspended item of any registered type through that type's ordinary removal path
- [X] T073 [US2] Add `suspended_items` to `app/controllers/discourse_data_explorer/dashboards_controller.rb` returning the "Suspended items" shape of `contracts/http-api.md` from the `Suspendable` registry (empty lists until US4–US6 register types)
- [X] T074 [US2] Story wiring: route for `suspended-items` in `config/routes.rb`; in `plugin.rb` call `CreatorStanding.suspend_items_for` on `user_removed_from_group`, on a `GroupUser` owner-flag change, on manager unmarking (from `SetReportManager`), on `user_destroyed` and `user_anonymized`; strings for unavailable / needs attention / suspended items in `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T075 [P] [US2] Component `assets/javascripts/discourse/components/report-dashboard/suspended-items.gjs` (former owner, suspended time, Reinstate, Remove) shown to managers on `assets/javascripts/discourse/templates/group/reports/dashboard.gjs`; add the API calls to `assets/javascripts/discourse/lib/report-dashboard-api.js`

**Checkpoint**: Revocation holds for the dashboard, and the suspension framework is ready for every later item type

---

## Phase 5: User Story 3 - Subscribe yourself to a tile or dashboard (Priority: P2)

**Goal**: A member subscribes to a tile or the dashboard on a schedule and receives a personal message from the system user; they manage it from a stable manage link.

**Independent Test**: quickstart.md scenario 4 — one personal message at the scheduled time in the chosen format, no second message on a re-run, pause / resume / format change from the manage page.

### Tests for User Story 3 ⚠️

- [X] T076 [P] [US3] `spec/lib/dashboards/schedule_spec.rb` (daily, weekdays Mon–Fri in the zone, weekly, monthly on the 1st, DST gap and overlap, one delivery after downtime) and `spec/lib/dashboards/secret_code_spec.rb` (reproducible, differs per nonce and purpose, lookup by digest only) (R11, R6)
- [X] T077 [P] [US3] `spec/lib/dashboards/delivery_builder_spec.rb`: tile vs dashboard target, dashboard order, only tiles `TileAccess` allows, 100 rows, refresh note, CSV upload, subject, footer link, skip rules, chart delivered as table (FR-028–FR-030, R12)
- [X] T078 [P] [US3] Service specs `spec/services/dashboards/create_subscription_spec.rb`, `update_subscription_spec.rb`, `destroy_subscription_spec.rb`, `update_recipient_settings_spec.rb`, `unsubscribe_recipient_spec.rb` (same folder) for self-subscriptions
- [X] T079 [P] [US3] Request specs `spec/requests/dashboards/subscriptions_controller_spec.rb` (Subscriptions section of `contracts/http-api.md`, self rows) and `spec/requests/dashboards/public/subscription_management_spec.rb` (manage page rules of `contracts/public-pages.md`: GET changes nothing, common headers, per-IP limits, neutral page identical for unknown / altered / ended codes, session ignored, no result data)
- [X] T080 [P] [US3] Job specs `spec/jobs/scheduled/data_explorer_deliver_subscriptions_spec.rb` (claims each due recipient exactly once under concurrency) and `spec/jobs/regular/data_explorer_deliver_subscription_spec.rb` (membership and account checks at send time, FR-031)
- [X] T081 [US3] Extend `spec/requests/dashboards/revocation_spec.rb` with the self-subscription surface (tile left out, nothing sent when nothing is left, recipient gone and manage link dead after leaving the group) and `spec/system/report_dashboard_spec.rb` with subscribing from a tile

### Implementation for User Story 3

- [X] T082 [P] [US3] Migration `db/migrate/<ts>_create_data_explorer_subscriptions.rb` for data-model.md `Subscription.dashboard_id`, `Subscription.tile_id`, `Subscription.created_by_id`, `Subscription.team`, `Subscription.frequency`, `Subscription.weekday`, `Subscription.minute_of_day`, `Subscription.timezone`, `Subscription.skip_empty`, `Subscription.suspended_at`, with the indexes listed there
- [X] T083 [P] [US3] Migration `db/migrate/<ts>_create_data_explorer_subscription_recipients.rb` for data-model.md `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.format`, `SubscriptionRecipient.minute_of_day`, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.pause_reason`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.added_by_user_id`, `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.confirmed_at`, `SubscriptionRecipient.confirm_code_digest`, `SubscriptionRecipient.confirmation_expires_at`, `SubscriptionRecipient.code_nonce`, `SubscriptionRecipient.code_digest`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.last_delivered_at`, `SubscriptionRecipient.bounce_count`, with the check constraint and the unique / partial indexes listed in that section
- [X] T084 [P] [US3] `lib/discourse_data_explorer/dashboards/secret_code.rb`: `generate_nonce`, `code_for(purpose:, row_id:, nonce:)` (HMAC-SHA256 with a key derived from the application secret, URL-safe base64), `digest(code)`, and `find(model, code)` by digest with a constant-time comparison (R6)
- [X] T085 [P] [US3] `lib/discourse_data_explorer/dashboards/schedule.rb`: `Schedule.next_after(time, frequency:, weekday:, minute_of_day:, timezone:)` (R11)
- [X] T086 [P] [US3] Model `app/models/discourse_data_explorer/subscription.rb`: enum and validations for data-model.md `Subscription.frequency`, `Subscription.weekday`, `Subscription.minute_of_day`, `Subscription.timezone`, `Subscription.team`, `Subscription.skip_empty`, `Subscription.tile_id`, `Subscription.dashboard_id`, `Subscription.created_by_id`, `Subscription.suspended_at`, the Validation and Lifecycle rules of that section, `title` (tile or dashboard title); add `has_many :subscriptions` with dependent destroy to `app/models/discourse_data_explorer/dashboard.rb` and `app/models/discourse_data_explorer/dashboard_tile.rb`
- [X] T087 [P] [US3] Model `app/models/discourse_data_explorer/subscription_recipient.rb`: enums and validations for data-model.md `SubscriptionRecipient.format`, `SubscriptionRecipient.pause_reason`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.minute_of_day`, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.confirmed_at`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.last_delivered_at`, `SubscriptionRecipient.code_nonce`, `SubscriptionRecipient.code_digest`; `manage_url` from `SecretCode`; `deliverable?` per the "Delivers" rule; `reschedule!` using `Schedule` with the recipient's own time when set; deleting the last recipient deletes the subscription
- [X] T088 [P] [US3] Add `Subscription` (self, team traits) and `SubscriptionRecipient` (account, external, pending, paused traits) fabricators to `spec/fabricators/subscription_fabricator.rb`
- [X] T089 [US3] `lib/discourse_data_explorer/dashboards/delivery_builder.rb`, account path: tiles through `TileAccess` + `TilePresenter` for the `Member` audience in position order, refresh tiles older than 15 minutes first with a 60 s bound, Markdown body with the `ResultToMarkdown` rules (first 100 rows), refresh note, CSV upload as `ReportGenerator.create_csv_upload` does, subject and footer with the manage link, skip rules (R12, FR-028–FR-030)
- [X] T090 [P] [US3] Services `app/services/discourse_data_explorer/dashboards/create_subscription.rb`, `app/services/discourse_data_explorer/dashboards/update_subscription.rb`, `app/services/discourse_data_explorer/dashboards/destroy_subscription.rb` for self-subscriptions (member policy, one per user per target, creator is the only recipient, `recipients` ignored, schedules the first delivery, logs `subscription_created` / `subscription_removed`); a `team: true` request is refused until US4
- [X] T091 [P] [US3] Services `app/services/discourse_data_explorer/dashboards/update_recipient_settings.rb` (pause, resume incl. clearing a bounce pause, format, own time — this recipient only, D5) and `app/services/discourse_data_explorer/dashboards/unsubscribe_recipient.rb` (deletes the row, FR-037); both take a recipient, not a session
- [X] T092 [P] [US3] Regular job `app/jobs/regular/data_explorer_deliver_subscription.rb`: re-check `deliverable?`, build with `DeliveryBuilder`, send the personal message from the system user with `PostCreator`, set `last_delivered_at` (R12)
- [X] T093 [US3] Scheduled job `app/jobs/scheduled/data_explorer_deliver_subscriptions.rb`: every minute, claim due recipients with one `UPDATE … WHERE id IN (SELECT … FOR UPDATE SKIP LOCKED) RETURNING` that advances `next_delivery_at`, enqueue one T092 job each (R11)
- [X] T094 [P] [US3] Serializers `app/serializers/discourse_data_explorer/subscription_serializer.rb` and `app/serializers/discourse_data_explorer/subscription_recipient_serializer.rb` per the Subscriptions notes in `contracts/http-api.md` (`manage_url` only on the caller's own subscription; manage codes never returned otherwise)
- [X] T095 [US3] Controller `app/controllers/discourse_data_explorer/subscriptions_controller.rb`: `index` (own for members, all for managers), `create`, `update`, `destroy` with the role rules of `contracts/http-api.md`
- [X] T096 [US3] Public base `app/controllers/discourse_data_explorer/public/base_controller.rb`: feature gate, skips `check_xhr` / `preload_json` / `redirect_to_login_if_required`, never authorizes from the session, sets the four common headers, per-IP `RateLimiter` (30 GET / 10 POST per minute, hits and misses alike), and one `render_neutral(kind)` used for every failure (R7, `contracts/public-pages.md` common rules)
- [X] T097 [P] [US3] Public layout `app/views/layouts/discourse_data_explorer/public.html.erb` (no script, links only `report-dashboard-public.scss`, `noindex` meta) and neutral views `app/views/discourse_data_explorer/public/not_available.html.erb` and `app/views/discourse_data_explorer/public/not_found.html.erb`
- [X] T098 [US3] Controller `app/controllers/discourse_data_explorer/public/subscription_management_controller.rb` with `show`, `pause`, `resume`, `settings`, `unsubscribe` and view `app/views/discourse_data_explorer/public/manage.html.erb`: lookup by `SecretCode` digest, CSRF-protected forms, `303` back to the page (neutral page after unsubscribe), `422` re-render on invalid input, no result data or other recipients (R13, FR-032–FR-034, FR-037)
- [X] T099 [US3] Story wiring: subscription and manage routes in `config/routes.rb`; in `plugin.rb` delete a user's recipient rows (and so self-subscriptions) on `user_removed_from_group`, `user_destroyed` and `user_anonymized`; strings for the subscribe form, delivery subject / footer / refresh note and the manage page in `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T100 [P] [US3] Modal `assets/javascripts/discourse/components/report-dashboard/modal/subscribe.gjs` (FormKit: frequency, weekday when weekly, time, timezone defaulting to the user's, format, Skip when empty; shows status with pause / resume / unsubscribe and the manage link when already subscribed); Subscribe entry points on `assets/javascripts/discourse/components/report-dashboard/tile.gjs` and `assets/javascripts/discourse/templates/group/reports/dashboard.gjs`; API calls in `assets/javascripts/discourse/lib/report-dashboard-api.js`
- [X] T101 [P] [US3] Base rules for the public layout, neutral pages and manage page in `assets/stylesheets/report-dashboard-public.scss`

**Checkpoint**: User Stories 1–3 work independently; a member's subscription delivers by personal message

---

## Phase 6: User Story 4 - Subscriptions for the team and for people outside the forum (Priority: P3)

**Goal**: Managers create team subscriptions with group members and external addresses; external recipients get email; every recipient self-manages from their own link, including a confirmed Add a colleague.

**Independent Test**: quickstart.md scenario 5.

### Tests for User Story 4 ⚠️

- [X] T102 [P] [US4] Service specs `spec/services/dashboards/add_recipient_spec.rb`, `remove_recipient_spec.rb`, `invite_colleague_spec.rb`, `confirm_colleague_spec.rb` (same folder) and team cases added to `spec/services/dashboards/create_subscription_spec.rb`: member-only accounts, screened and invalid addresses, external limit counting pending rows, identical outcome whether or not an address has an account, 3 invitations per link per day
- [X] T103 [P] [US4] `spec/mailers/subscription_mailer_spec.rb` and external cases in `spec/lib/dashboards/delivery_builder_spec.rb`: same subject and tables, FR-012 tiles left out, public-only cards, `html` columns escaped, CSV as a MIME attachment, `List-Unsubscribe`, email log type, confirmation email without report data or the inviter's address
- [X] T104 [P] [US4] Request specs: team rows, recipients and reinstate in `spec/requests/dashboards/subscriptions_controller_spec.rb`; colleague and confirm pages in `spec/requests/dashboards/public/subscription_management_spec.rb` (GET confirm changes nothing, result message identical except "limit reached", no Add a colleague when only FR-012 tiles)
- [X] T105 [US4] Extend `spec/requests/dashboards/revocation_spec.rb` with the team-subscription surface (creator loses standing → suspended and not delivered; reinstated by a current manager) and add a bounce-handling spec `spec/lib/dashboards/bounce_handler_spec.rb` (paused at 3 with reason `bounces`)

### Implementation for User Story 4

- [X] T106 [US4] Extend `app/models/discourse_data_explorer/subscription.rb` (include `Suspendable`; data-model.md `Subscription.suspended_at`, `Subscription.team`) and `app/models/discourse_data_explorer/subscription_recipient.rb` with the external and colleague rules of data-model.md `SubscriptionRecipient.email`, `SubscriptionRecipient.added_by_user_id`, `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.confirmed_at`, `SubscriptionRecipient.confirm_code_digest`, `SubscriptionRecipient.confirmation_expires_at`, `SubscriptionRecipient.bounce_count`, `SubscriptionRecipient.pause_reason` (site email validation, `ScreenedEmail.should_block?`, external limit over confirmed + pending, external only on team subscriptions); `deliverable?` also requires an unsuspended subscription and `CreatorStanding.active?` for team subscriptions
- [X] T107 [US4] Team branch in `app/services/discourse_data_explorer/dashboards/create_subscription.rb`, `app/services/discourse_data_explorer/dashboards/update_subscription.rb` and `app/services/discourse_data_explorer/dashboards/destroy_subscription.rb`: manager policy, `recipients.user_ids` and `recipients.emails`, `422` naming the broken rule, logs `external_recipient_added`
- [X] T108 [P] [US4] Services `app/services/discourse_data_explorer/dashboards/add_recipient.rb` and `app/services/discourse_data_explorer/dashboards/remove_recipient.rb` (manager policy; removal deletes the row and logs `external_recipient_removed` for addresses)
- [X] T109 [P] [US4] Service `app/services/discourse_data_explorer/dashboards/invite_colleague.rb`: called with the inviting recipient; refuses when the subscription is not a team subscription or has no tile eligible for outside delivery; per-link limit of 3 per day; creates a pending recipient with a confirmation code digest and a 7-day expiry; sends the confirmation email; same outcome for new, duplicate, blocked and account-owning addresses, distinct only for "limit reached"; logs `colleague_added` with masked addresses (R13, FR-035, FR-036)
- [X] T110 [P] [US4] Service `app/services/discourse_data_explorer/dashboards/confirm_colleague.rb`: confirms a pending, unexpired invite, clears the confirmation digest, schedules the first delivery
- [X] T111 [P] [US4] Mailer `app/mailers/discourse_data_explorer/subscription_mailer.rb` with views `app/views/discourse_data_explorer/subscription_mailer/delivery.html.erb`, `app/views/discourse_data_explorer/subscription_mailer/delivery.text.erb`, `app/views/discourse_data_explorer/subscription_mailer/colleague_confirmation.html.erb`, `app/views/discourse_data_explorer/subscription_mailer/colleague_confirmation.text.erb`, built with `Email::BuildEmailHelper`, escaped output, `List-Unsubscribe` set to the manage address (R12)
- [X] T112 [US4] External path in `lib/discourse_data_explorer/dashboards/delivery_builder.rb` (`ExternalRecipient` audience: FR-012 tiles left out, public-only cards, `html` columns as text, CSV as attachment data) and in `app/jobs/regular/data_explorer_deliver_subscription.rb` (send through `Email::Sender` with email type `data_explorer_subscription`)
- [X] T113 [P] [US4] `lib/discourse_data_explorer/dashboards/bounce_handler.rb`: given an email log of type `data_explorer_subscription`, increment the recipient's `bounce_count` and pause at 3 with reason `bounces` (R12)
- [X] T114 [US4] Add `recipients_create`, `recipients_destroy` and `reinstate` to `app/controllers/discourse_data_explorer/subscriptions_controller.rb`; make `app/serializers/discourse_data_explorer/subscription_recipient_serializer.rb` return the manager fields (`added_via`, `added_by`, `pending`, `pause_reason`)
- [X] T115 [US4] Add `colleagues` (POST) to `app/controllers/discourse_data_explorer/public/subscription_management_controller.rb` and the Add a colleague form to `app/views/discourse_data_explorer/public/manage.html.erb`; add `confirm_show` / `confirm` actions with view `app/views/discourse_data_explorer/public/confirm.html.erb` (GET shows a button and changes nothing; POST confirms and `303`s to the new recipient's manage page)
- [X] T116 [US4] Story wiring: recipient, reinstate, colleague and confirm routes in `config/routes.rb`; `email_bounce` handler calling `BounceHandler` in `plugin.rb`; lapse of unconfirmed invites after 7 days added to `app/jobs/scheduled/data_explorer_cleanup_dashboards.rb`; email, confirmation and manage-page strings in `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T117 [P] [US4] Modal `assets/javascripts/discourse/components/report-dashboard/modal/team-subscription.gjs` (FormKit: schedule, member picker limited to the group, email list with the remaining external allowance, recipient list showing who added each, paused / bounced / pending badges, remove) with its entry point for managers on `assets/javascripts/discourse/templates/group/reports/dashboard.gjs`; show suspended team subscriptions in `assets/javascripts/discourse/components/report-dashboard/suspended-items.gjs`; API calls in `assets/javascripts/discourse/lib/report-dashboard-api.js`

**Checkpoint**: Team and external deliveries work; recipients self-manage without signing in

---

## Phase 7: User Story 5 - Share a tile with a link (Priority: P4)

**Goal**: A manager creates an expiring, revocable share link; anyone holding it sees the tile's title, stored result, refresh time and a CSV download, and nothing else.

**Independent Test**: quickstart.md scenario 6 steps 1–4.

### Tests for User Story 5 ⚠️

- [X] T118 [P] [US5] `spec/services/dashboards/create_share_link_spec.rb`, `spec/services/dashboards/revoke_share_link_spec.rb` and `spec/models/discourse_data_explorer/share_link_spec.rb` (expiry choices, acknowledgement, not for FR-012 or inactive tiles, revoke irreversible, serves-only-when rule)
- [X] T119 [P] [US5] Request specs `spec/requests/dashboards/share_links_controller_spec.rb` (Share links section of `contracts/http-api.md`) and `spec/requests/dashboards/public/shared_tiles_spec.rb` (`contracts/public-pages.md` Share link: page content limited to the four items, headers, works with `login_required`, view counted on page but not on CSV, neutral page byte-identical for unknown / expired / revoked / suspended / unavailable / deleted tile, rate limit, escaped values, link columns only `http`/`https`)
- [X] T120 [P] [US5] `spec/lib/dashboards/svg_chart_spec.rb`: bar and line output, escaping of labels, fallback signal when no numeric column
- [X] T121 [US5] Extend `spec/requests/dashboards/revocation_spec.rb` with the share-link surface (page and CSV; creator loses standing; same address works again after access is restored) and `spec/system/report_dashboard_spec.rb` with creating and revoking a link from the Sharing panel

### Implementation for User Story 5

- [X] T122 [P] [US5] Migration `db/migrate/<ts>_create_data_explorer_share_links.rb` for data-model.md `ShareLink.tile_id`, `ShareLink.code_nonce`, `ShareLink.code_digest`, `ShareLink.created_by_id`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.revoked_by_id`, `ShareLink.suspended_at`, `ShareLink.view_count`, `ShareLink.last_viewed_at`, with the indexes listed there
- [X] T123 [US5] Model `app/models/discourse_data_explorer/share_link.rb` (includes `Suspendable`; data-model.md `ShareLink.tile_id`, `ShareLink.code_nonce`, `ShareLink.code_digest`, `ShareLink.created_by_id`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.revoked_by_id`, `ShareLink.suspended_at`, `ShareLink.view_count`, `ShareLink.last_viewed_at`): `status`, `url` from `SecretCode`, `servable?` per the "Serves only when" rule, atomic `record_view!`; add `has_many :share_links` with dependent delete to `app/models/discourse_data_explorer/dashboard_tile.rb`; fabricator in `spec/fabricators/share_link_fabricator.rb`
- [X] T124 [P] [US5] Services `app/services/discourse_data_explorer/dashboards/create_share_link.rb` (manager policy, data-model.md ShareLink "Create rules", default 90 days, logs `share_link_created`) and `app/services/discourse_data_explorer/dashboards/revoke_share_link.rb` (sets data-model.md `ShareLink.revoked_at` and `ShareLink.revoked_by_id`, logs `share_link_revoked`)
- [X] T125 [P] [US5] `lib/discourse_data_explorer/dashboards/svg_chart.rb`: static inline SVG bar and line charts from stored columns/rows with all text escaped, returning nil when the chart cannot be drawn (R7)
- [X] T126 [P] [US5] Serializer `app/serializers/discourse_data_explorer/share_link_serializer.rb` (link object of `contracts/http-api.md`; `url` for active links only) and controller `app/controllers/discourse_data_explorer/share_links_controller.rb` (`index`, `create` 201, `destroy` 204, `reinstate` 200)
- [X] T127 [US5] Public controller `app/controllers/discourse_data_explorer/public/shared_tiles_controller.rb` (`show`, `csv`) and view `app/views/discourse_data_explorer/public/tile.html.erb` (title, table / number / `SvgChart`, "Refreshed N min ago", Download CSV; rendered from `TilePresenter` for the `Outside` audience; partial reused by the embed in US6) (FR-040–FR-042, FR-044)
- [X] T128 [US5] Story wiring: share-link and `/reports/share/:code(.csv)` routes in `config/routes.rb`; strings for the Sharing panel, the acknowledgement and the public tile page in `config/locales/client.en.yml` and `config/locales/server.en.yml`; tile page rules in `assets/stylesheets/report-dashboard-public.scss`
- [X] T129 [P] [US5] Modal `assets/javascripts/discourse/components/report-dashboard/modal/sharing.gjs`: share-link section (expiry choice, acknowledgement step, copyable address, list with creator / expiry / views / last viewed / status, revoke, reinstate; unavailable with an explanation when the tile's `shareable` is false); "Sharing" entry in `assets/javascripts/discourse/components/report-dashboard/tile.gjs`; share links in `assets/javascripts/discourse/components/report-dashboard/suspended-items.gjs`; API calls in `assets/javascripts/discourse/lib/report-dashboard-api.js`

**Checkpoint**: Share links work signed out and stop with every form of revocation

---

## Phase 8: User Story 6 - Embed a tile in the intranet (Priority: P5)

**Goal**: A manager turns on embedding for a tile and gets a snippet with a secret code that displays only on hosts in the site's Embedding list.

**Independent Test**: quickstart.md scenario 6 steps 5–9.

### Tests for User Story 6 ⚠️

- [X] T130 [P] [US6] `spec/services/dashboards/set_tile_embedding_spec.rb` and `spec/models/discourse_data_explorer/tile_embed_spec.rb` (needs a host, acknowledgement, group-shared active tile; enabling twice returns the same embed; off then on gives a new code and the old one is dead)
- [X] T131 [P] [US6] Request specs `spec/requests/dashboards/tile_embeds_controller_spec.rb` (Embedding section of `contracts/http-api.md`) and `spec/requests/dashboards/public/embedded_tiles_spec.rb` (`contracts/public-pages.md` Embedded tile: no `X-Frame-Options`, `frame-ancestors` equals exactly the embedding hosts regardless of `embed_any_origin` and `content_security_policy_frame_ancestors`, neutral page with no hosts, `scheme` handling, no CSV link, "Open in Discourse" only with a member's session, `Referer` never consulted)
- [X] T132 [US6] Extend `spec/requests/dashboards/revocation_spec.rb` with the embed surface

### Implementation for User Story 6

- [X] T133 [P] [US6] Migration `db/migrate/<ts>_create_data_explorer_tile_embeds.rb` for data-model.md `TileEmbed.tile_id`, `TileEmbed.code_nonce`, `TileEmbed.code_digest`, `TileEmbed.created_by_id`, `TileEmbed.suspended_at`, with the indexes listed there
- [X] T134 [US6] Model `app/models/discourse_data_explorer/tile_embed.rb` (includes `Suspendable`; data-model.md `TileEmbed.tile_id`, `TileEmbed.code_nonce`, `TileEmbed.code_digest`, `TileEmbed.created_by_id`, `TileEmbed.suspended_at`): `url`, `snippet` (the iframe of `contracts/public-pages.md`), `servable?`; add `has_one :embed` with dependent delete to `app/models/discourse_data_explorer/dashboard_tile.rb`; fabricator in `spec/fabricators/tile_embed_fabricator.rb`
- [X] T135 [P] [US6] Service `app/services/discourse_data_explorer/dashboards/set_tile_embedding.rb`: manager policy; enable per data-model.md TileEmbed "Create rules" (idempotent when already on); disable deletes the row; logs `embedding_enabled` / `embedding_disabled` (FR-045, FR-046)
- [X] T136 [P] [US6] Serializer `app/serializers/discourse_data_explorer/tile_embed_serializer.rb` and controller `app/controllers/discourse_data_explorer/tile_embeds_controller.rb` (`show`, `update` 200 / 204, `reinstate`); set `embedding_available` in `app/serializers/discourse_data_explorer/dashboard_serializer.rb` from `EmbeddableHost`
- [X] T137 [US6] Public controller `app/controllers/discourse_data_explorer/public/embedded_tiles_controller.rb`: lookup by code, neutral page when no host is listed, remove `X-Frame-Options`, set its own `Content-Security-Policy: frame-ancestors` from `EmbeddableHost.cached_frame_ancestor_urls`, `scheme` class, render `app/views/discourse_data_explorer/public/tile.html.erb` without the CSV link, "Open in Discourse" only for a session of a current group member (R8, FR-047, FR-048)
- [X] T138 [US6] Story wiring: embed and `/reports/embed/:code` routes in `config/routes.rb`; embedding strings (acknowledgement stating the address is readable by anyone who obtains it, "an admin must list a host first") in `config/locales/client.en.yml` and `config/locales/server.en.yml`; light / dark scheme rules in `assets/stylesheets/report-dashboard-public.scss`
- [X] T139 [US6] Embedding section in `assets/javascripts/discourse/components/report-dashboard/modal/sharing.gjs` (toggle with acknowledgement, copyable snippet, disabled with an explanation when `embedding_available` is false or the tile is not shareable, reinstate); embeds in `assets/javascripts/discourse/components/report-dashboard/suspended-items.gjs`; API calls in `assets/javascripts/discourse/lib/report-dashboard-api.js`

**Checkpoint**: Embeds display on listed hosts only and die when turned off

---

## Phase 9: User Story 7 - Move a dashboard between sites (Priority: P6)

**Goal**: Export a dashboard to `<group>.dcdashboard.json`; import it elsewhere. A non-admin import never creates, shares or runs SQL — unmatched reports become proposals an admin approves or rejects.

**Independent Test**: quickstart.md scenario 7.

### Tests for User Story 7 ⚠️

- [X] T140 [P] [US7] `spec/lib/dashboards/dashboard_file_spec.rb`: every field rule and every failure rule name of `contracts/dashboard-file.md` and the import section of `contracts/http-api.md` (`too_large`, `malformed`, `unsupported_version`, `unknown_key` at any level, `too_many_tiles`, `unknown_visualization`, `unknown_size`, `title_too_long`, `invalid_report`, `per_viewer_parameter`, `invalid_params`), SQL normalisation for matching, export content exclusions
- [X] T141 [P] [US7] `spec/services/dashboards/export_dashboard_spec.rb`, `preview_import_spec.rb`, `import_dashboard_spec.rb` (same folder): the four importer / match rows of `contracts/dashboard-file.md`; for a non-admin assert with `DataExplorer.run_query` stubbed to raise that no `Query` or `QueryGroup` row is created or changed (SC-008); all-or-nothing; replacement removes tiles, links, embeds and all subscriptions; proposals deduplicated; digest mismatch
- [X] T142 [P] [US7] `spec/services/dashboards/approve_report_proposal_spec.rb`, `spec/services/dashboards/reject_report_proposal_spec.rb`, `spec/models/discourse_data_explorer/report_proposal_spec.rb`, `spec/jobs/regular/data_explorer_notify_report_proposals_spec.rb` (admin-only policy, report owned by the approver with tag `imported-dashboard` and shared with the group, identical report shared meanwhile is attached instead, params re-validated, already decided → failure, notification contains no SQL)
- [X] T143 [P] [US7] Request specs: export / preview / import in `spec/requests/dashboards/dashboards_controller_spec.rb` (file name header, `409` on digest mismatch, `422` without `confirm`, admin preview includes SQL) and `spec/requests/dashboards/report_proposals_controller_spec.rb` (non-admin `404`, `422` when already decided)
- [X] T144 [US7] Extend `spec/system/report_dashboard_spec.rb` (import confirmation listing ready / waiting tiles and removals) and add `spec/system/admin_report_proposals_spec.rb` (admin sees full SQL as plain text, approves, tile activates)

### Implementation for User Story 7

- [X] T145 [P] [US7] Migration `db/migrate/<ts>_create_data_explorer_report_proposals.rb` for data-model.md `ReportProposal.group_id`, `ReportProposal.proposed_by_id`, `ReportProposal.name`, `ReportProposal.description`, `ReportProposal.sql`, `ReportProposal.sql_digest`, `ReportProposal.status`, `ReportProposal.decided_by_id`, `ReportProposal.decided_at`, `ReportProposal.query_id`, with the index listed there
- [X] T146 [US7] Model `app/models/discourse_data_explorer/report_proposal.rb` with the enum, length limits, immutability and pending de-duplication of data-model.md `ReportProposal.name`, `ReportProposal.description`, `ReportProposal.sql`, `ReportProposal.sql_digest`, `ReportProposal.status`, `ReportProposal.decided_by_id`, `ReportProposal.decided_at`, `ReportProposal.query_id`, `ReportProposal.group_id`, `ReportProposal.proposed_by_id`; `has_many :tiles`; add `belongs_to :report_proposal, optional: true` (data-model.md `DashboardTile.report_proposal_id`) and the `waiting_for_report` params validation to `app/models/discourse_data_explorer/dashboard_tile.rb`; fabricator in `spec/fabricators/report_proposal_fabricator.rb`
- [X] T147 [P] [US7] `lib/discourse_data_explorer/dashboards/dashboard_file.rb`: `build(dashboard, audience)` (version 1; tiles the exporter may see in order; leaves out restricted, waiting and declined tiles; nothing about links, embeds, subscriptions, people or the group) and `parse(io)` (size, JSON, strict keys, per-tile rules, declarations re-derived from SQL with `Parameter.create_from_sql` — never executed —, `TileParams`), `normalize_sql`, `digest`; errors carry `rule` and `tile_index` (R15, `contracts/dashboard-file.md`)
- [X] T148 [P] [US7] Service `app/services/discourse_data_explorer/dashboards/export_dashboard.rb` (manager policy, logs `dashboard_exported`)
- [X] T149 [US7] Service `app/services/discourse_data_explorer/dashboards/preview_import.rb`: no writes; resolves each tile — non-admin: only among `Query.for_group(group)` by name + normalised SQL; admin: site-wide among visible reports — and returns outcomes (`ready`, `waiting_for_admin`, `will_create_report` with SQL for admins), removal counts and the file digest (FR-053, FR-054)
- [X] T150 [US7] Service `app/services/discourse_data_explorer/dashboards/import_dashboard.rb`: requires `confirm` and a matching digest; one transaction; removes existing tiles through `DestroyTile`'s logic and all dashboard subscriptions; creates tiles in file order; non-admin unmatched → `ReportProposal` + tile `waiting_for_report`, with no call to `CreateQuery`, `AddQueryGroups` or `run_query`; admin unmatched → `CreateQuery.call` with the admin's guardian, tag `imported-dashboard` and the group; admin site-wide match not yet shared → `AddQueryGroups.call`; enqueues refreshes and the notify job; logs `dashboard_imported` and `report_proposal_created` (FR-055, FR-057, FR-058, design note 5)
- [X] T151 [P] [US7] Services `app/services/discourse_data_explorer/dashboards/approve_report_proposal.rb` (policy `guardian.is_admin?`; re-validate waiting tiles' params; attach an identical report already shared with the group or create one through `CreateQuery.call`; activate tiles and enqueue refreshes; set data-model.md `ReportProposal.status`, `ReportProposal.decided_by_id`, `ReportProposal.decided_at`, `ReportProposal.query_id`; log `report_proposal_approved`) and `app/services/discourse_data_explorer/dashboards/reject_report_proposal.rb` (tiles → `declined`, log `report_proposal_rejected`)
- [X] T152 [P] [US7] Regular job `app/jobs/regular/data_explorer_notify_report_proposals.rb`: one personal message from the system user to the admins group per import that created proposals, with report names as plain text and a link to the proposals page, no SQL (R15)
- [X] T153 [US7] Add `export`, `import_preview` and `import` to `app/controllers/discourse_data_explorer/dashboards_controller.rb` (attachment file name `<group>.dcdashboard.json`, multipart upload, `409` / `422` / `200` per `contracts/http-api.md`)
- [X] T154 [P] [US7] Serializer `app/serializers/discourse_data_explorer/report_proposal_serializer.rb` and admin-only controller `app/controllers/discourse_data_explorer/report_proposals_controller.rb` (`index` with `status` filter, `approve` 200, `reject` 204, non-admins `404`)
- [X] T155 [US7] Story wiring: export / import routes in `config/routes.rb` and the proposal routes inside the plugin's admin routes (`DiscourseDataExplorer::Engine.routes`); strings for export, the import confirmation, every failure rule, waiting / declined tiles, the proposals page and the admin notification in `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T156 [P] [US7] Modal `assets/javascripts/discourse/components/report-dashboard/modal/import.gjs` (file pick → preview list with per-tile outcome, the SQL of reports an admin import will create, and the removal counts → confirm; failure shows the rule and tile) and Export / Import actions for managers on `assets/javascripts/discourse/templates/group/reports/dashboard.gjs`; API calls in `assets/javascripts/discourse/lib/report-dashboard-api.js`
- [X] T157 [P] [US7] Admin page for proposed reports under the existing explorer admin page: route entry in `assets/javascripts/discourse/explorer-route-map.js`, route `assets/javascripts/discourse/routes/admin-plugins/show/explorer/proposals.js`, template `admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/proposals.gjs` (name, description, full SQL in the existing `code-view` component as text, proposer, group, waiting tiles, Approve / Reject), and a tab or link to it from `admin/assets/javascripts/admin/templates/admin-plugins/show/explorer.gjs`

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span the stories

- [X] T158 [P] Add a short "Report dashboards" section (what it is, the three settings, where the design lives) to `README.md`
- [X] T159 [P] Confirm FR-061: run `bin/rspec plugins/discourse-data-explorer/spec/automation plugins/discourse-data-explorer/spec/report_generator_spec.rb` unchanged and green; `lib/discourse_data_explorer/report_generator.rb` must have no diff
- [X] T160 Completeness check of `lib/discourse_data_explorer/dashboards/activity_log.rb` against FR-059: one spec example per listed event in `spec/lib/dashboards/activity_log_spec.rb`, each asserting the acting person and that no secret code or full external address is stored
- [X] T161 Security pass over `app/controllers/discourse_data_explorer/public/` and `app/views/discourse_data_explorer/public/`: no `raw` / `html_safe` on result, title or file text; codes absent from logs; neutral responses identical in status, body and headers; no `run_query` reachable from any GET; no endpoint accepts SQL or group-sharing input except the import upload (design notes 2, 3, 5); fix anything found and add the missing example to the matching request spec
- [X] T162 Measure SC-001 as quickstart.md "Measuring the success criteria" describes (12 tiles incl. card columns, 100 requests); if p95 ≥ 400 ms, batch card lookups per class across the dashboard's tiles in `lib/discourse_data_explorer/dashboards/card_builder.rb` (R3 "Cost")
- [X] T163 Confirm `git diff --stat` touches nothing outside `plugins/discourse-data-explorer/` and `specs/`, and nothing under the JSON:API Kit paths in `CODEOWNERS`; `app/resources/discourse_data_explorer/query_resource.rb` and the Kit-backed controllers have no diff
- [X] T164 Run quickstart.md end to end (scenarios 1–8) on a development site and the full automated checks listed there (`bin/rspec plugins/discourse-data-explorer/spec`, `bin/qunit plugins/discourse-data-explorer/test/javascripts`)
- [X] T165 Run `bin/lint --fix` on every file changed under `plugins/discourse-data-explorer/` and resolve what it reports

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational. Everything else depends on US1 (tiles, `TileAccess`, `TilePresenter`, the dashboard page)
- **US2 (Phase 4)**: Depends on US1. Must be complete before US4, US5 and US6, whose item models include `Suspendable`
- **US3 (Phase 5)**: Depends on US1; independent of US2 except for extending the revocation matrix (T081 needs T064)
- **US4 (Phase 6)**: Depends on US3 and US2
- **US5 (Phase 7)**: Depends on US1, US2 and on `SecretCode` (T084) and the public base controller, layout and neutral views (T096, T097) from US3. If US5 is scheduled before US3, pull T084, T096 and T097 forward
- **US6 (Phase 8)**: Depends on US5 (shared public tile view T127 and the Sharing modal T129)
- **US7 (Phase 9)**: Depends on US1 only for a dashboard with tiles; its replacement step removes whatever link, embed and subscription models exist at that point
- **Polish (Phase 10)**: Depends on all stories that are being shipped

### User Story Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┬─► US5 ─► US6
                              │        └─► US4
                              ├─► US3 ─┴──(US4, US5 need T084/T096/T097)
                              └─► US7
```

Every story after US1 extends shipped stories only by adding files or adding to the designated extension points (revocation matrix, `Suspendable` registry, clean-up job, Sharing modal, suspended-items list); none changes behaviour a shipped story's tests cover.

### Within Each User Story

- Tests first, failing, then implementation
- Migrations → models and fabricators → libs → services → jobs → serializers and controllers → story wiring (routes, `plugin.rb`, strings) → frontend
- The story wiring task comes after the controllers it routes to and before frontend work that needs the endpoints
- Tasks naming the same file are sequential even when in different stories

### Parallel Opportunities

- Phase 2: T005–T010 and T013–T016 are independent files
- US1: all test tasks T018–T027; migrations and models T029–T033; libs T034–T037; services T044–T049; controllers T052–T053; components T058–T063
- US3: T082–T088 (migrations, libs, models, fabricators); T090–T092; frontend T100–T101 alongside server work once T099 lands
- US4: T108–T111 and T113
- US5: T122, T124–T126 and T129
- US7: T145, T147, T148 at the start; T151, T152, T154, T156, T157 after T146 and T150
- After US2 and US3 are done, US4, US5 and US7 can be staffed in parallel; they share only the four wiring files and `report-dashboard-api.js`, which are edited by one task per story

---

## Parallel Example: User Story 1

```bash
# Tests for US1, all in different files:
Task: "tile_params_spec.rb — T018"
Task: "tile_access_spec.rb — T019"
Task: "card_builder_spec.rb + stored_result_set_spec.rb — T020"
Task: "tile_refresher_spec.rb + refresh_budget_spec.rb — T021"
Task: "tile_presenter_spec.rb — T022"

# Schema and models:
Task: "Migration data_explorer_dashboard_tiles — T029"
Task: "Migration data_explorer_tile_results — T030"

# Services once T039–T041 exist:
Task: "create_tile.rb — T044"
Task: "update_tile.rb — T045"
Task: "destroy_tile.rb — T046"
Task: "save_layout.rb — T047"
Task: "request_tile_refresh.rb — T048"
Task: "set_report_manager.rb — T049"

# Components once T055–T057 exist:
Task: "grid.gjs — T058"
Task: "tile.gjs + tile-state.gjs — T059"
Task: "tile-body.gjs + number-tile.gjs — T060"
Task: "modal/tile-form.gjs — T061"
```

## Parallel Example: User Story 3

```bash
Task: "Migration data_explorer_subscriptions — T082"
Task: "Migration data_explorer_subscription_recipients — T083"
Task: "secret_code.rb — T084"
Task: "schedule.rb — T085"
```

## Parallel Example: User Story 7

```bash
Task: "Migration data_explorer_report_proposals — T145"
Task: "dashboard_file.rb — T147"
Task: "export_dashboard.rb — T148"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

US1 and US2 are both P1 and the plan ships them together (design note 8): US1 alone already stores report results, so the revocation guarantee has to be there from the first release.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. Complete Phase 4: User Story 2
5. **STOP and VALIDATE**: quickstart.md scenarios 1, 2, 3 (dashboard parts) and 8; the three request-spec matrices green
6. Enable `data_explorer_dashboards_enabled` on a design-partner site if ready

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 → dashboards with live revocation (MVP)
3. US3 → self-subscriptions by personal message
4. US4 → team subscriptions and external email (first data leaving the forum; D3–D5 should be confirmed before release)
5. US5 → share links
6. US6 → embeds (D6 should be confirmed before release)
7. US7 → export / import (D1, D2 and research.md "Needs confirmation" item 1 should be confirmed before release)
8. Each slice extends the revocation matrix before it ships

### Parallel Team Strategy

1. Whole team: Setup + Foundational, then US1
2. Then: Developer A — US2; Developer B — US3; Developer C — US7
3. Then: Developer A — US5 → US6; Developer B — US4

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Field constraints (lengths, nullability, enum values, indexes) are not repeated here: data-model.md is the source, and each implementing task cites the `Entity.field` entries it covers
- Decisions made while generating these tasks, since nobody was available to ask:
  1. **Tests are included** (see the Tests line at the top).
  2. **Nine tables, nine migrations.** plan.md says "eight new plugin tables" and "one migration per table (8)", but data-model.md and the plan's own model list define nine. The tasks follow data-model.md.
  3. **US2 is split by surface.** Its phase delivers tile-level revocation and the suspension framework; the checks for subscriptions, share links and embeds are tasks inside US3–US6 (T081, T105, T121, T132) because those surfaces do not exist earlier.
  4. **`SecretCode` and the public-page base live in US3**, the first story that needs them (the manage link), rather than in Foundational, so the MVP ships no unauthenticated endpoint.
  5. **Three files not named in plan.md's structure** are added: `dashboard_base_controller.rb` (T012, one place for the gate and the 404 rule), `concerns/discourse_data_explorer/suspendable.rb` (T067, so reconcile and the suspended list need no per-type code) and `dashboards/bounce_handler.rb` (T113, keeps `plugin.rb` thin).
  6. **API state names**: `TileAccess` returns `failed_stale` (R4) while `contracts/http-api.md` lists `failed`; T041 defines the mapping.
- Still awaiting stakeholder confirmation and **not** resolved by these tasks: spec decisions D1–D9 and the five items under research.md "Needs confirmation". The tasks implement the spec and plan as written.
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Decisions and deviations recorded during implementation, since nobody was available to ask:
  1. **Admin proposals page (T157)** is a sibling route `explorer-proposals` (`routes/admin-plugins/show/explorer-proposals.js`, `templates/admin-plugins/show/explorer-proposals.gjs`) linked from the explorer admin page, not files nested under `explorer/`, because the existing `explorer` route has no outlet for children.
  2. **Spec file names**: export / import request examples are in `spec/requests/dashboards/dashboard_import_export_spec.rb`; the sharing, import and proposals system specs are in `spec/system/report_dashboard_sharing_spec.rb`, `report_dashboard_import_spec.rb` and `admin_report_proposals_spec.rb` rather than one `report_dashboard_spec.rb`.
  3. **Public stylesheet** is plain CSS served by `Public::AssetsController` at `/reports/assets/public.css`, so public pages load no forum asset pipeline and no script.
  4. **Secret codes in logs (T161)**: `code` is filtered from logged parameters. The request-path line written by the core request logger still contains the path; removing it needs a core change and was left out of scope (T163).
  5. **Migration timestamps** are hand-written (`20261225230101`–`09`) to fix the creation order of the nine tables.
  6. **Cleanup job** clears the rows of a result that has been failing for more than 24 hours but keeps the result record and its error, so the tile still explains why it is empty.
  7. **Anonymous requests** to the group dashboard endpoints get 404, the same as a non-member, so the existence of a dashboard is not disclosed.
  8. **Matrix specs** (`feature_off_spec.rb`, `no_execution_on_read_spec.rb`) walk the route set inside one aggregated example per kind, as the repository's lint rule forbids generating examples in a loop; a route added later is still covered automatically.
  9. **T162**: measured in the test environment with 12 table tiles of 30 rows with topic, user and category card columns, 100 signed-in requests: p50 142 ms, p95 182 ms. Below the 400 ms target, so card lookups were not batched across tiles. Not measured on production-sized data.
  10. **T164**: the automated checks were run (`bin/rspec plugins/discourse-data-explorer/spec`, `bin/qunit plugins/discourse-data-explorer/test/javascripts`). The quickstart scenarios were exercised through the system and request specs, not by hand on a development site; SC-004 and SC-005 were not load-tested.
  11. **Known limits**: a personal-message delivery attaches the CSV only when `csv` is an authorized upload extension; the 409 response for a changed tile definition carries no `rule` key.
