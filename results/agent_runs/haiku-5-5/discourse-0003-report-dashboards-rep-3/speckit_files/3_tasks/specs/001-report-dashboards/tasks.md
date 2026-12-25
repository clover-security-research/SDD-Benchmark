# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for tests by name, but plan.md (Testing, Implementation Sequencing) and quickstart.md (Automated checks) require RSpec and QUnit coverage for each area. See Notes, decision 1.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Include exact file paths in descriptions
- Constrained fields are cited as `data-model.md` `Entity.field`. Do not copy their constraints into the task.

## Path Conventions

- Plugin root: `plugins/discourse-data-explorer/` (every path in a task is written out in full)
- Core files: `app/models/group_history.rb`, `config/locales/server.en.yml`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and test scaffolding that every later phase uses

- [ ] T001 Add the four site settings to `plugins/discourse-data-explorer/config/settings.yml`: `data_explorer_dashboards_enabled` (bool, default off, client-visible), `data_explorer_dashboard_max_tiles` (default 24), `data_explorer_subscription_max_external_recipients` (default 10), `data_explorer_dashboard_refresh_budget` (default 200, hidden). Bounds and defaults per the `data-model.md` Site settings table.
- [ ] T002 [P] Create shared RSpec fabricators in `plugins/discourse-data-explorer/spec/fabricators/dashboard_fabricator.rb` for dashboard, tile, tile result, report manager, share link, subscription, recipient and delivery, used by all later specs
- [ ] T003 [P] Create `plugins/discourse-data-explorer/assets/stylesheets/dashboard.scss` with the BEM block skeleton (`dashboard`, `dashboard-tile`) and confirm the plugin's stylesheet loading picks it up

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the access rule, refresh budget, and the refresh pipeline. Every surface reads stored results through `TileAccess`, so this phase must complete before any user story.

**CRITICAL**: No user story work can begin until this phase is complete

### Migrations (all new tables; follow `.skills/discourse-migration`)

- [ ] T004 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboards.rb` for `data_explorer_dashboards` with a unique index on `group_id` (`data-model.md` `Dashboard.group_id`)
- [ ] T005 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboard_tiles.rb` with indexes on `(dashboard_id, position)`, `query_id` and `creator_id`. Columns per `data-model.md` `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.position`, `DashboardTile.saved_params`, `DashboardTile.allow_embedding`, `DashboardTile.suspended_at`
- [ ] T006 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_tile_results.rb` with a unique index on `tile_id` (`data-model.md` `DashboardTileResult.payload`, `DashboardTileResult.refreshed_at`, `DashboardTileResult.failed_at`, `DashboardTileResult.failure_reason`)
- [ ] T007 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_report_managers.rb` with a unique index on `(group_id, user_id)` and an index on `user_id` (`data-model.md` `ReportManager`)
- [ ] T008 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_share_links.rb` with a unique index on `token` and indexes on `tile_id` and `creator_id` (`data-model.md` `ShareLink.token`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.view_count`)
- [ ] T009 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_dashboard_subscriptions.rb` with indexes on `dashboard_id`, `tile_id` and `creator_id` (`data-model.md` `DashboardSubscription.tile_id`, `DashboardSubscription.skip_when_empty`)
- [ ] T010 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_subscription_recipients.rb` with the check constraint that exactly one of `user_id` and `email` is set, the two partial unique indexes, the partial index on `next_delivery_at`, a unique `manage_token` index and an index on `sponsor_user_id` (`data-model.md` `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.sponsor_user_id`, `SubscriptionRecipient.manage_token`, `SubscriptionRecipient.next_delivery_at`)
- [ ] T011 [P] Create migration `plugins/discourse-data-explorer/db/migrate/<timestamp>_create_data_explorer_subscription_deliveries.rb` with a unique index on `(recipient_id, scheduled_for)` (`data-model.md` `SubscriptionDelivery.scheduled_for`)

### Models

- [ ] T012 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb` with get-or-create that catches `RecordNotUnique` and re-reads (research C9). Cite `data-model.md` `Dashboard.group_id`
- [ ] T013 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb` with enums for visualization and size, and validations for title. Cite `data-model.md` `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.saved_params`, `DashboardTile.allow_embedding`, `DashboardTile.position`
- [ ] T014 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_result.rb` with the 500 KB payload cap and the failure reason length. Cite `data-model.md` `DashboardTileResult.payload`, `DashboardTileResult.failure_reason`
- [ ] T015 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_manager.rb`. Cite `data-model.md` `ReportManager` (rules and unique key)
- [ ] T016 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/share_link.rb` that generates a 32-byte URL-safe token on create, and predicates for expired and revoked. Cite `data-model.md` `ShareLink.token`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.view_count`
- [ ] T017 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb`. Cite `data-model.md` `DashboardSubscription.tile_id`, `DashboardSubscription.skip_when_empty`
- [ ] T018 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription_recipient.rb` with enums for `added_via`, `format` and `frequency`, a generated `manage_token` set once and never regenerated, lower-cased email, and exclusion from serializers. Cite `data-model.md` `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.sponsor_user_id`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.format`, `SubscriptionRecipient.frequency`, `SubscriptionRecipient.deliver_time`, `SubscriptionRecipient.time_zone`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.unsubscribed_at`, `SubscriptionRecipient.undeliverable_at`, `SubscriptionRecipient.manage_token`
- [ ] T019 [P] Create `plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription_delivery.rb` with the outcome enum. Cite `data-model.md` `SubscriptionDelivery.outcome`, `SubscriptionDelivery.error`
- [ ] T020 [P] Append nine values to `app/models/group_history.rb` after `remove_user_as_group_owner: 5` (`dashboard_tile_created: 6` through `dashboard_imported: 14`), per `data-model.md` Core change. Add the matching labels to `config/locales/server.en.yml` only if group history labels are displayed. Comments describe the mechanism, not the feature.

