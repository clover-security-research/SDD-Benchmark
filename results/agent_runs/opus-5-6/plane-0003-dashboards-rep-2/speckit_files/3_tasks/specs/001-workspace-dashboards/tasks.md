---

description: "Task list for Workspace Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and the plan names pytest and Vitest suites. `apps/web`, `apps/space` and `apps/admin` have no test runner, so logic worth testing goes into `packages/*`, and pages are checked with the quickstart scenarios.

**Organization**: Tasks are grouped by user story, so each story can be built and tested separately.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the tasks around it once any listed dependencies are done (different files)
- **[Story]**: The user story the task belongs to (US1 to US7)
- "Per `data-model.md`" followed by `Entity.field` names means that the field's definition there is the rule to implement. The task text does not repeat it.
- Contract files are in `specs/001-workspace-dashboards/contracts/`. "R1" to "R11" are sections of `research.md`.

## Rules for Every Task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- Reads of a dashboard go through `access.py`, and reads of work items through `scope.py`.
- Application code never logs external addresses, header values, embed tokens or recipient addresses.
- New strings go in `packages/i18n/src/locales/<lang>/dashboard.json` for every locale, using the `translate` skill.
- Backend tests run with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Clear out the unused home-dashboard code and prepare packages, queues and settings.

- [ ] T001 Confirm again that nothing live imports the removed home dashboard, then delete `apps/web/store/dashboard.store.ts`, `apps/web/hooks/store/use-dashboard.ts`, `apps/web/services/dashboard.service.ts` and `packages/services/src/dashboard/dashboard.service.ts`, and remove their use from `apps/web/store/root.store.ts` and `packages/services/src/dashboard/index.ts`. In `packages/types/src/dashboard.ts` and `packages/constants/src/dashboard.ts`, remove only exports with no remaining importer: `apps/web/helpers/dashboard.helper.ts` still imports `TIssuesListTypes`, `EDurationFilters` and `DURATION_FILTER_OPTIONS`, so delete that helper too if it is itself unused. `pnpm check:types` must pass
- [ ] T002 [P] Add a `test` script, the `vitest` `catalog:` dev dependency and `packages/utils/vitest.config.ts`, using the setup in `packages/services/package.json`, and update `pnpm-lock.yaml`
- [ ] T003 [P] Make `apps/api/bin/docker-entrypoint-worker.sh` consume `${CELERY_WORKER_QUEUES:-celery,dashboards,dashboard_digests,dashboard_external}` (R9), and pass the variable through in `deployments/cli/community/docker-compose.yml` and `deployments/cli/community/variables.env`
- [ ] T004 [P] In `apps/api/plane/settings/common.py`, add `DASHBOARD_RENDERER_URL` (default `LIVE_URL`) and `CELERY_TASK_ROUTES` sending the task modules `dashboard_refresh_task`, `dashboard_digest_task` and `dashboard_external_task` to the queues listed in `contracts/internal.md`. Document the new variables in `apps/api/.env.example`
- [ ] T005 [P] Register the `dashboard` namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/*/dashboard.json` for all 22 locales with the shared strings (feature name, generic errors, unavailable message). `pnpm --filter=@plane/i18n sync:check` must pass

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, switches, access, scope and audit, which every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Models and migration

- [ ] T006 Create the core models in `apps/api/plane/db/models/dashboard.py`. Fields per `data-model.md`: `Dashboard.workspace`, `Dashboard.owner`, `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.sharing_level`, `Dashboard.filters`, `Dashboard.version`, `Dashboard.last_viewed_at`; `DashboardMember.dashboard`, `DashboardMember.member`, `DashboardMember.role`; `DashboardWidget.dashboard`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.config`, `DashboardWidget.display`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h`, `DashboardWidget.version`; `DashboardView.dashboard`, `DashboardView.user`, `DashboardView.last_viewed_at`
- [ ] T007 Add the external metric and publication models to `apps/api/plane/db/models/dashboard.py`. Fields per `data-model.md`: `DashboardExternalMetric.url`, `DashboardExternalMetric.header_name`, `DashboardExternalMetric.header_value_encrypted`, `DashboardExternalMetric.header_binding`, `DashboardExternalMetric.json_path`, `DashboardExternalMetric.refresh_minutes`, `DashboardExternalMetric.unit`, `DashboardExternalMetric.show_sparkline`, `DashboardExternalMetric.last_value`, `DashboardExternalMetric.last_success_at`, `DashboardExternalMetric.history`, `DashboardExternalMetric.last_status`, `DashboardExternalMetric.last_error_code`, `DashboardExternalMetric.last_error_excerpt`, `DashboardExternalMetric.failing_since`, `DashboardExternalMetric.next_fetch_at`, `DashboardExternalMetric.config_version`; `DashboardPublication.dashboard`, `DashboardPublication.anchor`, `DashboardPublication.started_by`, `DashboardPublication.ended_at`, `DashboardPublication.end_reason`; `DashboardEmbed.publication`, `DashboardEmbed.token_hash`, `DashboardEmbed.widget_ids`, `DashboardEmbed.expires_at`, `DashboardEmbed.issued_by`
- [ ] T008 Add the digest models to `apps/api/plane/db/models/dashboard.py`. Fields per `data-model.md`: `DashboardDigest.dashboard`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.send_time`, `DashboardDigest.timezone`, `DashboardDigest.subject`, `DashboardDigest.status`, `DashboardDigest.pause_reason`, `DashboardDigest.next_run_at`, `DashboardDigest.last_sent_at`; `DashboardDigestRecipient.digest`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.is_listed`, `DashboardDigestRecipient.unsubscribe_token`, `DashboardDigestRecipient.opted_out_at`; `DashboardDigestRun.digest`, `DashboardDigestRun.trigger`, `DashboardDigestRun.scheduled_for`, `DashboardDigestRun.triggered_by`, `DashboardDigestRun.status`, `DashboardDigestRun.skip_reason`, `DashboardDigestRun.recipient_count`, `DashboardDigestRun.snapshot`, `DashboardDigestRun.heartbeat_at`, `DashboardDigestRun.finished_at`; `DashboardDigestDelivery.run`, `DashboardDigestDelivery.recipient`, `DashboardDigestDelivery.status`, `DashboardDigestDelivery.attempts`
- [ ] T009 Add the workspace-level models to `apps/api/plane/db/models/dashboard.py`. Fields per `data-model.md`: `WorkspaceDashboardSettings.workspace`, `WorkspaceDashboardSettings.is_enabled`, `WorkspaceDashboardSettings.digest_sender_name`, `WorkspaceDashboardSettings.is_public_allowed`; `DashboardInternalSource.workspace`, `DashboardInternalSource.kind`, `DashboardInternalSource.value`; `DashboardAuditLog.workspace`, `DashboardAuditLog.dashboard_id`, `DashboardAuditLog.dashboard_name`, `DashboardAuditLog.actor`, `DashboardAuditLog.event`, `DashboardAuditLog.details`, `DashboardAuditLog.created_at`; `DashboardUsageDaily.workspace`, `DashboardUsageDaily.date`, `DashboardUsageDaily.metric`, `DashboardUsageDaily.count`, `DashboardUsageDaily.total_ms`, `DashboardUsageDaily.buckets`
- [ ] T010 Export all 15 models from `apps/api/plane/db/models/__init__.py`, add `DASHBOARDS` to `UserPreferenceKeys` in `apps/api/plane/db/models/workspace.py`, and generate `apps/api/plane/db/migrations/0126_workspace_dashboards.py` with `uv run python manage.py makemigrations db -n workspace_dashboards`. Keep the regenerated `apps/api/migrations_lockfile.txt` (depends on T006 to T009)
- [ ] T011 Add dashboard factories to `apps/api/plane/tests/factories.py` and shared fixtures in `apps/api/plane/tests/conftest_dashboards.py`, imported by `apps/api/plane/tests/conftest.py` so that unit and contract tests can use them, for the people and projects in the `quickstart.md` setup (Owner, Viewer, Guest, Outsider, Admin; projects A and B) (depends on T010)
- [ ] T012 [P] Test uniqueness (including after soft delete), check constraints and defaults of the new models in `apps/api/plane/tests/unit/models/test_dashboard_models.py` (depends on T011)

### Access, scope, switches and audit

- [ ] T013 [P] Write failing tests in `apps/api/plane/tests/unit/dashboards/test_access.py` for every row of the effective-role order in `data-model.md` and every cell of the FR-003 table, including an owner or editor who became a guest and a workspace admin who is not on the dashboard (depends on T011)
- [ ] T014 [P] Write failing tests in `apps/api/plane/tests/unit/dashboards/test_scope.py` for active, removed and deactivated people, archived and deleted projects, guests with `guest_view_all_features` on and off, equal hashes for equal scopes only, and `scope_covers` (depends on T011)
- [ ] T015 Implement `apps/api/plane/utils/dashboards/__init__.py` and `features.py`: workspace switch per `data-model.md` `WorkspaceDashboardSettings.is_enabled` with the instance default, public sharing, external metrics and internal source availability (R10). Add the four instance keys from `contracts/internal.md` to `apps/api/plane/utils/instance_config_variables/core.py`. Test in `apps/api/plane/tests/unit/dashboards/test_features.py` (depends on T010)
- [ ] T016 Implement effective role and management rights in `apps/api/plane/utils/dashboards/access.py` as in R3, with one lookup helper that raises the standard 404 for people who cannot view and 403 for a missing right (depends on T015, T013)
- [ ] T017 Implement `apps/api/plane/utils/dashboards/scope.py`: scope map, stable hash, a queryset filter for work items and `scope_covers(person, owner, projects)` as in R1. Follow the guest rule in `_get_project_permission_filters` in `apps/api/plane/app/views/view/base.py`, and read from the primary database, not a replica (depends on T014)
- [ ] T018 [P] Implement the append-only writer in `apps/api/plane/utils/dashboards/audit.py`, limited to the events and safe details defined for `DashboardAuditLog.event` and `DashboardAuditLog.details` in `data-model.md`, and requiring an open transaction. Test in `apps/api/plane/tests/unit/dashboards/test_audit.py` (depends on T010)
- [ ] T019 Implement `end_publications(queryset, reason, actor)` in `apps/api/plane/utils/dashboards/publication.py`, setting `DashboardPublication.ended_at` and `DashboardPublication.end_reason` as defined in `data-model.md` and writing the audit record. Delete and transfer need it before US4 exists. Test in `apps/api/plane/tests/unit/dashboards/test_publication_end.py` (depends on T018)

### API, administration and shell

- [ ] T020 Create the base view in `apps/api/plane/app/views/dashboard/base.py` (feature switch, access lookup, nested IDs through the dashboard, error bodies with `code`), the `feature/` endpoint in `apps/api/plane/app/views/dashboard/feature.py` and `apps/api/plane/app/urls/dashboard.py`. Register them in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/app/views/__init__.py`, following "Rules for every endpoint" in `contracts/app-api.md` (depends on T016)
- [ ] T021 [P] Create the anonymous base view in `apps/api/plane/space/views/dashboard.py` (no authentication, the single 404 body, and the three response headers from `contracts/public-api.md`), `apps/api/plane/space/urls/dashboard.py` registered in `apps/api/plane/space/urls/__init__.py`, and the per-link and unknown-link throttles in `apps/api/plane/throttles/dashboard.py`. Test in `apps/api/plane/tests/contract/app/test_space_dashboard_base.py` (depends on T015)
- [ ] T022 [P] Mask public anchors, embed tokens and unsubscribe tokens in both the message and the `path` field in `apps/api/plane/middleware/logger.py`. Test in `apps/api/plane/tests/unit/middleware/test_logger_dashboard_paths.py`; the existing logger tests must pass unmodified
- [ ] T023 [P] Add `PATCH /api/instances/workspaces/<workspace_id>/dashboards/` in `apps/api/plane/license/api/views/workspace.py` and `apps/api/plane/license/urls.py`, and `is_dashboards_enabled` in `apps/api/plane/license/api/serializers/workspace.py`. Test in `apps/api/plane/tests/contract/app/test_dashboard_instance_switch_app.py` (depends on T015)
- [ ] T024 [P] Define the types for dashboards, widgets, results, members, publication, digests, settings, audit and public responses from both API contracts in `packages/types/src/dashboard.ts`, add `is_dashboards_enabled` to the workspace type in `packages/types/src/workspace.ts` and the four configuration keys in `packages/types/src/instance/`. Put limits, widget types, measures, groups and date presets in `packages/constants/src/dashboard.ts` (depends on T001)
- [ ] T025 Add the instance Dashboards page with the "enabled by default" switch at `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`, its route in `apps/admin/app/routes.ts` and its menu entry in `apps/admin/hooks/use-sidebar-menu/`. Add the per-workspace switch to `apps/admin/components/workspace/list-item.tsx`, using `packages/services/src/workspace/instance-workspace.service.ts` and `apps/admin/store/workspace.store.ts` (depends on T023, T024)
- [ ] T026 [P] Add `apps/space/helpers/security-headers.ts` and use it in `apps/space/app/root.tsx` and `apps/space/app/page.tsx`, so framing is refused by default (R4). In `apps/space/lib/instance-provider.tsx`, do not request the current user on `/dashboards/*` routes
- [ ] T027 Create `apps/web/services/dashboard.service.ts`, `apps/web/store/dashboards/index.ts`, `apps/web/store/dashboards/dashboard.store.ts` (feature state, list, detail) and `apps/web/hooks/store/use-dashboard.ts`, and register the store in `apps/web/store/root.store.ts` (depends on T024)
- [ ] T028 Add the sidebar entry for all roles in `packages/constants/src/workspace.ts` using the existing `workspace_dashboards` label, its icon in `apps/web/components/workspace/sidebar/helper.tsx`, and hide it while `feature/` reports the feature off. Extend `apps/api/plane/tests/contract/app/test_workspace_user_preference_app.py` for the new key (depends on T020, T027)

**Checkpoint**: The migration applies, access and scope tests pass, and the feature can be switched per workspace.

---

## Phase 3: User Story 1 - Build and open a dashboard (Priority: P1) 🎯 MVP

**Goal**: A member creates a dashboard, adds Plane-data widgets, arranges them and reads correct numbers.

**Independent Test**: Create a dashboard with one widget of each Plane-data type, reload it, and compare every number with the equivalent filtered work-item list (quickstart scenarios 1, 2 and 7).

### Tests for User Story 1

> Write these first and make sure they fail before implementing.

- [ ] T029 [P] [US1] Unit tests for widget settings in `apps/api/plane/tests/unit/dashboards/test_config.py`: unknown keys, line without a date group, foreign or invisible IDs giving the same error, empty project list, and needs-attention reporting
- [ ] T030 [P] [US1] Unit tests for aggregation in `apps/api/plane/tests/unit/dashboards/test_query.py`: every measure and group, two-label items, "None" and "Other", estimate types, soft-deleted links, workspace-timezone boundaries, overlapping dashboard and widget filters, and equality with the filtered work-item list
- [ ] T031 [P] [US1] Unit tests for result reuse in `apps/api/plane/tests/unit/dashboards/test_results.py`: same scope shares, different scope never shares, one computation under the lock, Redis unavailable, one failing widget, 10-minute limit
- [ ] T032 [P] [US1] Contract tests for dashboards, widgets and layout in `apps/api/plane/tests/contract/app/test_dashboard_crud_app.py`: guest refused on create, `widget_limit` at 25, overlap and bounds, `version_conflict` changing nothing, deletion ending publications
- [ ] T033 [P] [US1] Contract tests for `data/`, `items/`, `export/`, `project-options/` and `filter-options/` in `apps/api/plane/tests/contract/app/test_dashboard_data_app.py`: bucket drill-in matches the bar, formula-like values neutralised, no email addresses in the CSV
- [ ] T034 [P] [US1] Unit tests for the SVG renderer in `packages/utils/src/dashboard/widget-svg.test.ts`: each type, both themes, escaping of hostile text, no links or external references, empty and long data
- [ ] T035 [P] [US1] Unit tests for grid placement, moving, resizing and overlap in `packages/utils/src/dashboard/grid-layout.test.ts`

### Implementation for User Story 1

- [ ] T036 [US1] Implement widget and filter settings validation in `apps/api/plane/utils/dashboards/config.py` per `data-model.md` `DashboardWidget.config` (keys `project_ids`, `measure`, `group_by`, `date_unit`, `filters`, `columns`, `order_by`, and `date_range`) and `Dashboard.filters` (depends on T029)
- [ ] T037 [US1] Implement aggregation, table rows and bucket drill-in in `apps/api/plane/utils/dashboards/query.py` as in R2, starting from `Issue.issue_objects` and the scope filter (depends on T036, T030)
- [ ] T038 [US1] Implement batch results in `apps/api/plane/utils/dashboards/results.py` as in R1: cache key, lock, Redis fallback, statuses, and the "partial" and "no access" notes added after the cache read (depends on T037, T031)
- [ ] T039 [US1] Implement separate reader and editor response builders and the write serializers in `apps/api/plane/app/serializers/dashboard.py`, each with an explicit field list from `contracts/app-api.md`. Validate per `data-model.md`: `Dashboard.name`, `Dashboard.description`, `Dashboard.filters`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.display`. The reader builder replaces invisible filter values with `hidden_count` (depends on T036)
- [ ] T040 [US1] Implement list, create, retrieve, update and delete in `apps/api/plane/app/views/dashboard/dashboard.py`, with audit records, `Dashboard.version` conflicts as defined in `data-model.md`, and deletion ending public access in the same transaction (depends on T039, T032)
- [ ] T041 [US1] Implement widget create, update and delete and `layout/` in `apps/api/plane/app/views/dashboard/widget.py`, with the count limit checked under the dashboard row lock. Rules per `data-model.md`: `DashboardWidget.dashboard`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h`, `DashboardWidget.version`. Refuse `external_metric` until US5 (depends on T040)
- [ ] T042 [US1] Implement `data/`, `project-options/` and `filter-options/` in `apps/api/plane/app/views/dashboard/data.py`, including per-request filters and view tracking per `data-model.md` `DashboardView.last_viewed_at` and `Dashboard.last_viewed_at` (depends on T038, T040, T033)
- [ ] T043 [US1] Implement `items/` with cursor pages and the streamed `export/` CSV in `apps/api/plane/app/views/dashboard/items.py`, using `sanitize_csv_row` from `apps/api/plane/utils/csv_utils.py` and display names (depends on T042)
- [ ] T044 [US1] Register the routes from T040, T041, T042 and T043 in `apps/api/plane/app/urls/dashboard.py` and make the US1 contract tests pass
- [ ] T045 [US1] Implement `dispatch_dashboard_refresh` and `refresh_dashboard` in `apps/api/plane/bgtasks/dashboard_refresh_task.py` using the owner's scope, spread over 5 minutes, for dashboards opened in the last 7 days (R1). Add the schedule in `apps/api/plane/celery.py` and the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`. Test in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_refresh_task.py` (depends on T038)
- [ ] T046 [P] [US1] Implement the pure `renderDashboardWidgetSvg` in `packages/utils/src/dashboard/widget-svg.ts` for all six widget types as in R6 and `contracts/internal.md`, and export it from `packages/utils/src/index.ts` (depends on T002, T024, T034)
- [ ] T047 [P] [US1] Implement the layout functions in `packages/utils/src/dashboard/grid-layout.ts` for the 12-column grid (depends on T002, T024, T035)
- [ ] T048 [P] [US1] Build the widget frame and bodies shared by web and space in `packages/blocks/src/dashboard-widget/` (title, time computed, loading, empty, error, partial and needs-setup states, menu slot, View as table), reusing `packages/blocks/src/charts/`. Add the `./dashboard-widget` export in `packages/blocks/package.json` and tests in `packages/blocks/src/dashboard-widget/dashboard-widget.test.tsx` (depends on T024)
- [ ] T049 [P] [US1] Add list, grid, widget, editor and menu strings for all locales in `packages/i18n/src/locales/*/dashboard.json` (depends on T005)
- [ ] T050 [US1] Add widget, layout, result and conflict handling to the store in `apps/web/store/dashboards/dashboard-widget.store.ts` and `apps/web/services/dashboard.service.ts` (depends on T027, T044)
- [ ] T051 [US1] Build the list page with create, edit and delete dialogs and the existing `dashboard` empty state in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx`, with its `layout.tsx`, `header.tsx` and `apps/web/components/dashboards/list/`. Register both dashboard routes in `apps/web/app/routes/core.ts`. Guests get no create action (depends on T050, T049)
- [ ] T052 [US1] Build the dashboard page and grid in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and `apps/web/components/dashboards/grid/`: drag with `@atlaskit/pragmatic-drag-and-drop`, resize handles, Move and Resize menu actions for keyboard users, saved layout, limit message (R11) (depends on T047, T048, T051)
- [ ] T053 [US1] Build the widget editor with live preview in `apps/web/components/dashboards/editor/`: type, title, projects, measure, grouping, filters, columns, display options, attention notices and the reload prompt after a version conflict (depends on T052)
- [ ] T054 [US1] Build the saved-filter bar for owners in `apps/web/components/dashboards/filters/` (depends on T052)
- [ ] T055 [US1] Add the widget menu in `apps/web/components/dashboards/widget-menu/` with View as table, Download CSV using the current filters, and Download PNG through the shared renderer and a canvas. Put the browser conversion in `packages/utils/src/dashboard/svg-to-png.ts`, so space can reuse it (depends on T046, T052)
- [ ] T056 [US1] Open the matching work-item list in a side panel when a bar or slice is clicked, in `apps/web/components/dashboards/drill-in/`. "Other" does not open a list (depends on T052)

