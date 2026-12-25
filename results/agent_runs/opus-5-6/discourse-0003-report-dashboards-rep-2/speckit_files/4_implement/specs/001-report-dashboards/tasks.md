---

description: "Task list for Report Dashboards"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan and quickstart name the specs that must pass, and SC-007 to SC-009 can only be shown by tests. In each phase, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story, in the plan's delivery order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with the other `[P]` tasks next to it (different files, nothing unfinished needed)
- **[Story]**: the user story the task belongs to (US1 to US8)

## Path Conventions

| Short form | Full path from the repository root |
|---|---|
| `DE/` | `plugins/discourse-data-explorer/` |
| `DE/…/group-dashboard/` | `plugins/discourse-data-explorer/assets/javascripts/discourse/components/group-dashboard/` |

All other paths are written from the repository root. `R1` to `R20` are decisions in [research.md](./research.md); `FR-` and `SC-` numbers are in [spec.md](./spec.md).

## Rules for every task

- **Skills**: before starting, load the matching skill from `.skills/`: `discourse-migration`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui` or `discourse-site-settings`.
- **Access**: only `GroupDashboards::Access` decides who sees a report. Controllers, serializers, jobs and the mailer ask it.
- **Feature setting**: every controller, job and event handler checks `data_explorer_dashboards_enabled` when it runs.
- **Namespaces**: new Ruby classes go in `DiscourseDataExplorer::GroupDashboards`, models in `DiscourseDataExplorer`, jobs in `Jobs::DataExplorer`. Inside that jobs namespace, write `::DiscourseDataExplorer::DataExplorer` in full.
- **Field constraints** are defined in [data-model.md](./data-model.md) and only cited here.
- **Migrations** end with `bin/rake db:migrate` and `bin/rake db:dump_structure`, and commit `db/structure.sql`.

---

## Phase 1: Setup

**Purpose**: Settings and the two generic core changes

- [X] T001 Add the three settings from R18 to `DE/config/settings.yml`, with descriptions in `DE/config/locales/server.en.yml`
- [X] T002 [P] Write failing specs for the group-history action registry (registered actions are listed, filterable and still readable with the plugin disabled; duplicate names or ids are refused) in `spec/models/group_history_spec.rb` and `spec/lib/plugin/instance_spec.rb`
- [X] T003 Add `register_group_history_action(name, id)` in `lib/discourse_plugin_registry.rb` and `lib/plugin/instance.rb`, and make `GroupHistory.actions` in `app/models/group_history.rb` include registered actions without a stale memo (R13). Name no plugin feature in core
- [X] T004 [P] Redact any `token=` value from the request line and referrer in the access log with a `map` in `config/nginx.sample.conf` (R12)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, access decisions, relation loading and the refresher that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T005 [P] Spec the split of `add_extra_data` in `DE/spec/data_explorer_spec.rb`: existing output unchanged; column classification works without a `PG::Result`
- [X] T006 [P] Spec `Access` in `DE/spec/lib/discourse_data_explorer/group_dashboards/access_spec.rb`: every row of the R2 table; admin, moderator, owner, marked member, non-member, suspended, deactivated and staged users; group, borrowed, hidden, deleted and viewer-dependent reports; one query per relation however many tiles
- [X] T007 [P] Spec `RelationLoader` in `DE/spec/lib/discourse_data_explorer/group_dashboards/relation_loader_spec.rb`: member and anonymous guardians for each relation type in R5, `login_required` on, `hidden_relations` left out for outside viewers
- [X] T008 [P] Spec `TileParams` in `DE/spec/lib/discourse_data_explorer/group_dashboards/tile_params_spec.rb`: missing, wrong type, unknown name, list values, unknown name in `user_list` and `group_list`, internal parameters
- [X] T009 [P] Spec `StoredResult` and `TileRefresher` in `DE/spec/lib/discourse_data_explorer/group_dashboards/tile_refresher_spec.rb`: success, each error code, truncation, result over 5 MB, NaN, late result for an old revision, lock held, already fresh, borrowed tile whose owner lost access, `record_run!` never called

### Implementation

- [X] T010 Create the migration for the GroupDashboard, GroupReportManager, DashboardTile and TileResult tables in `DE/db/migrate/` with the columns, defaults, nullability and indexes in data-model.md; regenerate `db/structure.sql`
- [X] T011 [P] Create the dashboard model in `DE/app/models/discourse_data_explorer/group_dashboard.rb`, following data-model.md `GroupDashboard.group_id` and data-model.md `GroupDashboard.version`, with a row-locked "check version, change, increment" method that raises a stale error (R15)
- [X] T012 [P] Create the manager model in `DE/app/models/discourse_data_explorer/group_report_manager.rb`, following data-model.md `GroupReportManager.group_id`, data-model.md `GroupReportManager.group_user_id` and data-model.md `GroupReportManager.appointed_by_id`, with a scope for marks whose membership row still exists (R3)
- [X] T013 [P] Create the tile model in `DE/app/models/discourse_data_explorer/dashboard_tile.rb`, following data-model.md `DashboardTile.dashboard_id`, data-model.md `DashboardTile.query_id`, data-model.md `DashboardTile.pending_query_id`, data-model.md `DashboardTile.owner_id`, data-model.md `DashboardTile.params`, data-model.md `DashboardTile.visualization`, data-model.md `DashboardTile.title`, data-model.md `DashboardTile.size`, data-model.md `DashboardTile.position` and data-model.md `DashboardTile.config_revision`
- [X] T014 [P] Create the result model in `DE/app/models/discourse_data_explorer/tile_result.rb`, following data-model.md `TileResult.tile_id`, data-model.md `TileResult.config_revision`, data-model.md `TileResult.payload`, data-model.md `TileResult.row_count`, data-model.md `TileResult.truncated`, data-model.md `TileResult.refreshed_at`, data-model.md `TileResult.attempted_at`, data-model.md `TileResult.error_code` and data-model.md `TileResult.error_message`
- [X] T015 [P] Add fabricators for the four models in `DE/spec/fabricators/group_dashboard_fabricator.rb`
- [X] T016 Split `add_extra_data` into column classification and relation loading in `DE/lib/discourse_data_explorer/data_explorer.rb`, keeping its signature and output (R5)
- [X] T017 Implement `Access` in `DE/lib/discourse_data_explorer/group_dashboards/access.rb`: preload reports and group shares for a set of tiles; answer for members, outside viewers and recipients; compute tile state (the waiting and rejected states come in T133)
- [X] T018 [P] Implement `TileParams` in `DE/lib/discourse_data_explorer/group_dashboards/tile_params.rb`, checking values with `Parameter#cast_to_ruby` and naming the parameter in each error
- [X] T019 [P] Implement `StoredResult` in `DE/lib/discourse_data_explorer/group_dashboards/stored_result.rb` with the `PG::Result` methods listed in R4 and conversion to and from the stored payload
- [X] T020 Implement `RelationLoader` in `DE/lib/discourse_data_explorer/group_dashboards/relation_loader.rb`: one load for many results, always with a guardian, with the outside-viewer rules in R5 (needs T016, T019)
- [X] T021 Implement `TileRefresher` in `DE/lib/discourse_data_explorer/group_dashboards/tile_refresher.rb` as the only code that runs a tile's report: access check, per-tile `DistributedMutex`, skip if fresh, run through `DataExplorer.run_query` with limit + 1 and no current user, save only if the revision is unchanged (needs T017 to T019)
- [X] T022 Add Guardian methods for viewing and managing a group's dashboard and appointing its managers, all calling `Access`, in `DE/plugin.rb`; cover them in `DE/spec/guardian_spec.rb`
- [X] T023 Register every FR-065 action with ids from 1001 in `DE/plugin.rb`, name them in `DE/config/locales/client.en.yml`, and add `DE/lib/discourse_data_explorer/group_dashboards/activity_log.rb`, which writes entries with a neutral subject, titles only in `new_value`, and partly masked addresses (R13)
- [X] T024 Create `DE/app/controllers/discourse_data_explorer/group_dashboards/base_controller.rb` with the shared rules in contracts/forum-api.md: 404 when off or not a member, 403 without the role, 409 when stale, 422 naming the tile or parameter