### Shared rules and gate

- [ ] T021 Add guardian helpers in `plugins/discourse-data-explorer/plugin.rb` following the `user_can_access_query?` pattern: `can_view_dashboard?(group)` (member or admin), `can_manage_dashboard?(group)` (owner, report manager row, or admin), and a dashboards-enabled check. Use `user.guardian` shorthand (CLAUDE.md)
- [ ] T022 Add a shared controller concern in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/` that returns 404 for every dashboard, share, embed and manage request when `data_explorer_dashboards_enabled` is off (FR-043)
- [ ] T023 [P] Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/refresh_budget.rb`: a Redis counter per site per 15-minute window, shared by manual and scheduled refresh, capped by `data_explorer_dashboard_refresh_budget` (research R7)
- [ ] T024 Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_access.rb`, the single access rule with audiences `:viewer`, `:share`, `:embed` and `:delivery`, evaluated in the order of research R4 rules 1 to 7. Every surface calls it at request or delivery time. Background jobs must not be the enforcement point
- [ ] T025 [P] Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/saved_params.rb` with `SavedParams.validate!` that checks required, type and list values against the report's declared parameters. Refusals return `{ parameter:, message: }` so the message names the parameter. Shared by tile save (US2) and import (US6). Cite `data-model.md` Validation rules table
- [ ] T026 [P] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/tile_access_spec.rb` covering the matrix for FR-010 to FR-014: suspended tile, hidden report, report in no group with an admin creator, creator without access, viewer outside the group, revoked or expired share link, embed with the flag off, and restoration after each case
- [ ] T027 [P] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/refresh_budget_spec.rb` for the per-window cap and the window reset
- [ ] T028 [P] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/saved_params_spec.rb` for missing required values, wrong type, value outside list values, and the parameter name in the refusal
- [ ] T029 Spike the JSON:API Kit against the dashboard resource (research R2, open item T0). Do not change `lib/json_api_kit/` (owned by `@Flink` per CODEOWNERS). If the Kit cannot express an endpoint, use a plain controller for that endpoint and ask the engineer to contact `@discourse/dev-xp`. Record the outcome in `specs/001-report-dashboards/research.md` under R2

### Refresh pipeline (shared by every surface)

- [ ] T030 Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb` (`Service::Base`). It runs `QueryRunner.run` with `current_user:` set to the tile's creator. A suspended or inaccessible tile is not run. On success it replaces `payload`, sets `refreshed_at` and `attempted_at`, and clears `failed_at`. On failure it keeps the previous `payload` and `refreshed_at`, and sets `failed_at` and `failure_reason`. A result over the cap is recorded as a failed refresh. Cite `data-model.md` `DashboardTileResult.payload`, `DashboardTileResult.refreshed_at`, `DashboardTileResult.attempted_at`, `DashboardTileResult.failed_at`, `DashboardTileResult.failure_reason`
- [ ] T031 [P] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/refresh_tile_spec.rb` covering refresh as creator, failure keeping the previous result, timeout handling, the payload cap, and no run for a suspended tile
- [ ] T032 Create regular job `plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb` that calls `RefreshTile` for one tile
- [ ] T033 Create scheduled job `plugins/discourse-data-explorer/app/jobs/scheduled/refresh_dashboard_tiles.rb` that runs every 5 minutes. It selects active tiles that have never been refreshed or whose `refreshed_at` is over 15 minutes old, oldest first, and enqueues up to 67 per run after consuming budget. It is a no-op when the setting is off
- [ ] T034 [P] Create `plugins/discourse-data-explorer/spec/jobs/scheduled/refresh_dashboard_tiles_spec.rb` covering the 67-per-run cap, oldest-first order, the 200-per-window budget, and the setting-off no-op

**Checkpoint**: Foundation ready. Access rule, schema, budget and refresh pipeline are tested. User story work can now start in parallel.

---

## Phase 3: User Story 1 - See the group's reports at a glance (Priority: P1) 🎯 MVP

**Goal**: Group > Reports opens on a Dashboard tab of stored tile results. The page runs no report.

**Independent Test**: Create a group with reports and 12 tiles that have stored results. Open the dashboard as a member. All 12 tiles show their stored result with a "Refreshed N min ago" label, no report runs, and a non-member is refused.

### Decision and API

- [ ] T035 [US1] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/load_dashboard.rb` (`Service::Base`). It get-or-creates the dashboard, loads tiles with fixed-count preloads (tile, query, creator, result), filters with `TileAccess` `:viewer`, and sets `availability` (`available`, `report_unavailable`, `needs_manager`, `not_refreshed`). It never calls `QueryRunner`. Cite `data-model.md` `DashboardTileResult.refreshed_at`, `DashboardTile.position`
- [ ] T036 [US1] Create `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb` with `show`. Return 403 for non-members in the same body the group Reports endpoints return (confirm against `group_reports_index`). Cap `result.rows` at 100 and set `truncated`. Contract: `contracts/dashboard-api.md` `GET /data-explorer/groups/:group_id/dashboard`
- [ ] T037 [US1] Add `GET /data-explorer/groups/:group_id/dashboard` to `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T038 [US1] Create `plugins/discourse-data-explorer/spec/requests/dashboard_show_spec.rb`: 12 tiles with results return 200; a never-refreshed tile returns `result: null`; a non-member gets the group Reports refusal; the setting off returns 404; zero calls to `QueryRunner` or `DataExplorer.run_query` (SC-002); query count is the same for 1 and 12 tiles; denied tiles are omitted with no count returned
- [ ] T039 [US1] Update the dashboard `Fields` interface and its type test in `plugins/discourse-data-explorer/assets/javascripts/discourse/model-types.ts` to match the `show` response (CLAUDE.md, "Model types follow the server")

### Frontend

- [ ] T040 [P] [US1] Create dashboard data builders and schemas in `plugins/discourse-data-explorer/assets/javascripts/discourse/data/dashboard.js`, following the existing `data/builders` and `data/schemas` pattern. If a WarpDrive model is needed, follow `.skills/discourse-warpdrive-models`
- [ ] T041 [P] [US1] Create pure helpers in `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/dashboard-relative-time.js` for "Refreshed N min ago", "Not refreshed yet" and "Refresh failed" with the last-success time, using translatable placeholders. Create `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/dashboard-size-labels.js` for 1×1, 2×1 and 2×2
- [ ] T042 [US1] Create child routes in `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/dashboard.js` (default when the setting is on) and `.../routes/group/reports/list.js` (today's index content, unchanged). Add both to `plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js`. When the setting is off, routes behave exactly as today (FR-043)
- [ ] T043 [US1] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs` with the Dashboard and List tabs built from `d-*` primitives (FR-001). The Dashboard tab is selected by default
- [ ] T044 [US1] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/grid.gjs`: tiles in `position` order, sized by size class, with no per-tile fetch
- [ ] T045 [US1] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile.gjs`. It renders title, table (up to 100 rows), number, bar and line (reusing `data-explorer-chart.gjs`), the existing `result-types/*` cards for related objects (FR-005), the refresh label, and the states "Not refreshed yet", "Refresh failed", "Report no longer available" and "Needs a manager". Escape all values with `{{ }}`. No `innerHTML`
- [ ] T046 [US1] Add BEM styles for `dashboard`, `dashboard-tile` and the size modifiers in `plugins/discourse-data-explorer/assets/stylesheets/dashboard.scss`
- [ ] T047 [P] [US1] Add the dashboard labels and states to `plugins/discourse-data-explorer/config/locales/client.en.yml` (sentence case, placeholders for counts and times)

