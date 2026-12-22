---

description: "Task list for Custom Workspace Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-custom-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The repository guide (`AGENTS.md`: "All features require unit tests") and plan gate G4, research R-19 and quickstart §1 require them. Backend tests use pytest (`unit`, `contract` markers) in the `docker-compose-test.yml` stack. Frontend tests use Vitest in `packages/blocks`, `packages/services` and `packages/utils`. `apps/web`, `apps/space` and `apps/admin` have no test harness, so their testable logic lives in packages. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US7)
- Every task names exact file paths

## Path Conventions

Monorepo web application (plan.md → Project Structure):

- Backend: `apps/api/plane/…` (Django/DRF), tests in `apps/api/plane/tests/{unit,contract}/…`
- Shared TS packages: `packages/{types,constants,services,utils,blocks,i18n}/src/…`
- Apps: `apps/web/…`, `apps/space/…`, `apps/admin/…`
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (CI check, `COPYRIGHT_CHECK.md`)

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here:

- **D-1 i18n namespace**: New user-facing strings go in a new `dashboards` namespace (`packages/i18n/src/locales/<lang>/dashboards.json`, registered in `packages/i18n/src/constants/namespaces.ts`). This matches the `dashboards.*` keys that `packages/constants/src/chart.ts` already references.
- **D-2 Single migration**: data-model.md requires a single migration, `0126_workspace_dashboards`. All models are therefore created in Phase 2 (Foundational), even those that only later stories use.
- **D-3 Activity writer placement**: The activity model and the Celery writer task are Foundational, so US1/US3/US6 can emit events as they are built. The read endpoints and UI for the feed belong to US7 (FR-049).
- **D-4 Widget data in US1**: US1's independent test needs correct numbers, so the widget data endpoint and the visibility-scoped compute are delivered by Foundational + US1. US2 adds the viewer audience shape, personal filters, CSV, drill-in, presentation mode and background refresh.
- **D-5 Feature enablement before US7**: Until the admin per-workspace toggle ships (US7), stories are exercised with `DASHBOARDS_ENABLED_BY_DEFAULT=1` (quickstart §2).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, package scaffolding and test harnesses.

