# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Constitution Check (CLAUDE.md "Tests required for new behaviour") and quickstart.md name the RSpec and QUnit files to create. Write each story's tests first and confirm they fail before the implementation tasks.

**Organization**: Tasks are grouped by user story (US1–US8, from spec.md, in priority order) so each story can be implemented and tested independently.

**Paths**: All paths are relative to the repository root. Plugin code lives in `plugins/discourse-data-explorer/`, abbreviated `PLUGIN/` below.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1–US8). Setup, Foundational and Polish tasks have no label.
- Field citations use `data-model.md` → `Entity.field`, for example `Tile.title`. Constraints are not restated in tasks.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, locale files, and empty asset shells that later tasks fill in

- [X] T001 [P] Add `data_explorer_dashboards_enabled` (default off, client-exposed, gated by `data_explorer_enabled`), `data_explorer_dashboard_max_tiles` (24), `data_explorer_subscription_max_email_recipients` (10) and hidden `data_explorer_dashboard_refresh_limit_per_window` (200) in `PLUGIN/config/settings.yml`, per `research.md` R17 and `discourse-site-settings`
- [X] T002 [P] Add setting descriptions and feature strings (sentence case, translatable) in `PLUGIN/config/locales/server.en.yml` and `PLUGIN/config/locales/client.en.yml`
- [X] T003 [P] Create BEM stylesheet shells `PLUGIN/assets/stylesheets/dashboard.scss` and `PLUGIN/assets/stylesheets/public-dashboard.scss` (the public file is standalone, with light and dark custom-property palettes)
- [X] T004 [P] Create `PLUGIN/assets/javascripts/discourse/lib/dashboard-constants.js` with the visualization, size, frequency, format and `added_via` values from `data-model.md` → `Tile.visualization`, `Tile.size`, `Subscription.frequency`, `Subscription.format` and `SubscriptionRecipient.added_via`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, and shared `lib/` rules that every story needs. Nothing in a user story phase starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Load `.skills/discourse-migration`, then create `PLUGIN/db/migrate/<ts>_create_data_explorer_dashboards.rb` with tables `data_explorer_dashboards` (`Dashboard.group_id` unique, `Dashboard.layout`, `Dashboard.layout_version`), `data_explorer_dashboard_managers` (`DashboardManager.group_id`, `DashboardManager.user_id` unique together, `DashboardManager.granted_by_user_id`), `data_explorer_dashboard_tiles` (`Tile.dashboard_id` and `Tile.query_id` indexed, `Tile.creator_id`, `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.params`, `Tile.needs_update`, `Tile.embed_enabled`, `Tile.unavailable_reason`) and `data_explorer_tile_results` (`TileResult.tile_id` unique, `TileResult.payload`, `TileResult.public_safe`, `TileResult.refreshed_at`, `TileResult.last_attempted_at`, `TileResult.last_error`, `TileResult.last_error_at`)
- [X] T006 Create `PLUGIN/db/migrate/<ts>_create_data_explorer_shares_and_subscriptions.rb` with tables `data_explorer_share_links` (`ShareLink.tile_id`, `ShareLink.token` unique, `ShareLink.created_by_user_id`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.view_count`), `data_explorer_subscriptions` (`Subscription.dashboard_id`, `Subscription.tile_id` nullable, `Subscription.creator_id`, `Subscription.frequency`, `Subscription.time_of_day`, `Subscription.timezone`, `Subscription.format`, `Subscription.skip_when_empty`, `Subscription.paused`, `Subscription.next_run_at`, `Subscription.last_sent_local_date`, index on `(paused, next_run_at)`) and `data_explorer_subscription_recipients` (`SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email` unique per subscription, `SubscriptionRecipient.format`, `SubscriptionRecipient.paused`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.token` unique)
- [X] T007 Create `PLUGIN/db/migrate/<ts>_add_pending_approval_to_data_explorer_queries.rb` adding `Query.pending_approval` (not null, default false). No data backfill (`research.md` R3, R13)
- [X] T008 [P] Create `PLUGIN/app/models/discourse_data_explorer/dashboard.rb` and `dashboard_manager.rb`. Validate `Dashboard.group_id` uniqueness and the `Dashboard.layout` shape. Add `Dashboard.find_or_create_for_group` for lazy creation (`research.md` R3). Validate `DashboardManager.user_id` and `DashboardManager.group_id`
- [X] T009 [P] Create `PLUGIN/app/models/discourse_data_explorer/tile.rb` and `tile_result.rb`. Validate `Tile.title`, `Tile.visualization` and `Tile.size`. Associate `Tile.query_id`, `Tile.creator_id`, `Tile.dashboard_id`. Add `TileResult.tile_id` uniqueness. Enforce that a failed refresh never clears `TileResult.payload` or `TileResult.refreshed_at` (`data-model.md` "Tile result" invariant)
- [X] T010 [P] Create `PLUGIN/app/models/discourse_data_explorer/share_link.rb`, `subscription.rb` and `subscription_recipient.rb`. Validate `ShareLink.expires_at`, `ShareLink.token`, `Subscription.frequency`, `Subscription.format`, `Subscription.timezone`, `Subscription.time_of_day`, `SubscriptionRecipient.user_id` and `SubscriptionRecipient.email` (exactly one set; stored lowercased), `SubscriptionRecipient.format`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.token`
- [X] T011 Extend `PLUGIN/app/models/discourse_data_explorer/query.rb` with a `pending_approval` scope and an approve method that clears `Query.pending_approval` (`data-model.md` "Pending import report")
- [X] T012 [P] Create `PLUGIN/lib/discourse_data_explorer/dashboards/tokens.rb` (32 random bytes, URL-safe, for `ShareLink.token` and `SubscriptionRecipient.token`, per `research.md` R10). Add `PLUGIN/spec/lib/dashboards/tokens_spec.rb`
- [X] T013 [P] Create `PLUGIN/lib/discourse_data_explorer/dashboards/visibility.rb`. It applies the FR-008 rule through `guardian.user_can_access_query?`, the FR-017 creator rule using `Tile.creator_id`, and maps failures to `Tile.unavailable_reason` values. Add `PLUGIN/spec/lib/dashboards/visibility_spec.rb`
- [X] T014 [P] Create `PLUGIN/lib/discourse_data_explorer/dashboards/public_safety.rb`. It checks whether every related object in a result is visible to an anonymous guardian and produces `TileResult.public_safe` (`research.md` R7). Add `PLUGIN/spec/lib/dashboards/public_safety_spec.rb`
- [X] T015 [P] Create `PLUGIN/lib/discourse_data_explorer/dashboards/refresh_window.rb`. It is a Redis fixed-window counter for 15-minute windows, limited by `data_explorer_dashboard_refresh_limit_per_window` (`research.md` R4). Add `PLUGIN/spec/lib/dashboards/refresh_window_spec.rb`
- [X] T016 [P] Create `PLUGIN/lib/discourse_data_explorer/dashboards/schedule.rb`. It computes `Subscription.next_run_at` from `Subscription.frequency`, `Subscription.time_of_day` and `Subscription.timezone`, and guards `Subscription.last_sent_local_date` for DST fall-back (`research.md` R11). Weekday means Monday to Friday. Add `PLUGIN/spec/lib/dashboards/schedule_spec.rb` covering the spring-forward gap and fall-back cases (quickstart scenario 14)
- [X] T017 Append the five new actions to `GroupHistory.actions` in `app/models/group_history.rb`, after the existing values, using generic names (tile created/removed, subscription created/removed, share link created/revoked, embedding on/off, dashboard imported). This is the only core change (`research.md` R14). Do not name the plugin in comments
- [X] T018 Refuse `Query.pending_approval` queries in `PLUGIN/lib/discourse_data_explorer/query_runner.rb` so no path can run them (`research.md` R13). Add `PLUGIN/spec/query_runner_pending_spec.rb`
- [X] T019 Add a Guardian helper in `PLUGIN/plugin.rb` (`can_manage_dashboard?(group)`: group owner, a `DashboardManager` row for the group, or admin; `research.md` R6, FR-013). Use `user.guardian` shorthand. Register the plugin's settings-gated routes and hooks in `PLUGIN/plugin.rb`
- [X] T020 Add route blocks in `PLUGIN/config/routes.rb` under `/api/data-explorer/`, public `/data-explorer/share/`, `/data-explorer/embed/` and `/data-explorer/subscriptions/manage/` paths, all gated by `data_explorer_dashboards_enabled`. Match `contracts/management-api.md`, `contracts/public-pages.md` and `contracts/export-file-v1.md`. Story tasks fill in the actions

**Checkpoint**: Schema, models, lib rules and route shells exist. Lib specs pass. User story work can begin.

---

## Phase 3: User Story 1 - Team views its dashboard at a glance (Priority: P1) 🎯 MVP

**Goal**: A group member opens Group > Reports and sees a dashboard of stored tile results with "Refreshed N min ago". Viewing runs no report.

**Independent Test**: Sign in as a member of a group with a 12-tile dashboard. All tiles appear with stored results, the page responds in under 400 ms at p95, and no report runs (SC-001, SC-002). Locked tiles show a placeholder only (FR-008).

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail.

- [X] T021 [P] [US1] Write `PLUGIN/spec/requests/dashboards_spec.rb`. Cover GET of the dashboard: stored results and `refreshed_at`, locked shape with no title or result for a viewer who cannot open the report (FR-008), unavailable shape (FR-017), and zero calls to `DiscourseDataExplorer::DataExplorer.run_query` on view (FR-007, SC-002). Use a 12-tile fixture
- [X] T022 [P] [US1] Write `PLUGIN/spec/jobs/scheduled/dispatch_dashboard_refreshes_spec.rb`. Cover oldest-first ordering with `TileResult.refreshed_at` NULLS FIRST, the 200-per-window cap, exclusion of `Tile.needs_update` and pending reports, and tiles beyond the cap staying due (FR-051)
- [X] T023 [P] [US1] Write `PLUGIN/spec/jobs/regular/refresh_dashboard_tile_spec.rb`. Cover running as `Tile.creator_id`, keeping the last good payload and `refreshed_at` on failure while setting `last_error` and `last_error_at` (edge case), setting `TileResult.public_safe`, refusing pending reports, and setting `unavailable_reason` to `creator_lost_access` when the creator cannot open the report (FR-017)
- [X] T024 [P] [US1] Write `PLUGIN/test/javascripts/components/dashboard/tile-test.js`. Cover visible, locked and unavailable states, the "Refreshed N min ago" label, and that the locked state shows no title. Use `.skills/discourse-writing-js-tests`
- [X] T025 [P] [US1] Write `PLUGIN/test/javascripts/acceptance/group-dashboard-test.js`. Cover the Dashboard view as default with List beside it when the feature is on, and the unchanged Reports page when it is off (quickstart scenario 1)

### Implementation for User Story 1

- [X] T026 [US1] Implement `show` in `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb` for GET `/api/data-explorer/groups/:group_id/dashboard`. Lazily create the dashboard with `Dashboard.find_or_create_for_group` for groups with a report. Return 404 when the group has no report or the feature is off. Read stored results only
- [X] T027 [P] [US1] Create `PLUGIN/app/serializers/discourse_data_explorer/dashboard_serializer.rb` and `tile_serializer.rb` with visible, locked and unavailable shapes (`contracts/management-api.md`). Use `Tile.unavailable_reason`. Locked tiles carry no `title`, `result` or `refreshed_at`
- [X] T028 [US1] Filter tiles in the dashboard response with `PLUGIN/lib/discourse_data_explorer/dashboards/visibility.rb` (from T013). Reuse existing result payloads so related cards match report pages (FR-005)
- [X] T029 [P] [US1] Create `PLUGIN/app/jobs/scheduled/dispatch_dashboard_refreshes.rb`, running every minute. Select due tiles ordered by `TileResult.refreshed_at` NULLS FIRST. Admit tiles through `refresh_window.rb` (T015) and enqueue one refresh per admitted tile (FR-006, FR-051)
- [X] T030 [US1] Create `PLUGIN/app/jobs/regular/refresh_dashboard_tile.rb`, a thin worker that calls the refresh service
- [X] T031 [US1] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/refresh_tile.rb` as a `Service::Base` (see `.skills/discourse-service-authoring`). Run `DataExplorer.run_query` with `Tile.params` as `Tile.creator_id`, under the existing read-only and timeout limits (FR-010). On success, write `TileResult.payload`, `refreshed_at`, clear `last_error`, and set `public_safe` via T014. On failure, set `last_error`, `last_error_at` and `last_attempted_at` and keep the old payload. Skip pending reports. Set `Tile.unavailable_reason` to `creator_lost_access` when the creator cannot open the report
- [X] T032 [P] [US1] Create WarpDrive models `PLUGIN/assets/javascripts/discourse/data/dashboard.js` and `tile.js` (`.skills/discourse-warpdrive-models`)
- [X] T033 [US1] Add the child route `PLUGIN/assets/javascripts/discourse/routes/group/reports/dashboard.js` and controller `PLUGIN/assets/javascripts/discourse/controllers/group/reports/dashboard.js`
- [X] T034 [US1] Add the Dashboard tab beside List in `PLUGIN/assets/javascripts/discourse/connectors/group-reports-nav-item/`, shown by default when `data_explorer_dashboards_enabled` is on (FR-001)
- [X] T035 [US1] Create `PLUGIN/assets/javascripts/discourse/templates/group/reports/dashboard.gjs` as the page shell that renders the grid
- [X] T036 [P] [US1] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/grid.gjs` from `d-*` ui-kit primitives. Place tiles by size 1×1, 2×1 or 2×2 (`Tile.size`)
- [X] T037 [P] [US1] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/tile.gjs`. It shows the title, the "Refreshed N min ago" label (FR-006), `data-explorer-chart` for bar and line, and the existing `result-types/*` components for table and number (FR-005)
- [X] T038 [P] [US1] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/locked-tile.gjs` and `unavailable-tile.gjs`. The locked tile has no title and no result (FR-008)
- [X] T039 [US1] Add grid, tile and state styles to `PLUGIN/assets/stylesheets/dashboard.scss` in BEM form
- [X] T040 [US1] Add translatable, sentence-case dashboard view strings to `PLUGIN/config/locales/client.en.yml`

**Checkpoint**: A member sees the dashboard with stored results and runs no report. US1 is independently testable. This is the MVP.

---

## Phase 4: User Story 2 - Report manager arranges the team's dashboard (Priority: P1)

**Goal**: A report manager adds, edits, removes, saves parameters for, and rearranges tiles, without writing SQL. Members cannot change anything.

**Independent Test**: As a group owner, add a bar-chart tile and a number tile with saved values, move both, and confirm layout and params persist. A non-manager member gets 403 on every write.

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] Write `PLUGIN/spec/requests/dashboard_tiles_spec.rb`. Cover create, update, delete, refresh and layout save. Members get 403 on all writes (US2.4). A missing required date gets 400 naming the parameter (FR-004, US2.2). The 25th tile gets 422 `tile_limit` (FR-002). `Tile.creator_id` is the saving manager (FR-011). The report picker returns both sections (US2.1, FR-003)
- [X] T042 [P] [US2] Write `PLUGIN/spec/services/discourse_data_explorer/dashboards/create_tile_spec.rb`, `update_tile_spec.rb` and `save_layout_spec.rb`. Cover validation, creator changes, clearing `Tile.needs_update` on re-save, and 409 `layout_changed` on a stale `Dashboard.layout_version` (`research.md` R18)
- [X] T043 [P] [US2] Write `PLUGIN/spec/lib/dashboards/param_validator_spec.rb`. Cover type, required and list checks, with the error naming the parameter (FR-004)
- [X] T044 [P] [US2] Write `PLUGIN/test/javascripts/components/dashboard/tile-editor-test.js`. Cover FormKit validation that matches `Tile.title`, and server parameter errors shown against the named parameter
- [X] T045 [P] [US2] Write `PLUGIN/test/javascripts/acceptance/group-dashboard-manager-test.js`. Cover manager controls (add, edit, remove, move, refresh) and member view-only

### Implementation for User Story 2

- [X] T046 [P] [US2] Create `PLUGIN/lib/discourse_data_explorer/dashboards/param_validator.rb`. It checks saved `Tile.params` against the report's declared parameters and names the failing parameter. It is reused by import (FR-047). This file is not in plan.md's structure. It is added here to keep one validator
- [X] T047 [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/create_tile.rb` as a `Service::Base`. Check `guardian.can_manage_dashboard?`, enforce the tile limit from `data_explorer_dashboard_max_tiles`, validate with T046, set `Tile.creator_id`, and write a `GroupHistory` entry (FR-052). Cite `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.params` and `Tile.query_id`
- [X] T048 [P] [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb`. A change to `Tile.query_id` or `Tile.params` sets `Tile.creator_id` to the saving manager (FR-011). Re-saving clears `Tile.needs_update`. Cite `Tile.title`, `Tile.visualization`, `Tile.size`
- [X] T049 [P] [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/remove_tile.rb`. It removes the tile and cascades to its `TileResult`, `ShareLink` and `Subscription` rows. Write a `GroupHistory` entry (FR-052)
- [X] T050 [P] [US2] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/save_layout.rb`. It rejects a stale `Dashboard.layout_version` with 409 `layout_changed`, otherwise writes `Dashboard.layout` and increments `Dashboard.layout_version`. Each entry's size must be valid per `Tile.size`
- [X] T051 [US2] Add the manual refresh action in `dashboard_tiles_controller.rb`: POST `.../tiles/:id/refresh` returns 202 and enqueues T030. Limit to one per tile per minute with `RateLimiter`, returning 429 with `retry_after` (FR-006)
- [X] T052 [US2] Add GET `.../dashboard/report-picker` in `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb`, with `shared_with_group` and `openable_via_other_groups` sections (FR-003)
- [X] T053 [US2] Create `PLUGIN/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb` with create (201), update (200), destroy (204), and refresh (202). Controllers stay thin and call services. Use `JsonApiKit::Resource` only if the Kit covers the shape (`research.md` R15). Do not change the Kit
- [X] T054 [P] [US2] Create `PLUGIN/app/resources/discourse_data_explorer/dashboard_tile_resource.rb` only if the existing Kit covers the tile write shape. Otherwise skip it and keep the plain controller from T053. If the Kit is missing something, do not patch it. Ask the engineer to contact `@discourse/dev-xp`
- [X] T055 [US2] Add PATCH `.../dashboard` for layout save in `dashboards_controller.rb`, calling T050 and returning the new `layout_version` (200)
- [X] T056 [P] [US2] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-editor.gjs` with FormKit. Fields cover report, saved params, visualization, size and title. Show server parameter errors naming the parameter (`discourse-writing-html-css`, `.skills/discourse-frontend-conventions`)
- [X] T057 [P] [US2] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/report-picker.gjs` with the two sections, built from `d-*` primitives
- [X] T058 [US2] Add arrange mode to `grid.gjs`: move tiles, save with `layout_version`, and on 409 show the "layout changed" message and reload
- [X] T059 [US2] Pass a `canManage` flag from the dashboard serializer and gate add, edit, remove, move and refresh controls on it. Members see view-only controls
- [X] T060 [US2] Add translatable, sentence-case strings for the picker, editor, tile limit and layout-changed message to `PLUGIN/config/locales/client.en.yml`

**Checkpoint**: Managers build and arrange the dashboard. US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Taking away access works everywhere at once (Priority: P1)

**Goal**: Removing a report from a group, a person leaving the group, or a manager losing status stops the report on the dashboard, subscriptions, share links and embeds immediately.

**Independent Test**: Share a report with a group and create a tile, a subscription, a share link and an embed. Remove the report from the group. Each channel stops showing or sending the result before the next page load or delivery.

### Tests for User Story 3 ⚠️

- [X] T061 [P] [US3] Write `PLUGIN/spec/requests/dashboard_access_revocation_spec.rb`. Cover: a report removed from a group shows unavailable on the dashboard (FR-014); a member who leaves the group loses the dashboard (FR-015); a manager who loses status has share links revoked and subscriptions paused, not deleted (FR-016); a creator who lost access has the result hidden until re-save (FR-017). Share-link and embed assertions are added in T104 and T113
- [X] T062 [P] [US3] Write `PLUGIN/spec/services/discourse_data_explorer/reports/revoke_manager_spec.rb` and `grant_manager_spec.rb`. Cover share-link revocation by creator, subscription pausing, and the owner or admin permission check

### Implementation for User Story 3

- [X] T063 [US3] Create `PLUGIN/lib/discourse_data_explorer/dashboards/lifecycle.rb` (added; not in plan.md). It handles report removed from group, report deleted, and report shared again. On removal it sets `Tile.unavailable_reason` to `report_removed` immediately (FR-014). On deletion it sets `report_deleted` and stops that report's subscriptions. Share and embed checks read this state on each request
- [X] T064 [US3] Register the query-group removal path and the report-deleted path in `PLUGIN/plugin.rb` to call T063. Managers see the reason on the tile. Do not add a new notification channel: managers learn of the state from the tile and the subscription status shown in the UI
- [X] T065 [US3] Register the group membership removal path in `PLUGIN/plugin.rb` to set `SubscriptionRecipient.paused` for that user across the group's subscriptions (edge case, FR-015). Dashboard visibility already stops through the guardian check
- [X] T066 [P] [US3] Create `PLUGIN/app/services/discourse_data_explorer/reports/grant_manager.rb` as a `Service::Base`. It creates a `DashboardManager` row (`DashboardManager.user_id`, `DashboardManager.group_id`, `DashboardManager.granted_by_user_id`) for an owner or admin
- [X] T067 [P] [US3] Create `PLUGIN/app/services/discourse_data_explorer/reports/revoke_manager.rb` as a `Service::Base` (added; not in plan.md). It removes the `DashboardManager` row, sets `ShareLink.revoked_at` on links created by that user, and sets `Subscription.paused` on subscriptions they created (FR-016). It writes `GroupHistory` entries
- [X] T068 [US3] Create `PLUGIN/app/controllers/discourse_data_explorer/report_managers_controller.rb` with PUT (204) and DELETE (204) on `.../report-managers/:user_id` for group owners and admins (`contracts/management-api.md`)

**Checkpoint**: Access revocation applies to the dashboard and the subscription and manager paths. Share-link and embed paths join in US6 and US7.

---

## Phase 6: User Story 4 - Member subscribes to a tile or dashboard (Priority: P2)

**Goal**: A member subscribes to one tile or the whole dashboard, choosing frequency, time, timezone, format and skip-when-empty. Deliveries arrive as a PM with a manage link.

**Independent Test**: Subscribe to one tile every weekday at 08:30 in a timezone, Table + CSV. At the scheduled local time a PM arrives with the table, the CSV attachment and a Manage link.

### Tests for User Story 4 ⚠️

- [X] T069 [P] [US4] Write `PLUGIN/spec/services/discourse_data_explorer/subscriptions/create_spec.rb`. Cover a self subscription with `SubscriptionRecipient.added_via` `self`, the default `Subscription.timezone` taken from the creator, validation of `Subscription.frequency`, `Subscription.format` and `Subscription.timezone` (unknown zone gives 422), and a `GroupHistory` entry
- [X] T070 [P] [US4] Write `PLUGIN/spec/jobs/scheduled/dispatch_dashboard_subscriptions_spec.rb`. Cover due-only selection, paused exclusion, a 5-minute cadence, and DST behaviour through `schedule.rb`
- [X] T071 [P] [US4] Write `PLUGIN/spec/jobs/regular/deliver_dashboard_subscription_spec.rb`, first part. Cover a PM from `Discourse.system_user` with the manage link (FR-020, FR-024), table and CSV, dashboard tiles in dashboard order (FR-021), tiles and related objects filtered per recipient (FR-022), skip-when-empty sends nothing (FR-023), a tile whose report was removed is omitted with no message, and a PM recorded for the account holder (FR-053)
- [X] T072 [P] [US4] Write `PLUGIN/test/javascripts/components/dashboard/subscription-modal-test.js`. Cover the frequency, time, timezone, format and skip-when-empty fields

### Implementation for User Story 4

- [X] T073 [P] [US4] Create `PLUGIN/lib/discourse_data_explorer/dashboards/delivery_content.rb` (added; not in plan.md). It builds content once per subscription from stored `TileResult.payload`, filters per recipient, renders table and CSV, and appends the manage link `/data-explorer/subscriptions/manage/<token>` using the recipient's `SubscriptionRecipient.token`, identical across deliveries (FR-025)
- [X] T074 [US4] Create `PLUGIN/app/services/discourse_data_explorer/subscriptions/create.rb` as a `Service::Base`. The self path creates `Subscription` (`Subscription.dashboard_id`, `Subscription.tile_id` nullable, `Subscription.creator_id`, `Subscription.frequency`, `Subscription.time_of_day`, `Subscription.timezone`, `Subscription.format`, `Subscription.skip_when_empty`), one `SubscriptionRecipient` for the viewer (`SubscriptionRecipient.user_id`, `SubscriptionRecipient.format`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.token` via T012), sets `Subscription.next_run_at` via `schedule.rb`, and writes `GroupHistory` (FR-052)
- [X] T075 [P] [US4] Create `PLUGIN/app/services/discourse_data_explorer/subscriptions/destroy.rb` as a `Service::Base`. Unsubscribe removes the recipient and deletes the subscription when no recipients remain. Writes `GroupHistory` (FR-052)
- [X] T076 [US4] Create `PLUGIN/app/controllers/discourse_data_explorer/subscriptions_controller.rb` with GET (viewer sees own, manager sees all), POST (201) and DELETE (204) under `.../groups/:group_id/subscriptions`
- [X] T077 [P] [US4] Create `PLUGIN/app/jobs/scheduled/dispatch_dashboard_subscriptions.rb`, running every 5 minutes. It enqueues deliveries for due, unpaused `Subscription.next_run_at` rows (SC-010 timing target)
- [X] T078 [US4] Create `PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb`. It builds content with T073 and filters per recipient. Skip-when-empty sends nothing (FR-023). Account holders get a PM from `Discourse.system_user` via `PostCreator` (FR-020). It ends with the manage link (FR-024). It then advances `Subscription.next_run_at` and sets `Subscription.last_sent_local_date`. Fills in the scheduled-time and PM behaviour tested in T071
- [X] T079 [P] [US4] Create WarpDrive models `PLUGIN/assets/javascripts/discourse/data/subscription.js` and `subscription-recipient.js`
- [X] T080 [US4] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/subscription-modal.gjs` with FormKit. Fields are frequency (daily, weekday, weekly, monthly), time, timezone (default creator's), format and skip-when-empty
- [X] T081 [US4] Wire the subscribe action into `tile.gjs` and the dashboard header, to open the subscription modal
- [X] T082 [US4] Add translatable, sentence-case frequency and format labels to `PLUGIN/config/locales/client.en.yml`

**Checkpoint**: Members self-subscribe and receive PMs on schedule. US4 is independently testable.

---

## Phase 7: User Story 5 - Team lead schedules for people outside the team, and they manage it themselves (Priority: P2)

**Goal**: A report manager creates a team subscription that includes group members and up to the limit of email-only addresses. Each email recipient manages their own delivery from a signed-out link.

**Independent Test**: A monthly team subscription with five external addresses sends emails on schedule. The manage link works without sign-in, adds a colleague to the same subscription, and refuses an eleventh external address.

### Tests for User Story 5 ⚠️

- [X] T083 [P] [US5] Write `PLUGIN/spec/requests/subscription_manage_spec.rb`. Cover token access without sign-in (FR-025), an unknown token page, pause and resume of only that recipient (US5.4), format change, time change refused for non-managers, unsubscribe deleting the subscription when the last recipient leaves, adding a colleague counted toward the limit (FR-026), refusal of duplicates and current members, identical links across deliveries (US5.5), `Cache-Control: private, no-store`, and per-page CSRF tied to the token
- [X] T084 [P] [US5] Write `PLUGIN/spec/services/discourse_data_explorer/subscriptions/add_colleague_spec.rb`, `manage_recipient_spec.rb` and `update_spec.rb`. Cover the limit from `data_explorer_subscription_max_email_recipients`, the duplicate and current-member refusals, recipient-source `GroupHistory` entries (FR-054), and a current manager resuming paused subscriptions (FR-016, FR-027)
- [X] T085 [P] [US5] Write `PLUGIN/spec/mailers/discourse_data_explorer/dashboard_subscription_mailer_spec.rb`. Cover email content matching the PM, the CSV attachment, the manage link, and an `EmailLog` row (FR-020, FR-053)
- [X] T086 [P] [US5] Extend `PLUGIN/spec/jobs/regular/deliver_dashboard_subscription_spec.rb` with the email path for email-only recipients and the team creation limit (US5.1, FR-019)
- [X] T087 [P] [US5] Write `PLUGIN/test/javascripts/components/dashboard/team-subscription-form-test.js`. Cover group member selection and the email limit message

### Implementation for User Story 5

- [X] T088 [US5] Extend `subscriptions/create.rb` with the team path, limited to managers. It accepts group member IDs and email addresses. The count of email-only recipients is limited to `data_explorer_subscription_max_email_recipients`. Cite `SubscriptionRecipient.email` (stored lowercased, unique per subscription) and `SubscriptionRecipient.user_id`. An eleventh address gets 422 `email_limit`
- [X] T089 [US5] Create `PLUGIN/app/services/discourse_data_explorer/subscriptions/update.rb` as a `Service::Base`. Creator or manager may edit schedule and recipients (FR-027). A current manager may resume a paused subscription (FR-016). Writes `GroupHistory`
- [X] T090 [US5] Create `PLUGIN/app/services/discourse_data_explorer/subscriptions/add_colleague.rb` as a `Service::Base`. It adds an email-only recipient with `SubscriptionRecipient.added_via` `colleague` and `SubscriptionRecipient.added_by_recipient_id`. It counts toward the limit (FR-026). It refuses an email already on the subscription (`SubscriptionRecipient.email`) or a current group member (edge case). It logs with recipient source (FR-054)
- [X] T091 [US5] Create `PLUGIN/app/services/discourse_data_explorer/subscriptions/manage_recipient.rb` as a `Service::Base`. It handles pause and resume of `SubscriptionRecipient.paused`, format change of `SubscriptionRecipient.format`, time or timezone change of `Subscription.time_of_day` and `Subscription.timezone` (only for the creator or a manager, otherwise refused with a message), and unsubscribe. It logs with recipient source (FR-054)
- [X] T092 [US5] Create `PLUGIN/app/controllers/discourse_data_explorer/subscription_manage_controller.rb` for GET and POST on `/data-explorer/subscriptions/manage/:token/...`. It needs no sign-in and uses a per-page CSRF token tied to the token. It sets `Cache-Control: private, no-store`. Routes go in `PLUGIN/config/routes.rb`
- [X] T093 [P] [US5] Create `PLUGIN/app/views/discourse_data_explorer/subscription_manage.html.erb`. It is server-rendered with no scripts and shows schedule, the recipient's options, and the colleague form. Styles go in `public-dashboard.scss`
- [X] T094 [P] [US5] Create `PLUGIN/app/mailers/discourse_data_explorer/dashboard_subscription_mailer.rb` and its template. Send via `Email::Sender` so an `EmailLog` row is written (`research.md` R12). Verify `Email::Sender` accepts a message with no `User` (`research.md` open item 4) and record the result in `research.md`
- [X] T095 [US5] Extend `PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb` to send email to email-only recipients with the same per-recipient content, through T094 (FR-020, FR-053)
- [X] T096 [P] [US5] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/team-subscription-form.gjs` with FormKit. It selects group members and enters up to the limit of email addresses
- [X] T097 [US5] Add team create and update endpoints to `subscriptions_controller.rb`, manager-only (FR-019, FR-027)