**Checkpoint**: Reports can be refreshed into storage and access answered. Nothing is visible yet.

---

## Phase 3: User Story 1 - A manager builds a dashboard the team can glance at (Priority: P1) 🎯 MVP

**Goal**: Managers build and arrange tiles; members see stored results at once.

**Independent Test**: Quickstart scenario 1. Build three tiles as an owner, then open the dashboard as a member and see results and refresh times with no report run.

### Tests for User Story 1

- [X] T025 [P] [US1] Request spec for reading the dashboard and a tile's full rows in `DE/spec/requests/group_dashboards/dashboard_controller_spec.rb`: contract JSON, hidden tiles have only the three allowed keys, relations filtered per viewer, manager-only fields, 404 for outsiders, `DataExplorer.run_query` never called
- [X] T026 [P] [US1] Request spec for tile and layout changes in `DE/spec/requests/group_dashboards/tiles_controller_spec.rb`: roles, stale version, tile limit including a lowered limit, parameter errors, report the manager cannot open, layout that omits or repeats a tile, moving a hidden tile, refresh limit of one a minute for staff too
- [X] T027 [P] [US1] Request spec for managers in `DE/spec/requests/group_dashboards/managers_controller_spec.rb`: appoint, dismiss, non-member refused, leave and rejoin, automatic group, moderator refused
- [X] T028 [P] [US1] Job spec in `DE/spec/jobs/group_dashboards/tile_refreshes_spec.rb`: batch of 40, least recently attempted first, failing tile does not hold up others, ineligible tiles skipped, setting off
- [X] T029 [P] [US1] Query-count spec comparing 3 and 12 tiles in `DE/spec/requests/group_dashboards/dashboard_performance_spec.rb`
- [X] T030 [P] [US1] Spec for `Visualization` in `DE/spec/lib/discourse_data_explorer/group_dashboards/visualization_spec.rb`: number, chart series, each fallback and its reason
- [X] T031 [P] [US1] Component tests for the tile and tile editor in `DE/test/javascripts/integration/components/group-dashboard/tile-test.gjs` and `DE/test/javascripts/integration/components/group-dashboard/tile-editor-test.gjs`: all tile states, `html$` shown as text, `javascript:` not linked, parameter error shown
- [X] T032 [P] [US1] Acceptance test in `DE/test/javascripts/acceptance/group-dashboard-test.js`: default tab, list tab, setting off keeps today's page, stale edit asks to reload, keyboard move
- [X] T033 [P] [US1] System spec with page object in `DE/spec/system/group_dashboard_spec.rb` and `DE/spec/system/page_objects/pages/group_dashboard.rb`: owner builds and arranges tiles, member reads them

### Backend for User Story 1

- [X] T034 [P] [US1] Implement `Visualization` in `DE/lib/discourse_data_explorer/group_dashboards/visualization.rb`, giving `shown_as` and `fallback_reason`
- [X] T035 [P] [US1] Implement `Cleanup` in `DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb`, removing what belongs to a tile, report or group. It covers results now; later stories add their tables
- [X] T036 [P] [US1] Implement `AvailableReports` in `DE/lib/discourse_data_explorer/group_dashboards/available_reports.rb`, returning group reports and other reports the manager can open, with `param_info` and the reason a report cannot be used
- [X] T037 [US1] Implement the `CreateTile`, `UpdateTile`, `DestroyTile` and `UpdateLayout` services in `DE/app/services/discourse_data_explorer/group_dashboards/{create_tile,update_tile,destroy_tile,update_layout}.rb`, with specs in `DE/spec/services/group_dashboards/tiles_spec.rb`. Use the dashboard lock, log creation and removal, and enqueue the first refresh after commit (needs T035)
- [X] T038 [P] [US1] Implement the `AppointManager` and `DismissManager` services in `DE/app/services/discourse_data_explorer/group_dashboards/{appoint_manager,dismiss_manager}.rb`, with log entries
- [X] T039 [P] [US1] Create `RefreshTile` in `DE/app/jobs/regular/data_explorer/refresh_tile.rb` on the `low` queue, calling `TileRefresher` and publishing only the tile id and time to the group and admins (R7)
- [X] T040 [US1] Create `EnqueueTileRefreshes` in `DE/app/jobs/scheduled/data_explorer/enqueue_tile_refreshes.rb`: every 3 minutes, up to 40 tiles. A tile is eligible when its result is over 15 minutes old or missing **and** its last attempt is over 15 minutes old, so a failing report is not run every 3 minutes (needs T039)
- [X] T041 [P] [US1] Create the dashboard and tile serializers in `DE/app/serializers/discourse_data_explorer/group_dashboards/{dashboard_serializer,tile_serializer}.rb` from the JSON in contracts/forum-api.md. Drop hidden tiles before collecting relation ids
- [X] T042 [US1] Create the dashboard, tiles and managers controllers in `DE/app/controllers/discourse_data_explorer/group_dashboards/{dashboards,tiles,managers}_controller.rb`, and declare their routes and `reports/list` before `/g/:group_name/reports/:id` in `DE/config/routes.rb` (needs T036 to T041)
- [X] T043 [US1] Add `can_manage_report_dashboard` to the `group_show` serializer in `DE/plugin.rb`, for members and admins while the feature is on; cover it in `DE/spec/requests/group_spec.rb`

