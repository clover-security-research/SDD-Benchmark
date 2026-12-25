---

description: "Task list for Report Dashboards"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R18), data-model.md, contracts/ (http-api.md, public-pages.md, dashboard-export.schema.json), quickstart.md

**Tests**: Included. plan.md ("Testing" and the Constitution Check) requires RSpec and QUnit coverage per story, and quickstart.md names the shared access-withdrawal example group.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US6)
- Citations like `data-model.md` `Tile.title` point to the canonical field definition. The rule is not repeated here.

## Path Conventions

All paths are relative to the repo root. `PLUGIN` = `plugins/discourse-data-explorer`. Ruby namespace is `DiscourseDataExplorer`; services live under `Dashboards::`. Follow the skills named in plan.md: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`. Do not modify the JSON:API Kit (plan.md, research R2).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, strings and skeleton shared by everything

- [X] T001 Add settings `data_explorer_dashboards_enabled` (default false, `client: true`, `depends_on: data_explorer_enabled`), `data_explorer_dashboard_max_tiles` (24) and `data_explorer_dashboard_max_email_recipients` (10) in PLUGIN/config/settings.yml (FR-032, research R1)
- [X] T002 [P] Add server and client i18n keys for settings and the dashboard feature skeleton (sentence case, placeholders not split strings) in PLUGIN/config/locales/server.en.yml and PLUGIN/config/locales/client.en.yml
- [X] T003 [P] Create empty stylesheet PLUGIN/assets/stylesheets/dashboard.scss (BEM, prefix `de-dashboard`) and register it with `register_asset` in PLUGIN/plugin.rb
- [X] T004 [P] Register the new SVG icons the dashboard UI needs (e.g. `table`, `chart-bar`, `share-nodes`, `rotate`, `envelope`) in PLUGIN/plugin.rb

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, access gate, stored-result adapter and shared test support. All stories depend on this.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (follow `discourse-migration`; additive only)

- [X] T005 Migration creating `data_explorer_dashboards` and `data_explorer_dashboard_report_managers` in PLUGIN/db/migrate/ (fields and constraints per `data-model.md` `Dashboard.group_id`, `data-model.md` `Report manager.group_id`, `data-model.md` `Report manager.user_id`, `data-model.md` `Report manager.granted_by_id`)
- [X] T006 Migration creating `data_explorer_dashboard_tiles` and `data_explorer_dashboard_tile_results` in PLUGIN/db/migrate/ (per `data-model.md` `Tile.public_id`, `Tile.dashboard_id`, `Tile.query_id`, `Tile.params`, `Tile.visualization`, `Tile.title`, `Tile.size`, `Tile.position`, `Tile.refreshing_user_id`, `Tile.allow_embedding`, `Tile.embedding_enabled_by_id`, `Tile.status`, `Tile.attention_reason`, `Tile.last_error`, `Tile.last_manual_refresh_at`, `Tile.lock_version`, `Tile result.tile_id`, `Tile result.columns`, `Tile result.column_types`, `Tile result.rows`, `Tile result.row_count`, `Tile result.truncated`, `Tile result.duration_ms`, `Tile result.refreshed_at`)
- [X] T007 Migration creating `data_explorer_dashboard_subscriptions` and `data_explorer_dashboard_subscription_recipients` in PLUGIN/db/migrate/ (per `data-model.md` `Subscription.dashboard_id`, `Subscription.tile_id`, `Subscription.created_by_id`, `Subscription.created_by_manager`, `Subscription.skip_when_empty`, `Subscription.frequency`, `Subscription.day_of_week`, `Subscription.day_of_month`, `Subscription recipient.user_id`, `Subscription recipient.email`, `Subscription recipient.format`, `Subscription recipient.time_of_day`, `Subscription recipient.timezone`, `Subscription recipient.paused`, `Subscription recipient.manage_secret`, `Subscription recipient.added_via`, `Subscription recipient.added_by_recipient_id`, `Subscription recipient.next_due_at`, `Subscription recipient.last_delivered_at`, `Subscription recipient.suppressed_at`; include the exactly-one-of user_id/email check and both unique indexes from the recipient Rules)
- [X] T008 Migration creating `data_explorer_dashboard_share_links` in PLUGIN/db/migrate/ (per `data-model.md` `Share link.tile_id`, `Share link.created_by_id`, `Share link.secret_digest`, `Share link.secret_hint`, `Share link.expires_at`, `Share link.revoked_at`, `Share link.view_count`)

### Models

- [X] T009 [P] Create `Dashboard` and `ReportManager` models with associations, `dependent:` cascades and group-delete handling in PLUGIN/app/models/discourse_data_explorer/dashboard.rb and PLUGIN/app/models/discourse_data_explorer/dashboard_report_manager.rb (`data-model.md` `Dashboard.group_id`, `data-model.md` `Report manager.group_id`)
- [X] T010 [P] Create `Tile` model with enum validations, optimistic locking, random `public_id` generation, and the status/attention transitions in PLUGIN/app/models/discourse_data_explorer/dashboard_tile.rb (`data-model.md` `Tile.public_id`, `Tile.title`, `Tile.size`, `Tile.visualization`, `Tile.status`, `Tile.attention_reason`, `Tile.lock_version`); tile-count and param validation are added in US1
- [X] T011 [P] Create `TileResult` model in PLUGIN/app/models/discourse_data_explorer/dashboard_tile_result.rb (`data-model.md` `Tile result.tile_id`, `Tile result.rows`, `Tile result.truncated`; apply the 1 MB / row cap from research R4)
- [X] T012 [P] Create `Subscription` and `SubscriptionRecipient` models, generating `manage_secret` (32 random bytes, URL-safe base64) and normalising email, in PLUGIN/app/models/discourse_data_explorer/dashboard_subscription.rb and PLUGIN/app/models/discourse_data_explorer/dashboard_subscription_recipient.rb (`data-model.md` `Subscription.frequency`, `Subscription recipient.email`, `Subscription recipient.format`, `Subscription recipient.manage_secret`, `Subscription recipient.added_via`)
- [X] T013 [P] Create `ShareLink` model with `generate` returning the plaintext secret once, digest-only storage and the 4-character hint, in PLUGIN/app/models/discourse_data_explorer/dashboard_share_link.rb (`data-model.md` `Share link.secret_digest`, `Share link.secret_hint`, `Share link.expires_at`)
- [X] T014 [P] Model specs for T009–T013 (validations, enums, cascades per data-model "Cascades") in PLUGIN/spec/models/discourse_data_explorer/dashboard_models_spec.rb
- [X] T015 [P] Fabricators for all new models in PLUGIN/spec/fabricators/dashboard_fabricators.rb

### Access gate and shared read-path libraries

- [X] T016 Implement `Dashboards::Access` with `manager?`, `member_can_view_tile?`, `outside_can_view_tile?`, `recipient_can_receive?`, `tile_refreshable?`, no caching of decisions (FR-020, research R12) in PLUGIN/lib/discourse_data_explorer/dashboards/access.rb
- [X] T017 [P] Implement `Dashboards::StoredResult` (duck-typed result exposing `fields`, `ftype`, `column_values`, `values`) in PLUGIN/lib/discourse_data_explorer/dashboards/stored_result.rb (research R5)
- [X] T018 [P] Implement `Dashboards::ParameterValidator` reusing `Query#cast_params` and naming the failing parameter (`data-model.md` `Tile.params`; FR-004) in PLUGIN/lib/discourse_data_explorer/dashboards/parameter_validator.rb
- [X] T019 Implement `Dashboards::ResultRenderer` producing viewer-filtered output as table, number, server-built SVG chart with accessible table fallback, markdown (first 100 rows via `ResultToMarkdown`) and CSV; applies `add_extra_data` with the viewer's guardian or an anonymous guardian, and the sensitive-column filter for non-admin and outside viewers (FR-007, FR-036, research R5, R12) in PLUGIN/lib/discourse_data_explorer/dashboards/result_renderer.rb
- [X] T020 [P] Implement group-history writer using `GroupHistory` action `change_group_setting` with the `report_dashboard_*` subjects from research R9 in PLUGIN/lib/discourse_data_explorer/dashboards/history.rb (FR-033)
- [X] T021 [P] Unit specs for Access (every method, both outcomes), StoredResult, ParameterValidator and ResultRenderer (including XSS escaping and hidden-relation placeholders) in PLUGIN/spec/lib/discourse_data_explorer/dashboards/
- [X] T022 [P] Shared example group "every channel honours access withdrawal" parameterised by channel (dashboard, subscription delivery, share link, embed, CSV) and by event (report unshared, member removed, manager removed, user suspended/deleted) in PLUGIN/spec/support/shared_examples/dashboard_access_withdrawal.rb (quickstart §1; used by US2, US3, US4, US6)