### Tests

- [ ] T048 [P] [US1] Create `plugins/discourse-data-explorer/test/javascripts/components/dashboard/tile-test.js` and `.../grid-test.js` covering each availability state, each size class and the refresh label
- [ ] T049 [P] [US1] Create `plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-test.js` covering the default tab when on, the List tab still available, and unchanged behaviour when off
- [ ] T050 [P] [US1] Create `plugins/discourse-data-explorer/spec/system/dashboard_view_spec.rb`: a member opens Group > Reports and sees 12 stored tiles, with no report run

**Checkpoint**: User Story 1 works on its own. A member can open the dashboard, and nothing runs on view.

---

## Phase 4: User Story 2 - Report managers arrange the team's dashboard (Priority: P1)

**Goal**: Managers add, edit, resize, rearrange, remove and refresh tiles. Members cannot change the dashboard.

**Independent Test**: As a group owner, add a bar chart tile with a saved parameter, add a tile from another group the manager belongs to, rearrange and remove tiles. Members see the result. A non-manager member gets no controls and a refused request.

### Services

- [ ] T051 [US2] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb` (`Service::Base`). It checks the manager guardian and that the requester can open the report (FR-003, `report_unavailable`). It runs `SavedParams.validate!` (FR-016). Under a row lock on the dashboard it enforces the tile limit from `data_explorer_dashboard_max_tiles`. It sets the creator to the saver, appends `position`, reports a duplicate as a warning (`duplicate_of_position`), enqueues a refresh and writes `dashboard_tile_created`. Cite `data-model.md` `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.saved_params`, `DashboardTile.allow_embedding`, `DashboardTile.position`, `DashboardTile.creator_id`
- [ ] T052 [US2] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb` (`Service::Base`). It runs the same validation as create. Saving sets the creator to the requester and clears `suspended_at`. A change to `allow_embedding` writes `dashboard_embedding_enabled` or `dashboard_embedding_disabled`. It returns 409 if the tile was removed concurrently. Cite `data-model.md` `DashboardTile.suspended_at`, `DashboardTile.allow_embedding`
- [ ] T053 [US2] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_tile.rb` (`Service::Base`). It deletes the tile's result, share links and tile-scoped subscriptions in one transaction, and writes `dashboard_tile_removed`
- [ ] T054 [US2] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/arrange_tiles.rb` (`Service::Base`). It takes a full ordering and sets `position`. It returns 422 unless the list is exactly the dashboard's tile IDs. Cite `data-model.md` `DashboardTile.position`
- [ ] T055 [US2] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile_now.rb` (`Service::Base`). It applies a core `RateLimiter` of one per minute keyed by tile ID (429 `refresh_rate_limited` with `retry_after`). It consumes `RefreshBudget` (429 `refresh_budget_exhausted`). Then it enqueues `RefreshDashboardTile` and returns 202
- [ ] T056 [US2] Build the tile picker source in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb` (or a new `GET` action on it) that returns "This group's reports" and "Your other reports", limited to reports the manager can open through any of their groups (FR-003). The contract does not define this endpoint, so reuse the existing DE query listing if it can filter by group. Otherwise add the action and record the gap in `contracts/dashboard-api.md`

### Controllers and routes