### Frontend for User Story 1

- [X] T044 [US1] Add the strings for tabs, tiles, editor, managers and errors under `explorer.group_dashboard` in `DE/config/locales/client.en.yml`
- [X] T045 [US1] Add the `dashboard` and `list` routes and the tabs in `DE/assets/javascripts/discourse/group-reports-route-map.js`, `DE/assets/javascripts/discourse/routes/group/reports/{index,dashboard,list}.js`, `DE/assets/javascripts/discourse/templates/group/reports.gjs` and `DE/assets/javascripts/discourse/templates/group/reports/{index,dashboard,list}.gjs`. Index redirects to the dashboard when the feature is on and shows today's list when it is off. No tabs on the single-report page
- [X] T046 [US1] Show the Reports link to managers of an empty dashboard in `DE/assets/javascripts/discourse/connectors/group-reports-nav-item/nav-item.gjs`
- [X] T047 [P] [US1] Create the tile in `DE/…/group-dashboard/tile.gjs` and its result view in `DE/…/group-dashboard/tile-result.gjs`: reuse `result-columns` and `DataExplorerChart` with a safe component map (R6); show refresh time, failure notice, placeholder, preparing, unavailable and attention states
- [X] T048 [P] [US1] Create the tile editor in `DE/…/group-dashboard/tile-editor.gjs` with FormKit and `ParamInputForm`: report picker with both groups and reasons for unusable reports, values, visualization, title, size
- [X] T049 [P] [US1] Create the managers panel in `DE/…/group-dashboard/managers.gjs`, for owners and admins
- [X] T050 [US1] Create the grid in `DE/…/group-dashboard/grid.gjs`: ui-kit drag modifiers, a **Move** menu with the same actions, empty state, reload prompt on 409, new version read from the `X-Dashboard-Version` header after a removal, MessageBus refetch (needs T047 to T049)
- [X] T051 [P] [US1] Style the grid, tile sizes and small screens in `DE/assets/stylesheets/group-dashboard.scss`, and register it in `DE/plugin.rb`

**Checkpoint**: The MVP works on its own behind the setting.

---

## Phase 4: User Story 2 - Taking access away works everywhere at once (Priority: P1)

**Goal**: Any loss of access takes effect from the next request, with no extra step by the admin.

**Independent Test**: Quickstart scenario 2, for the channels that exist: dashboard, full rows and background refresh. US3 to US6 each add their channel to the same matrix, and the story is complete after US6.

### Tests for User Story 2

- [X] T052 [P] [US2] Create the withdrawal matrix in `DE/spec/requests/group_dashboards/withdrawal_matrix_spec.rb` as shared examples: every withdrawal (unshare through each of the six paths in R2, delete the report, make it viewer-dependent, leave the group, lose the manager role, suspend, deactivate, delete the user, feature off, plugin off) × every channel, plus restoring access. Later stories add a channel with one block
- [X] T053 [P] [US2] Spec clean-up in `DE/spec/lib/discourse_data_explorer/group_dashboards/cleanup_spec.rb`: report deleted, group deleted, users merged with and without duplicates

### Implementation for User Story 2

- [X] T054 [US2] Fix every gap the matrix finds in `DE/lib/discourse_data_explorer/group_dashboards/access.rb`
- [X] T055 [P] [US2] Delete stored results of a deleted report from `DE/app/services/discourse_data_explorer/destroy_query.rb` and `DE/lib/discourse_data_explorer/query_destroyer.rb`, keeping the tiles
- [X] T056 [US2] Handle `:group_destroyed` and `:merging_users` in `DE/plugin.rb`, using `DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb` (moves tile owners and appointers; the membership row keeps its id)
- [X] T057 [US2] Create `StoppedAccess` in `DE/lib/discourse_data_explorer/group_dashboards/stopped_access.rb`, which lists outside access without a live responsible manager, and return it as `stopped_access` to managers in `DE/app/serializers/discourse_data_explorer/group_dashboards/dashboard_serializer.rb`. It is empty until US4 to US6 add their kinds
- [X] T058 [US2] Show stopped access to managers in `DE/…/group-dashboard/stopped-access-notice.gjs`, with strings in `DE/config/locales/client.en.yml` and a test in `DE/test/javascripts/integration/components/group-dashboard/stopped-access-notice-test.gjs`

**Checkpoint**: Withdrawal is proved for the dashboard, and the matrix is ready for new channels.

---

## Phase 5: User Story 3 - A member subscribes to a tile or dashboard (Priority: P2)

**Goal**: Members get scheduled PMs and manage them from a link that needs no sign-in.

**Independent Test**: Quickstart scenario 3.

### Tests for User Story 3

- [X] T059 [P] [US3] Spec `DeliverySchedule` in `DE/spec/lib/discourse_data_explorer/group_dashboards/delivery_schedule_spec.rb`: four frequencies, skipped and repeated local times, downtime, changed time on a day already delivered
- [X] T060 [P] [US3] Spec jobs in `DE/spec/jobs/group_dashboards/deliveries_spec.rb`: at most once with two overlapping runs and retries, one late delivery after downtime, stuck `pending` rows sent again, one refresh for many recipients, setting turned off after enqueuing
- [X] T061 [P] [US3] Spec `DeliveryBuilder`, `ResultTable` and `TileCsv` in `DE/spec/lib/discourse_data_explorer/group_dashboards/delivery_builder_spec.rb`: content order and limits in contracts/deliveries.md, hostile cell values (mentions, images, links, HTML), formula text, negative numbers unchanged, skip when empty, private topic title not shown
- [X] T062 [P] [US3] Request spec for subscriptions in `DE/spec/requests/group_dashboards/subscriptions_controller_spec.rb`: own subscriptions only, tile the member cannot see, `csv` not authorized, default timezone
- [X] T063 [P] [US3] Request spec for public pages in `DE/spec/requests/group_dashboards/public_pages_spec.rb`, starting with the manage page: headers, identical 404 for every cause, rate limit before lookup, `login_required` on, GET writes nothing, each operation, lost access, token absent from logs, Logster and `browser_pageview_events`
- [X] T064 [US3] Add the member-PM channel to `DE/spec/requests/group_dashboards/withdrawal_matrix_spec.rb`
- [X] T065 [P] [US3] System spec in `DE/spec/system/group_dashboard_subscription_spec.rb`: subscribe, then click the manage link in the PM and pause