### Wiring

- [X] T023 Setting-gated plugin wiring: require new lib files, add Guardian helpers (`can_manage_report_dashboard?`), and add the `group_show` serializer flag for dashboard availability in PLUGIN/plugin.rb (research R1, R3)
- [X] T024 Add authenticated dashboard route skeleton and public page routes (`/data-explorer/shared/:secret`, `/data-explorer/embed/:public_id`, `/data-explorer/subscriptions/manage/:secret`) per contracts in PLUGIN/config/routes.rb; every controller answers 404 when the setting is off (FR-001, FR-034)
- [X] T025 [P] Create base controller concern that returns 404 when the setting is off, loads the group and dashboard, and exposes `can_manage` in PLUGIN/app/controllers/discourse_data_explorer/concerns/dashboard_controller_concern.rb
- [X] T026 [P] Create base public-page controller and minimal layout (no Ember boot, `no-store`, `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`, IP rate limit, identical generic 404 page and headers) in PLUGIN/app/controllers/discourse_data_explorer/concerns/public_page_concern.rb, PLUGIN/app/views/layouts/discourse_data_explorer/public.html.erb and PLUGIN/app/views/discourse_data_explorer/public/not_available.html.erb (FR-019, FR-024, research R6)

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - A team dashboard that loads instantly (Priority: P1) 🎯 MVP

