# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for tests, but plan.md (Technical Context → Testing, and the `spec/` and `test/javascript/` trees in Project Structure) and quickstart.md (Automated checks) make RSpec and QUnit coverage part of the plan. Each story therefore has test tasks ahead of its implementation tasks.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US6). Setup, Foundational and Polish tasks have no story label
- Paths are repository-relative. `PLUGIN` below means `plugins/discourse-data-explorer/`
- Constrained fields cite `data-model.md` with the exact `Entity.field` name

## Decisions taken for this list (no reviewer was available)

- **D1 Tests included**: see the Tests note above.
- **D2 Picker data source**: `contracts/http-api.md` has no endpoint that lists reports for the add-tile picker. T048 adds `GET .../dashboard/reports` and records it in the contract in the same change.
- **D3 Manager roster API and panel**: the contract has no endpoint for granting or revoking report managers (FR-045). T056 and T061 add them and record the endpoints in the contract.
- **D4 Reordering**: the spec asks for drag ordering. T060 implements drag, and T059 adds Move earlier and Move later buttons so the layout can also be changed from the keyboard.
- **D5 Manual refresh rate limit**: the refresh endpoint is handled by a service (T053) that owns the per-tile `RateLimiter`, so the controller stays thin (CLAUDE.md services rule). This adds one service to the plan's list.
- **D6 US6 blocking conflict**: `ImportMissingReport` (T129) is admin-only, as research §17 and the contract say. The non-admin path that creates reports is not built until the spec owner decides FR-046 against US6 scenario 4 and FR-041. Preview and attach-only import do not depend on that decision.
- **D7 Migration timestamps**: `20261224000000` onward, as plan.md says. The latest existing migration is `20260917145657`, so the new files sort after it.
- **D8 Distinct migration versions**: T003 to T006 each name `20261224000000`, which Rails rejects as duplicate versions. They use `20261224000000` to `20261224000003` in the order listed.
- **D9 Manual refresh limit in the controller**: the repository's service rule (`.skills/discourse-service-authoring`) says rate limiting belongs in the controller, so D5 is amended. `RequestTileRefresh` checks the manager role and enqueues the job. The per-tile `RateLimiter` runs in the controller after the manager check, so a non-manager cannot use up a tile's refresh.
- **D10 Refresh queue order**: `DashboardTile` refresh claims order by `last_attempt_at NULLS FIRST`, then `refreshed_at NULLS FIRST`. A tile whose report is gone or whose creator lost access keeps getting attempts, so it cannot hold the queue head. The index in the migration still covers `refreshed_at`.
- **D11 Refresh budget rounds down**: `RefreshBudget.per_run` is `floor(capacity / 3)`, not `ceil`. Three runs per 15 minutes then never exceed the configured capacity (FR-013). With the default 200 the budget is 66 per run.
- **D12 Share token and manage route**: share tokens are `SecureRandom.hex(32)` (64 characters, matching `ShareLink.token`). The manage POST uses five explicit routes, not `/:action`, because Rails reserves `action` as a route segment.
- **D13 Extra services**: `RemoveSubscription` (subscription delete) and `ImportMissingReport` are added to the list. `ManageRecipients` covers add and remove through an `operation` option.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Site settings that every later task reads

- [X] T001 [P] Add `data_explorer_dashboards_enabled` (default false, client true), `data_explorer_dashboard_max_tiles` (24, min 1, max 100), `data_explorer_dashboard_refresh_capacity` (200) and `data_explorer_subscription_max_external_recipients` (10) to `PLUGIN/config/settings.yml`, with areas per `.skills/discourse-site-settings` (research §18)
- [X] T002 [P] Add English descriptions for the four settings in `PLUGIN/config/locales/server.en.yml` (create the file if the plugin has none), in sentence case

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the manager permission, routes and the feature gate. No user story can start until this phase is complete.

**⚠️ CRITICAL**: Load `.skills/discourse-migration` before T003 to T006.