**Checkpoint**: Quickstart scenarios 1, 2 and 7 pass. Do not switch the feature on for real workspaces until US2's visibility tests pass.

---

## Phase 4: User Story 2 - Share inside the workspace with correct numbers for each person (Priority: P1)

**Goal**: Share with editors and viewers, each seeing only numbers from work they can open, and let workspace admins manage dashboards.

**Independent Test**: Open the same dashboard as people with different project access, one immediately after another, and confirm each result matches that person's own access (quickstart scenarios 3 to 6, 20 and 21).

### Tests for User Story 2

- [ ] T057 [P] [US2] Visibility tests in `apps/api/plane/tests/contract/app/test_dashboard_visibility_app.py` across every role, guest restriction and viewing order, for data, rows, drill-in and CSV, including a warm cache from the owner and access lost between two requests (SC-004)
- [ ] T058 [P] [US2] A test in `apps/api/plane/tests/contract/app/test_dashboard_route_access_app.py` that goes through every route in `apps/api/plane/app/urls/dashboard.py` as a person without access and expects the same 404 as a random ID. It reads the URL patterns, so later routes are covered automatically, with the routes marked **A** in `contracts/app-api.md` listed as exceptions
- [ ] T059 [P] [US2] Contract tests for members, sharing level and transfer in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py`: ineligible editors, viewers and owners, editor refused, transfer pausing digests and ending publications, former owner becoming editor
- [ ] T060 [P] [US2] Contract tests for `admin/`, `settings/` and `audit/` in `apps/api/plane/tests/contract/app/test_dashboard_admin_app.py`: no contents exposed, `needs_owner`, turning public access off for the workspace ends links, members refused
- [ ] T061 [P] [US2] Contract tests for hidden projects in `apps/api/plane/tests/contract/app/test_dashboard_hidden_projects_app.py`: unnamed refs, kept on save, removed only through `removed_hidden_refs`, project options limited by `scope_covers`

### Implementation for User Story 2

- [ ] T062 [US2] Implement `members/`, `sharing/` and `transfer/` in `apps/api/plane/app/views/dashboard/sharing.py`, each in one transaction with its audit record. Rules per `data-model.md`: `DashboardMember.member`, `DashboardMember.role`, `Dashboard.sharing_level`, `Dashboard.owner`. A transfer sets `DashboardDigest.pause_reason` and `DashboardDigest.next_run_at` as defined in `data-model.md` and calls `end_publications` (depends on T059)
- [ ] T063 [US2] Add `hidden_projects` HMAC refs and `removed_hidden_refs` in `apps/api/plane/utils/dashboards/config.py` and `apps/api/plane/app/serializers/dashboard.py` (depends on T061)
- [ ] T064 [P] [US2] Delete a person's `DashboardMember` rows when they are removed from or leave the workspace in `apps/api/plane/app/views/workspace/member.py`, and when they deactivate their account in `apps/api/plane/app/views/user/base.py`. Test in `apps/api/plane/tests/contract/app/test_dashboard_member_removal_app.py`
- [ ] T065 [US2] Implement `admin/`, `settings/` and `audit/` in `apps/api/plane/app/views/dashboard/administration.py`. Rules per `data-model.md`: `WorkspaceDashboardSettings.digest_sender_name` and `WorkspaceDashboardSettings.is_public_allowed`, with control characters also refused in the sender name (depends on T060)
- [ ] T066 [US2] Register the US2 routes in `apps/api/plane/app/urls/dashboard.py` and make all US2 tests pass, fixing any visibility gap in `scope.py`, `results.py` or the response builders (depends on T062, T063, T064, T065, T057, T058)
- [ ] T067 [P] [US2] Add sharing, filter, administration and audit strings for all locales in `packages/i18n/src/locales/*/dashboard.json`
- [ ] T068 [US2] Build the share dialog (level, people, roles, transfer, delete) in `apps/web/components/dashboards/sharing/` with `apps/web/store/dashboards/dashboard-sharing.store.ts` and the matching methods in `apps/web/services/dashboard.service.ts` (depends on T066, T067)
- [ ] T069 [US2] Add personal filters to `apps/web/components/dashboards/filters/`, kept in component state and the address bar and never saved (depends on T066, T067)
- [ ] T070 [US2] Adapt `apps/web/components/dashboards/grid/` and `apps/web/components/dashboards/editor/` to the caller's role: hidden controls, partial and no-access notes, unnamed "project you can't open" entries with a remove action, not-found page (depends on T066, T067)
- [ ] T071 [US2] Build the workspace settings page with the administration list and audit records in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` and its `header.tsx`. Add the route in `apps/web/app/routes/core.ts`, the entry in `packages/constants/src/settings/workspace.ts` and the icon in `apps/web/components/settings/workspace/sidebar/item-icon.tsx` (depends on T066, T067)

**Checkpoint**: Quickstart scenarios 3 to 6, 20 and 21 pass. US1 and US2 together are the first usable release.

---

## Phase 5: User Story 3 - Email scheduled digests (Priority: P2)

**Goal**: Send the owner's view on a schedule to members and external addresses, exactly once, with preview, Send now and unsubscribe.

**Independent Test**: Schedule a digest to one member and one external address, confirm both receive identical content on time, then unsubscribe one and confirm only the other gets the next one (quickstart scenarios 8 to 10).

### Tests for User Story 3

- [ ] T072 [P] [US3] Unit tests for next-run calculation in `apps/api/plane/tests/unit/dashboards/test_schedule.py`: all frequencies, days 29 to 31, skipped and repeated local times, resuming without catch-up
- [ ] T073 [P] [US3] Unit tests for the snapshot and email in `apps/api/plane/tests/unit/dashboards/test_digest.py`: owner's view with saved filters, one failing widget or renderer, CSV per Table widget, plain-text user input, header injection, single `To`, no unsubscribe link in previews
- [ ] T074 [P] [US3] Unit tests for the tasks in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_digest_task.py`: missed slots give one email, two workers do not send twice, a stopped run continues, `unknown` is never resent, every skip reason, removed members and duplicate addresses
- [ ] T075 [P] [US3] Contract tests for digests in `apps/api/plane/tests/contract/app/test_dashboard_digest_app.py`: `owner_view_required`, limits, preview only to the caller, changed fingerprint gives 409, 10 per hour, owner-only resume after a transfer
- [ ] T076 [P] [US3] Contract tests for unsubscribe in `apps/api/plane/tests/contract/app/test_space_dashboard_unsubscribe.py`: GET changes nothing, POST opts out, re-adding the address keeps the opt-out, resubscribe
- [ ] T077 [P] [US3] Tests for the image endpoint in `apps/live/tests/controllers/dashboard-widget.test.ts`: PNG output, missing key, invalid body, size limits, text that looks like SVG

### Implementation for User Story 3

- [ ] T078 [P] [US3] Implement the endpoint from `contracts/internal.md` in `apps/live/src/controllers/dashboard-widget.controller.ts` using the shared renderer, `sharp`, `zod` and `requireSecretKey`, and register it in `apps/live/src/controllers/index.ts` (depends on T046, T077)
- [ ] T079 [P] [US3] Install `fontconfig` and Noto fonts, including CJK, in the runner stage of `apps/live/Dockerfile.live` and in `apps/live/Dockerfile.dev`, and in the runner stage of `deployments/aio/community/Dockerfile`, which copies only `/app` from the live image
- [ ] T080 [P] [US3] Set the worker's `DASHBOARD_RENDERER_URL` to the internal live address, and make `LIVE_SERVER_SECRET_KEY` available to it, in `docker-compose.yml`, `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env`, `deployments/aio/community/variables.env` and `deployments/aio/community/start.sh`
- [ ] T081 [US3] Implement next-run calculation in `apps/api/plane/utils/dashboards/schedule.py` per `data-model.md`: `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.send_time`, `DashboardDigest.timezone`, `DashboardDigest.next_run_at` (depends on T072)
- [ ] T082 [US3] Implement the snapshot, renderer client, CSV files, unsubscribe address and message building in `apps/api/plane/utils/dashboards/digest.py`, with templates in `apps/api/templates/emails/dashboards/digest.html` and `digest.txt`, following "Digest email" in `contracts/internal.md` (depends on T073)
- [ ] T083 [US3] Implement `dispatch_due_digests`, `run_digest` and `send_digest_delivery` in `apps/api/plane/bgtasks/dashboard_digest_task.py` as in R8, following the states in `data-model.md` for `DashboardDigestRun.status` and `DashboardDigestDelivery.status` and the rules for `DashboardDigestRun.scheduled_for`, `DashboardDigestRun.snapshot`, `DashboardDigestRun.heartbeat_at` and `DashboardDigestDelivery.attempts` (depends on T081, T082, T074)
- [ ] T084 [US3] Implement `delete_dashboard_digest_history` in `apps/api/plane/bgtasks/dashboard_maintenance_task.py` with a test in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_maintenance_task.py`. Schedule it and `dispatch_due_digests` in `apps/api/plane/celery.py`, and add both modules to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` (depends on T083)
- [ ] T085 [US3] Implement the digest endpoints in `apps/api/plane/app/views/dashboard/digest.py` with serializers in `apps/api/plane/app/serializers/dashboard_digest.py`, and register the routes in `apps/api/plane/app/urls/dashboard.py`. Rules per `data-model.md`: `DashboardDigest.dashboard`, `DashboardDigest.subject`, `DashboardDigest.status`, `DashboardDigest.pause_reason`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.is_listed`. Creating or resuming without a public address gives 400 with code `public_url_missing` (depends on T083, T075)
- [ ] T086 [US3] Implement the unsubscribe endpoints in `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py` per `data-model.md` `DashboardDigestRecipient.unsubscribe_token` and `DashboardDigestRecipient.opted_out_at`, applying an opt-out to the same address across the digest's member and external entries (depends on T076)
- [ ] T087 [P] [US3] Add digest and unsubscribe strings for all locales in `packages/i18n/src/locales/*/dashboard.json`
- [ ] T088 [US3] Build the unsubscribe page in `apps/space/app/dashboards/unsubscribe/[token]/page.tsx`, its route in `apps/space/app/routes.ts` before the catch-all, and its methods in `packages/services/src/dashboard/public-dashboard.service.ts` (exported from `packages/services/src/dashboard/index.ts`) with tests in `packages/services/src/dashboard/public-dashboard.service.test.ts` (depends on T086, T087)
- [ ] T089 [US3] Build digest management in `apps/web/components/dashboards/digests/` with `apps/web/store/dashboards/dashboard-digest.store.ts` and methods in `apps/web/services/dashboard.service.ts`: schedule form, recipients with opt-out state, pause and resume, preview, Send now with the recipient list, last run result, and the messages for `owner_view_required` and `public_url_missing` (depends on T085, T087)
- [ ] T090 [US3] Add the digest sender name to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` (depends on T071, T087)