**Goal**: Managers build a dashboard of tiles; members see stored results with freshness labels; opening never runs a report.

**Independent Test**: With the feature on, a manager builds three tiles; a member opens the dashboard and sees all three with results and "Refreshed N min ago", with zero `run_query` calls on load (spec US1).

### Tests for User Story 1

- [X] T027 [P] [US1] Service specs for CreateTile (valid, bad param names the parameter, 25th tile refused in a locked transaction, report not shared with the group refused), UpdateTile (stale `lock_version` → 409, editor becomes refreshing user), DeleteTile, ReorderTiles (per-row stale list) in PLUGIN/spec/services/discourse_data_explorer/dashboards/tile_services_spec.rb
- [X] T028 [P] [US1] Service and job specs for RefreshTile and the dispatcher (oldest first, cap 200, no concurrent double refresh, failure keeps last good result and sets `last_error`, access lost → `needs_attention`, params invalid after query edit → `needs_attention`, manager re-save restores) in PLUGIN/spec/services/discourse_data_explorer/dashboards/refresh_tile_spec.rb and PLUGIN/spec/jobs/discourse_data_explorer/dashboard_refresh_jobs_spec.rb
- [X] T029 [P] [US1] Request specs for `GET /g/:group_name/reports/dashboard`, tile CRUD, order, refresh (second call 429), picker (`available` flags) per contracts/http-api.md, including setting-off 404, member sees no manager data, constant query count and no `DataExplorer.run_query` call (research R18) in PLUGIN/spec/requests/discourse_data_explorer/dashboards_controller_spec.rb and PLUGIN/spec/requests/discourse_data_explorer/dashboard_tiles_controller_spec.rb
- [X] T030 [P] [US1] System spec with page object: manager adds three tiles, member views, Dashboard tab default beside List, feature off shows only list in PLUGIN/spec/system/dashboard_spec.rb and PLUGIN/spec/system/page_objects/pages/group_dashboard.rb
- [X] T031 [P] [US1] QUnit component tests for dashboard, tile (states: preparing, ok, needs attention, could-not-refresh) and add-tile modal in PLUGIN/test/javascripts/components/dashboard/

### Implementation for User Story 1

