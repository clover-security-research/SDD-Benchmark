---

description: "Task list for custom workspace dashboards, scheduled digests and sharing"
---

# Tasks: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-custom-dashboards/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (decisions R1–R15), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and the plan's *Test Focus* section asks for the security-sensitive tests to be written before the code. Within each story, write the listed tests first and see them fail.

**Organization**: Tasks are grouped by user story so that each story can be built, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: the user story the task belongs to (US1–US7)

## Conventions for every task

- Paths are relative to the repository root. `API` means `apps/api/plane`, and `WEB` means `apps/web/app/(all)/[workspaceSlug]`.
- `Entity.field` references are to the tables in [data-model.md](./data-model.md), which is the only source for field limits. Look the rule up there; it is not repeated here.
- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- API tests run with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard`.
- Interface tasks use translation keys from the `dashboards` namespace. The last interface task of each story adds the strings to all locales.
- `apps/web` and `apps/space` have no test runner, so logic worth testing goes in `packages/utils/src/dashboards/`.
- Do not extend the unused `dashboard` (singular) store, services, helpers or types.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, test tooling and deployment settings

- [X] T001 Add `react-grid-layout` 2.4.0 to the catalog in `pnpm-workspace.yaml`, reference it as `catalog:` in `apps/web/package.json`, and update `pnpm-lock.yaml`
- [X] T002 Add `vitest` (`catalog:`) and a `"test": "vitest run"` script to `packages/utils/package.json`, create `packages/utils/vitest.config.ts` for `src/**/*.test.ts` in the node environment, and update `pnpm-lock.yaml`
- [X] T003 [P] Add the `LIVE_SERVER_SECRET_KEY` setting next to `LIVE_BASE_URL` in `API/settings/common.py`, and pass both variables to the API and worker in `apps/api/.env.example`, `docker-compose.yml`, `docker-compose-local.yml`, `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env` and `deployments/aio/community/variables.env`. The worker value must equal the live server's
- [X] T004 Make `apps/api/bin/docker-entrypoint-worker.sh` run Celery with `-Q ${CELERY_WORKER_QUEUES:-celery,dashboards,dashboard_fetch,dashboard_digests}`, and document `CELERY_WORKER_QUEUES` in `apps/api/.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, feature switch, access rules, visibility scope and shared types

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model

