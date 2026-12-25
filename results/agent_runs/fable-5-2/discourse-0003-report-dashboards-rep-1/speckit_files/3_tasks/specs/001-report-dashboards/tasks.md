---

description: "Task list for implementing Report Dashboards in the Data Explorer plugin"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD in so many words, but plan.md ("Testing"), research.md R23 and quickstart.md ("Automated checks") define the test suites this feature must ship with, and several success criteria (SC-002, SC-007, SC-008, SC-009) are only provable by specs. Within each story the test tasks come first and should fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- `DE/` = `plugins/discourse-data-explorer/` (the same shorthand research.md and quickstart.md use). All other paths are relative to the repository root.
- Server code is in the `DiscourseDataExplorer` namespace; new library code is under `DE/lib/discourse_data_explorer/dashboards/`, new services under `DE/app/services/discourse_data_explorer/dashboards/`.
- Browser code is under `DE/assets/javascripts/discourse/`; the admin tab under `DE/admin/assets/javascripts/admin/`.
- "R*n*" refers to a section of [research.md](./research.md); "FR-*n*" / "SC-*n*" to [spec.md](./spec.md).

## Field citations

Constrained fields are cited as `data-model.md Entity.field` and are not restated here; [data-model.md](./data-model.md) is the only source for their types, lengths, nullability, defaults, enum values, indexes and validation rules. `Entity` is the name used in the "Entity overview" diagram of data-model.md and resolves to these sections:

| Entity | data-model.md section |
|---|---|
| `Dashboard` | Dashboard — `data_explorer_dashboards` |
| `ReportManager` | Report manager mark — `data_explorer_report_managers` |
| `Tile` | Tile — `data_explorer_dashboard_tiles` |
| `TileResult` | Stored tile result — `data_explorer_tile_results` |
| `ShareLink` | Share link — `data_explorer_share_links` |
| `TileEmbed` | Embed grant — `data_explorer_tile_embeds` |
| `Subscription` | Subscription — `data_explorer_dashboard_subscriptions` |
| `SubscriptionRecipient` | Subscription recipient — `data_explorer_subscription_recipients` |
| `DeliveryFile` | Delivery file — `data_explorer_delivery_files` |
| `PendingReport` | Pending imported report — `data_explorer_pending_reports` |
| `DashboardView` | Dashboard view — `data_explorer_dashboard_views` |

## Rules that apply to every task

- **JSON:API Kit**: no task uses or changes it (plan.md gate, R2). Do not edit anything listed under "JSON:API Kit" in `CODEOWNERS`. If a task turns out to need a Kit change, stop that task, tell the engineer what the Kit cannot do and ask them to contact `@discourse/dev-xp`.
- Load the matching skill before the work it covers: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-writing-rspec-tests` (RSpec), `.skills/discourse-writing-js-tests` (QUnit), `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` (components, SCSS), `.skills/discourse-site-settings` (settings), `.skills/discourse-admin-ui` (admin tab).
- Business logic goes in `Service::Base` services; controllers authorise, rate-limit (R19) and render. Status codes follow the contracts.
- UI is built from ui-kit primitives and FormKit as named in R20; strings are translatable and in sentence case; CSS is BEM under the block `de-dashboard`.
- `DE/plugin.rb`, `DE/config/routes.rb`, `DE/config/locales/client.en.yml` and `DE/config/locales/server.en.yml` are shared files: tasks that edit them are never marked [P].

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The feature switch, shared constants and the stylesheet entry that everything else hangs on

- [ ] T001 Add the four site settings of R4 (names, types, defaults, ranges and `depends_on` as in data-model.md "Site settings and constants") to `DE/config/settings.yml`, with their descriptions under `site_settings` in `DE/config/locales/server.en.yml`
- [ ] T002 Create `DE/lib/discourse_data_explorer/dashboards.rb` with `Dashboards.enabled?`, `Dashboards.outside_sharing_enabled?` and the constants of data-model.md "Site settings and constants"; require it and add `GlobalSetting.add_default(:data_explorer_dashboard_refresh_capacity, 200)` in `DE/plugin.rb`
- [ ] T003 Create the empty BEM block `de-dashboard` in `DE/assets/stylesheets/dashboard.scss` and register the stylesheet in `DE/plugin.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, access rules and the activity log that every user story reads or writes (plan.md delivery step 0)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core extension point (R15)

- [ ] T004 Add a generic registry of plugin-registered group-history actions: the list in `lib/discourse_plugin_registry.rb`, `register_group_history_action(name, id)` (ids from 1000) in `lib/plugin/instance.rb`, merged into `GroupHistory.actions` in `app/models/group_history.rb`; comments describe the mechanism only and name no plugin
- [ ] T005 [P] Cover the registry in `spec/models/group_history_spec.rb` and `spec/lib/plugin/instance_spec.rb` (registered action is usable, core ids unchanged, id below 1000 or duplicate refused)

### Tables and models

Each task generates one reversible plugin migration with `bin/rails g plugin_migration <Name> --plugin-name=discourse-data-explorer` (file `DE/db/migrate/<timestamp>_<name>.rb`) following the conventions at the top of data-model.md, and creates the model.