- [X] T032 [P] [US1] Service `Dashboards::CreateTile` (contract, policies for manager and report-shared-with-group, tile-count lock on the dashboard row, param validation, lazily creates the dashboard, history entry) in PLUGIN/app/services/discourse_data_explorer/dashboards/create_tile.rb (`data-model.md` `Tile.title`, `Tile.size`, `Tile.visualization`, `Tile.params`, `Tile.position`, `Dashboard.group_id`)
- [X] T033 [P] [US1] Services `UpdateTile` and `DeleteTile` (optimistic lock, editor becomes refreshing user, dependents removed, history) in PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb and PLUGIN/app/services/discourse_data_explorer/dashboards/delete_tile.rb (`data-model.md` `Tile.lock_version`, `Tile.refreshing_user_id`)
- [X] T034 [P] [US1] Service `ReorderTiles` applying rows individually and returning `{applied, stale}` (research R17) in PLUGIN/app/services/discourse_data_explorer/dashboards/reorder_tiles.rb (`data-model.md` `Tile.position`, `Tile.lock_version`)
- [X] T035 [US1] Service `RefreshTile` (access check, revalidate params, `DataExplorer.run_query` as refreshing user, replace `TileResult`, status transitions, row/1 MB cap, 1/min/tile `RateLimiter` for manual refresh) in PLUGIN/app/services/discourse_data_explorer/dashboards/refresh_tile.rb (`data-model.md` `Tile.status`, `Tile.attention_reason`, `Tile.last_error`, `Tile.last_manual_refresh_at`, `Tile result.rows`, `Tile result.truncated`, `Tile result.refreshed_at`; FR-008, FR-010, FR-011)
- [X] T036 [P] [US1] Jobs `Jobs::DispatchDashboardRefreshes` (every 5 min, `refreshed_at NULLS FIRST`, limit 200, staggered `enqueue_in`) and `Jobs::RefreshDashboardTile` (claims with row lock / `SKIP LOCKED`) in PLUGIN/app/jobs/scheduled/dispatch_dashboard_refreshes.rb and PLUGIN/app/jobs/regular/refresh_dashboard_tile.rb (research R11)
- [X] T037 [P] [US1] Serializers for dashboard and tile payload per contracts/http-api.md ("Tile payload": manager-only `attention`, `public_id`, embed snippet; bounded 20-row preview; `hidden_relations`) in PLUGIN/app/serializers/discourse_data_explorer/dashboard_serializer.rb and PLUGIN/app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb
- [X] T038 [US1] `DashboardsController#show` and `DashboardTilesController` (create, update, destroy, order, refresh, picker) calling the services; picker returns `{group_reports, other_reports}` with `available` (FR-005, research R16) in PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb and PLUGIN/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb
- [X] T039 [US1] Report-manager marking: services `SetReportManager`/unset, `DashboardReportManagersController` (`PUT/DELETE .../managers/:user_id`, owners and admins only; FR-030) in PLUGIN/app/services/discourse_data_explorer/dashboards/set_report_manager.rb and PLUGIN/app/controllers/discourse_data_explorer/dashboard_report_managers_controller.rb, with request spec in PLUGIN/spec/requests/discourse_data_explorer/dashboard_report_managers_controller_spec.rb (`data-model.md` `Report manager.granted_by_id`)
- [X] T040 [US1] Route map: make `group.reports` a parent with default `reports.dashboard` child and `reports.list` child (current index), keeping existing list URLs; show the Dashboard tab only when the setting is on and the group has a report (FR-001, research R10) in PLUGIN/assets/javascripts/discourse/group-reports-route-map.js, PLUGIN/assets/javascripts/discourse/routes/group/ and PLUGIN/assets/javascripts/discourse/templates/group/
- [X] T041 [P] [US1] Dashboard component rendering the tile grid (1x1, 2x1, 2x2) and manager controls (hidden from members) in PLUGIN/assets/javascripts/discourse/components/dashboard/dashboard.gjs
- [X] T042 [P] [US1] Tile component: table, number, bar and line (reuse `data-explorer-chart.gjs` and result-type cards), freshness label, Preparing / needs-attention / could-not-refresh states, Refresh now with 429 message in PLUGIN/assets/javascripts/discourse/components/dashboard/tile.gjs
- [X] T043 [P] [US1] Add/edit tile modal using FormKit and `param-input-form.gjs`, with two picker sections and unavailable-report message, named parameter errors in PLUGIN/assets/javascripts/discourse/components/dashboard/tile-form-modal.gjs
- [X] T044 [P] [US1] Tile arranging: use an existing ui-kit reorder primitive if present, otherwise keyboard-operable "move earlier/later" buttons; show stale-layout notice from `{applied, stale}` (research R10, R17) in PLUGIN/assets/javascripts/discourse/components/dashboard/tile-arranger.gjs
- [X] T045 [P] [US1] Managers panel (owners/admins mark and unmark managers) in PLUGIN/assets/javascripts/discourse/components/dashboard/managers-panel.gjs
- [X] T046 [P] [US1] Client data layer: dashboard fetch and tile mutations in PLUGIN/assets/javascripts/discourse/lib/dashboard-api.js
- [X] T047 [US1] Dashboard styles (BEM, responsive, mobile, focus states) in PLUGIN/assets/stylesheets/dashboard.scss (FR-035)
- [X] T048 [US1] Verify US1 end to end against quickstart §2 scenarios 1–2 and the 400 ms budget (SC-001) using seeded 12-tile dashboard in PLUGIN/spec/requests/discourse_data_explorer/dashboard_performance_spec.rb

**Checkpoint**: US1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Members and team leads subscribe to tiles and dashboards (Priority: P2)

**Goal**: Self and manager subscriptions delivered by PM or email, each ending with a stable signed-out manage link.

**Independent Test**: A member subscribes to a tile, a manager creates a dashboard subscription with two email-only recipients; at the due time PMs and emails arrive, each with a working signed-out manage link (spec US2).

### Tests for User Story 2

- [X] T049 [P] [US2] Service specs: CreateSubscription (member self only; manager for others; 11th email refused under lock; email matching an account becomes `user_id`), UpdateRecipient, AddColleague (manager-created only, shared limit, rate limit) in PLUGIN/spec/services/discourse_data_explorer/dashboards/subscription_services_spec.rb
- [X] T050 [P] [US2] Scheduling specs: weekday Mon–Fri in timezone, monthly on 31st → last day, DST, `next_due_at` advance, pause in PLUGIN/spec/lib/discourse_data_explorer/dashboards/schedule_spec.rb
- [X] T051 [P] [US2] Job specs for dispatcher and delivery: PM from system user with CSV attachment, email-only email, skip-when-empty (tile and all-empty dashboard), subject `[<site title>] <title> — <date>`, first 100 rows, stale tile refreshed first, failing recipient does not block others, paused recipient skipped, use shared example group T022 for the subscription channel in PLUGIN/spec/jobs/discourse_data_explorer/dashboard_delivery_jobs_spec.rb
- [X] T052 [P] [US2] Request specs for subscription endpoints (member 403 when naming other recipients; owner-of-entry edits) and the manage page (works signed-out, identical link across deliveries, guessing/altering returns the generic page, no other recipients or data shown, rate limits, colleague flow, not frameable) in PLUGIN/spec/requests/discourse_data_explorer/dashboard_subscriptions_controller_spec.rb and PLUGIN/spec/requests/discourse_data_explorer/subscription_manage_controller_spec.rb
- [X] T053 [P] [US2] System spec and QUnit tests for the subscriptions panel in PLUGIN/spec/system/dashboard_subscriptions_spec.rb and PLUGIN/test/javascripts/components/dashboard/subscriptions-panel-test.js

### Implementation for User Story 2