### Data and sending

- [X] T066 [US3] Create the migration for the DashboardSubscription, SubscriptionRecipient and SubscriptionDelivery tables in `DE/db/migrate/` with the columns, partial unique indexes and defaults in data-model.md; regenerate `db/structure.sql`
- [X] T067 [P] [US3] Create the subscription model in `DE/app/models/discourse_data_explorer/dashboard_subscription.rb`, following data-model.md `DashboardSubscription.dashboard_id`, data-model.md `DashboardSubscription.tile_id`, data-model.md `DashboardSubscription.kind`, data-model.md `DashboardSubscription.created_by_id`, data-model.md `DashboardSubscription.responsible_user_id`, data-model.md `DashboardSubscription.frequency`, data-model.md `DashboardSubscription.day_of_week`, data-model.md `DashboardSubscription.local_time`, data-model.md `DashboardSubscription.timezone`, data-model.md `DashboardSubscription.format` and data-model.md `DashboardSubscription.skip_empty`
- [X] T068 [P] [US3] Create the recipient model in `DE/app/models/discourse_data_explorer/subscription_recipient.rb` with the state transitions in data-model.md and the token hidden from `inspect`, following data-model.md `SubscriptionRecipient.subscription_id`, data-model.md `SubscriptionRecipient.user_id`, data-model.md `SubscriptionRecipient.email`, data-model.md `SubscriptionRecipient.token`, data-model.md `SubscriptionRecipient.added_by_user_id`, data-model.md `SubscriptionRecipient.added_by_recipient_id`, data-model.md `SubscriptionRecipient.format`, data-model.md `SubscriptionRecipient.local_time`, data-model.md `SubscriptionRecipient.timezone`, data-model.md `SubscriptionRecipient.next_delivery_at`, data-model.md `SubscriptionRecipient.last_scheduled_on`, data-model.md `SubscriptionRecipient.linked_user_id`, data-model.md `SubscriptionRecipient.linked_group_user_id`, data-model.md `SubscriptionRecipient.paused_at`, data-model.md `SubscriptionRecipient.unsubscribed_at`, data-model.md `SubscriptionRecipient.removed_at` and data-model.md `SubscriptionRecipient.stopped_at`
- [X] T069 [P] [US3] Create the delivery model in `DE/app/models/discourse_data_explorer/subscription_delivery.rb` with the status transitions in data-model.md, following data-model.md `SubscriptionDelivery.recipient_id`, data-model.md `SubscriptionDelivery.scheduled_on`, data-model.md `SubscriptionDelivery.scheduled_at`, data-model.md `SubscriptionDelivery.status`, data-model.md `SubscriptionDelivery.skip_reason` and data-model.md `SubscriptionDelivery.post_id`
- [X] T070 [P] [US3] Add fabricators for the three models in `DE/spec/fabricators/dashboard_subscription_fabricator.rb`
- [X] T071 [P] [US3] Implement `SecretToken` in `DE/lib/discourse_data_explorer/group_dashboards/secret_token.rb`: generate, format check and digest (R10)
- [X] T072 [P] [US3] Implement `DeliverySchedule` in `DE/lib/discourse_data_explorer/group_dashboards/delivery_schedule.rb` (R8)
- [X] T073 [P] [US3] Implement `ResultTable` (escaped HTML table with row, cell and size limits) in `DE/lib/discourse_data_explorer/group_dashboards/result_table.rb`
- [X] T074 [P] [US3] Implement `TileCsv` (formula-safe text) in `DE/lib/discourse_data_explorer/group_dashboards/tile_csv.rb`
- [X] T075 [US3] Implement `DeliveryBuilder` in `DE/lib/discourse_data_explorer/group_dashboards/delivery_builder.rb`, checking access as it builds, with strings in `DE/config/locales/server.en.yml` (needs T073, T074)
- [X] T076 [US3] Create `EnqueueDeliveries` in `DE/app/jobs/scheduled/data_explorer/enqueue_deliveries.rb`: every minute, claim due recipients as in R8 and re-enqueue stuck `pending` rows (needs T072)
- [X] T077 [US3] Create `PrepareSubscriptionDeliveries` (refresh stale tiles once, then enqueue one job per recipient) and `SendDelivery` (PM with the post and `sent` saved together) in `DE/app/jobs/regular/data_explorer/{prepare_subscription_deliveries,send_delivery}.rb` (needs T075)

### Subscribing and managing

- [X] T078 [US3] Implement the `CreateSubscription`, `UpdateSubscription` and `DestroySubscription` services for personal subscriptions in `DE/app/services/discourse_data_explorer/group_dashboards/{create_subscription,update_subscription,destroy_subscription}.rb`, with log entries
- [X] T079 [US3] Create the subscriptions controller and serializer in `DE/app/controllers/discourse_data_explorer/group_dashboards/subscriptions_controller.rb` and `DE/app/serializers/discourse_data_explorer/group_dashboards/subscription_serializer.rb`, with routes in `DE/config/routes.rb`. Never return a manage link
- [X] T080 [US3] Create the public base controller in `DE/app/controllers/discourse_data_explorer/public_reports/base_controller.rb` applying all shared rules in contracts/public-pages.md: works signed out and with `login_required`, takes the token out of the request environment first (R12), rate limits before lookup (R19), headers, one 404, never cached
- [X] T081 [US3] Create the script-free layout and 404 page in `DE/app/views/layouts/discourse_data_explorer/public_report.html.erb` and `DE/app/views/discourse_data_explorer/public_reports/not_available.html.erb`, with styles in `DE/assets/stylesheets/public-report.scss`, registered in `DE/plugin.rb`. Link only the plugin and colour stylesheets (R11)
- [X] T082 [US3] Implement `ManageDelivery` (pause, resume, update, unsubscribe; recomputes the next slot) in `DE/app/services/discourse_data_explorer/group_dashboards/manage_delivery.rb`
- [X] T083 [US3] Create the manage page in `DE/app/controllers/discourse_data_explorer/public_reports/deliveries_controller.rb` and `DE/app/views/discourse_data_explorer/public_reports/deliveries/show.html.erb`, with `/pub/reports/delivery` routes in `DE/config/routes.rb` (needs T080 to T082)
- [X] T084 [US3] Add tile subscriptions, their recipients and deliveries to `DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb`, including merged users, and extend `DE/spec/lib/discourse_data_explorer/group_dashboards/cleanup_spec.rb`
- [X] T085 [US3] Add the recipient token and email to `sensitive_column_names` in `DE/lib/discourse_data_explorer/data_explorer.rb`
- [X] T086 [US3] Create the subscribe form and **My subscriptions** in `DE/…/group-dashboard/subscription-form.gjs` and `DE/…/group-dashboard/subscriptions.gjs`, opened from the dashboard and each tile, with strings in `DE/config/locales/client.en.yml` and a test in `DE/test/javascripts/integration/components/group-dashboard/subscription-form-test.gjs`