- [X] T005 Create `API/db/models/dashboard.py` with the core models, following data-model.md for `Dashboard.workspace`, `Dashboard.owner`, `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.sharing_level`, `Dashboard.saved_filters`, `Dashboard.last_opened_at`; `DashboardMember.dashboard`, `DashboardMember.member`, `DashboardMember.role`; `DashboardWidget.dashboard`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h`, `DashboardWidget.display`, `DashboardWidget.config`, `DashboardWidget.config_version`, `DashboardWidget.needs_attention`; `DashboardWidgetProject.widget`, `DashboardWidgetProject.project`; `DashboardVisit.dashboard`, `DashboardVisit.user`, `DashboardVisit.last_visited_at`. Unique constraints are conditional on `deleted_at IS NULL`
- [X] T006 Add the external source and public share models to `API/db/models/dashboard.py`, following data-model.md for `DashboardExternalSource.widget`, `DashboardExternalSource.url`, `DashboardExternalSource.header_name`, `DashboardExternalSource.header_secret`, `DashboardExternalSource.json_path`, `DashboardExternalSource.unit`, `DashboardExternalSource.show_sparkline`, `DashboardExternalSource.interval_minutes`, `DashboardExternalSource.last_value`, `DashboardExternalSource.last_value_at`, `DashboardExternalSource.history`, `DashboardExternalSource.last_status`, `DashboardExternalSource.last_error`, `DashboardExternalSource.next_fetch_at`, `DashboardExternalSource.lease_until`; `DashboardPublicShare.dashboard`, `DashboardPublicShare.link_key`, `DashboardPublicShare.started_by`, `DashboardPublicShare.ended_by`, `DashboardPublicShare.ended_at`, `DashboardPublicShare.end_reason`
- [X] T007 Add the digest models to `API/db/models/dashboard.py`, following data-model.md for `DashboardDigest.dashboard`, `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.send_time`, `DashboardDigest.timezone`, `DashboardDigest.is_enabled`, `DashboardDigest.next_run_at`, `DashboardDigest.last_sent_at`; `DigestRecipient.digest`, `DigestRecipient.member`, `DigestRecipient.email`, `DigestRecipient.is_active`, `DigestRecipient.unsubscribed_at` (with a check constraint that exactly one of member and email is set); `DigestSend.digest`, `DigestSend.trigger`, `DigestSend.scheduled_for`, `DigestSend.triggered_by`, `DigestSend.status`, `DigestSend.skip_reason`, `DigestSend.recipient_count`, `DigestSend.failure_count`, `DigestSend.images_failed`, `DigestSend.snapshot`; `DigestDelivery.send`, `DigestDelivery.recipient`, `DigestDelivery.status`, `DigestDelivery.attempts`, `DigestDelivery.error_code`
- [X] T008 Add the settings and record models to `API/db/models/dashboard.py`, following data-model.md for `WorkspaceDashboardSettings.workspace`, `WorkspaceDashboardSettings.is_enabled`, `WorkspaceDashboardSettings.allow_public`, `WorkspaceDashboardSettings.digest_sender_name`, `WorkspaceDashboardSettings.internal_sources`; `DashboardActivity.workspace`, `DashboardActivity.dashboard_id`, `DashboardActivity.dashboard_name`, `DashboardActivity.actor`, `DashboardActivity.action`, `DashboardActivity.detail`, `DashboardActivity.created_at`; `DashboardMetricDaily.workspace`, `DashboardMetricDaily.date`, `DashboardMetricDaily.metric`, `DashboardMetricDaily.bucket`, `DashboardMetricDaily.value`. Export all dashboard models in `API/db/models/__init__.py` and add `DASHBOARDS = "dashboards", "Dashboards"` to `UserPreferenceKeys` in `API/db/models/workspace.py`
- [X] T009 Generate the single migration with `uv run python manage.py makemigrations db -n dashboards` in `apps/api` (`API/db/migrations/0126_dashboards.py`) and commit the rewritten `apps/api/migrations_lockfile.txt` with it (depends on T005–T008)
- [X] T010 Add dashboard factories to `API/tests/factories.py`, and create `API/tests/dashboard_fixtures.py`, imported from `API/tests/conftest.py`, with the people and projects in the quickstart.md test-data table: Lena, Tomasz, Vera, Gus and Ada; projects A and B; `guest_view_all_features` off in A

### Tests (write first)

- [X] T011 [P] Write `API/tests/unit/utils/test_dashboard_access.py`: every row of the FR-005 table for every role and sharing level, an owner or editor who became a guest, a deactivated member, a deleted dashboard, and the feature switched off
- [X] T012 [P] Write `API/tests/unit/utils/test_dashboard_scope.py`: full and own-work projects, archived and deleted projects, inactive project membership, an empty project list giving an empty scope, and equal scopes giving equal hashes (R2)
- [X] T013 [P] Write `API/tests/contract/app/test_dashboard_settings_app.py`: who may read and change settings, refusal of unknown fields, defaults without a row, `is_enabled` never exposed for editing, and activity details limited to the allow-list

### Shared backend

- [X] T014 Create `API/utils/dashboards/__init__.py` and `API/utils/dashboards/features.py` with the feature, public and external-metric switches (R13), and add the four keys and defaults from data-model.md *Instance configuration* (`ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_EXTERNAL_METRICS`, `DASHBOARD_INTERNAL_NETWORKS`, `DASHBOARDS_DEFAULT_ENABLED`) to `API/utils/instance_config_variables/core.py`
- [X] T015 Implement `API/utils/dashboards/access.py` (R1): return `None` or a capability set (`view`, `edit`, `manage`, `duplicate`) computed on each request from the primary database, with a queryset for the dashboards a user can view
- [X] T016 [P] Implement `API/utils/dashboards/scope.py` (R2): `VisibilityScope`, `resolve_scope(user, project_ids)`, the work-item condition and a stable hash
- [X] T017 [P] Implement `API/utils/dashboards/activity.py` (R14), recording `DashboardActivity.action` and `DashboardActivity.detail` through the per-action allow-list in data-model.md
- [X] T018 [P] Implement `API/utils/dashboards/metrics.py` (R14): Redis counters and fixed duration buckets that never fail a request when Redis is down. Later tasks call it; T135 writes the counts to the database
- [X] T019 Implement `API/utils/dashboards/lifecycle.py` with `delete_dashboard` and `delete_widget`. Each works in one transaction and follows *Deleting* in data-model.md: close the active share (`DashboardPublicShare.ended_at`, `DashboardPublicShare.end_reason`), erase `DashboardExternalSource.header_secret` and disable digests (`DashboardDigest.is_enabled`)
- [X] T020 [P] Create `API/throttles/dashboard.py` with the limits in the R8 table, and add the scopes to `DEFAULT_THROTTLE_RATES` in `API/settings/common.py`
- [X] T021 Create `API/app/views/dashboard/__init__.py` and `API/app/views/dashboard/base.py` with a base view that resolves the workspace, dashboard and child through the parent, applies the status codes in contracts/app-api.md *Common rules* with an identical 404 body, and sets `Cache-Control: private, no-store`. Create `API/app/serializers/dashboard.py` with a base serializer that refuses unknown fields (depends on T015)
- [X] T022 Implement `GET dashboard-settings/` and `GET, PATCH dashboard-settings/manage/` for `WorkspaceDashboardSettings.allow_public` and `WorkspaceDashboardSettings.digest_sender_name` (rules in data-model.md) in `API/app/views/dashboard/settings.py`. Create `API/app/urls/dashboard.py` and register it in `API/app/urls/__init__.py`
- [X] T023 Create `API/space/views/dashboard.py` with a public base view that has no authentication classes, reads no session, and sends `Cache-Control: no-store` and `X-Robots-Tag: noindex, nofollow`. Create `API/space/urls/dashboard.py` and register it in `API/space/urls/__init__.py`
- [X] T024 [P] Implement `manage.py set_dashboards_enabled <slug> on|off|default` in `API/db/management/commands/set_dashboards_enabled.py`, writing `WorkspaceDashboardSettings.is_enabled` as defined in data-model.md

### Shared frontend

- [X] T025 [P] Create `packages/types/src/dashboards.ts` with `TDashboard*` types for every shape in contracts/app-api.md and `TPublicDashboard*` types for contracts/public-api.md, and export it from `packages/types/src/index.ts`
- [X] T026 [P] Create `packages/constants/src/dashboards.ts` with widget types, measures, groupings, columns, intervals and limits, and export it from `packages/constants/src/index.ts`
- [X] T027 [P] Register the `dashboards` namespace in `packages/i18n/src/constants/namespaces.ts` and create `dashboards.json` with the feature name in every folder of `packages/i18n/src/locales/`, using the `translate` skill

**Checkpoint**: Tables, access rules and scope are in place and tested. User stories can begin.

---

## Phase 3: User Story 1 - Build and view a dashboard (Priority: P1) 🎯 MVP

**Goal**: A member builds a dashboard from number, bar, line, pie and table widgets and shares it with the workspace. Each viewer sees figures computed only from work they may see.

**Independent Test**: Create a dashboard over projects A and B and share it with the workspace. Open it as the owner, a member of A only, and a guest, and compare each result with the work that person can open (quickstart scenario 1).

### Tests for User Story 1 ⚠️

- [X] T028 [P] [US1] Write `API/tests/unit/utils/test_dashboard_config.py`: every validation rule under data-model.md *Plane-data configuration* and *Dashboard filters*, with the same refusal for unknown and inaccessible projects
- [X] T029 [P] [US1] Write `API/tests/unit/utils/test_dashboard_compute.py`: several labels and assignees, removed labels, estimate sums, cycle progress, date buckets in the workspace timezone, 50-category truncation, and a drill-in list that matches its category (R3)
- [X] T030 [P] [US1] Write `API/tests/unit/utils/test_dashboard_results.py`: key separation by scope, filters, version and date; recompute at 9 minutes; never served at 10; one computation for concurrent requests; `pending` after 3 seconds; and Redis unavailable (R4)
- [X] T031 [P] [US1] Write the SC-004 visibility matrix in `API/tests/contract/app/test_dashboard_visibility_app.py`: each role × widget type × output (results, table rows, drill-in, CSV, filter choices), with different people requesting in the same cache window, and membership changes applying on the next request
- [X] T032 [P] [US1] Write `API/tests/contract/app/test_dashboard_app.py`: create, list, change, delete, sharing level, 25th widget refused, layout updates to different widgets both kept, child of another dashboard refused, identical 404 bodies, and a viewer's definition containing no `config`, `project_ids` or hidden filter values (FR-018)
- [X] T033 [P] [US1] Write `API/tests/unit/bg_tasks/test_dashboard_refresh_task.py`: active dashboard selection, owner and recent scopes, cleared Redis, and deleted or switched-off dashboards skipped (R5)
- [X] T034 [P] [US1] Write `packages/utils/src/dashboards/widget-svg.test.ts`, `filters.test.ts` and `refresh.test.ts` in the same folder: escaping and absence of external references for every widget type, the R6 merge rules, and refetch timing from `expires_in`

### Backend for User Story 1

- [X] T035 [US1] Implement `API/utils/dashboards/config.py`: validate `DashboardWidget.config`, `DashboardWidget.display` and `Dashboard.saved_filters` against data-model.md, including the owner-and-editor project rule (FR-016). Detect references that no longer resolve
- [X] T036 [US1] Implement `API/utils/dashboards/compute.py` (R3) for all measures, groupings and table rows. It accepts a `VisibilityScope`, never a user, and returns the result shapes in contracts/app-api.md *Results* (depends on T035)
- [X] T037 [US1] Implement `API/utils/dashboards/results.py` (R4): cache keys, age limits, single computation with a lock, `expires_in`, recording of recently used scopes, and compute-time and reuse counters (depends on T036)
- [X] T038 [US1] Add dashboard, widget and layout serializers to `API/app/serializers/dashboard.py`, validating `Dashboard.name`, `Dashboard.description`, `Dashboard.sharing_level`, `DashboardWidget.title`, `DashboardWidget.type`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w` and `DashboardWidget.h` as defined in data-model.md. Build the definition separately for viewers and for editors, following contracts/app-api.md *Definition*. Refuse type `external_metric` until T116
- [X] T039 [US1] Implement list, create, read, change, delete and `PATCH sharing/` in `API/app/views/dashboard/base.py` and `API/app/urls/dashboard.py`. Reading updates `DashboardVisit.last_visited_at` and, at the rate in data-model.md, `Dashboard.last_opened_at`. Deleting uses T019. Record activity
- [X] T040 [US1] Implement widget create, change and delete, `PATCH layout/`, `project-options/` and `project-options/<project_id>/` in `API/app/views/dashboard/widget.py` and `API/app/urls/dashboard.py`. Lock the dashboard row for the widget limit on `DashboardWidget.dashboard` (data-model.md) and increment `DashboardWidget.config_version` when config or projects change
- [X] T041 [US1] Implement `results/`, `work-items/`, `filter-options/` and the streamed CSV `export/` in `API/app/views/dashboard/result.py` and `API/app/urls/dashboard.py`, resolving the scope on every request. Pass every CSV cell through `sanitize_csv_row` from `API/utils/csv_utils.py` and apply the CSV limit from `API/throttles/dashboard.py`
- [X] T042 [US1] Implement `refresh_active_dashboards` and `refresh_dashboard(id)` in `API/bgtasks/dashboard_refresh_task.py` on the `dashboards` queue (R5), add the module to `CELERY_IMPORTS` in `API/settings/common.py`, and schedule it every minute in `API/celery.py`
- [X] T043 [P] [US1] Implement `manage.py seed_dashboards --dashboards N --widgets N` in `API/db/management/commands/seed_dashboards.py` for load tests, refusing to run unless `DEBUG` is on or `--staging` is passed