- [X] T001 Add `matplotlib` to `apps/api` main dependencies with `uv add matplotlib==<latest-compatible>` (research R-11), committing `apps/api/pyproject.toml` and `apps/api/uv.lock`
- [X] T002 [P] Add `react-grid-layout` (+ its `@types` package if needed) and `html-to-image` to the pnpm catalog in `pnpm-workspace.yaml`, then reference them with `catalog:` in `apps/web/package.json` (react-grid-layout) and `packages/blocks/package.json` (html-to-image) (research R-15)
- [X] T003 [P] Add a Vitest config to `packages/utils` mirroring `packages/blocks` (`packages/utils/vitest.config.ts`, plus a `test` script and `vitest: catalog:` devDependency in `packages/utils/package.json`) (research R-19)
- [X] T004 [P] Create the empty module scaffolding with COPYRIGHT headers: `apps/api/plane/utils/dashboards/__init__.py`, `apps/api/plane/app/views/workspace_dashboard/__init__.py`, `apps/api/plane/tests/contract/space/__init__.py`
- [X] T005 [P] Register a new `dashboards` i18n namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/en/dashboards.json` holding the already-referenced `dashboards.widget.color_palettes.*` keys (D-1, research R-15)
- [X] T006 [P] Add `dashboards` Celery queue routing for tasks matching `plane.bgtasks.workspace_dashboard_*` and document `-Q celery,dashboards` for the worker entrypoint in `apps/api/plane/settings/common.py` (research R-07)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, feature flag, permission policy, visibility scope, compute, result cache, activity writer and shared TS contracts that every story depends on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational

- [X] T007 [P] Unit tests for `VisibilityScope` in `apps/api/plane/tests/unit/utils/test_dashboard_scope.py`: admin/member → full, guest with `guest_view_all_features` → full, guest without → own-only, archived/deleted projects excluded, intersection with widget projects, fingerprint stable under ordering, and fingerprint includes the viewer id only when own-only is non-empty (research R-04, R-05)
- [X] T008 [P] Unit tests for compute in `apps/api/plane/tests/unit/utils/test_dashboard_compute.py`: work-item count/estimate points/cycle progress per x-axis, group-by, widget filters, table ordering and the 50-row cap, empty scope → `status: "empty"`, and no category names from out-of-scope rows (research R-04, spec edge cases)
- [X] T009 [P] Unit tests for the result cache in `apps/api/plane/tests/unit/utils/test_dashboard_cache.py` using `mock_redis`: key includes `config_version`, `filters_hash`, `scope_fp` and `audience`; different audiences or scopes never share a hit; the scope registry is capped at 50 (research R-05, FR-016, FR-019)
- [X] T010 [P] Unit tests for the permission policy truth table in `apps/api/plane/tests/unit/utils/test_dashboard_access_policy.py`: every FR-005 action × role (owner, editor, viewer member, viewer guest, ws admin not on dashboard with access=workspace and access≠workspace, none), editor demoted to guest → viewer, inactive owner → none (research R-14)
- [X] T011 [P] Unit tests for `is_workspace_feature_enabled` in `apps/api/plane/tests/unit/utils/test_feature_flags.py`: missing row → instance default `DASHBOARDS_ENABLED_BY_DEFAULT`, the row overrides it, and the cache is invalidated on write (research R-01)

### Implementation for Foundational

- [X] T012 Create `WorkspaceDashboard` in `apps/api/plane/db/models/workspace_dashboard.py` on `WorkspaceBaseModel`, with fields and indexes per data-model.md: `WorkspaceDashboard.name`, `WorkspaceDashboard.description`, `WorkspaceDashboard.logo_props`, `WorkspaceDashboard.owner`, `WorkspaceDashboard.access`, `WorkspaceDashboard.layout_version`, `WorkspaceDashboard.filters`, `WorkspaceDashboard.public_generation`, `WorkspaceDashboard.last_opened_at`, `WorkspaceDashboard.sort_order`; add derived helpers `is_owner_active` and `is_public` (data-model.md → WorkspaceDashboard → Derived state)
- [X] T013 Add `WorkspaceDashboardMember` to `apps/api/plane/db/models/workspace_dashboard.py` per data-model.md `WorkspaceDashboardMember.dashboard`, `WorkspaceDashboardMember.member`, `WorkspaceDashboardMember.role`, with the soft-delete-aware unique `(dashboard, member)` constraint
- [X] T014 Add `WorkspaceDashboardWidget` to `apps/api/plane/db/models/workspace_dashboard.py` per data-model.md `WorkspaceDashboardWidget.dashboard`, `WorkspaceDashboardWidget.widget_type`, `WorkspaceDashboardWidget.title`, `WorkspaceDashboardWidget.config`, `WorkspaceDashboardWidget.config_version`, `WorkspaceDashboardWidget.x`, `WorkspaceDashboardWidget.y`, `WorkspaceDashboardWidget.w`, `WorkspaceDashboardWidget.h` (DB-level check constraints for grid bounds)
- [X] T015 Add `WorkspaceDashboardExternalSource` to `apps/api/plane/db/models/workspace_dashboard.py` per data-model.md `WorkspaceDashboardExternalSource.widget`, `WorkspaceDashboardExternalSource.url`, `WorkspaceDashboardExternalSource.header_name`, `WorkspaceDashboardExternalSource.header_value_encrypted`, `WorkspaceDashboardExternalSource.json_path`, `WorkspaceDashboardExternalSource.unit`, `WorkspaceDashboardExternalSource.refresh_minutes`, `WorkspaceDashboardExternalSource.show_sparkline`, `WorkspaceDashboardExternalSource.credentials_required`, `WorkspaceDashboardExternalSource.last_value`, `WorkspaceDashboardExternalSource.last_value_at`, `WorkspaceDashboardExternalSource.history`, `WorkspaceDashboardExternalSource.last_error_status`, `WorkspaceDashboardExternalSource.last_error_excerpt`, `WorkspaceDashboardExternalSource.last_attempt_at`, `WorkspaceDashboardExternalSource.next_fetch_at`
- [X] T016 Add `WorkspaceDashboardDigest`, `WorkspaceDashboardDigestRecipient` and `WorkspaceDashboardDigestSend` to `apps/api/plane/db/models/workspace_dashboard.py` per data-model.md: `WorkspaceDashboardDigest.dashboard`, `.subject`, `.frequency`, `.weekdays`, `.month_day`, `.send_time`, `.timezone`, `.author`, `.next_run_at`, `.last_sent_at`, `.paused_reason`; `WorkspaceDashboardDigestRecipient.digest`, `.member`, `.email`, `.unsubscribe_token_hash`, `.unsubscribed_at`, `.last_bounce_at` (exactly-one-of CheckConstraint, unique `(digest, member)` / `(digest, email)`); `WorkspaceDashboardDigestSend.digest`, `.trigger`, `.scheduled_for`, `.triggered_by`, `.recipient_count`, `.failed_count`, `.outcome`, `.sent_at` (unique `(digest, scheduled_for)`)
- [X] T017 Add `WorkspaceDashboardSetting` and `WorkspaceDashboardActivity` to `apps/api/plane/db/models/workspace_dashboard.py` per data-model.md `WorkspaceDashboardSetting.workspace`, `.allow_public`, `.digest_sender_name`, `.internal_sources`; `WorkspaceDashboardActivity.dashboard`, `.dashboard_name`, `.verb`, `.field`, `.old_value`, `.new_value`, `.actor`, `.epoch`
- [X] T018 [P] Add `WorkspaceFeature` to `apps/api/plane/db/models/workspace.py` per data-model.md `WorkspaceFeature.workspace`, `WorkspaceFeature.key`, `WorkspaceFeature.is_enabled` (unique `(workspace, key)` where not deleted)
- [X] T019 [P] Add `("dashboard", "Dashboard")` to `DeployBoard.TYPE_CHOICES` in `apps/api/plane/db/models/deploy_board.py` (data-model.md → Public share, `DeployBoard.entity_name`)
- [X] T020 Export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T021 Generate migration `apps/api/plane/db/migrations/0126_workspace_dashboards.py` with `uv run python manage.py makemigrations db -n workspace_dashboards` and commit the regenerated `apps/api/migrations_lockfile.txt` (never hand-edit it) (depends on T012–T020)
- [X] T022 [P] Add the `DASHBOARDS` instance configuration keys with defaults to `apps/api/plane/utils/instance_config_variables/core.py` per data-model.md → Instance configuration keys (`ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_EXTERNAL_METRIC_WIDGETS`, `DASHBOARD_PERMITTED_INTERNAL_RANGES`, `DASHBOARDS_ENABLED_BY_DEFAULT`)
- [X] T023 Implement `is_workspace_feature_enabled(workspace_id, key)` with the 30 s Redis cache `wdash:feature:{workspace_id}:dashboards` and an `invalidate_workspace_feature(...)` helper in `apps/api/plane/utils/feature_flags.py` (research R-01; data-model.md → Redis keys)
- [X] T024 Implement the `DashboardAccess` policy (`resolve(user, dashboard) -> EffectiveRole`, an action → roles table for the FR-005 matrix, 404 below "view", 403 for viewable-but-forbidden) and a `WorkspaceFeatureEnabled("dashboards")` DRF permission returning `404 {"error": "feature_disabled"}` in `apps/api/plane/app/permissions/workspace_dashboard.py` (research R-14, contracts/app-api.md conventions)
- [X] T025 [P] Implement `VisibilityScope` (full projects ∪ guest own-only projects, per request from `ProjectMember`, excluding archived/deleted projects), `for_user`, `for_owner`, `intersect(widget_project_ids)` and `fingerprint()` in `apps/api/plane/utils/dashboards/scope.py` (research R-04, R-05)
- [X] T026 Implement `compute_widget(widget, scope, filters)` in `apps/api/plane/utils/dashboards/compute.py`, reusing `build_analytics_chart` helpers from `apps/api/plane/utils/build_chart.py` over `Issue.issue_objects`, with the measures `work_item_count`, `estimate_points` and `cycle_progress`, all x-axis/group-by values, widget filters (`state_groups`, `priority`, `label_ids`, `assignee_ids`, `overdue`, `is_open`), date grouping and table rows, per data-model.md `WorkspaceDashboardWidget.config`; drop unavailable projects with notice `project_unavailable` (depends on T025)
- [X] T027 Implement the result cache (`get_or_compute`, key `wdash:{widget_id}:{config_version}:{filters_hash}:{scope_fp}:{audience}`, TTL 6 min, canonical `filters_hash`, audience ∈ `app|public|digest`), the scope registry `wdash:scopes:{widget_id}` (60 min sliding, capped at 50) and share-state cache helpers (`get_share_state`, `invalidate_share_state`) in `apps/api/plane/utils/dashboards/cache.py` (research R-05, R-13; data-model.md → Redis keys)
- [X] T028 [P] Implement the `dashboard_activity` Celery task that writes `WorkspaceDashboardActivity` rows (never URLs, header names/values or external emails, per data-model.md `WorkspaceDashboardActivity.old_value` / `.new_value`) in `apps/api/plane/bgtasks/workspace_dashboard_activity_task.py`, and register it in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` (D-3, research R-02)
- [X] T029 Create the URL module `apps/api/plane/app/urls/workspace_dashboard.py` (empty urlpatterns) and include it from `apps/api/plane/app/urls/__init__.py`
- [X] T030 [P] Add the shared TS types `TWorkspaceDashboard`, `TDashboardAccess`, `TDashboardRole`, `TDashboardFilters`, `TDashboardWidget` (editor and viewer shapes), `TWidgetConfig`, `TWidgetData`, `TDashboardMember` and digest/settings types in `packages/types/src/workspace-dashboard/index.ts`, mirroring contracts/app-api.md and data-model.md, and export them from `packages/types/src/index.ts`
- [X] T031 [P] Add constants in `packages/constants/src/workspace-dashboard.ts` (widget types, measures, x-axis values, date groupings, table column allow-list, limits 24 widgets / 5 digests / 20 external recipients / 50 table rows, refresh intervals 5/15/60, grid columns 12) and export them from `packages/constants/src/index.ts`
- [X] T032 [P] Create `WorkspaceDashboardService` (base CRUD methods: list, create, retrieve, update, delete) in `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts` with `packages/services/src/workspace-dashboard/index.ts`, and export it from `packages/services/src/index.ts`
- [X] T033 Create the MobX `WorkspaceDashboardsStore` skeleton (dashboard map, `fetchDashboards`, `fetchDashboard`, loaders) in `apps/web/store/workspace-dashboards/workspace-dashboards.store.ts`, register it in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-workspace-dashboards.ts`
- [X] T034 Expose `features: {"dashboards": bool}` on the workspace payload (`GET /api/workspaces/<slug>/` and the user workspace list) in the workspace serializer in `apps/api/plane/app/serializers/workspace.py`, and add `features` to the workspace type in `packages/types/src/workspace.ts` (contracts/app-api.md, last paragraph)

**Checkpoint**: Models migrated; the feature flag, permission policy, scope, compute and cache are unit-tested. User stories can start.

---

## Phase 3: User Story 1 - Build a dashboard from Plane-data widgets (Priority: P1) 🎯 MVP

**Goal**: Admins and members create a dashboard, add Number/Bar/Line/Pie/Table widgets configured from pickers, arrange them on a 12-column grid and set saved default filters.

**Independent Test**: As a member of two projects, create a dashboard, add one widget of each Plane-data type, rearrange and resize them, reload, and confirm the layout, configuration and numbers persist and match the work items in those projects (spec US1; quickstart scenarios 1–3).

### Tests for User Story 1

- [X] T035 [P] [US1] Contract tests for dashboard CRUD in `apps/api/plane/tests/contract/app/test_workspace_dashboard_crud.py`: create by admin/member → 201 and owner = creator, guest → 403 (US1-AS1, AS6), name/description validation, PATCH filters, list returns only visible dashboards, feature flag off → 404 `feature_disabled`
- [X] T036 [P] [US1] Contract tests for widgets in `apps/api/plane/tests/contract/app/test_workspace_dashboard_widgets.py`: create each Plane-data type, config validation rules, 25th widget → `400 widget_limit_reached` (US1-AS3), grid bounds, `config_version` increments and stale version → 409 `widget_changed`, table limit ≤ 50 (US1-AS5), layout PATCH + reload persists (US1-AS4), stale `layout_version` → 409 `layout_changed`
- [X] T037 [P] [US1] Contract tests for the project picker and the project rule in `apps/api/plane/tests/contract/app/test_workspace_dashboard_project_rule.py`: `project-options` returns only caller ∩ owner projects, adding a project the saver is not a member of → 400, hidden projects returned as opaque `hidden_projects` tokens and preserved on save (FR-014)
- [X] T038 [P] [US1] Contract test for widget data in `apps/api/plane/tests/contract/app/test_workspace_dashboard_data.py`: a bar chart over A+B grouped by state with priority ≥ high matches the work-item counts (US1-AS2), and a config change yields fresh results (FR-019)
- [X] T039 [P] [US1] Vitest tests for layout helpers (12-column bounds, collision-free packing, conversion to/from react-grid-layout items) in `packages/utils/src/workspace-dashboard/__tests__/layout.test.ts`
- [X] T040 [P] [US1] Vitest tests for Number/Bar/Line/Pie/Table renderers and the empty state in `packages/blocks/src/workspace-dashboard/__tests__/renderers.test.tsx`

### Implementation for User Story 1 — backend

- [X] T041 [US1] Implement the dashboard serializers in `apps/api/plane/app/serializers/workspace_dashboard.py`: `DashboardSerializer` (response shape from contracts/app-api.md, including `my_role`, `permissions`, `is_public`, `is_owner_active`, `widget_count`) and the create/update serializer validating data-model.md `WorkspaceDashboard.name`, `WorkspaceDashboard.description`, `WorkspaceDashboard.logo_props` and `WorkspaceDashboard.filters` (saved filter schema)
- [X] T042 [US1] Implement `WidgetEditorSerializer` in `apps/api/plane/app/serializers/workspace_dashboard.py`: validates data-model.md `WorkspaceDashboardWidget.widget_type` (immutable after create), `WorkspaceDashboardWidget.title`, `WorkspaceDashboardWidget.config` (per-type validation rules), `WorkspaceDashboardWidget.x`/`.y`/`.w`/`.h`; requires `WorkspaceDashboardWidget.config_version` on PATCH; maps `hidden_projects` tokens back to stored ids and enforces the added-project rule (FR-014)
- [X] T043 [US1] Implement the dashboard endpoints `GET/POST /dashboards/`, `GET/PATCH/DELETE /dashboards/<id>/` in `apps/api/plane/app/views/workspace_dashboard/dashboard.py`, using `DashboardAccess` and `WorkspaceFeatureEnabled`; GET updates `last_opened_at` (throttled once per 5 min per dashboard, data-model.md `WorkspaceDashboard.last_opened_at`); create/delete emit `dashboard_activity` (`created`/`deleted`); DELETE invalidates the share state
- [X] T044 [US1] Implement `PATCH /dashboards/<id>/layout/` with a `layout_version` check → 409 `layout_changed` and increment, in `apps/api/plane/app/views/workspace_dashboard/dashboard.py` (research R-17; data-model.md `WorkspaceDashboard.layout_version`)
- [X] T045 [US1] Implement widget create/update/delete in `apps/api/plane/app/views/workspace_dashboard/widget.py`: the ≤ 24 limit under `select_for_update` on the dashboard row (data-model.md `WorkspaceDashboardWidget.dashboard`) → `400 widget_limit_reached`, `config_version` optimistic lock → `409 {"error":"widget_changed","current":…}`
- [X] T046 [US1] Implement `GET /dashboards/<id>/project-options/` (projects where caller and owner are both active members) in `apps/api/plane/app/views/workspace_dashboard/widget.py` (FR-014)
- [X] T047 [US1] Implement `GET /dashboards/<id>/widgets/<wid>/data/` for audience `app` in `apps/api/plane/app/views/workspace_dashboard/widget_data.py`: build the caller's `VisibilityScope`, merge saved filters, call `cache.get_or_compute`, record the scope in the registry, and return `WidgetData` (including `empty` with `dashboards.widget.no_accessible_data`)
- [X] T048 [US1] Register the US1 routes in `apps/api/plane/app/urls/workspace_dashboard.py`

### Implementation for User Story 1 — frontend

- [X] T049 [P] [US1] Add the widget-config and layout methods (`createWidget`, `updateWidget`, `deleteWidget`, `updateLayout`, `getProjectOptions`, `getWidgetData`) to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`, with URL tests in `packages/services/src/workspace-dashboard/__tests__/workspace-dashboard.service.test.ts`
- [X] T050 [P] [US1] Implement layout helpers in `packages/utils/src/workspace-dashboard/layout.ts` and export them from `packages/utils/src/workspace-dashboard/index.ts` and `packages/utils/src/index.ts` (makes T039 pass)
- [X] T051 [P] [US1] Implement the shared read-only renderers `NumberWidget`, `BarWidget`, `LineWidget`, `PieWidget` (pie/donut), `TableWidget` and `WidgetEmptyState` on top of `@plane/blocks/charts/*` in `packages/blocks/src/workspace-dashboard/`, exported as subpaths `@plane/blocks/workspace-dashboard/*` via `packages/blocks/package.json` exports (makes T040 pass)
- [X] T052 [P] [US1] Implement `WidgetFrame` (title, menu slot, loading/error/stale slots) in `packages/blocks/src/workspace-dashboard/widget-frame.tsx`
- [X] T053 [US1] Extend `WorkspaceDashboardsStore` with create/update/delete dashboard, and add `WidgetStore` (widgets per dashboard, data per widget, optimistic layout with 409 handling) in `apps/web/store/workspace-dashboards/widget.store.ts`
- [X] T054 [US1] Add routes `:workspaceSlug/dashboards` and `:workspaceSlug/dashboards/:dashboardId` in `apps/web/app/routes/core.ts`
- [X] T055 [US1] Build the dashboard list page with create modal (name, description, emoji/icon) and the existing empty state in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx`, `.../dashboards/header.tsx` and `apps/web/components/workspace-dashboards/create-dashboard-modal.tsx`; hide create for guests
- [X] T056 [US1] Build the dashboard detail page with a `react-grid-layout` 12-column grid (drag/resize for owner/editor only, persisted through the layout endpoint) in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and `apps/web/components/workspace-dashboards/dashboard-grid.tsx`
- [X] T057 [US1] Build the widget editor modal (type picker, project picker from `project-options` with "a project you don't have access to" placeholders, measure, x-axis/group-by, date grouping, widget filters, chart options, table columns/order/limit ≤ 50, 409 "widget changed" message) in `apps/web/components/workspace-dashboards/widget-editor/` (`widget-editor-modal.tsx`, `project-picker.tsx`, `measure-axis-pickers.tsx`, `table-config.tsx`)
- [X] T058 [US1] Build the saved default filters editor (date range, date field, priority, label, assignee) for owners/editors in `apps/web/components/workspace-dashboards/saved-filters-editor.tsx`
- [X] T059 [US1] Add the "Dashboards" sidebar nav item (existing `workspace_dashboards` label, gated on `workspace.features.dashboards` and role) in `packages/constants/src/workspace.ts` and wire it in the web sidebar (FR-050)
- [X] T060 [US1] Add the US1 strings (list, create, editor, limits, errors) to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: A member can build and persist a dashboard with live, correctly scoped numbers. This is the MVP.

---

## Phase 4: User Story 2 - View a dashboard with project visibility respected (Priority: P1)

**Goal**: Shared viewers see only work they can open, apply personal filters, export PNG/CSV, drill in and use presentation mode, with results refreshed in the background.

**Independent Test**: Share a dashboard over A and B with a member of A only. Their totals and CSV include only A, and their filter changes are not visible to the owner (spec US2; quickstart scenarios 4–7).

### Tests for User Story 2

- [X] T061 [P] [US2] Contract tests for visibility in `apps/api/plane/tests/contract/app/test_workspace_dashboard_visibility.py`: member of A only sees only A (counts, labels, names, rows) (US2-AS1), guest own-only (US2-AS2), removal from A takes effect on the next load despite a warm cache (US2-AS8), and results never cross scopes or audiences (FR-016)
- [X] T062 [P] [US2] Contract tests for personal filters, CSV and drill-in in `apps/api/plane/tests/contract/app/test_workspace_dashboard_viewer_actions.py`: query overrides do not change saved filters (US2-AS3), CSV columns `ID,Title,State,Assignee,Due date` limited to visible items with formula-injection sanitising (US2-AS4), drill-in href filtered to the segment and visible projects (US2-AS5), external widget CSV → 404
- [X] T063 [P] [US2] Contract test for viewer response shape in `apps/api/plane/tests/contract/app/test_workspace_dashboard_viewer_shape.py`: the viewer widget payload has no `project_ids`, `hidden_projects`, `filters`, `notices` or external config; removed viewer / removed workspace member → 404 on the next request (US2-AS7)
- [X] T064 [P] [US2] Unit tests for the refresh task in `apps/api/plane/tests/unit/bg_tasks/test_workspace_dashboard_refresh.py`: the tick selects `last_opened_at >= now-24h` in chunks of 200 and recomputes the registered scopes per widget, and recomputes the owner `public` scope only when public is on
- [X] T065 [P] [US2] Vitest tests for filter merge (saved + personal → effective query params) and drill-in param building in `packages/utils/src/workspace-dashboard/__tests__/filters.test.ts`
- [X] T066 [P] [US2] Vitest tests for the widget menu (View as table, Download PNG, Download CSV shown only in app mode) and PNG export in `packages/blocks/src/workspace-dashboard/__tests__/widget-menu.test.tsx`

### Implementation for User Story 2

- [X] T067 [US2] Implement `WidgetViewerSerializer` (strip `config.project_ids`, `hidden_projects`, `filters`, `notices`, and reduce external to `{unit, show_sparkline}`) in `apps/api/plane/app/serializers/workspace_dashboard.py`, and select editor vs viewer shape by effective role in `apps/api/plane/app/views/workspace_dashboard/dashboard.py` (research R-06)
- [X] T068 [US2] Accept personal filter query params (`date_from`, `date_to`, `date_preset`, `priority`, `label_ids`, `assignee_ids`), validated against the data-model.md `WorkspaceDashboard.filters` schema and merged over saved filters without persisting, in `apps/api/plane/app/views/workspace_dashboard/widget_data.py`; ignore label/assignee ids the viewer cannot see
- [X] T069 [US2] Implement `GET /dashboards/<id>/widgets/<wid>/csv/` using the caller's scope and effective filters, and the `apps/api/plane/utils/csv_utils.py` sanitisers, in `apps/api/plane/app/views/workspace_dashboard/widget_data.py` (FR-017)
- [X] T070 [US2] Implement `GET /dashboards/<id>/widgets/<wid>/drill-in/?segment=&group=` returning `{href}` to the workspace views list with caller-visible filters in `apps/api/plane/app/views/workspace_dashboard/widget_data.py` (FR-018)
- [X] T071 [US2] Implement `dashboard_refresh_tick` and `refresh_dashboard_widgets(dashboard_id)` on the `dashboards` queue in `apps/api/plane/bgtasks/workspace_dashboard_refresh_task.py`, add a 5-minute beat entry in `apps/api/plane/celery.py`, and register the task in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` (research R-07)
- [X] T072 [US2] Register the CSV and drill-in routes in `apps/api/plane/app/urls/workspace_dashboard.py`
- [X] T073 [P] [US2] Implement filter-merge and drill-in helpers in `packages/utils/src/workspace-dashboard/filters.ts` (makes T065 pass)
- [X] T074 [P] [US2] Implement the `WidgetMenu` (View as table, Download PNG via `html-to-image`, Download CSV in app mode) and `WidgetDataTable` in `packages/blocks/src/workspace-dashboard/widget-menu.tsx`, `packages/blocks/src/workspace-dashboard/export-png.ts` and `packages/blocks/src/workspace-dashboard/widget-data-table.tsx` (makes T066 pass)
- [X] T075 [P] [US2] Add `getWidgetData` filter params, `downloadWidgetCsv` and `getDrillIn` to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`
- [X] T076 [US2] Add personal filters (store + local storage per dashboard, never saved server-side) to `apps/web/store/workspace-dashboards/widget.store.ts`, and build the filters bar in `apps/web/components/workspace-dashboards/filters-bar.tsx`
- [X] T077 [US2] Wire the widget menu actions and bar/slice click → drill-in navigation in `apps/web/components/workspace-dashboards/dashboard-widget.tsx`
- [X] T078 [US2] Build presentation mode: route `:workspaceSlug/dashboards/:dashboardId/present` in `apps/web/app/routes/core.ts` and a chrome-less page in `apps/web/app/(all)/[workspaceSlug]/(dashboards-present)/[dashboardId]/present/page.tsx` (Fullscreen API, SWR `refreshInterval: 300_000`, access-denied state on 404/403) (FR-010)
- [X] T079 [US2] Add the US2 strings (filters, menu, presentation, access denied, no accessible data) to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 + US2 work. Viewers get correctly scoped, personal views.

---

## Phase 5: User Story 3 - Share and co-edit a dashboard (Priority: P1)

**Goal**: Access levels, editors and viewers, ownership transfer and duplicate, enforced through the FR-005 matrix.

**Independent Test**: Create a private dashboard and confirm another member cannot see it. Add them as editor and confirm they can add a widget. Switch to *Workspace* and confirm a guest can open it read-only (spec US3; quickstart scenarios 8–9).

### Tests for User Story 3

- [X] T080 [P] [US3] Permission-matrix contract test generated from the FR-005 table (one case per cell, 404 vs 403 semantics, refused direct link reveals no name) in `apps/api/plane/tests/contract/app/test_workspace_dashboard_permissions.py` (FR-005, FR-006, US3-AS1, AS2, AS4, AS5)
- [X] T081 [P] [US3] Contract tests for members, access, transfer and duplicate in `apps/api/plane/tests/contract/app/test_workspace_dashboard_sharing.py`: editor requires role ≥ 15 → `400 editor_requires_member_role`, guests as viewers, transfer makes previous owner editor (US3-AS6), duplicate → private copy with no members/digests/public and no external header value, `credentials_required` set (US3-AS7, FR-011), guest duplicate → 403, `?manage=true` admin list exposes only the listed fields, editor demoted to guest acts as viewer

### Implementation for User Story 3

- [X] T082 [US3] Implement member serializers validating data-model.md `WorkspaceDashboardMember.member` and `WorkspaceDashboardMember.role` (editor requires workspace role ≥ 15), and `PATCH /dashboards/<id>/access/` validating data-model.md `WorkspaceDashboard.access`, in `apps/api/plane/app/serializers/workspace_dashboard.py`
- [X] T083 [US3] Implement `GET/POST /dashboards/<id>/members/` and `PATCH/DELETE /dashboards/<id>/members/<member_id>/` plus `PATCH /dashboards/<id>/access/`, emitting `member_added`/`member_removed`/`member_role_changed`/`access_changed` activity, in `apps/api/plane/app/views/workspace_dashboard/member.py`
- [X] T084 [US3] Implement `POST /dashboards/<id>/transfer-ownership/` (one transaction per data-model.md → Ownership transfer, on `WorkspaceDashboard.owner`; new owner must be an active admin/member; invalidate the share state; `ownership_transferred` activity) in `apps/api/plane/app/views/workspace_dashboard/dashboard.py`
- [X] T085 [US3] Implement `POST /dashboards/<id>/duplicate/` (copy layout, saved filters and widgets with `config_version` reset; copy `WorkspaceDashboardExternalSource` minus `WorkspaceDashboardExternalSource.header_value_encrypted`, setting `WorkspaceDashboardExternalSource.credentials_required` when `header_name` is set, per data-model.md; access `private`; guests → 403) in `apps/api/plane/app/views/workspace_dashboard/dashboard.py` (FR-011)
- [X] T086 [US3] Implement `GET /dashboards/?manage=true` for workspace admins (rows with `can_view=false` exposing only `id`, `name`, `owner`, `access`, `is_public`, `created_at`) in `apps/api/plane/app/views/workspace_dashboard/dashboard.py`
- [X] T087 [US3] Register the members, access, transfer and duplicate routes in `apps/api/plane/app/urls/workspace_dashboard.py`
- [X] T088 [P] [US3] Add members/access/transfer/duplicate methods to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`
- [X] T089 [US3] Add member, access, transfer and duplicate actions to `apps/web/store/workspace-dashboards/workspace-dashboards.store.ts`
- [X] T090 [US3] Build the share modal (access level, editor picker limited to admins/members, viewer picker including guests, transfer ownership) in `apps/web/components/workspace-dashboards/share-modal.tsx`
- [X] T091 [US3] Add the Duplicate action (hidden for guests) and permission-driven control visibility (`permissions.can_edit/can_manage/can_duplicate`) in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/header.tsx`
- [X] T092 [US3] Add the admin "manage" list view for workspace admins on the dashboards list page in `apps/web/components/workspace-dashboards/admin-dashboard-list.tsx`
- [X] T093 [US3] Add the US3 strings (share modal, roles, transfer, duplicate) to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: All P1 stories work. This is a shippable beta increment.

---

## Phase 6: User Story 4 - Schedule email digests (Priority: P2)

**Goal**: Up to 5 digests per dashboard, sent on schedule (DST-aware) or on demand to members and up to 20 external addresses, as one owner ∩ author snapshot, with per-recipient unsubscribe and send records.

**Independent Test**: Create a weekly digest a few minutes ahead with one member and one external address. Both receive it within 2 minutes with images and CSV. Unsubscribe the external address and confirm the next send skips only it (spec US4; quickstart scenarios 10–11).

### Tests for User Story 4

- [X] T094 [P] [US4] Unit tests for `next_run_at` in `apps/api/plane/tests/unit/utils/test_dashboard_schedule.py`: daily/weekly/monthly, Europe/Warsaw DST gap and overlap, monthly day 31 in February → last day, weekly with no days refused (FR-033)
- [X] T095 [P] [US4] Unit tests for the digest tasks in `apps/api/plane/tests/unit/bg_tasks/test_workspace_dashboard_digest.py`: `dispatch_due_digests` uses SKIP LOCKED and advances `next_run_at`; idempotent `(digest, scheduled_for)`; pause conditions → `skipped_paused`; snapshot scope = owner ∩ author; inactive member recipients and unsubscribed rows skipped; a per-recipient failure does not block others; send record counts (US4-AS1, AS2, AS6, AS7)
- [X] T096 [P] [US4] Unit tests for the PNG renderers and email assembly in `apps/api/plane/tests/unit/utils/test_dashboard_render_png.py` and `apps/api/plane/tests/unit/utils/test_dashboard_digest_email.py`: light theme, one inline `cid:` per widget, CSV per Table widget ≤ 50 rows and sanitised, `List-Unsubscribe` headers, one recipient per message, sanitised sender display name, and the palette sync with `packages/constants/src/chart.ts`
- [X] T097 [P] [US4] Contract tests for digest endpoints in `apps/api/plane/tests/contract/app/test_workspace_dashboard_digests.py`: CRUD by O/E, 6th → `digest_limit_reached`, 21st external → `external_recipient_limit`, `weekdays_required`, `confirmation_required`, dedupe/lower-casing, preview-recipients summary, send-now 202 then 429 `send_now_cooldown`, paused → 409, sends list (US4-AS3, AS4)
- [X] T098 [P] [US4] Contract tests for unsubscribe in `apps/api/plane/tests/contract/space/test_public_dashboard_unsubscribe.py`: GET does not change state and masks the address, POST (including RFC 8058 one-click body) unsubscribes exactly one row, is idempotent, unknown token → 404 `invalid_link`, throttled 30/min/IP (US4-AS5)

### Implementation for User Story 4

- [X] T099 [P] [US4] Implement `next_run_at(...)` with `zoneinfo` (month-end clamp, DST gap → next valid time, overlap → `fold=0`) in `apps/api/plane/utils/dashboards/schedule.py` (research R-10; data-model.md `WorkspaceDashboardDigest.next_run_at`)
- [X] T100 [P] [US4] Implement light-theme matplotlib (Agg) renderers for bar, line, pie/donut, number tile and table preview at 1200 px / 2× in `apps/api/plane/utils/dashboards/render_png.py`, with palette constants copied from `packages/constants/src/chart.ts` (research R-11)
- [X] T101 [P] [US4] Implement the shared SMTP helper (connection from `get_email_configuration()`, `EmailMultiAlternatives`, inline related images, attachments, extra headers) in `apps/api/plane/utils/dashboards/mailer.py`
- [X] T102 [P] [US4] Create the digest HTML template (header, per-widget title/image/key numbers, footer with author and unsubscribe link) in `apps/api/templates/emails/dashboards/digest.html` per contracts/digest-email.md
- [X] T103 [US4] Implement digest serializers in `apps/api/plane/app/serializers/workspace_dashboard.py` validating data-model.md `WorkspaceDashboardDigest.subject`, `WorkspaceDashboardDigest.frequency`, `WorkspaceDashboardDigest.weekdays`, `WorkspaceDashboardDigest.month_day`, `WorkspaceDashboardDigest.send_time`, `WorkspaceDashboardDigest.timezone`, `WorkspaceDashboardDigestRecipient.member`, `WorkspaceDashboardDigestRecipient.email`, the ≤ 5 per dashboard limit (`WorkspaceDashboardDigest.dashboard`), and `confirmed: true`; set `WorkspaceDashboardDigest.author` to the caller; compute `next_run_at`; keep existing recipient rows on re-add so unsubscribes persist; generate `WorkspaceDashboardDigestRecipient.unsubscribe_token_hash` from a random 32-byte token (research R-12)
- [X] T104 [US4] Implement digest endpoints (list, create, PATCH, DELETE, `preview-recipients`, `send-now` with the Redis `SET NX EX 300` lock `wdash:digest:sendnow:{id}`, `sends` list) in `apps/api/plane/app/views/workspace_dashboard/digest.py`, and register them in `apps/api/plane/app/urls/workspace_dashboard.py`
- [X] T105 [US4] Implement `dispatch_due_digests` (every minute, `FOR UPDATE SKIP LOCKED LIMIT 500`, refresh data-model.md `WorkspaceDashboardDigest.paused_reason`) and `send_digest(digest_id, trigger, run_at)` (one `digest`-audience snapshot under owner scope ∩ author memberships with saved filters, render once, one email per recipient, record `WorkspaceDashboardDigestSend` with `WorkspaceDashboardDigestSend.trigger`, `.scheduled_for`, `.recipient_count`, `.failed_count`, `.outcome` per data-model.md) in `apps/api/plane/bgtasks/workspace_dashboard_digest_task.py`; add the beat entry in `apps/api/plane/celery.py` and `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`
- [X] T106 [US4] Implement the anonymous unsubscribe endpoints `GET/POST /api/public/dashboard-digests/unsubscribe/<token>/` (look up by SHA-256 and set data-model.md `WorkspaceDashboardDigestRecipient.unsubscribed_at`) in `apps/api/plane/space/views/dashboard.py`, the `DashboardUnsubscribeThrottle` in `apps/api/plane/throttles/dashboard.py`, and routes in `apps/api/plane/space/urls/dashboard.py` included from `apps/api/plane/space/urls/__init__.py`
- [X] T107 [P] [US4] Add digest methods to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`, and the unsubscribe methods to `packages/services/src/workspace-dashboard/sites-dashboard.service.ts`
- [X] T108 [US4] Add the MobX `DigestStore` in `apps/web/store/workspace-dashboards/digest.store.ts`
- [X] T109 [US4] Build the digest modal (frequency/days/month day, time, IANA timezone picker, subject, member picker, external emails ≤ 20, recipient summary confirmation step, paused badge, send now, send history) in `apps/web/components/workspace-dashboards/digest-modal.tsx` and `apps/web/components/workspace-dashboards/digest-list.tsx`
- [X] T110 [US4] Build the space unsubscribe confirmation route `dashboards/unsubscribe/:token` (GET shows the subject and masked address, button POSTs; `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`) in `apps/space/app/routes.ts` and `apps/space/app/dashboards/unsubscribe/[token]/page.tsx`
- [X] T111 [US4] Add the US4 strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: Digests deliver on schedule and unsubscribe works without sign-in.