**Checkpoint**: Members can subscribe and manage deliveries. The public page base is ready for US5 and US6.

---

## Phase 6: User Story 4 - A manager sends a board pack to people without accounts (Priority: P2)

**Goal**: Team subscriptions with email-only recipients, colleagues, and take over.

**Independent Test**: Quickstart scenario 4.

**Depends on**: US3

### Tests for User Story 4

- [X] T087 [P] [US4] Service specs in `DE/spec/services/group_dashboards/recipients_spec.rb`: limit with two people adding at once, all-or-nothing, blocked addresses, each colleague rule with the same refusal, new token on re-adding, take over with a changed list
- [X] T088 [P] [US4] Spec `RecipientReconciler` in `DE/spec/lib/discourse_data_explorer/group_dashboards/recipient_reconciler_spec.rb`: each event in R9, raw SQL removal from an automatic group, secondary and normalized addresses, account created later, user destroyed
- [X] T089 [P] [US4] Mailer spec in `DE/spec/mailers/delivery_mailer_spec.rb`: one address per email, `List-Unsubscribe` present and `List-Unsubscribe-Post` absent, attachments over the limit named, email log entry
- [X] T090 [US4] Extend `DE/spec/jobs/group_dashboards/deliveries_spec.rb` with email: crash while `sending` becomes `unconfirmed` and is not resent, connection failure retried at most 3 times, `disable_emails`
- [X] T091 [US4] Extend `DE/spec/requests/group_dashboards/subscriptions_controller_spec.rb` and `DE/spec/requests/group_dashboards/public_pages_spec.rb` with team subscriptions, recipients, take over and **Add a colleague**
- [X] T092 [US4] Add the email-only channel to `DE/spec/requests/group_dashboards/withdrawal_matrix_spec.rb`

### Implementation for User Story 4

- [X] T093 [US4] Support team subscriptions in the three services from T078 in `DE/app/services/discourse_data_explorer/group_dashboards/`, setting the responsible manager
- [X] T094 [US4] Implement the `AddRecipients`, `RemoveRecipient` and `TakeOverRecipients` services in `DE/app/services/discourse_data_explorer/group_dashboards/{add_recipients,remove_recipient,take_over_recipients}.rb`, with log entries
- [X] T095 [US4] Implement `AddColleague` in `DE/app/services/discourse_data_explorer/group_dashboards/add_colleague.rb`: rules in data-model.md under SubscriptionRecipient, PM to the responsible manager, log entry by the system user naming the recipient entry (R13)
- [X] T096 [P] [US4] Implement `RecipientReconciler` in `DE/lib/discourse_data_explorer/group_dashboards/recipient_reconciler.rb` and its hourly job in `DE/app/jobs/scheduled/data_explorer/reconcile_recipients.rb` (R9)
- [X] T097 [US4] Connect the leaving events, the `User` `before_destroy` and the deactivation callback to the reconciler in `DE/plugin.rb` (needs T096)
- [X] T098 [P] [US4] Create the mailer in `DE/app/mailers/discourse_data_explorer/delivery_mailer.rb`, using `DeliveryBuilder` and the email type and headers in contracts/deliveries.md
- [X] T099 [US4] Send email in `DE/app/jobs/regular/data_explorer/send_delivery.rb`: reconcile check just before sending, commit `sending` first, retry only before a connection exists; mark old `sending` rows `unconfirmed` in `DE/app/jobs/scheduled/data_explorer/enqueue_deliveries.rb` (needs T096, T098)
- [X] T100 [US4] Add the recipient and take-over endpoints and recipient serializer in `DE/app/controllers/discourse_data_explorer/group_dashboards/recipients_controller.rb` and `DE/app/serializers/discourse_data_explorer/group_dashboards/recipient_serializer.rb`, with routes in `DE/config/routes.rb`
- [X] T101 [US4] Add **Add a colleague** to `DE/app/controllers/discourse_data_explorer/public_reports/deliveries_controller.rb` and `DE/app/views/discourse_data_explorer/public_reports/deliveries/show.html.erb`
- [X] T102 [US4] Add email-only recipients to `DE/lib/discourse_data_explorer/group_dashboards/stopped_access.rb`, and `email_only_recipient_count` to `DE/app/serializers/discourse_data_explorer/group_dashboards/dashboard_serializer.rb`
- [X] T103 [US4] Create the team subscription and recipient screens in `DE/…/group-dashboard/team-subscription-form.gjs` and `DE/…/group-dashboard/recipients.gjs`: who added whom, removal that offers to remove added colleagues, take over after review. Strings in `DE/config/locales/client.en.yml`, test in `DE/test/javascripts/integration/components/group-dashboard/recipients-test.gjs`
- [X] T104 [US4] Tell managers in `DE/…/group-dashboard/tile-editor.gjs` that email-only subscribers will receive a new tile (FR-033)

**Checkpoint**: Board packs work, and withdrawal is proved for email.

---

## Phase 7: User Story 5 - A manager shares one tile by link (Priority: P2)

**Goal**: A secret link shows one tile and its CSV without an account.

**Independent Test**: Quickstart scenario 5.

**Depends on**: US3 for the public page base (T071, T073, T074, T080, T081)

### Tests for User Story 5