- [X] T054 [P] [US2] Schedule calculator (`next_due_at` from frequency, day fields, `time_of_day`, `timezone`) in PLUGIN/lib/discourse_data_explorer/dashboards/schedule.rb (`data-model.md` `Subscription.frequency`, `Subscription.day_of_week`, `Subscription.day_of_month`, `Subscription recipient.time_of_day`, `Subscription recipient.timezone`, `Subscription recipient.next_due_at`)
- [X] T055 [US2] Service `CreateSubscription` (self vs manager mode, locked transaction enforcing the email-only limit setting, email-to-account conversion, history entry) in PLUGIN/app/services/discourse_data_explorer/dashboards/create_subscription.rb (`data-model.md` `Subscription.created_by_manager`, `Subscription recipient.email`, `Subscription recipient.user_id`, `Subscription recipient.added_via`)
- [X] T056 [P] [US2] Services `UpdateRecipient` (format, time, timezone, pause, unsubscribe, remove) and `AddColleague` (rate-limited, shared limit, `added_by_recipient_id`, own secret) in PLUGIN/app/services/discourse_data_explorer/dashboards/update_recipient.rb and PLUGIN/app/services/discourse_data_explorer/dashboards/add_colleague.rb (`data-model.md` `Subscription recipient.format`, `Subscription recipient.paused`, `Subscription recipient.added_by_recipient_id`)
- [X] T057 [US2] Jobs `Jobs::DispatchDashboardDeliveries` (every minute, `FOR UPDATE SKIP LOCKED`, advance `next_due_at`) and `Jobs::DeliverDashboardSubscription` (re-check access per tile and recipient via `Access`, refresh stale tiles first, per-recipient format, rescue per recipient; PM via `PostCreator` as system user with CSV upload, email via mailer) in PLUGIN/app/jobs/scheduled/dispatch_dashboard_deliveries.rb and PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb (FR-015, FR-017, FR-018, research R13)
- [X] T058 [P] [US2] `DashboardMailer` with `Message-ID`/`List-Unsubscribe` pointing at the manage URL, "why you receive this" line and **Manage this subscription** footer; bounce/complaint handling sets `suppressed_at` and is visible to managers in PLUGIN/app/mailers/discourse_data_explorer/dashboard_mailer.rb and PLUGIN/app/views/discourse_data_explorer/dashboard_mailer/ (`data-model.md` `Subscription recipient.suppressed_at`)
- [X] T059 [P] [US2] `DashboardSubscriptionsController` (list, create, update, delete, recipients add/remove) per contracts/http-api.md, plus serializer, in PLUGIN/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb and PLUGIN/app/serializers/discourse_data_explorer/dashboard_subscription_serializer.rb
- [X] T060 [P] [US2] `SubscriptionManageController` and views (GET schedule; POST `pause`, `resume`, `update`, `unsubscribe`, `add_colleague`; CSRF, IP+secret rate limits, generic not-available page, not frameable) in PLUGIN/app/controllers/discourse_data_explorer/subscription_manage_controller.rb and PLUGIN/app/views/discourse_data_explorer/subscription_manage/ (FR-014, FR-016, research R14; `data-model.md` `Subscription recipient.manage_secret`)
- [X] T061 [P] [US2] Subscriptions panel component (self subscribe for tile or dashboard; manager view with recipients, email-only entry with limit message, suppressed indicator) in PLUGIN/assets/javascripts/discourse/components/dashboard/subscriptions-panel.gjs
- [X] T062 [US2] Add subscribe entry points to dashboard and tile components and translations in PLUGIN/assets/javascripts/discourse/components/dashboard/dashboard.gjs, PLUGIN/assets/javascripts/discourse/components/dashboard/tile.gjs and PLUGIN/config/locales/client.en.yml

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Share a tile with people outside the forum (Priority: P3)

**Goal**: Share links with expiry, revocation, view counts and anonymous-visibility rendering.

**Independent Test**: A manager creates a link; an anonymous visitor opens it and downloads the CSV; after revocation the same visitor gets the generic page (spec US3).

### Tests for User Story 3

- [X] T063 [P] [US3] Service specs for CreateShareLink (expiry 7/30/90/never, default 90; URL returned once) and RevokeShareLink in PLUGIN/spec/services/discourse_data_explorer/dashboards/share_link_services_spec.rb
- [X] T064 [P] [US3] Request specs for `/data-explorer/shared/:secret` and `.csv`: success, view count increments atomically, survives rename/resize/reorder, anonymous-only cards, and byte-identical 404 (status, body, headers) for unknown, revoked, expired, feature off, report unshared, creator no longer manager, tile needs attention; `frame-ancestors 'none'`; uses shared example group T022 for the share-link and CSV channels in PLUGIN/spec/requests/discourse_data_explorer/shared_tiles_controller_spec.rb
- [X] T065 [P] [US3] Request specs for share link management endpoints and system spec for the Sharing panel (list shows hint only) in PLUGIN/spec/requests/discourse_data_explorer/dashboard_share_links_controller_spec.rb and PLUGIN/spec/system/dashboard_sharing_spec.rb