- [ ] T006 Create the concern `DE/app/models/discourse_data_explorer/concerns/secret_address.rb` (random key, HMAC-derived address token, digest lookup, regeneration) exactly as R11 describes
- [ ] T007 [P] Migration `create_data_explorer_dashboards` and model `DE/app/models/discourse_data_explorer/dashboard.rb` per data-model.md `Dashboard.group_id` and `Dashboard.lock_version` (optimistic locking; destroys its tiles, subscriptions, pending reports and views)
- [ ] T008 [P] Migration `create_data_explorer_report_managers` and model `DE/app/models/discourse_data_explorer/report_manager.rb` per data-model.md `ReportManager.group_id`, `ReportManager.user_id` and `ReportManager.granted_by_id`, with the membership and not-an-owner validations stated there
- [ ] T009 [P] Migration `create_data_explorer_dashboard_tiles` and model `DE/app/models/discourse_data_explorer/dashboard_tile.rb` per data-model.md `Tile.dashboard_id`, `Tile.query_id`, `Tile.pending_report_id`, `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.position`, `Tile.params`, `Tile.created_by_id` and `Tile.updated_by_id`, including the check constraint, the dependent deletions, the derived display state (FR-019 table) and a `sharing_impact` count of links, embed, subscriptions and outside recipients (the `Impact` shape of contracts/group-dashboard-api.md)
- [ ] T010 [P] Migration `create_data_explorer_tile_results` and model `DE/app/models/discourse_data_explorer/tile_result.rb` per data-model.md `TileResult.tile_id`, `TileResult.columns`, `TileResult.column_types`, `TileResult.rows`, `TileResult.result_count`, `TileResult.duration_ms`, `TileResult.refreshed_at`, `TileResult.last_attempt_at`, `TileResult.last_attempt_status` and `TileResult.last_error`
- [ ] T011 [P] Migration `create_data_explorer_share_links` and model `DE/app/models/discourse_data_explorer/share_link.rb` (includes `SecretAddress`, T006) per data-model.md `ShareLink.tile_id`, `ShareLink.secret_key`, `ShareLink.token_digest`, `ShareLink.created_by_id`, `ShareLink.responsible_user_id`, `ShareLink.query_group_id`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.revoked_by_id`, `ShareLink.suspended_at`, `ShareLink.suspended_reason`, `ShareLink.view_count` and `ShareLink.last_viewed_at`, with the stored-state predicates of the state diagram
- [ ] T012 [P] Migration `create_data_explorer_tile_embeds` and model `DE/app/models/discourse_data_explorer/tile_embed.rb` (includes `SecretAddress`, T006) per data-model.md `TileEmbed.tile_id`, `TileEmbed.secret_key`, `TileEmbed.token_digest`, `TileEmbed.enabled_by_id`, `TileEmbed.responsible_user_id`, `TileEmbed.query_group_id`, `TileEmbed.suspended_at` and `TileEmbed.suspended_reason`
- [ ] T013 [P] Migration `create_data_explorer_dashboard_subscriptions` and model `DE/app/models/discourse_data_explorer/dashboard_subscription.rb` per data-model.md `Subscription.dashboard_id`, `Subscription.tile_id`, `Subscription.name`, `Subscription.frequency`, `Subscription.day_of_week`, `Subscription.day_of_month`, `Subscription.time_of_day`, `Subscription.timezone`, `Subscription.skip_empty`, `Subscription.allow_add_colleague` and `Subscription.created_by_id`
- [ ] T014 [P] Migration `create_data_explorer_subscription_recipients` and model `DE/app/models/discourse_data_explorer/subscription_recipient.rb` (includes `SecretAddress`, T006) per data-model.md `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.format`, `SubscriptionRecipient.time_of_day`, `SubscriptionRecipient.paused`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.added_by_user_id`, `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.responsible_user_id`, `SubscriptionRecipient.confirmed_at`, `SubscriptionRecipient.confirmation_digest`, `SubscriptionRecipient.confirmation_sent_at`, `SubscriptionRecipient.suspended_at`, `SubscriptionRecipient.suspended_reason`, `SubscriptionRecipient.secret_key`, `SubscriptionRecipient.token_digest`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.last_delivered_at` and `SubscriptionRecipient.last_skip_reason`, with the check constraint, partial unique indexes, validation rules and delivery-eligibility rules listed in that section
- [ ] T015 [P] Migration `create_data_explorer_delivery_files` and model `DE/app/models/discourse_data_explorer/delivery_file.rb` per data-model.md `DeliveryFile.subscription_id`, `DeliveryFile.tile_id`, `DeliveryFile.delivered_at`, `DeliveryFile.filename` and `DeliveryFile.content`
- [ ] T016 [P] Migration `create_data_explorer_pending_reports` and model `DE/app/models/discourse_data_explorer/pending_report.rb` per data-model.md `PendingReport.dashboard_id`, `PendingReport.name`, `PendingReport.description`, `PendingReport.sql`, `PendingReport.sql_digest`, `PendingReport.source_site`, `PendingReport.imported_by_id`, `PendingReport.status`, `PendingReport.reviewed_by_id`, `PendingReport.reviewed_at` and `PendingReport.query_id`; the model never executes `sql`
- [ ] T017 [P] Migration `create_data_explorer_dashboard_views` and model `DE/app/models/discourse_data_explorer/dashboard_view.rb` per data-model.md `DashboardView.dashboard_id`, `DashboardView.user_id` and `DashboardView.viewed_on`, with an upsert helper `record(dashboard, user)`
- [ ] T018 Add fabricators for all eleven models in `DE/spec/fabricators/dashboard_fabricator.rb`
- [ ] T019 [P] Model specs under `DE/spec/models/dashboards/` (one file per model of T007–T017 plus `secret_address_spec.rb`): validations, constraints and state predicates; addresses are 64 lowercase hex characters, stable across calls, unrelated between rows and replaced by regeneration

### Access rules and records

- [ ] T020 Add the guardian methods of R5 (`can_see_report_dashboard?`, `can_manage_report_dashboard?`, `can_see_dashboard_tile?`, `can_grant_report_managers?`) with `add_to_class(:guardian, …)` in `DE/plugin.rb`
- [ ] T021 Create `DE/lib/discourse_data_explorer/dashboards/access.rb` answering the five questions of plan.md "Access is evaluated when something is shown or sent" from current rows only: report-manager test and scope, tiles visible to a user, shared-with-dashboard-group, outside-shareable, and "servable" for a share link, an embed and an outside recipient (the live checks listed in data-model.md for ShareLink and TileEmbed and R14 layer 1)
- [ ] T022 Create `DE/lib/discourse_data_explorer/dashboards/activity_log.rb` (`ActivityLog.log`, masked addresses, system user for actors without an account, R15); register every action of data-model.md "Group activity log entries" with `register_group_history_action` in `DE/plugin.rb`; add their labels under `js.group_histories.actions` in `DE/config/locales/client.en.yml`
- [ ] T023 Create `DE/app/controllers/discourse_data_explorer/dashboard_base_controller.rb`, the parent of the group-dashboard controllers: `404` while the feature is off, for anonymous callers, unknown groups and non-members; `ensure_manager` / `ensure_granter` raising `Discourse::InvalidAccess`; dashboard lookup scoped to the group in the path; and the `409` / `422` error bodies of contracts/group-dashboard-api.md "Common rules"
- [ ] T024 [P] Specs `DE/spec/lib/dashboards/access_spec.rb`, `DE/spec/lib/dashboards/activity_log_spec.rb` and additions to `DE/spec/guardian_spec.rb`: every role rule (admin, owner, mark with and without membership, member, non-member) and every servable condition, one condition removed at a time

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - A team dashboard that is ready when you open it (Priority: P1) 🎯 MVP

**Goal**: A report manager builds a group's dashboard from tiles; tiles are refreshed in the background; every member sees the stored results with their age, without a report being run by the visit.

**Independent Test**: With the feature on and one report shared with a group, a group owner builds a three-tile dashboard, and a plain member of the group opens it and sees all three tiles with results and a refresh age, with no report being run by the visit (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T025 [P] [US1] Specs `DE/spec/lib/dashboards/tile_params_spec.rb`, `DE/spec/lib/dashboards/stored_result_set_spec.rb` and `DE/spec/lib/dashboards/audience_spec.rb`: R10 rules (internal parameter refused, unknown key, required, wrong type, missing record, failing parameter named), stored result behaves like a `PG::Result` for `add_extra_data`, and cards follow the viewer's guardian (SC-008)
- [ ] T026 [P] [US1] Specs `DE/spec/lib/dashboards/tile_refresher_spec.rb`, `DE/spec/jobs/regular/data_explorer/refresh_tile_spec.rb` and `DE/spec/jobs/scheduled/data_explorer/schedule_tile_refreshes_spec.rb` with frozen time: runs with no user and without `record_run!`, each failure kind keeps the last good result, `too_large` over 5 MB, oldest first, `capacity / 15` per run, ineligible tiles skipped, nothing while the feature is off (FR-016, FR-017)
- [ ] T027 [P] [US1] Service specs `DE/spec/services/dashboards/{create_tile,update_tile,destroy_tile,reorder_tiles,request_tile_refresh,grant_report_manager,revoke_report_manager}_spec.rb` using the service matchers: tile limit, report re-check (FR-009), parameter errors, stale `lock_version`, result deleted when report or parameters change, `confirm_impact` required when `sharing_impact` is non-zero, log entries written
- [ ] T028 [P] [US1] Request specs `DE/spec/requests/dashboards/dashboard_spec.rb`, `DE/spec/requests/dashboards/tiles_spec.rb` and `DE/spec/requests/dashboards/report_managers_spec.rb` against contracts/group-dashboard-api.md (Viewing, Tiles, Report managers): zero report executions on `GET /dashboard.json` (SC-002), `404` for non-members identical to `/g/:group_name/reports.json`, `403` for members on management routes, a narrower-audience tile absent for members who cannot open its report and a `RestrictedTile` for a manager who cannot, 100-row cap, manager-only fields absent for members, `429` on a second "Refresh now", daily view recorded once
- [ ] T029 [P] [US1] QUnit component tests `DE/test/javascripts/integration/components/dashboard/tile-test.gjs` and `DE/test/javascripts/integration/components/dashboard/tile-form-test.gjs`: each display state, an `html$` column shown as text (FR-014), visualization fallback notice for managers only, required-parameter error shown on the right parameter
- [ ] T030 [P] [US1] System spec `DE/spec/system/dashboards/build_dashboard_spec.rb` with page object `DE/spec/system/page_objects/pages/group_dashboard.rb`: an owner adds three tiles and reorders them, a member sees them with their age and no manage controls, the List tab still works; and confirm `DE/spec/system/reports_spec.rb` passes unchanged with the feature off

### Implementation for User Story 1

- [ ] T031 [P] [US1] Implement `DE/lib/discourse_data_explorer/dashboards/tile_params.rb` (`TileParams.validate(query, params)`, R10) for values stored in data-model.md `Tile.params`
- [ ] T032 [P] [US1] Implement `DE/lib/discourse_data_explorer/dashboards/stored_result_set.rb` (R7) over data-model.md `TileResult.columns`, `TileResult.column_types` and `TileResult.rows`
- [ ] T033 [US1] Implement `DE/lib/discourse_data_explorer/dashboards/audience.rb` with the member audience: related-object cards for a stored result resolved through `DataExplorer.add_extra_data` with the viewer's guardian (R7; depends on T032)
- [ ] T034 [US1] Implement `DE/lib/discourse_data_explorer/dashboards/tile_refresher.rb`: validate saved parameters, run with the existing safeguards and no `current_user`, store the result or record the failure in data-model.md `TileResult.last_attempt_status` and `TileResult.last_error` (R9, R6; depends on T031)
- [ ] T035 [P] [US1] Implement `DE/app/jobs/regular/data_explorer/refresh_tile.rb` (per-tile `DistributedMutex`, `low` queue) calling the refresher
- [ ] T036 [P] [US1] Implement `DE/app/jobs/scheduled/data_explorer/schedule_tile_refreshes.rb` (every minute, `cluster_concurrency 1`, eligibility and capacity of R9)
- [ ] T037 [P] [US1] Implement `DE/app/services/discourse_data_explorer/dashboards/create_tile.rb` (creates the dashboard row on first use, enforces the tile limit, re-checks the report choice and parameters, bumps `lock_version`, enqueues the first refresh, logs)
- [ ] T038 [P] [US1] Implement `DE/app/services/discourse_data_explorer/dashboards/update_tile.rb` (rename, resize and visualization leave the result untouched; a new report or parameters delete the stored result, need `confirm_impact` when `sharing_impact` is non-zero and apply the consequences stated in the Tile section of data-model.md; logs)
- [ ] T039 [P] [US1] Implement `DE/app/services/discourse_data_explorer/dashboards/destroy_tile.rb` (`confirm_impact` rule, dependent deletions, logs) and `DE/app/services/discourse_data_explorer/dashboards/reorder_tiles.rb` (`tile_ids` must be exactly the dashboard's tiles; rewrites data-model.md `Tile.position`)
- [ ] T040 [P] [US1] Implement `DE/app/services/discourse_data_explorer/dashboards/request_tile_refresh.rb`
- [ ] T041 [P] [US1] Implement `DE/app/services/discourse_data_explorer/dashboards/grant_report_manager.rb` and `DE/app/services/discourse_data_explorer/dashboards/revoke_report_manager.rb` (granter policy, idempotent grant, log entries)
- [ ] T042 [P] [US1] Create serializers `DE/app/serializers/discourse_data_explorer/tile_result_serializer.rb`, `dashboard_tile_serializer.rb`, `restricted_tile_serializer.rb`, `dashboard_serializer.rb` and `available_report_serializer.rb` in the same folder, producing the `Dashboard`, `Tile`, `RestrictedTile`, `Result` and `Report` shapes of contracts/group-dashboard-api.md; manager-only attributes gated on the scope's role; no SQL and no secrets
- [ ] T043 [US1] Implement `DE/app/controllers/discourse_data_explorer/dashboards_controller.rb` (parent: T023) with `show`, tile `show`, `available_reports`, tile `create` / `update` / `destroy`, `layout`, `refresh` (rate limit of R19 in a `before_action`) and `impact`; `show` runs no report and records the daily view
- [ ] T044 [US1] Implement `DE/app/controllers/discourse_data_explorer/report_managers_controller.rb` (`index`, `update`, `destroy`)
- [ ] T045 [US1] Declare the Viewing, Tiles and Report managers routes of contracts/group-dashboard-api.md in `DE/config/routes.rb`, before the existing `/g/:group_name/reports/:id` route
- [ ] T046 [US1] Add the US1 strings (tabs, tile form, states, notices, errors, report managers panel) to `DE/config/locales/client.en.yml` and the server-side error messages to `DE/config/locales/server.en.yml`
- [ ] T047 [P] [US1] Create `DE/assets/javascripts/discourse/lib/dashboard-api.js` with the `ajax` calls for the Viewing, Tiles and Report managers sections of contracts/group-dashboard-api.md (R3: no WarpDrive schema)
- [ ] T048 [US1] Add the `list` route in `DE/assets/javascripts/discourse/group-reports-route-map.js`; make `DE/assets/javascripts/discourse/routes/group/reports/index.js` load the dashboard when the feature is on and today's list when it is off; add `routes/group/reports/list.js` and `controllers/group/reports/list.js` under the same folders for the existing list (R20)
- [ ] T049 [US1] Update templates `DE/assets/javascripts/discourse/templates/group/reports.gjs` (Dashboard and List tabs with `DHorizontalOverflowNav` and `DNavItem`, shown only when the feature is on and the group has a report), `templates/group/reports/index.gjs` and new `templates/group/reports/list.gjs`
- [ ] T050 [US1] Verify that `DReorderableList` (`frontend/discourse/app/ui-kit/d-reorderable-list.gts`) can drive a CSS grid, then build `DE/assets/javascripts/discourse/components/dashboard/grid.gjs` with it, or with the `dDragAndDropSource` / `dDragAndDropTarget` modifiers plus a move menu if it cannot (R20); saving the order sends `lock_version` and asks for a reload on `409`; `DEmptyState` for an empty dashboard
- [ ] T051 [P] [US1] Create the tile renderers `DE/assets/javascripts/discourse/components/dashboard/tile-table.gjs` (column components limited to the allowlist of R8), `tile-number.gjs` (`DStatTiles`) and `tile-chart.gjs` (existing `DataExplorerChart`) in the same folder, each falling back to the table when the result does not fit
- [ ] T052 [US1] Create `DE/assets/javascripts/discourse/components/dashboard/tile.gjs` and `tile-state.gjs` in the same folder: title as escaped text, "Refreshed N min ago", the five display states, manager-only failure reason, narrower-audience notice, restricted placeholder, and the manager menu (edit, remove, refresh now)
- [ ] T053 [US1] Create `DE/assets/javascripts/discourse/components/dashboard/report-picker.gjs` (two sections of FR-009, unusable reports explained), `tile-form.gjs` in the same folder (FormKit; `ParamInputForm` placed beside the form) and `DE/assets/javascripts/discourse/components/modal/dashboard-tile.gjs`; on `422 confirmation_required` show the impact counts through the `dialog` service and retry with `confirm_impact` (FR-039)
- [ ] T054 [P] [US1] Create `DE/assets/javascripts/discourse/components/dashboard/report-managers-panel.gjs` (owners, marked members, mark and unmark for granters)
- [ ] T055 [US1] Style the grid (four, two and one columns), tile sizes and states in `DE/assets/stylesheets/dashboard.scss`

**Checkpoint**: User Story 1 is fully functional and testable on its own

---

## Phase 4: User Story 2 - Taking access away works everywhere at once (Priority: P1)

**Goal**: Removing a report from a group, a member from a group, or a manager's role takes effect on the next request everywhere, and stored state, suspensions and notifications follow within a minute.

**Independent Test**: With a tile and (fabricated) a subscription, a share link and an embed on it, remove the report from the group and confirm that the tile, its stored result and all three grants stop being servable without any further action (quickstart.md scenario 2; the public pages of later stories re-run the same checks end to end).

### Tests for User Story 2 ⚠️

- [ ] T056 [P] [US2] Specs `DE/spec/lib/dashboards/report_access_changed_spec.rb` and `DE/spec/lib/dashboards/membership_changed_spec.rb`: results deleted and grants suspended (`report_access_removed`) on un-share, hide and delete; re-sharing does not un-suspend (new `QueryGroup` id); a leaving member loses the mark and their recipient rows; a departing manager's links, embeds and outside recipients are suspended (`manager_departed`), logged, and the remaining managers (admins when none remain) are messaged; group deletion removes everything
- [ ] T057 [P] [US2] Spec `DE/spec/jobs/scheduled/data_explorer/reconcile_dashboard_access_spec.rb`: the same outcomes when no event fired (`GroupOwnerManager#remove`, direct `GroupUser` and `QueryGroup` deletes), tiles of vanished queries deleted, results nobody but admins can open deleted, invitations older than 7 days and delivery files older than 30 days deleted
- [ ] T058 [P] [US2] Request spec `DE/spec/requests/dashboards/access_removal_spec.rb`: immediately after each change and before any job runs, the tile is absent from `GET /dashboard.json`, a former member gets `404`, a former manager gets `403` on management routes, and every dashboard route answers `404` with the feature off (FR-001, FR-036, FR-038)
- [ ] T059 [P] [US2] Extend `DE/spec/services/{update_query,replace_query_groups,remove_query_groups,destroy_query}_spec.rb` and `DE/spec/lib/query_updater_spec.rb` to assert the report-access step runs, and that existing behaviour is unchanged