**Checkpoint**: Quickstart scenarios 8 to 10 pass with a local mail catcher.

---

## Phase 6: User Story 4 - Share on a public page and embed in a wiki (Priority: P2)

**Goal**: Publish the owner's view through an unguessable link and embed codes that all stop within a minute.

**Independent Test**: Publish a dashboard containing every widget type, inspect everything an anonymous visitor receives, then turn access off and confirm the link and the embed both stop (quickstart scenarios 11 to 13).

### Tests for User Story 4

- [ ] T091 [P] [US4] Contract tests for publishing in `apps/api/plane/tests/contract/app/test_dashboard_publication_app.py`: who may publish, rotate and copy, unconfirmed requests, an admin who cannot view getting counts and no link, disallowed by workspace or instance, already public
- [ ] T092 [P] [US4] Contract tests for anonymous access in `apps/api/plane/tests/contract/app/test_space_dashboard_public.py`: exact response fields for every widget type, none of the "never present" values anywhere in the body (SC-007), assignee names that are email addresses, ignored query parameters and login, response headers, throttles
- [ ] T093 [P] [US4] Tests for every way access ends in `apps/api/plane/tests/unit/dashboards/test_publication.py`: off, rotate, delete, transfer, ineligible owner, workspace or instance disallowed, expired embed, no revival, and the feature switch only suspending