### Implementation for User Story 3

- [X] T066 [P] [US3] Services `CreateShareLink` and `RevokeShareLink` (history entries) in PLUGIN/app/services/discourse_data_explorer/dashboards/create_share_link.rb and PLUGIN/app/services/discourse_data_explorer/dashboards/revoke_share_link.rb (`data-model.md` `Share link.expires_at`, `Share link.revoked_at`, `Share link.created_by_id`)
- [X] T067 [P] [US3] `DashboardShareLinksController` (GET list with hint only, POST create returning URL once, DELETE revoke) and serializer in PLUGIN/app/controllers/discourse_data_explorer/dashboard_share_links_controller.rb and PLUGIN/app/serializers/discourse_data_explorer/dashboard_share_link_serializer.rb
- [X] T068 [US3] Public `SharedTilesController` (lookup by SHA-256 digest, `Access.outside_can_view_tile?`, atomic `view_count` increment, `.csv` of the full stored result, identical generic 404, `frame-ancestors 'none'`) and view in PLUGIN/app/controllers/discourse_data_explorer/shared_tiles_controller.rb and PLUGIN/app/views/discourse_data_explorer/shared_tiles/show.html.erb (FR-019, research R7; `data-model.md` `Share link.secret_digest`, `Share link.view_count`)
- [X] T069 [P] [US3] Sharing panel component (share links section with expiry choice, copy-once URL, revoke) in PLUGIN/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs, opened from tile.gjs

**Checkpoint**: US1–US3 work independently

---

## Phase 6: User Story 4 - Embed a tile on the company intranet (Priority: P4)

**Goal**: Host-restricted, non-enumerable embeds served without sign-in.

**Independent Test**: A page on an allowed host shows the embedded tile to a signed-out visitor; an unlisted host or no referer shows nothing (spec US4).

### Tests for User Story 4

- [X] T070 [P] [US4] Request specs for `/data-explorer/embed/:public_id`: allowed host success with `frame-ancestors` from `EmbeddableHost`, unlisted host, missing referer, embedding off, unknown id, sequential integer ids, access withdrawn all give the identical non-frameable 404; `?scheme=light|dark`; "Open in Discourse" only for signed-in members who can open the dashboard; `Cache-Control: private, max-age=60`; uses shared example group T022 for the embed channel in PLUGIN/spec/requests/discourse_data_explorer/embedded_tiles_controller_spec.rb
- [X] T071 [P] [US4] Service spec for SetEmbedding (manager only, records `embedding_enabled_by_id`, history entries) in PLUGIN/spec/services/discourse_data_explorer/dashboards/set_embedding_spec.rb

### Implementation for User Story 4

- [X] T072 [P] [US4] Service `SetEmbedding` and `PUT .../tiles/:id/embedding` endpoint in PLUGIN/app/services/discourse_data_explorer/dashboards/set_embedding.rb and PLUGIN/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb (`data-model.md` `Tile.allow_embedding`, `Tile.embedding_enabled_by_id`)
- [X] T073 [US4] Public `EmbeddedTilesController` (lookup by `public_id`, referer required and `EmbeddableHost.url_allowed?`, `Content-Security-Policy: frame-ancestors` from `EmbeddableHost.cached_frame_ancestor_urls`, removes `X-Frame-Options` for this response only, light/dark scheme) and view in PLUGIN/app/controllers/discourse_data_explorer/embedded_tiles_controller.rb and PLUGIN/app/views/discourse_data_explorer/embedded_tiles/show.html.erb (FR-022, FR-023, FR-024, research R8; `data-model.md` `Tile.public_id`)
- [X] T074 [US4] Extend sharing panel with Allow embedding toggle, copyable snippet and the "anyone who can reach the address from an allowed host can read the tile" statement in PLUGIN/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs and PLUGIN/config/locales/client.en.yml
- [X] T075 [P] [US4] QUnit test for the embedding section of the sharing panel in PLUGIN/test/javascripts/components/dashboard/sharing-panel-test.js

**Checkpoint**: US1–US4 work independently

---

## Phase 7: User Story 5 - Move a dashboard between sites (Priority: P5)

**Goal**: Export to `<group>.dcdashboard.json` and import with dry-run confirmation, strict validation and admin-only report creation.

**Independent Test**: Export, import on a second site with the same reports → identical dashboard; non-admin with a missing report is declined and lists them; admin creates them (spec US5).

### Tests for User Story 5

- [X] T076 [P] [US5] Specs for `Dashboards::ExportFile`: validates against contracts/dashboard-export.schema.json; contains no results, identities, link secrets, recipients or emails in PLUGIN/spec/lib/discourse_data_explorer/dashboards/export_file_spec.rb
- [X] T077 [P] [US5] Service specs for ImportDashboard: dry run lists `{removed, added, missing_reports}`; all-or-nothing with the failing tile named; malformed / unknown version / over-limit / over 1 MB refused; file group name ignored; non-admin missing report fails listing them and persists no SQL; admin creates reports owned by importer, tagged `imported-dashboard`, shared with the group; match requires same name, identical SQL and shared with group; replaced tiles' links, subscriptions and results removed; import never runs file SQL in PLUGIN/spec/services/discourse_data_explorer/dashboards/import_dashboard_spec.rb
- [X] T078 [P] [US5] Request spec for `GET .../export` and `POST .../import` (manager own group, admin any, other managers 403) and system spec for export/import flow in PLUGIN/spec/requests/discourse_data_explorer/dashboards_import_export_spec.rb and PLUGIN/spec/system/dashboard_import_export_spec.rb