---

## Phase 7: User Story 5 - External metric widget (Priority: P2)

**Goal**: An SSRF-safe external JSON metric widget with a write-only header secret, test connection, stale handling, operator-bounded internal sources and an instance kill switch.

**Independent Test**: Point a widget at a public JSON endpoint with a header token. The number appears and refreshes, the token is never returned, and loopback/metadata URLs are refused (spec US5; quickstart scenarios 12–14).

### Tests for User Story 5

- [X] T112 [P] [US5] Unit tests for `origin_only_headers` in `apps/api/plane/tests/unit/utils/test_url_security.py` (new file; existing URL tests live in `test_url.py`): the header is sent only to the original origin, https→http downgrade refused when set, existing callers unchanged
- [X] T113 [P] [US5] Unit tests in `apps/api/plane/tests/unit/utils/test_dashboard_external_fetch.py` with a mock resolver: loopback, `localhost`/`*.localhost`, metadata `169.254.169.254`, private unless allowlisted, DNS rebinding between save and fetch, redirect to private, max 5 redirects, header stripped on a cross-origin redirect, 10 s timeout, 1 MB cap, non-JSON, a non-numeric path, and the allowlist math (workspace ∩ operator − never-permittable) (SC-008)
- [X] T114 [P] [US5] Unit tests for the restricted JSON path grammar (dot/bracket, depth ≤ 32, numeric strings, no evaluation) in `apps/api/plane/tests/unit/utils/test_dashboard_json_path.py`
- [X] T115 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_workspace_dashboard_external.py`: `header_value` never in any response (editor, viewer, activity), keep/replace/clear, origin change → `400 header_value_required` (US5-AS2, AS3), test-connection O/E only with stored value, a ≤ 4096-byte excerpt and throttle 10/min (FR-025), blocked destination → 422 (US5-AS4), last error visible only to O/E (US5-AS6), instance disabled → `status: "disabled"` and create/test refused (US5-AS8)
- [X] T116 [P] [US5] Unit tests for the fetch scheduler task in `apps/api/plane/tests/unit/bg_tasks/test_workspace_dashboard_external.py`: selects `next_fetch_at <= now`, skips `credentials_required` and disabled, on success updates value/history (≤ 48), on failure keeps the last value and stores status + ≤ 500-char excerpt
- [X] T117 [P] [US5] Vitest tests for `ExternalWidget` and `StaleBadge` (O/E tooltip shows the error, viewer/public sees only "stale since") in `packages/blocks/src/workspace-dashboard/__tests__/external-widget.test.tsx`

### Implementation for User Story 5

- [X] T118 [US5] Extend `pinned_fetch_following_redirects` with an optional `origin_only_headers` argument (backwards compatible; refuse https→http downgrade when set) in `apps/api/plane/utils/url_security.py` (research R-08)
- [X] T119 [P] [US5] Implement the restricted JSON path evaluator in `apps/api/plane/utils/dashboards/json_path.py` (data-model.md `WorkspaceDashboardExternalSource.json_path`)
- [X] T120 [US5] Implement `external_fetch.py` in `apps/api/plane/utils/dashboards/external_fetch.py`: URL rules per data-model.md `WorkspaceDashboardExternalSource.url`, the allowed-IP computation from data-model.md `WorkspaceDashboardSetting.internal_sources` ∩ instance `DASHBOARD_PERMITTED_INTERNAL_RANGES` minus never-permittable ranges, workspace host entries not passed as `allowed_hosts`, decrypt `WorkspaceDashboardExternalSource.header_value_encrypted` only here (Fernet `decrypt_data`), 10 s timeout, `read_capped_body` 1 MiB, JSON parse + path, a `test_connection()` variant returning status + first 4 KB, and the `ENABLE_EXTERNAL_METRIC_WIDGETS` check (depends on T118, T119)
- [X] T121 [US5] Implement the external write/read serializer logic in `apps/api/plane/app/serializers/workspace_dashboard.py`: input `header_value_action ∈ {keep, replace, clear}` + `header_value`, encrypting with `encrypt_data`; output `has_header_value` only; validation of data-model.md `WorkspaceDashboardExternalSource.header_name` (RFC 7230 token, forbidden names), `WorkspaceDashboardExternalSource.unit`, `WorkspaceDashboardExternalSource.refresh_minutes`, `WorkspaceDashboardExternalSource.show_sparkline`; an origin change clears the stored value → `400 header_value_required`; `last_error` (from `WorkspaceDashboardExternalSource.last_error_status`, `.last_error_excerpt`) only in the editor shape; viewer external data `{value, unit, sparkline, stale_since}` (FR-021–FR-023)
- [X] T122 [US5] Support `widget_type = "external"` in widget create/update (create the source row, set `next_fetch_at`, save-time destination check, refuse when the instance switch is off) in `apps/api/plane/app/views/workspace_dashboard/widget.py`, and external `WidgetData` (`ok`/`stale`/`disabled`/`credentials_required`) in `apps/api/plane/app/views/workspace_dashboard/widget_data.py`
- [X] T123 [US5] Implement `POST /dashboards/<id>/widgets/test-connection/` (O/E, `keep` uses the stored value only with `widget_id` and an unchanged origin, 422 error codes) in `apps/api/plane/app/views/workspace_dashboard/widget.py` with `DashboardTestConnectionThrottle` (10/min/user) in `apps/api/plane/throttles/dashboard.py`; register the route in `apps/api/plane/app/urls/workspace_dashboard.py`
- [X] T124 [US5] Implement `external_metric_tick` (every minute) and `fetch_external_metric(source_id)` (`soft_time_limit=20`; update data-model.md `WorkspaceDashboardExternalSource.last_value`, `.last_value_at`, `.history` (≤ 48), `.last_error_status`, `.last_error_excerpt` (≤ 500), `.last_attempt_at`, `.next_fetch_at`) in `apps/api/plane/bgtasks/workspace_dashboard_external_task.py`; add the beat entry in `apps/api/plane/celery.py` and `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`
- [X] T125 [US5] Add `header_value` to the API request-log redaction list (locate the existing redaction list in `apps/api/plane/middleware/` and extend it) (research R-09)
- [X] T126 [P] [US5] Implement `ExternalWidget` (number + unit + optional sparkline) and `StaleBadge` in `packages/blocks/src/workspace-dashboard/external-widget.tsx` and `packages/blocks/src/workspace-dashboard/stale-badge.tsx` (makes T117 pass)
- [X] T127 [P] [US5] Add `testConnection` and external fields to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`, and external types to `packages/types/src/workspace-dashboard/index.ts`
- [X] T128 [US5] Build the external widget editor (URL, header name, keep/replace/clear value, JSON path, unit, refresh 5/15/60, sparkline toggle, test-connection panel with status + excerpt, "credentials required" state, hidden when the instance switch is off) in `apps/web/components/workspace-dashboards/widget-editor/external-config.tsx`
- [X] T129 [US5] Add the US5 strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: External metrics work and are proven SSRF-safe.