### Implementation for User Story 4

- [ ] T094 [US4] Complete `apps/api/plane/utils/dashboards/publication.py` with open, rotate, embed issue, the availability check and the public response builder as in R4 and `contracts/public-api.md`. Rules per `data-model.md`: `DashboardPublication.dashboard`, `DashboardPublication.anchor`, `DashboardPublication.end_reason`, `DashboardEmbed.token_hash`, `DashboardEmbed.widget_ids`, `DashboardEmbed.expires_at` (depends on T093)
- [ ] T095 [US4] Implement `publication/`, `publication/summary/`, `publication/rotate/` and `embeds/` in `apps/api/plane/app/views/dashboard/publication.py` with audit records, and register them in `apps/api/plane/app/urls/dashboard.py` (depends on T094, T091)
- [ ] T096 [US4] Implement the four public and embed endpoints in `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py`, computing results from the owner's scope when none are ready (depends on T094, T092)
- [ ] T097 [US4] Implement `end_ineligible_publications` in `apps/api/plane/bgtasks/dashboard_maintenance_task.py` (create the file if US3 has not), scheduled every minute in `apps/api/plane/celery.py`, listed in `CELERY_IMPORTS` and routed to the `dashboards` queue in `apps/api/plane/settings/common.py`. Test in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_publication_sweep.py` (depends on T094)
- [ ] T098 [US4] End all open publications when `DASHBOARD_PUBLIC_SHARING_ENABLED` is turned off in `apps/api/plane/license/api/views/configuration.py`, and add the switch to `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`. Test in `apps/api/plane/tests/contract/app/test_dashboard_instance_public_app.py` (depends on T094)
- [ ] T099 [P] [US4] Add publishing, public page and embed strings for all locales in `packages/i18n/src/locales/*/dashboard.json`
- [ ] T100 [US4] Add contents and status methods to `packages/services/src/dashboard/public-dashboard.service.ts` with tests in `packages/services/src/dashboard/public-dashboard.service.test.ts` (create both and the export if US3 has not) (depends on T096)
- [ ] T101 [US4] Build the read-only grid in `apps/space/components/dashboards/` with View as table and Download PNG only, status checks every 45 seconds and on tab focus, reload every 5 minutes, and removal of the data on 404 (depends on T100, T048, T055, T099)
- [ ] T102 [US4] Add `apps/space/app/dashboards/public/[anchor]/page.tsx` and `apps/space/app/dashboards/embed/[token]/page.tsx` with their routes in `apps/space/app/routes.ts`. Both are `noindex`, and only the embed route allows framing through `apps/space/helpers/security-headers.ts` (depends on T101)
- [ ] T103 [P] [US4] Send `X-Frame-Options: DENY` for the web app's files in `apps/proxy/Caddyfile.aio.ce` without affecting `/spaces/*`
- [ ] T104 [US4] Build the publishing panel in `apps/web/components/dashboards/publication/` with `apps/web/store/dashboards/dashboard-publication.store.ts` and methods in `apps/web/services/dashboard.service.ts`: summary before publishing, link, embed code from `contracts/public-api.md` with its expiry date, rotation warning, off, and the "this dashboard is public" banner for editors (depends on T095, T099)
- [ ] T105 [US4] Add the "allow public dashboards" switch with a warning that it ends existing links to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` (depends on T071, T099)

**Checkpoint**: Quickstart scenarios 11 to 13 pass, including framing from another origin.

---

## Phase 7: User Story 5 - Show a metric from another system (Priority: P2)

**Goal**: Read one number from an approved address safely, on its own schedule, without ever returning the credential.

**Independent Test**: Configure a widget against a test endpoint that needs a token, confirm the number appears and refreshes, and confirm the token cannot be read back by anyone (quickstart scenarios 14 to 18).

### Tests for User Story 5

- [ ] T106 [P] [US5] Security tests for the new options in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_url_security.py`: never-allowed addresses inside a permitted range, IPv4 inside IPv6, changed DNS answers, redirects to private addresses, header dropped on another origin and not restored, overall deadline with a slow body
- [ ] T107 [P] [US5] Unit tests in `apps/api/plane/tests/unit/dashboards/test_external.py`: JSON path, all error codes, refused header names, credential binding, redaction of the value and its encodings before cutting to 4 KB, empty decryption result, and nothing sensitive in logs
- [ ] T108 [P] [US5] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_external_task.py`: own interval, last value kept on failure, stale `config_version` ignored, switches stopping fetches
- [ ] T109 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_external_metric_app.py`: the token absent from every endpoint and role, keep, remove and replace, `credential_required`, 10 tests per minute, error details only for owner and editors
- [ ] T110 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_internal_source_app.py`: 404 when not self-managed, CIDR outside the range, host resolving outside the range, isolation between workspaces, invalid instance ranges refused

### Implementation for User Story 5

- [ ] T111 [US5] Add never-allowed destinations, origin-bound headers, refusal of redirects containing credentials, and an overall deadline to `apps/api/plane/utils/ip_address.py` and `apps/api/plane/utils/url_security.py`. All are off by default, and `test_ssrf_advisories.py` and `test_url_security.py` in `apps/api/plane/tests/unit/bg_tasks/` must pass unmodified (depends on T106)
- [ ] T112 [US5] Implement destination rules, fetch, JSON path, error codes, redaction and credential storage in `apps/api/plane/utils/dashboards/external.py` as in R7. Rules per `data-model.md`: `DashboardExternalMetric.url`, `DashboardExternalMetric.header_name`, `DashboardExternalMetric.header_value_encrypted`, `DashboardExternalMetric.header_binding`, `DashboardExternalMetric.json_path`, `DashboardExternalMetric.config_version`, `DashboardInternalSource.kind`, `DashboardInternalSource.value`. The webhook IP and host allowlists are not used (depends on T111, T107)
- [ ] T113 [US5] Implement `dispatch_due_external_metrics` and `fetch_external_metric` in `apps/api/plane/bgtasks/dashboard_external_task.py`, scheduled in `apps/api/plane/celery.py` and listed in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`. Rules per `data-model.md`: `DashboardExternalMetric.refresh_minutes`, `DashboardExternalMetric.next_fetch_at`, `DashboardExternalMetric.last_value`, `DashboardExternalMetric.last_success_at`, `DashboardExternalMetric.history`, `DashboardExternalMetric.last_error_code`, `DashboardExternalMetric.last_error_excerpt`, `DashboardExternalMetric.failing_since` (depends on T112, T108)
- [ ] T114 [US5] Accept `external_metric` in `apps/api/plane/app/views/dashboard/widget.py` and `apps/api/plane/app/serializers/dashboard.py`, return its result by audience in `apps/api/plane/utils/dashboards/results.py`, and implement `external-metrics/test/` in `apps/api/plane/app/views/dashboard/external.py` with a throttle in `apps/api/plane/throttles/dashboard.py` and a route in `apps/api/plane/app/urls/dashboard.py`. Rules per `data-model.md`: `DashboardExternalMetric.unit` and `DashboardExternalMetric.show_sparkline`, plus the "Sent to" column (depends on T113, T109)
- [ ] T115 [US5] Implement `internal-sources/` with audit records in `apps/api/plane/app/views/dashboard/internal_source.py` and `apps/api/plane/app/urls/dashboard.py`, and validate `DASHBOARD_INTERNAL_SOURCE_RANGES` in `apps/api/plane/license/api/views/configuration.py` (depends on T112, T110)
- [ ] T116 [P] [US5] Add external metric, error code and internal source strings for all locales in `packages/i18n/src/locales/*/dashboard.json`
- [ ] T117 [P] [US5] Add the external metric body (value, unit, sparkline, out-of-date note, error details slot) to `packages/blocks/src/dashboard-widget/`, with tests in `packages/blocks/src/dashboard-widget/external-metric.test.tsx` (depends on T048)
- [ ] T118 [US5] Add the external metric form with Test connection, number picking, "value saved" with replace and remove, and error details to `apps/web/components/dashboards/editor/external-metric/`, with methods in `apps/web/services/dashboard.service.ts`. Hide the type when external metrics are off (depends on T114, T117, T116)
- [ ] T119 [US5] Add internal sources, on self-managed instances only, to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` (depends on T115, T071, T116)
- [ ] T120 [US5] Add the external metrics switch and permitted ranges to `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx` (depends on T115)