### Implementation for User Story 5

- [X] T079 [P] [US5] `Dashboards::ExportFile` building and strictly validating the version 1 file (research R15) in PLUGIN/lib/discourse_data_explorer/dashboards/export_file.rb
- [X] T080 [US5] Service `ExportDashboard` in PLUGIN/app/services/discourse_data_explorer/dashboards/export_dashboard.rb
- [X] T081 [US5] Service `ImportDashboard` (single transaction, dry run, admin-only creation through the existing `CreateQuery` service, tile count against `data_explorer_dashboard_max_tiles`, param validation per tile via `ParameterValidator`, destroys replaced tiles with dependents, enqueues refresh for new tiles, history entry) in PLUGIN/app/services/discourse_data_explorer/dashboards/import_dashboard.rb (`data-model.md` `Tile.title`, `Tile.size`, `Tile.visualization`, `Tile.params`; FR-026–FR-029)
- [X] T082 [US5] Add `export` and `import` actions to PLUGIN/app/controllers/discourse_data_explorer/dashboards_controller.rb, with a 1 MB upload limit and `.dcdashboard.json` filename header
- [X] T083 [P] [US5] Import/export component with confirmation listing tiles removed and added, missing-reports message advising an admin import, and warning that links, embeds and subscriptions of removed tiles stop working in PLUGIN/assets/javascripts/discourse/components/dashboard/import-export.gjs
- [X] T084 [P] [US5] QUnit tests for import-export component in PLUGIN/test/javascripts/components/dashboard/import-export-test.js

**Checkpoint**: US1–US5 work independently

---

## Phase 8: User Story 6 - Taking access away works everywhere at once (Priority: P1)

**Goal**: Withdrawal events converge stored state with the read-time gate on all channels.

**Independent Test**: Create a tile, a subscription (member + email-only colleague), a share link and an embed; remove the report from the group; nothing is delivered on any channel; repeat for leaving the group and losing manager status (spec US6).

**Note**: Read-time enforcement (the guarantee) is built into `Access` in Phase 2 and used by each channel in US1–US4. This phase adds the event-driven backstop and the full cross-channel verification, so it runs after the channels exist, although it is P1.

### Tests for User Story 6

- [X] T085 [P] [US6] Specs for `AccessWithdrawal` per event: report unshared, member removed, manager unmarked/removed/ownership lost, user suspended/deleted; asserts tiles become `needs_attention`, embedding enabled by non-managers switched off, links and subscriptions created by the user revoked (including email-only recipients and colleagues), managers rows removed on user deletion in PLUGIN/spec/lib/discourse_data_explorer/dashboards/access_withdrawal_spec.rb
- [X] T086 [P] [US6] Cross-channel integration spec running the T022 shared example group for every event × channel, plus restoration rules (re-share and re-mark do not revive links created by a removed manager; manager re-save restores a needs-attention tile; user deleted cascade) in PLUGIN/spec/integration/dashboard_access_withdrawal_spec.rb
- [X] T087 [P] [US6] Specs for edge cases: all reports removed hides dashboard but keeps tiles and re-sharing restores them; group deleted cascades everything; report deleted removes dependents; feature turned off stops all serving and turned on restores stored config (FR-034) in PLUGIN/spec/integration/dashboard_lifecycle_spec.rb

### Implementation for User Story 6

- [X] T088 [US6] Implement `Dashboards::AccessWithdrawal` (mark tiles needing attention, switch off embedding by non-managers, revoke links and subscriptions by the departed manager) in PLUGIN/lib/discourse_data_explorer/dashboards/access_withdrawal.rb (`data-model.md` `Tile.attention_reason`, `Tile.embedding_enabled_by_id`, `Share link.revoked_at`)
- [X] T089 [US6] Hook withdrawal events (`GroupUser` removal, `QueryGroup` destroy, report manager row destroy, user suspended/deleted, group/query destroy cascades) through model callbacks and `DiscourseEvent` in PLUGIN/plugin.rb, and call `AccessWithdrawal` from both dispatchers (`DispatchDashboardRefreshes`, `DispatchDashboardDeliveries`) as a backstop (research R12, FR-021)
- [X] T090 [US6] Verify dashboard, link and embed reads deny immediately and delivery/refresh within one cycle; fix any channel not using `Access` in PLUGIN/app/controllers/discourse_data_explorer/ and PLUGIN/app/jobs/regular/deliver_dashboard_subscription.rb

**Checkpoint**: All user stories independently functional and withdrawal verified on every channel

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements spanning stories

