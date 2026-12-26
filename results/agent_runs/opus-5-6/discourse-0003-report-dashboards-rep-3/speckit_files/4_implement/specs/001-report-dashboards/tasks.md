# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. SC-007 and SC-008 are defined in terms of testing, and plan.md has a testing strategy. Specs for a story are listed first; write them before the code they cover and see them fail.

**Organization**: Tasks are grouped by user story. User Story 2 (withdrawal) is cross-cutting: its core is built in Phases 2 and 4, and every later story extends its test matrix before that channel may ship.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US7)

## Rules for every task

- Follow the ten [Design Rules](plan.md#design-rules) in plan.md. "R" numbers refer to research.md, "FR" and "SC" numbers to spec.md.
- Follow `CLAUDE.md`. Load the matching skill from `.skills/` first: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui`.
- Services include `Service::Base`; controllers stay thin and hold the rate limits. JSON:API Kit files and `lib/service*` are not changed.
- Field constraints are defined in data-model.md. Tasks cite `table.field` there instead of repeating the rule.
- `<ts>` is the timestamp the migration generator produces. Run plugin specs with `LOAD_PLUGINS=1 bin/rspec <path>`.
- Routes and translations for a story are added in one task at its start, so the parallel tasks after it do not touch the shared files.

---

## Phase 1: Setup

**Purpose**: The switch that gates everything

- [X] T001 Add `data_explorer_dashboards_enabled` (default false, client), `data_explorer_dashboard_max_tiles` (24) and `data_explorer_subscription_max_external_recipients` (10) to `plugins/discourse-data-explorer/config/settings.yml`, with sensible `min`/`max`, and their descriptions to `plugins/discourse-data-explorer/config/locales/server.en.yml`; the first description says results can leave the forum and points operators with their own nginx file to the token redaction rule (R10)
- [X] T002 Create the namespace module with `Dashboards.enabled?` (plugin setting and dashboards setting both on) in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards.rb`, with a spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/dashboards_spec.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core hooks, schema, the one access object, credentials and result handling

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core changes (generic; no plugin feature named in code or comments)

- [X] T003 [P] Trigger `:user_removed_as_group_owner` (user, group) for each user after the update in `lib/group_owner_manager.rb`, covered in `spec/lib/group_owner_manager_spec.rb` (R17)
- [X] T004 [P] Add `register_group_history_action(name, value)` to `lib/plugin/instance.rb` and make `GroupHistory.actions` in `app/models/group_history.rb` accept registered actions; raise on duplicate names or values and on values below 1001; cover in `spec/lib/plugin/instance_spec.rb` and `spec/models/group_history_spec.rb`, including filtering by a registered action
- [X] T005 [P] Redact `token=` values from `$request` and `$http_referer` in the access log with a `map` in `config/nginx.sample.conf` (R10), and check it with `nginx -t` as in quickstart.md

### Schema and models

Each task generates its migration with `bin/rails g plugin_migration … --plugin-name=discourse-data-explorer`, adds the indexes data-model.md lists, and creates the model with its enums, validations and associations plus a model spec.

- [X] T006 [P] Create the dashboard table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_dashboards.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_spec.rb`. Constraints: data-model.md `data_explorer_dashboards.group_id`, `data_explorer_dashboards.layout_version`. Include a create-on-first-write lookup that is safe under concurrency
- [X] T007 [P] Create the report manager table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_report_managers.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_manager.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/report_manager_spec.rb`. Constraints: data-model.md `data_explorer_report_managers.group_id`, `data_explorer_report_managers.user_id`, `data_explorer_report_managers.group_user_id`, `data_explorer_report_managers.granted_by_id`
- [X] T008 [P] Create the tile table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_dashboard_tiles.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_tile_spec.rb`. Constraints: data-model.md `data_explorer_dashboard_tiles.dashboard_id`, `data_explorer_dashboard_tiles.query_id`, `data_explorer_dashboard_tiles.report_request_id`, `data_explorer_dashboard_tiles.title`, `data_explorer_dashboard_tiles.visualization`, `data_explorer_dashboard_tiles.size`, `data_explorer_dashboard_tiles.position`, `data_explorer_dashboard_tiles.params`, `data_explorer_dashboard_tiles.created_by_id`, `data_explorer_dashboard_tiles.refresh_attempted_at`, `data_explorer_dashboard_tiles.background_attempted_at`, `data_explorer_dashboard_tiles.refresh_error_kind`, `data_explorer_dashboard_tiles.refresh_error_detail`, `data_explorer_dashboard_tiles.embed_enabled`, `data_explorer_dashboard_tiles.embed_enabled_by_id`, `data_explorer_dashboard_tiles.embed_group_user_id`, `data_explorer_dashboard_tiles.embed_query_group_id`, `data_explorer_dashboard_tiles.embed_nonce`, `data_explorer_dashboard_tiles.embed_token_digest`, `data_explorer_dashboard_tiles.embed_ended_reason`. The shared `ended_reason` enum lives in `plugins/discourse-data-explorer/app/models/concerns/discourse_data_explorer/ended_reason.rb`
- [X] T009 [P] Create the tile result table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_tile_results.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile_result.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/tile_result_spec.rb`. Constraints: data-model.md `data_explorer_tile_results.tile_id`, `data_explorer_tile_results.definition_digest`, `data_explorer_tile_results.columns`, `data_explorer_tile_results.column_types`, `data_explorer_tile_results.rows`, `data_explorer_tile_results.row_count`, `data_explorer_tile_results.refreshed_at`
- [X] T010 Create the share link table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_tile_share_links.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile_share_link.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/tile_share_link_spec.rb` (after T008, reuses its enum). Constraints: data-model.md `data_explorer_tile_share_links.tile_id`, `data_explorer_tile_share_links.token_digest`, `data_explorer_tile_share_links.created_by_id`, `data_explorer_tile_share_links.group_user_id`, `data_explorer_tile_share_links.query_group_id`, `data_explorer_tile_share_links.expires_at`, `data_explorer_tile_share_links.revoked_at`, `data_explorer_tile_share_links.revoked_by_id`, `data_explorer_tile_share_links.ended_reason`, `data_explorer_tile_share_links.views_count`
- [X] T011 Create the subscription table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_dashboard_subscriptions.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_subscription_spec.rb` (after T008). Constraints: data-model.md `data_explorer_dashboard_subscriptions.dashboard_id`, `data_explorer_dashboard_subscriptions.tile_id`, `data_explorer_dashboard_subscriptions.kind`, `data_explorer_dashboard_subscriptions.created_by_id`, `data_explorer_dashboard_subscriptions.group_user_id`, `data_explorer_dashboard_subscriptions.frequency`, `data_explorer_dashboard_subscriptions.weekday`, `data_explorer_dashboard_subscriptions.month_day`, `data_explorer_dashboard_subscriptions.delivery_minute`, `data_explorer_dashboard_subscriptions.timezone`, `data_explorer_dashboard_subscriptions.format`, `data_explorer_dashboard_subscriptions.skip_empty`, `data_explorer_dashboard_subscriptions.outside_paused_at`, `data_explorer_dashboard_subscriptions.outside_confirmed_by_id`, `data_explorer_dashboard_subscriptions.outside_group_user_id`, `data_explorer_dashboard_subscriptions.ended_at`, `data_explorer_dashboard_subscriptions.ended_reason`
- [X] T012 Create the recipient table and model, with both partial unique indexes and the counting scope for the outside limit, in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_subscription_recipients.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription_recipient.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/subscription_recipient_spec.rb` (after T008). Constraints: data-model.md `data_explorer_subscription_recipients.subscription_id`, `data_explorer_subscription_recipients.user_id`, `data_explorer_subscription_recipients.group_user_id`, `data_explorer_subscription_recipients.email`, `data_explorer_subscription_recipients.added_by_id`, `data_explorer_subscription_recipients.added_by_recipient_id`, `data_explorer_subscription_recipients.format`, `data_explorer_subscription_recipients.delivery_minute`, `data_explorer_subscription_recipients.timezone`, `data_explorer_subscription_recipients.confirmed_at`, `data_explorer_subscription_recipients.invite_token_digest`, `data_explorer_subscription_recipients.invite_expires_at`, `data_explorer_subscription_recipients.manage_nonce`, `data_explorer_subscription_recipients.manage_token_digest`, `data_explorer_subscription_recipients.paused_at`, `data_explorer_subscription_recipients.next_delivery_at`, `data_explorer_subscription_recipients.ended_at`, `data_explorer_subscription_recipients.ended_reason`
- [X] T013 [P] Create the delivery table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_dashboard_deliveries.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_delivery.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_delivery_spec.rb`. Constraints: data-model.md `data_explorer_dashboard_deliveries.subscription_id`, `data_explorer_dashboard_deliveries.recipient_id`, `data_explorer_dashboard_deliveries.destination_key`, `data_explorer_dashboard_deliveries.occurrence_on`, `data_explorer_dashboard_deliveries.scheduled_for`, `data_explorer_dashboard_deliveries.status`, `data_explorer_dashboard_deliveries.reason`, `data_explorer_dashboard_deliveries.sent_at`, `data_explorer_dashboard_deliveries.post_id`, `data_explorer_dashboard_deliveries.email_log_id`
- [X] T014 [P] Create the report request table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_report_requests.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_request.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/report_request_spec.rb`. Constraints: data-model.md `data_explorer_report_requests.group_id`, `data_explorer_report_requests.kind`, `data_explorer_report_requests.query_id`, `data_explorer_report_requests.name`, `data_explorer_report_requests.description`, `data_explorer_report_requests.sql`, `data_explorer_report_requests.definition_digest`, `data_explorer_report_requests.requested_by_id`, `data_explorer_report_requests.status`, `data_explorer_report_requests.decided_by_id`, `data_explorer_report_requests.decided_at`. Enforce "one pending request per group and definition" with a partial unique index
- [X] T015 [P] Create the dashboard view table and model in `plugins/discourse-data-explorer/db/migrate/<ts>_create_data_explorer_dashboard_views.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_view.rb`, spec in `plugins/discourse-data-explorer/spec/models/discourse_data_explorer/dashboard_view_spec.rb`. Constraints: data-model.md `data_explorer_dashboard_views.dashboard_id`, `data_explorer_dashboard_views.user_id`, `data_explorer_dashboard_views.viewed_on`
- [X] T016 Migrate development and test databases, verify every migration rolls back, and add fabricators for the ten models in `plugins/discourse-data-explorer/spec/fabricators/report_dashboard_fabricators.rb` (after T006 to T015)

### Access, credentials and audit

- [X] T017 Write the spec for `Access` in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/access_spec.rb`: member, marked manager, owner, admin, non-member; hidden query; removed grant or membership row; the same access granted again under a new row id; admin demoted; and no query growth with the number of tiles
- [X] T018 Implement `Access` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/access.rb` (R2, R3): may view dashboard, may view tile, report manager, link usable, embed usable, recipient may receive tile, report shared with group. It returns the binding row ids a new record needs, preloads grants per dashboard, and denies when a fact is missing. A person whose membership alone makes them a manager is bound to that row, even if also an admin; a null binding is used only when they qualify solely as admin
- [X] T019 [P] Implement `LinkToken` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/link_token.rb` with a spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/link_token_spec.rb` (R9): random tokens, HMAC-derived tokens per purpose and database, digest, and a lookup that ignores whitespace and case and treats malformed input as unknown
- [X] T020 [P] Register the 17 log actions from contracts/deliveries-and-events.md in `plugins/discourse-data-explorer/plugin.rb`, their labels under `js.group_histories.actions` in `plugins/discourse-data-explorer/config/locales/client.en.yml`, and write entries through `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/activity_log.rb` (masks addresses; never accepts titles, report names or tokens), spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/activity_log_spec.rb`
- [X] T021 [P] Implement `ManagerNotice` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/manager_notice.rb`: one system personal message per event to current report managers, or admins if there are none, naming tiles by position only; strings in `plugins/discourse-data-explorer/config/locales/server.en.yml`; spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/manager_notice_spec.rb`
- [X] T022 Write the spec for `EndAccess` in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/end_access_spec.rb`, one example per row and column of the "Lifecycle: what ends what" table in data-model.md, plus idempotence and "a revoke that finds nothing logs nothing"
- [X] T023 Implement `EndAccess` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/end_access.rb` for all triggers in that table: ends links, embeds and recipients (with colleagues), pauses outside recipients, deletes results, records `ended_reason`, logs as the system user with the cause, and sends one grouped notice after commit (depends on T018, T020, T021)
- [X] T024 Add the thin guardian methods (`can_see_report_dashboard?`, `can_manage_report_dashboard?`, `can_manage_report_managers?`) that delegate to `Access` in `plugins/discourse-data-explorer/plugin.rb`, covered in `plugins/discourse-data-explorer/spec/guardian_spec.rb`

### Result handling

- [X] T025 [P] Implement `StoredResult`, which offers the `PG::Result` readers that `DataExplorer.add_extra_data` and `ResultFormatConverter` use over a `TileResult`, in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/stored_result.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/stored_result_spec.rb` including JSON columns
- [X] T026 Write the viewer matrix (SC-008) in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/viewer_relations_spec.rb`: every object type in the R5 table against member, manager, admin, and anonymous guardian, with `login_required` on and off, a private category, a hidden profile and an invisible group
- [X] T027 Implement `ViewerRelations` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/viewer_relations.rb` using the column detection and pluck definitions in `plugins/discourse-data-explorer/lib/discourse_data_explorer/data_explorer.rb` (R5); return bare ids for anything not visible and never `hidden_relations`; leave `ResultToMarkdown` unchanged
- [X] T028 [P] Implement `SafeCsv` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/safe_csv.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/safe_csv_spec.rb` with formulas in cells and headings, negative numbers, tabs and carriage returns (R15)
- [X] T029 Implement `ResultTable` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/result_table.rb`: an escaped, single-line HTML table and a text table of the first 100 rows with "Showing 100 of N", taking the relations to render; spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/result_table_spec.rb` with HTML, Markdown, mentions, BBCode and `javascript:` addresses (depends on T025, T027)

### Controllers

- [X] T030 Create the signed-in base controller in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/base_controller.rb`: `requires_plugin`, 404 when `Dashboards.enabled?` is false or the group is not visible to the person, and lookup of child records only through the group's dashboard
- [X] T031 Create the public base controller in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/base_controller.rb` and script-free layout in `plugins/discourse-data-explorer/app/views/layouts/discourse_data_explorer/public_dashboards.html.erb`: the headers in contracts/public-pages.md on every response including errors, no cookies, the sign-in callbacks skipped here only, token moved out of params and scrubbed from the request environment first, errors reported without the URI, one identical 404, per-IP limits, anonymous guardian. Add `plugins/discourse-data-explorer/assets/stylesheets/report-dashboard-public.scss` and register it in `plugins/discourse-data-explorer/plugin.rb` (R10, R12)
- [X] T032 Write the request spec for T031 through a test-only action in `plugins/discourse-data-explorer/spec/requests/dashboards/public_base_controller_spec.rb`: headers on 200, 404, 429 and 500, no `Set-Cookie`, `login_required` on, and the token absent from Logster and Rails logs after an exception

**Checkpoint**: Nothing is visible to users yet; schema, access rules and rendering are proven in isolation

---

## Phase 3: User Story 1 - Build and view a team dashboard (Priority: P1) 🎯 MVP

**Goal**: Report managers build and arrange a group's tiles; members see stored results at once, limited to what each may see

**Independent Test**: Share three reports with a group, add them as tiles as a report manager, then open the dashboard as an ordinary member. All three results show with their age, and no report runs because of the visit

### Tests for User Story 1

- [X] T033 [P] [US1] Request spec for the "Dashboard and tiles" section of contracts/group-dashboard-api.md in `plugins/discourse-data-explorer/spec/requests/dashboards/dashboards_spec.rb` and `plugins/discourse-data-explorer/spec/requests/dashboards/tiles_spec.rb`: roles, status codes, exactly four keys for an `unavailable` tile (also for managers), ids from another group, `GET` running no report and leaving `last_run_at` and `QueryStat` unchanged, and a constant number of queries as tiles are added
- [X] T034 [P] [US1] Request spec for managers and admin report requests in `plugins/discourse-data-explorer/spec/requests/dashboards/managers_spec.rb` and `plugins/discourse-data-explorer/spec/requests/dashboards/report_requests_spec.rb`, including a request approved twice and a stale `definition_digest`
- [X] T035 [P] [US1] Job specs in `plugins/discourse-data-explorer/spec/jobs/dashboards/refresh_tile_spec.rb` and `plugins/discourse-data-explorer/spec/jobs/dashboards/schedule_tile_refreshes_spec.rb`: ordering, the 200 budget, failing tiles not starving others, failure keeping the old result and age, definition changed mid-run, over 5 MB, two workers at once, settings off
- [X] T036 [P] [US1] QUnit tests for tile states, visualization fallback, form validation and escaping of result text in `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard-test.gjs`
- [X] T037 [P] [US1] System spec with page object for acceptance scenarios 1 to 8, and arranging by keyboard, in `plugins/discourse-data-explorer/spec/system/report_dashboard_spec.rb` and `plugins/discourse-data-explorer/spec/system/page_objects/pages/report_dashboard.rb`

### Implementation for User Story 1

- [X] T038 [US1] Add the User Story 1 routes (dashboard and tiles, managers, server-side `list` path, admin report requests) before `/g/:group_name/reports/:id` in `plugins/discourse-data-explorer/config/routes.rb`, and the story's strings in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [X] T039 [P] [US1] Implement `DefinitionDigest` (SQL plus canonical saved values, and SQL-only fingerprint) in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/definition_digest.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/definition_digest_spec.rb` (R4)
- [X] T040 [P] [US1] Implement `ParamValues` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/param_values.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/param_values_spec.rb`: unknown keys, non-scalars, bad list elements, unknown users and groups, missing required values, viewer-dependent parameters, message naming the parameter (R6, R7)
- [X] T041 [US1] Implement `TileRefresher` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/tile_refresher_spec.rb`: per-tile mutex, no current user, existing timeout and row limit, write only if the digest is still current, error category plus primary message without the query excerpt, no `record_run!` (R8; depends on T039, T040)
- [X] T042 [US1] Implement `Jobs::RefreshTile` in `plugins/discourse-data-explorer/app/jobs/regular/refresh_tile.rb` and `Jobs::ScheduleTileRefreshes` in `plugins/discourse-data-explorer/app/jobs/scheduled/schedule_tile_refreshes.rb` (R8)
- [X] T043 [US1] On a committed SQL change, delete the results of the report's tiles and queue their refresh, with a callback in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb`; the digest comparison on read remains the guarantee for paths that skip callbacks
- [X] T044 [P] [US1] Implement `CreateTile` and `UpdateTile` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/create_tile_spec.rb` and `plugins/discourse-data-explorer/spec/services/dashboards/update_tile_spec.rb`: person can open the report at save time (FR-007), limit checked under the dashboard lock, `query_id` immutable, changed values delete the result, refresh queued, activity logged
- [X] T045 [P] [US1] Implement `RemoveTile` and `UpdateLayout` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_tile.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_layout.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/remove_tile_spec.rb` and `plugins/discourse-data-explorer/spec/services/dashboards/update_layout_spec.rb`: removal goes through `EndAccess`; a stale version, or a list that is not every tile once, is refused
- [X] T046 [P] [US1] Implement `AddReportManager` and `RemoveReportManager` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_report_manager.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_report_manager.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/report_managers_spec.rb`: owners and admins only, current members only, activity logged, removal calls `EndAccess`
- [X] T047 [P] [US1] Implement `RequestReportShare`, `ApproveReportRequest` and `DeclineReportRequest` for `share_existing` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/request_report_share.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/approve_report_request.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/decline_report_request.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/report_requests_spec.rb`: one pending request, locked decision, quoted digest, notices to admins and managers
- [X] T048 [US1] Implement tile state and payloads in `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/dashboard_serializer.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/tile_serializer.rb`: states in data-model.md order, 100 table rows, 1,000 chart rows and 10 series, manager-only fields, relations through `ViewerRelations`
- [X] T049 [US1] Implement `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/dashboards_controller.rb` (show, available reports in two lists, layout) and record at most one view per person and day after the response
- [X] T050 [US1] Implement `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/tiles_controller.rb` (create, update, destroy, share request, results CSV through `SafeCsv`, Refresh now with the shared one-per-minute limiter from R8 and `wait_seconds`)
- [X] T051 [P] [US1] Implement `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/managers_controller.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_requests_controller.rb` (admin: index, approve, decline)
- [X] T052 [US1] Add `dashboard` and `list` before `show` in `plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js`; create `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/dashboard.js` and `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/list.js`; move the current list there and make `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/index.js` redirect to the dashboard, or to the list when the setting is off; keep existing report addresses (R19)
- [X] T053 [US1] Create `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/list.gjs` with the Dashboard and List tabs, and tracked state, loading and saving in `plugins/discourse-data-explorer/assets/javascripts/discourse/lib/report-dashboard.js`
- [X] T054 [P] [US1] Build the grid and tile in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/grid.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tile.gjs`: true age, every state, Table, Number, Bar and Line with table fallback and note, screen-reader table for charts, text-only cells with safe links (R15, R19)
- [X] T055 [P] [US1] Build the FormKit tile form in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tile-form.gjs`: two report lists, saved values with the existing `ParamInputForm`, visualization, title, size, server errors on the right field, and the offer to ask an admin when the report is not shared
- [X] T056 [P] [US1] Build arranging with `DReorderableList` in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/arrange.gjs`, including the 409 reload prompt
- [X] T057 [P] [US1] Build the managers modal in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/managers.gjs` (list for managers, add and remove for owners and admins)
- [X] T058 [P] [US1] Style the dashboard with BEM and existing variables in `plugins/discourse-data-explorer/assets/stylesheets/report-dashboard.scss` and register it in `plugins/discourse-data-explorer/plugin.rb`
- [X] T059 [US1] Add the admin Report requests page: route in `plugins/discourse-data-explorer/assets/javascripts/discourse/explorer-route-map.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/admin-plugins/show/report-requests.js`, `plugins/discourse-data-explorer/admin/assets/javascripts/admin/templates/admin-plugins/show/report-requests.gjs`, and the navigation entry in `plugins/discourse-data-explorer/assets/javascripts/discourse/initializers/data-explorer-admin-plugin-configuration-nav.js`

**Checkpoint**: Members can use a group dashboard. Do not enable it on a real site before Phase 4

---

## Phase 4: User Story 2 - Taking access away works everywhere (Priority: P1)

**Goal**: Withdrawn access stops every channel from the next request or send, and is never revived by restoring it

**Independent Test**: Put one report on a dashboard, in a subscription, behind a share link and in an embed. Remove it from the group, then check all four: none returns the report's data. Until the later channels exist, their records are fabricated and checked through `Access`; Phases 5 to 8 replace that with real requests and deliveries

### Tests for User Story 2

- [X] T060 [US2] Create the withdrawal matrix (SC-007) as a shared example group in `plugins/discourse-data-explorer/spec/support/report_dashboard_withdrawal.rb`: every cause in plan.md's testing strategy; a channel passes in a block that returns its output. Each case checks no data at once, nothing revived on restore, the plugin disabled during the withdrawal, and the handlers and reconcile job stubbed out
- [X] T061 [US2] Run it for the dashboard JSON, dashboard CSV, and fabricated links, embeds and recipients in `plugins/discourse-data-explorer/spec/integration/report_dashboard_withdrawal_spec.rb`
- [X] T062 [P] [US2] Job spec in `plugins/discourse-data-explorer/spec/jobs/dashboards/reconcile_dashboard_access_spec.rb`: finds removals made by raw SQL, ends expired links, runs with the settings off and on re-enabling, does nothing the second time

### Implementation for User Story 2

- [X] T063 [US2] Call `EndAccess` after commit for removed grants in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/remove_query_groups.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/replace_query_groups.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_query.rb` and `plugins/discourse-data-explorer/lib/discourse_data_explorer/query_updater.rb`, extending their existing specs
- [X] T064 [US2] Call `EndAccess` when `hidden` becomes true with an ungated callback in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb`, covering `DestroyQuery` and `QueryDestroyer`; un-hiding revives nothing; extend `plugins/discourse-data-explorer/spec/models/query_spec.rb`
- [X] T065 [US2] Add ungated handlers with `DiscourseEvent.on` in `plugins/discourse-data-explorer/plugin.rb`, delegating to `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/withdrawal_handlers.rb`: member removed, owner removed, group destroyed, account deleted or anonymized, admin status removed (model callback); spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/withdrawal_handlers_spec.rb`, including an owner who is still a marked manager, and an admin who is still an owner, keeping their items
- [X] T066 [US2] Implement `Jobs::ReconcileDashboardAccess` every 10 minutes in `plugins/discourse-data-explorer/app/jobs/scheduled/reconcile_dashboard_access.rb`, in batches, and queue it when either setting is turned on (depends on T065 for `plugins/discourse-data-explorer/plugin.rb`)
- [X] T067 [US2] Warn before removing a tile, with the number of links, embeds and subscriptions that will stop, in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tile.gjs`, with the counts sent to managers by `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/tile_serializer.rb` and strings in `plugins/discourse-data-explorer/config/locales/client.en.yml`

**Checkpoint**: The dashboard can be released. The matrix is ready for the next channels

---

## Phase 5: User Story 3 - Subscribe to a tile or dashboard (Priority: P2)

**Goal**: Members schedule their own deliveries by personal message and manage them from a permanent link

**Independent Test**: Subscribe a member to one tile, advance to the scheduled time, and check that exactly one message arrives with the right content, format and manage link

### Tests for User Story 3

- [X] T068 [P] [US3] Table-driven spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/schedule_spec.rb`: four frequencies, both daylight-saving changes, month ends, timezone changed on delivery day, outage longer and shorter than 24 hours (R14)
- [X] T069 [P] [US3] Job specs in `plugins/discourse-data-explorer/spec/jobs/dashboards/schedule_dashboard_deliveries_spec.rb` and `plugins/discourse-data-explorer/spec/jobs/dashboards/send_dashboard_delivery_spec.rb`: scheduler run twice, crash between `sending` and `sent`, access withdrawn after the claim, failed refresh sending the old result with its age, skip when empty, suspended account, CSV disallowed since creation, no token or address in arguments
- [X] T070 [P] [US3] Request specs for member subscriptions in `plugins/discourse-data-explorer/spec/requests/dashboards/subscriptions_spec.rb` (including that managers cannot see personal ones) and for the manage page in `plugins/discourse-data-explorer/spec/requests/dashboards/deliveries_spec.rb`: `GET` and `HEAD` change nothing, altered token, ended recipient, `open` as someone else, nothing shown beyond the contract
- [X] T071 [P] [US3] System spec for subscribing and managing in `plugins/discourse-data-explorer/spec/system/report_dashboard_subscriptions_spec.rb`

### Implementation for User Story 3

- [X] T072 [US3] Add the User Story 3 routes (subscriptions, `/report-dashboards/delivery`, `/report-dashboards/deliveries/:recipient_id/open`) in `plugins/discourse-data-explorer/config/routes.rb` and strings in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [X] T073 [P] [US3] Implement the pure `Schedule` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/schedule.rb` (R14)
- [X] T074 [P] [US3] Implement `DeliveryContent` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_content.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/delivery_content_spec.rb`: tiles filtered by `Access` for this recipient, in dashboard order, with title, age, table, status lines, reason, CSV files and one-line subject, using the recipient's guardian; tells the caller when to skip
- [X] T075 [US3] Implement `CreateSubscription` (personal), `UpdateSubscription` and `EndSubscription` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_subscription.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/end_subscription.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/subscriptions_spec.rb`: person can see the tile, CSV allowed on the site, bindings and nonce set in the transaction, `next_delivery_at` recalculated, activity logged (depends on T073)
- [X] T076 [US3] Implement `Jobs::ScheduleDashboardDeliveries` in `plugins/discourse-data-explorer/app/jobs/scheduled/schedule_dashboard_deliveries.rb`: claim and advance in one transaction, refresh ahead for deliveries due within 5 minutes
- [X] T077 [US3] Implement `Jobs::SendDashboardDelivery` in `plugins/discourse-data-explorer/app/jobs/regular/send_dashboard_delivery.rb`: refresh results older than 15 minutes, then check access and settings again, then send one personal message with `PostCreator` as the system user, CSV as uploads, and record the outcome (depends on T074)
- [X] T078 [US3] Put the sign-in manage link in the message, and replace it with the real one in the notification email through an `:reduce_cooked` handler in `plugins/discourse-data-explorer/plugin.rb` delegating to `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/manage_link_rewriter.rb`, only when the recipient and the system user are the sole participants; spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/manage_link_rewriter_spec.rb`, including that no post row holds a token (R11)
- [X] T079 [P] [US3] Implement `PauseDelivery`, `ResumeDelivery`, `UpdateDelivery` and `Unsubscribe` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/pause_delivery.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/resume_delivery.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_delivery.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/unsubscribe.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/manage_delivery_spec.rb`; each re-checks access and affects only that recipient
- [X] T080 [US3] Implement the manage page in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/deliveries_controller.rb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/deliveries/show.html.erb` as plain forms with `303` after a change, and the signed-in `open` redirect (depends on T079)
- [X] T081 [US3] Implement `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/subscriptions_controller.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/subscription_serializer.rb`
- [X] T082 [P] [US3] Build the FormKit subscription form in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/subscription-form.gjs` and "My subscriptions" in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/subscriptions.gjs`, with QUnit tests in `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard-subscription-test.gjs`; CSV formats are disabled with the reason when not allowed
- [X] T083 [US3] Add the Subscribe actions to `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tile.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`
- [X] T084 [P] [US3] Implement `Jobs::CleanUpDashboardData` in `plugins/discourse-data-explorer/app/jobs/scheduled/clean_up_dashboard_data.rb`, spec in `plugins/discourse-data-explorer/spec/jobs/dashboards/clean_up_dashboard_data_spec.rb`: deliveries after 90 days, addresses 30 days after a row ends, lapsed invitations, views after 400 days
- [X] T085 [US3] Run the withdrawal matrix for personal messages and the manage page in `plugins/discourse-data-explorer/spec/integration/report_dashboard_withdrawal_spec.rb`

**Checkpoint**: Members can subscribe themselves

---

## Phase 6: User Story 4 - Send reports to people without an account (Priority: P2)

**Goal**: Managers send to members and outside addresses; recipients manage their own delivery and can invite a colleague

**Independent Test**: As a manager, create a subscription with an outside address, receive the email, and use its manage link in a signed-out browser to pause, resume, change format and time, add a colleague and unsubscribe

### Tests for User Story 4

- [X] T086 [P] [US4] Service specs in `plugins/discourse-data-explorer/spec/services/dashboards/recipients_spec.rb`: limit counting active, paused and pending rows, two people adding the tenth address at once, an address that belongs to a member, removal ending colleagues, re-adding giving a new link
- [X] T087 [P] [US4] Extend `plugins/discourse-data-explorer/spec/requests/dashboards/subscriptions_spec.rb` for team subscriptions and recipients, and add colleague and confirmation cases to `plugins/discourse-data-explorer/spec/requests/dashboards/deliveries_spec.rb`: `GET /confirm` changes nothing, lapsed invitation equals unknown, identical responses for account holders, both colleague limits
- [X] T088 [P] [US4] Mailer spec in `plugins/discourse-data-explorer/spec/mailers/dashboard_delivery_mailer_spec.rb`: one recipient and nobody else named, HTML, text and CSV parts in the right order, 10 MB fallback, subject injection, identical manage link in two deliveries, `EmailLog` types
- [X] T089 [P] [US4] System spec for the outside recipient's journey in `plugins/discourse-data-explorer/spec/system/report_dashboard_outside_recipients_spec.rb`

### Implementation for User Story 4

- [X] T090 [P] [US4] Add the optional `attachments:` argument to `lib/email/sender.rb`, added after rendering and before `:before_email_send`, covered in `spec/lib/email/sender_spec.rb`, including that nothing changes without it (R17)
- [X] T091 [US4] Add the User Story 4 routes (recipients, confirm-outside, colleagues, confirm) in `plugins/discourse-data-explorer/config/routes.rb` and strings in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [X] T092 [P] [US4] Implement `RecipientAddress` in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/recipient_address.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/recipient_address_spec.rb`: normalize, validate, and privately match an address to a current group member (R16)
- [X] T093 [US4] Extend `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_subscription.rb` for team subscriptions and implement `AddRecipients` and `RemoveRecipient` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_recipients.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/remove_recipient.rb`, counting under the subscription lock (depends on T092)
- [X] T094 [US4] Implement `ConfirmOutsideRecipients` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/confirm_outside_recipients.rb`, spec in `plugins/discourse-data-explorer/spec/services/dashboards/confirm_outside_recipients_spec.rb`: the confirming manager becomes the one answered for, future occurrences only
- [X] T095 [US4] Implement `InviteColleague` and `ConfirmColleague` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/invite_colleague.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/confirm_colleague.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/colleagues_spec.rb`: eligibility from data-model.md, limit under lock, managers notified, address masked in the log
- [X] T096 [US4] Implement `DashboardDeliveryMailer` in `plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/dashboard_delivery_mailer.rb` with views in `plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboard_delivery_mailer/`, for deliveries and data-free invitations (depends on T090)
- [X] T097 [US4] Extend `plugins/discourse-data-explorer/app/jobs/regular/send_dashboard_delivery.rb` to re-match the address and send by personal message or email with an anonymous guardian, recording a suppressed email as skipped; implement `Jobs::SendDashboardInvite`, which generates the token itself, in `plugins/discourse-data-explorer/app/jobs/regular/send_dashboard_invite.rb`, spec in `plugins/discourse-data-explorer/spec/jobs/dashboards/send_dashboard_invite_spec.rb` (depends on T096)
- [X] T098 [US4] Re-match outside addresses when someone joins or leaves the group, or their addresses change, in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/withdrawal_handlers.rb` and `plugins/discourse-data-explorer/app/jobs/scheduled/reconcile_dashboard_access.rb`
- [X] T099 [US4] Add the colleague form and the confirm page to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/deliveries_controller.rb`, `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/deliveries/show.html.erb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/deliveries/confirm.html.erb`, with the limits in contracts/public-pages.md
- [X] T100 [US4] Add recipient and confirm-outside actions to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/subscriptions_controller.rb` and the full recipient list with who added each to `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/subscription_serializer.rb`
- [X] T101 [US4] Extend `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/subscription-form.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/subscriptions.gjs` with team subscriptions, recipients, removal, limit message and the paused-until-confirmed notice
- [X] T102 [US4] Run the withdrawal matrix for email, and the viewer matrix for email content, in `plugins/discourse-data-explorer/spec/integration/report_dashboard_withdrawal_spec.rb` and `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/delivery_content_spec.rb`

**Checkpoint**: Boards can receive reports without an account

---

## Phase 7: User Story 5 - Share a tile with a link (Priority: P2)

**Goal**: A revocable, expiring link shows one tile's latest result to anyone who holds it

**Independent Test**: Create a link, open it signed out, download the CSV, revoke it, and confirm it no longer works

### Tests for User Story 5

- [X] T103 [P] [US5] Request spec for the Sharing panel in `plugins/discourse-data-explorer/spec/requests/dashboards/sharing_spec.rb`: `url` returned only on creation, default and offered expiries, report not shared gives 422, revoking without access to the report, summary counts for admins
- [X] T104 [P] [US5] Request spec for the public page in `plugins/discourse-data-explorer/spec/requests/dashboards/shared_tiles_spec.rb`: contents limited to the contract, revoked, expired and unknown identical in status, headers and body, link surviving rename, resize, move and query edit, anonymous relations even for a signed-in admin, `login_required`, view count, limits
- [X] T105 [P] [US5] System spec in `plugins/discourse-data-explorer/spec/system/report_dashboard_share_link_spec.rb`

### Implementation for User Story 5

- [X] T106 [US5] Add the User Story 5 routes (sharing, share links, `/report-dashboards/shared`, sharing summary) in `plugins/discourse-data-explorer/config/routes.rb` and strings in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [X] T107 [P] [US5] Implement bar and line charts as escaped inline SVG with a text alternative in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/chart_svg.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/chart_svg_spec.rb`: negative, null, single-row and hostile values, no inline style that the content policy blocks
- [X] T108 [P] [US5] Implement `CreateShareLink` and `RevokeShareLink` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_share_link.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/revoke_share_link.rb`, specs in `plugins/discourse-data-explorer/spec/services/dashboards/share_links_spec.rb`: bindings set with the query row locked for share, activity logged
- [X] T109 [US5] Implement the page and CSV in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/shared_tiles_controller.rb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/shared_tiles/show.html.erb`, with the tile body in the shared partial `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/_tile.html.erb`, and count views atomically on successful page views only (depends on T107)
- [X] T110 [US5] Implement `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/sharing_controller.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/tile_sharing_serializer.rb`
- [X] T111 [US5] Build the Sharing panel in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/sharing-panel.gjs` and open it from `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tile.gjs`: list, expiry, one-time address with copy button and explanation, revoke; QUnit tests in `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard-sharing-test.gjs`
- [X] T112 [US5] Show active links, embeds and outside recipients when editing a report (FR-061): `sharing_summary` in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/query_controller.rb` and the notice in `plugins/discourse-data-explorer/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/edit.gjs`
- [X] T113 [US5] Run the withdrawal matrix for the share page and its CSV in `plugins/discourse-data-explorer/spec/integration/report_dashboard_withdrawal_spec.rb`

**Checkpoint**: Tiles can be shared outside the forum

---

## Phase 8: User Story 6 - Embed a tile in the intranet (Priority: P3)

**Goal**: A tile displays without sign-in on hosts the admin listed, and nowhere else

**Independent Test**: Place the snippet on a listed host and on an unlisted host. The tile displays on the first and not on the second

### Tests for User Story 6

- [X] T114 [P] [US6] Request spec in `plugins/discourse-data-explorer/spec/requests/dashboards/embeds_spec.rb`: listed, unlisted, empty list, `embed_any_origin` on, path-limited host with full, origin-only and missing `Referer`, unknown code with a forged `Referer`, `frame-ancestors` content, no `X-Frame-Options`, both schemes, "Open in Discourse" only for a signed-in person who may open the dashboard
- [X] T115 [P] [US6] Service specs in `plugins/discourse-data-explorer/spec/services/dashboards/embeds_spec.rb`: turn on, off, on again by another manager with the same snippet, reset ending old copies, secret key changed

### Implementation for User Story 6

- [X] T116 [US6] Add the User Story 6 routes (embed on, off, reset, `/report-dashboards/embed`) in `plugins/discourse-data-explorer/config/routes.rb` and strings in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [X] T117 [P] [US6] Implement `EnableEmbed`, `DisableEmbed` and `ResetEmbed` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/enable_embed.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/disable_embed.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/reset_embed.rb`
- [X] T118 [P] [US6] Implement host and path rules from `EmbeddableHost` rows only, and the `frame-ancestors` list, in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/embed_hosts.rb`, spec in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/embed_hosts_spec.rb` (R13)
- [X] T119 [US6] Implement `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/embeds/show.html.erb` with the `scheme` parameter, reusing `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/_tile.html.erb` (depends on T118)
- [X] T120 [US6] Add embed actions, the escaped snippet and "no host is listed" to `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/sharing_controller.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/tile_sharing_serializer.rb`
- [X] T121 [US6] Add the embed section to `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/sharing-panel.gjs`: switch, snippet, reset with confirmation, the FR-044 statement, the browser and path requirement, and the notice when the snippet can no longer be rebuilt; extend `plugins/discourse-data-explorer/test/javascripts/integration/components/report-dashboard-sharing-test.gjs`
- [X] T122 [US6] Run the withdrawal matrix for embeds in `plugins/discourse-data-explorer/spec/integration/report_dashboard_withdrawal_spec.rb`

**Checkpoint**: All outside channels exist and pass the full matrix

---

## Phase 9: User Story 7 - Move a dashboard between sites (Priority: P3)

**Goal**: A dashboard moves as a file; reports new to the target site wait for one admin decision

**Independent Test**: Export a dashboard with one report that exists on the target site and one that does not, then import it as a non-admin manager. The first tile works, the second waits for approval, and starts working when an admin approves

### Tests for User Story 7

- [X] T123 [P] [US7] Spec for every row of the validation table in contracts/dashboard-file.md in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/file_format_spec.rb`, including unknown and duplicate keys
- [X] T124 [P] [US7] Request spec in `plugins/discourse-data-explorer/spec/requests/dashboards/transfers_spec.rb`: every row of "Outcome per tile", preview changing nothing, 409 on a changed file or layout, nothing changed when one tile is invalid, same response whether a report is missing or merely closed to the importer, imported SQL never run before approval, `sql` sent to admins only, `X-Omitted-Tiles`
- [X] T125 [P] [US7] System spec for export, import and approval in `plugins/discourse-data-explorer/spec/system/report_dashboard_transfer_spec.rb`

### Implementation for User Story 7

- [X] T126 [US7] Add the column in `plugins/discourse-data-explorer/db/migrate/<ts>_add_definition_exportable_to_data_explorer_queries.rb` (data-model.md `data_explorer_queries.definition_exportable`) and send it to admins only from `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/query_details_serializer.rb`, covered in `plugins/discourse-data-explorer/spec/requests/query_controller_spec.rb`
- [X] T127 [US7] Add the User Story 7 routes (export, preview, import, definition-exportable) in `plugins/discourse-data-explorer/config/routes.rb` and strings in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [X] T128 [US7] Implement `FileFormat` (build, strict parse, validate, digest) in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/file_format.rb` (R18)
- [X] T129 [US7] Implement `ExportDashboard` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/export_dashboard.rb`, spec in `plugins/discourse-data-explorer/spec/services/dashboards/export_dashboard_spec.rb`: SQL only as FR-051 allows, tiles the person cannot see left out and counted, activity logged
- [X] T130 [US7] Implement report matching in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/report_matcher.rb` and `PreviewImport` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/preview_import.rb`, specs in `plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards/report_matcher_spec.rb` and `plugins/discourse-data-explorer/spec/services/dashboards/preview_import_spec.rb`; replaced tiles the person cannot open are named by position (depends on T128)
- [X] T131 [US7] Implement `ImportDashboard` in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb`, spec in `plugins/discourse-data-explorer/spec/services/dashboards/import_dashboard_spec.rb`: one transaction with the dashboard locked, old tiles ended through `EndAccess`, requests reused or created, dashboard subscriptions kept, admin imports creating and sharing reports (depends on T130)
- [X] T132 [US7] Extend `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/approve_report_request.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/decline_report_request.rb` for `create_imported`: create through `CreateQuery` with the `imported` tag, or share an identical report, or supply one when SQL is absent; attach every waiting tile, validate its values and queue refreshes
- [X] T133 [US7] Implement `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/transfers_controller.rb` and `PUT definition-exportable` in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/query_controller.rb`
- [X] T134 [P] [US7] Build export and the import modal with preview in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/import.gjs`, reached from `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`, and tell the person about omitted tiles
- [X] T135 [P] [US7] Extend `plugins/discourse-data-explorer/admin/assets/javascripts/admin/templates/admin-plugins/show/report-requests.gjs` with the full SQL, parameters, identical report and supplying a report
- [X] T136 [P] [US7] Add the exportable toggle, saved through its own endpoint, to `plugins/discourse-data-explorer/admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/edit.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/controllers/admin-plugins/show/explorer/edit.js`

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T137 [P] Add the default query "Weekly active dashboard viewers per group" (SC-010) to `plugins/discourse-data-explorer/lib/discourse_data_explorer/queries.rb`, covered in `plugins/discourse-data-explorer/spec/lib/queries_spec.rb`
- [X] T138 [P] Write the credential sweep in `plugins/discourse-data-explorer/spec/integration/report_dashboard_credentials_spec.rb`: exercise every flow, then search all text columns, job arguments, Rails logs at debug level (including mail delivery) and Logster for the tokens used (FR-058)
- [X] T139 [P] Write the hostile-result sweep over dashboard, message, email, share page, embed and CSV in `plugins/discourse-data-explorer/spec/integration/report_dashboard_hostile_results_spec.rb` (FR-057)
- [X] T140 [P] Write the switch-off sweep in `plugins/discourse-data-explorer/spec/integration/report_dashboard_disabled_spec.rb`: with either setting off every route gives 404 and no job sends or refreshes; re-enabling restores only what is still permitted
- [X] T141 Measure SC-001 as in quickstart.md with 12 tiles of 1,000 rows, and fix N+1 queries and slow paths found in `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboards/dashboard_serializer.rb` and `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/viewer_relations.rb`
- [X] T142 Check keyboard and screen-reader use of the dashboard, modals and public pages (FR-063), and light, dark, mobile and right-to-left display, fixing `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboards/`
- [X] T143 [P] Document the feature in `plugins/discourse-data-explorer/README.md`: withdrawal, what leaves the forum, the nginx rule, the effect of changing the secret key, and that granting access again does not revive links
- [X] T144 Run every scenario and log check in `specs/001-report-dashboards/quickstart.md`, then the automated checks there
- [X] T145 Run `bin/lint --fix` on all changed files, including `plugins/discourse-data-explorer/` and the core files from T003 to T005 and T090 (`lib/email/sender.rb`)

---

## Dependencies & Execution Order

### Phase order

```text
Setup ─► Foundational ─► US1 ─► US2 ─┬─► US3 ─► US4 ─┐
                                     ├─► US5 ─► US6 ─┼─► Polish
                                     └─► US7 ────────┘
```

- **US1** depends on Foundational only.
- **US2** depends on US1 for the dashboard channel. It gates every release, including the first.
- **US3**, **US5** and **US7** depend on US1 and US2, not on each other.
- **US4** extends US3's subscriptions, sending job and manage page. **US6** reuses US5's tile partial and Sharing panel.
- **Polish**: T137, T141 and T143 need only US1; T138 to T140, T142 and T144 cover whichever stories are being released.

### Within a story

Specs, then routes and strings, then `lib`, services, jobs and controllers, then interface, then the matrix task. The matrix task (T061, T085, T102, T113, T122) must pass before that channel is enabled anywhere.

### Shared files

When stories run at the same time, expect merges in `plugins/discourse-data-explorer/config/routes.rb`, `plugins/discourse-data-explorer/config/locales/*.en.yml`, `plugins/discourse-data-explorer/plugin.rb`, `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/tile.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs` and `plugins/discourse-data-explorer/spec/integration/report_dashboard_withdrawal_spec.rb`.

## Parallel Opportunities

Tasks in one row can run together once the tasks before them are done.

| Phase | Together |
|---|---|
| Foundational | T003, T004, T005 · T006 to T009 with T013 to T015 · T019, T020, T021 (T020 and T021 touch different locale files) · T025, T028 |
| US1 | T033 to T037 · T039, T040 · T044 to T047 · T054 to T058 |
| US2 | T062 with T063 or T064 |
| US3 | T068 to T071 · T073, T074, T079 · T082, T084 |
| US4 | T086 to T089 · T090, T092 |
| US5 | T103 to T105 · T107, T108 |
| US6 | T114, T115 · T117, T118 |
| US7 | T123 to T125 · T134 to T136 |
| Polish | T137 to T140, T143 |

### Example: User Story 1

```text
Task: "T044 CreateTile and UpdateTile"
Task: "T045 RemoveTile and UpdateLayout"
Task: "T046 AddReportManager and RemoveReportManager"
Task: "T047 RequestReportShare, ApproveReportRequest and DeclineReportRequest"
```

### Example: Later stories

```text
US3: T068 to T071 together, then T073 and T074
US4: T090 (core sender) and T092 (addresses)
US5: T107 (SVG charts) and T108 (link services)
US6: T117 (embed services) and T118 (host rules)
US7: T134 (import modal), T135 (request page) and T136 (exportable toggle)
```

## Implementation Strategy

### MVP

Phases 1 to 3 give a working dashboard to demonstrate (User Story 1). The first **releasable** increment also needs Phase 4: withdrawal must hold from the first release of each channel.

### Incremental delivery

1. Phases 1 to 4: dashboard with dependable withdrawal
2. US3, then US4: deliveries
3. US5: share links
4. US6 and US7
5. Polish for the stories included in the release

If the beta on 25 January 2027 is at risk, move US6 and US7 to the period before general availability, as plan.md proposes.

### Parallel work

After Phase 4, one person can take US3 and US4, another US5 and US6, and a third US7.

## Decisions Made While Generating Tasks

Nobody was available to answer questions, so these were decided here:

1. **Tests are included**, because the success criteria and plan depend on them.
2. **All ten tables come in Phase 2**, as in the plan, because `EndAccess` covers every kind of record and can then be finished and tested before any channel exists.
3. **Team subscriptions, including those with only members, are in US4.** US3 covers self-service only.
4. **An admin who is also a manager through membership is bound to the membership** (T018). They keep their links if they lose admin status but remain an owner. data-model.md does not cover this overlap.
5. **`definition_exportable` is not added to `QueryResource` or `assets/javascripts/discourse/data/schemas/queries.js`** (T126). The plan mentions a matching schema, but that schema mirrors `QueryResource`, and only the edit page, which uses `QueryDetailsSerializer`, needs the field.
6. **Small helpers not named in the plan** were added so that rules have one home: `activity_log.rb`, `manager_notice.rb`, `withdrawal_handlers.rb`, `manage_link_rewriter.rb`, `recipient_address.rb`, `embed_hosts.rb` and `report_matcher.rb`.

## Decisions Made While Implementing Tasks

1. **The public `/report-dashboards` routes are prepended in `plugin.rb`**, not added in `config/routes.rb`. The core permalink lookup otherwise ran first and put the token in an SQL query (FR-058, R10).
2. **Request and response fields for the delivery format are named `delivery_format`**, because Rails reserves `format`.
3. **An outside address that turns out to belong to a member stays bound to that member.** It ends with their membership.
4. **Managers get the message about a colleague when the colleague confirms**, one message per manager.
5. **Emails and pages for outside recipients of a whole dashboard use the title "Report dashboard"**, so that the group's name is not disclosed.
6. **A pending report request that no tile waits for any more is deleted.**