- [X] T105 [P] [US5] Request spec in `DE/spec/requests/group_dashboards/sharing_controller_spec.rb`: address returned once, default and permanent expiry, borrowed tile refused, revoke by another manager, replacing a stopped link, switching the report without and with confirmation
- [X] T106 [P] [US5] Spec `ChartSvg` in `DE/spec/lib/discourse_data_explorer/group_dashboards/chart_svg_spec.rb`: bar, line, negative values, no rows, hostile labels escaped
- [X] T107 [US5] Add the share page and CSV to `DE/spec/requests/group_dashboards/public_pages_spec.rb`: views counted once per page and not for CSV, read-only mode, nothing about the group or creator, still works after rename, move and report edit
- [X] T108 [US5] Add the share-page and CSV channels to `DE/spec/requests/group_dashboards/withdrawal_matrix_spec.rb`

### Implementation for User Story 5

- [X] T109 [US5] Create the migration for the TileShareLink table in `DE/db/migrate/` from data-model.md; regenerate `db/structure.sql`
- [X] T110 [US5] Create the model and fabricator in `DE/app/models/discourse_data_explorer/tile_share_link.rb` and `DE/spec/fabricators/tile_share_link_fabricator.rb`, following data-model.md `TileShareLink.tile_id`, data-model.md `TileShareLink.token_digest`, data-model.md `TileShareLink.created_by_id`, data-model.md `TileShareLink.expires_at`, data-model.md `TileShareLink.revoked_at`, data-model.md `TileShareLink.revoked_by_id` and data-model.md `TileShareLink.views_count`
- [X] T111 [P] [US5] Implement `ChartSvg` in `DE/lib/discourse_data_explorer/group_dashboards/chart_svg.rb`, coloured by CSS classes with no inline script
- [X] T112 [US5] Implement the `CreateShareLink` and `RevokeShareLink` services in `DE/app/services/discourse_data_explorer/group_dashboards/{create_share_link,revoke_share_link}.rb`, with log entries
- [X] T113 [US5] Require `confirm_end_outside_access` when a tile with live links changes report in `DE/app/services/discourse_data_explorer/group_dashboards/update_tile.rb`, and end or delete links in `DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb`, including merged users
- [X] T114 [US5] Create the sharing controller and serializer in `DE/app/controllers/discourse_data_explorer/group_dashboards/sharing_controller.rb` and `DE/app/serializers/discourse_data_explorer/group_dashboards/sharing_serializer.rb`, with routes in `DE/config/routes.rb`; add links to `outside_access` in `tile_serializer.rb` in the same serializer folder and to `DE/lib/discourse_data_explorer/group_dashboards/stopped_access.rb`
- [X] T115 [US5] Create the share page and CSV in `DE/app/controllers/discourse_data_explorer/public_reports/tiles_controller.rb` and `DE/app/views/discourse_data_explorer/public_reports/tiles/show.html.erb`, with the result in a shared partial `DE/app/views/discourse_data_explorer/public_reports/_result.html.erb` and `/pub/reports/tile` routes in `DE/config/routes.rb` (needs T111)
- [X] T116 [US5] Create the Sharing panel in `DE/…/group-dashboard/sharing.gjs`: create with expiry, copy once, list, revoke, replace, and a warning that access ends if the creator stops being a manager. Strings in `DE/config/locales/client.en.yml`, test in `DE/test/javascripts/integration/components/group-dashboard/sharing-test.gjs`
- [X] T117 [US5] Warn in `DE/…/group-dashboard/tile-editor.gjs` when a change ends outside access, and say when outside viewers will see it (FR-044)
- [X] T118 [US5] Add admin-only `outside_access_groups`, computed from live links and email-only recipients, to `DE/app/serializers/discourse_data_explorer/query_details_serializer.rb`, and show the notice in `DE/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/edit.gjs`. Cover both in `DE/spec/requests/query_controller_spec.rb` (FR-046)

**Checkpoint**: One tile can be shared, and withdrawal is proved for links.

---

## Phase 8: User Story 6 - A manager embeds a tile on the intranet (Priority: P3)

**Goal**: A tile shows on listed hosts without sign-in, and nowhere else.

**Independent Test**: Quickstart scenario 6.

**Depends on**: US5 for the chart, result partial and Sharing panel

### Tests for User Story 6

- [X] T119 [US6] Add embeds to `DE/spec/requests/group_dashboards/public_pages_spec.rb`: `frame-ancestors` with hosts, without hosts and with each relaxing setting; no `X-Frame-Options`; guessed ids with a faked referrer; `Sec-Fetch-Dest` values; both schemes; **Open in Discourse** for a member, outsider and signed-out visitor
- [X] T120 [US6] Add embed turn on, off, reset and no-hosts cases to `DE/spec/requests/group_dashboards/sharing_controller_spec.rb`, and the embed channel to `DE/spec/requests/group_dashboards/withdrawal_matrix_spec.rb`

### Implementation for User Story 6

- [X] T121 [US6] Create the migration for the TileEmbed table in `DE/db/migrate/` from data-model.md, regenerate `db/structure.sql`, and add its token to `sensitive_column_names` in `DE/lib/discourse_data_explorer/data_explorer.rb`
- [X] T122 [US6] Create the model and fabricator in `DE/app/models/discourse_data_explorer/tile_embed.rb` and `DE/spec/fabricators/tile_embed_fabricator.rb`, with the token hidden from `inspect`, following data-model.md `TileEmbed.tile_id`, data-model.md `TileEmbed.token` and data-model.md `TileEmbed.enabled_by_id`
- [X] T123 [US6] Implement the `EnableEmbed`, `ResetEmbed` and `DisableEmbed` services in `DE/app/services/discourse_data_explorer/group_dashboards/{enable_embed,reset_embed,disable_embed}.rb`, with log entries; include embeds in the report-change confirmation in `update_tile.rb` in the same folder and in `DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb`
- [X] T124 [US6] Add the embed endpoints and snippet to `DE/app/controllers/discourse_data_explorer/group_dashboards/sharing_controller.rb`, `DE/app/serializers/discourse_data_explorer/group_dashboards/{sharing,tile}_serializer.rb` and `DE/config/routes.rb`; add embeds to `DE/lib/discourse_data_explorer/group_dashboards/stopped_access.rb` and to `outside_access_groups` in `DE/app/serializers/discourse_data_explorer/query_details_serializer.rb`
- [X] T125 [US6] Create the embed page in `DE/app/controllers/discourse_data_explorer/public_reports/embeds_controller.rb` and `DE/app/views/discourse_data_explorer/public_reports/embeds/show.html.erb`, with the `/pub/reports/embed` route in `DE/config/routes.rb` and scheme styles in `DE/assets/stylesheets/public-report.scss`. Read the session only for **Open in Discourse**
- [X] T126 [US6] Add **Allow embedding**, the snippet with copy, reset and the no-hosts note to `DE/…/group-dashboard/sharing.gjs`, with strings in `DE/config/locales/client.en.yml` and cases in `DE/test/javascripts/integration/components/group-dashboard/sharing-test.gjs`