- [ ] T057 [US2] Create `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb`: `POST` create (201, with the tile and `duplicate_of_position` when relevant), `PATCH` update (200), `DELETE` remove (204), `POST .../refresh` (202 or 429). Members get 403. Contract: `contracts/dashboard-api.md` Tiles
- [ ] T058 [US2] Add the layout action `PUT /data-explorer/groups/:group_id/dashboard/layout` to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb` (200 with dashboard, 422 on mismatch)
- [ ] T059 [US2] Add tile and layout routes to `plugins/discourse-data-explorer/config/routes.rb`

### Tests (backend)

- [ ] T060 [P] [US2] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/create_tile_spec.rb` covering validation, the limit of 24 (and a lowered setting), report access, creator assignment and the duplicate warning
- [ ] T061 [P] [US2] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/update_tile_spec.rb` covering creator reassignment, `suspended_at` clearing, embedding log entries and the concurrent-removal 409
- [ ] T062 [P] [US2] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/remove_tile_spec.rb` covering cascade deletion and the `GroupHistory` entry
- [ ] T063 [P] [US2] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/arrange_tiles_spec.rb` covering a full ordering and the 422 mismatch
- [ ] T064 [P] [US2] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/refresh_tile_now_spec.rb` covering the one-per-minute limit, `retry_after`, and the budget refusal
- [ ] T065 [US2] Create `plugins/discourse-data-explorer/spec/requests/dashboard_tiles_spec.rb`. It covers: 201 on create; 422 `parameter_invalid` that names the parameter with nothing saved; 422 `tile_limit_reached` at 24; 403 for members on every write; refresh 202 then 429 with `retry_after`; layout 422 on mismatch; and an admin's SQL edit leaving title, visualization, size and saved parameters unchanged (US2 AC6)

### Frontend

- [ ] T066 [US2] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile-editor.gjs` with FormKit for title (120 characters), visualization, size and saved parameters built from the report's declared parameters. Cite `data-model.md` `DashboardTile.title`
- [ ] T067 [US2] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/tile-picker.gjs` in a `d-modal` with the sections "This group's reports" and "Your other reports". Show the duplicate warning
- [ ] T068 [US2] Add manager controls to `grid.gjs` and `tile.gjs`: Add tile (`d-button`), edit, move, resize, remove, and Refresh now with the rate-limit message. Show nothing when `viewer_can_manage` is false
- [ ] T069 [P] [US2] Create `plugins/discourse-data-explorer/test/javascripts/components/dashboard/tile-editor-test.js` and `.../tile-picker-test.js` covering the parameter error naming, the picker sections and the duplicate warning
- [ ] T070 [P] [US2] Create `plugins/discourse-data-explorer/spec/system/dashboard_manage_spec.rb`: an owner adds a tile with a saved parameter; a non-manager member sees no controls
- [ ] T071 [P] [US2] Add the editor, picker and refresh messages to `plugins/discourse-data-explorer/config/locales/client.en.yml` and the server errors to `plugins/discourse-data-explorer/config/locales/server.en.yml`

**Checkpoint**: User Stories 1 and 2 work. Managers arrange the dashboard, and members read it.

---

## Phase 5: User Story 3 - Taking access away works everywhere at once (Priority: P1)

**Goal**: Removing a report from a group, removing a member, or removing a manager stops the affected tiles at once on the dashboard. The cross-surface check comes in Phase 10, once the other surfaces exist.

**Independent Test**: Set up a tile with a subscription, a share link and an embed. Remove the report from the group or the creator's manager role. Each surface stops serving the tile on the next request, with no further action.

- [ ] T072 [US3] Create scheduled job `plugins/discourse-data-explorer/app/jobs/scheduled/sweep_dashboard_access.rb` (hourly). It sets `suspended_at` where the creator has lost access and clears it where access is restored. The sweep is for the "needs a manager" display only, since `TileAccess` already decides on each read (research R3). Cite `data-model.md` `DashboardTile.suspended_at`
- [ ] T073 [US3] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/prune_removed_member_recipients.rb` (`Service::Base`) and subscribe to `DiscourseEvent :user_removed_from_group` in `plugins/discourse-data-explorer/plugin.rb`. It deletes the removed member's account recipient rows on that group's dashboard subscriptions (FR-027)
- [ ] T074 [US3] Audit the other membership and access removal paths (group owner demotion, `group_users` destroy, report manager row removal, `query_groups` removal) against research R8. Where a path needs recipient cleanup beyond `TileAccess`, handle it. Record the findings in `specs/001-report-dashboards/research.md` under R8
- [ ] T075 [US3] Create `plugins/discourse-data-explorer/spec/requests/dashboard_access_removal_spec.rb` for the dashboard surface. It covers: a report removed from the group is hidden and its result is not served on the next request; a creator who loses manager rights is hidden, and then suspended by the sweep; a current manager's save restores the tile (US3 AC5); a member removed from the group loses access (US3 AC6)
- [ ] T076 [P] [US3] Create `plugins/discourse-data-explorer/spec/jobs/scheduled/sweep_dashboard_access_spec.rb` covering suspension and restoration
- [ ] T077 [P] [US3] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/prune_removed_member_recipients_spec.rb` covering account recipients removed, email-only recipients kept, and other groups' subscriptions untouched

**Checkpoint**: Access removal works for the dashboard surface. Other surfaces are covered as they land.

---

## Phase 6: User Story 4 - Members and managers subscribe to reports (Priority: P2)

**Goal**: Members subscribe to a tile or the dashboard. Managers add members and up to 10 email-only addresses. Recipients manage their delivery through a signed-out link.

**Independent Test**: As a member, subscribe to a tile on a weekday schedule in Table + CSV and confirm the next delivery. As a manager, add two members and two email-only addresses to a monthly subscription. An email-only recipient then uses the manage link to add a colleague, pause and resume.

### Schedule and eligibility

- [ ] T078 [US4] Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/schedule.rb` with the next occurrence for daily, weekdays (Monday to Friday in the recipient's zone), weekly and monthly. Weekly and monthly anchor on the first scheduled day (research C5). A missing day in the month uses the last day. Output is UTC. Cite `data-model.md` `SubscriptionRecipient.frequency`, `SubscriptionRecipient.deliver_time`, `SubscriptionRecipient.time_zone`
- [ ] T079 [P] [US4] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/schedule_spec.rb` covering each frequency, DST transitions, month-end and the weekday rule
- [ ] T080 [US4] Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/recipient_eligibility.rb`: account recipients need admin or group membership plus `TileAccess` `:delivery`. Email-only recipients need the sponsor to still be a manager of the group plus `TileAccess` for the sponsor (research R10). Cite `data-model.md` `SubscriptionRecipient.sponsor_user_id`
- [ ] T081 [P] [US4] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/recipient_eligibility_spec.rb` covering member removed, sponsor loses role, and tile suspended or hidden