- [X] T003 Create `PLUGIN/db/migrate/20261224000000_create_data_explorer_report_managers_and_dashboards.rb` creating `data_explorer_report_managers` (`group_id`, `user_id`, `granted_by_user_id`, all not null; unique `(group_id, user_id)`; index `user_id`) and `data_explorer_dashboards` (`group_id` not null, unique) per `data-model.md` tables "Report manager" and "Dashboard"
- [X] T004 Create `PLUGIN/db/migrate/20261224000000_create_data_explorer_dashboard_tiles_and_tile_results.rb` creating `data_explorer_dashboard_tiles` (`title` varchar(120) per `data-model.md` `DashboardTile.title`; `visualization` varchar(16) per `DashboardTile.visualization`; `size` varchar(3) per `DashboardTile.size`; `position`; `params` jsonb default `{}`; `embed_enabled`; `embed_key` varchar(12) unique per `DashboardTile.embed_key`; non-unique index `(dashboard_id, position)`; index `query_id`; `refresh_started_at`) and `data_explorer_tile_results` (unique `tile_id` with cascade; `status` varchar(24) per `TileResult.status`; `payload` text; `refreshed_at`; `last_attempt_at`; `error_message`; index `refreshed_at` nulls first)
- [X] T005 Create `PLUGIN/db/migrate/20261224000000_create_data_explorer_tile_share_links.rb` creating `data_explorer_tile_share_links` (`token` varchar(64) unique per `data-model.md` `ShareLink.token`; `tile_id` cascade; `created_by_user_id`; `expires_at` null for never per `ShareLink.expires_at`; `revoked_at`; `view_count` integer not null default 0 per `ShareLink.view_count`; indexes `tile_id`, `created_by_user_id`)
- [X] T006 Create `PLUGIN/db/migrate/20261224000000_create_data_explorer_subscriptions_and_recipients.rb` creating `data_explorer_subscriptions` (`frequency` per `Subscription.frequency`; `send_time` time; `weekday` per `Subscription.weekday`; `day_of_month` per `Subscription.day_of_month`; `timezone` per `Subscription.timezone`; `skip_empty` default false; `next_run_at` not null; `last_run_at`; `paused_reason`; indexes `next_run_at`, `dashboard_id`, `tile_id`) and `data_explorer_subscription_recipients` (`subscription_id` cascade; `user_id`; `email`; `format` per `SubscriptionRecipient.format`; `added_via` per `SubscriptionRecipient.added_via`; `added_by_user_id`; `manage_token` unique per `SubscriptionRecipient.manage_token`; `paused_at`; `paused_reason`; check constraint that exactly one of `user_id` and `email` is set per `SubscriptionRecipient` exactly-one rule; partial uniques on `(subscription_id, user_id)` and `(subscription_id, email)`)
- [X] T007 [P] Create `PLUGIN/app/models/discourse_data_explorer/report_manager.rb`: belongs to group, user and granting user; uniqueness of user within group (`ReportManager` unique `(group_id, user_id)`)
- [X] T008 [P] Create `PLUGIN/app/models/discourse_data_explorer/dashboard.rb`: belongs to group; `has_many :tiles` ordered by `position`, dependent destroy; `Dashboard.for_group!(group)` finds or creates the single dashboard, retrying on the unique `group_id` conflict
- [X] T009 [P] Create `PLUGIN/app/models/discourse_data_explorer/dashboard_tile.rb`: belongs to dashboard, query, and creator user; `has_one :tile_result`; `has_many :share_links` (class `TileShareLink`) and `has_many :subscriptions`, both dependent destroy; validates `title` length 1 to 120 (`DashboardTile.title`) and `visualization` in table, number, bar, line (`DashboardTile.visualization`); validates `size` in 1x1, 2x1, 2x2 (`DashboardTile.size`); generates a unique 12-character `embed_key` on create (`DashboardTile.embed_key`)
- [X] T010 [P] Create `PLUGIN/app/models/discourse_data_explorer/tile_result.rb`: belongs to tile; `status` limited to ok, failed, creator_no_access, params_invalid (`TileResult.status`); helpers to read and write the serialized `payload`
- [X] T011 Create `PLUGIN/spec/fabricators/dashboard_fabricator.rb` with fabricators for dashboard, dashboard tile, tile result and report manager, following `PLUGIN/spec/fabricators/query_fabricator.rb`
- [X] T012 Add `Guardian#can_manage_dashboard?(group)` in `PLUGIN/plugin.rb` (via `add_to_class`): true for admins, group owners, and users with a `data_explorer_report_managers` row for that group (FR-045)
- [X] T013 Register a `DiscourseEvent` handler for `:user_removed_from_group` in `PLUGIN/plugin.rb` that calls `DiscourseDataExplorer::Dashboards::AccessSweeper` for that user and group (plan Phase A hook)
- [X] T014 Create `PLUGIN/lib/discourse_data_explorer/dashboards/access_sweeper.rb` with the entry point for a user and group. Its first version revokes that user's manager rows and clears embeds on tiles they created (FR-047, FR-049). Subscription pause (T088), share-link revocation (T108) and manager-removal handling are added in their stories
- [X] T015 Declare every dashboard route in `PLUGIN/config/routes.rb`, following `contracts/http-api.md`: the member JSON scope `/data-explorer/groups/:group_name/dashboard` (show, tiles, layout, refresh, embed, share links, subscriptions, recipients, export, import preview and import, reports picker, managers), the public share, CSV, embed and manage routes, and the public manage POST. Declaring all routes here avoids route-file conflicts between stories
- [X] T016 Create `PLUGIN/app/controllers/discourse_data_explorer/dashboard_base_controller.rb`: requires sign-in except on public controllers, returns 404 when `data_explorer_enabled` or `data_explorer_dashboards_enabled` is off, and loads the group by name, returning 404 for unknown groups (contract header)

**Checkpoint**: Schema, models, permission, routes and feature gate are in place. User stories can start.

---

## Phase 3: User Story 1 - Team member views the group dashboard (Priority: P1) 🎯 MVP

**Goal**: A member opens the group's Reports page and sees the Dashboard tab with every tile and its stored result. The page runs no report.

**Independent Test**: Sign in as a member of a group with a dashboard of several tiles. Open the group's Reports page: the Dashboard tab is selected by default with the List tab beside it, every tile shows its result and "Refreshed N min ago", and no report run is triggered by the page load.

### Tests for User Story 1

- [X] T017 [P] [US1] Request spec `PLUGIN/spec/requests/dashboard_show_spec.rb`: a member gets 200 with tiles and stored results; states ready, not_yet_refreshed, refresh_failed and no_longer_available are returned; saved params are absent from the member response; a non-member gets 404; the feature off gets 404; `DataExplorer.run_query` is never called
- [X] T018 [P] [US1] Spec `PLUGIN/spec/requests/dashboard_show_query_count_spec.rb`: the GET query count stays constant as tiles grow to 12, for SC-001 preloading
- [X] T019 [P] [US1] Spec `PLUGIN/spec/lib/discourse_data_explorer/dashboards/refresh_budget_spec.rb`: the per-run budget is `ceil(capacity / 3)` and the 15-minute horizon holds (FR-013)
- [ ] T020 [P] [US1] Service spec `PLUGIN/spec/services/discourse_data_explorer/dashboards/refresh_tile_spec.rb`: ok writes status ok and `refreshed_at`; a query error sets failed and keeps the payload; a lost creator access sets creator_no_access without running; a `ValidationError` sets params_invalid; the stored payload is capped at `data_explorer_query_result_limit`
- [ ] T021 [P] [US1] Job spec `PLUGIN/spec/jobs/scheduled/refresh_dashboard_tiles_spec.rb`: oldest first with nulls first, the budget cap holds, a tile under lease is skipped, and a tile is not refreshed twice in one run
- [ ] T022 [P] [US1] QUnit tests `PLUGIN/test/javascript/dashboard/grid-test.js` and `PLUGIN/test/javascript/dashboard/tile-card-test.js`: grid order by position, size classes, and the state labels including "Refreshed N min ago" and "Not yet refreshed"
- [ ] T023 [US1] System spec `PLUGIN/spec/system/dashboard_spec.rb` (member part): the Dashboard tab is selected by default, the List tab is present, and tiles render