**Checkpoint**: US2 is now proved for all channels (SC-007).

---

## Phase 9: User Story 7 - A manager moves a dashboard between sites (Priority: P3)

**Goal**: Export and import a dashboard, with one admin approval for new reports.

**Independent Test**: Quickstart scenario 7.

**Depends on**: US1. The confirmation also lists what US3, US5 and US6 created, where they exist.

### Tests for User Story 7

- [X] T127 [P] [US7] Spec `DashboardFile` in `DE/spec/lib/discourse_data_explorer/group_dashboards/dashboard_file_spec.rb`: export contents and omissions, and each import check in contracts/dashboard-file.md, including size, depth, version, duplicate keys and `;` in SQL
- [X] T128 [P] [US7] Service spec in `DE/spec/services/group_dashboards/import_spec.rb`: no SQL from the file is executed before approval (watch executed statements), all-or-nothing, matching order, manager gets the same answer whether or not a hidden match exists, file differs from preview, stale version, admin import, approve one and all, changed digest, reject, withdrawn
- [X] T129 [US7] Extend `DE/spec/lib/discourse_data_explorer/group_dashboards/access_spec.rb` with the waiting and rejected states
- [X] T130 [P] [US7] Request specs in `DE/spec/requests/group_dashboards/transfers_controller_spec.rb` and `DE/spec/requests/admin/pending_queries_controller_spec.rb`: roles, moderators get 404, SQL only for admins
- [X] T131 [P] [US7] System spec in `DE/spec/system/group_dashboard_import_spec.rb`: manager imports, admin approves, tile refreshes

### Implementation for User Story 7

- [X] T132 [US7] Create the migration for the DashboardImport and PendingQuery tables in `DE/db/migrate/` from data-model.md, regenerate `db/structure.sql`, and create the models and fabricators in `DE/app/models/discourse_data_explorer/{dashboard_import,pending_query}.rb` and `DE/spec/fabricators/dashboard_import_fabricator.rb`, following data-model.md `DashboardImport.dashboard_id`, data-model.md `DashboardImport.imported_by_id`, data-model.md `DashboardImport.filename`, data-model.md `PendingQuery.import_id`, data-model.md `PendingQuery.name`, data-model.md `PendingQuery.description`, data-model.md `PendingQuery.sql`, data-model.md `PendingQuery.content_digest`, data-model.md `PendingQuery.status`, data-model.md `PendingQuery.decided_by_id`, data-model.md `PendingQuery.decided_at` and data-model.md `PendingQuery.query_id`
- [X] T133 [US7] Compute the waiting and rejected tile states in `DE/lib/discourse_data_explorer/group_dashboards/access.rb`, and implement `DashboardFile` (build, parse and validate; parameters read from SQL with `Parameter.create_from_sql`) in `DE/lib/discourse_data_explorer/group_dashboards/dashboard_file.rb`
- [X] T134 [US7] Implement the `ExportDashboard` service, with what is left out and a log entry, in `DE/app/services/discourse_data_explorer/group_dashboards/export_dashboard.rb`
- [X] T135 [US7] Implement the `PreviewImport` and `ImportDashboard` services in `DE/app/services/discourse_data_explorer/group_dashboards/{preview_import,import_dashboard}.rb`, sharing one report matcher in `DE/lib/discourse_data_explorer/group_dashboards/report_matcher.rb`. Replace tiles in one transaction under the dashboard lock, log it, and PM the admins once (R14)
- [X] T136 [US7] Implement the `ApprovePendingQueries` and `RejectPendingQueries` services, for one report or a whole import, in `DE/app/services/discourse_data_explorer/group_dashboards/{approve_pending_queries,reject_pending_queries}.rb`: create through `CreateQuery` and `AddQueryGroups`, start refreshes after commit, staff log, PM to the importer
- [X] T137 [US7] Mark a waiting report `withdrawn` when its last tile goes, and delete imports with their group, in `DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb`, including merged users
- [X] T138 [US7] Create the transfers and admin controllers in `DE/app/controllers/discourse_data_explorer/group_dashboards/transfers_controller.rb` and `DE/app/controllers/discourse_data_explorer/admin/pending_queries_controller.rb`, the serializer in `DE/app/serializers/discourse_data_explorer/group_dashboards/pending_query_serializer.rb`, and routes in `DE/config/routes.rb`
- [X] T139 [US7] Add the export, import and review strings to `DE/config/locales/client.en.yml`, and the PM and staff-log strings to `DE/config/locales/server.en.yml`
- [X] T140 [P] [US7] Create the export dialog (SQL notice, tiles left out) and import dialog (preview, confirmation, SQL for admins) in `DE/…/group-dashboard/export.gjs` and `DE/…/group-dashboard/import.gjs`, with a test in `DE/test/javascripts/integration/components/group-dashboard/import-test.gjs`
- [X] T141 [US7] Show waiting and rejected tiles in `DE/…/group-dashboard/tile.gjs`, and open both dialogs from `DE/…/group-dashboard/grid.gjs`
- [X] T142 [P] [US7] Create the **Pending reports** admin tab in `DE/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer-pending-reports.gjs` and `DE/assets/javascripts/discourse/routes/admin-plugins/show/explorer-pending-reports.js`, with the route in `DE/assets/javascripts/discourse/explorer-route-map.js` and the tab in `DE/assets/javascripts/discourse/initializers/data-explorer-admin-plugin-configuration-nav.js`

**Checkpoint**: Dashboards move between sites, and unapproved SQL cannot run (SC-009).

---

## Phase 10: User Story 8 - A lead of several teams uses one dashboard (Priority: P3)

**Goal**: Borrowed reports are explained in the interface and can be taken over. The access rules have applied since Phase 2.

**Independent Test**: Quickstart scenario 8.

**Depends on**: US1; the Sharing panel message needs US5

### Tests for User Story 8

- [X] T143 [P] [US8] Request spec in `DE/spec/requests/group_dashboards/borrowed_tiles_spec.rb`: the lead, a member of both groups and a member of one group; take over by a manager who can and cannot open the report; report later shared with the group
- [X] T144 [P] [US8] System spec in `DE/spec/system/group_dashboard_borrowed_spec.rb`: picker groups, message on saving, placeholder for a teammate