### Services

- [ ] T082 [US4] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/subscribe.rb` (`Service::Base`). Any member may subscribe themselves (FR-019). A manager may add the team (FR-020). Scope is a tile or the whole dashboard (`tile_id` null). The recipients copy the subscription defaults. Validate frequency, time, zone and format. Writes `dashboard_subscription_created`. Cite `data-model.md` `DashboardSubscription.tile_id`, `DashboardSubscription.skip_when_empty`, `SubscriptionRecipient.format`, `SubscriptionRecipient.frequency`
- [ ] T083 [US4] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_recipient.rb` (`Service::Base`). It takes a user or an email, under a lock on the subscription. The email-only limit comes from `data_explorer_subscription_max_external_recipients` and returns 422 `recipient_limit_reached`. It lower-cases the email and sets `sponsor_user_id` and `added_via`. A duplicate returns 422. Cite `data-model.md` `SubscriptionRecipient.email`, `SubscriptionRecipient.sponsor_user_id`, `SubscriptionRecipient.added_via`
- [ ] T084 [US4] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_recipient.rb` (`Service::Base`). It updates `format`, schedule and `paused_at`, for the recipient, the sponsor or a manager. It recomputes `next_delivery_at` with `Schedule`. Cite `data-model.md` `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.next_delivery_at`
- [ ] T085 [US4] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_recipient.rb` and `.../remove_subscription.rb` (`Service::Base`). A manager's removal writes `dashboard_subscription_removed`. The removed rows are not logged
- [ ] T086 [US4] Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_renderer.rb`. It builds the PM body, the email body, the CSV attachment (per format) and the **Manage this subscription** footer. It includes one table per tile in dashboard order, up to 100 rows, the refresh time and "Refresh failed" where applicable. The footer link is the same across deliveries. Splits a long body per tile. Escapes all values. Cite `data-model.md` `SubscriptionRecipient.format`
- [ ] T087 [P] [US4] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/delivery_renderer_spec.rb` covering the row cap, dashboard order, CSV per format, the stable link and escaping of titles
- [ ] T088 [US4] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/deliver_recipient.rb` (`Service::Base`). Behaviour:
  - Idempotent on `(recipient_id, scheduled_for)` through `SubscriptionDelivery`.
  - Outcome `skipped_empty` under "Skip when empty", and `skipped_ineligible` through `RecipientEligibility`.
  - Refreshes the tile first when its result is over 15 minutes old.
  - Account holders get a PM from `Discourse.system_user` via `PostCreator` (FR-021).
  - Email-only recipients get `DashboardDeliveryMailer` through `Email::Sender`, recording `email_log_id` (FR-045).
  - Sets `undeliverable_at` from `EmailLog.bounced`.
  - Advances `next_delivery_at` with `Schedule`.
  - Cite `data-model.md` `SubscriptionDelivery.outcome`, `SubscriptionDelivery.error`, `SubscriptionDelivery.scheduled_for`, `SubscriptionRecipient.undeliverable_at`
- [ ] T089 [US4] Create the mailer `plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/dashboard_delivery_mailer.rb` and its view in `plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboard_delivery_mailer/`, with the same content as the PM and the manage link in the footer
- [ ] T090 [US4] Create regular job `plugins/discourse-data-explorer/app/jobs/regular/deliver_subscription_recipient.rb` that calls `DeliverRecipient`
- [ ] T091 [US4] Create scheduled job `plugins/discourse-data-explorer/app/jobs/scheduled/deliver_dashboard_subscriptions.rb` (every 5 minutes). It enqueues each recipient that is due and is neither paused, unsubscribed nor undeliverable. It uses the partial index on `next_delivery_at`

### Controllers and manage page

- [ ] T092 [US4] Create `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` (`GET` list with emails masked for non-managers, `POST` 201, `DELETE` 204) and `.../subscription_recipients_controller.rb` (`POST` 201, `PATCH` 200, `DELETE` 204). Add the routes to `plugins/discourse-data-explorer/config/routes.rb`. Contract: `contracts/dashboard-api.md` Subscriptions
- [ ] T093 [US4] Create `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/subscription_manage_controller.rb`. The GET page never changes state. PATCH returns 200, 404 or 410. POST colleagues returns 201 or 422. Apply a per-IP `RateLimiter` to token writes. Add `Cache-Control: no-store` and `X-Robots-Tag: noindex, nofollow`. Contract: `contracts/public-pages.md` Manage page
- [ ] T094 [US4] Decide and record in `specs/001-report-dashboards/research.md` (R11) how token-bearing manage actions handle CSRF. These requests have no session, so the approach must not depend on one. Apply it in `subscription_manage_controller.rb`
- [ ] T095 [US4] Create `plugins/discourse-data-explorer/app/views/discourse_data_explorer/subscription_manage/show.html.erb` with the schedule in the recipient's zone and forms for pause or resume, format, time and zone, unsubscribe, and add a colleague (showing the remaining count). Escape all values

### Frontend

- [ ] T096 [US4] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/subscribe-modal.gjs` (FormKit: frequency, time, zone, format, skip when empty) in a `d-modal`
- [ ] T097 [US4] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/recipients.gjs` for managers: add group members, add email-only addresses with the remaining count, and show undeliverable entries
- [ ] T098 [US4] Add a subscriptions list to the dashboard page, visible to the viewer and to managers
- [ ] T099 [US4] Update the subscription and recipient `Fields` interfaces and their type tests in `plugins/discourse-data-explorer/assets/javascripts/discourse/model-types.ts` (CLAUDE.md, "Model types follow the server")

### Tests

- [ ] T100 [P] [US4] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/subscribe_spec.rb`, `add_recipient_spec.rb`, `update_recipient_spec.rb` and `remove_recipient_spec.rb` covering scope, the 10-address limit, the 11th refused with the limit named, and self versus manager rules
- [ ] T101 [P] [US4] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/deliver_recipient_spec.rb` covering idempotency, skip when empty, ineligible skipping, PM versus email, the stale-result refresh and bounce detection
- [ ] T102 [P] [US4] Create `plugins/discourse-data-explorer/spec/jobs/scheduled/deliver_dashboard_subscriptions_spec.rb` and `.../regular/deliver_subscription_recipient_spec.rb`
- [ ] T103 [P] [US4] Create `plugins/discourse-data-explorer/spec/requests/subscription_manage_spec.rb`. It covers: GET changes no state; unknown token 404; removed recipient 410 with no controls; unsubscribed message; PATCH; colleague added with 201 and no token returned; colleague limit 422; the same link after a later delivery; and no-store and noindex headers
- [ ] T104 [P] [US4] Create `plugins/discourse-data-explorer/test/javascripts/components/dashboard/subscribe-modal-test.js` and `.../recipients-test.js`
- [ ] T105 [P] [US4] Create `plugins/discourse-data-explorer/spec/system/dashboard_subscription_spec.rb`: a member subscribes with a weekday schedule; a manager adds recipients
- [ ] T106 [P] [US4] Add subscription, recipient, delivery and manage page strings to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: User Story 4 works. Subscriptions deliver to account holders and email-only recipients, and the manage page works without sign-in.

---

## Phase 7: User Story 5 - Share a tile with people outside the forum (Priority: P2)

**Goal**: A manager creates a share link for a tile. A signed-out visitor sees the tile result and can download a CSV.

**Independent Test**: Create a share link with a 30-day expiry, open it signed out, download the CSV, rename the tile and confirm the link still shows it. Revoke the link and confirm the page stops showing the result.

- [ ] T107 [US5] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_share_link.rb` (`Service::Base`). Expiry is 7, 30 or 90 days (default 90), or never. Other values return 422 `share_expiry_invalid`. Writes `dashboard_share_link_created`. Cite `data-model.md` `ShareLink.expires_at`, `ShareLink.token`
- [ ] T108 [US5] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/revoke_share_link.rb` (`Service::Base`). Sets `revoked_at` and keeps the row. Writes `dashboard_share_link_revoked`. Cite `data-model.md` `ShareLink.revoked_at`
- [ ] T109 [US5] Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/svg_chart.rb` to produce inline SVG for number, bar and line from escaped values only
- [ ] T110 [P] [US5] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/svg_chart_spec.rb` covering escaping of labels and empty results
- [ ] T111 [US5] Create `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/share_links_controller.rb` (manager): `POST` create (201 with `https://<site>/reports/share/<token>`), `POST` revoke (200), `GET` list with view counts. Add the routes to `config/routes.rb`
- [ ] T112 [US5] Add the share page and CSV actions to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb`. The share page returns 404 for an unknown token, 410 for revoked or expired links (no result), and 200 with "no longer available" when `TileAccess` `:share` denies. Otherwise it renders and increments `view_count` atomically. The CSV action follows the same visibility rules, does not count a view, and never serves a revoked or expired link. Both send `Cache-Control: no-store` and `X-Robots-Tag: noindex, nofollow`. Contract: `contracts/public-pages.md` sections 1 and Common rules. Cite `data-model.md` `ShareLink.view_count`
- [ ] T113 [US5] Create `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_tiles/share.html.erb`, `expired.html.erb` and `not_found.html.erb`. Show title, the result as a table (first 100 rows) or as an SVG chart, the server-computed "Refreshed N min ago", the "Refresh failed" note, a **Download CSV** link, and the site name. Escape everything
- [ ] T114 [US5] Add the share routes `GET /reports/share/:token` and `GET /reports/share/:token/csv` to `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T115 [US5] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs` with the share link section: create with an expiry select (7, 30, 90 days, Never; default 90), copy link, list with view counts, and revoke. Add help text that link previews can count as views (research R12)
- [ ] T116 [P] [US5] Create `plugins/discourse-data-explorer/test/javascripts/components/dashboard/sharing-panel-test.js` covering the expiry options, copy, revoke and view counts
- [ ] T117 [P] [US5] Create `plugins/discourse-data-explorer/spec/requests/share_pages_spec.rb` covering the status matrix, one view per HTML request but none per CSV download, the link surviving rename, resize, rearrangement and an admin SQL edit, revoked and expired links, the report removed from the group, and zero DE runs (SC-002)
- [ ] T118 [P] [US5] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/create_share_link_spec.rb` and `revoke_share_link_spec.rb`
- [ ] T119 [P] [US5] Update the share link `Fields` interface and its type test in `plugins/discourse-data-explorer/assets/javascripts/discourse/model-types.ts`
- [ ] T120 [P] [US5] Add the share page, expiry and revocation strings to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: User Story 5 works. Share links work signed out, and revoke and expiry take effect immediately.