### Implementation for User Story 1

- [X] T024 [P] [US1] Create `PLUGIN/lib/discourse_data_explorer/dashboards/refresh_budget.rb` with the per-run budget and 15-minute horizon used by the scheduled job (FR-013)
- [X] T025 [US1] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/refresh_tile.rb` (`Service::Base`): checks the creator's `user_can_access_query?` and that the query is not hidden, runs `DataExplorer.run_query` as the creator, and moves `TileResult.status` through the transitions in `data-model.md` (State transitions). Failures keep the last payload and set `error_message`
- [X] T026 [US1] Create `PLUGIN/lib/discourse_data_explorer/dashboards/tile_renderer.rb`: turns a stored payload into rows capped at 100 (FR-026) and produces CSV through `ResultFormatConverter`. Used by the dashboard read, the share pages and deliveries
- [X] T027 [US1] Create `PLUGIN/app/jobs/scheduled/refresh_dashboard_tiles.rb` (every 5 minutes): claims up to the budget from the oldest tiles with `SELECT ... FOR UPDATE SKIP LOCKED` and a `refresh_started_at` lease, calls `RefreshTile`, then clears the lease
- [X] T028 [P] [US1] Create `PLUGIN/app/serializers/discourse_data_explorer/dashboard_serializer.rb` and `dashboard_tile_serializer.rb`: derive `state` from the table in `data-model.md` (Derived state), compute `refreshed_minutes_ago`, omit `params` for members, set `can_manage`. Preload tiles, results, query names and group membership in fixed queries
- [X] T029 [US1] Create `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb#show`: member only; calls `Dashboard.for_group!`, creates the dashboard only for groups with at least one shared report (FR-002), renders the serializer, and never calls `RefreshTile`
- [ ] T030 [P] [US1] Create route `PLUGIN/assets/javascripts/discourse/routes/group/reports/dashboard.js` that loads the GET dashboard response
- [ ] T031 [P] [US1] Create controller `PLUGIN/assets/javascripts/discourse/controllers/group/reports/dashboard.js`
- [ ] T032 [P] [US1] Add the dashboard child route in `PLUGIN/assets/javascripts/discourse/group-reports-route-map.js`, with the dashboard selected by default and the list route kept
- [ ] T033 [P] [US1] Add the Dashboard tab in `PLUGIN/assets/javascripts/discourse/connectors/group-reports-nav-item/nav-item.gjs`, shown when the feature is on and the user is a member
- [ ] T034 [US1] Create `PLUGIN/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`: page header, grid, and the empty state when the dashboard has no tiles
- [ ] T035 [P] [US1] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/grid.gjs` that lays tiles out by size (1x1, 2x1, 2x2) in position order, built from the `d-*` ui-kit primitives where they fit
- [ ] T036 [P] [US1] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-card.gjs`: title, state label, "Refreshed N min ago", and the notes for not yet refreshed, refresh failed and no longer available. Render Number, Bar and Line with the existing `data-explorer-chart.gjs` and tables with `result-types/*` so related objects keep the same cards (FR-008)
- [ ] T037 [P] [US1] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/empty-state.gjs`: member message for an empty dashboard. Manager add-tile action is added in US2
- [ ] T038 [P] [US1] Create `PLUGIN/assets/stylesheets/dashboard.scss` with BEM block and size modifiers (`dashboard`, `dashboard__grid`, `dashboard-tile--1x1`, `--2x1`, `--2x2`), using CSS custom properties only
- [ ] T039 [P] [US1] Add client strings (tab name, state labels, "Refreshed N min ago" with a placeholder, empty state) to `PLUGIN/config/locales/client.en.yml`, in sentence case

**Checkpoint**: A member can view the dashboard with stored results and no report runs. US1 is independently testable.

---

## Phase 4: User Story 2 - Report manager builds and arranges the dashboard (Priority: P1)

**Goal**: A manager adds, edits, removes, reorders and manually refreshes tiles, and manages who is a report manager. Managers never write SQL.

**Independent Test**: As a group owner, add two tiles (one from this group and one from another group the owner belongs to), set a parameter, pick Bar chart for one and Number for the other, reorder them, and refresh one tile. Each tile saves with its visualization, and a second manual refresh within a minute is refused.

### Tests for User Story 2

- [ ] T040 [P] [US2] Request spec `PLUGIN/spec/requests/dashboard_tiles_spec.rb`: create returns 201; a missing required date returns 422 naming the parameter; an invalid list element returns 422; a 25th tile returns 422 naming the limit 24; a non-manager gets 403; a report the user cannot see gets 404; PATCH sets `creator_user_id` to the acting manager; DELETE returns 204 and removes share links, subscriptions and the result
- [ ] T041 [P] [US2] Request spec `PLUGIN/spec/requests/dashboard_layout_refresh_spec.rb`: layout PUT returns 204; a list that is not exactly the dashboard's tiles returns 422; refresh returns 202 with `refresh_available_at`; a second refresh within one minute returns 429 with `Retry-After`
- [ ] T042 [P] [US2] Service specs in `PLUGIN/spec/services/discourse_data_explorer/dashboards/` for `add_tile_spec.rb`, `update_tile_spec.rb`, `remove_tile_spec.rb`, `replace_layout_spec.rb`, `request_tile_refresh_spec.rb`, `grant_report_manager_spec.rb` and `revoke_report_manager_spec.rb`. Cover the 24-tile lock, parameter checks, owner-or-admin rule, and staff action log entries
- [ ] T043 [P] [US2] Guardian spec `PLUGIN/spec/guardian_dashboard_spec.rb`: owner, report manager row, admin, plain member, and owner of another group
- [ ] T044 [P] [US2] QUnit test `PLUGIN/test/javascript/dashboard/tile-form-test.js`: parameter error messages name the parameter, and the move earlier and move later helpers keep positions contiguous
- [ ] T045 [US2] System spec `PLUGIN/spec/system/dashboard_spec.rb` (manager part): the add-tile picker shows "This group's reports" and "Your other reports", and Refresh now is disabled after one use

### Implementation for User Story 2

- [ ] T046 [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/add_tile.rb`: manager check; `with_lock` on the dashboard to enforce `data_explorer_dashboard_max_tiles` (`DashboardTile.position` assigned last plus one); visibility check for the report through this group or the user's other groups; `Query#cast_params` for saved params (422 names the parameter); creates the tile with `creator_user_id`; logs the action with `StaffActionLogger` (research §8)
- [ ] T047 [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb`: updates title, visualization, size and params; sets the creator to the acting manager; re-runs the parameter check; returns the tile to pending refresh
- [ ] T048 [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/remove_tile.rb`: revokes and destroys share links, deletes subscriptions, destroys the tile and its result, re-numbers positions, logs
- [ ] T049 [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/replace_layout.rb`: requires `tile_ids` to name every tile exactly once (422 otherwise) and rewrites `position` in one transaction
- [ ] T050 [US2] Add the reports picker endpoint `GET .../dashboard/reports` in `PLUGIN/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb#available_reports`, returning two sections: "This group's reports" and "Your other reports" (FR-005). Record the endpoint in `specs/001-report-dashboards/contracts/http-api.md` in the same change (D2)
- [ ] T051 [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/request_tile_refresh.rb`: the per-tile `RateLimiter` (1 per minute, key per tile id) and the enqueue of `Jobs::RefreshDashboardTile`, returning `refresh_available_at` (D5)
- [ ] T052 [P] [US2] Create `PLUGIN/app/jobs/regular/refresh_dashboard_tile.rb` that calls `RefreshTile` for one tile
- [ ] T053 [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/grant_report_manager.rb` and `revoke_report_manager.rb`: only group owners and admins may grant or revoke (FR-045). Revoke calls `AccessSweeper` for that user (FR-047, FR-049)
- [ ] T054 [US2] Create `PLUGIN/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb` actions create (201), update (200), destroy (204), layout (PUT, 204), refresh (202 or 429 with `Retry-After`) and available_reports. Controllers only parse, call services and render
- [ ] T055 [US2] Create `PLUGIN/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb` for list, grant and revoke. Record the endpoints in `contracts/http-api.md` (D3)
- [ ] T056 [P] [US2] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/add-tile-modal.gjs` with the two picker sections, built on the `d-modal` ui-kit primitive and loading the picker endpoint
- [ ] T057 [P] [US2] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-form.gjs` with FormKit: title (max 120), visualization, size, and parameter inputs reusing `components/param-input/*.gjs`. Server errors are shown next to the named parameter
- [ ] T058 [P] [US2] Add Edit, Remove, Refresh now and Move earlier and Move later actions to `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-card.gjs` using `d-button`. Refresh now is disabled for one minute after a use (D4)
- [ ] T059 [US2] Add drag-to-reorder to `PLUGIN/assets/javascripts/discourse/components/dashboard/grid.gjs` and save the order with the layout PUT (D4)
- [ ] T060 [P] [US2] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/managers-panel.gjs` to list, grant and revoke report managers, shown to owners and admins only (D3)
- [ ] T061 [P] [US2] Add client strings for the picker, limit, refresh cooldown and manager panel to `PLUGIN/config/locales/client.en.yml`
- [ ] T062 [P] [US2] Add server error strings (missing parameter, invalid list element, tile limit with the number, refresh cooldown) to `PLUGIN/config/locales/server.en.yml`

**Checkpoint**: US1 and US2 together form the MVP (Phase A of plan.md). Managers can build and arrange a dashboard, and members can read it.

---

## Phase 5: User Story 3 - Subscribe to a tile or dashboard by PM or email (Priority: P2)

**Goal**: Members subscribe themselves to a tile or the dashboard. Managers subscribe others and up to 10 external email addresses. Deliveries are PMs or emails, and each recipient has a manage page that needs no sign-in.

**Independent Test**: As a member, subscribe to one tile on a weekday schedule in table-plus-CSV format and confirm the PM arrives at the chosen time with the table and CSV. As a manager, add an email-only recipient to a monthly dashboard subscription, open the manage link without signing in, add a colleague, and confirm the colleague is included in the next delivery.

### Tests for User Story 3

- [ ] T063 [P] [US3] Spec `PLUGIN/spec/lib/discourse_data_explorer/dashboards/schedule_spec.rb`: next run for daily, weekdays (Monday to Friday in the subscription's zone), weekly, and monthly clamped to month end; Europe/Madrid across DST; strictly after now; a missed period gives a single run
- [ ] T064 [P] [US3] Model spec `PLUGIN/spec/models/discourse_data_explorer/subscription_recipient_spec.rb`: exactly one of user and email; external count excludes members
- [ ] T065 [P] [US3] Service specs in `PLUGIN/spec/services/discourse_data_explorer/dashboards/`: `create_subscription_spec.rb` (member self, manager for others, 11th external returns 422), `update_subscription_spec.rb`, `manage_recipients_spec.rb`, `manage_recipient_settings_spec.rb` (only the token holder's row changes)
- [ ] T066 [P] [US3] Job spec `PLUGIN/spec/jobs/scheduled/deliver_due_subscriptions_spec.rb`: due rows are claimed with `SKIP LOCKED`, `next_run_at` moves before the send, paused recipients get nothing, and a missed period is sent once
- [ ] T067 [P] [US3] Job spec `PLUGIN/spec/jobs/regular/deliver_dashboard_subscription_spec.rb`: a member gets a PM from the system user with table and CSV; the subject follows FR-025; a dashboard subscription contains every tile in order; skip-when-empty sends nothing; a result older than 15 minutes is refreshed first (FR-024); no charts are sent
- [ ] T068 [P] [US3] Request spec `PLUGIN/spec/requests/dashboard_subscriptions_spec.rb`: member self-subscribe 201; a non-manager adding others gets 403; the external limit returns 422; PATCH recalculates `next_run_at`; DELETE returns 204
- [ ] T069 [P] [US3] Request spec `PLUGIN/spec/requests/public_subscription_manage_spec.rb`: the manage page returns 200 with no sign-in and no results; an unknown token gets the neutral 404; pause, resume, unsubscribe, update and add_colleague return 303 with the CSRF token; add_colleague respects the limit
- [ ] T070 [P] [US3] Spec `PLUGIN/spec/lib/discourse_data_explorer/dashboards/access_sweeper_subscriptions_spec.rb`: a removed member's subscriptions pause with `paused_reason` access and resume when they rejoin (FR-048)
- [ ] T071 [P] [US3] Mailer spec `PLUGIN/spec/mailers/discourse_data_explorer/subscription_mailer_spec.rb`: the email body has the same content as the PM and ends with the "Manage this subscription" link, which is the same on each delivery (FR-019, FR-022)
- [ ] T072 [P] [US3] QUnit test `PLUGIN/test/javascript/dashboard/subscription-modal-test.js`: conditional weekday and day-of-month fields, and the recipient limit message

### Implementation for User Story 3

- [X] T073 [P] [US3] Create `PLUGIN/app/models/discourse_data_explorer/subscription.rb`: belongs to dashboard, optional tile, and creator; `has_many :recipients` dependent destroy; validates `frequency` (`Subscription.frequency`), `weekday` 0 to 6 (`Subscription.weekday`), `day_of_month` 1 to 31 (`Subscription.day_of_month`) and `timezone` as a valid IANA name (`Subscription.timezone`); scope `due`
- [X] T074 [P] [US3] Create `PLUGIN/app/models/discourse_data_explorer/subscription_recipient.rb`: exactly one of `user_id` or `email` (`SubscriptionRecipient` exactly-one rule); `format` (`SubscriptionRecipient.format`) and `added_via` (`SubscriptionRecipient.added_via`) inclusion; `manage_token` generated once (`SubscriptionRecipient.manage_token`); scopes `active` and `external`
- [X] T075 [US3] Create `PLUGIN/lib/discourse_data_explorer/dashboards/schedule.rb` with `next_run_at` for daily, weekdays, weekly and monthly in the subscription's `ActiveSupport::TimeZone` (research §12)
- [ ] T076 [US3] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/create_subscription.rb`: member self-subscribe to a tile or the dashboard; managers may add other members and external addresses; enforces `data_explorer_subscription_max_external_recipients` (`SubscriptionRecipient` external count); computes `next_run_at`; logs
- [ ] T077 [US3] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/update_subscription.rb`: creator or manager; recalculates `next_run_at` when the schedule changes
- [ ] T078 [US3] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/manage_recipients.rb`: add or remove recipients (managers may add anyone; members only themselves), enforcing the external limit
- [ ] T079 [US3] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/manage_recipient_settings.rb`: token-scoped pause, resume, unsubscribe, update format, and add_colleague; changes only the token holder's row, and add_colleague adds one external row within the limit
- [ ] T080 [US3] Create the delivery builder in `PLUGIN/lib/discourse_data_explorer/dashboards/` (one table per tile, first 100 rows, CSV through `ReportGenerator.create_csv_upload` when chosen, subject `"#{SiteSetting.title}: #{title} (#{date})"`) (FR-025, FR-026, FR-027)
- [ ] T081 [US3] Create `PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb`: refreshes stale tiles through `RefreshTile` (FR-024); honours skip-when-empty; sends PMs with `PostCreator.create!(Discourse.system_user, ...)` to members (FR-018); sends the mailer to external addresses; records each delivery (FR-051)
- [ ] T082 [US3] Create `PLUGIN/app/jobs/scheduled/deliver_due_subscriptions.rb` (every minute): claims rows with `next_run_at <= now` using `FOR UPDATE SKIP LOCKED`, advances `next_run_at` before enqueueing so a missed period sends once, and enqueues one delivery job per subscription
- [ ] T083 [P] [US3] Create `PLUGIN/app/mailers/discourse_data_explorer/subscription_mailer.rb` and its HTML and text views in `PLUGIN/app/views/discourse_data_explorer/subscription_mailer/`. Send through `Email::Sender.new(message, :data_explorer_subscription, nil, to_address: email)` (research §14)
- [ ] T084 [US3] Create `PLUGIN/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb`: create (201), update (200), destroy (204), recipient add (201) and recipient remove (204). Controllers only parse, call services and render
- [ ] T085 [US3] Create `PLUGIN/app/controllers/discourse_data_explorer/public/subscription_manage_controller.rb`: show, and the POST action handler that redirects with 303. Unknown tokens get the neutral 404
- [ ] T086 [P] [US3] Create the public manage view and the shared neutral not-found view in `PLUGIN/app/views/discourse_data_explorer/public/` with escaped output only (CLAUDE.md XSS rule)
- [ ] T087 [US3] Extend `PLUGIN/lib/discourse_data_explorer/dashboards/access_sweeper.rb` to pause subscriptions with `paused_reason` access when a user loses group access, and resume them when access returns (FR-048)
- [ ] T088 [P] [US3] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/subscription-modal.gjs` with FormKit: frequency, send time, weekday or day-of-month shown conditionally, time zone, format, skip-when-empty, and recipients for managers
- [ ] T089 [P] [US3] Create `PLUGIN/assets/javascripts/discourse/lib/dashboard-schedule.js` with display helpers only (day names, labels). The server computes `next_run_at`
- [ ] T090 [P] [US3] Add Subscribe actions to `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-card.gjs` and the dashboard header, opening `subscription-modal.gjs`
- [ ] T091 [P] [US3] Add client and server strings for subscriptions, the manage page and the email body to the plugin locale files

**Checkpoint**: Subscriptions deliver by PM and email and can be managed without sign-in. US3 is independently testable.

---

## Phase 6: User Story 4 - Share a tile with people outside the forum (Priority: P2)

**Goal**: A manager creates a share link for a tile (expiry 7, 30 or 90 days, or never). Visitors without an account can read the tile and download its CSV. The link can be revoked.

**Independent Test**: Create a share link with a 7-day expiry. Open it in a signed-out session and confirm the tile and the CSV button. Revoke it and confirm the same address stops showing the tile.

### Tests for User Story 4

- [ ] T092 [P] [US4] Model spec `PLUGIN/spec/models/discourse_data_explorer/tile_share_link_spec.rb`: the active rule (revoked_at null and not expired); the token is 64 characters (`ShareLink.token`)
- [ ] T093 [P] [US4] Service specs `PLUGIN/spec/services/discourse_data_explorer/dashboards/create_share_link_spec.rb` and `revoke_share_link_spec.rb`: 7d, 30d, 90d and never are accepted, the default is 90d, other values return 422 (FR-030)
- [ ] T094 [P] [US4] Request spec `PLUGIN/spec/requests/public_share_links_spec.rb`: 200 with title, result, refresh label and CSV button; 410 with no result when expired; neutral 404 for revoked, unknown or removed tiles; the page never shows the report id; each view raises `view_count`; the CSV download counts as a view; rename, resize, move and report edits do not change what the link shows (FR-031)
- [ ] T095 [P] [US4] Request spec `PLUGIN/spec/requests/dashboard_share_links_spec.rb`: a manager creates (201), lists and revokes (204); a non-manager gets 403
- [ ] T096 [P] [US4] Spec `PLUGIN/spec/lib/discourse_data_explorer/dashboards/access_sweeper_share_links_spec.rb`: links the manager created are revoked when they stop being a manager or leave the group (FR-049)
- [ ] T097 [P] [US4] QUnit test `PLUGIN/test/javascript/dashboard/sharing-panel-test.js`: create with the expiry options (7, 30, 90, Never, default 90), copy, and revoke

### Implementation for User Story 4

- [X] T098 [P] [US4] Create `PLUGIN/app/models/discourse_data_explorer/tile_share_link.rb`: belongs to tile and creator; token from `SecureRandom.urlsafe_base64(32)` (`ShareLink.token`); scope `active`; expiry computed from the allowed choices
- [ ] T099 [US4] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/create_share_link.rb` (expiry 7d, 30d, 90d or never; default 90d; manager check; logs) and `revoke_share_link.rb` (sets `revoked_at`, logs)
- [ ] T100 [US4] Add share link index and create actions to `dashboard_tiles_controller.rb`, and create `PLUGIN/app/controllers/discourse_data_explorer/dashboard_share_links_controller.rb` for DELETE (204)
- [ ] T101 [US4] Create `PLUGIN/app/controllers/discourse_data_explorer/public/share_links_controller.rb` with show (200, 410 for expired, neutral 404 otherwise), csv (`text/csv` attachment), and a view count increment on each view (FR-032)
- [ ] T102 [P] [US4] Create the share, expired and not-found views in `PLUGIN/app/views/discourse_data_explorer/public/` with a Download CSV button, the refresh label, and escaped output only
- [X] T103 [US4] Add the token path segments to the filter parameters in `PLUGIN/plugin.rb`, so share and manage tokens stay out of request logs (plan risk mitigation, Phase C)
- [ ] T104 [P] [US4] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs` with the share link list, create (expiry select, default 90 days), copy and revoke, and view counts
- [ ] T105 [P] [US4] Add client strings for the Sharing panel and the public pages to the plugin locale files
- [X] T106 [US4] Extend `PLUGIN/lib/discourse_data_explorer/dashboards/access_sweeper.rb` to revoke share links created by a user who stops being a manager or leaves the group (FR-049)

**Checkpoint**: Share links work without an account and revoke at once. US4 is independently testable.

---

## Phase 7: User Story 5 - Embed a tile on the company intranet (Priority: P2)

**Goal**: A manager turns on Allow embedding for a tile and copies a snippet. The tile shows on listed embedding hosts without sign-in, in light or dark, and is refused on other hosts.

**Independent Test**: List an intranet host under the existing embedding settings. Turn on Allow embedding for a tile and copy the snippet. Load a test page on the listed host signed out and confirm the tile renders. Load the snippet on an unlisted host and confirm it does not.

### Tests for User Story 5

- [ ] T107 [P] [US5] Spec `PLUGIN/spec/lib/discourse_data_explorer/dashboards/embed_host_check_spec.rb`: a Referer on a listed host passes; a missing Referer fails closed; an unlisted host fails; `embed_any_origin` does not widen the tile rule (FR-035, research §10)
- [ ] T108 [P] [US5] Request spec `PLUGIN/spec/requests/public_embeds_spec.rb`: 200 with `Content-Security-Policy: frame-ancestors` for listed hosts and no `X-Frame-Options`; neutral 403 for an unlisted or missing Referer; neutral 404 for an unknown key or embedding off; `scheme=dark` renders the dark scheme; "Open in Discourse" appears only for signed-in users; no report id appears
- [ ] T109 [P] [US5] Service spec `PLUGIN/spec/services/discourse_data_explorer/dashboards/set_tile_embed_spec.rb`: enabling creates the key and builds the snippet with no secret (FR-038); disabling clears access and the page stops rendering (FR-033)
- [ ] T110 [P] [US5] QUnit test added to `PLUGIN/test/javascript/dashboard/sharing-panel-test.js`: the snippet renders as text, not HTML

### Implementation for User Story 5

- [X] T111 [P] [US5] Create `PLUGIN/lib/discourse_data_explorer/dashboards/embed_host_check.rb` using `EmbeddableHost.record_for_url(referer)` and the list of listed origins for `frame-ancestors` (research §10)
- [ ] T112 [US5] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/set_tile_embed.rb`: turns `embed_enabled` on or off, builds the snippet server-side with the public URL and the `scheme` parameter, and logs the change (FR-050)
- [X] T113 [US5] Create `PLUGIN/app/controllers/discourse_data_explorer/public/embeds_controller.rb`: checks the host, sets `frame-ancestors` to the listed origins, deletes `X-Frame-Options`, returns neutral 403 or 404 pages, and renders the view
- [ ] T114 [P] [US5] Create `PLUGIN/app/views/discourse_data_explorer/public/embed.html.erb` with the `scheme` light or dark option and an "Open in Discourse" link shown only to signed-in users
- [ ] T115 [P] [US5] Add the embed block to `PLUGIN/assets/stylesheets/dashboard.scss`: a dark scheme for embeds with a BEM block name and CSS custom properties
- [ ] T116 [US5] Add the PATCH embed action (`{ "enabled": true }`) to `dashboard_tiles_controller.rb`
- [ ] T117 [US5] Add the Allow embedding toggle and the snippet as text to `sharing-panel.gjs`

**Checkpoint**: Intranet embeds are host-restricted and work without sign-in. US5 is independently testable.

---

## Phase 8: User Story 6 - Export and import a dashboard between sites (Priority: P3)

**Goal**: A manager exports a dashboard as a versioned file and imports it on another site. Matching reports are attached. Import is all-or-nothing and needs no admin for attach-only imports.

**Independent Test**: Export a dashboard with one tile whose report is missing on a second site. Preview the import and confirm the listing. Confirm the import: the attach path works without an admin, and the missing-report path is refused for a non-admin with the missing report listed (D6).

### Tests for User Story 6

- [ ] T118 [P] [US6] Spec `PLUGIN/spec/lib/discourse_data_explorer/dashboards/export_format_spec.rb`: version 1 is accepted; any other version is refused with `unsupported_version` (FR-044); required fields follow `contracts/export-file.md`
- [ ] T119 [P] [US6] Service spec `PLUGIN/spec/services/discourse_data_explorer/dashboards/export_dashboard_spec.rb`: the document has layout, tiles, params and report definitions, and omits share links, embeds, subscriptions, recipients, creator ids, results and view counts
- [ ] T120 [P] [US6] Service specs `PLUGIN/spec/services/discourse_data_explorer/dashboards/preview_import_spec.rb` and `import_dashboard_spec.rb`: exact name and SQL match attaches with no duplicate (FR-042); one failing parameter imports nothing (FR-043); replacing tiles revokes their links and deletes their subscriptions; creator is set; first refresh is queued; the 24-tile cap holds
- [ ] T121 [P] [US6] Service spec `PLUGIN/spec/services/discourse_data_explorer/dashboards/import_missing_report_spec.rb`: admin-only; the admin is owner; tagged `dashboard-import`; shared with the group; a non-admin gets 422 listing the missing reports (D6)
- [ ] T122 [P] [US6] Request spec `PLUGIN/spec/requests/dashboard_imports_spec.rb`: export sets `Content-Disposition` to the group name; preview returns 200 or 422; import returns 201 or 422; a manager of another group gets 403; an admin can import into any dashboard
- [ ] T123 [P] [US6] QUnit test `PLUGIN/test/javascript/dashboard/import-modal-test.js`: the preview lists each tile and its match state, and Confirm stays disabled until a preview passes

### Implementation for User Story 6

- [X] T124 [P] [US6] Create `PLUGIN/lib/discourse_data_explorer/dashboards/export_format.rb`: the format name, the version 1 gate, and field checks from `contracts/export-file.md`
- [ ] T125 [US6] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/export_dashboard.rb` and add the export action with a `Content-Disposition` attachment to `dashboards_controller.rb`
- [ ] T126 [US6] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/preview_import.rb`: validates the whole document without writing anything; matches reports by exact name and SQL; collects missing reports and failing tiles (FR-043)
- [ ] T127 [US6] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/import_missing_report.rb`: admin-only step that creates a report as owner, tags it `dashboard-import`, and shares it with the group (FR-042). A non-admin receives the missing-report list (D6)
- [ ] T128 [US6] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/import_dashboard.rb`: runs in one transaction. Replaces tiles, revokes their links and deletes their subscriptions, creates tiles in position order, sets `creator_user_id`, queues each first refresh, and logs the import (contract import rule 5)
- [ ] T129 [US6] Create `PLUGIN/app/controllers/discourse_data_explorer/dashboard_imports_controller.rb` with preview and import actions
- [ ] T130 [P] [US6] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/import-modal.gjs` (preview, then confirm) and add the Export dashboard button to the dashboard header
- [ ] T131 [P] [US6] Add client and server strings for export, preview and import messages to the plugin locale files

**Checkpoint**: Export and attach-only import work. Missing-report creation remains admin-only until the spec owner decides D6.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T132 [P] Audit that every dashboard write service logs through `StaffActionLogger`, listing the FR-050 events (tile create and remove, subscription create and remove, share link create and revoke, embed on and off, import) and recording in `research.md` §8 that the group activity log is not used (FR-050 gap)
- [ ] T133 [P] Create `PLUGIN/spec/requests/dashboard_feature_flag_spec.rb`: every dashboard route returns 404 when `data_explorer_dashboards_enabled` is off, and existing stored data is still present after turning it back on (spec Assumptions, turning off)
- [ ] T134 [P] Create `PLUGIN/spec/requests/existing_automation_regression_spec.rb` or confirm the existing `PLUGIN/spec/automation` specs pass unchanged (FR-053)
- [ ] T135 Run the automated checks in `specs/001-report-dashboards/quickstart.md`: the RSpec paths, the QUnit filter `dashboard`, and the system spec, and report any failures with their output
- [ ] T136 Run `bin/lint --fix --recent` once after implementation and fix any remaining findings
- [ ] T137 Walk through quickstart scenarios 1 to 6 on a local site and record each result against its FR in `specs/001-report-dashboards/quickstart.md`
- [X] T138 Confirm `contracts/http-api.md` matches the implemented routes and status codes, including the endpoints added in T050 and T055

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all stories. T003 to T006 run in order; T007 to T010 can run in parallel once the migrations exist
- **User stories (Phases 3 to 8)**: Each depends on Foundational. US1 and US2 are both P1 and form the MVP. US3 depends on US1 for `RefreshTile` and the tile model. US4 and US5 depend on US2 for tile removal and manager writes. US6 depends on US2 for tile writes
- **Polish (Final Phase)**: Depends on the stories being built

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories
- **US2 (P1)**: After Foundational. Uses the `RefreshTile` service from US1 (T025). Build T025 before T051
- **US3 (P2)**: After US1 and US2. The access sweeper (T014) is extended in T087
- **US4 (P2)**: After US2. The access sweeper is extended in T106
- **US5 (P2)**: After US2 and US4, since the Sharing panel (T104) is shared with the embed toggle (T117)
- **US6 (P3)**: After US2. The export and import writes use the tile services

### Within Each User Story

- Tests come first and must fail before their implementation exists
- Models before services; services before controllers; controllers before the frontend that calls them
- The story is complete before the next priority starts

### Parallel Opportunities

- Setup: T001 and T002 together
- Foundational: T007 to T010 together, once T003 to T006 exist
- Each story: its test tasks marked [P] together, then its [P] implementation tasks (for example T024, T028, T030 to T033, T035 to T039 in US1)
- Stories US3 to US6 can be staffed in parallel after US2, provided the shared files (`access_sweeper.rb`, `sharing-panel.gjs`, `tile-card.gjs`, `dashboard_tiles_controller.rb`, `config/routes.rb`) are merged carefully

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T017 Request spec PLUGIN/spec/requests/dashboard_show_spec.rb"
Task: "T019 Refresh budget spec PLUGIN/spec/lib/discourse_data_explorer/dashboards/refresh_budget_spec.rb"
Task: "T022 QUnit grid and tile card tests in PLUGIN/test/javascript/dashboard/"

# Frontend shell for US1 together:
Task: "T030 Route PLUGIN/assets/javascripts/discourse/routes/group/reports/dashboard.js"
Task: "T033 Dashboard tab in PLUGIN/assets/javascripts/discourse/connectors/group-reports-nav-item/nav-item.gjs"
Task: "T035 Grid PLUGIN/assets/javascripts/discourse/components/dashboard/grid.gjs"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1 (member reads the dashboard)
4. Complete Phase 4: US2 (manager builds it)
5. **STOP and VALIDATE**: run quickstart scenarios 1 and 2
6. Deploy or demo. This is plan.md Phase A, the smallest release that is useful

### Incremental Delivery

1. Foundation, then US1 and US2 (MVP, Phase A)
2. Add US3 subscriptions (Phase B), validate with quickstart scenario 3
3. Add US4 and US5 share links and embeds (Phase C), validate with scenarios 4 and 5
4. Add US6 export and import (Phase D) once the spec owner decides D6, validate with scenario 6
5. Each phase is released only after its own tests pass

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to its user story for traceability
- Every task that writes data goes through a `Service::Base` service; controllers only parse, call and render
- Every `data-model.md` constraint is cited in the task that implements it. Do not restate the constraint; if a task narrows it, say so in that task
- Spec owner decisions still open: FR-046 against US6 scenario 4 (D6); FR-050 group activity log (T132); FR-006 element-type validation (research §16); `embed_any_origin` (research §10); cross-group visibility (spec Assumptions); expired-link wording (research open item 6)
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