### Implementation for User Story 2

- [ ] T060 [P] [US2] Implement `DE/lib/discourse_data_explorer/dashboards/notifier.rb`: system personal messages to a group's current report managers or to the admins group (R17 "Notifications"), with the message texts in `DE/config/locales/server.en.yml`
- [ ] T061 [US2] Implement `DE/lib/discourse_data_explorer/dashboards/report_access_changed.rb` (R14 layer 2): delete stored results and set data-model.md `ShareLink.suspended_at` / `ShareLink.suspended_reason` and `TileEmbed.suspended_at` / `TileEmbed.suspended_reason` for tiles whose dashboard group lost the report or whose report was hidden
- [ ] T062 [US2] Call `Dashboards::ReportAccessChanged` as one added step in `DE/app/services/discourse_data_explorer/update_query.rb`, `replace_query_groups.rb`, `remove_query_groups.rb` and `destroy_query.rb` in the same folder, and from `DE/lib/discourse_data_explorer/query_updater.rb` and `DE/lib/discourse_data_explorer/query_destroyer.rb`
- [ ] T063 [US2] Implement `DE/lib/discourse_data_explorer/dashboards/membership_changed.rb`: member left (delete mark and own recipient rows), manager departed (suspend what they were responsible for via `ShareLink.responsible_user_id`, `TileEmbed.responsible_user_id` and `SubscriptionRecipient.responsible_user_id` of data-model.md, log, notify) and group removed (delete the dashboard and marks)
- [ ] T064 [US2] Wire `on(:user_removed_from_group)`, `on(:user_destroyed)`, `on(:group_destroyed)` and an `after_commit` on `User` for `active` changes to `Dashboards::MembershipChanged` in `DE/plugin.rb`; make `revoke_report_manager.rb` (T041) call it too
- [ ] T065 [US2] Implement `DE/app/jobs/scheduled/data_explorer/reconcile_dashboard_access.rb` (every minute, set-based, R14 layer 3), reusing the two classes above for suspension, cleanup and notification
- [ ] T066 [US2] Show the suspended count and "who can see this" consequences on manager tiles: add `sharing_summary.suspended` handling to `DE/assets/javascripts/discourse/components/dashboard/tile.gjs` with its string in `DE/config/locales/client.en.yml`