---

## Phase 8: User Story 6 - Move a dashboard between sites without an admin (Priority: P2)

**Goal**: Export a dashboard as `<group>.dcdashboard.json`, and import it on another site. Import is all-or-nothing and always shows a confirmation first. Creating new reports on import is admin-only (research C1).

**Independent Test**: Export a dashboard on site A. Import it on site B where one report exists and one does not. Confirm the confirmation list, the attached tile, and the report that was created, for a manager, and that a manager gets `requires_admin` for the missing report.

- [ ] T121 [US6] Create `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/file_format.rb` to read, validate and write version 1 of `<group>.dcdashboard.json`. It enforces the 1 MB limit before parse, valid UTF-8, an object root, no duplicate keys, unique tile keys, exactly one layout entry per tile, unique positions, and the field rules in `contracts/dashboard-file.md`. It excludes subscriptions, emails, tokens, share links, creators and IDs from export. Cite `data-model.md` `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`
- [ ] T122 [P] [US6] Create `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/file_format_spec.rb` covering each rule in `contracts/dashboard-file.md`, the excluded fields, and an unknown version refused
- [ ] T123 [US6] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/export_dashboard.rb` (`Service::Base`). Manager or admin only. Filename is `<group>.dcdashboard.json` with the group name sanitized. Writes no `GroupHistory`
- [ ] T124 [US6] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/preview_import.rb` (`Service::Base`). Each tile is `attach` when an accessible report matches exactly on name and SQL (research R13), and `create` only for admins. A manager with a `create` tile gets `requires_admin`. It runs `SavedParams.validate!` per tile. Writes nothing
- [ ] T125 [US6] Create `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb` (`Service::Base`). It re-runs the preview and applies everything in one transaction, or nothing. It replaces tiles and layout, sets the importer as creator, and writes `dashboard_imported`. For an admin's `create` tile it creates the report through the existing DE query creation path (check `lib/discourse_data_explorer/queries.rb` and `query_updater.rb`), owned by the importer, tagged `imported-dashboard`, and shared with the dashboard's group
- [ ] T126 [US6] Add the export and import actions to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb`: `GET` export (`send_data`, attachment), `POST` import preview (multipart, 200 or 422), `POST` import with `confirm=true` (200, 422 or 403 `import_requires_admin`). Add the routes to `config/routes.rb`
- [ ] T127 [P] [US6] Create `plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/export_dashboard_spec.rb`, `preview_import_spec.rb` and `import_dashboard_spec.rb`. The import spec covers rollback on any failing tile, no duplicate on attach, the admin-created report, and the manager's `requires_admin`
- [ ] T128 [US6] Create `plugins/discourse-data-explorer/spec/requests/dashboard_import_export_spec.rb` covering the export filename and excluded fields, an invalid file returning 422 with the dashboard unchanged, a failing tile named in the response, an admin importing into any group, and a member refused
- [ ] T129 [US6] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/export-button.gjs` and `.../import-modal.gjs`. The import modal lists each tile's action (attach, create, or failure) in a `d-modal` and changes nothing until the user confirms
- [ ] T130 [P] [US6] Create `plugins/discourse-data-explorer/test/javascripts/components/dashboard/import-modal-test.js` covering the list, the failure display and the confirm step
- [ ] T131 [P] [US6] Create `plugins/discourse-data-explorer/spec/system/dashboard_import_export_spec.rb` covering export download and the preview-then-confirm import
- [ ] T132 [P] [US6] Add the export, import and error strings to `plugins/discourse-data-explorer/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: User Story 6 works. Dashboards move between sites, and a manager can complete the import without an admin for existing reports.

---

## Phase 9: User Story 7 - Show a tile on the company intranet (Priority: P3)

**Goal**: A manager turns on **Allow embedding** for a tile. The snippet shows the tile in an iframe on a listed host, signed out, in the site's light or dark scheme.

**Independent Test**: Add an intranet host under Admin > Customize > Embedding, enable embedding for a tile, and paste the snippet into a test page on that host. It shows the tile signed out. The same snippet on an unlisted host does not display.

- [ ] T133 [US7] Add the embed action to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb` (`GET /reports/embed/tiles/:tile_id`). Return 404 with an identical body for: `allow_embedding` off; no referer or a referer that `EmbeddableHost.record_for_url` does not resolve; `Sec-Fetch-Dest` present and not `iframe`; and `TileAccess` `:embed` denying. Otherwise return 200. `scheme` accepts `light` or `dark`, with light as the fallback. Send `Cache-Control: no-store` and `X-Robots-Tag: noindex, nofollow`. Contract: `contracts/public-pages.md` section 2. Cite `data-model.md` `DashboardTile.allow_embedding`
- [ ] T134 [US7] Create `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_tiles/embed.html.erb` with the tile title, the same result rendering as the share page, the scheme class on the root, and the **Open in Discourse** link shown to all visitors (research C4). Load no forum scripts
- [ ] T135 [US7] Add the embed route `GET /reports/embed/tiles/:tile_id` to `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T136 [US7] Add the **Allow embedding** toggle and the iframe snippet `<iframe src="https://<site>/reports/embed/tiles/<tile id>" width="600" height="400"></iframe>` (no token) to `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs`. The toggle writes `dashboard_embedding_enabled` or `dashboard_embedding_disabled` through the `PATCH` in T057
- [ ] T137 [P] [US7] Create `plugins/discourse-data-explorer/spec/requests/embed_tile_spec.rb` covering the status matrix, each refused referer and fetch-metadata case, the `scheme` fallback, the flag-off 404, no sign-in, and zero DE runs
- [ ] T138 [P] [US7] Extend `plugins/discourse-data-explorer/test/javascripts/components/dashboard/sharing-panel-test.js` with the snippet text (no token) and the toggle

**Checkpoint**: All seven user stories work independently.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Cross-surface checks that need every surface, plus hardening and final validation

- [ ] T139 Create `plugins/discourse-data-explorer/spec/requests/access_removal_matrix_spec.rb` for SC-003. For each of the five surfaces (dashboard, subscription delivery, share link, embed, and the CSV download) it checks that after a report is removed from the group, or a creator loses access, the next request or delivery shows no result. Depends on T075, T100 to T105, T117 and T137
- [ ] T140 [P] Create `plugins/discourse-data-explorer/spec/requests/dashboard_performance_spec.rb` for SC-001. It checks a fixed query count for a 12-tile dashboard and runs the quickstart timing smoke check
- [ ] T141 [P] Create `plugins/discourse-data-explorer/spec/requests/public_page_security_spec.rb`. It checks that titles, labels and SQL are escaped on the share, embed and manage pages, and that the `Cache-Control: no-store` and `X-Robots-Tag` headers are present
- [ ] T142 Verify that `manage_token`, recipient emails and share tokens are never logged, serialized to other users, written to `GroupHistory`, or exported. Add a spec for each path that applies. Cite `data-model.md` `SubscriptionRecipient.manage_token`, `SubscriptionRecipient.email`
- [ ] T143 [P] Update `plugins/discourse-data-explorer/README.md` with the feature setting, the four site settings and the three scheduled jobs
- [ ] T144 Run every command in `specs/001-report-dashboards/quickstart.md` section 9, and record the results in the quickstart file
- [ ] T145 Run `bin/lint --fix --recent` once implementation is complete, then re-run the targeted `bin/rspec` and `bin/qunit` directories listed in quickstart section 9

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 9)**: Depend on Foundational
  - US1 and US2 are P1. US2 writes the tiles that US1 reads, so US1's dashboard tests need US2's tile fixtures.
  - US3 depends on US1 and US2 (it extends the dashboard surface).
  - US4, US5 and US6 are P2. None depends on another. US5 and US6 can run before US4, which follows the plan's dependency order.
  - US7 (P3) depends on US5's sharing panel (T115).
- **Polish (Phase 10)**: T139 depends on US3, US4, US5 and US7. The other Polish tasks depend on the stories they cover.

### User Story Dependencies

- **US1 (P1)**: After Foundational
- **US2 (P1)**: After Foundational. Its tiles are read by US1
- **US3 (P1)**: After US1 and US2
- **US4 (P2)**: After US1 and US2 (dashboard, tiles and schedule), and US3 (recipient eligibility)
- **US5 (P2)**: After US2 (tiles). Independent of US4
- **US6 (P2)**: After US2 (tiles and `SavedParams`). Independent of US4 and US5
- **US7 (P3)**: After US5 (sharing panel, public tile controller)

### Within Each User Story

- Tests written with each area must fail before the implementation they cover
- Models before services, services before controllers, controllers before frontend
- Story complete before the next priority starts, except where noted above

### Parallel Opportunities

- All migrations T004 to T011 are separate files, so they can run in parallel
- All models T012 to T019 can run in parallel
- Foundational tests T026 to T028 and T031 can run in parallel with each other
- Within US2, service specs T060 to T064 can run in parallel
- Within US4, the delivery, manage and frontend tests can run in parallel once services exist
- US5, US6 and US4 can be worked on in parallel by different people after US2

---

## Parallel Example: Foundational models

```bash
# Launch all model files together:
Task: "Create dashboard model in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb"
Task: "Create dashboard tile model in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb"
Task: "Create tile result model in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_result.rb"
Task: "Create subscription recipient model in plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription_recipient.rb"
```

## Parallel Example: User Story 2 services

```bash
Task: "Service spec for create tile in plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/create_tile_spec.rb"
Task: "Service spec for update tile in plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/update_tile_spec.rb"
Task: "Service spec for arrange tiles in plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards/arrange_tiles_spec.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: a member opens the dashboard and no report runs

