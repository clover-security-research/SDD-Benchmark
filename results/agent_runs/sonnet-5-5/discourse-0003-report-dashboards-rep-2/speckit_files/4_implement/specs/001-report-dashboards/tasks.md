---

description: "Task list for Report Dashboards"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/ (http-api.md, public-pages.md, dashboard-export-v1.md), quickstart.md

**Tests**: Included. The plan lists RSpec and QUnit suites and `quickstart.md` requires them as automated checks (FR-032 also needs the existing automation specs to stay green). Use the `discourse-writing-rspec-tests` and `discourse-writing-js-tests` skills.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US8) from spec.md
- Constraint citations use `data-model.md` + `Entity.field`; the canonical rule lives there and is not restated.

## Path Conventions

`PLUGIN` = `plugins/discourse-data-explorer`. Ruby under `PLUGIN/app`, `PLUGIN/lib/discourse_data_explorer`, `PLUGIN/db/migrate`; frontend under `PLUGIN/assets/javascripts/discourse`; specs under `PLUGIN/spec`; QUnit under `PLUGIN/test/javascripts`. Plain Rails controllers only; do not touch the JSON:API Kit (research R2). Nothing outside the plugin is changed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, locales and routing skeleton

- [X] T001 Add settings `data_explorer_dashboards_enabled` (client, default off), `data_explorer_dashboard_max_tiles`, `data_explorer_subscription_max_external_recipients` to `PLUGIN/config/settings.yml` (see data-model.md "Settings"; follow `discourse-site-settings` skill)
- [X] T002 [P] Add setting descriptions and dashboard server strings (errors, public "not available" page, email/PM text, activity-log labels) to `PLUGIN/config/locales/server.en.yml`
- [X] T003 [P] Add dashboard client strings (sentence case, placeholders not split strings) to `PLUGIN/config/locales/client.en.yml`
- [X] T004 Add route skeleton for all endpoints in contracts/http-api.md and contracts/public-pages.md to `PLUGIN/config/routes.rb`, with every action returning 404 while `data_explorer_dashboards_enabled` is off (setting gate in `PLUGIN/plugin.rb`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, authority, and shared safety helpers used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create migration for `data_explorer_dashboard_tiles` and `data_explorer_tile_results` in `PLUGIN/db/migrate/` with the fields, enums, defaults, nullability and indexes of data-model.md `DashboardTile.title`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.params`, `DashboardTile.position`, `DashboardTile.allow_embedding`, `DashboardTile.embedding_confirmed_at`, `DashboardTile.owner_id`, `TileResult.tile_id`, `TileResult.result`, `TileResult.refreshed_at`, `TileResult.last_error` (use `discourse-migration` skill)
- [X] T006 Create migration for `data_explorer_report_managers` in `PLUGIN/db/migrate/` per data-model.md "ReportManager" (`ReportManager.group_id`, `ReportManager.user_id` unique together)
- [X] T007 Create migration for `data_explorer_subscriptions` and `data_explorer_subscription_recipients` in `PLUGIN/db/migrate/` per data-model.md `Subscription.frequency`, `Subscription.day`, `Subscription.time_of_day`, `Subscription.timezone`, `Subscription.format`, `Subscription.next_run_at`, `Subscription.active`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.uuid`, including the two uniqueness indexes
- [X] T008 Create migration for `data_explorer_share_links` in `PLUGIN/db/migrate/` per data-model.md `ShareLink.token_digest`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.view_count`
- [X] T009 [P] Create `DashboardTile` and `TileResult` models in `PLUGIN/app/models/discourse_data_explorer/dashboard_tile.rb` and `tile_result.rb`: enum validations for `DashboardTile.visualization` and `DashboardTile.size`, title length for `DashboardTile.title`, per-group count cap from `data_explorer_dashboard_max_tiles`, derived `available`/`unavailable`/`needs_attention` state, params validation against `Query#params` for `DashboardTile.params`
- [X] T010 [P] Create `ReportManager` model in `PLUGIN/app/models/discourse_data_explorer/report_manager.rb` (deleted when user leaves group; hook `GroupUser` destroy in `PLUGIN/plugin.rb`)
- [X] T011 [P] Create `Subscription` and `SubscriptionRecipient` models in `PLUGIN/app/models/discourse_data_explorer/subscription.rb` and `subscription_recipient.rb` (exactly-one-of rule for `SubscriptionRecipient.user_id`/`SubscriptionRecipient.email`, timezone validity for `Subscription.timezone`, external-recipient cap from `data_explorer_subscription_max_external_recipients`)
- [X] T012 [P] Create `ShareLink` model in `PLUGIN/app/models/discourse_data_explorer/share_link.rb` (SHA-256 digest of 32-byte urlsafe token per research R8; `ShareLink.token_digest` stored, plaintext never persisted)
- [X] T013 [P] Create fabricators for all six models in `PLUGIN/spec/fabricators/dashboard_fabricators.rb`
- [X] T014 Implement `Dashboards::Authority` in `PLUGIN/lib/discourse_data_explorer/dashboards/authority.rb` per research R5 (membership, manager status via owner/`ReportManager`/admin, report access via `QueryGroup`, cross-group rule); callable for view, share, embed, delivery and refresh
- [X] T015 Add Guardian helpers (`can_view_data_explorer_dashboard?`, `can_manage_data_explorer_dashboard?`, `can_designate_report_managers?`) via `add_to_class(:guardian, ...)` in `PLUGIN/plugin.rb`, delegating to `Authority`
- [X] T016 [P] Implement `Dashboards::PublicResult` in `PLUGIN/lib/discourse_data_explorer/dashboards/public_result.rb` (research R7, FR-029: raw values only, relations limited to what `Guardian.new` may see)
- [X] T017 [P] Implement activity logging helper in `PLUGIN/lib/discourse_data_explorer/dashboards/activity_log.rb` using `StaffActionLogger` with `custom_type: "data_explorer_dashboard_<event>"` (research R15, FR-031)
- [X] T018 Add `has_data_explorer_dashboard` flag to the group show serializer in `PLUGIN/plugin.rb` (true only when setting on and group has at least one report, FR-001)
- [X] T019 [P] Model specs for the six models in `PLUGIN/spec/models/discourse_data_explorer/` (validations, caps, uniqueness, token digest)
- [X] T020 [P] Specs for `Authority`, `PublicResult` in `PLUGIN/spec/lib/dashboards/authority_spec.rb` and `public_result_spec.rb`

**Checkpoint**: Foundation ready; user stories can begin

---

## Phase 3: User Story 1 - Members glance at a team dashboard (Priority: P1) 🎯 MVP

**Goal**: Dashboard tab with stored tile results, true ages, no report execution on view.

**Independent Test**: With tiles created via fabricators, a member opens Group > Reports > Dashboard; entitled tiles render with age labels, others show placeholders, and no `QueryRunner` call occurs.

### Tests for User Story 1

- [X] T021 [P] [US1] Request spec for `GET /g/:g/reports/dashboard.json` (setting off → 404, no reports → 404, non-member → 404, placeholder for unentitled tiles, never calls `QueryRunner`, query count constant for 12 tiles) in `PLUGIN/spec/requests/dashboards_controller_spec.rb`
- [X] T022 [P] [US1] Job specs for `RefreshDashboardTile` (success, failure keeps last good result, never-refreshed) and `EnqueueTileRefreshes` (oldest first, 200 cap per 15 min) in `PLUGIN/spec/jobs/`
- [X] T023 [P] [US1] System spec with page object for the Dashboard tab (default tab, List kept, empty/refreshing/failed states) in `PLUGIN/spec/system/dashboard_spec.rb`
- [X] T024 [P] [US1] QUnit rendering test for tile component in `PLUGIN/test/javascripts/components/dashboard/tile-test.gjs`

### Implementation for User Story 1

- [X] T025 [P] [US1] Implement tile and dashboard serializers in `PLUGIN/app/serializers/discourse_data_explorer/dashboard_serializer.rb` and `dashboard_tile_serializer.rb`: `result` only if `Authority` entitles the viewer, else `placeholder: true`; include `refreshed_at`, `state`; resolve related objects via existing result formatting re-filtered by Guardian (research R6)
- [X] T026 [US1] Implement `DashboardsController#show` in `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb` (single indexed query of tiles joined to `TileResult`, no N+1; 404 rules from contracts/http-api.md)
- [X] T027 [US1] Implement `Jobs::RefreshDashboardTile` in `PLUGIN/app/jobs/regular/refresh_dashboard_tile.rb` using `QueryRunner` as tile owner with saved `DashboardTile.params`; on failure keep last good `TileResult.result` and set `TileResult.last_error` (research R3, R4; skip and flag if `Authority` denies)
- [X] T028 [US1] Implement scheduled `Jobs::EnqueueTileRefreshes` (every 5 min, stale > 15 min or never, oldest first, 200 per 15 min) in `PLUGIN/app/jobs/scheduled/enqueue_tile_refreshes.rb`
- [X] T029 [P] [US1] Create tile visualization components (table, number, bar, line reusing `data-explorer-chart.gjs`/`chart-helpers.js`; related-object cards as in current results) in `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-visualization.gjs`
- [X] T030 [US1] Create tile component with age label, refreshing/failed/unavailable/needs-attention/placeholder states in `PLUGIN/assets/javascripts/discourse/components/dashboard/tile.gjs` (ui-kit primitives)
- [X] T031 [US1] Create dashboard component (grid by size 1x1/2x1/2x2, order by `DashboardTile.position`) in `PLUGIN/assets/javascripts/discourse/components/dashboard/dashboard.gjs`
- [X] T032 [US1] Add `dashboard` child route (default) and keep `index` (List) under `group.reports`, plus route, controller and template, in `PLUGIN/assets/javascripts/discourse/routes|controllers|templates/group/reports/`; redirect to List when setting off or `has_data_explorer_dashboard` false
- [X] T033 [P] [US1] Add Dashboard tab connector in `PLUGIN/assets/javascripts/discourse/connectors/group-reports-nav-item/`
- [X] T034 [P] [US1] Add BEM styles in `PLUGIN/assets/stylesheets/dashboards.scss` and register it in `PLUGIN/plugin.rb`

**Checkpoint**: US1 is functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Report managers build and arrange the dashboard (Priority: P1)

**Goal**: Managers add/edit/remove/reorder tiles, Refresh now, designate managers.

**Independent Test**: As an owner, add Bar (`days = 14`), Number and Table tiles, a cross-group report, reorder, hit the cap, and double-click Refresh now.

### Tests for User Story 2

- [X] T035 [P] [US2] Service specs for `AddTile`, `UpdateTile`, `RemoveTile`, `ReorderTiles`, `RefreshTile` (rate limit 1/min/tile), `SetReportManager` in `PLUGIN/spec/services/discourse_data_explorer/dashboards/`
- [X] T036 [P] [US2] Request specs for tile, layout, refresh, report_options and managers endpoints (201/200/204/422/429/403 per contracts/http-api.md) in `PLUGIN/spec/requests/dashboard_tiles_controller_spec.rb`
- [X] T037 [P] [US2] System spec for building a dashboard and designating a manager in `PLUGIN/spec/system/dashboard_manage_spec.rb`

### Implementation for User Story 2

- [X] T038 [P] [US2] Service `Dashboards::AddTile` in `PLUGIN/app/services/discourse_data_explorer/dashboards/add_tile.rb` (cap, params validation naming the parameter per `DashboardTile.params`, owner set per `DashboardTile.owner_id`, queue immediate refresh, activity log)
- [X] T039 [P] [US2] Service `Dashboards::UpdateTile` in `.../update_tile.rb` (editor becomes owner only if current manager who can open the report, FR-010; revalidate `DashboardTile.params`)
- [X] T040 [P] [US2] Service `Dashboards::RemoveTile` in `.../remove_tile.rb` (ends links, embeds, subscriptions of the tile; logs)
- [X] T041 [P] [US2] Service `Dashboards::ReorderTiles` in `.../reorder_tiles.rb` (full ordering rewrites `DashboardTile.position`)
- [X] T042 [P] [US2] Service `Dashboards::RefreshTile` in `.../refresh_tile.rb` with `RateLimiter` 1/min/tile
- [X] T043 [P] [US2] Service `Dashboards::SetReportManager` in `.../set_report_manager.rb` (owner/admin only, logged, managers cannot designate)
- [X] T044 [US2] Implement `TilesController` (create, update, destroy, refresh, layout, report_options with "This group's reports"/"Your other reports") and manager endpoints in `PLUGIN/app/controllers/discourse_data_explorer/tiles_controller.rb`; map status codes per contracts/http-api.md
- [X] T045 [P] [US2] Create tile form (FormKit; report picker sections, parameter inputs from declared params, visualization, size, title) in `PLUGIN/assets/javascripts/discourse/components/dashboard/tile-form.gjs`
- [X] T046 [P] [US2] Create report managers component in `PLUGIN/assets/javascripts/discourse/components/dashboard/report-managers.gjs`
- [X] T047 [US2] Add manager controls (add/edit/remove, drag or move-up/down reorder, Refresh now) to `tile.gjs` and `dashboard.gjs`, hidden for non-managers (`can_manage`)
- [X] T048 [US2] Show activity log entries for the group to owners/admins on the Reports tab (research R15) in `PLUGIN/assets/javascripts/discourse/components/dashboard/dashboard.gjs` with data from `DashboardsController`

**Checkpoint**: US1 and US2 work together

---

## Phase 5: User Story 3 - Taking access away works everywhere at once (Priority: P1)

**Goal**: Removing authority stops every channel immediately and state converges.

**Independent Test**: For each trigger (unshare/delete report, member leaves, manager demoted/leaves), dashboard, delivery, share link and embed stop serving the content.

### Tests for User Story 3

- [X] T049 [P] [US3] Spec matrix (trigger × channel) in `PLUGIN/spec/integration/dashboard_revocation_spec.rb`; channels not yet built are added as their stories land
- [X] T050 [P] [US3] Job spec for `RevokeOrphanedAuthority` and callback specs in `PLUGIN/spec/jobs/revoke_orphaned_authority_spec.rb`

### Implementation for User Story 3

- [X] T051 [US3] Add callbacks in `PLUGIN/plugin.rb` for `GroupUser` destroy, `ReportManager` destroy, `QueryGroup` destroy and query hidden/destroy: revoke share links, disable embedding, deactivate manager-created subscriptions (`Subscription.active`), null `DashboardTile.owner_id` (FR-023, no restore on regained role)
- [X] T052 [US3] Implement scheduled `Jobs::RevokeOrphanedAuthority` (every 5 min) in `PLUGIN/app/jobs/scheduled/revoke_orphaned_authority.rb` for convergence (research R5)
- [X] T053 [US3] Make `Authority` and serializers show unavailable tiles (no data) to managers and hide them from members; neutral behavior when last report unshared (FR-026, edge cases) in `PLUGIN/lib/discourse_data_explorer/dashboards/authority.rb` and `dashboard_tile_serializer.rb`
- [X] T054 [US3] Make tile takeover by editing work after owner loss (ownerless tiles show manager-only "needs owner" state; `UpdateTile` reassigns) in `.../update_tile.rb` and `tile.gjs`
- [X] T055 [US3] Ensure setting-off stops all serving but keeps data (every controller/job guard) across `PLUGIN/app/controllers/discourse_data_explorer/` and `PLUGIN/app/jobs/`

**Checkpoint**: Revocation holds for dashboard and refresh; other channels are covered by the matrix as they are built

---

## Phase 6: User Story 4 - Subscriptions by PM and email (Priority: P2)

**Goal**: Scheduled PM/email deliveries with correct entitlement, format and logging.

**Independent Test**: Create a weekday 08:30 Europe/Madrid self-subscription and a monthly dashboard subscription with email-only recipients; advance time; verify messages, CSV, skip-when-empty and limits.

### Tests for User Story 4

- [X] T056 [P] [US4] Spec for `ScheduleCalculator` (daily, weekdays, weekly, monthly clamp, DST gap/overlap) in `PLUGIN/spec/lib/dashboards/schedule_calculator_spec.rb`
- [X] T057 [P] [US4] Service specs for `CreateSubscription`, `DeleteSubscription` in `PLUGIN/spec/services/discourse_data_explorer/dashboards/`
- [X] T058 [P] [US4] Job specs for `EnqueueSubscriptionDeliveries` and `DeliverSubscription` (PM content, 100-row truncation note, CSV, subject convention, skip-when-empty, entitlement per recipient, stale refresh and true age, email log) in `PLUGIN/spec/jobs/`
- [X] T059 [P] [US4] Request spec for subscriptions endpoints in `PLUGIN/spec/requests/subscriptions_controller_spec.rb`

### Implementation for User Story 4

- [X] T060 [P] [US4] Implement `Dashboards::ScheduleCalculator` in `PLUGIN/lib/discourse_data_explorer/dashboards/schedule_calculator.rb` (research R11; valid values per `Subscription.frequency`, `Subscription.day`, `Subscription.time_of_day`)
- [X] T061 [US4] Service `Dashboards::CreateSubscription` in `PLUGIN/app/services/discourse_data_explorer/dashboards/create_subscription.rb` (self vs manager; `SubscriptionRecipient.added_via`; external cap and duplicate rejection per `SubscriptionRecipient.email`; `RateLimiter`; log)
- [X] T062 [P] [US4] Service `Dashboards::DeleteSubscription` in `.../delete_subscription.rb` (creator, manager or admin; logged)
- [X] T063 [US4] Implement `SubscriptionsController` (index, create, update, destroy) in `PLUGIN/app/controllers/discourse_data_explorer/subscriptions_controller.rb`
- [X] T064 [US4] Implement scheduled `Jobs::EnqueueSubscriptionDeliveries` (every minute, `FOR UPDATE SKIP LOCKED`, advance `Subscription.next_run_at` before delivery) in `PLUGIN/app/jobs/scheduled/enqueue_subscription_deliveries.rb`
- [X] T065 [US4] Implement `Jobs::DeliverSubscription` in `PLUGIN/app/jobs/regular/deliver_subscription.rb`: per-recipient `Authority` check, inline bounded refresh of tiles older than 15 min, Table via `ResultToMarkdown` (100 rows), CSV via `ReportGenerator` helpers, PM via `SystemMessage`/`PostCreator`; email-only via mailer using `PublicResult` content (FR-029); subject `[<site title>] <title> — <date>`; footer and manage link
- [X] T066 [P] [US4] Create mailer and templates in `PLUGIN/app/mailers/discourse_data_explorer/subscription_mailer.rb` (`Email::Sender`, `email_type: "data_explorer_subscription"`, CSV attached directly)
- [X] T067 [P] [US4] Create subscription form and list UI (FormKit; manager-only recipient and email fields with limit message) in `PLUGIN/assets/javascripts/discourse/components/dashboard/subscription-form.gjs`; wire into `tile.gjs` and `dashboard.gjs`
- [X] T068 [US4] Extend recipient status visibility for managers (paused, bounced via existing bounce handling) in `subscription_serializer.rb` under `PLUGIN/app/serializers/discourse_data_explorer/`

**Checkpoint**: Subscriptions deliver and respect revocation

---

## Phase 7: User Story 5 - Recipients manage their own delivery, without signing in (Priority: P2)

**Goal**: One stable, tamper-proof manage link per recipient with self-service actions.

**Independent Test**: Open the identical link from two deliveries signed out, pause, change format, add a colleague, unsubscribe; tampered links reveal nothing.

### Tests for User Story 5

- [X] T069 [P] [US5] Lib spec for manage-token sign/verify (stable, constant-time, tamper, rewritten URL) in `PLUGIN/spec/lib/dashboards/manage_token_spec.rb`
- [X] T070 [P] [US5] Request specs for manage page (neutral page for unknown uuid/bad signature, own data only, no other recipients, rate limit, gone-access shows unsubscribe only) in `PLUGIN/spec/requests/subscription_manage_controller_spec.rb`
- [X] T071 [P] [US5] Service specs for `UpdateRecipient`, `AddColleague` (limit, duplicate, traceability) in `PLUGIN/spec/services/discourse_data_explorer/dashboards/`

### Implementation for User Story 5

- [X] T072 [P] [US5] Implement manage-token helper in `PLUGIN/lib/discourse_data_explorer/dashboards/manage_token.rb` (research R9; derived from `SubscriptionRecipient.uuid`, HMAC with `secret_key_base`)
- [X] T073 [P] [US5] Service `Dashboards::UpdateRecipient` (pause/resume, format and time overrides, unsubscribe) in `PLUGIN/app/services/discourse_data_explorer/dashboards/update_recipient.rb`
- [X] T074 [P] [US5] Service `Dashboards::AddColleague` in `.../add_colleague.rb` (limit and duplicate checks; records originator in `SubscriptionRecipient.added_by_recipient_id`; log traceable to manager)
- [X] T075 [US5] Implement `SubscriptionManageController` (GET/POST, per-IP and per-uuid `RateLimiter`, neutral 404 page, `Cache-Control: no-store`, `X-Robots-Tag: noindex`) in `PLUGIN/app/controllers/discourse_data_explorer/subscription_manage_controller.rb`
- [X] T076 [P] [US5] Create Ember-free layout and manage view (escaped output) in `PLUGIN/app/views/layouts/` and `PLUGIN/app/views/discourse_data_explorer/subscription_manage/`
- [X] T077 [US5] Include the manage link in PM and email footers in `deliver_subscription.rb` and the mailer templates (identical across deliveries)

**Checkpoint**: Stories 4–5 complete

---

## Phase 8: User Story 6 - Share links for people without an account (Priority: P2)

**Goal**: Unguessable, revocable, expiring links showing the latest stored result and CSV.

**Independent Test**: Create a link, open it signed out, download CSV, rename/resize the tile (still works), expire and revoke others.

### Tests for User Story 6

- [X] T078 [P] [US6] Service specs for `CreateShareLink`, `RevokeShareLink` in `PLUGIN/spec/services/discourse_data_explorer/dashboards/`
- [X] T079 [P] [US6] Request specs for public share page and CSV (valid, expired, revoked, removed tile, authority lost all identical 404, view count, rate limit, no report run) in `PLUGIN/spec/requests/public_share_spec.rb`; and manager endpoints in `share_links_controller_spec.rb`

### Implementation for User Story 6

- [X] T080 [P] [US6] Service `Dashboards::CreateShareLink` in `PLUGIN/app/services/discourse_data_explorer/dashboards/create_share_link.rb` (expiry 7/30/90/never per `ShareLink.expires_at`; returns URL once; log)
- [X] T081 [P] [US6] Service `Dashboards::RevokeShareLink` in `.../revoke_share_link.rb` (sets `ShareLink.revoked_at`; log)
- [X] T082 [US6] Implement `ShareLinksController` (index/create/destroy) in `PLUGIN/app/controllers/discourse_data_explorer/share_links_controller.rb`
- [X] T083 [US6] Implement `PublicTilesController#share` and `#share_csv` in `PLUGIN/app/controllers/discourse_data_explorer/public_tiles_controller.rb`: digest lookup, `Authority` at serve time, `PublicResult`, increment `ShareLink.view_count`, per-IP rate limit, identical neutral response for all invalid states, public-page headers
- [X] T084 [P] [US6] Create public share view and neutral page in `PLUGIN/app/views/discourse_data_explorer/public_tiles/`
- [X] T085 [P] [US6] Create sharing panel (list, create, revoke; URL shown once) in `PLUGIN/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs`

**Checkpoint**: Share links work and honor revocation

---

## Phase 9: User Story 7 - Intranet embeds (Priority: P3)

**Goal**: Host-restricted, tokenless embeds with confirm notice.

**Independent Test**: Load the snippet from an allowed host (works signed out), from another host and with embedding off (both refused).

### Tests for User Story 7

- [X] T086 [P] [US7] Service spec for `SetEmbedding` (confirm required, sets `DashboardTile.embedding_confirmed_at` only with `confirm: true`) in `PLUGIN/spec/services/discourse_data_explorer/dashboards/set_embedding_spec.rb`
- [X] T087 [P] [US7] Request spec for embed endpoint (allowed host, other host, missing Referer, off, `frame-ancestors`, scheme, "Open in Discourse" only when entitled) in `PLUGIN/spec/requests/public_embed_spec.rb`

### Implementation for User Story 7

- [X] T088 [P] [US7] Service `Dashboards::SetEmbedding` in `PLUGIN/app/services/discourse_data_explorer/dashboards/set_embedding.rb` (writes `DashboardTile.allow_embedding` and `DashboardTile.embedding_confirmed_at`; log)
- [X] T089 [US7] Add `embedding` action to `TilesController` (`PUT .../tiles/:id/embedding`, snippet only when on) in `PLUGIN/app/controllers/discourse_data_explorer/tiles_controller.rb`
- [X] T090 [US7] Implement `PublicTilesController#embed` (Referer host via `EmbeddableHost.record_for_url`, `frame-ancestors` from `EmbeddableHost`, drop `X-Frame-Options` for this action only, `?scheme=dark|light`, `Authority` check) in `PLUGIN/app/controllers/discourse_data_explorer/public_tiles_controller.rb`
- [X] T091 [P] [US7] Create embed view in `PLUGIN/app/views/discourse_data_explorer/public_tiles/embed.html.erb`
- [X] T092 [US7] Add embedding toggle, confirm notice (FormKit/dialog) and snippet to `sharing-panel.gjs`

**Checkpoint**: Embeds work

---

## Phase 10: User Story 8 - Export and import a dashboard (Priority: P3)

**Goal**: Definition-only export and two-step, all-or-nothing import.

**Independent Test**: Export on site A; import as manager (reports present) and as admin (reports missing); invalid files change nothing.

### Tests for User Story 8

- [X] T093 [P] [US8] Spec for export/import schema validation (version, 1 MB, tile cap, per-tile params, no user data) in `PLUGIN/spec/lib/dashboards/export_schema_spec.rb`
- [X] T094 [P] [US8] Service specs for `ExportDashboard`, `ImportDashboard` (manager vs admin report creation, blocked tiles, digest mismatch, atomicity, removed tiles end links/subscriptions) in `PLUGIN/spec/services/discourse_data_explorer/dashboards/`
- [X] T095 [P] [US8] Request specs for export, preview and import in `PLUGIN/spec/requests/dashboard_import_export_spec.rb`

### Implementation for User Story 8

- [X] T096 [P] [US8] Implement export/import schema validator per contracts/dashboard-export-v1.md in `PLUGIN/lib/discourse_data_explorer/dashboards/export_schema.rb`
- [X] T097 [P] [US8] Service `Dashboards::ExportDashboard` in `PLUGIN/app/services/discourse_data_explorer/dashboards/export_dashboard.rb`
- [X] T098 [US8] Service `Dashboards::ImportDashboard` in `.../import_dashboard.rb`: preview (`add`, `remove`, `blocked`, `warnings`, `digest`) and commit (requires `confirm: true` + digest, transactional, match reports by exact name and SQL, admin creates missing via `CreateQuery` tagged `imported-dashboard` and shared with group, imported tile owner = importer, queue refreshes, `RateLimiter`, log)
- [X] T099 [US8] Add export, preview and import actions in `PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb`
- [X] T100 [US8] Create export button and import dialog (file picker, confirmation diff, blocked list, warnings) in `PLUGIN/assets/javascripts/discourse/components/dashboard/import-export.gjs`; wire into `dashboard.gjs`

**Checkpoint**: All stories complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T101 [P] Confirm existing automation specs under `PLUGIN/spec/automation` still pass unchanged (FR-032)
- [X] T102 [P] Add QUnit tests for tile form, sharing panel and subscription form in `PLUGIN/test/javascripts/components/dashboard/`
- [X] T103 Security pass: escaped output on all views, strong params, rate limits on public routes, `no-store`/`noindex` headers, no SSRF-capable fetches
- [X] T104 Performance check: 12-tile dashboard p95 < 400 ms with zero report executions (SC-001) and query-count assertion in `PLUGIN/spec/requests/dashboards_controller_spec.rb`
- [X] T105 [P] Add dashboards section to `PLUGIN/README.md`
- [ ] T106 Run quickstart.md validation steps 1–7, then `bin/rspec plugins/discourse-data-explorer/spec`, `bin/qunit plugins/discourse-data-explorer/test`, and `bin/lint --fix` on changed files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1, US2, US3 (P1)** follow Foundational. US2 builds on US1 UI files (`tile.gjs`, `dashboard.gjs`); US3 hooks and sweeps are independent of US2 but its matrix (T049) grows with US4, US6 and US7.
- **US4 (P2)** needs US1 results; **US5** needs US4; **US6** and **US7** need only Foundational plus US1 refresh; US7 reuses `sharing-panel.gjs` from US6 and `public_tiles_controller.rb`.
- **US8** needs US2 services.
- **Polish** last.

### Within Each Story

Tests first (must fail), then models/helpers, services, controllers, then UI.

### Parallel Opportunities

- Setup: T002, T003. Foundational: T009–T013, T016, T017, T019, T020 after migrations.
- US2 services T038–T043; US4 T056–T059; US5 T072–T074; US6/US7/US8 can run in parallel with each other by different developers after US1.

## Parallel Example: User Story 2

```bash
Task: "Service AddTile in PLUGIN/app/services/discourse_data_explorer/dashboards/add_tile.rb"
Task: "Service UpdateTile in .../update_tile.rb"
Task: "Service RemoveTile in .../remove_tile.rb"
Task: "Service RefreshTile in .../refresh_tile.rb"
```

---

## Implementation Strategy

### MVP First

1. Phases 1–2, then US1 (read-only dashboard). Validate with fabricated tiles.
2. Add US2 (managers can build) and US3 (revocation): these three P1 stories form the shippable beta core, since the dashboard republishes sensitive data.

### Incremental Delivery

US4 → US5 (subscriptions with manage links) → US6 (share links) → US7 (embeds) → US8 (export/import). Extend the T049 matrix with each new channel.

---

## Notes

- Do not change `lib/json_api_kit`, `app/controllers/json_api_kit` or `config/api_changes` (CLAUDE.md; research R2).
- Public channels always use `PublicResult` and `Authority` at serve time.
- Run `bin/lint --fix` once at the end on changed files.