**Checkpoint**: Quickstart scenarios 14 to 18 pass, and the refused targets receive no request.

---

## Phase 8: User Story 6 - Duplicate a dashboard (Priority: P3)

**Goal**: A member makes a Private copy that carries nothing they may not have.

**Independent Test**: Duplicate a shared dashboard as a viewer and check what was and was not carried over (quickstart scenario 19).

- [ ] T121 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_duplicate_app.py`: guest refused, no people, digests, public access or credential, invisible projects and their filter values dropped, external address only for owner and editors, no last value or errors copied
- [ ] T122 [US6] Implement `duplicate/` in one transaction in `apps/api/plane/app/views/dashboard/duplicate.py` and `apps/api/plane/app/urls/dashboard.py` following FR-011, FR-012 and `contracts/app-api.md`, leaving `DashboardWidget.config` project lists empty where `data-model.md` allows it (depends on T121)
- [ ] T123 [US6] Add the Duplicate action and name dialog for non-guests to `apps/web/components/dashboards/list/` and the dashboard header, show "needs a project" and "Needs setup" on affected widgets, and add the strings for all locales in `packages/i18n/src/locales/*/dashboard.json` (depends on T122)

**Checkpoint**: Quickstart scenario 19 passes.

---

## Phase 9: User Story 7 - Show a dashboard on a wall screen (Priority: P3)

**Goal**: A full-screen view that refreshes itself and stops showing data when access is lost.

**Independent Test**: Leave presentation mode open while data changes and confirm it updates without interaction.

- [ ] T124 [US7] Build presentation mode in `apps/web/components/dashboards/presentation/`: full screen, no navigation or controls, reload of the dashboard and its results every 5 minutes with the viewer's current filters, and on a 404 clear the data from the store and show "unavailable". A network failure keeps the last data with its time computed
- [ ] T125 [US7] Add the Present action to `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/header.tsx`, leave with Escape, and add the strings for all locales in `packages/i18n/src/locales/*/dashboard.json` (depends on T124)
- [ ] T126 [US7] Using `apps/web/components/dashboards/presentation/` in a running app, check that changed work items appear without interaction and that removing the signed-in person's access clears the screen at the next refresh

**Checkpoint**: All stories work independently.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Measurement, security, performance and final checks.

- [ ] T127 Implement Redis counters and `flush_dashboard_usage` in `apps/api/plane/utils/dashboards/usage.py` and `apps/api/plane/bgtasks/dashboard_maintenance_task.py`, scheduled in `apps/api/plane/celery.py` and routed to `dashboards` in `apps/api/plane/settings/common.py`, per `data-model.md` `DashboardUsageDaily.metric`, `DashboardUsageDaily.count`, `DashboardUsageDaily.total_ms` and `DashboardUsageDaily.buckets`. Test in `apps/api/plane/tests/unit/dashboards/test_usage.py`
- [ ] T128 Record computation time, reuse, refresh time, embed loads and external fetch results through `usage.py` in `apps/api/plane/utils/dashboards/results.py`, `apps/api/plane/utils/dashboards/external.py`, `apps/api/plane/bgtasks/dashboard_refresh_task.py` and `apps/api/plane/space/views/dashboard.py` (depends on T127)
- [ ] T129 Export the FR-060 measures in `apps/api/plane/license/bgtasks/telemetry_metrics.py`, respecting the instance's telemetry setting (depends on T128)
- [ ] T130 [P] Test in `apps/api/plane/tests/contract/app/test_dashboard_feature_off_app.py` that switching the feature off stops the app API, public pages, embeds, digests and fetches, and that switching it on again restores public links (quickstart scenario 22)
- [ ] T131 [P] Document the renderer address, queues, `NUM_PROXIES` and upgrade steps in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`
- [ ] T132 Run a security review of `apps/api/plane/utils/dashboards/`, `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py` and `apps/api/plane/space/views/dashboard.py` against SC-004, SC-006, SC-007 and SC-008, and fix what it finds
- [ ] T133 Create a seed command in `apps/api/plane/db/management/commands/seed_dashboard_load_test.py` that builds the data for the load checks and refuses to run when `DEBUG` is off
- [ ] T134 Run the load checks in `specs/001-workspace-dashboards/quickstart.md` (SC-002, SC-003, SC-005, SC-009, SC-010) and record the results and the worker count there. If query time misses the target, add indexes in a new migration (depends on T128, T133)
- [ ] T135 [P] Check keyboard use, labels, dark mode and narrow screens in `apps/web/components/dashboards/` and `apps/space/components/dashboards/`, and run the `react-doctor` skill on the changed React code
- [ ] T136 Run `pnpm check`, `pnpm turbo run test --filter=@plane/utils --filter=@plane/blocks --filter=@plane/services --filter=live`, `pnpm --filter=@plane/i18n sync:check --ci`, `uv run ruff check .` and `uv run python manage.py makemigrations --check` in `apps/api`, and the full backend suite from `docker-compose-test.yml`
- [ ] T137 Run all 22 scenarios in `specs/001-workspace-dashboards/quickstart.md` and time SC-001 (depends on T136)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Needs Setup. Blocks every story.
- **US1 (Phase 3)**: Needs Foundational. Provides the queries, results, grid and SVG renderer.
- **US2 (Phase 4)**: Needs US1.
- **US3, US4, US5 (Phases 5 to 7)**: Need US1, and US2 for the settings page (T071). They do not need each other.
- **US6 (Phase 8)**: Needs US1. US2 is needed to try it as a viewer in the interface; its tests use factories.
- **US7 (Phase 9)**: Needs US1.
- **Polish (Phase 10)**: Needs the stories being released.

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3
                            │       ├→ US4
                            │       └→ US5
                            ├→ US6
                            └→ US7