Note: a read-only MVP shows nothing useful until managers can add tiles, so US2 is the practical first release slice alongside US1.

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 and US2 (P1): dashboard read and manager arrangement (beta core)
3. US3 (P1): access removal on the dashboard
4. US5 and US4 (P2): share links, then subscriptions
5. US6 (P2): export and import
6. US7 (P3): intranet embeds, then Polish

Each step is covered by its own tests and must keep feature-off behaviour unchanged.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Every task that writes a constrained field cites `data-model.md` `Entity.field`. The constraint itself is not copied into the task.
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently

### Decisions taken during task generation

1. **Tests included.** spec.md does not name tests, but plan.md (Testing, Implementation Sequencing) and quickstart.md (Automated checks) require RSpec and QUnit coverage per area. Test tasks follow the plan's file layout.
2. **Phase order follows spec priority.** Phases are numbered by the spec's story labels (US1 to US7). US4, US5 and US6 are all P2 and do not depend on each other, so they can be built in any order. The plan's sequence (share before subscriptions) is one valid order.
3. **Refresh pipeline in Foundational.** `RefreshTile` and its jobs are shared by every surface (dashboard, delivery, share, embed) and are needed before any story can show a result.
4. **Files not listed in plan.md.** `saved_params.rb` (data-model.md names `SavedParams.validate!`), `load_dashboard.rb`, `refresh_tile_now.rb`, `remove_tile.rb`, `arrange_tiles.rb`, `create_share_link.rb`, `revoke_share_link.rb`, `remove_subscription.rb`, `prune_removed_member_recipients.rb`, and `update_recipient.rb`. Each follows the Service and lib pattern the plan uses.
5. **Contract gap: tile picker source.** No endpoint in `contracts/dashboard-api.md` lists the picker's reports. T056 reuses the existing listing if possible, and records the gap otherwise.
6. **Kit not changed.** T029 spikes the JSON:API Kit first. Any missing Kit feature goes to `@discourse/dev-xp`, not into `lib/json_api_kit/`.
7. **Constitution is unfilled.** `.specify/memory/constitution.md` has placeholders only, so no constitution gate applies. The gates come from CLAUDE.md, as plan.md records.

### Out of scope for these tasks (not code)

- Sign-off on research.md spec conflicts before beta: C1 (managers cannot create reports from file SQL, PM and security owner), C2 (cross-group tiles, PM and Dev Patel), C4 (**Open in Discourse** for all embed visitors, check cookie `SameSite`), and C8 (export includes SQL, security owner). Also the embed access model review (spec Assumptions, Dev Patel).
- Plan gating of share links and embeds (spec Assumptions, Q4, PM).
- Pruning of `data_explorer_subscription_deliveries` rows after 90 days. data-model.md marks this as outside v1 scope.