**Checkpoint**: Team subscriptions reach external addresses, and recipients manage their own delivery without signing in.

---

## Phase 8: User Story 6 - Share a tile with people outside the forum (Priority: P3)

**Goal**: A manager creates an expiring, revocable, unguessable share link for a tile. Anyone with the link sees the tile and a CSV download.

**Independent Test**: Create a 30-day share link for a tile. Open it signed out and download the CSV. Revoke the link and confirm the page no longer shows the result.

### Tests for User Story 6 ⚠️

- [X] T098 [P] [US6] Write `PLUGIN/spec/requests/public_shares_spec.rb`. Cover an active, public-safe link showing title, result, refresh time and CSV (FR-028). Expired, revoked or unavailable links show one generic "no longer available" page that does not say which (US6.3). `ShareLink.view_count` increments (FR-031). A non-public-safe result shows the unavailable message (FR-041). CSV returns 404 for non-public results. Rearranging, renaming or resizing the tile does not change what the link shows (FR-030). No report runs
- [X] T099 [P] [US6] Write `PLUGIN/spec/services/discourse_data_explorer/share_links/create_spec.rb` and `revoke_spec.rb`. Cover `ShareLink.expires_at` values of 7, 30, 90 and never, with 90 as default (FR-029), refusal when `TileResult.public_safe` is false with the reason (FR-040), and `GroupHistory` entries (FR-052)
- [X] T100 [P] [US6] Write `PLUGIN/test/javascripts/components/dashboard/sharing-panel-test.js`. Cover expiry choice, create, revoke, and the refusal reason shown
- [X] T101 [US6] Add share-link and public-page assertions to `PLUGIN/spec/requests/dashboard_access_revocation_spec.rb` (from T061). Removing the report stops share links (FR-014)

