---

description: "Task list for Report Dashboards"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1 to R24), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan requires tests at each level, and no surface may be added without its access tests (SC-003, SC-004).

**Organization**: Tasks are grouped by user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task
- **[Story]**: The user story the task belongs to

## Conventions

- `DE/` means `plugins/discourse-data-explorer/`, as in research.md. Other paths are relative to the repository root.
- Ruby classes for this feature are namespaced `DiscourseDataExplorer::ReportDashboards`. Jobs stay in `Jobs`, under the names in [contracts/deliveries.md](./contracts/deliveries.md#jobs).
- Field rules live in data-model.md. Tasks cite them as `table.column` and do not repeat them.
- Follow the repository skills in `.skills/`: `discourse-migration`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui`, `discourse-site-settings`.
- Each story has one task for its strings. Other tasks use those keys, so parallel work does not collide in the locale files.
- Existing Data Explorer specs must pass **unmodified** (FR-055). Add examples to those files, but do not change existing ones.

---

## Phase 1: Setup

**Purpose**: Known starting point and feature settings

- [ ] T001 Run the existing suites as a baseline and note any failures that predate this work: `LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec`, `bin/rspec spec/lib/email/sender_spec.rb`, `bin/qunit plugins/discourse-data-explorer/test/javascripts`
- [ ] T002 Add the five settings from research R24 to `DE/config/settings.yml`, with descriptions in `DE/config/locales/server.en.yml`. The feature setting is off by default and the two operational limits are hidden (FR-001)

---

## Phase 2: Foundational

**Purpose**: Tables, access policy, stored results and refreshing, which every story uses

**⚠️ CRITICAL**: T003 to T021 block all stories. T022 to T025 block only US3 to US6.

### Tables and models

- [ ] T003 Generate a migration in `DE/db/migrate/` for the dashboard tables, with the indexes, defaults and check constraint in data-model.md. Fields as defined in data-model.md:
  - `data_explorer_dashboards.group_id`, `data_explorer_dashboards.layout_version`
  - `data_explorer_report_managers.group_user_id`, `data_explorer_report_managers.group_id`, `data_explorer_report_managers.user_id`, `data_explorer_report_managers.created_by_id`
  - `data_explorer_dashboard_tiles.dashboard_id`, `data_explorer_dashboard_tiles.query_id`, `data_explorer_dashboard_tiles.import_request_id`, `data_explorer_dashboard_tiles.title`, `data_explorer_dashboard_tiles.params`, `data_explorer_dashboard_tiles.visualization`, `data_explorer_dashboard_tiles.size`, `data_explorer_dashboard_tiles.position`, `data_explorer_dashboard_tiles.embed_enabled`, `data_explorer_dashboard_tiles.embed_key`, `data_explorer_dashboard_tiles.created_by_id`, `data_explorer_dashboard_tiles.updated_by_id`, `data_explorer_dashboard_tiles.lock_version`
  - `data_explorer_tile_results.tile_id`, `data_explorer_tile_results.source_digest`, `data_explorer_tile_results.columns`, `data_explorer_tile_results.preview_rows`, `data_explorer_tile_results.rows`, `data_explorer_tile_results.row_count`, `data_explorer_tile_results.refreshed_at`, `data_explorer_tile_results.last_attempted_at`, `data_explorer_tile_results.claimed_at`, `data_explorer_tile_results.consecutive_failures`, `data_explorer_tile_results.error_code`, `data_explorer_tile_results.error_message`
  - `data_explorer_dashboard_visits.group_id`, `data_explorer_dashboard_visits.user_id`, `data_explorer_dashboard_visits.visited_on`, `data_explorer_dashboard_visits.tile_views`
- [ ] T004 Generate a migration in `DE/db/migrate/` for the subscription tables, with the partial and unique indexes and check constraint in data-model.md. Fields as defined in data-model.md:
  - `data_explorer_subscriptions.dashboard_id`, `data_explorer_subscriptions.tile_id`, `data_explorer_subscriptions.kind`, `data_explorer_subscriptions.user_id`, `data_explorer_subscriptions.frequency`, `data_explorer_subscriptions.weekday`, `data_explorer_subscriptions.delivery_minute`, `data_explorer_subscriptions.timezone`, `data_explorer_subscriptions.format`, `data_explorer_subscriptions.skip_when_empty`, `data_explorer_subscriptions.lock_version`
  - `data_explorer_subscription_recipients.subscription_id`, `data_explorer_subscription_recipients.user_id`, `data_explorer_subscription_recipients.email`, `data_explorer_subscription_recipients.status`, `data_explorer_subscription_recipients.format`, `data_explorer_subscription_recipients.delivery_minute`, `data_explorer_subscription_recipients.timezone`, `data_explorer_subscription_recipients.manage_token`, `data_explorer_subscription_recipients.added_by_user_id`, `data_explorer_subscription_recipients.added_by_recipient_id`, `data_explorer_subscription_recipients.invitation_sent_at`, `data_explorer_subscription_recipients.invitation_expires_at`, `data_explorer_subscription_recipients.next_delivery_at`
  - `data_explorer_deliveries.recipient_id`, `data_explorer_deliveries.occurrence_on`, `data_explorer_deliveries.scheduled_for`, `data_explorer_deliveries.status`, `data_explorer_deliveries.reason`, `data_explorer_deliveries.attempts`, `data_explorer_deliveries.post_id`, `data_explorer_deliveries.email_log_id`
- [ ] T005 Generate a migration in `DE/db/migrate/` for share links, import requests and the new report column, with the partial unique index in data-model.md. Fields as defined in data-model.md:
  - `data_explorer_share_links.tile_id`, `data_explorer_share_links.token_digest`, `data_explorer_share_links.created_by_id`, `data_explorer_share_links.expires_at`, `data_explorer_share_links.revoked_at`, `data_explorer_share_links.revoked_by_id`, `data_explorer_share_links.view_count`
  - `data_explorer_import_requests.dashboard_id`, `data_explorer_import_requests.requested_by_id`, `data_explorer_import_requests.name`, `data_explorer_import_requests.description`, `data_explorer_import_requests.sql`, `data_explorer_import_requests.declared_params`, `data_explorer_import_requests.sql_fingerprint`, `data_explorer_import_requests.status`, `data_explorer_import_requests.decided_by_id`, `data_explorer_import_requests.decided_at`, `data_explorer_import_requests.query_id`
  - `data_explorer_queries.exportable_by_managers`
- [ ] T006 Migrate development and test databases, then regenerate `db/structure.sql` with `bin/rake db:dump_structure` and verify it with `bin/rake db:check_structure_dump` (after T003 to T005)
- [ ] T007 Create models `dashboard.rb`, `tile.rb`, `tile_result.rb` and `report_manager.rb` in `DE/app/models/discourse_data_explorer/report_dashboards/`: associations, enums, title validation, contiguous positions, result digest, and deletion of a tile's result with the tile. Enforce data-model.md rules for `data_explorer_dashboard_tiles.title`, `data_explorer_dashboard_tiles.visualization`, `data_explorer_dashboard_tiles.size`, `data_explorer_dashboard_tiles.query_id` and `data_explorer_tile_results.error_code`
- [ ] T008 Create `DE/spec/fabricators/report_dashboard_fabricator.rb` for the T007 models, and model specs in `DE/spec/models/discourse_data_explorer/report_dashboards/tile_spec.rb` (after T007)

### Access and logging

- [ ] T009 Write `DE/spec/lib/discourse_data_explorer/report_dashboards/access_spec.rb` for the [access rules](./data-model.md#access-rules) that need only T007 models: feature off, hidden and unshared reports, members, owners, admins, moderators, suspended users, and leaving then rejoining a group
- [ ] T010 Implement those rules in `DE/lib/discourse_data_explorer/report_dashboards/access.rb`, always reading current rows (FR-005). `link_works?`, `embed_works?` and `deliverable?` are added by T081, T091 and T055
- [ ] T011 Add guardian methods that delegate to `Access`, and `can_manage_report_dashboard` on `group_show`, in `DE/plugin.rb`; augment core's `GroupFields` with the new field in `DE/assets/javascripts/discourse/model-types.ts`; add examples to `DE/spec/guardian_spec.rb` (after T010)
- [ ] T012 Implement `DE/lib/discourse_data_explorer/report_dashboards/activity_logger.rb` per research R22, register the [log actions](./contracts/deliveries.md#group-log-actions) from id 1001 in `DE/plugin.rb`, add their labels to `DE/config/locales/client.en.yml`, and cover it in `DE/spec/lib/discourse_data_explorer/report_dashboards/activity_logger_spec.rb`, including that an owner who is not an admin sees neither titles nor addresses

### Stored results and refreshing

- [ ] T013 Extract column classification and relation loading from `add_extra_data` in `DE/lib/discourse_data_explorer/data_explorer.rb` into a loader that can batch ids across tiles; `add_extra_data` delegates to it with unchanged output (R5). Existing specs in `DE/spec/data_explorer_spec.rb` must pass unmodified
- [ ] T014 [P] Implement `DE/lib/discourse_data_explorer/report_dashboards/stored_result.rb`, the `PG::Result` look-alike of research R5, with `DE/spec/lib/discourse_data_explorer/report_dashboards/stored_result_spec.rb`
- [ ] T015 Implement `DE/lib/discourse_data_explorer/report_dashboards/relation_resolver.rb` with the audiences and stricter filters of research R6, and sanitize `html$` cells for the app (R7). Cover private topics, posts, categories, groups and tag groups, `login_required`, `private_email` and `hide_user_profiles_from_public` in `DE/spec/lib/discourse_data_explorer/report_dashboards/relation_resolver_spec.rb` (after T013, T014)
- [ ] T016 [P] Implement `DE/lib/discourse_data_explorer/report_dashboards/tile_parameters.rb` per the [validation rules](./data-model.md#validation), returning an error per parameter and rejecting current-user parameters (FR-012, FR-013), with `DE/spec/lib/discourse_data_explorer/report_dashboards/tile_parameters_spec.rb`
- [ ] T017 [P] Add opt-in formula protection to `to_csv` in `DE/lib/discourse_data_explorer/result_format_converter.rb` (R8), with new examples in `DE/spec/result_format_converter_spec.rb`; default output is unchanged
- [ ] T018 Implement `DE/lib/discourse_data_explorer/report_dashboards/tile_refresher.rb`: run as nobody (`current_user: nil`), validate parameters first, apply the 2 MB ceiling, keep the last good rows on failure, drop stale writes, hold a per-tile mutex, and do not call `record_run!` (R5, R9, R10). After a success, publish the [live update](./contracts/group-api.md#dashboard-and-tiles) with no results in it. Test in `DE/spec/lib/discourse_data_explorer/report_dashboards/tile_refresher_spec.rb` (after T014, T016)
- [ ] T019 Implement `DE/app/jobs/scheduled/enqueue_report_tile_refreshes.rb` and `DE/app/jobs/regular/refresh_report_tile.rb` per research R9 (cap, spacing, back-off, oldest first, stop when the feature is off), with specs in `DE/spec/jobs/scheduled/enqueue_report_tile_refreshes_spec.rb` and `DE/spec/jobs/regular/refresh_report_tile_spec.rb` (after T018)
- [ ] T020 Enqueue a refresh for every tile of a report from `QueryRunner.invalidate` in `DE/lib/discourse_data_explorer/query_runner.rb`, so all paths that change SQL are covered, with examples in `DE/spec/lib/query_runner_spec.rb` (after T019)

### Controllers and outside-surface groundwork

- [ ] T021 Create `DE/app/controllers/discourse_data_explorer/report_dashboards/base_controller.rb` with the feature check, group lookup and error responses in [Common behaviour](./contracts/group-api.md#common-behaviour). `404` bodies match a group report's. HTML page loads must still boot the app
- [ ] T022 [P] Implement `DE/lib/discourse_data_explorer/report_dashboards/secret_token.rb` (generate, normalize case, digest; R14), with `DE/spec/lib/discourse_data_explorer/report_dashboards/secret_token_spec.rb`; add the new secret and email columns to `sensitive_column_names` in `DE/lib/discourse_data_explorer/data_explorer.rb` after T013
- [ ] T023 [P] Implement `DE/lib/discourse_data_explorer/report_dashboards/html_table.rb` per research R7, with `DE/spec/lib/discourse_data_explorer/report_dashboards/html_table_spec.rb` covering script tags, Markdown, mentions, blank lines, `javascript:` links and long cells, including the output once cooked in a post
- [ ] T024 [P] Implement `DE/lib/discourse_data_explorer/report_dashboards/svg_chart.rb` for bar and line charts with an equivalent visually hidden table (R15), with `DE/spec/lib/discourse_data_explorer/report_dashboards/svg_chart_spec.rb`. Use classes or presentation attributes, not `style` attributes, which the content policy blocks
- [ ] T025 Create `DE/app/controllers/discourse_data_explorer/report_dashboards/public_controller.rb`, `DE/app/views/layouts/report_dashboard_public.html.erb`, the shared unavailable view in `DE/app/views/discourse_data_explorer/report_dashboards/`, and `DE/assets/stylesheets/report-dashboard-public.scss` (registered in `DE/plugin.rb`, all rules scoped to the layout's root class). Set the [headers](./contracts/public-pages.md#every-response) on every response, including `404` and `429`; stop core's `conditionally_allow_site_embedding` from altering them; and use one code path for unavailable links (R15, FR-042, FR-043)

**Checkpoint**: Tiles made in the console refresh in the background, and `Access` answers every dashboard question

---

## Phase 3: User Story 1 - A team glances at its dashboard (Priority: P1) 🎯 MVP

**Goal**: Managers build a dashboard from the group's reports, and members see current results without running anything.

**Independent Test**: Share three reports with a group, build a table, a number and a chart tile as a group owner, then open the dashboard as an ordinary member.

### Tests for User Story 1

- [ ] T026 [P] [US1] Write `DE/spec/requests/report_dashboards/dashboards_controller_spec.rb`: response shape and per-role fields, `404` for outsiders, `403` for members on manager actions, layout `409`, no report run on `GET`, and a query count that does not grow with the number of tiles
- [ ] T027 [P] [US1] Write `DE/spec/requests/report_dashboards/tiles_controller_spec.rb`: create, update, delete, refresh, preview and CSV from [group-api.md](./contracts/group-api.md#dashboard-and-tiles), including parameter errors, the tile limit, refused `query_id` changes, `share_with_group` by a non-admin, stale `lock_version`, and the shared refresh limit
- [ ] T028 [P] [US1] Write `DE/spec/system/report_dashboard_spec.rb` with page object `DE/spec/system/page_objects/pages/report_dashboard.rb`: default tab and **List**, adding a chart tile, keyboard arranging, and a member's view without controls

### Implementation for User Story 1

- [ ] T029 [US1] Create `DE/app/services/discourse_data_explorer/report_dashboards/create_tile.rb` with a spec in `DE/spec/services/report_dashboards/create_tile_spec.rb`: create the dashboard on first use, check the limit under a lock, refuse reports the manager cannot open (FR-009), let only admins share through `AddQueryGroups` (FR-010), log it, and enqueue a first refresh. Validate `data_explorer_dashboard_tiles.title`, `data_explorer_dashboard_tiles.params`, `data_explorer_dashboard_tiles.visualization` and `data_explorer_dashboard_tiles.size` per data-model.md
- [ ] T030 [P] [US1] Create `update_tile.rb` and `remove_tile.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/` with specs in `DE/spec/services/report_dashboards/`. Updating uses `data_explorer_dashboard_tiles.lock_version` (data-model.md) and refreshes only when parameters change; removing closes up positions, raises the layout version and logs
- [ ] T031 [P] [US1] Create `DE/app/services/discourse_data_explorer/report_dashboards/update_layout.rb` with a spec in `DE/spec/services/report_dashboards/update_layout_spec.rb`, comparing `data_explorer_dashboards.layout_version` (data-model.md) under a lock and requiring every tile exactly once
- [ ] T032 [P] [US1] Create `preview_tile.rb` (one run, nothing saved, `suitability`, 10 per minute per user) and `refresh_tile.rb` (one per minute per tile across managers) in `DE/app/services/discourse_data_explorer/report_dashboards/`, with specs in `DE/spec/services/report_dashboards/`
- [ ] T033 [US1] Create `dashboard_serializer.rb` and `tile_serializer.rb` in `DE/app/serializers/discourse_data_explorer/report_dashboards/`: [tile states](./data-model.md#tile-derived-not-stored), placeholders without title or report, manager-only and admin-only fields, 100 preview rows for tables and all rows for charts, and relations loaded in one batch for the viewer
- [ ] T034 [US1] Create `DE/app/models/discourse_data_explorer/report_dashboards/visit.rb`, recording a visit once per person and day with an upsert (data-model.md: `data_explorer_dashboard_visits.visited_on`, `data_explorer_dashboard_visits.tile_views`), and add the `report_dashboard_viewers` report in `DE/plugin.rb` with its strings in `DE/config/locales/server.en.yml` (R23, SC-011), with `DE/spec/models/discourse_data_explorer/report_dashboards/visit_spec.rb`
- [ ] T035 [US1] Create `DE/app/controllers/discourse_data_explorer/report_dashboards/dashboards_controller.rb` (show, layout, report options) and `tiles_controller.rb` (including `result.csv` with formula protection). Add their routes to `DE/config/routes.rb` before `/g/:group_name/reports/:id`, plus `/g/:group_name/reports/list` to the existing index action so that a full page load of **List** works (after T029 to T034)
- [ ] T036 [US1] Add this story's strings to `DE/config/locales/client.en.yml` and `DE/config/locales/server.en.yml`: tabs, tile states, editor, arrange, parameter errors, and the notice that some members will not see a tile (FR-010)
- [ ] T037 [US1] Add `dashboard` and `list` routes in `DE/assets/javascripts/discourse/group-reports-route-map.js`, with matching files under `DE/assets/javascripts/discourse/{routes,controllers,templates}/group/reports/`. Move the table in `index.gjs` into a component both list pages use. With the feature on, index redirects to the dashboard and `templates/group/reports.gjs` shows the tabs; with it off, nothing changes
- [ ] T038 [US1] Create `DE/assets/javascripts/discourse/lib/report-dashboard.js`: API calls, tile state, `409` handling, and the MessageBus subscription that reloads single tiles (after T035)
- [ ] T039 [P] [US1] Create `grid.gjs`, `tile.gjs`, `number.gjs` and `placeholder.gjs` in `DE/assets/javascripts/discourse/components/report-dashboard/`, reusing the plugin's `query-result.gjs` and `data-explorer-chart.gjs`, with refresh time, "couldn't refresh" and CSV download; test in `DE/test/javascripts/integration/components/report-dashboard-tile-test.gjs`
- [ ] T040 [P] [US1] Create `DE/assets/javascripts/discourse/components/modal/report-tile-editor.gjs` with FormKit: both report groups with reasons for unusable reports, parameters through `param-input-form.gjs`, preview with the suggestion to use Table, title, visualization and size; test in `DE/test/javascripts/integration/components/report-tile-editor-test.gjs`
- [ ] T041 [P] [US1] Create `DE/assets/javascripts/discourse/components/modal/report-dashboard-arrange.gjs` on `DReorderableList` (R19, FR-014), with `DE/test/javascripts/integration/components/report-dashboard-arrange-test.gjs`
- [ ] T042 [US1] Assemble the page in `DE/assets/javascripts/discourse/templates/group/reports/dashboard.gjs` with manager controls (add, edit, arrange, remove with confirmation, **Refresh now**), the empty state, `DE/assets/stylesheets/report-dashboard.scss`, and icons registered in `DE/plugin.rb`. DOM order must equal tile order (after T037 to T041)

**Checkpoint**: Quickstart scenario 1 passes and T026 to T028 are green

---

## Phase 4: User Story 2 - Access removal takes effect everywhere (Priority: P1)

**Goal**: Losing access to a report, a group or the manager role takes effect on the next request, on every surface.

**Independent Test**: Create a tile with a subscription, a share link and an embed; remove the report from the group; check each surface immediately. Until US3, US5 and US6 exist, test the dashboard, single tile and CSV; those stories add their own surface to the same spec.

### Tests for User Story 2

- [ ] T043 [P] [US2] Create the release gate `DE/spec/integration/report_dashboards_access_spec.rb`: shared examples that remove access in every way (unshare through each service, hide, delete, leave the group, bulk SQL membership removal, lose the role, feature off), then restore it. Run them on the dashboard, single tile, CSV and preview, and check related-object details for each audience (SC-003, SC-004)
- [ ] T044 [P] [US2] Write `DE/spec/requests/report_dashboards/managers_controller_spec.rb`: only owners and admins designate, non-members get `422`, and rejoining does not restore the role (FR-002)

### Implementation for User Story 2

- [ ] T045 [US2] Create `add_report_manager.rb` and `remove_report_manager.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/` with specs in `DE/spec/services/report_dashboards/`, storing the current membership row (data-model.md: `data_explorer_report_managers.group_user_id`) and logging
- [ ] T046 [US2] Create `DE/app/controllers/discourse_data_explorer/report_dashboards/managers_controller.rb` and its serializer in `DE/app/serializers/discourse_data_explorer/report_dashboards/`, with routes in `DE/config/routes.rb`, per [group-api.md](./contracts/group-api.md#report-managers) (after T045)
- [ ] T047 [US2] Add strings to `DE/config/locales/client.en.yml` and create `DE/assets/javascripts/discourse/components/modal/report-dashboard-managers.gjs`, opened from the dashboard by those who can designate, with `DE/test/javascripts/integration/components/report-dashboard-managers-test.gjs`
- [ ] T048 [US2] Implement the T007 and T034 tables' share of [cleanup](./data-model.md#cleanup) for destroyed groups, destroyed users and merged users in `DE/lib/discourse_data_explorer/report_dashboards/account_cleanup.rb`, called from events in `DE/plugin.rb`, with `DE/spec/lib/discourse_data_explorer/report_dashboards/account_cleanup_spec.rb`. Merging does not move designations
- [ ] T049 [US2] Create `DE/app/jobs/scheduled/clean_up_report_dashboards.rb` to remove orphaned designations daily, with `DE/spec/jobs/scheduled/clean_up_report_dashboards_spec.rb`
- [ ] T050 [US2] Make T043 pass, fixing any gap in `DE/lib/discourse_data_explorer/report_dashboards/access.rb` and not in individual controllers

**Checkpoint**: US1 and US2 form the MVP. T043 is green for every surface that exists

---

## Phase 5: User Story 3 - Members and managers subscribe to scheduled deliveries (Priority: P2)

**Goal**: Members receive scheduled PMs; managers also reach up to 10 people by email.

**Independent Test**: Create a self-subscription and a team subscription with an email-only recipient, advance time, and check both deliveries.

**Release rule**: Every delivery links to the manage page, so do not release US3 without US4.

### Tests for User Story 3

- [ ] T051 [P] [US3] Write `DE/spec/lib/discourse_data_explorer/report_dashboards/schedule_spec.rb` for the [schedule rules](./contracts/deliveries.md#schedule-calculation): each frequency, skipped and repeated local times, and a changed time on a day already delivered
- [ ] T052 [P] [US3] Write `DE/spec/requests/report_dashboards/subscriptions_controller_spec.rb` for [every subscription endpoint](./contracts/group-api.md#subscriptions), including the email limit, members adding people, unshared tiles with email recipients, and no manage link in any response
- [ ] T053 [P] [US3] Write `DE/spec/jobs/scheduled/enqueue_report_deliveries_spec.rb` and `DE/spec/jobs/regular/send_report_delivery_spec.rb`: no duplicates on retry, lost jobs, the 6-hour rule, access removed while queued, **Skip when empty**, `disable_emails`, ambiguous failures, and at most 3 attempts

### Implementation for User Story 3

- [ ] T054 [US3] Create models `subscription.rb`, `recipient.rb` and `delivery.rb` in `DE/app/models/discourse_data_explorer/report_dashboards/` with their [state transitions](./data-model.md#recipient), extend `DE/spec/fabricators/report_dashboard_fabricator.rb`, and add `DE/spec/models/discourse_data_explorer/report_dashboards/recipient_spec.rb`. Enforce data-model.md rules for `data_explorer_subscriptions.weekday`, `data_explorer_subscriptions.delivery_minute`, `data_explorer_subscriptions.timezone`, `data_explorer_subscription_recipients.email`, `data_explorer_subscription_recipients.status` and `data_explorer_subscription_recipients.manage_token`. Deleting a tile deletes its subscriptions
- [ ] T055 [US3] Add `deliverable?` to `DE/lib/discourse_data_explorer/report_dashboards/access.rb`, with examples in `DE/spec/lib/discourse_data_explorer/report_dashboards/access_spec.rb`
- [ ] T056 [P] [US3] Implement `DE/lib/discourse_data_explorer/report_dashboards/schedule.rb` with `TZInfo` until T051 passes (R11)
- [ ] T057 [P] [US3] Add the `attachments:` option to `Email::Sender` in `lib/email/sender.rb` at the point given in research R12, with examples in `spec/lib/email/sender_spec.rb` for message structure with and without post attachments. Name no plugin in core
- [ ] T058 [US3] Add this story's strings: panel and form in `DE/config/locales/client.en.yml`; PM, email and refusal texts in `DE/config/locales/server.en.yml`
- [ ] T059 [US3] Create `create_subscription.rb`, `update_subscription.rb`, `take_over_subscription.rb` and `delete_subscription.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/`, with specs in `DE/spec/services/report_dashboards/`. Use `data_explorer_subscriptions.lock_version` (data-model.md), recompute due times when the schedule changes, and log creation and removal (after T054 to T056)
- [ ] T060 [US3] Create `add_recipients.rb` (all or nothing, members only for accounts, email limit counted under a lock, reactivation with a new manage link) and `remove_recipient.rb` (clears the link) in `DE/app/services/discourse_data_explorer/report_dashboards/`, with specs in `DE/spec/services/report_dashboards/` including simultaneous additions (FR-022). `create_subscription.rb` uses the same limit check
- [ ] T061 [US3] Create `DE/app/controllers/discourse_data_explorer/report_dashboards/subscriptions_controller.rb`, its serializers in `DE/app/serializers/discourse_data_explorer/report_dashboards/`, and routes in `DE/config/routes.rb` (after T059, T060)
- [ ] T062 [US3] Implement `DE/lib/discourse_data_explorer/report_dashboards/delivery_builder.rb`, producing the [message content](./contracts/deliveries.md#message-content) for PMs and emails with each recipient's audience and locale, with `DE/spec/lib/discourse_data_explorer/report_dashboards/delivery_builder_spec.rb`. Do not use `ResultToMarkdown` (R6)
- [ ] T063 [US3] Create `DE/app/mailers/discourse_data_explorer/report_dashboard_mailer.rb` for deliveries, with the headers in research R12, and `DE/spec/mailers/report_dashboard_mailer_spec.rb` (after T057, T062)
- [ ] T064 [US3] Create `DE/app/jobs/scheduled/enqueue_report_deliveries.rb` per research R11: `SKIP LOCKED`, one row per recipient and local date, enqueue after commit, and recovery of lost jobs
- [ ] T065 [US3] Create `DE/app/jobs/regular/send_report_delivery.rb` in the [eligibility order](./contracts/deliveries.md#eligibility-order-in-the-delivery-job), sending PMs with a private upload each (R13) and emails with the CSV attached under the size limit (R12). `Email::Sender#send` returns nothing when `disable_emails` blocks a message and a skipped log for permanent SMTP refusals, so tell these apart from a sent message (after T062 to T064)
- [ ] T066 [US3] Extend `DE/lib/discourse_data_explorer/report_dashboards/account_cleanup.rb` and `DE/app/jobs/scheduled/clean_up_report_dashboards.rb`, with their specs, to cover subscriptions, recipients and deliveries over 90 days old
- [ ] T067 [US3] Create `DE/assets/javascripts/discourse/components/modal/report-subscribe.gjs` (FormKit; schedule, format, **Skip when empty**; people and addresses for managers) and `DE/assets/javascripts/discourse/components/report-dashboard/subscriptions-panel.gjs` (status, who added each person, take over, remove). Open them from the dashboard and tile menus; test in `DE/test/javascripts/integration/components/report-subscribe-test.gjs`
- [ ] T068 [US3] Add PM and email deliveries to `DE/spec/integration/report_dashboards_access_spec.rb`, including access lost between queueing and sending, and write `DE/spec/system/report_subscriptions_spec.rb`

**Checkpoint**: Quickstart scenario 3 passes; running the jobs twice sends nothing more

---

## Phase 6: User Story 4 - A recipient manages their own delivery (Priority: P2)

**Goal**: Each recipient controls their own delivery from a stable private link, without signing in.

**Independent Test**: Take the link from two consecutive emails, confirm they match, and use each action in a signed-out browser.

### Tests for User Story 4

- [ ] T069 [P] [US4] Write `DE/spec/requests/report_dashboards/manage_controller_spec.rb` for the [manage page](./contracts/public-pages.md#manage-page): each recipient state, `GET` changes nothing, CSRF, altered tokens, `login_required`, headers, rate limits, and no results or other recipients shown
- [ ] T070 [P] [US4] Write `DE/spec/services/report_dashboards/invite_colleague_spec.rb`: the limit under simultaneous requests, personal subscriptions refused, removed and unsubscribed addresses refused without saying so, and the three invitation limits

### Implementation for User Story 4

- [ ] T071 [US4] Add this story's strings (page, buttons, states, invitation email) to `DE/config/locales/server.en.yml`
- [ ] T072 [US4] Create `pause_delivery.rb`, `resume_delivery.rb`, `unsubscribe_recipient.rb` and `update_recipient_preferences.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/`, with specs in `DE/spec/services/report_dashboards/`. Each affects one recipient, recomputes the due time where needed, and logs as that recipient (R22). Validate `data_explorer_subscription_recipients.format`, `data_explorer_subscription_recipients.delivery_minute` and `data_explorer_subscription_recipients.timezone` per data-model.md
- [ ] T073 [US4] Create `invite_colleague.rb` and `confirm_invitation.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/` until T070 passes, using `data_explorer_subscription_recipients.added_by_recipient_id` and `data_explorer_subscription_recipients.invitation_expires_at` (data-model.md) and the limit check from T060
- [ ] T074 [US4] Create `DE/app/jobs/regular/send_report_invitation.rb` with `DE/spec/jobs/regular/send_report_invitation_spec.rb`, and add the invitation to `DE/app/mailers/discourse_data_explorer/report_dashboard_mailer.rb`. It names nobody and holds no report data
- [ ] T075 [US4] Create `DE/app/controllers/discourse_data_explorer/report_dashboards/manage_controller.rb`, views in `DE/app/views/discourse_data_explorer/report_dashboards/manage/`, and routes in `DE/config/routes.rb`, on top of `public_controller.rb` until T069 passes (after T071 to T074)
- [ ] T076 [US4] Delete lapsed invitations in `DE/app/jobs/scheduled/clean_up_report_dashboards.rb`, with an example in its spec
- [ ] T077 [US4] Add the manage page to `DE/spec/integration/report_dashboards_access_spec.rb` and write `DE/spec/system/report_subscription_manage_spec.rb` for the signed-out journey, including a colleague who confirms

**Checkpoint**: Quickstart scenario 4 passes; US3 and US4 can be released together

---

## Phase 7: User Story 5 - A manager shares a tile with outsiders by link (Priority: P3)

**Goal**: A manager gives a link to one tile, with an expiry, to people without an account.

**Independent Test**: Create a link, open it signed out, download the CSV, revoke it, and reload.

### Tests for User Story 5

- [ ] T078 [P] [US5] Write `DE/spec/requests/report_dashboards/shares_controller_spec.rb` for the [share page](./contracts/public-pages.md#share-page): only the allowed content, `login_required` on and off, identical status, body and headers for every unavailable cause, views counted on pages but not CSV, and rate limits
- [ ] T079 [P] [US5] Write `DE/spec/requests/report_dashboards/sharing_controller_spec.rb` for share-link endpoints: default and allowed expiries, the URL returned only once, unshared reports, and any manager revoking

### Implementation for User Story 5

- [ ] T080 [US5] Create `DE/app/models/discourse_data_explorer/report_dashboards/share_link.rb`, storing only the digest (data-model.md: `data_explorer_share_links.token_digest`, `data_explorer_share_links.expires_at`), deleted with its tile, with a fabricator in `DE/spec/fabricators/report_dashboard_fabricator.rb`. Clear creator references in `DE/lib/discourse_data_explorer/report_dashboards/account_cleanup.rb`
- [ ] T081 [US5] Add `link_works?` to `DE/lib/discourse_data_explorer/report_dashboards/access.rb`, with examples in its spec, including a deleted creator (FR-036)
- [ ] T082 [US5] Add this story's strings to `DE/config/locales/client.en.yml` and `DE/config/locales/server.en.yml`
- [ ] T083 [US5] Create `create_share_link.rb` and `revoke_share_link.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/`, with specs in `DE/spec/services/report_dashboards/`. The secret never reaches the log
- [ ] T084 [US5] Create `DE/app/controllers/discourse_data_explorer/report_dashboards/sharing_controller.rb` with its serializer and routes in `DE/config/routes.rb` (after T083)
- [ ] T085 [US5] Create `DE/app/controllers/discourse_data_explorer/report_dashboards/shares_controller.rb`, views in `DE/app/views/discourse_data_explorer/report_dashboards/shares/`, and routes in `DE/config/routes.rb` until T078 passes. The page must still open when the site is read-only and views cannot be counted
- [ ] T086 [US5] Create `DE/assets/javascripts/discourse/components/modal/report-tile-sharing.gjs`: links with creator, date, expiry and views; create with one-time copy; revoke with confirmation. Test in `DE/test/javascripts/integration/components/report-tile-sharing-test.gjs`
- [ ] T087 [US5] Add admin-only `outside_audiences` to `DE/app/serializers/discourse_data_explorer/query_details_serializer.rb`, counting links, embeds and email recipients that currently work, and warn before saving in `DE/assets/javascripts/discourse/controllers/admin-plugins/show/explorer/edit.js` and `DE/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/edit.gjs` (FR-044). Cover it in `DE/spec/requests/query_controller_spec.rb` and `DE/test/javascripts/acceptance/outside-audience-warning-test.js`
- [ ] T088 [US5] Add the share page and its CSV to `DE/spec/integration/report_dashboards_access_spec.rb`, and write `DE/spec/system/report_share_link_spec.rb`

**Checkpoint**: Quickstart scenario 5 passes, including the `diff` of two unavailable pages

---

## Phase 8: User Story 6 - A tile appears on the intranet (Priority: P3)

**Goal**: A tile shows on listed intranet hosts, without signing in, and nowhere else.

**Independent Test**: Put the snippet on a page on a listed host and on a page on an unlisted host, signed out in both.

### Tests for User Story 6

- [ ] T089 [P] [US6] Write `DE/spec/requests/report_dashboards/embeds_controller_spec.rb` for the [embed contract](./contracts/public-pages.md#embed): listed, unlisted, missing and forged referrers; no hosts listed; `embed_any_origin` on; `frame-ancestors` without `'self'`; no `X-Frame-Options`; share tokens refused; schemes; both rate limits; and the same content whether signed in or not
- [ ] T090 [P] [US6] Write `DE/spec/services/report_dashboards/embed_tile_spec.rb`: off by default, refused for unshared reports, replacement stops the old identifier, and both changes logged

### Implementation for User Story 6

- [ ] T091 [US6] Add `embed_works?` to `DE/lib/discourse_data_explorer/report_dashboards/access.rb`, with examples in its spec
- [ ] T092 [US6] Create `set_tile_embedding.rb` and `replace_embed_key.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/` until T090 passes, using `data_explorer_dashboard_tiles.embed_enabled` and `data_explorer_dashboard_tiles.embed_key` (data-model.md)
- [ ] T093 [US6] Add embed endpoints to `DE/app/controllers/discourse_data_explorer/report_dashboards/sharing_controller.rb` and `DE/config/routes.rb`, returning the snippet and listed hosts, with examples in `DE/spec/requests/report_dashboards/sharing_controller_spec.rb`. If US5 is not built yet, create the controller here
- [ ] T094 [US6] Create `DE/app/controllers/discourse_data_explorer/report_dashboards/embeds_controller.rb`, views in `DE/app/views/discourse_data_explorer/report_dashboards/embeds/`, and routes in `DE/config/routes.rb` until T089 passes (R16). Add light and dark variants to `DE/assets/stylesheets/report-dashboard-public.scss`
- [ ] T095 [US6] Add **Allow embedding** to `DE/assets/javascripts/discourse/components/modal/report-tile-sharing.gjs`, with snippet, hosts, the warning that the tile is readable without signing in, and **Replace**. Add strings to `DE/config/locales/client.en.yml` and `DE/config/locales/server.en.yml`, and examples to `DE/test/javascripts/integration/components/report-tile-sharing-test.gjs`
- [ ] T096 [US6] Add the embed to `DE/spec/integration/report_dashboards_access_spec.rb`, including removing the host

**Checkpoint**: Quickstart scenario 6 passes in a real browser over HTTPS

---

## Phase 9: User Story 7 - A dashboard moves from staging to production (Priority: P3)

**Goal**: Managers move dashboards between sites; SQL new to a site waits for one admin approval.

**Independent Test**: Export a dashboard with two reports, one of which exists on the target site; import as a manager; approve as an admin.

### Tests for User Story 7

- [ ] T097 [P] [US7] Write `DE/spec/lib/discourse_data_explorer/report_dashboards/dashboard_file_spec.rb` for the format and [validation](./contracts/dashboard-file.md#validation) checks 1 to 6, including checks that nothing excluded is ever written
- [ ] T098 [P] [US7] Write `DE/spec/requests/report_dashboards/transfers_controller_spec.rb`: preview writes nothing; a changed outcome gives `409`; an invalid tile changes nothing; managers cannot tell an inaccessible match from no match, in body or errors; `create_reports` by a non-admin is refused; and no SQL runs or is shared (SC-005)
- [ ] T099 [P] [US7] Write `DE/spec/requests/report_dashboards/import_requests_controller_spec.rb` for the [admin endpoints](./contracts/group-api.md#admin): admin only, a fingerprint mismatch, two admins deciding at once, a missing SQL assignment, and rejection

### Implementation for User Story 7

- [ ] T100 [US7] Create `DE/app/models/discourse_data_explorer/report_dashboards/import_request.rb` with a fabricator in `DE/spec/fabricators/report_dashboard_fabricator.rb`. Only the decision may change after creation (data-model.md: `data_explorer_import_requests.status`, `data_explorer_import_requests.sql`, `data_explorer_import_requests.sql_fingerprint`), and it is deleted with its last waiting tile. Clear user references in `DE/lib/discourse_data_explorer/report_dashboards/account_cleanup.rb`
- [ ] T101 [US7] Add `exportable_by_managers` (data-model.md: `data_explorer_queries.exportable_by_managers`), admin only for reading and writing, to `query_resource.rb`, `create_query.rb`, `update_query.rb`, `query_details_serializer.rb` and `query_controller.rb` under `DE/app/`, and to `DE/assets/javascripts/discourse/data/schemas/queries.js`. Use only the Kit's public API. Add examples to `DE/spec/requests/api/queries_spec.rb`, `DE/spec/services/create_query_spec.rb` and `DE/spec/services/update_query_spec.rb`
- [ ] T102 [US7] Add this story's strings to `DE/config/locales/client.en.yml` and `DE/config/locales/server.en.yml`: export notes, import preview, review page, and the PM to admins
- [ ] T103 [US7] Add the "exportable by managers" control to `DE/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/edit.gjs` and its controller `DE/assets/javascripts/discourse/controllers/admin-plugins/show/explorer/edit.js` (after T101, T102)
- [ ] T104 [US7] Implement `DE/lib/discourse_data_explorer/report_dashboards/dashboard_file.rb` until T097 passes
- [ ] T105 [US7] Implement `DE/lib/discourse_data_explorer/report_dashboards/import_plan.rb` for [matching](./contracts/dashboard-file.md#matching), validation check 7, outcomes and the digest, with `DE/spec/lib/discourse_data_explorer/report_dashboards/import_plan_spec.rb`
- [ ] T106 [US7] Create `export_dashboard.rb`, `preview_import.rb` and `import_dashboard.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/`, with specs in `DE/spec/services/report_dashboards/`. Import rebuilds the plan under a lock, replaces tiles in one transaction, keeps whole-dashboard subscriptions, leaves embedding off, creates admin reports through `CreateQuery`, logs, and sends one PM to admins without SQL (R21)
- [ ] T107 [US7] Create `approve_import_request.rb` and `reject_import_request.rb` in `DE/app/services/discourse_data_explorer/report_dashboards/`, with specs in `DE/spec/services/report_dashboards/`. Approval uses `CreateQuery` or an identical existing report plus `AddQueryGroups`, tags new reports `imported-dashboard`, attaches every waiting tile, and refreshes them; both are logged (FR-050, FR-051)
- [ ] T108 [US7] Create `transfers_controller.rb` and the admin-only `import_requests_controller.rb` with its serializer, under `DE/app/controllers/discourse_data_explorer/report_dashboards/` and `DE/app/serializers/discourse_data_explorer/report_dashboards/`, with routes in `DE/config/routes.rb`, until T098 and T099 pass
- [ ] T109 [US7] Add the export action and `DE/assets/javascripts/discourse/components/modal/report-dashboard-import.gjs` (file, preview listing each tile's outcome, what will be removed, SQL for admins) to the dashboard page, with `DE/test/javascripts/integration/components/report-dashboard-import-test.gjs`
- [ ] T110 [US7] Add the review page at `/admin/plugins/discourse-data-explorer/import-requests`: a sibling of the `explorer` route in `DE/assets/javascripts/discourse/explorer-route-map.js`, a tab in `DE/assets/javascripts/discourse/initializers/data-explorer-admin-plugin-configuration-nav.js`, a route in `DE/assets/javascripts/discourse/routes/admin-plugins/show/explorer-import-requests.js`, and a template in `DE/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer-import-requests.gjs` showing the exact SQL, approve, reject and report assignment
- [ ] T111 [US7] Add waiting, rejected and imported tiles to `DE/spec/integration/report_dashboards_access_spec.rb`, and write `DE/spec/system/report_dashboard_import_spec.rb` from export to approval

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T112 [P] Write `DE/spec/integration/report_dashboards_public_responses_spec.rb`, scanning every public route in its success, unavailable and rate-limited cases for the required headers, external addresses, scripts, SQL, parameter values, group names and tokens in logs (FR-042, FR-043, FR-053)
- [ ] T113 [P] Write `DE/spec/integration/report_dashboards_feature_off_spec.rb`: with the feature off, every route gives `404`, all jobs stop, and configuration is kept; turning it on sends no backlog (quickstart scenario 8)
- [ ] T114 [P] Describe the feature, its settings and its limits (HTTPS-only embedding hosts, refresh cap) in `DE/README.md`
- [ ] T115 Check keyboard use, focus, screen-reader names, narrow screens, and light and dark schemes on the dashboard, dialogs and public pages; fix in `DE/assets/stylesheets/report-dashboard.scss`, `DE/assets/stylesheets/report-dashboard-public.scss` and the affected components
- [ ] T116 Run the performance check in `specs/001-report-dashboards/quickstart.md` (SC-001) and correct any miss in `DE/app/serializers/discourse_data_explorer/report_dashboards/` or `DE/lib/discourse_data_explorer/report_dashboards/relation_resolver.rb`; report the measured figure
- [ ] T117 Run `bin/rake annotate:clean` for the new models in `DE/app/models/discourse_data_explorer/report_dashboards/` and `DE/app/models/discourse_data_explorer/query.rb`, then `bin/rake db:check_structure_dump` against `db/structure.sql`
- [ ] T118 Run every scenario and automated check in `specs/001-report-dashboards/quickstart.md`, compare with the T001 baseline, confirm no existing Data Explorer example was changed, and finish with `bin/lint --fix` on the changed files

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational T003–T021 ─► US1 ─► US2 ─┬─► US3 ─► US4
                    │                          ├─► US5
                    └─► T022–T025 ─────────────┼─► US6
                        (for US3 to US6)       └─► US7
                                                     all wanted stories ─► Polish
```

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | T001 to T021 | Group owners and admins already count as managers |
| US2 (P1) | US1 | Tests access removal on US1's surfaces. T045, T046, T048 and T049 can start after T021, apart from visit cleanup (T034) |
| US3 (P2) | US1, US2, T022, T023 | Needs tiles to deliver and the access spec to extend |
| US4 (P2) | US3, T025 | Acts on recipients |
| US5 (P3) | US1, US2, T022 to T025 | T087 also counts email recipients, using US3's models |
| US6 (P3) | US1, US2, T022 to T025 | Shares a controller and dialog with US5; T093 says what to do if US5 comes later |
| US7 (P3) | US1, US2 | Uses US3, US5 and US6 only when checking what import removes |

If US5 is built before US3, T087 leaves out email recipients, and US3 must then add them.

### Within each story

- Write the story's tests first and see them fail. System and integration tests listed last extend the finished story.
- Then models, access rules, services, controllers and routes, and finally the interface.
- Tasks that edit `DE/config/routes.rb`, `DE/plugin.rb`, the locale files, `access.rb`, `account_cleanup.rb` or the access spec are not marked [P]. When stories run in parallel, merge these files often.

### Parallel opportunities

- **Foundational**: T014, T016 and T017 together. T022 to T024 together, once T013 is done.
- **US1**: T026 to T028 together; T030 to T032 together after T029; T039 to T041 together after T036 and T038.
- **US2**: T043 and T044 together.
- **US3**: T051 to T053 together; T056 and T057 together.
- **US4 to US7**: each story's test tasks together.
- **Stories**: after US2, US3, US5 and US7 can go to different people. US6 is best done after US5.

---

## Parallel Examples

```bash
# Foundational
Task: "T014 stored_result.rb and spec"
Task: "T016 tile_parameters.rb and spec"
Task: "T017 formula protection in result_format_converter.rb"

# User Story 1, after T036 and T038
Task: "T039 grid, tile, number and placeholder components"
Task: "T040 report-tile-editor.gjs"
Task: "T041 report-dashboard-arrange.gjs"

# User Story 2
Task: "T043 report_dashboards_access_spec.rb"
Task: "T044 managers_controller_spec.rb"

# User Story 3
Task: "T056 schedule.rb"
Task: "T057 attachments option in lib/email/sender.rb"

# User Stories 4 to 7: start each with its tests
Task: "T069 manage_controller_spec.rb"            # US4, with T070
Task: "T078 shares_controller_spec.rb"            # US5, with T079
Task: "T089 embeds_controller_spec.rb"            # US6, with T090
Task: "T097 dashboard_file_spec.rb"               # US7, with T098 and T099
```

---

## Implementation Strategy

### MVP: User Stories 1 and 2

Both are P1, and the spec does not allow a surface that ignores access removal. Complete Setup, T003 to T021, US1 and US2, then stop and run quickstart scenario 1 and the dashboard and CSV parts of scenario 2.

### Incremental delivery

1. **MVP**: US1 and US2.
2. **Beta candidate**: add US3 and US4 together. This covers all P1 and P2 stories; the PM decides what the beta includes.
3. **Outside access**: US5, then US6.
4. **Moving between sites**: US7.
5. **Release**: Polish, with every quickstart scenario passing.

Each step can be merged alone because the feature setting stays off.

---

## Requirement Coverage

| Requirements | Main tasks |
|---|---|
| FR-001 to FR-006 (access and roles) | T002, T009 to T011, T021, T043 to T046, T050, T113 |
| FR-007 to FR-014 (dashboards and tiles) | T016, T026 to T042 |
| FR-015 to FR-020 (results and refresh) | T013 to T020, T026, T032, T033, T039 |
| FR-021 to FR-027 (subscriptions and deliveries) | T051 to T068 |
| FR-028 to FR-032 (manage links) | T060, T069 to T077 |
| FR-033 to FR-037 (share links) | T078 to T086, T088 |
| FR-038 to FR-041 (embeds) | T089 to T096 |
| FR-042 to FR-044 (public pages) | T025, T087, T112 |
| FR-045 to FR-052 (export and import) | T097 to T111 |
| FR-053 to FR-055 (logging and compatibility) | T012, T063, T085, T118 |

SC-008 and SC-009 are measured after release. T034 supplies the viewing figures; the comparison in SC-008 is approximate, as research R23 explains.

---

## Decisions Made While Generating Tasks

The design documents leave these open. They were settled here because nobody was available to ask.

- **Tests are included**, because the plan makes them a condition for every surface.
- **All tables are created in Phase 2**, as in plan stage 1, so `db/structure.sql` is regenerated once. Models arrive with their stories.
- **MVP is US1 and US2**, not US1 alone, because both are P1 and depend on each other for release.
- **Enum numbers**: where data-model.md lists values without numbers, number them from 0 in the listed order.
- **Weekdays**: `data_explorer_subscriptions.weekday` uses 0 for Sunday, as Ruby's `wday` does.
- **List page address**: `/g/:group_name/reports/list` needs a server route. Without one, a full page load would treat `list` as a report id and return `404`.
- **Import review route**: it is a sibling of the `explorer` route, not a child. That route's path is `queries`, so a child would not get the address in the contract. Its template therefore sits beside the plan's `explorer/` folder, not inside it.
- **Added file**: `account_cleanup.rb` is not in the plan's file list. It keeps the user and group cleanup rules in one place.