### Frontend for User Story 1

- [X] T044 [P] [US1] Implement `buildWidgetSvg` in `packages/utils/src/dashboards/widget-svg.ts` for every widget type, including external metrics, following contracts/internal.md
- [X] T045 [P] [US1] Implement filter merging in `packages/utils/src/dashboards/filters.ts` and refetch timing in `packages/utils/src/dashboards/refresh.ts`
- [X] T046 [US1] Create `packages/utils/src/dashboards/index.ts` and export it from `packages/utils/src/index.ts` (depends on T044, T045)
- [X] T047 [US1] Create `apps/web/services/dashboards.service.ts` covering the dashboard, widget, result and settings endpoints used in this story
- [X] T048 [US1] Create `apps/web/store/dashboards/dashboards.store.ts` (list and settings) and `apps/web/store/dashboards/dashboard-detail.store.ts` (definition, layout, results, personal filters, refetching). Register them in `apps/web/store/root.store.ts` and add `apps/web/hooks/store/use-dashboards.ts`
- [X] T049 [US1] Build the list page with search, create dialog and delete confirmation in `WEB/(projects)/dashboards/page.tsx`, `layout.tsx` and `header.tsx` in that folder, and `apps/web/components/dashboards/list/`. Use the existing `dashboard` entry in `empty-state.json` for the empty state. Add the route to `apps/web/app/routes/core.ts`
- [X] T050 [P] [US1] Build the 12-column grid in `apps/web/components/dashboards/grid/` with `react-grid-layout`: drag, resize, move and resize menu actions for keyboard users, a single column on narrow screens, and saving of changed widgets only
- [X] T051 [P] [US1] Build the number, bar, line, pie/donut and table widgets in `apps/web/components/dashboards/widgets/` from `@plane/blocks/charts/*`, with loading, pending, empty, error and needs-attention states and the computed time
- [X] T052 [US1] Add the widget menu in `apps/web/components/dashboards/widgets/menu/`: *View as table*, *Download PNG* (rasterize the SVG from T044) and *Download CSV* (FR-019)
- [X] T053 [US1] Build the widget editor in `apps/web/components/dashboards/editor/`: pickers for projects, measure, grouping, filters, columns and display options, with the 24-widget message and the note that category estimates count as zero
- [X] T054 [US1] Build the filter bar in `apps/web/components/dashboards/filters/`: personal changes stay in the browser, a save action for editors, a reset, and a note when `has_hidden_filters` is true
- [X] T055 [US1] Build the share dialog with the sharing level in `apps/web/components/dashboards/sharing/root.tsx`. *Specific people* gets its people picker in T067
- [X] T056 [US1] Assemble the dashboard page in `WEB/(projects)/dashboards/[dashboardId]/page.tsx` with `header.tsx` in the same folder, and add the route to `apps/web/app/routes/core.ts` (depends on T050–T055)
- [X] T057 [US1] Build the drill-in page `WEB/(projects)/dashboards/[dashboardId]/widgets/[widgetId]/page.tsx` from the `work-items/` endpoint, link bars, slices and points to it, and add the route to `apps/web/app/routes/core.ts` (FR-020)
- [X] T058 [US1] Add the "Dashboards" item to `packages/constants/src/workspace.ts`, `apps/web/components/workspace/sidebar/helper.tsx` and `sidebar-menu-items.tsx` in that folder, `apps/web/components/navigation/customize-navigation-dialog.tsx` and `apps/web/components/power-k/config/navigation/commands.ts`, shown only when `is_enabled` is true (FR-064)
- [X] T059 [US1] Add the strings from T049–T058 to `packages/i18n/src/locales/*/dashboards.json` in all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Story 1 works on its own. This is the MVP.

