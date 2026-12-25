---

description: "Task list for Report Dashboards"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md (all present). `.specify/memory/constitution.md` does not exist; binding rules come from `CLAUDE.md` and the skills it names.

**Tests**: Included. plan.md (Testing) and quickstart.md ("Specs that must exist and pass") require RSpec and QUnit coverage mapped to the success criteria, so test tasks are listed before the implementation they cover. Write them first and confirm they fail.

**Organization**: Tasks are grouped by user story (spec.md priorities) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7)
- Field citations such as `data-model.md` `DashboardTile.title` point to the canonical constraint; do not copy the constraint into code comments or tasks.

## Path Conventions

Everything is under `plugins/discourse-data-explorer/` (abbreviated **`PLUGIN/`** below) except the two core files in T018. Server code is namespaced `DiscourseDataExplorer::`. Within PLUGIN: `app/…`, `lib/discourse_data_explorer/dashboards/…`, `assets/javascripts/discourse/…`, `spec/…`, `test/javascripts/…`, per plan.md "Source Code".

## Standing rules for every task

- JSON:API Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`) is NOT touched. If a Kit gap is found, stop and tell the engineer to contact `@discourse/dev-xp` (research D-01).
- Mutations live in `Service::Base` services (skill `discourse-service-authoring`); controllers only call them.
- Every channel that serves tile data calls `DashboardTiles::Access` at request/send time; never cache an "inactive" flag (research D-05).
- No code path lets a non-admin create or alter a report (FR-016, SC-005).
- Frontend: ui-kit `d-*` primitives, FormKit, BEM, translatable sentence-case strings with placeholders, no empty backing classes.
- Run `bin/lint --fix <changed files>` before finishing each phase.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag, settings, routing and locale scaffolding

- [X] T001 Add settings `data_explorer_dashboards_enabled`, `data_explorer_dashboards_max_tiles`, `data_explorer_dashboards_max_external_recipients` to `PLUGIN/config/settings.yml`, per the Settings table in `data-model.md` (load skill `discourse-site-settings` first)
- [X] T002 [P] Create server and client locale scaffolding (setting descriptions, state labels, error messages, Sharing/Subscribe/Import strings) in `PLUGIN/config/locales/server.en.yml` and `PLUGIN/config/locales/client.en.yml`; extend as stories add strings
- [X] T003 [P] Create the empty BEM stylesheet `PLUGIN/assets/stylesheets/dashboards.scss` and register it in `PLUGIN/plugin.rb` (register_asset)
- [X] T004 Add the feature gate in `PLUGIN/plugin.rb`: a `DiscourseDataExplorer.dashboards_enabled?` helper (requires `data_explorer_enabled` too), require the new `lib/discourse_data_explorer/dashboards/*` files, and add `:token` to filtered request parameters (public-endpoints.md "Activity log and server logs")
- [X] T005 [P] Add the route skeleton for all contract endpoints (http-api.md and public-endpoints.md) in `PLUGIN/config/routes.rb`, controllers stubbed in later phases

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, the single entitlement object, manager roles and the tab shell that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (load skill `discourse-migration` first; one table per migration, explicit index names, no foreign key constraints)

- [X] T006 [P] Migration creating `data_explorer_report_managers` in `PLUGIN/db/migrate/` per `data-model.md` `ReportManager` (columns, unique `(group_id, user_id)`, `(user_id)`)
- [X] T007 [P] Migration creating `data_explorer_dashboard_tiles` in `PLUGIN/db/migrate/` per `data-model.md` `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.parameters`, `DashboardTile.position`, `DashboardTile.query_id`, `DashboardTile.embed_enabled` and the tile indexes
- [X] T008 [P] Migration creating `data_explorer_dashboard_tile_results` in `PLUGIN/db/migrate/` per `data-model.md` `DashboardTileResult.status`, `DashboardTileResult.rows`, `DashboardTileResult.claimed_until` and its indexes
- [X] T009 [P] Migration creating `data_explorer_dashboard_subscriptions` in `PLUGIN/db/migrate/` per `data-model.md` `DashboardSubscription.frequency`, `DashboardSubscription.local_time`, `DashboardSubscription.timezone`, `DashboardSubscription.day_of_week`, `DashboardSubscription.day_of_month`
- [X] T010 [P] Migration creating `data_explorer_dashboard_subscription_recipients` in `PLUGIN/db/migrate/` per `data-model.md` `DashboardSubscriptionRecipient.email`, `.format`, `.added_via`, `.next_run_at`, `.manage_salt`, `.manage_token_digest`, including the exactly-one-of `user_id`/`email` CHECK and the partial unique indexes
- [X] T011 [P] Migration creating `data_explorer_dashboard_share_links` in `PLUGIN/db/migrate/` per `data-model.md` `DashboardShareLink.token_digest`, `.token_hint`, `.expires_at`, `.view_count` and its indexes
- [ ] T012 Run the migrations (`LOAD_PLUGINS=1 bin/rails db:migrate`) and confirm `db/schema` and the plugin load cleanly with the setting off

### Models and core change

- [X] T013 [P] Create `ReportManager` model in `PLUGIN/app/models/discourse_data_explorer/report_manager.rb` (membership-validity rule from `data-model.md` `ReportManager`)
- [X] T014 [P] Create `DashboardTile` model in `PLUGIN/app/models/discourse_data_explorer/dashboard_tile.rb`: enums and validations per `data-model.md` `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`; `query_id` immutable after create (`DashboardTile.query_id`); associations per the Relationships note
- [X] T015 [P] Create `DashboardTileResult` model in `PLUGIN/app/models/discourse_data_explorer/dashboard_tile_result.rb` with the `status` state machine from `data-model.md` `DashboardTileResult.status`
- [X] T016 [P] Create `DashboardSubscription` and `DashboardSubscriptionRecipient` models in `PLUGIN/app/models/discourse_data_explorer/dashboard_subscription.rb` and `dashboard_subscription_recipient.rb`: enums, email normalisation and format validation (`DashboardSubscriptionRecipient.email`), timezone validation (`DashboardSubscription.timezone`), `day_of_month` range (`DashboardSubscription.day_of_month`)
- [X] T017 [P] Create `DashboardShareLink` model in `PLUGIN/app/models/discourse_data_explorer/dashboard_share_link.rb` (digest lookup, `usable` scope pieces; entitlement stays in `Access`)
- [X] T018 [P] Core: add the ten dashboard actions to `GroupHistory.actions` in `app/models/group_history.rb` and their English labels in `config/locales/server.en.yml` / `config/locales/client.en.yml` (research D-13); generic wording, no plugin or feature names in comments
- [X] T019 [P] Add fabricators (`Fabricate(:dashboard_tile)`, `:dashboard_tile_result`, `:dashboard_subscription`, `:dashboard_subscription_recipient`, `:dashboard_share_link`, `:report_manager`) in `PLUGIN/spec/fabricators/dashboard_fabricator.rb`
- [X] T020 [P] Model specs for tile validations, enums, cascade deletes and manager membership validity in `PLUGIN/spec/models/dashboard_tile_spec.rb`, `dashboard_tile_result_spec.rb`, `report_manager_spec.rb`; recipient and subscription validations in `dashboard_subscription_recipient_spec.rb`

### Entitlement choke point and managers

- [X] T021 [P] Write `PLUGIN/spec/lib/dashboards/access_spec.rb` covering `live?`, `viewer_can_see?`, `public_can_see?`, `recipient_can_receive?` against every trigger in quickstart.md row "Four-channel revocation matrix" (unshare, member leaves, manager demoted, report hidden, creator suspended, setting off, `data_explorer_enabled` off). Confirm it fails
- [X] T022 Implement `DiscourseDataExplorer::Dashboards::Access` in `PLUGIN/lib/discourse_data_explorer/dashboards/access.rb` per research D-05 (depends on T013, T014, T021)
- [X] T023 Register guardian methods (`can_manage_group_reports?`, `can_see_dashboard?`, `can_mark_report_managers?`) with `add_to_class(:guardian, …)` in `PLUGIN/plugin.rb`, delegating to `Access` and `user_can_access_query?` (depends on T022; same file as T004)
- [X] T024 [P] Write service specs for `SetReportManager` / `RemoveReportManager` (owner/admin only, member required, FR-014) in `PLUGIN/spec/services/dashboards/set_report_manager_spec.rb` and `remove_report_manager_spec.rb`
- [X] T025 [P] Implement `SetReportManager` and `RemoveReportManager` services in `PLUGIN/app/services/discourse_data_explorer/dashboards/set_report_manager.rb` and `remove_report_manager.rb`
- [X] T026 Implement `PLUGIN/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb` (`index`, `update`, `destroy`; `204` on mutations, `404` when the feature is off or the group is not visible) and the matching request spec `PLUGIN/spec/requests/dashboard_managers_controller_spec.rb` (depends on T025)
- [X] T027 Add a `user_removed_from_group` event hook in `PLUGIN/plugin.rb` that deletes the user's `ReportManager` row (research D-14)
- [X] T028 Add group-show serializer flags (`dashboards_enabled`, `can_manage_reports`) via `add_to_serializer` in `PLUGIN/plugin.rb`, active only when the setting is on (FR-001, FR-052)

### Shared presentation and frontend shell

- [X] T029 [P] Write `PLUGIN/spec/lib/dashboards/tile_result_presenter_spec.rb` (100-row slice, member mode vs public mode cards, objects the anonymous guardian cannot see are dropped; FR-006, FR-050) and confirm it fails
- [X] T030 Implement `TileResultPresenter` in `PLUGIN/lib/discourse_data_explorer/dashboards/tile_result_presenter.rb` with batched relation lookups and the serializers `QueryController#group_reports_run` already uses (research D-03, D-11)
- [X] T031 [P] Add `Fields` interfaces and type tests for tile, tile result, subscription and manager payloads in `PLUGIN/assets/javascripts/discourse/model-types.ts` (skill `discourse-writing-typescript`)
- [X] T032 Convert the group Reports route to an index route with **Dashboard** (default) and **List** tabs, shown only when the group-show flag from T028 is true; the List tab renders exactly today's view; files under `PLUGIN/assets/javascripts/discourse/routes/`, `templates/`, and `group-reports-route-map.js` (FR-001)
- [X] T033 [P] QUnit acceptance test that with the setting off the Reports page is unchanged and with it on both tabs appear (List always retained) in `PLUGIN/test/javascripts/acceptance/group-reports-tabs-test.js`

**Checkpoint**: Foundation ready; user story work can begin

---

## Phase 3: User Story 1 - Team dashboard of tiles (Priority: P1) 🎯 MVP

**Goal**: Managers build a dashboard of tiles; members see stored results without any report run.

**Independent Test**: As manager create three tiles (bar with a parameter, number, table), rearrange them, open as a plain member and confirm stored results show and `DataExplorer.run_query` was not called by the page load (quickstart manual scenario 1).

### Tests for User Story 1 ⚠️ write first, confirm they fail

- [X] T034 [P] [US1] Service specs for `CreateTile` (parameter validation naming the failing parameter, max-tile limit under concurrency, hidden/unopenable report → not found; `DashboardTile.title`, `DashboardTile.parameters`) in `PLUGIN/spec/services/dashboards/create_tile_spec.rb`
- [X] T035 [P] [US1] Service specs for `UpdateTile` (editor becomes creator, `query_id` immutable, fallback to table) in `PLUGIN/spec/services/dashboards/update_tile_spec.rb`
- [X] T036 [P] [US1] Service specs for `DestroyTile` (impact counts, confirm required) and `ArrangeTiles` (concurrent saves lose/duplicate nothing, `layout_changed`; `DashboardTile.position`) in `PLUGIN/spec/services/dashboards/destroy_tile_spec.rb` and `arrange_tiles_spec.rb`
- [X] T037 [P] [US1] Service and job specs for `RefreshTile`, `Jobs::RefreshDashboardTile` and `Jobs::EnqueueDashboardTileRefreshes` (oldest first, ≤200 per run, claim prevents double run, failure keeps last good rows, skips non-live tiles; `DashboardTileResult.status`) in `PLUGIN/spec/services/dashboards/refresh_tile_spec.rb` and `PLUGIN/spec/jobs/dashboard_tile_refresh_spec.rb`
- [X] T038 [P] [US1] Request specs for `DashboardsController` (show order and states, member sees no manage flags, `can_manage`, never calls `DataExplorer.run_query`, constant query count with 12 tiles, manager-only mutations rejected for members, 404 when setting off, `429` on second refresh within a minute, 24-tile cap) in `PLUGIN/spec/requests/dashboards_controller_spec.rb`
- [X] T039 [P] [US1] Lib spec for `VisualizationCheck` (number needs one numeric value, charts need label and numeric column) in `PLUGIN/spec/lib/dashboards/visualization_check_spec.rb`
- [X] T040 [P] [US1] QUnit integration tests for tile rendering, visualization fallback and states (`ok|refreshing|failed|inactive|locked`) in `PLUGIN/test/javascripts/integration/components/dashboard-tile-test.gjs`

### Implementation for User Story 1

- [X] T041 [P] [US1] Implement `VisualizationCheck` in `PLUGIN/lib/discourse_data_explorer/dashboards/visualization_check.rb` (research D-16)
- [X] T042 [US1] Implement `CreateTile` in `PLUGIN/app/services/discourse_data_explorer/dashboards/create_tile.rb`: group-level `DistributedMutex` for the limit, parameter checks via `Parameter`, queue the first refresh, write `GroupHistory` in the same transaction; cite `data-model.md` `DashboardTile.title`, `DashboardTile.size`, `DashboardTile.visualization`, `DashboardTile.parameters`, `DashboardTile.position`
- [X] T043 [P] [US1] Implement `UpdateTile` in `PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb` (depends on T041)
- [X] T044 [P] [US1] Implement `DestroyTile` in `PLUGIN/app/services/discourse_data_explorer/dashboards/destroy_tile.rb` including the impact computation and `GroupHistory` entry
- [X] T045 [P] [US1] Implement `ArrangeTiles` in `PLUGIN/app/services/discourse_data_explorer/dashboards/arrange_tiles.rb` per research D-02 (single-statement renumbering, reconcile unknown/missing ids)
- [X] T046 [US1] Implement `RefreshTile` in `PLUGIN/app/services/discourse_data_explorer/dashboards/refresh_tile.rb` running `DataExplorer.run_query` as the creator with the stored-result limit and 5 MB truncation (research D-04, D-06); sanitized `last_error` (`DashboardTileResult.last_error`), checks `Access.live?` first
- [X] T047 [P] [US1] Implement `Jobs::RefreshDashboardTile` in `PLUGIN/app/jobs/regular/refresh_dashboard_tile.rb`
- [X] T048 [P] [US1] Implement `Jobs::EnqueueDashboardTileRefreshes` (every 5 minutes) in `PLUGIN/app/jobs/scheduled/enqueue_dashboard_tile_refreshes.rb` (research D-06; no-op when the setting is off)
- [X] T049 [P] [US1] Serializers `DashboardTileSerializer`, `DashboardLayoutSerializer` in `PLUGIN/app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb` (state, rows only when entitled and live, title-only for locked tiles; FR-007)
- [X] T050 [US1] Implement `DashboardsController` (`show`, `create_tile`, `update_tile`, `destroy_tile`, `impact`, `layout`, `refresh`, `available_reports`) in `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb` per `contracts/http-api.md` Dashboard table; manual refresh via `RateLimiter` (research D-06); GroupHistory and any non-essential writes deferred via `Scheduler::Defer` (FR-053)
- [X] T051 [P] [US1] Frontend dashboard grid and tile components in `PLUGIN/assets/javascripts/discourse/components/dashboard/dashboard.gjs` and `tile.gjs` (states, "Refreshed N min ago", locked placeholder, member view without edit controls)
- [X] T052 [P] [US1] Visualization selection and fallback in `PLUGIN/assets/javascripts/discourse/lib/dashboard-tile-visualization.js`, using the existing `data-explorer-chart` for bar/line and the existing related-object cards (FR-006)
- [X] T053 [US1] Tile editor modal (FormKit; "This group's reports" / "Your other reports"; parameter inputs; visualization; size; title; parameter error naming the parameter) in `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-editor.gjs` (depends on T051)
- [X] T054 [US1] Manager controls: add/edit/remove with impact confirmation, Refresh now, drag-or-keyboard arranging with `layout_changed` notice in `PLUGIN/assets/javascripts/discourse/components/dashboard/dashboard.gjs` (depends on T051, T053)
- [X] T055 [P] [US1] Report managers panel on the Reports tab (owners/admins mark and unmark managers) in `PLUGIN/assets/javascripts/discourse/components/dashboard/managers.gjs`
- [X] T056 [P] [US1] Dashboard styles (BEM) in `PLUGIN/assets/stylesheets/dashboards.scss`; locale strings in `client.en.yml` / `server.en.yml`
- [X] T057 [P] [US1] Page object `PLUGIN/spec/system/page_objects/pages/dashboard.rb` and system spec `PLUGIN/spec/system/dashboard_spec.rb` (manager builds tiles, member views read-only, refresh limit message)

**Checkpoint**: User Story 1 fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Access changes take effect everywhere (Priority: P1)

**Goal**: Revoking access stops dashboard and CSV delivery immediately and suspends (never deletes) dependent items. Share, embed and delivery channels are wired to `Access` in their own stories (US3 to US6); their revocation cases are added there and the full matrix is consolidated in T123.

**Independent Test**: Unshare the report from a group and confirm the dashboard and tile CSV deny at once with no refresh; share it again and confirm the tile returns after the next refresh (quickstart manual scenario 2, dashboard part).

### Tests for User Story 2 ⚠️ write first

- [X] T058 [P] [US2] Request specs for the dashboard and tile CSV channels across every trigger (unshare, member leaves, manager demoted or leaves group, report hidden or deleted, creator suspended or deleted, setting off) and for the locked placeholder (report shared only with another group) in `PLUGIN/spec/requests/dashboard_access_matrix_spec.rb`
- [X] T059 [P] [US2] Spec that regained access restores the tile with the stored result intact and that nothing was deleted by the lapse (`DashboardTileResult.status` rows retained) in `PLUGIN/spec/services/dashboards/refresh_tile_spec.rb` (extend T037)

### Implementation for User Story 2

- [X] T060 [US2] Add the tile CSV endpoint to `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb` (`GET …/tiles/:id/csv`, full stored result, truncation notice, `404` unless `Access.viewer_can_see?`; contracts/http-api.md)
- [X] T061 [US2] Ensure `show`, serializers and `RefreshTile` evaluate `Access` per request for every tile and never read a cached flag; return `inactive` and `locked` states with no result data (FR-012, FR-055) in `PLUGIN/app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb` and `dashboards_controller.rb`
- [X] T062 [US2] Hide the dashboard when a group has no visible reports and when the setting is off (retaining data) in `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb` and the group-show flag from T028 (FR-002, FR-052)
- [X] T063 [P] [US2] Show "inactive" and "locked" tile states and, for managers, a "needs a new owner" hint for managers in `PLUGIN/assets/javascripts/discourse/components/dashboard/tile.gjs`; strings in `client.en.yml`
- [X] T064 [P] [US2] QUnit test for inactive and locked rendering in `PLUGIN/test/javascripts/integration/components/dashboard-tile-states-test.gjs`

**Checkpoint**: User Stories 1 and 2 work; access revocation proven for the dashboard channel

---

## Phase 5: User Story 3 - Members subscribe by PM (Priority: P2)

**Goal**: A member subscribes to a tile or the dashboard and receives scheduled PMs.

**Independent Test**: Subscribe a member to a tile every weekday 08:30 Europe/Madrid, Table + CSV; at the due time a PM arrives with table, refresh age, CSV and manage link; nothing on Saturday (quickstart manual scenario 3).

### Tests for User Story 3 ⚠️ write first

- [X] T065 [P] [US3] Lib specs for `Schedule.next_after` (DST forward and back, 31st clamped to short months, weekdays Mon–Fri in the timezone, missed-run computed from now) in `PLUGIN/spec/lib/dashboards/schedule_spec.rb`
- [X] T066 [P] [US3] Lib specs for `ManageToken` (derive, digest, verify, identical across calls, 64 lowercase hex, malformed input rejected without lookup) in `PLUGIN/spec/lib/dashboards/manage_token_spec.rb`
- [X] T067 [P] [US3] Lib specs for `DeliveryContent` (subject format, 100-row table, "Refreshed N min ago", truncation line, CSV attachment rules, escaping, footer byte-identical, locked/inactive tiles omitted, never-refreshed handling) in `PLUGIN/spec/lib/dashboards/delivery_content_spec.rb`
- [X] T068 [P] [US3] Service specs for `CreateSubscription` (self only for members, entitlement refusal, `DashboardSubscription.frequency`, `.local_time`, `.timezone`) and `SubscribeSelf` in `PLUGIN/spec/services/dashboards/create_subscription_spec.rb` and `subscribe_self_spec.rb`
- [X] T069 [P] [US3] Job specs for `EnqueueDashboardDeliveries` and `DeliverDashboardSubscription` (atomic claim delivers once, downtime delivers once, skip when empty, stale tile refreshed first, paused or no-longer-entitled recipient receives nothing, member who left gets nothing and self subscriptions suspend) in `PLUGIN/spec/jobs/dashboard_delivery_spec.rb`
- [X] T070 [P] [US3] Request specs for the subscriptions endpoints (member view own only, state `active|suspended`) in `PLUGIN/spec/requests/dashboard_subscriptions_controller_spec.rb`

### Implementation for User Story 3

- [X] T071 [P] [US3] Implement `Schedule` in `PLUGIN/lib/discourse_data_explorer/dashboards/schedule.rb` (research D-07)
- [X] T072 [P] [US3] Implement `ManageToken` in `PLUGIN/lib/discourse_data_explorer/dashboards/manage_token.rb` (research D-08; digest stored in `DashboardSubscriptionRecipient.manage_token_digest`, salt in `DashboardSubscriptionRecipient.manage_salt`)
- [X] T073 [US3] Implement `DeliveryContent` in `PLUGIN/lib/discourse_data_explorer/dashboards/delivery_content.rb` per `contracts/delivery-content.md`, reusing `ResultToMarkdown` and `QueryResultDownloader` (depends on T030, T072)
- [X] T074 [US3] Implement `CreateSubscription` and `SubscribeSelf` in `PLUGIN/app/services/discourse_data_explorer/dashboards/create_subscription.rb` and `subscribe_self.rb` (creates the creator's recipient with `next_run_at` and manage token; `DashboardSubscriptionRecipient.format`, `.added_via`, `.next_run_at`; GroupHistory entry) (depends on T071, T072)
- [X] T075 [P] [US3] Implement `UpdateSubscription` and `DestroySubscription` in `PLUGIN/app/services/discourse_data_explorer/dashboards/update_subscription.rb` and `destroy_subscription.rb`
- [X] T076 [US3] Implement `Jobs::EnqueueDashboardDeliveries` (every 5 minutes, atomic `UPDATE … RETURNING` claim) and `Jobs::DeliverDashboardSubscription` in `PLUGIN/app/jobs/scheduled/enqueue_dashboard_deliveries.rb` and `PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb`: PM from the system user via `PostCreator`, re-check `Access.recipient_can_receive?` per recipient and tile, refresh stale tiles first (research D-07, D-09)
- [X] T077 [P] [US3] Serializers for subscriptions in `PLUGIN/app/serializers/discourse_data_explorer/dashboard_subscription_serializer.rb`
- [X] T078 [US3] Implement `DashboardSubscriptionsController` (`index`, `create` for self, `update`, `destroy`) in `PLUGIN/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` per `contracts/http-api.md` Subscriptions (depends on T074, T075, T077)
- [X] T079 [P] [US3] Subscribe modal (FormKit: frequency, time, timezone, format, skip when empty) in `PLUGIN/assets/javascripts/discourse/components/dashboard/subscribe-modal.gjs`, opened from tile and dashboard **Subscribe** buttons
- [X] T080 [P] [US3] QUnit integration test for the subscribe modal in `PLUGIN/test/javascripts/integration/components/dashboard-subscribe-modal-test.gjs`
- [X] T081 [US3] Add delivery-channel revocation cases (member left, manager demoted, report unshared) to `PLUGIN/spec/requests/dashboard_access_matrix_spec.rb`

**Checkpoint**: User Stories 1 to 3 independently functional

---

## Phase 6: User Story 4 - Team subscriptions, outside recipients and self-service management (Priority: P2)

**Goal**: Managers create team subscriptions with up to the configured number of external emails; recipients self-manage through a secret link.

**Independent Test**: Manager creates a monthly dashboard subscription with five emails; emails arrive on the 1st; from the manage link in a private window add a colleague and pause yourself; only your own delivery changes (quickstart manual scenario 4).

### Tests for User Story 4 ⚠️ write first

- [X] T082 [P] [US4] Service specs for `ManageRecipient` and `AddColleague` (limit counting colleagues under concurrency, generic refusal identical for over-limit/invalid/duplicate/account-not-entitled, account-exists-and-entitled becomes account recipient, GroupHistory entry; `DashboardSubscriptionRecipient.email`, `.added_by_recipient_id`) in `PLUGIN/spec/services/dashboards/manage_recipient_spec.rb` and `add_colleague_spec.rb`
- [X] T083 [P] [US4] Request specs for the manage endpoints: GET never mutates, scanner-style repeated GET changes nothing, neighbouring ids and malformed tokens give the identical 404 body (assert 1,000 guesses all 404), changes affect only that recipient, throttling, CSRF required for mutations in `PLUGIN/spec/requests/subscription_manage_controller_spec.rb`
- [X] T084 [P] [US4] Spec that the manage link is byte-identical across PM and email and across repeated deliveries in `PLUGIN/spec/lib/dashboards/delivery_content_spec.rb` (extend T067)
- [X] T085 [P] [US4] Mailer and job specs for email-only recipients (public-only cards, EmailLog `email_type: "dashboard_subscription"`, duplicate addresses not double-delivered) in `PLUGIN/spec/mailers/dashboard_subscription_mailer_spec.rb`
- [X] T086 [P] [US4] Request specs for manager recipient endpoints, takeover, suspended-state visibility (FR-024) and last-recipient unsubscribe removing the subscription (FR-032) in `PLUGIN/spec/requests/dashboard_subscriptions_controller_spec.rb` (extend T070)

### Implementation for User Story 4

- [X] T087 [US4] Implement `ManageRecipient` and `AddColleague` services in `PLUGIN/app/services/discourse_data_explorer/dashboards/manage_recipient.rb` and `add_colleague.rb`: subscription-level lock for the external-recipient limit (`data_explorer_dashboards_max_external_recipients`), one generic refusal message, recipient `added_via` and `added_by_*` fields, GroupHistory `dashboard_colleague_added`
- [X] T088 [P] [US4] Implement takeover and unsubscribe-last-recipient handling in `PLUGIN/app/services/discourse_data_explorer/dashboards/update_subscription.rb` and `destroy_subscription.rb` (extend T075; FR-024, FR-032)
- [X] T089 [US4] Extend `CreateSubscription` for manager-created subscriptions with `recipients` (members must be entitled, external emails within the limit) in `PLUGIN/app/services/discourse_data_explorer/dashboards/create_subscription.rb`
- [X] T090 [P] [US4] Implement `DashboardSubscriptionMailer` and the email branch of `DeliverDashboardSubscription` in `PLUGIN/app/mailers/discourse_data_explorer/dashboard_subscription_mailer.rb` and `PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb` (via `Email::Sender`, EmailLog entry; research D-09)
- [X] T091 [US4] Implement `SubscriptionManageController` in `PLUGIN/app/controllers/discourse_data_explorer/subscription_manage_controller.rb` per `contracts/public-endpoints.md` manage table: no DB lookup for malformed tokens, neutral 404, `noindex` and `Referrer-Policy: no-referrer`, `Cache-Control: private, no-store`, rate limits (30/min/IP reads, 10/hour/token colleagues, 20/hour/token mutations)
- [X] T092 [US4] Add manager recipient endpoints and takeover to `PLUGIN/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` per `contracts/http-api.md` (depends on T087, T088)
- [X] T093 [P] [US4] Signed-out manage page route and component (`dashboard-subscription-manage`: pause/resume, format, time, unsubscribe, add a colleague; explicit buttons only) in `PLUGIN/assets/javascripts/discourse/routes/` and `components/dashboard/subscription-manage.gjs`, registered in `group-reports-route-map.js`
- [X] T094 [P] [US4] Manager subscriptions panel (recipients, who added them, state, takeover, remove) in `PLUGIN/assets/javascripts/discourse/components/dashboard/subscriptions-panel.gjs`
- [X] T095 [P] [US4] QUnit tests for the manage page and subscriptions panel in `PLUGIN/test/javascripts/acceptance/subscription-manage-test.js`
- [X] T096 [P] [US4] System spec for the manage page flow (open, no change, pause, add colleague) in `PLUGIN/spec/system/subscription_manage_spec.rb`

**Checkpoint**: User Stories 1 to 4 independently functional

---

## Phase 7: User Story 5 - Share links for people without an account (Priority: P2)

**Goal**: Managers publish a tile through an unguessable link that signed-out viewers can open and download as CSV.

**Independent Test**: Create a link, open it signed out, download CSV, rename/resize/rearrange the tile and confirm the link still works; revoke and confirm it stops (quickstart manual scenario 5).

### Tests for User Story 5 ⚠️ write first

- [X] T097 [P] [US5] Service specs for `CreateShareLink` (expiry 7/30/90/Never default 90, URL only in the creation result; `DashboardShareLink.expires_at`, `.token_digest`, `.token_hint`) and `RevokeShareLink` in `PLUGIN/spec/services/dashboards/create_share_link_spec.rb` and `revoke_share_link_spec.rb`
- [X] T098 [P] [US5] Request specs for `PublicDashboardTilesController` share endpoints: identical neutral 404 for expired, revoked, unknown, lapsed and feature-off; headers (`X-Robots-Tag`, `Referrer-Policy`, `Cache-Control`); view count increments only on JSON (`DashboardShareLink.view_count`); CSV; public-only cards; rate limit; token absent from `GroupHistory` in `PLUGIN/spec/requests/public_dashboard_tiles_controller_spec.rb`
- [X] T099 [P] [US5] Request specs for manager sharing endpoints (`sharing`, `share_links`, revoke is immediate) in `PLUGIN/spec/requests/dashboard_sharing_controller_spec.rb`

### Implementation for User Story 5

- [X] T100 [US5] Implement `CreateShareLink` and `RevokeShareLink` services in `PLUGIN/app/services/discourse_data_explorer/dashboards/create_share_link.rb` and `revoke_share_link.rb` (SHA-256 of a 32-byte random token; GroupHistory without the secret; research D-10)
- [X] T101 [US5] Implement `DashboardSharingController` (`sharing`, `create` returning 201 with the URL once, `destroy` 204) in `PLUGIN/app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb`
- [X] T102 [US5] Implement the share actions in `PLUGIN/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb` (`share_page`, `share_json`, `share_csv`; usable-link check plus `Access.public_can_see?`; deferred atomic view-count increment; headers; 60/min/IP rate limit)
- [X] T103 [P] [US5] Sharing panel (create link with expiry, one-time URL copy, list with hint/expiry/views, revoke) in `PLUGIN/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs`
- [X] T104 [P] [US5] Signed-out share route and component (`dashboard-tile-share`: title, result, refreshed age, Download CSV, neutral unavailable state) in `PLUGIN/assets/javascripts/discourse/routes/` and `components/dashboard/public-tile.gjs`
- [X] T105 [P] [US5] QUnit and system spec for the sharing panel and share page in `PLUGIN/test/javascripts/acceptance/dashboard-share-test.js` and `PLUGIN/spec/system/dashboard_share_spec.rb`
- [X] T106 [US5] Add share-channel revocation cases to `PLUGIN/spec/requests/dashboard_access_matrix_spec.rb`

**Checkpoint**: User Stories 1 to 5 independently functional

---

## Phase 8: User Story 6 - Intranet embeds (Priority: P3)

**Goal**: Managers allow embedding of a tile on hosts from the site's existing Embedding list.

**Independent Test**: Allow embedding and list a host; load from that host (shows) and an unlisted host or no `Referer` (neutral 404); turn it off and confirm it stops (quickstart manual scenario 6).

### Tests for User Story 6 ⚠️ write first

- [X] T107 [P] [US6] Service specs for `SetEmbedding` (requires `acknowledged_exposure`, requires an `EmbeddableHost`, GroupHistory on/off; `DashboardTile.embed_enabled`) in `PLUGIN/spec/services/dashboards/set_embedding_spec.rb`
- [X] T108 [P] [US6] Request specs for the embed endpoints (allowed host, unlisted host, missing `Referer`, embedding off, tile not live, `frame-ancestors` header and no `X-Frame-Options`, 120/min rate limit, no secret in snippet) in `PLUGIN/spec/requests/public_dashboard_embed_spec.rb`

### Implementation for User Story 6

- [X] T109 [US6] Implement `SetEmbedding` in `PLUGIN/app/services/discourse_data_explorer/dashboards/set_embedding.rb` and the `embedding` action in `dashboard_sharing_controller.rb`; include `embed` data (enabled, available, unavailable_reason, snippet) in the `sharing` response
- [X] T110 [US6] Implement the embed actions in `PLUGIN/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb` (`embed_page` with CSP `frame-ancestors` following `EmbedController#prepare_embeddable`, `embed_json` with referer host check; neutral 404 for every failure)
- [X] T111 [P] [US6] Embedding toggle with exposure-notice confirm and snippet display in `PLUGIN/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs` (extend T103)
- [X] T112 [P] [US6] Signed-out embed route (`dashboard-tile-embed`, whitelisted `?scheme=light|dark`, **Open in Discourse** only for signed-in members) in `PLUGIN/assets/javascripts/discourse/routes/` and `components/dashboard/public-tile.gjs`; QUnit test in `PLUGIN/test/javascripts/acceptance/dashboard-embed-test.js`
- [X] T113 [US6] Add embed-channel revocation cases to `PLUGIN/spec/requests/dashboard_access_matrix_spec.rb`

**Checkpoint**: User Stories 1 to 6 independently functional

---

## Phase 9: User Story 7 - Export and import a dashboard (Priority: P3)

**Goal**: Managers move a dashboard between sites; admins can also create missing reports.

**Independent Test**: Export on site A and import where all reports exist (tiles replaced after confirmation); remove a report and confirm a manager's import fails listing it while an admin's import creates it (quickstart manual scenario 7).

### Tests for User Story 7 ⚠️ write first

- [X] T114 [P] [US7] Lib specs for `ExportFile` build/parse/validate against `contracts/dashboard-export.schema.json` (fingerprint normalisation, SQL only for admin exports, 1 MB cap, unsupported version, nesting depth, over tile limit, invalid field values) in `PLUGIN/spec/lib/dashboards/export_file_spec.rb`
- [X] T115 [P] [US7] Service specs for `ExportDashboard` and `ImportDashboard` (preview persists nothing, removals list, all-or-nothing, failing tile named, non-admin missing report fails and creates no report, admin creates the report tagged `imported-dashboard` and shared with the group, file without SQL fails, importer becomes creator and refresh queued, group name in file ignored) in `PLUGIN/spec/services/dashboards/export_dashboard_spec.rb` and `import_dashboard_spec.rb`
- [X] T116 [P] [US7] Request specs for export/import/preview endpoints including crafted files and the non-admin report-creation attempts required by SC-005 in `PLUGIN/spec/requests/dashboard_import_export_spec.rb`

### Implementation for User Story 7

- [X] T117 [US7] Implement `ExportFile` in `PLUGIN/lib/discourse_data_explorer/dashboards/export_file.rb` (strict Ruby validation, `JSON.parse(max_nesting: 20)`, never executes content; research D-12)
- [X] T118 [US7] Implement `ExportDashboard` in `PLUGIN/app/services/discourse_data_explorer/dashboards/export_dashboard.rb` (depends on T117)
- [X] T119 [US7] Implement `ImportDashboard` with preview and confirm modes in `PLUGIN/app/services/discourse_data_explorer/dashboards/import_dashboard.rb`: matching by name plus fingerprint over reports the importer can open, one transaction, admin path through the existing `CreateQuery` / `AddQueryGroups` services, parameter checks reused from `CreateTile`, GroupHistory `dashboard_imported` (depends on T117, T042)
- [X] T120 [US7] Add `export`, `import_preview`, `import` actions to `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb` per `contracts/http-api.md` Export / import (multipart upload, 1 MB cap, `confirm: true` required)
- [X] T121 [P] [US7] Import modal (file pick, preview with incoming tiles, missing reports and removals, explicit confirm) in `PLUGIN/assets/javascripts/discourse/components/dashboard/import-modal.gjs` and an **Export dashboard** action in the dashboard toolbar
- [X] T122 [P] [US7] QUnit test for the import modal in `PLUGIN/test/javascripts/integration/components/dashboard-import-modal-test.gjs`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification and hardening

- [ ] T123 Consolidate and complete the four-channel revocation matrix (unshare, member leaves, manager demoted, report hidden, creator suspended, setting off; dashboard, delivery, share, embed) in `PLUGIN/spec/requests/dashboard_access_matrix_spec.rb` (SC-003)
- [X] T124 [P] Add a spec that no non-admin path creates or alters a report (tile, subscription, import with crafted files) in `PLUGIN/spec/requests/dashboard_report_authorship_spec.rb` (SC-005)
- [ ] T125 [P] Add a concurrency spec (simultaneous layout saves, concurrent adds at the tile and recipient limits, double-claim of a due recipient) in `PLUGIN/spec/services/dashboards/concurrency_spec.rb`
- [ ] T126 [P] Performance spot-check per quickstart.md (12 tiles × 1,000 rows p95 under 400 ms; 600 stale tiles → 200 enqueued per run, oldest first); record results in the PR description
- [X] T127 [P] Verify disabling the setting hides tabs and makes dashboard, share, embed and manage endpoints neutral 404 and stops refresh and delivery jobs, with data retained (FR-052) in `PLUGIN/spec/requests/dashboard_feature_off_spec.rb`
- [ ] T128 [P] Edge-case specs: refresh failure keeps last good result, tile removal removes its links and subscriptions but not dashboard subscriptions, group rename, deleted or suspended recipient or creator, ≥200 due tiles without starvation, in the relevant spec files under `PLUGIN/spec/`
- [ ] T129 [P] Security review pass: escaped rendering of titles and cell values in PM, email and public pages; no secrets in logs or GroupHistory; no outbound HTTP added
- [ ] T130 [P] Accessibility pass for the dashboard grid, modals and signed-out pages (keyboard arranging, focus, labels) in `PLUGIN/assets/javascripts/discourse/components/dashboard/`
- [ ] T131 Run `bin/rspec plugins/discourse-data-explorer/spec`, `bin/qunit plugins/discourse-data-explorer/test`, `pnpm lint:types`, then `bin/lint --fix` on all changed files
- [ ] T132 Walk through every manual scenario in `quickstart.md` and fix discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; BLOCKS all stories
- **US1 and US2 (P1)**: depend on Foundational; US2 extends US1's controller and serializers, so run US2 after US1
- **US3 (P2)**: depends on Foundational and US1 (tiles and refresh); needs T030 and T071/T072
- **US4 (P2)**: depends on US3 (subscriptions, `ManageToken`, `DeliveryContent`, delivery jobs)
- **US5 (P2)** and **US6 (P3)**: depend on Foundational and US1; US6 extends US5's sharing controller, panel and public tile component
- **US7 (P3)**: depends on US1 (`CreateTile` parameter checks)
- **Polish**: depends on all desired stories

### Within Each Story

- Tests first and failing, then lib and services, then jobs and serializers, then controllers, then frontend
- Tasks touching the same file are not marked [P] and run in listed order

### Parallel Opportunities

- Migrations T006 to T011 and models T013 to T018 run in parallel
- US3, US5 and US7 can be staffed in parallel after US1 (US4 waits for US3, US6 for US5)
- All test tasks inside a story are [P]

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Service specs for CreateTile in PLUGIN/spec/services/dashboards/create_tile_spec.rb"
Task: "Service specs for UpdateTile in PLUGIN/spec/services/dashboards/update_tile_spec.rb"
Task: "Request specs for DashboardsController in PLUGIN/spec/requests/dashboards_controller_spec.rb"

# Independent implementation files together:
Task: "Implement UpdateTile in PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb"
Task: "Implement DestroyTile in PLUGIN/app/services/discourse_data_explorer/dashboards/destroy_tile.rb"
Task: "Implement ArrangeTiles in PLUGIN/app/services/discourse_data_explorer/dashboards/arrange_tiles.rb"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1 Setup, then Phase 2 Foundational
2. Phase 3 (US1), then Phase 4 (US2): both are P1 and US2 is a launch blocker (goal G5), so do not ship US1 alone
3. **STOP and VALIDATE** with quickstart scenarios 1, 2 (dashboard part) and 8
4. Demo behind `data_explorer_dashboards_enabled` (off by default)

### Incremental Delivery

1. Foundation → US1 + US2 (MVP)
2. US3 (PM subscriptions) → US4 (team and outside recipients)
3. US5 (share links) → US6 (embeds)
4. US7 (export/import)
5. Polish; each increment keeps the access matrix green

### Parallel Team Strategy

After Foundational and US1: Developer A takes US3 then US4, Developer B takes US5 then US6, Developer C takes US7.

---

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks
- Core is touched only in T018 (`GroupHistory`, additive); it needs a core reviewer (plan.md Complexity Tracking)
- Commit after each task or logical group; stop at any checkpoint to validate
- Stop and ask the engineer to contact `@discourse/dev-xp` if any task appears to need a JSON:API Kit change