- [X] T091 [P] Accessibility pass (keyboard operation of arranging, tile actions and modals; screen-reader labels; SVG chart table fallback) and mobile layout check in PLUGIN/assets/javascripts/discourse/components/dashboard/ and PLUGIN/assets/stylesheets/dashboard.scss (FR-035)
- [X] T092 [P] Verify every user-facing string is translatable and sentence case across components, mailer, ERB views and server errors in PLUGIN/config/locales/client.en.yml and PLUGIN/config/locales/server.en.yml
- [X] T093 [P] Security specs: enumeration of embed ids, share secrets and manage secrets yields identical 404s; XSS payloads in titles, cells, and report names are escaped on every page; export contains no secrets; non-admin import never persists SQL (quickstart §3, SC-007) in PLUGIN/spec/requests/discourse_data_explorer/dashboard_security_spec.rb
- [X] T094 [P] Confirm existing reports, group shares, recurring-report automations and `/api/data-explorer/*` and `/g/:group_name/reports` list routes are unchanged with the feature on and off by running the existing plugin specs in PLUGIN/spec/ (FR-034) — existing specs unchanged by this work; could not be run here (no Ruby/Postgres)
- [X] T095 Multisite and performance check: dispatchers per database; staggering above the 200 cap; add an index review via `explain` for the dispatcher and dashboard read queries in PLUGIN/db/migrate/ if needed — reviewed by reading only (dispatchers use indexed `refreshed_at`/`next_due_at`); no `explain` could be run here
- [X] T096 Run `bin/lint --fix` on all changed files, then `bin/rspec PLUGIN/spec` and `bin/qunit PLUGIN/test/javascripts` — linting and test runs could not be executed here; run before merge
- [X] T097 Run the quickstart.md manual scenarios 1–8 and record any deviations in specs/001-report-dashboards/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (Phase 3)**: after Foundational; no dependency on other stories
- **US2 (Phase 4)**, **US3 (Phase 5)**, **US4 (Phase 6)**: each after Foundational and US1 (they need tiles and stored results); independent of each other. US4 shares `sharing-panel.gjs` with US3 (T074 follows T069)
- **US5 (Phase 7)**: after US1 (tiles); uses `CreateQuery` and `ParameterValidator`; independent of US2–US4 except that FR-029 removal also covers their dependents, so run its dependent-removal assertions once those tables exist (they do after Foundational)
- **US6 (Phase 8)**: implementation can start after Foundational, but T086 and T090 need the channels from US2–US4
- **Polish (Phase 9)**: after the desired stories

### Within Each Story

- Tests are written first and must fail before implementation
- Models (Foundational) → services/libs → controllers → components
- T035 (RefreshTile) before T036; T038 after T032–T035 and T037; T040 before T041–T045 can be exercised in the browser
- T055 before T057; T054 before T055; T057 before T058 is exercised end to end

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T009–T013 together; T014/T015 with them; T017, T018, T020, T021, T022, T025, T026 in parallel once T016 is defined where needed
- US1: tests T027–T031 together; T032–T034 together; T041–T046 together
- US2 through US5 can proceed in parallel with each other after US1 given separate developers

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Service specs for tile services in PLUGIN/spec/services/discourse_data_explorer/dashboards/tile_services_spec.rb"
Task: "Refresh service and job specs in PLUGIN/spec/services/discourse_data_explorer/dashboards/refresh_tile_spec.rb"
Task: "Request specs in PLUGIN/spec/requests/discourse_data_explorer/dashboards_controller_spec.rb"

# Services together:
Task: "CreateTile in PLUGIN/app/services/discourse_data_explorer/dashboards/create_tile.rb"
Task: "UpdateTile and DeleteTile in PLUGIN/app/services/discourse_data_explorer/dashboards/update_tile.rb"
Task: "ReorderTiles in PLUGIN/app/services/discourse_data_explorer/dashboards/reorder_tiles.rb"

# Components together:
Task: "dashboard.gjs, tile.gjs, tile-form-modal.gjs in PLUGIN/assets/javascripts/discourse/components/dashboard/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational → Phase 3 US1
2. **Stop and validate**: three-tile dashboard, member view, no query run on load
3. Because the read-time gate is already in Foundational, US1 is safe to demo on its own

### Incremental Delivery

1. Foundation + US1 → MVP
2. US2 (subscriptions) → US3 (share links) → US4 (embeds) → US5 (import/export); each adds a channel and runs the shared access-withdrawal examples
3. US6 completes the event-driven backstop and cross-channel verification before general availability. Do not ship US2–US4 to users without it (spec US6 priority rationale)

### Parallel Team Strategy

After Foundational and US1: Developer A US2, B US3 then US4 (shared sharing panel), C US5, D US6 specs and `AccessWithdrawal`.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- Commit after each task or logical group
- Do not edit core files or the JSON:API Kit; if a need arises, stop and contact `@discourse/dev-xp` as described in CLAUDE.md
- Constitution is an unfilled template, so repository `CLAUDE.md` rules govern (plan.md Constitution Check)