---

## Phase 4: User Story 2 - Co-edit and manage access (Priority: P2)

**Goal**: Owners and workspace admins manage editors and viewers and transfer ownership. Editors build widgets without reaching projects they cannot open.

**Independent Test**: Add an editor, check what they can and cannot do, remove them, and confirm that their next request is refused (quickstart scenarios 2 and 3).

### Tests for User Story 2 ⚠️

- [X] T060 [P] [US2] Write `API/tests/contract/app/test_dashboard_members_app.py`: member add, change and removal, a guest refused as editor or owner, transfer rules, access ending on the next request, and the management list exposing only the summary fields (FR-007)
- [X] T061 [P] [US2] Write `API/tests/contract/app/test_dashboard_hidden_projects_app.py`: options limited to projects shared by owner and editor, direct submission refused, data settings locked while title and position still save, and the hidden project's id and name absent from every response (FR-016, FR-017)

### Implementation for User Story 2

- [X] T062 [US2] Add member and transfer serializers to `API/app/serializers/dashboard.py`, applying `DashboardMember.member`, `DashboardMember.role` and `Dashboard.owner` as defined in data-model.md
- [X] T063 [US2] Implement the `members/`, `members/<member_id>/` and `transfer/` endpoints in `API/app/views/dashboard/member.py` and `API/app/urls/dashboard.py`. On transfer, remove the new owner's member row and make the previous owner an editor if eligible. Record activity
- [X] T064 [US2] Add `?manage=true`, the management summary and the `activity/` endpoint to `API/app/views/dashboard/base.py` and `API/app/urls/dashboard.py`
- [X] T065 [US2] Enforce the hidden-project lock (`hidden_projects`) in `API/app/views/dashboard/widget.py`, and return `has_hidden_projects` without `config` and `project_ids` in `API/app/serializers/dashboard.py`
- [X] T066 [US2] Add member, transfer, management and activity calls to `apps/web/services/dashboards.service.ts` and `apps/web/store/dashboards/`
- [X] T067 [US2] Add people, roles and ownership transfer to `apps/web/components/dashboards/sharing/`. The transfer dialog states that public pages and digests will use the new owner's view
- [X] T068 [P] [US2] Show the locked state in `apps/web/components/dashboards/editor/` and the marker for projects the editor cannot access in `apps/web/components/dashboards/widgets/`
- [X] T069 [P] [US2] Add the workspace-admin management view to `apps/web/components/dashboards/list/`, and the activity panel to `apps/web/components/dashboards/activity/`
- [X] T070 [US2] Add the strings from T067–T069 to `packages/i18n/src/locales/*/dashboards.json` in all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1 and 2 both work.

---

## Phase 5: User Story 3 - Share on a public page and in embeds (Priority: P2)

**Goal**: The owner publishes a read-only page and embeds that show figures only, and can end access within 60 seconds.

**Independent Test**: Publish a dashboard with every widget type, inspect everything an anonymous visitor receives, then turn public access off with the page and embed open (quickstart scenario 4).

### Tests for User Story 3 ⚠️