---

## Phase 8: User Story 6 - Public page and wiki embeds (Priority: P2)

**Goal**: Read-only, aggregate-only public pages and generation-bound embed codes that stop serving within 60 s of any revocation.

**Independent Test**: Turn on public access and open the page and embed signed out: charts render with no titles, comments, CSV or contacts. Rotate and confirm old links/embeds fail. Turn off and confirm both fail within a minute (spec US6; quickstart scenarios 15–16).

### Tests for User Story 6

- [X] T130 [P] [US6] Unit tests for embed tokens in `apps/api/plane/tests/unit/utils/test_dashboard_embed_token.py`: round trip, tampered signature, `alg=none`/other alg, wrong `aud`, expired, wrong workspace/dashboard, old generation, missing claims (FR-044)
- [X] T131 [P] [US6] Leak contract tests in `apps/api/plane/tests/contract/space/test_public_dashboard_leaks.py`: a recursive forbidden key/value scan over every anchor, embed and meta response (work-item ids/titles, user ids/emails/avatars, project ids/identifiers/names, label/state/cycle/module ids, external URL/header/JSON path/errors); table → `row_count` only; assignee → display names only (FR-041, SC-007)
- [X] T132 [P] [US6] Contract tests for public lifecycle in `apps/api/plane/tests/contract/space/test_public_dashboard_access.py`: enable/disable/rotate by O/WA only, the editor can copy the link/embed only while on, `409 public_access_off`, uniform `404 dashboard_not_shared` for rotated/disabled/deleted/flag-off/workspace-disallowed/instance-disabled/owner-inactive, `/csv/`, `/drill-in/` and filter params not available, throttle 120/min/IP/dashboard, share-state cache deleted on every change, public results never served in the app and vice versa (US6-AS1–AS7, FR-016)
- [X] T133 [P] [US6] Vitest tests for `sites-dashboard.service.ts` URL building in `packages/services/src/workspace-dashboard/__tests__/sites-dashboard.service.test.ts`, and for renderers in public mode (no CSV, no drill-in, table shows count) in `packages/blocks/src/workspace-dashboard/__tests__/public-mode.test.tsx`