**Checkpoint**: User Stories 1 and 2 both work; access removal is enforced by live checks and kept truthful by hooks and the reconciliation job

---

## Phase 5: User Story 3 - A member subscribes themselves (Priority: P2)

**Goal**: A member subscribes to a tile or to the whole dashboard and receives personal messages on their schedule, each ending with the same manage link.

**Independent Test**: A member subscribes to a tile with a schedule a few minutes ahead and receives a personal message containing the tile's latest result in the chosen format, ending with a manage link (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [ ] T067 [P] [US3] Spec `DE/spec/lib/dashboards/schedule_spec.rb` with frozen time: the four frequencies, weekdays in the subscription's timezone, days 29–31 in short months, both daylight-saving transitions, recipient time override
- [ ] T068 [P] [US3] Specs `DE/spec/lib/dashboards/delivery_builder_spec.rb` and additions to `DE/spec/result_to_markdown_spec.rb`: body and subject exactly as contracts/deliveries.md, 100-row cap with the truncation line, charts and numbers as tables, dashboard order, only tiles the recipient may see, ids labelled only for objects the recipient may see, default arguments leave the automation output unchanged (FR-057)
- [ ] T069 [P] [US3] Job specs `DE/spec/jobs/scheduled/data_explorer/deliver_due_subscriptions_spec.rb` and `DE/spec/jobs/regular/data_explorer/deliver_subscription_spec.rb`: at-most-once claim, no backlog burst after 24 hours, stale tile refreshed first and last result used when that fails, "Skip when empty", nothing for paused, suspended, inactive or former members, nothing while the feature is off, identical manage link across deliveries (SC-010)
- [ ] T070 [P] [US3] Service specs `DE/spec/services/dashboards/{create_subscription,update_subscription,destroy_subscription,update_recipient,remove_recipient}_spec.rb`: a non-manager can only create, edit and delete their own single-recipient subscription, for a tile they can see or the dashboard
- [ ] T071 [P] [US3] Request specs `DE/spec/requests/dashboards/subscriptions_spec.rb`, `DE/spec/requests/dashboards/delivery_files_spec.rb` and `DE/spec/requests/dashboards/public_manage_spec.rb`: contract shapes, members see only their own, CSV served only to a signed-in recipient who is still a member and may still see the tile, manage `GET` changes nothing, each `POST` intent, generic `404` page for unknown tokens and former members, headers of contracts/public-pages.md
- [ ] T072 [P] [US3] QUnit test `DE/test/javascripts/integration/components/dashboard/subscription-form-test.gjs`: fields shown per frequency, defaults (member's timezone, 1st of the month)

### Implementation for User Story 3

- [ ] T073 [P] [US3] Implement `DE/lib/discourse_data_explorer/dashboards/schedule.rb` (`Schedule.next_occurrence`, R16) from data-model.md `Subscription.frequency`, `Subscription.day_of_week`, `Subscription.day_of_month`, `Subscription.time_of_day`, `Subscription.timezone` and `SubscriptionRecipient.time_of_day`
- [ ] T074 [P] [US3] Add optional `guardian:` and `limit:` (both defaulting to today's behaviour) to `DE/lib/discourse_data_explorer/result_to_markdown.rb`
- [ ] T075 [US3] Add the recipient audience to `DE/lib/discourse_data_explorer/dashboards/audience.rb` and implement `DE/lib/discourse_data_explorer/dashboards/delivery_builder.rb`: tiles, subject, Markdown body, reason sentence, manage URL and CSVs for one recipient, per contracts/deliveries.md
- [ ] T076 [P] [US3] Implement `DE/app/services/discourse_data_explorer/dashboards/create_subscription.rb`, `update_subscription.rb` and `destroy_subscription.rb` in the same folder (self-subscription path; sets data-model.md `SubscriptionRecipient.added_via` to `self_service` and computes `SubscriptionRecipient.next_delivery_at`; log entries)
- [ ] T077 [P] [US3] Implement `DE/app/services/discourse_data_explorer/dashboards/update_recipient.rb` (pause, resume, format, time; reschedules) and `remove_recipient.rb` in the same folder (deletes the subscription when no recipient is left; logs); both usable by a signed-in caller and by a manage-link holder
- [ ] T078 [P] [US3] Create serializers `DE/app/serializers/discourse_data_explorer/dashboard_subscription_serializer.rb` and `subscription_recipient_serializer.rb` in the same folder (`Subscription` and `Recipient` shapes; outside addresses only for managers and admins) and add `my_subscriptions` to `dashboard_serializer.rb`
- [ ] T079 [US3] Implement `DE/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` (`index`, `create`, `update`, `destroy`, recipient `update` and `destroy`) and `DE/app/controllers/discourse_data_explorer/delivery_files_controller.rb` (the access re-check of the DeliveryFile section of data-model.md, otherwise `404`)
- [ ] T080 [P] [US3] Implement `DE/app/jobs/scheduled/data_explorer/deliver_due_subscriptions.rb` (conditional-update claim on data-model.md `SubscriptionRecipient.next_delivery_at`, R16)
- [ ] T081 [US3] Implement `DE/app/jobs/regular/data_explorer/deliver_subscription.rb` for member recipients: re-check eligibility, refresh stale tiles inline, build, apply "Skip when empty", store delivery files, send one personal message from the system user with `PostCreator`, set data-model.md `SubscriptionRecipient.last_delivered_at` (R17)
- [ ] T082 [US3] Create the public page base `DE/app/controllers/discourse_data_explorer/public/base_controller.rb` (no layout, skips of R12, token shape check, headers and CSP of contracts/public-pages.md, per-IP limits of R19, one `render_unavailable`) with views `DE/app/views/discourse_data_explorer/public/unavailable.html.erb` and `_styles.css.erb` in the same folder
- [ ] T083 [US3] Implement `DE/app/controllers/discourse_data_explorer/public/subscription_management_controller.rb` (`show` renders only; `update` handles the `pause`, `resume`, `update` and `unsubscribe` intents with CSRF and a `303` back) and `DE/app/views/discourse_data_explorer/public/manage.html.erb`, showing only what FR-029 allows
- [ ] T084 [US3] Declare the Subscriptions, Delivery files and manage-page routes in `DE/config/routes.rb`
- [ ] T085 [US3] Add the US3 strings to `DE/config/locales/client.en.yml` (subscription form and list) and `DE/config/locales/server.en.yml` (delivery subject, body lines, reasons, manage and generic pages)
- [ ] T086 [P] [US3] Create `DE/assets/javascripts/discourse/components/dashboard/subscription-form.gjs` (FormKit, `TimezoneInput`, `DTimeInput`), `subscription-list.gjs` in the same folder and `DE/assets/javascripts/discourse/components/modal/dashboard-subscription.gjs`
- [ ] T087 [US3] Add the subscription calls to `DE/assets/javascripts/discourse/lib/dashboard-api.js`, a Subscribe action on `components/dashboard/tile.gjs` and a dashboard-level Subscribe and "My subscriptions" entry in `DE/assets/javascripts/discourse/templates/group/reports/index.gjs`

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 4 - A manager sends the dashboard to the team and to people outside the forum (Priority: P3)

**Goal**: A report manager adds members and outside email addresses to a subscription; outside addresses get email and manage their own delivery without signing in; "Add a colleague" works within the limits of FR-030.

**Independent Test**: A report manager creates a subscription with one group member and one outside email address; both receive the delivery (personal message and email); the outside recipient pauses their own delivery from the manage link without signing in (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [ ] T088 [P] [US4] Service specs `DE/spec/services/dashboards/{add_recipients,confirm_recipient,invite_colleague,confirm_colleague}_spec.rb`: only managers add others, a member's email becomes the member and does not count, invalid and screened addresses, the limit counts unconfirmed invitations, outside addresses refused on a tile that is not outside-shareable, no chaining, single-use confirmation that lapses after 7 days, managers notified, log entries with masked addresses
- [ ] T089 [P] [US4] Specs `DE/spec/mailers/dashboard_mailer_spec.rb` and additions to `DE/spec/jobs/regular/data_explorer/deliver_subscription_spec.rb`: email content equals the personal message, CSV attachments and the 5 MB rule, `List-Unsubscribe` headers, `EmailLog` row of type `data_explorer_subscription`, outside recipients get only tiles shared with the dashboard's group and only publicly visible cards, nothing when suspended, unconfirmed, outside sharing off or the responsible manager departed, skip reason recorded when site email is disabled
- [ ] T090 [P] [US4] Request specs `DE/spec/requests/dashboards/recipients_spec.rb` and `DE/spec/requests/dashboards/public_colleagues_spec.rb`: `403` for a non-manager adding someone else, `422` stating the limit, manage page of an outside recipient shows no data and no other recipients, one-click unsubscribe without CSRF, "Add a colleague" offered and accepted only for manager-added outside recipients, uniform response for new, existing and screened addresses, the R19 limits, altered tokens and numeric ids yield the generic page (SC-007), bounce removes the recipient
- [ ] T091 [P] [US4] System spec `DE/spec/system/dashboards/manage_subscription_spec.rb`: a signed-out visitor pauses and resumes from the manage page; reloading changes nothing

### Implementation for User Story 4

- [ ] T092 [US4] Add the outside audience to `DE/lib/discourse_data_explorer/dashboards/audience.rb` (R7: anonymous guardian for topics and posts, the stated rules for users, badges, groups and categories, no cards on login-required sites)
- [ ] T093 [P] [US4] Implement `DE/app/services/discourse_data_explorer/dashboards/add_recipients.rb` applying the validation rules of the SubscriptionRecipient section of data-model.md (`SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.added_via`, `SubscriptionRecipient.responsible_user_id`), and let `create_subscription.rb` accept `recipients` from managers through it
- [ ] T094 [P] [US4] Implement `DE/app/services/discourse_data_explorer/dashboards/confirm_recipient.rb` (a current manager or admin takes responsibility for a suspended outside recipient, R14)
- [ ] T095 [P] [US4] Implement `DE/app/services/discourse_data_explorer/dashboards/invite_colleague.rb` and `confirm_colleague.rb` in the same folder using data-model.md `SubscriptionRecipient.added_by_recipient_id`, `SubscriptionRecipient.confirmation_digest`, `SubscriptionRecipient.confirmation_sent_at` and `SubscriptionRecipient.confirmed_at` (R13)
- [ ] T096 [US4] Implement `DE/app/mailers/discourse_data_explorer/dashboard_mailer.rb` (`delivery` and `colleague_confirmation`, `Email::BuildEmailHelper`, headers of contracts/deliveries.md) with its texts in `DE/config/locales/server.en.yml`
- [ ] T097 [US4] Extend `DE/app/jobs/regular/data_explorer/deliver_subscription.rb` and `DE/lib/discourse_data_explorer/dashboards/delivery_builder.rb` with the email channel: outside eligibility, outside audience, attachments, `Email::Sender` with type `data_explorer_subscription`, data-model.md `SubscriptionRecipient.last_skip_reason`
- [ ] T098 [US4] Extend `DE/app/controllers/discourse_data_explorer/public/subscription_management_controller.rb` with the RFC 8058 one-click `unsubscribe`, `colleagues` (uniform response) and the confirmation `show` / `confirm` actions; add the "Add a colleague" form to `manage.html.erb` and create `DE/app/views/discourse_data_explorer/public/confirm.html.erb`
- [ ] T099 [US4] Add recipient `create` and `confirm` actions to `DE/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` and declare them, with the one-click, colleague and confirmation routes, in `DE/config/routes.rb`
- [ ] T100 [US4] Remove bounced outside recipients: `on(:email_bounce)` in `DE/plugin.rb` and a query over bounced `EmailLog` rows of type `data_explorer_subscription` in `DE/app/jobs/scheduled/data_explorer/reconcile_dashboard_access.rb`, each freeing the slot and logging
- [ ] T101 [US4] Extend `DE/assets/javascripts/discourse/components/dashboard/subscription-form.gjs` and `subscription-list.gjs` for managers (members and outside addresses, limit message, how each recipient was added, status, skip reason, remove, confirm suspended, "Add a colleague" switch; outside addresses unavailable with an explanation when the tile is not outside-shareable), with strings in `DE/config/locales/client.en.yml`

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - A share link for a tile (Priority: P3)

**Goal**: A report manager creates, lists and revokes secret share links for a tile; anyone holding a link sees the tile's title, stored result, age and a CSV download without an account; admins can oversee and revoke.

**Independent Test**: A report manager creates a share link, opens it in a signed-out browser and sees the tile; revokes it and sees a "link no longer available" page (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [ ] T102 [P] [US5] Service specs `DE/spec/services/dashboards/{create_share_link,revoke_share_link,confirm_share_link}_spec.rb` and spec `DE/spec/lib/dashboards/svg_chart_spec.rb`: expiry choices, refusal when the tile is not outside-shareable, confirm re-binds the responsible manager and the `QueryGroup` row, log entries; SVG output escapes labels and falls back when the result is not chartable
- [ ] T103 [P] [US5] Request specs `DE/spec/requests/dashboards/sharing_spec.rb` and `DE/spec/requests/dashboards/public_share_links_spec.rb`: Sharing panel contract, URLs only for managers, revoked links not listed; public page content and headers, view counted (CSV not), zero report executions (SC-002), only anonymous-visible cards (SC-008), an `html$` cell and a script-bearing title rendered as text, link survives rename, resize, reorder and report edit, and a byte-identical generic page (apart from the nonce) for unknown, altered, expired, revoked, suspended, un-shared, hidden, manager-departed, outside-sharing-off and feature-off cases (SC-007)
- [ ] T104 [P] [US5] Request spec `DE/spec/requests/dashboards/admin_sharing_spec.rb` against contracts/admin-api.md "Outside sharing overview" for `share_links` and `recipients`: admins only, `404` with the feature off, no URLs returned, deletions logged
- [ ] T105 [P] [US5] System spec `DE/spec/system/dashboards/share_link_spec.rb` (create, open signed out, revoke) and QUnit test `DE/test/javascripts/integration/components/dashboard/sharing-panel-test.gjs` (unavailable reasons, suspended link with Confirm)

### Implementation for User Story 5

- [ ] T106 [P] [US5] Implement `DE/lib/discourse_data_explorer/dashboards/svg_chart.rb` (inline bar and line charts, R12)
- [ ] T107 [P] [US5] Implement `DE/app/services/discourse_data_explorer/dashboards/create_share_link.rb` (sets data-model.md `ShareLink.expires_at`, `ShareLink.created_by_id`, `ShareLink.responsible_user_id` and `ShareLink.query_group_id`), `revoke_share_link.rb` (`ShareLink.revoked_at`, `ShareLink.revoked_by_id`) and `confirm_share_link.rb` in the same folder, each logging
- [ ] T108 [P] [US5] Create `DE/app/serializers/discourse_data_explorer/share_link_serializer.rb` (`ShareLink` shape; `url` derived, never the key or digest)
- [ ] T109 [US5] Implement `DE/app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb` with `show` (availability and reasons) and share-link `create` (rate limit of R19), `destroy` and `confirm`
- [ ] T110 [US5] Implement `DE/app/controllers/discourse_data_explorer/public/share_links_controller.rb` (`show` and CSV; live checks through `Dashboards::Access`; atomic increment of data-model.md `ShareLink.view_count` and `ShareLink.last_viewed_at`) with views `DE/app/views/discourse_data_explorer/public/share_link.html.erb` and the shared partial `_tile.html.erb` in the same folder (table, number, SVG chart with its data table, age and empty states; `url` cells linked only for http and https)
- [ ] T111 [US5] Implement `DE/app/controllers/discourse_data_explorer/admin/dashboards_controller.rb` with `sharing` (types `share_links` and `recipients`, paging) and the share-link and recipient deletions of contracts/admin-api.md
- [ ] T112 [US5] Declare the Sharing panel, public share-link and admin oversight routes in `DE/config/routes.rb`
- [ ] T113 [US5] Add the US5 strings to `DE/config/locales/client.en.yml` (Sharing panel, admin tab) and `DE/config/locales/server.en.yml` (share page, "no longer available")
- [ ] T114 [US5] Create `DE/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs` and `DE/assets/javascripts/discourse/components/modal/dashboard-sharing.gjs` (create with expiry, `DCopyButton`, creator, dates, view count, revoke, confirm suspended, unavailable explanation), add the calls to `lib/dashboard-api.js` and a Sharing entry to the tile's manager menu in `components/dashboard/tile.gjs`
- [ ] T115 [US5] Add the admin "Dashboards" tab per `.skills/discourse-admin-ui`: route `dashboards` in `DE/assets/javascripts/discourse/explorer-route-map.js`, route file `DE/assets/javascripts/discourse/routes/admin-plugins/show/explorer/dashboards.js`, template `DE/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/dashboards.gjs` and component `DE/admin/assets/javascripts/admin/components/dashboard-sharing-overview.gjs` listing share links and outside recipients with revoke and a link to the filtered site settings

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - A tile on the company intranet (Priority: P4)

**Goal**: A report manager allows a tile to be embedded on hosts the admin has listed; the embed shows without sign-in, follows a scheme, and stops everywhere when turned off or regenerated.

**Independent Test**: With a host listed in the embedding settings, a manager enables embedding, places the snippet on a page on that host and sees the tile without being signed in; the same snippet on a page on an unlisted host does not display (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [ ] T116 [P] [US6] Service specs `DE/spec/services/dashboards/{enable_embed,disable_embed,regenerate_embed,confirm_embed}_spec.rb`: refused without `acknowledged`, without an embedding host, or when the tile is not outside-shareable; regeneration replaces the address; log entries
- [ ] T117 [P] [US6] Request specs `DE/spec/requests/dashboards/embed_spec.rb` and `DE/spec/requests/dashboards/public_embeds_spec.rb`: contract of the embed actions; `frame-ancestors` lists exactly the embedding hosts and `X-Frame-Options` is absent; the `Referer` header has no effect; `scheme` values; old address generic after disable and regenerate; generic page with no host configured; "Open in Discourse" only with a session that may see the tile; no CSV; zero report executions; enumeration yields nothing (SC-007); admin `embeds` listing and deletion

### Implementation for User Story 6

- [ ] T118 [P] [US6] Implement `DE/app/services/discourse_data_explorer/dashboards/enable_embed.rb` (sets data-model.md `TileEmbed.enabled_by_id`, `TileEmbed.responsible_user_id` and `TileEmbed.query_group_id`), `disable_embed.rb`, `regenerate_embed.rb` (replaces `TileEmbed.secret_key` and `TileEmbed.token_digest`) and `confirm_embed.rb` in the same folder, each logging
- [ ] T119 [P] [US6] Create `DE/app/serializers/discourse_data_explorer/tile_embed_serializer.rb` (`Embed` shape with `url` and the snippet of R21)
- [ ] T120 [US6] Add the embed `update`, `destroy`, `regenerate` and `confirm` actions and `embedding_hosts_configured` to `DE/app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb`
- [ ] T121 [US6] Implement `DE/app/controllers/discourse_data_explorer/public/embeds_controller.rb` (live checks plus at least one `EmbeddableHost`, headers of R21, scheme, session-dependent link) and `DE/app/views/discourse_data_explorer/public/embed.html.erb` (reuses `_tile.html.erb`, 5-minute meta refresh, light and dark scheme classes in `_styles.css.erb`)
- [ ] T122 [US6] Add the `embeds` type and embed deletion to `DE/app/controllers/discourse_data_explorer/admin/dashboards_controller.rb` and declare the embed routes (manager, public, admin) in `DE/config/routes.rb`
- [ ] T123 [US6] Add the embed section to `DE/assets/javascripts/discourse/components/dashboard/sharing-panel.gjs` (FR-048 notice confirmed through the `dialog` service, snippet with `DCopyButton`, regenerate, turn off, confirm suspended, "an admin must list the intranet host first"), an embeds list to `DE/admin/assets/javascripts/admin/components/dashboard-sharing-overview.gjs`, the calls in `lib/dashboard-api.js`, and strings in `DE/config/locales/client.en.yml` and `DE/config/locales/server.en.yml`

**Checkpoint**: User Stories 1–6 work independently

---

## Phase 9: User Story 7 - Moving a dashboard between sites (Priority: P5)

**Goal**: A report manager exports a dashboard to a file and imports it elsewhere; existing reports attach at once, and reports new to the site become runnable only after an admin approves them.

**Independent Test**: Export a dashboard, import the file into the same group on a site that already has the same reports shared with that group, and confirm the dashboard is rebuilt with the same tiles and layout without any admin involvement (quickstart.md scenario 7).

### Tests for User Story 7 ⚠️

- [ ] T124 [P] [US7] Spec `DE/spec/lib/dashboards/export_format_spec.rb`: output validates against contracts/dashboard-export.schema.json and carries no results, ids, user names or sharing; SQL only for reports shared with the group; parsing refuses malformed JSON, excessive depth, files over 3 MB, an unsupported version, unknown enums, too many tiles and bad parameters, naming the tile index and field; plan resolution follows the five rules of R18
- [ ] T125 [P] [US7] Service specs `DE/spec/services/dashboards/{export_dashboard,preview_import,import_dashboard,approve_pending_report,reject_pending_report}_spec.rb`: all-or-nothing, `plan_digest` and `lock_version` mismatches, a non-admin import creates no `Query` row (SC-009) and does not attach to a report it could not choose (FR-052), an admin import creates reports tagged `imported` and shared with the group, existing links, embeds and tile subscriptions end and none are created (FR-054), approval refuses a stale digest and never runs the SQL, rejection deletes the waiting tiles
- [ ] T126 [P] [US7] Request specs `DE/spec/requests/dashboards/export_import_spec.rb` and `DE/spec/requests/dashboards/admin_pending_reports_spec.rb`: file name and headers, `403` for non-managers, SQL echoed only to admins in `reports_to_create`, `409` and `422` bodies, R19 limits, admins-only approval endpoints, admins messaged when approval is needed
- [ ] T127 [P] [US7] QUnit test `DE/test/javascripts/integration/components/dashboard/import-dashboard-test.gjs`: the confirmation lists each tile's action and what will end; errors name the failing tile

### Implementation for User Story 7

- [ ] T128 [US7] Implement `DE/lib/discourse_data_explorer/dashboards/export_format.rb`: build the file, parse and validate it field by field, resolve each tile's report, and compute the `ImportPlan` with its `plan_digest` (R18)
- [ ] T129 [P] [US7] Implement `DE/app/services/discourse_data_explorer/dashboards/export_dashboard.rb` (manager policy, log entry)
- [ ] T130 [P] [US7] Implement `DE/app/services/discourse_data_explorer/dashboards/preview_import.rb` and `import_dashboard.rb` in the same folder: one transaction replacing tiles and layout, creating reports (admin importer) or data-model.md `PendingReport.sql` / `PendingReport.sql_digest` rows (other importers), deleting unreferenced pending rows, bumping `lock_version`, enqueuing refreshes, notifying admins, logging
- [ ] T131 [P] [US7] Implement `DE/app/services/discourse_data_explorer/dashboards/approve_pending_report.rb` and `reject_pending_report.rb` in the same folder following the PendingReport lifecycle in data-model.md (`PendingReport.status`, `PendingReport.reviewed_by_id`, `PendingReport.reviewed_at`, `PendingReport.query_id`), each logging
- [ ] T132 [P] [US7] Create `DE/app/serializers/discourse_data_explorer/pending_report_serializer.rb` (`PendingReport` shape of contracts/admin-api.md)
- [ ] T133 [US7] Add `export`, `import_preview` and `import` (rate limits of R19) to `DE/app/controllers/discourse_data_explorer/dashboards_controller.rb` and the pending-report `index`, `approve` and `reject` actions to `DE/app/controllers/discourse_data_explorer/admin/dashboards_controller.rb`; declare their routes in `DE/config/routes.rb`
- [ ] T134 [US7] Create `DE/assets/javascripts/discourse/components/dashboard/export-button.gjs`, `import-dashboard.gjs` in the same folder and `DE/assets/javascripts/discourse/components/modal/dashboard-import.gjs` (pick file, preview, confirm with `plan_digest`), add the calls to `lib/dashboard-api.js` and the two actions to `templates/group/reports/index.gjs`
- [ ] T135 [US7] Add `DE/admin/assets/javascripts/admin/components/dashboard-pending-reports.gjs` to the admin "Dashboards" tab (definition shown as text, approve quoting the digest, reject), and the US7 strings to `DE/config/locales/client.en.yml` and `DE/config/locales/server.en.yml`

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Proof across stories and hand-off

- [ ] T136 [P] Access matrix spec `DE/spec/requests/dashboards/access_matrix_spec.rb`: anonymous, non-member, member, marked manager, owner and admin against every route of contracts/group-dashboard-api.md and contracts/admin-api.md (FR-005, R23)
- [ ] T137 [P] Enumeration spec `DE/spec/requests/dashboards/enumeration_spec.rb`: for every public route of contracts/public-pages.md, numeric ids, altered tokens and tokens of another kind reveal nothing and change nothing, and the unknown-token limit answers `429` (SC-007)
- [ ] T138 [P] Records spec `DE/spec/requests/dashboards/activity_log_spec.rb`: one group-history entry with the right actor per action listed in FR-055, visible at `/g/:name/manage/logs` to an owner, with no secret, SQL or full outside address
- [ ] T139 [P] Add an operators' note to `DE/README.md`: rotating `secret_key_base` invalidates share links, embed snippets and manage links; `data_explorer_dashboard_refresh_capacity`; outgoing-mail switches and skipped deliveries
- [ ] T140 Run `bin/rspec plugins/discourse-data-explorer/spec` and `bin/qunit plugins/discourse-data-explorer/test/javascripts`; all pre-existing specs (List tab, report runs, recurring-report automations in `DE/spec/automation/`) must pass unchanged (FR-002, FR-057)
- [ ] T141 Measure SC-001 as in quickstart.md "Timing check"; if the 95th percentile exceeds 400 ms, batch related-object lookups across tiles in `DE/lib/discourse_data_explorer/dashboards/audience.rb`
- [ ] T142 Walk through manual scenarios 1–8 of `specs/001-report-dashboards/quickstart.md` and fix what they uncover
- [ ] T143 Run `bin/lint --fix` on every changed file under `DE/`, `lib/`, `app/models/group_history.rb` and `spec/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see below for the dependencies between stories
- **Polish (Phase 10)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1) ─▶ US2 (P1) ─┬─▶ US3 (P2) ─▶ US4 (P3)
                                               ├─▶ US5 (P3) ─▶ US6 (P4)
                                               └─▶ US7 (P5)
```

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Needs US1 (tiles and stored results to take away). Because every table and `Dashboards::Access` are foundational, US2 is complete on its own against fabricated subscriptions, links and embeds; later stories do not have to extend it, except T100 (bounces) in US4.
- **US3 (P2)**: Needs US1. Should follow US2 so deliveries are covered by access removal before they ship.
- **US4 (P3)**: Needs US3 (subscriptions, delivery job, manage page, public page base) and US2 (suspension of outside recipients).
- **US5 (P3)**: Needs US1 and US2, plus the public page base T082 from US3. If US5 is built before US3, do T082 first; nothing else in US3 is required.
- **US6 (P4)**: Needs US5 (Sharing panel, `_tile.html.erb`, admin tab and controller).
- **US7 (P5)**: Needs US1 and US2. The pending-reports section of the admin tab (T135) attaches to the tab created in T115; if US7 is built before US5, do T115 first.

### Within Each User Story

- Tests are written first and fail before implementation
- Library classes before services; services before controllers; controllers before routes; server before browser code
- Tasks that edit `DE/plugin.rb`, `DE/config/routes.rb` or the locale files run one at a time
- Story complete before moving to the next priority

### Parallel Opportunities

- Phase 2: T005 alongside T006; T007–T017 together once T006 exists; T019 and T024 alongside later foundational tasks
- Every story: all test tasks marked [P] together; then the [P] library, service and serializer tasks together
- After US2: US3, US5 (with T082) and US7 (with T115) can be staffed in parallel
- Phase 10: T136–T139 together

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Specs tile_params_spec.rb, stored_result_set_spec.rb, audience_spec.rb in DE/spec/lib/dashboards/"
Task: "Specs tile_refresher_spec.rb, refresh_tile_spec.rb, schedule_tile_refreshes_spec.rb"
Task: "Service specs in DE/spec/services/dashboards/"
Task: "Request specs dashboard_spec.rb, tiles_spec.rb, report_managers_spec.rb in DE/spec/requests/dashboards/"
Task: "QUnit tests tile-test.gjs and tile-form-test.gjs"
Task: "System spec build_dashboard_spec.rb with its page object"

# Then the independent building blocks:
Task: "Implement DE/lib/discourse_data_explorer/dashboards/tile_params.rb"
Task: "Implement DE/lib/discourse_data_explorer/dashboards/stored_result_set.rb"

# Then the services, each in its own file:
Task: "Implement create_tile.rb"
Task: "Implement update_tile.rb"
Task: "Implement destroy_tile.rb and reorder_tiles.rb"
Task: "Implement request_tile_refresh.rb"
Task: "Implement grant_report_manager.rb and revoke_report_manager.rb"
Task: "Create the five serializers"
```

## Parallel Example: User Story 2

```bash
Task: "Specs report_access_changed_spec.rb and membership_changed_spec.rb"
Task: "Spec reconcile_dashboard_access_spec.rb"
Task: "Request spec access_removal_spec.rb"
Task: "Extend the existing query service specs"
Task: "Implement DE/lib/discourse_data_explorer/dashboards/notifier.rb"
```

## Parallel Example: User Story 3

```bash
Task: "Implement DE/lib/discourse_data_explorer/dashboards/schedule.rb"
Task: "Add guardian: and limit: to DE/lib/discourse_data_explorer/result_to_markdown.rb"
Task: "Implement create_subscription.rb, update_subscription.rb, destroy_subscription.rb"
Task: "Implement update_recipient.rb and remove_recipient.rb"
Task: "Create the subscription and recipient serializers"
```

## Parallel Example: User Story 4

```bash
Task: "Implement add_recipients.rb"
Task: "Implement confirm_recipient.rb"
Task: "Implement invite_colleague.rb and confirm_colleague.rb"
```

## Parallel Example: User Story 5

```bash
Task: "Implement DE/lib/discourse_data_explorer/dashboards/svg_chart.rb"
Task: "Implement create_share_link.rb, revoke_share_link.rb, confirm_share_link.rb"
Task: "Create share_link_serializer.rb"
```

## Parallel Example: User Story 6

```bash
Task: "Implement enable_embed.rb, disable_embed.rb, regenerate_embed.rb, confirm_embed.rb"
Task: "Create tile_embed_serializer.rb"
```

## Parallel Example: User Story 7

```bash
# After export_format.rb exists:
Task: "Implement export_dashboard.rb"
Task: "Implement preview_import.rb and import_dashboard.rb"
Task: "Implement approve_pending_report.rb and reject_pending_report.rb"
Task: "Create pending_report_serializer.rb"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1; the feature can be demonstrated behind its switch
5. Complete Phase 4: User Story 2 before anything is enabled on a real site. US1 alone already decides access live on every request, but stored results, marks and notifications are only tidied up by US2, and both stories are P1.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate → demo (MVP)
3. US2 → validate → the dashboard is safe to switch on for a beta site
4. US3 → validate → self-service subscriptions
5. US4 → validate → outside recipients by email
6. US5 → validate → share links and admin oversight
7. US6 → validate → intranet embeds
8. US7 → validate → export and import
9. Polish → full access matrix, enumeration and records proof, timing, lint

Each story ships behind `data_explorer_dashboards_enabled`, which stays off by default.

### Parallel Team Strategy

1. The team completes Setup and Foundational together (T007–T017 split between developers)
2. One pair takes US1 then US2 (server and browser halves of US1 split after T046)
3. After US2: developer A takes US3 then US4; developer B takes T082, US5 then US6; developer C takes T115 then US7
4. Shared files (`plugin.rb`, `routes.rb`, locale files) are edited in small, story-labelled commits to keep merges trivial

---

## Decisions made while generating these tasks

Nobody was available to ask, so these were decided here. Each changes only task order or grouping, not the design.

1. **Tests are included** (see "Tests" at the top), placed before implementation in each story.
2. **All eleven tables and models are foundational**, as plan.md delivery step 0 says, rather than each entity being created in the first story that uses it. This lets US2 implement access removal once, against every kind of grant, instead of being reopened by US3–US6.
3. **The FR-039 impact confirmation is implemented with the tile services and tile form in US1** (T009, T038, T039, T053), not in US5 as plan.md's delivery table suggests, because US3 already creates subscriptions that a tile edit or removal would end.
4. **The public page base (T082) is created in US3**, the first story with a page that needs no session, and the admin tab (T115) in US5; the dependency notes above say what to pull forward if stories are reordered.
5. **Two small files were added to plan.md's structure**: `dashboard_base_controller.rb` (T023) and `public/base_controller.rb` (T082), so that the feature-off, role, header and generic-page rules exist once. A shared partial `_tile.html.erb` (T110) serves the share and embed pages.
6. **Admin oversight of outside recipients is delivered with US5's admin tab** (T111, T115) although recipients arrive in US4; until then managers remove recipients from the dashboard.

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Still awaiting people, and not blocking any task: spec decisions D1–D9 (PM and Data Explorer maintainer) and the open items at the end of research.md, including a core reviewer for T004. If T004 is refused, stop and raise it: the fallback in plan.md "Risks" needs a spec change.
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