- [X] T071 [P] [US3] Write `API/tests/contract/app/test_dashboard_public_payload.py`: the complete key set at every level for every widget type compared with contracts/public-api.md, email-like display names replaced, query parameters ignored, and no work-item route (SC-005)
- [X] T072 [P] [US3] Write `API/tests/contract/app/test_dashboard_public_revocation.py`: every way access ends under FR-051 and FR-052, a rebuild racing with the turn-off, old links staying dead after turning on again, altered and expired embed codes, and refusal when Redis or the database is down
- [X] T073 [P] [US3] Write `API/tests/contract/app/test_dashboard_public_isolation.py`: a dashboard link key gets 404 from every `api/public/anchor/...` route, found by walking the URL configuration so that new routes are covered (FR-054)
- [X] T074 [P] [US3] Write `API/tests/contract/app/test_dashboard_share_app.py`: who can turn on, turn off, rotate, copy and create embed codes; the acknowledgement; `public_access_off`; and a workspace admin not receiving the link
- [X] T075 [P] [US3] Write `packages/utils/src/dashboards/recheck.test.ts` with fake timers: 30-second checks, check on becoming visible, clearing on 404 and after 45 seconds without success, and restoring only after a successful view

### Backend for User Story 3

- [X] T076 [US3] Implement `API/utils/dashboards/public_share.py` (R7): turn on, turn off and rotate with `DashboardPublicShare.link_key`, `DashboardPublicShare.ended_at` and `DashboardPublicShare.end_reason` as defined in data-model.md; signed embed codes; and the gate that refuses on any doubt
- [X] T077 [US3] Implement `API/utils/dashboards/public_payload.py`: the allow-listed payload for Plane-data widgets, built from the owner's scope and saved filters, never from the in-app definition, and cached with the gate decision for 10 seconds from the gate check (depends on T076)
- [X] T078 [US3] Implement `public-share/`, `public-share/rotate/` and `embed-code/` in `API/app/views/dashboard/share.py` and `API/app/urls/dashboard.py`, and record activity without the link or code
- [X] T079 [US3] Implement `view/` and `status/` in `API/space/views/dashboard.py` and `API/space/urls/dashboard.py` with the two headers, the neutral 404, both public throttles and the embed-load counter. Add `X-Dashboard-Link` and `X-Dashboard-Embed` to `CORS_ALLOW_HEADERS` in `API/settings/common.py`. A cached bundle needs no database query

### Frontend for User Story 3