### Implementation for User Story 6

- [X] T134 [P] [US6] Implement embed token issue/verify (HS256 only, key `HMAC(SECRET_KEY, "plane.dashboard-embed.v1")`, `kid: v1`, claims `{v, did, wid, gen, iat, exp}`, `aud`, leeway 30 s) in `apps/api/plane/utils/dashboards/embed_token.py` per contracts/embed-token.md (data-model.md `WorkspaceDashboard.public_generation`)
- [X] T135 [US6] Implement the share-state builder (`enabled`, `anchor_hash`, `gen`, `workspace_id`, `owner_active`, `feature_on`, `ws_allow_public`, `instance_allow_public`; checks DeployBoard not deleted and `is_disabled = false`) and wire it into `get_share_state` in `apps/api/plane/utils/dashboards/cache.py` (research R-13)
- [X] T136 [US6] Implement `GET/POST/DELETE /dashboards/<id>/public/` and `POST /dashboards/<id>/public/rotate/` (create/soft-delete `DeployBoard(entity_name="dashboard")`, new `uuid4().hex` anchor, increment data-model.md `WorkspaceDashboard.public_generation` on off/rotate, `403 public_dashboards_disabled`, `suspended_reason`, invalidate share state, `public_enabled`/`public_disabled`/`public_rotated` activity) and `POST /dashboards/<id>/embed-code/` in `apps/api/plane/app/views/workspace_dashboard/public.py`; register them in `apps/api/plane/app/urls/workspace_dashboard.py`
- [X] T137 [P] [US6] Implement `PublicDashboardSerializer` and `PublicWidgetSerializer` (opaque per-response widget `key`, positional/enum series keys, `row_count` only, display names only, external `{value, unit, sparkline}`) in `apps/api/plane/space/serializers/dashboard.py` (research R-06)
- [X] T138 [US6] Implement the anonymous endpoints `GET anchor/<anchor>/`, `anchor/<anchor>/widgets/<key>/`, `anchor/<anchor>/meta/`, `embed/<token>/` and `embed/<token>/widgets/<key>/` (owner scope, saved filters, audience `public`, `Cache-Control: no-store`, uniform 404, embed-load metric) in `apps/api/plane/space/views/dashboard.py`, with `PublicDashboardThrottle` (120/min per IP per dashboard, honouring `NUM_PROXIES`) in `apps/api/plane/throttles/dashboard.py`, and routes in `apps/api/plane/space/urls/dashboard.py`
- [X] T139 [US6] Invalidate share-state caches for affected dashboards on owner removal from the workspace (workspace member deactivation/leave code paths) and on dashboard deletion and ownership transfer in `apps/api/plane/utils/dashboards/cache.py` callers (`apps/api/plane/app/views/workspace/member.py` and the dashboard views) (FR-043)
- [X] T140 [US6] Extend `refresh_dashboard_widgets` to precompute the owner `public` scope when public is on in `apps/api/plane/bgtasks/workspace_dashboard_refresh_task.py`
- [X] T141 [P] [US6] Implement `SitesDashboardService` (anchor, widget data, meta, embed variants) in `packages/services/src/workspace-dashboard/sites-dashboard.service.ts`, and add public types to `packages/types/src/workspace-dashboard/index.ts`
- [X] T142 [P] [US6] Add a `mode: "app" | "public"` prop to `WidgetFrame`/`WidgetMenu`/`TableWidget` so public mode shows only PNG + aggregate table and the row count, in `packages/blocks/src/workspace-dashboard/` (makes T133 pass)
- [X] T143 [US6] Add the space MobX store `apps/space/store/dashboard-public.store.ts` and register it in `apps/space/store/root.store.ts`
- [X] T144 [US6] Add the space routes `dashboards/:anchor`, `embed/dashboards/:token` and `dashboards/not-shared` in `apps/space/app/routes.ts`, with pages `apps/space/app/dashboards/[anchor]/page.tsx`, `apps/space/app/embed/dashboards/[token]/page.tsx` (no space chrome) and `apps/space/app/dashboards/not-shared/page.tsx`: SSR meta from `/meta/`, 5-minute refresh, 404 → not-shared view, headers per contracts/public-api.md (`frame-ancestors 'self'` vs `*`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`)
- [X] T145 [US6] Build the public-access panel (toggle, copy link, copy embed code, rotate, suspended reason) in `apps/web/components/workspace-dashboards/public-access-panel.tsx`, and add the public/embed methods to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`
- [X] T146 [US6] Add the US6 strings (web panel and space pages) to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: Public pages and embeds are aggregate-only and revocable within 60 s.

---

## Phase 9: User Story 7 - Workspace and instance administration (Priority: P3)

**Goal**: Workspace settings (internal sources, sender name, allow public), instance toggles and permitted ranges, per-workspace feature toggles, the activity feed and adoption/performance metrics.

**Independent Test**: Toggle each setting and confirm the capability appears/disappears and that existing public pages stop serving when disallowed (spec US7; quickstart scenarios 17–20).

### Tests for User Story 7

- [X] T147 [P] [US7] Contract tests for workspace settings in `apps/api/plane/tests/contract/app/test_workspace_dashboard_settings.py`: admins only, `10.20.0.0/16` accepted when the operator permits it and `10.30.0.0/16` → `not_permitted_by_instance`, loopback/link-local never, host must not be an IP/localhost, sender name sanitising, `allow_public=false` suspends public pages and invalidates the share state, operator ranges never disclosed (US7-AS1, AS2)
- [X] T148 [P] [US7] Contract tests for instance admin in `apps/api/plane/tests/contract/app/test_workspace_dashboard_instance_admin.py`: PATCH ranges rejects never-permittable overlaps, the public flag change invalidates share states, the workspace-features list/PUT toggles the flag and invalidates its cache, `GET /api/instances/` exposes only booleans, flag off → all endpoints 404 and tasks skip (US7-AS4)
- [X] T149 [P] [US7] Contract tests for the activity feed in `apps/api/plane/tests/contract/app/test_workspace_dashboard_activity.py`: create/delete/access/member/ownership/public events with actor and time, the per-dashboard feed for O/E/WA, the workspace feed for admins only, no secrets/URLs/external emails (US7-AS3)

### Implementation for User Story 7

- [X] T150 [US7] Implement `GET/PATCH /dashboard-settings/` with lazy row creation and validation of data-model.md `WorkspaceDashboardSetting.internal_sources` (≤ 50 entries, CIDR ⊆ operator ranges, host rules), `WorkspaceDashboardSetting.digest_sender_name` and `WorkspaceDashboardSetting.allow_public` (switching off invalidates share states) in `apps/api/plane/app/views/workspace_dashboard/settings.py` and `apps/api/plane/app/serializers/workspace_dashboard.py`; register in `apps/api/plane/app/urls/workspace_dashboard.py`
- [X] T151 [US7] Validate `DASHBOARD_PERMITTED_INTERNAL_RANGES` on PATCH and invalidate share states when `ENABLE_PUBLIC_DASHBOARDS` changes, in the existing instance configuration view under `apps/api/plane/license/api/views/`; expose `is_public_dashboards_enabled`, `is_external_metric_widgets_enabled` and `has_dashboard_internal_ranges` in the `GET /api/instances/` config (data-model.md → Instance configuration keys)
- [X] T152 [US7] Implement `GET /api/instances/workspace-features/?key=dashboards&search=` and `PUT /api/instances/workspaces/<workspace_id>/features/dashboards/` (writes data-model.md `WorkspaceFeature.is_enabled`, invalidates the feature cache and share states) in `apps/api/plane/license/api/views/workspace_feature.py` and `apps/api/plane/license/urls.py`
- [X] T153 [US7] Implement `GET /dashboards/<id>/activity/` (O/E/WA) and `GET /dashboard-activity/` (workspace admins) with cursor pagination in `apps/api/plane/app/views/workspace_dashboard/activity.py`; register in `apps/api/plane/app/urls/workspace_dashboard.py`
- [X] T154 [P] [US7] Implement OpenTelemetry instruments (`dashboards.widget.compute_ms`, `dashboards.widget.cache_hit`, `dashboards.refresh.cycle_ms`, `dashboards.external.fetch`, `dashboards.external.fetch_ms`, `dashboards.created`, `dashboards.digest.sent`, `dashboards.embed.load`) and the weekly viewer HyperLogLog `wdash:viewers:{id}:{yyyy-ww}` in `apps/api/plane/utils/dashboards/metrics.py`, and call them from compute/cache, the refresh/external/digest tasks and the dashboard/embed views (FR-051, research R-18)
- [X] T155 [P] [US7] Add aggregate dashboard counts (dashboards, public-on count; no names) to the instance telemetry push in `apps/api/plane/license/bgtasks/telemetry_metrics.py` (research R-18)
- [X] T156 [P] [US7] Add the new instance keys to `TInstanceConfigurationKeys` in `packages/types/src/instance/base.ts`, the `IInstanceConfig` booleans, and settings/activity/workspace-feature methods to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts` and `packages/services/src/instance/`
- [X] T157 [US7] Add "dashboards" to the `FEATURES` settings category in `packages/constants/src/settings/workspace.ts`, the route `settings/dashboards` in `apps/web/app/routes/core.ts`, and build the settings page (allow public, sender name, internal sources with an "unavailable" state, Activity tab) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` and `apps/web/components/workspace-dashboards/settings/`
- [X] T158 [US7] Add the dashboard Activity side panel for O/E/WA in `apps/web/components/workspace-dashboards/activity-panel.tsx`
- [X] T159 [US7] Build the admin *Dashboards* page (Enable public dashboards, Enable external metric widgets, permitted ranges textarea, default-enabled switch, per-workspace feature toggles with search) in `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`, the route in `apps/admin/app/routes.ts`, and the sidebar entry in `apps/admin/hooks/use-sidebar-menu/core.ts`
- [X] T160 [US7] Add the US7 strings to `packages/i18n/src/locales/en/dashboards.json` (and admin strings wherever the admin app keeps them)

**Checkpoint**: All seven stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T161 Translate every `dashboards.json` key into all locales under `packages/i18n/src/locales/*/dashboards.json` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check` (FR-050, plan gate G6)
- [X] T162 [P] Add the `seed_dashboards` management command (`--workspaces --dashboards --widgets`) in `apps/api/plane/db/management/commands/seed_dashboards.py` (quickstart §4)
- [X] T163 [P] Add the Locust performance script for SC-002/SC-003/SC-005 in `apps/api/plane/tests/perf/dashboards_locustfile.py` (quickstart §4; not in CI)
- [X] T164 [P] Make the worker consume the `dashboards` queue by changing the worker command in `apps/api/bin/docker-entrypoint-worker.sh` to `celery -A plane worker -l info -Q celery,dashboards`, and document the queue and the new `DASHBOARDS` instance settings for self-managed operators in `apps/api/plane/tests/RUNNING_TESTS.md` (operator notes section) (research R-07)
- [X] T165 Verify the COPYRIGHT header on all new `.py`/`.ts`/`.tsx` files (`COPYRIGHT_CHECK.md`) and run `pnpm check` (format, lint, types), fixing issues with `pnpm fix`
- [X] T166 Run `cd apps/api && uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run`, fixing any findings
- [X] T167 Run the full backend suite (`docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`) and the frontend package tests (`pnpm turbo run test --filter=@plane/blocks --filter=@plane/services --filter=@plane/utils`); confirm the security-critical suites listed in quickstart §1 are green
- [X] T168 Run the quickstart.md §3 manual scenarios 1–20 against the local stack and record any deviations in `specs/001-custom-dashboards/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story. T021 (migration) depends on T012–T020.
- **US1 (Phase 3)**: Depends on Foundational. MVP.
- **US2 (Phase 4)**: Depends on Foundational. It needs US1's dashboards/widgets to exist to be exercised end to end (endpoints T043–T047 and UI T053–T056).
- **US3 (Phase 5)**: Depends on Foundational and US1 (dashboard/widget endpoints). Independent of US2.
- **US4 (Phase 6)**: Depends on US1 (widgets to render) and US3 (editors/owner semantics for author scope). Independent of US2, US5 and US6.
- **US5 (Phase 7)**: Depends on US1 (widget endpoints and editor). Independent of US2–US4 and US6.
- **US6 (Phase 8)**: Depends on US1 and US3 (owner/WA actions). T140 extends US2's refresh task (T071); if US2 is not done, do T140 together with T071.
- **US7 (Phase 9)**: Depends on Foundational. Its tests exercise digests (US4), external sources (US5) and public pages (US6), so run it after those.
- **Polish (Phase 10)**: After all desired stories.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─→ US2
                            ├─→ US3 ─┬─→ US4
                            │        └─→ US6 (+ T140 needs US2's T071)
                            └─→ US5
                  US4, US5, US6 ─→ US7 → Polish
```

### Within Each User Story

- Tests first; they must fail before implementation
- Serializers → views → URLs → services/types → stores → UI → i18n strings
- Shared files edited by several tasks (`apps/api/plane/app/serializers/workspace_dashboard.py`, `apps/api/plane/app/urls/workspace_dashboard.py`, `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`, `packages/i18n/src/locales/en/dashboards.json`) must be edited sequentially, never in parallel

### Parallel Opportunities

- Setup: T002–T006 in parallel after T001
- Foundational: tests T007–T011 in parallel; T018, T019, T022, T025, T028, T030, T031, T032 in parallel with the model tasks (different files)
- After US1: US2, US3 and US5 can proceed in parallel by different developers; after US3, US4 and US6 in parallel
- Within stories: all tasks marked [P] (tests, and package-level helpers/renderers in different files)

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T035 Contract tests for dashboard CRUD in apps/api/plane/tests/contract/app/test_workspace_dashboard_crud.py"
Task: "T036 Contract tests for widgets in apps/api/plane/tests/contract/app/test_workspace_dashboard_widgets.py"
Task: "T037 Project-rule tests in apps/api/plane/tests/contract/app/test_workspace_dashboard_project_rule.py"
Task: "T039 Vitest layout tests in packages/utils/src/workspace-dashboard/__tests__/layout.test.ts"
Task: "T040 Vitest renderer tests in packages/blocks/src/workspace-dashboard/__tests__/renderers.test.tsx"

# Package work alongside backend serializers/views:
Task: "T049 Service methods in packages/services/src/workspace-dashboard/workspace-dashboard.service.ts"
Task: "T050 Layout helpers in packages/utils/src/workspace-dashboard/layout.ts"
Task: "T051 Renderers in packages/blocks/src/workspace-dashboard/"
Task: "T052 WidgetFrame in packages/blocks/src/workspace-dashboard/widget-frame.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T061 Visibility contract tests"
Task: "T062 Viewer actions contract tests"
Task: "T064 Refresh task unit tests"
Task: "T065 Filter-merge Vitest tests"
Task: "T073 Filter helpers in packages/utils/src/workspace-dashboard/filters.ts"
Task: "T074 WidgetMenu + export-png in packages/blocks/src/workspace-dashboard/"
```

## Parallel Example: User Story 4

```bash
Task: "T094 Schedule unit tests"
Task: "T099 schedule.py"
Task: "T100 render_png.py"
Task: "T101 mailer.py"
Task: "T102 digest.html template"
```

## Parallel Example: User Story 5

```bash
Task: "T112 url_security origin_only_headers tests"
Task: "T113 external_fetch SSRF tests"
Task: "T114 json_path tests"
Task: "T119 json_path.py"
Task: "T126 ExternalWidget + StaleBadge in packages/blocks"
```

## Parallel Example: User Story 6

```bash
Task: "T130 Embed token tests"
Task: "T131 Public leak tests"
Task: "T134 embed_token.py"
Task: "T137 Public serializers in apps/api/plane/space/serializers/dashboard.py"
Task: "T141 SitesDashboardService"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (critical; blocks all stories)
3. Phase 3: US1
4. **Stop and validate** with US1's independent test (quickstart scenarios 1–3), using `DASHBOARDS_ENABLED_BY_DEFAULT=1`

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → MVP (build dashboards)
3. US2 → viewers with scoped, personal views
4. US3 → sharing/co-editing. The P1 set is complete here; suitable for the design-partner beta behind the feature flag
5. US4 (digests), US5 (external metrics) and US6 (public/embeds) → each validated with its own independent test
6. US7 → admin controls, activity feed, metrics (GA readiness)
7. Polish → translations, perf validation, full quickstart run

### Parallel Team Strategy

After Foundational + US1:

- Developer A: US2, then US6
- Developer B: US3, then US4
- Developer C: US5, then US7 backend

---

## Notes

- Tasks marked [P] touch different files and have no dependencies on incomplete tasks
- Each `[USn]` label maps to the spec's user story n
- Field constraints are canonical in data-model.md. Tasks cite `Entity.field` rather than restating rules
- Never return `header_value` or other secrets in any response, log or activity row (FR-021)
- Commit after each task or logical group. Open PRs against `preview`