### Implementation for User Story 8

- [X] T145 [US8] Set the owner when a borrowed tile is saved, and refresh it at once, in `DE/app/services/discourse_data_explorer/group_dashboards/update_tile.rb`
- [X] T146 [US8] Explain who will see a borrowed tile, and that an admin can share the report, in `DE/…/group-dashboard/tile-editor.gjs`, with strings in `DE/config/locales/client.en.yml`
- [X] T147 [US8] Show managers when a borrowed tile stopped refreshing and offer **Take over** in `DE/…/group-dashboard/tile.gjs`; show why sharing is unavailable in `DE/…/group-dashboard/sharing.gjs`

**Checkpoint**: All stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T148 Create the DashboardVisit migration in `DE/db/migrate/` and model in `DE/app/models/discourse_data_explorer/dashboard_visit.rb`, following data-model.md `DashboardVisit.dashboard_id`, data-model.md `DashboardVisit.user_id` and data-model.md `DashboardVisit.visited_on`; regenerate `db/structure.sql`; record a visit in `DE/app/controllers/discourse_data_explorer/group_dashboards/dashboards_controller.rb`, except in read-only mode
- [X] T149 Append "Weekly active dashboard viewers by group" as the **last** definition in `DE/lib/discourse_data_explorer/queries.rb`, and check in `DE/spec/lib/queries_spec.rb` that existing ids are unchanged (R20)
- [X] T150 [P] Create the daily clean-up job in `DE/app/jobs/scheduled/data_explorer/clean_up_group_dashboards.rb`, with a spec in `DE/spec/jobs/group_dashboards/clean_up_spec.rb`, for the orphans and retention periods in data-model.md; include visits in `DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb`
- [X] T151 [P] Document in `DE/README.md`: redacting `token=` in other proxies, manage links in PM webhooks, per-IP limits for large intranets, HTTPS for embeds
- [X] T152 [P] Check keyboard use, focus and screen-reader names for the grid, dialogs and public pages, and fix problems in `DE/…/group-dashboard/` and `DE/app/views/discourse_data_explorer/public_reports/`
- [X] T153 Test multisite and subfolder installs for every generated address (share, embed, manage, snippet) in `DE/spec/requests/group_dashboards/public_pages_spec.rb`
- [X] T154 Measure SC-001 as in the Performance section of `specs/001-report-dashboards/quickstart.md`; if it misses 250 ms, fix it in `DE/lib/discourse_data_explorer/group_dashboards/`
- [X] T155 Run the automated checks in `specs/001-report-dashboards/quickstart.md`, including `bin/rake db:check_structure_dump` and `bin/lint --fix --recent`, and fix failures
- [X] T156 Walk through scenarios 1 to 9 in `specs/001-report-dashboards/quickstart.md`, including the search for used tokens in logs, and fix differences

---

## Dependencies & Execution Order

```text
Phase 1 Setup → Phase 2 Foundational → US1 ─┬→ US2 (the matrix grows with US3 to US6)
                                            ├→ US3 ─┬→ US4
                                            │       └→ US5 ─→ US6
                                            ├→ US7
                                            └→ US8 (one message needs US5)
                                      all wanted stories → Phase 11 Polish
```

- **US1** needs only Phase 2. Every other story needs its tiles.
- **US2** comes straight after US1, so each later channel is tested against the matrix as it is built.
- **US4** extends US3's subscriptions. **US5** uses US3's public page base, table and CSV. **US6** uses US5's page and panel.
- **US7** can start after US1. If it is built before US3, US5 or US6, the later story adds its items to the import confirmation in `preview_import.rb`.
- Within a story: tests, migration, models, library code, services, controllers, interface.

### Files shared between stories

When stories are built in parallel, change these in turn: `DE/plugin.rb`, `DE/config/routes.rb`, both `en.yml` files, `db/structure.sql`, `cleanup.rb`, `stopped_access.rb`, `tile-editor.gjs`, `withdrawal_matrix_spec.rb` and `public_pages_spec.rb`.

---

## Parallel Examples

| Story | Can run together |
|---|---|
| Foundational | T005 to T009; then T011 to T015; then T018 and T019 |
| US1 | T025 to T033; then T034 to T036; T038, T039 and T041; T047 to T049 and T051 |
| US2 | T052 and T053 |
| US3 | T059 to T063 and T065; then T067 to T074 |
| US4 | T087 to T089; T096 and T098 |
| US5 | T105 and T106; T111 alongside T109 and T110 |
| US6 | none: the tasks share files |
| US7 | T127, T128, T130 and T131; T140 and T142 |
| US8 | T143 and T144 |

```bash
# User Story 1, after its tests are written:
Task: "Implement Visualization in DE/lib/discourse_data_explorer/group_dashboards/visualization.rb"
Task: "Implement Cleanup in DE/lib/discourse_data_explorer/group_dashboards/cleanup.rb"
Task: "Implement AvailableReports in DE/lib/discourse_data_explorer/group_dashboards/available_reports.rb"
```

---

## Implementation Strategy

### MVP first

1. Complete Phases 1 to 3, then check quickstart scenario 1.
2. Complete Phase 4 before any site turns the feature on. US2 is also P1, and admins rely on it.

### Incremental delivery

Each step stays behind the setting and can be shown alone:

1. US1 and US2: team dashboards
2. US3, then US4: scheduled deliveries and board packs
3. US5, then US6: links and embeds
4. US7 and US8, in either order
5. Polish, then beta

### With several developers

After US1 and US2, one developer can take US3 then US4, and another US7 then US8. US5 and US6 can start once T071, T073, T074, T080 and T081 are done.

---

## Decisions made while writing the tasks

Nobody was available to ask, so these were decided here:

1. **Tests are included**, because the plan and quickstart require specific specs.
2. **Failing tiles wait 15 minutes before the next scheduled attempt** (T040). The design orders tiles by last attempt but does not say how soon a failed one is due again. Without this, a report that times out could run every 3 minutes on a small site.
3. **With the feature off, `/g/:group/reports` keeps showing today's list** at the same address (T045).
4. **Small helper classes were added** to the plan's list: `TileParams`, `AvailableReports`, `ActivityLog`, `Cleanup`, `StoppedAccess` and `ReportMatcher`. Each holds a rule that several services need.

The questions under [Needs confirmation](./research.md#needs-confirmation) in research.md do not block these tasks, but must be settled before beta. The file format (T133) and the two core changes (T003, T004) are the most likely to need changes.