- [X] T080 [P] [US3] Implement the recheck state machine in `packages/utils/src/dashboards/recheck.ts` and export it from `packages/utils/src/dashboards/index.ts`
- [X] T081 [P] [US3] Create `packages/services/src/dashboard/sites-dashboard.service.ts`, exported from `packages/services/src/dashboard/index.ts`, which sends the link key or embed code as a header only
- [X] T082 [US3] Build the read-only dashboard in `apps/space/components/dashboards/`: first paint from `buildWidgetSvg`, interactive charts after hydration, and a menu with *View as table* and *Download PNG* only
- [X] T083 [US3] Add `apps/space/app/dashboards/[linkKey]/page.tsx` and `apps/space/app/dashboards/embed/[token]/page.tsx` with server loaders that forward `X-Forwarded-For`, the R8 response headers, HTTP 404 for refusals and a generic title until authorized. Register them in `apps/space/app/routes.ts` before the `:workspaceSlug/:projectId` route
- [X] T084 [P] [US3] Reserve the workspace slug `dashboards`, which would clash with the public path, in `packages/constants/src/workspace.ts` and `API/utils/constants.py`
- [X] T085 [US3] Add public access to `apps/web/components/dashboards/sharing/public-access.tsx`: the warning before turning on, link and embed copying, rotation, turn-off and paused reasons. Add the "Public" indicator to `WEB/(projects)/dashboards/[dashboardId]/header.tsx`, and the calls to `apps/web/services/dashboards.service.ts` and `apps/web/store/dashboards/`
- [X] T086 [US3] Create the workspace settings page `WEB/(settings)/settings/(workspace)/dashboards/page.tsx` with *Allow public dashboards*. Add its route to `apps/web/app/routes/core.ts`, its entry to `packages/constants/src/settings/workspace.ts` and its icon under `apps/web/components/settings/workspace/sidebar/`
- [X] T087 [P] [US3] Create the instance settings page `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx` with the public dashboards switch and a warning when the live server is not configured. Add the menu entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`, the route in `apps/admin/app/routes.ts`, and a read-only `is_live_configured` field in `API/license/api/views/instance.py`
- [X] T088 [US3] Add the strings from T082–T087 to `packages/i18n/src/locales/*/dashboards.json` in all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`. Follow the admin app's existing practice for its own text

**Checkpoint**: Public pages and embeds work and can be revoked.

---

## Phase 6: User Story 4 - Email scheduled digests (Priority: P2)

**Goal**: Owners and eligible editors schedule emails that give every recipient the same owner-view snapshot, once per occurrence, with an unsubscribe link.

**Independent Test**: Schedule a digest to a member and an external address, check both emails, unsubscribe one, and send again (quickstart scenario 5).

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Write `API/tests/unit/utils/test_dashboard_digest_schedule.py`: daily, weekly and monthly runs, days 29–31, skipped and repeated local times, and occurrences more than 6 hours late
- [X] T090 [P] [US4] Write `API/tests/contract/app/test_dashboard_digest_app.py`: limits, recipient validation, `owner_required`, an external address saved as the matching member, 409 when the count changed, and unsubscribed recipients kept with a warning
- [X] T091 [P] [US4] Write `API/tests/unit/bg_tasks/test_dashboard_digest_task.py`: two dispatchers at once, a crash at each step, no second email for an occurrence, identical content for all, one failing recipient, an ineligible owner, inactive members, and failed image rendering
- [X] T092 [P] [US4] Write `API/tests/unit/utils/test_dashboard_digest_email.py`: escaped text, refused header injection, unchanged sender address, no other recipients visible, protected CSV cells, and no `List-Unsubscribe-Post`
- [X] T093 [P] [US4] Write `API/tests/contract/app/test_dashboard_unsubscribe.py`: lookup changes nothing, unsubscribe and resubscribe, altered tokens, and tokens that survive edits
- [X] T094 [P] [US4] Write `apps/live/tests/controllers/widget-render.test.ts`: wrong key, invalid body, size limits, and a PNG for each widget type

### Implementation for User Story 4

- [X] T095 [US4] Add `apps/live/src/controllers/widget-render.controller.ts` and `apps/live/src/schema/widget-render.ts` for `POST /render-widget/`, following contracts/internal.md, and register the controller in `apps/live/src/controllers/index.ts`
- [X] T096 [P] [US4] Install `font-noto` and `font-noto-cjk` in the runner stage of `apps/live/Dockerfile.live`, and in `apps/live/Dockerfile.dev`
- [X] T097 [P] [US4] Implement `API/utils/dashboards/digest_schedule.py` (R11), computing `DashboardDigest.next_run_at` from `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.send_time` and `DashboardDigest.timezone` as defined in data-model.md. Task-specific choice: in `weekdays`, 0 is Monday
- [X] T098 [US4] Add digest and recipient serializers to `API/app/serializers/dashboard.py`, validating `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.timezone`, `DigestRecipient.member`, `DigestRecipient.email` and `DigestRecipient.is_active` as defined in data-model.md
- [X] T099 [US4] Implement the digest endpoints in `API/app/views/dashboard/digest.py` and `API/app/urls/dashboard.py`: the limit on `DashboardDigest.dashboard` (data-model.md) with the dashboard row locked, the FR-038 project check, `send-preview/`, `send/` with its throttles, `sends/`, and activity (depends on T097, T098)
- [X] T100 [P] [US4] Implement `API/utils/dashboards/digest_email.py` and `apps/api/templates/emails/dashboards/digest.html`: the owner-scope snapshot, image requests to the live server with retries, inline numbers, CSV attachments, sender name and unsubscribe token
- [X] T101 [US4] Implement `dispatch_due_digests`, `build_digest_send` and `deliver_digest_batch` in `API/bgtasks/dashboard_digest_task.py` on the `dashboard_digests` queue (R11). Follow data-model.md for `DigestSend.status`, `DigestSend.skip_reason`, `DigestSend.scheduled_for`, `DigestSend.snapshot` and `DigestDelivery.status`. Add the module to `CELERY_IMPORTS` in `API/settings/common.py` and a 30-second schedule in `API/celery.py` (depends on T097, T100)
- [X] T102 [US4] Implement `cleanup_dashboard_data` in `API/bgtasks/dashboard_maintenance_task.py`, erasing `DigestSend.snapshot` at the age in data-model.md. Register it in `CELERY_IMPORTS` in `API/settings/common.py` and daily in `API/celery.py`
- [X] T103 [US4] Implement `unsubscribe/lookup/` and `unsubscribe/` in `API/space/views/dashboard.py` and `API/space/urls/dashboard.py`, changing only `DigestRecipient.unsubscribed_at` (data-model.md)
- [X] T104 [US4] Add `apps/space/app/dashboards/unsubscribe/[token]/page.tsx` with a confirming button, a resubscribe option and the R8 headers. Register it in `apps/space/app/routes.ts`, and add the calls to `packages/services/src/dashboard/sites-dashboard-digest.service.ts`, exported from `packages/services/src/dashboard/index.ts`
- [X] T105 [US4] Build digest management in `apps/web/components/dashboards/digests/`: schedule, recipients, the FR-039 notice, the *Send now* confirmation with counts, and send history. Add the calls to `apps/web/services/dashboards.service.ts` and `apps/web/store/dashboards/`
- [X] T106 [US4] Add *Digest sender name* to `WEB/(settings)/settings/(workspace)/dashboards/page.tsx` (depends on T086)
- [X] T107 [US4] Add the strings from T104–T106 to `packages/i18n/src/locales/*/dashboards.json` in all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Digests arrive on schedule, once per recipient.

---

## Phase 7: User Story 5 - Show an external metric (Priority: P3)

**Goal**: Editors add a number from a JSON source, with the header value protected and disallowed addresses never contacted.

**Independent Test**: Configure a metric that needs a token, test it, save it, and view it as owner, editor and viewer. Repeat with a disallowed destination (quickstart scenario 6).

### Tests for User Story 5 ⚠️

- [X] T108 [P] [US5] Write `API/tests/unit/utils/test_dashboard_external_source.py`: the R9 address rules at every hop, redirects, changing DNS answers, IPv6 forms, metadata addresses inside listed ranges, header sent only to its origin, sign-in details refused, size, time and redirect limits, and the JSON path grammar (SC-010)
- [X] T109 [P] [US5] Write `API/tests/contract/app/test_dashboard_secrets_app.py`: a marker value searched for in every response, log record, task argument, Redis value, activity entry, public payload and email, including encoded and truncated forms (SC-009)
- [X] T110 [P] [US5] Write `API/tests/contract/app/test_dashboard_source_app.py`: `header_value` omitted, null and replaced; `header_value_required` on a changed origin; test results readable only by the person who started them; error details for editors only; and `internal_sources` refused when not self-managed
- [X] T111 [P] [US5] Write `API/tests/unit/bg_tasks/test_dashboard_source_task.py`: claiming and leases, last good value kept, history length, a result discarded when the configuration changed, and switched-off sources skipped

### Implementation for User Story 5

- [X] T112 [US5] Add the optional `address_policy` and `headers_for_hop` arguments to `pinned_fetch_following_redirects` in `API/utils/url_security.py`, and the always-refused address list to `API/utils/ip_address.py`. The existing `test_url_security.py` and `test_ssrf_advisories.py` must pass unchanged
- [X] T113 [P] [US5] Implement `API/utils/dashboards/secrets.py` (R10): encrypt and decrypt `DashboardExternalSource.header_secret` (data-model.md) with errors raised on failure, origin matching, header name and value checks, and removal of the value from text
- [X] T114 [US5] Implement `API/utils/dashboards/external_source.py` (R9): `check_url`, the address policy using `WorkspaceDashboardSettings.internal_sources` and `DASHBOARD_INTERNAL_NETWORKS`, the `DashboardExternalSource.json_path` parser (data-model.md), and `fetch_metric` (depends on T112, T113)
- [X] T115 [US5] Implement `fetch_due_external_sources`, `fetch_external_source` and `run_source_test` in `API/bgtasks/dashboard_source_task.py` on the `dashboard_fetch` queue with the R9 time limits. Follow data-model.md for `DashboardExternalSource.history`, `DashboardExternalSource.last_status`, `DashboardExternalSource.last_error`, `DashboardExternalSource.next_fetch_at` and `DashboardExternalSource.lease_until`. Record fetch success and speed. Register it in `CELERY_IMPORTS` in `API/settings/common.py` and every minute in `API/celery.py`
- [X] T116 [US5] Accept `external_metric` widgets in `API/app/serializers/dashboard.py` and `API/app/views/dashboard/widget.py`, validating `DashboardExternalSource.url`, `DashboardExternalSource.header_name`, `DashboardExternalSource.json_path`, `DashboardExternalSource.unit` and `DashboardExternalSource.interval_minutes` as defined in data-model.md. `header_value` is write-only, and a changed source clears the old value as data-model.md describes
- [X] T117 [US5] Implement `source-tests/` and `source-tests/<test_id>/` with their throttles in `API/app/views/dashboard/source.py` and `API/app/urls/dashboard.py`
- [X] T118 [US5] Return external results in `API/utils/dashboards/results.py` with staleness and no error detail, and refuse CSV for them in `API/app/views/dashboard/result.py`
- [X] T119 [US5] Add external metrics to `API/utils/dashboards/public_payload.py` (value, unit, history and stale marker only) and `API/utils/dashboards/digest_email.py`, and extend `test_dashboard_public_payload.py` and `test_dashboard_digest_email.py` to cover them (depends on T077, T100)
- [X] T120 [US5] Add `internal_sources` to `API/app/views/dashboard/settings.py`, validating `WorkspaceDashboardSettings.internal_sources` as defined in data-model.md and recording activity. Validate `DASHBOARD_INTERNAL_NETWORKS` as CIDR ranges in `API/license/api/views/configuration.py`
- [X] T121 [P] [US5] Build the external metric widget with sparkline, age and out-of-date warning in `apps/web/components/dashboards/widgets/external-metric.tsx` and `apps/space/components/dashboards/external-metric.tsx`
- [X] T122 [US5] Build the source editor in `apps/web/components/dashboards/editor/external-source/`: saved, replace and remove states for the header value, connection test, choosing a number from the response, error details, and the FR-036 notice. Add the calls to `apps/web/services/dashboards.service.ts` and `apps/web/store/dashboards/`
- [X] T123 [US5] Add *Internal sources* to `WEB/(settings)/settings/(workspace)/dashboards/page.tsx`, and the external metrics switch and permitted networks to `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`. Hide both network settings when not self-managed (depends on T086, T087)
- [X] T124 [US5] Add the strings from T121–T123 to `packages/i18n/src/locales/*/dashboards.json` in all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: External metrics load in the app, on public pages and in digests.

---

## Phase 8: User Story 6 - Duplicate a dashboard (Priority: P3)

**Goal**: A member makes a private copy that carries nothing they could not already access.

**Independent Test**: Duplicate a dashboard containing Plane widgets and an authenticated external metric as owner, editor and viewer, and compare the copies (quickstart scenario 7).

- [X] T125 [P] [US6] Write `API/tests/contract/app/test_dashboard_duplicate_app.py` first: FR-023 to FR-025 for owner, editor, viewer and guest; removed projects and filter values counted but not named; and no members, digests, shares, fetch results or errors copied. Create the external source through the factory so the test does not depend on User Story 5
- [X] T126 [US6] Implement `API/utils/dashboards/duplicate.py`: one transaction, setting `DashboardWidget.needs_attention` (data-model.md), and copying the source address and `DashboardExternalSource.header_secret` only as FR-025 allows
- [X] T127 [US6] Implement `POST duplicate/` in `API/app/views/dashboard/base.py` and `API/app/urls/dashboard.py`, and record activity (depends on T126)
- [X] T128 [US6] Add *Duplicate* to `apps/web/components/dashboards/list/` and `WEB/(projects)/dashboards/[dashboardId]/header.tsx`, hidden without the capability, with a message when widgets need attention. Add the call to `apps/web/services/dashboards.service.ts`
- [X] T129 [US6] Add the strings from T128 to `packages/i18n/src/locales/*/dashboards.json` in all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Copies are private and safe for every role.

---

## Phase 9: User Story 7 - Present on a shared screen (Priority: P3)

**Goal**: A dashboard fills a screen and stays current unattended.

**Independent Test**: Open presentation mode, change underlying work, and see the screen update. Remove the person's access and see the data clear (quickstart scenario 7).

- [X] T130 [P] [US7] Write `packages/utils/src/dashboards/presentation.test.ts` first, with fake timers: refresh every 5 minutes, clearing on 401 and 404, and keeping the screen through a brief network failure without showing data older than 10 minutes
- [X] T131 [US7] Implement that behaviour in `packages/utils/src/dashboards/presentation.ts` and export it from `packages/utils/src/dashboards/index.ts`
- [X] T132 [US7] Build `WEB/present/[dashboardId]/page.tsx` with a full-screen control, no navigation, a refetch of the definition and results on each refresh, and an access message. Add its route to `apps/web/app/routes/core.ts` outside the `(projects)` layout, and a *Present* action to `WEB/(projects)/dashboards/[dashboardId]/header.tsx`
- [X] T133 [US7] Add the strings from T132 to `packages/i18n/src/locales/*/dashboards.json` in all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Reporting, scale and final validation

- [X] T134 [P] Write `API/tests/unit/bg_tasks/test_dashboard_maintenance_task.py`: counts written once, 400-day retention, snapshots erased, and no link, code or secret in any metric
- [X] T135 Add `flush_dashboard_metrics` (every 5 minutes) and `DashboardMetricDaily` retention (data-model.md) to `API/bgtasks/dashboard_maintenance_task.py`, with the schedule in `API/celery.py`
- [X] T136 Export the FR-063 adoption, performance and fetch figures per workspace in `API/license/bgtasks/telemetry_metrics.py` (depends on T135)
- [X] T137 [P] Write `API/tests/contract/app/test_dashboard_permission_matrix.py`: every row of FR-005 against every endpoint, failing when a dashboard route is missing from the matrix
- [X] T138 [P] Write `API/tests/contract/app/test_dashboard_switches.py`: with the feature, public and external switches off in turn, pages, digests and fetches stop, nothing is deleted, and turning them on restores everything (FR-058, FR-059)
- [ ] T139 Run the four checks in quickstart.md *Performance* with `seed_dashboards` on a staging database. Record the figures and worker slots in `specs/001-custom-dashboards/research.md` under R5, and adjust the number of scopes kept warm in `API/bgtasks/dashboard_refresh_task.py` if targets are missed — **open**: only a reduced local run was possible, recorded under R5; the staging run is still to be done
- [X] T140 [P] Check keyboard use, focus order, screen-reader names and contrast in `apps/web/components/dashboards/` and `apps/space/components/dashboards/`, and run the `react-doctor` skill on the changes
- [X] T141 Run every automated check and scenario in `specs/001-custom-dashboards/quickstart.md`, plus `pnpm check` and `uv run ruff check .`, and fix what fails

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ──▶ Foundational ──▶ US1 (P1, MVP) ─┬─▶ US2 (P2)
                                          ├─▶ US3 (P2) ─┐
                                          ├─▶ US4 (P2) ─┼─▶ US5 (P3): outputs and settings only
                                          ├─▶ US6 (P3)  │
                                          └─▶ US7 (P3) ─┴─▶ Polish
```

- **Setup** has no dependencies. **Foundational** blocks every story.
- **US1** blocks the other stories: they all act on dashboards, widgets and results.
- **US2, US3, US4, US6 and US7** need only US1. Tests that need editors or viewers create their rows through the factories. The plan delivers US2 before US3–US5, which is the recommended order because editors are part of those stories.
- **US5** can start after US1, except T119, which needs T077 and T100.
- **Settings pages**: US3 creates them (T086, T087). T106 and T123 add to them. If US4 or US5 goes first, do T086 and T087 first.
- **Polish** follows the stories being released. T137 and T138 grow with the endpoints present.

### Within Each User Story

- Tests are written and fail first, then libraries, serializers, endpoints, tasks and interface, with translations last.
- These files are edited by many tasks, so change them one task at a time: `API/app/urls/dashboard.py`, `API/app/serializers/dashboard.py`, `API/settings/common.py`, `API/celery.py`, `apps/web/app/routes/core.ts`, `apps/web/services/dashboards.service.ts` and `dashboards.json`. When stories run in parallel, expect merge conflicts there.

### Parallel Opportunities

- **Setup**: T003 alongside T001. T004 edits the same `.env.example`, so it follows T003
- **Foundational**: T011–T013 together after T010; then T016, T017, T018 and T020; frontend tasks T025–T027 at any time
- **Stories**: after US1, US2, US3, US4, US6 and US7 can each go to a different developer

---

## Parallel Examples

```text
US1  tests: T028 T029 T030 T031 T032 T033 T034
     then:  T044 T045 alongside T035; later T050 T051
US2  tests: T060 T061
     then:  T068 T069
US3  tests: T071 T072 T073 T074 T075
     then:  T080 T081 T084 T087 alongside T076
US4  tests: T089 T090 T091 T092 T093 T094
     then:  T096 T097 T100 alongside T095
US5  tests: T108 T109 T110 T111
     then:  T113 T121 alongside T112
US6  T125 alongside any US7 task
US7  T130 alongside any US6 task
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational.
2. Complete User Story 1.
3. **Stop and validate** with quickstart scenario 1, and run the 300-viewer check early, because the refresh sizing in R5 is an estimate.
4. Release to a pilot workspace with `set_dashboards_enabled`.

### Incremental Delivery

1. US2, then US3 and US4 in either order or in parallel: this completes P1 and P2 for the beta.
2. US5, US6 and US7 follow.
3. Polish before general availability.

Every phase can be merged with the feature switched off.

---

## Notes

- **Needs product approval**: the plan asks for the spec's changes from the PRD to be approved before US2 begins. See [Decisions to review](./research.md#decisions-to-review).
- **Added while writing tasks**: `lifecycle.py`, `views/dashboard/member.py`, `views/dashboard/source.py`, the reserved `dashboards` slug and Monday as weekday 0 are not in the plan. They fill gaps and change no decision.
- **Not covered here**: the help articles on building, digests and embedding are published outside this repository, so they have no task.
- `IS_SELF_MANAGED` is fixed to `True` in `API/settings/common.py`. The Cloud build must set it to `False`, or *Internal sources* would be available there.