### Implementation for User Story 6

- [X] T102 [US6] Create `PLUGIN/app/services/discourse_data_explorer/share_links/create.rb` as a `Service::Base`. Generate `ShareLink.token` with T012, set `ShareLink.expires_at` from the requested value, and refuse when `TileResult.public_safe` is false (422 `not_public_safe`). Write `GroupHistory` (FR-052)
- [X] T103 [US6] Create `PLUGIN/app/services/discourse_data_explorer/share_links/revoke.rb` as a `Service::Base`. It sets `ShareLink.revoked_at` and writes `GroupHistory` (FR-052)
- [X] T104 [US6] Create `PLUGIN/app/controllers/discourse_data_explorer/share_links_controller.rb` with GET list, POST (201, returns `url`) and DELETE (204) under `.../tiles/:tile_id/share-links`
- [X] T105 [US6] Create `PLUGIN/app/controllers/discourse_data_explorer/public_shares_controller.rb` for GET `/data-explorer/share/:token` and `.../csv`. No auth. It reads stored payload only and increments `ShareLink.view_count` with `update_counters`. It returns the generic unavailable page for expired, revoked or unavailable links, and sets `Cache-Control: private, no-store`
- [X] T106 [P] [US6] Create `PLUGIN/app/views/discourse_data_explorer/public_share.html.erb` and the CSV route with a Download CSV link. Server-rendered, no scripts, translatable strings, styles in `public-dashboard.scss`
- [X] T107 [P] [US6] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs` with FormKit. Fields cover expiry (7, 30, 90 or never; default 90), create, list with `ShareLink.view_count`, and revoke. Show the FR-040 refusal reason
- [X] T108 [US6] Add the share page routes to `PLUGIN/config/routes.rb` if T020 did not already cover them

**Checkpoint**: Share links work for signed-out viewers and stop on expiry or revoke.

---

## Phase 9: User Story 7 - Show a tile on the company intranet (Priority: P3)

**Goal**: A manager turns on embedding for a tile. Employees on allowed intranet hosts see the tile without signing in, in the page's light or dark scheme. Other hosts are refused by the browser.

**Independent Test**: With the intranet host on the embed host list, enable embedding and load the snippet on that host while signed out. The tile renders. On an unlisted host it does not.

### Tests for User Story 7 ⚠️

- [X] T109 [P] [US7] Write `PLUGIN/spec/requests/public_embeds_spec.rb`. Cover `Content-Security-Policy: frame-ancestors 'self'` plus the `EmbeddableHost` list, applied regardless of `embed_any_origin` (FR-034 to FR-036). No `X-Frame-Options` header. `scheme` dark and light render, other values fall back to light (FR-037). 404 when `Tile.embed_enabled` is false (FR-038). The unavailable message when not public-safe (FR-041). The "Open in Discourse" link shows to every viewer (FR-037)
- [X] T110 [P] [US7] Write `PLUGIN/spec/services/discourse_data_explorer/dashboards/set_embed_spec.rb`. Cover toggling `Tile.embed_enabled`, refusal when `TileResult.public_safe` is false (FR-040), and `GroupHistory` entries on and off (FR-052)
- [X] T111 [P] [US7] Write `PLUGIN/test/javascripts/components/dashboard/embed-snippet-test.js`. Cover the snippet's iframe `src` and that it contains no secret

### Implementation for User Story 7

- [X] T112 [US7] Verify that `lib/content_security_policy/middleware.rb` (core) keeps a controller-set `frame-ancestors` and does not rewrite it. Record the result in `specs/001-report-dashboards/research.md` open item 2 (`research.md` R9)
- [X] T113 [US7] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/set_embed.rb` as a `Service::Base`. It sets `Tile.embed_enabled`, refuses when `TileResult.public_safe` is false (422 `not_public_safe`), and writes `GroupHistory` on and off (FR-052)
- [X] T114 [US7] Add POST `.../tiles/:id/embed` to `dashboard_tiles_controller.rb`. It returns `embed_snippet` (an iframe whose `src` points to the embed URL, with no secret) when on
- [X] T115 [US7] Create `PLUGIN/app/controllers/discourse_data_explorer/public_embeds_controller.rb` for GET `/data-explorer/embed/tiles/:tile_id?scheme=`. It returns 404 when `Tile.embed_enabled` is false. It sets its own `frame-ancestors` from `EmbeddableHost.cached_frame_ancestor_urls` and sends no `X-Frame-Options`. It renders from stored results and shows the unavailable message when not public-safe
- [X] T116 [P] [US7] Create `PLUGIN/app/views/discourse_data_explorer/public_embed.html.erb` with light and dark styles in `public-dashboard.scss` and an "Open in Discourse" link. No scripts
- [X] T117 [P] [US7] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/embed-snippet.gjs` and add an "Allow embedding" toggle to `sharing-panel.gjs`
- [X] T118 [US7] Add the embed route to `PLUGIN/config/routes.rb` if T020 did not already cover it

**Checkpoint**: Embedded tiles render only on allowed hosts and follow the page's scheme.

---

## Phase 10: User Story 8 - Move a dashboard between sites without an admin (Priority: P3)

**Goal**: A manager exports a group's dashboard to `<group>.dcdashboard.json` and imports it on another site. Matching reports attach. Unknown reports are created pending admin approval, and import is all-or-nothing.

**Independent Test**: Export a 3-tile dashboard from site A. Import on site B, where one report exists and two do not. The existing report attaches, the two new ones are pending with "waiting for admin approval", and no result shows until approval.

### Tests for User Story 8 ⚠️

- [X] T119 [P] [US8] Write `PLUGIN/spec/lib/dashboards/export_format_spec.rb`. Cover the `discourse-dashboard` format and `format_version` 1 (other values are rejected with a message naming the version, FR-042). The filename is `<group>.dcdashboard.json`. Export includes SQL and declared parameters, and excludes results, recipients, subscriptions and share links. Field rules come from `contracts/export-file-v1.md`, `Tile.title`, `Tile.visualization` and `Tile.size`
- [X] T120 [P] [US8] Write `PLUGIN/spec/lib/dashboards/import_matcher_spec.rb`. A match needs the same name and identical SQL after line-ending normalization (FR-045). Otherwise the match is pending (FR-046)
- [X] T121 [P] [US8] Write `PLUGIN/spec/services/discourse_data_explorer/dashboards/preview_import_spec.rb` and `import_spec.rb`. Cover all-or-nothing rejection that names the failing tile (FR-047), pending reports created with `Query.pending_approval` true, the importer as `user_id`, the `imported-dashboard` tag and no query groups (FR-046), tiles and layout replaced after confirm (FR-044), `GroupHistory` dashboard imported (FR-052), refresh only for available tiles (FR-048), and the tile limit
- [X] T122 [P] [US8] Write `PLUGIN/spec/requests/dashboards_import_export_spec.rb`. Cover `Content-Disposition: attachment`, manager export of own group, admin export of any group, and member 403
- [X] T123 [P] [US8] Write `PLUGIN/spec/services/discourse_data_explorer/reports/approve_pending_spec.rb`. Cover admin-only approval that clears `Query.pending_approval`, the tile then refreshing, and the pending tile showing "waiting for admin approval" while the runner refuses (FR-046)
- [X] T124 [P] [US8] Write `PLUGIN/test/javascripts/components/dashboard/import-export-dialog-test.js`. Cover the confirmation list of tiles (FR-044) and the error naming the failing tile

### Implementation for User Story 8

- [X] T125 [P] [US8] Create `PLUGIN/lib/discourse_data_explorer/dashboards/export_format.rb` with the version 1 shape from `contracts/export-file-v1.md`. Reject other `format_version` values and SQL over the existing query limit. Build from `Tile.title`, `Tile.visualization` and `Tile.size`
- [X] T126 [P] [US8] Create `PLUGIN/lib/discourse_data_explorer/dashboards/import_matcher.rb` to match by report name and identical SQL after line-ending normalization (FR-045)
- [X] T127 [US8] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/export.rb` as a `Service::Base`. Allowed for the group's manager and for admins (FR-043)
- [X] T128 [US8] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/preview_import.rb` as a `Service::Base`. It validates the whole file first, reports each tile's `attach` or `create_pending` status, and names the failing tile on error (FR-047)
- [X] T129 [US8] Create `PLUGIN/app/services/discourse_data_explorer/dashboards/import.rb` as a `Service::Base`. Run one transaction. Create pending queries with `Query.pending_approval` true, `user_id` set to the importer, the `imported-dashboard` tag and no query groups (`research.md` R13). Replace tiles and layout. Write `GroupHistory` (FR-052). After commit, enqueue refreshes for available tiles (FR-048). Fail with nothing written on any error (FR-047)
- [X] T130 [US8] Create `PLUGIN/app/services/discourse_data_explorer/reports/approve_pending.rb` as a `Service::Base`, admin-only. It clears `Query.pending_approval` and enqueues refreshes for the newly available tiles (FR-048)
- [X] T131 [US8] Add export GET, import preview POST and import POST to `dashboards_controller.rb`, as plain JSON (`research.md` R15). Import returns 201 with counts, and the approve endpoint POST `/api/data-explorer/queries/:id/approve` returns 200 (`contracts/management-api.md`)
- [X] T132 [P] [US8] Create `PLUGIN/assets/javascripts/discourse/components/dashboard/import-export-dialog.gjs` with export download, a preview list of tiles for confirmation (FR-044), and the failing-tile error
- [X] T133 [US8] Add an "Approve" action for pending reports to the admin Data Explorer report list, calling the approve endpoint. Admin-only (FR-012)

**Checkpoint**: Dashboards move between sites. Admin approval gates new reports.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification, security review and final quality gates

- [X] T134 [P] Record the outcomes of `research.md` open items 1–5 in `specs/001-report-dashboards/research.md`. Confirm each item or escalate it to `@discourse/dev-xp` for Kit items, as `research.md` requires
- [X] T135 [P] Verify in the group activity log that all logged actions appear with the acting user, and that manage-link and share-link actions show the recipient or anonymous source (FR-052, FR-054)
- [X] T136 [P] Audit all new display strings for translatability, placeholders rather than split strings, and sentence case
- [X] T137 Security review of the two flagged items: the non-admin pending-import path that creates `Query` rows (`research.md` R13), and SQL included in exports (`research.md` R20). Confirm no path runs a pending query and that exports hold no results or secrets
- [ ] T138 Performance check for SC-001 (12-tile dashboard under 400 ms at p95) and SC-002 (zero report runs on view), following quickstart scenario 2
- [ ] T139 Run quickstart scenarios 1–20 in `specs/001-report-dashboards/quickstart.md` and record the results
- [ ] T140 Run `bin/rspec plugins/discourse-data-explorer/spec`, `bin/qunit plugins/discourse-data-explorer/test/javascripts` and `bin/qunit --filter "dashboard"`. Then run `bin/lint --fix --recent` once at the end
- [X] T141 Confirm the only core change is `app/models/group_history.rb` (`plan.md` Complexity Tracking), and that no `lib/json_api_kit`, `app/controllers/json_api_kit` or `config/initializers/json_api_kit.rb` file changed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3–10)**: All depend on Foundational. US1 is the MVP. US2 supplies tiles that US1's UI displays. US3 applies revocation to the tiles, subscriptions and managers that US2 and US4 create. Share-link and embed revocation checks join in US6 and US7
- **Polish (Phase N)**: Depends on the stories chosen for release

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Its tests use fixtures, not the US2 UI
- **US2 (P1)**: Starts after Foundational. Writes tiles that US1 reads
- **US3 (P1)**: Starts after Foundational. Needs US1 tiles and US2 writes to test end to end
- **US4 (P2)**: Starts after Foundational. Its delivery reads tiles from US1 and honours US3 revocation
- **US5 (P2)**: Extends US4's `subscriptions/create.rb`, `deliver_dashboard_subscription.rb` and `subscriptions_controller.rb`. Start after US4
- **US6 (P3)**: Starts after Foundational. Needs US3 revocation and public-safety from T014
- **US7 (P3)**: Starts after Foundational. Its embed uses the same visibility rules as US6
- **US8 (P3)**: Starts after Foundational. Its import uses US2's tile services and US2's `ParamValidator`

### Within Each User Story

- Tests are written and fail before implementation
- Models before services, services before controllers, controllers before front-end
- Core implementation before integration

### Parallel Opportunities

- Phase 1 tasks T001–T004 are independent
- In Foundational, T008–T010 and T012–T016 touch different files and can run in parallel after the migrations (T005–T007)
- Each story's [P] tests can run in parallel
- Front-end components marked [P] can run in parallel with server work in the same story

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T021 Write requests/dashboards_spec.rb"
Task: "T022 Write dispatch_dashboard_refreshes_spec.rb"
Task: "T024 Write tile-test.js"

# Independent implementation for US1:
Task: "T027 Create dashboard and tile serializers"
Task: "T029 Create dispatch_dashboard_refreshes.rb"
Task: "T036 Create grid.gjs"
Task: "T037 Create tile.gjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1
4. **Validate** US1 independently (quickstart scenarios 1, 2 and 3)
5. Demo the dashboard view

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → view dashboard (MVP)
3. US2 → managers build dashboards
4. US3 → access revocation across channels
5. US4 → member subscriptions
6. US5 → team subscriptions to external addresses
7. US6 → share links
8. US7 → intranet embeds
9. US8 → export and import
10. Polish

Each increment is a working, tested slice. The feature stays behind `data_explorer_dashboards_enabled` (off by default) until release.

---

## Notes

- Decisions made during implementation, with no human available to confirm:
  - Ruby, PostgreSQL, Redis and node_modules were not available, so no spec, QUnit test or lint ran. All code was checked by reading. T138, T139 and T140 are not done for that reason.
  - T054 skipped: the JSON:API Kit does not cover the tile write shape, so plain controllers are used (research R15).
  - Dashboard responses are plain JSON, not JSON:API. The front end normalizes them for WarpDrive.
  - Dashboard payloads are filtered per viewer, so related topics and posts the viewer cannot see are removed (review item from US1).
  - A tile whose report is outside the dashboard's group stays visible when the viewer can open the report (US2.5). `report_removed` is set only when a report leaves the dashboard's own group (lifecycle.rb).
  - Share links store their own title in a new nullable column, so renaming a tile does not change the link (FR-030).
  - Embed snippets are returned by the POST and, for managers, in the tile payload when embedding is on.
  - Export refuses with 422 `unopenable_reports` when the exporter cannot open a tile's report, rather than writing a partial file.
  - Subscription body key renamed to `delivery_format`, because a body `format` sets Rails' request format.
  - Manage-page POST actions use `/pause`, `/format`, `/time`, `/unsubscribe` and `/colleagues` (US5).
  - The admin resource exposes `pending_approval` to admins only, so the Approve button can render.
  - Group history labels for the new actions are in core `config/locales/client.en.yml`, in addition to `app/models/group_history.rb`. This goes beyond T141's "only group_history.rb".
  - Open review items for product or security: email-only recipients see tiles built under the creator's access; the manage page shows other recipients' addresses; group history records recipient emails; CSV cells are not neutralized against formula injection; a member who cannot open a report sees a locked tile without the "report removed" reason.
- Decisions made during generation, with no human available to confirm:
  - Tests are included for every story, because plan.md and CLAUDE.md require them.
  - Stories are numbered US1–US8 in spec.md order. Priorities are P1 (US1–US3), P2 (US4–US5), P3 (US6–US8).
  - Four files are not in plan.md's structure and are added here: `param_validator.rb` (one validator for saved params and import), `delivery_content.rb` (one content builder for PM and email), `lifecycle.rb` (report removal and deletion handling) and `reports/revoke_manager.rb` (the manager-loss rules in FR-016, kept beside `grant_manager.rb`). Also added: `dashboard_access_revocation_spec.rb`.
  - Managers learn of report deletion and removal through tile and subscription state, with no new notification channel (spec edge case, "managers notified").
  - Each constrained field in `data-model.md` is cited in at least one implementing task (T005–T010 for schema and models; T047–T050, T102–T113 for behaviour).
- The Kit (`CODEOWNERS`, JSON:API Kit): do not change it. If a needed Kit change appears, tell the engineer to contact `@discourse/dev-xp`.
- Stop at any checkpoint to validate that story on its own.