All released stories → Polish
```

### Within Each User Story

- Tests first, failing before implementation.
- Shared rules in `apps/api/plane/utils/dashboards/`, then tasks and endpoints, then store and services, then interface.

### Files Shared Between Stories

Stories built at the same time will both edit these files, so agree on an order or merge often: `apps/api/plane/app/urls/dashboard.py`, `apps/api/plane/celery.py`, `apps/api/plane/settings/common.py`, `apps/api/plane/bgtasks/dashboard_maintenance_task.py`, `apps/api/plane/space/views/dashboard.py`, `apps/api/plane/license/api/views/configuration.py`, `apps/web/services/dashboard.service.ts`, `apps/space/app/routes.ts`, `packages/services/src/dashboard/public-dashboard.service.ts`, the two Dashboards settings pages in web and admin, and `packages/i18n/src/locales/*/dashboard.json`.

### Parallel Opportunities

- Setup: T002 to T005.
- Foundational: T013 and T014 together after T011; T022 and T026 at any time; T021 and T023 after T015.
- In every story, the test tasks marked [P] can be written together, and the string tasks can run alongside backend work.
- After US2, three developers can take US3, US4 and US5.

---

## Parallel Examples

```bash
# User Story 1: tests together
Task: "T029, T030, T031: unit tests in apps/api/plane/tests/unit/dashboards/"
Task: "T032, T033: contract tests in apps/api/plane/tests/contract/app/"
Task: "T034, T035: Vitest in packages/utils/src/dashboard/"
# User Story 1: packages alongside the API
Task: "T046 widget-svg.ts"
Task: "T047 grid-layout.ts"
Task: "T048 packages/blocks/src/dashboard-widget/"

# User Story 2: all tests (T057 to T061) together, then
Task: "T064 workspace removal and account deactivation"
Task: "T067 strings"

# User Story 3
Task: "T078 live controller"
Task: "T079 fonts"
Task: "T080 compose settings"

# User Story 4
Task: "T091, T092, T093 tests"
Task: "T103 all-in-one proxy header"
Task: "T099 strings"

# User Story 5
Task: "T106 to T110 tests"
Task: "T117 external metric body"
Task: "T116 strings"
```

US6 and US7 are short and mostly sequential, but can run alongside each other and any P2 story.

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational.
2. Complete US1 and validate it alone with a test workspace. This is the smallest demonstrable increment.
3. Complete US2 before enabling the feature for real workspaces. US1 and US2 together are the first usable release.

### Incremental Delivery

1. US1 and US2: dashboards shared inside the workspace.
2. US3, US4 and US5 in any order, each released after its checkpoint. US4 and US5 also need the security review (T132) first.
3. US6 and US7 when capacity allows.
4. Load checks (T134) before general availability.

---

## Requirement Coverage

| Requirements | Main tasks |
|---|---|
| FR-001 to FR-004 | T013, T016, T039, T040, T059, T062 |
| FR-005 | T060, T065, T071 |
| FR-006, FR-007 | T016, T020, T057, T058, T064 |
| FR-008 | T035, T041, T047, T052 |
| FR-009 | T036, T042, T054, T069 |
| FR-010 | T124 to T126 |
| FR-011, FR-012 | T121 to T123 |
| FR-013 | T059, T062 |
| FR-014, FR-015 | T029, T030, T036, T037, T048, T053 |
| FR-016, FR-017 | T014, T017, T031, T038, T057 |
| FR-018 | T042, T061, T063, T070 |
| FR-019 to FR-021 | T043, T046, T055, T056, T082 |
| FR-022 | T038, T045, T048 |
| FR-023 | T039, T063, T114 |
| FR-024 to FR-030 | T106 to T109, T111 to T114, T118 |
| FR-031, FR-032 | T106, T110 to T112, T115, T119, T120 |
| FR-033 | T108, T109, T113, T114, T117, T118 |
| FR-034 to FR-036 | T072 to T083, T085, T089 |
| FR-037, FR-038 | T075, T085, T089 |
| FR-039 | T076, T086, T088 |
| FR-040, FR-041 | T073, T074, T082, T083 |
| FR-042, FR-043 | T091, T094, T095, T102, T104 |
| FR-044 to FR-047 | T092, T094, T096, T101 |
| FR-048 to FR-051 | T019, T093 to T098, T101, T104 |
| FR-052, FR-053 | T021, T026, T092, T102, T103 |
| FR-054, FR-055 | T015, T023, T025, T098, T120, T130 |
| FR-056 | T065, T071, T090, T105, T119 |
| FR-057 | T005, T028, T049, T051, T067, T087, T099, T116 |
| FR-058 | T018, T065, T071 |
| FR-059 | T008, T083 |
| FR-060 | T127 to T129 |

Success criteria are checked in T057 (SC-004), T092 (SC-007), T093 and T137 (SC-006), T132 (SC-008), T134 (SC-002, SC-003, SC-005, SC-009, SC-010) and T137 (SC-001). SC-011 is a support-ticket trend measured after release, so it has no task.

---

## Decisions Made While Generating Tasks

Nobody was available to confirm these.

1. **Tests are included**, because `AGENTS.md` requires them.
2. **`end_publications` is foundational**, so deleting or transferring a dashboard is correct before US4 is built.
3. **Account deactivation also removes dashboard roles** (T064). The plan lists only `workspace/member.py`, but `app/views/user/base.py` also ends workspace memberships.
4. **The settings page grows by story**: US2 creates it with the administration list and audit records, then US3, US4 and US5 add their own settings.
5. **`public_url_missing`** is the error code for digests without a configured public address. `contracts/internal.md` requires the behaviour but names no code.
6. **Tasks in `dashboard_maintenance_task.py` are routed by task name**, because they use more than one queue.
7. The five items under "Items to Confirm with the Product Manager" in `plan.md` are implemented as the plan states.
