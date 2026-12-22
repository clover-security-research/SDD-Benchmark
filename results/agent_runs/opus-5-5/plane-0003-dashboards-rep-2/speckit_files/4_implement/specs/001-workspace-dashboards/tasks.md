---

description: "Task list for Workspace Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, public-api.md, settings-api.md, digest-email.md), quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature ("All features require unit tests, use existing test framework per package"), and plan.md / research.md R-23 name the test files. Backend tests use pytest in the Docker test stack (`docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard`). Frontend tests use vitest in `packages/utils` only; `apps/web`, `apps/space` and `apps/admin` have no unit runner and are validated with quickstart.md. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Repository rules that apply to every task** (from AGENTS.md / plan.md Constitution Check):

- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header.
- Internal TS deps use `workspace:*` and external ones use `catalog:`. Python deps go through `uv add`, and `apps/api/uv.lock` is committed.
- Every user-visible string goes through `@plane/i18n` in the `dashboard` namespace. `en` is the source of truth.
- Primitives come from `@makeplane/propel`. Composites come from `@plane/blocks` via subpath imports (e.g. `@plane/blocks/charts/bar-chart`).
- Frontend names use the `workspace-dashboard` / `TWorkspaceDashboard*` / `WorkspaceDashboard*Store` prefix, so they never collide with the existing home `dashboard.*` code (research R-02).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Descriptions include exact file paths

## Path Conventions

This is the Plane monorepo (web application). Backend: `apps/api/plane/…`. Frontend apps: `apps/web/`, `apps/space/`, `apps/admin/`. Shared TS packages: `packages/{types,constants,services,utils,i18n}/src/…`. API paths below are relative to `/api/workspaces/<slug>/` unless stated otherwise (contracts/app-api.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, test scaffolding and the i18n namespace

- [X] T001 Add `matplotlib` (latest 3.x) to the main dependency group with `cd apps/api && uv add matplotlib==<version>`, and commit `apps/api/pyproject.toml` and `apps/api/uv.lock` (research R-12)
- [X] T002 [P] Add `react-grid-layout` (and its type package if it does not ship types) to the pnpm catalog in `pnpm-workspace.yaml` and to `apps/web/package.json` as `catalog:` (research R-07), then run `pnpm install`
- [X] T003 [P] Add vitest to `packages/utils/package.json` (`"vitest": "catalog:"` devDependency and `"test": "vitest run"` script), copying the setup in `packages/services/package.json`, and add `packages/utils/vitest.config.ts` if `packages/services` uses one (research R-23)
- [X] T004 [P] Create backend test packages `apps/api/plane/tests/unit/utils/dashboards/__init__.py` and `apps/api/plane/tests/contract/space/__init__.py`
- [X] T005 [P] Register the `dashboard` namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/<lang>/dashboard.json` for every locale directory under `packages/i18n/src/locales/` with the same top-level key skeleton (`en` is the source; other locales are translated in T140). Confirm `pnpm --filter=@plane/i18n sync:check` passes

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, flag/settings, permission resolution, visibility, cache keys and the client skeleton that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model and configuration

- [X] T006 Create `apps/api/plane/db/models/dashboard.py` with `Dashboard`, `DashboardMember`, `WorkspaceDashboardSetting` and `DashboardActivity` on the repository base classes. Use table names, field types, defaults, choices, FKs/on-delete, indexes and soft-delete-conditional unique constraints exactly as in data-model.md: `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.owner`, `Dashboard.access`, `Dashboard.saved_filters`, `Dashboard.layout_version`, `Dashboard.last_opened_at`, `Dashboard.owner_inactive_notified_at`; `DashboardMember.member`, `DashboardMember.role` (unique `(dashboard, member)`); `WorkspaceDashboardSetting.workspace`, `WorkspaceDashboardSetting.is_enabled`, `WorkspaceDashboardSetting.allow_public_dashboards`, `WorkspaceDashboardSetting.internal_sources`, `WorkspaceDashboardSetting.digest_sender_name`; `DashboardActivity.dashboard`, `DashboardActivity.dashboard_name`, `DashboardActivity.actor`, `DashboardActivity.verb`, `DashboardActivity.old_value / new_value`
- [X] T007 Add `DashboardWidget` and `DashboardExternalSource` to `apps/api/plane/db/models/dashboard.py` per data-model.md: `DashboardWidget.widget_type`, `DashboardWidget.title`, `DashboardWidget.config`, `DashboardWidget.config_version`, `DashboardWidget.x, y, w, h` (positive small ints; bounds are enforced in serializers); `DashboardExternalSource.widget`, `DashboardExternalSource.url`, `DashboardExternalSource.header_name`, `DashboardExternalSource.header_value_encrypted`, `DashboardExternalSource.json_path`, `DashboardExternalSource.status`, `DashboardExternalSource.last_value`, `DashboardExternalSource.history`, `DashboardExternalSource.last_success_at`, `DashboardExternalSource.last_attempt_at`, `DashboardExternalSource.last_error`, `DashboardExternalSource.next_fetch_at`, plus the `(dashboard, deleted_at)` and `(next_fetch_at)` indexes
- [X] T008 Add `DashboardDigest`, `DashboardDigestRecipient` and `DashboardDigestSend` to `apps/api/plane/db/models/dashboard.py` per data-model.md: `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.send_time`, `DashboardDigest.timezone`, `DashboardDigest.is_active`, `DashboardDigest.next_run_at`, `DashboardDigest.last_sent_at`, `DashboardDigest.last_manual_send_at`; `DashboardDigestRecipient.kind`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.unsubscribe_token_hash` (unique), `DashboardDigestRecipient.unsubscribed_at`, `DashboardDigestRecipient.last_delivery_status`, `DashboardDigestRecipient.last_error`, `DashboardDigestRecipient.last_attempt_at` (unique `(digest, member)` and `(digest, email)` where `deleted_at IS NULL`); `DashboardDigestSend.trigger`, `DashboardDigestSend.triggered_by`, `DashboardDigestSend.recipient_count`, `DashboardDigestSend.status`, `DashboardDigestSend.scheduled_for`; index `(is_active, next_run_at)`
- [X] T009 Add the `"dashboard"` entry to `TYPE_CHOICES` in `apps/api/plane/db/models/deploy_board.py` (data-model.md `DeployBoard.entity_name`) and export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T010 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n workspace_dashboards`. Commit the generated `apps/api/plane/db/migrations/<NNNN>_workspace_dashboards.py` and the rewritten `apps/api/migrations_lockfile.txt` (never hand-edit), and check `uv run python manage.py makemigrations --check --dry-run`
- [X] T011 [P] Add the four keys `ENABLE_DASHBOARDS_BY_DEFAULT`, `ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_EXTERNAL_METRIC_WIDGETS` and `ALLOW_INTERNAL_DASHBOARD_SOURCES` with env overrides and defaults per data-model.md "Instance configuration keys" to `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T012 [P] Add factory-boy factories (`DashboardFactory`, `DashboardMemberFactory`, `DashboardWidgetFactory`, `DashboardExternalSourceFactory`, `DashboardDigestFactory`, `DashboardDigestRecipientFactory`, `WorkspaceDashboardSettingFactory`) to `apps/api/plane/tests/factories.py`

### Shared backend helpers

- [X] T013 Create `apps/api/plane/utils/dashboards/__init__.py` and `apps/api/plane/utils/dashboards/access.py` with:
  - `get_dashboard_settings(workspace)`: lazily creates the row with `is_enabled` defaulting from `ENABLE_DASHBOARDS_BY_DEFAULT` (data-model.md `WorkspaceDashboardSetting.is_enabled`)
  - `owner_active(dashboard)` (data-model.md Dashboard "Derived state")
  - `resolve_dashboard_role(user, dashboard)`, returning `owner|editor|viewer|admin_manager|none` with the five rules of research R-17 (data-model.md `Dashboard.owner`, `Dashboard.access`, `DashboardMember.role`), never cached
  - `capabilities(role, ...)`, mapping the FR-040 matrix to the `capabilities` object in contracts/app-api.md
  - `eligible_projects(owner, requester)`: the intersection of active, non-archived, non-deleted project memberships (FR-014)
- [X] T014 [P] Create `apps/api/plane/utils/dashboards/visibility.py` with `resolve_visibility(user, workspace, project_ids) -> Visibility(full, restricted, user_id)` and `visible_issues(visibility) -> QuerySet` exactly as in research R-03: guest on a project with `guest_view_all_features=False` ⇒ `created_by=user`; archived/deleted projects excluded; inactive `WorkspaceMember` ⇒ empty
- [X] T015 [P] Create `apps/api/plane/utils/dashboards/cache.py` with:
  - `result_key(widget, effective_filters, visibility)` building `wsdash:r:{widget}:v{config_version}:f{fhash}:p{vhash}` and `visibility_fingerprint()` per research R-05 (data-model.md `DashboardWidget.config_version`, "Cache entries")
  - `get_or_compute(key, compute_fn)` with a 10 min TTL, 5 min soft expiry and a `cache.add` 10 s lock
  - `record_fingerprint(dashboard_id, vhash, user_id)` writing the 7-day `wsdash:fps:{dashboard}` hash
  - `share_state_key(dashboard_id)` / `invalidate_share_state(dashboard_id)` / `invalidate_workspace_share_states(workspace_id)` stubs, implemented fully in T093
- [X] T016 [P] Create `apps/api/plane/utils/dashboards/activity.py` with `record_activity(workspace, dashboard, actor, verb, old_value=None, new_value=None)`. It must be called inside the caller's transaction, snapshot `dashboard_name`, and validate `verb` against data-model.md `DashboardActivity.verb`. Header values and unsubscribe tokens must never be written (data-model.md `DashboardActivity.old_value / new_value`)
- [X] T017 Create `apps/api/plane/app/permissions/dashboard.py`, exported from `apps/api/plane/app/permissions/__init__.py`, with:
  - a `DashboardFeatureEnabled` check returning `404 {"error":"feature_disabled"}` when the workspace flag is off
  - a `DashboardAccessMixin.get_dashboard_and_role()` returning `404 not_found` when the role is `none` (or `admin_manager` on view actions without viewer rights), and `403 forbidden` for actions outside the role
  - helper predicates per FR-040 row (`can_view`, `can_edit_widgets`, `can_manage_members`, `can_manage_public`, `can_manage_recipients`, `can_duplicate`, `can_delete`, …) per contracts/app-api.md "Permission matrix → endpoint map"
- [X] T018 Create the view package `apps/api/plane/app/views/dashboard/__init__.py` (exported from `apps/api/plane/app/views/__init__.py`) and the URL module `apps/api/plane/app/urls/dashboard.py`, included from `apps/api/plane/app/urls/__init__.py` (empty `urlpatterns`, filled by each story)
- [X] T019 Implement `GET`/`PATCH dashboard-settings/` in `apps/api/plane/app/views/dashboard/settings.py` and route it in `apps/api/plane/app/urls/dashboard.py`, per contracts/settings-api.md:
  - GET returns the effective `*_available` flags to all members, and `internal_sources` / `digest_sender_name` to admins only
  - PATCH is admin-only for `allow_public_dashboards` and `digest_sender_name` (data-model.md `WorkspaceDashboardSetting.allow_public_dashboards`, `WorkspaceDashboardSetting.digest_sender_name`); `is_enabled` is read-only
  - `internal_sources` handling is added in T121, share-cache invalidation in T097
- [X] T020 Extend `apps/api/plane/license/api/views/workspace.py` (and its URL module in `apps/api/plane/license/urls.py` or the existing license URL file) so the instance workspace list returns `dashboards_enabled`, and add `PATCH /api/instances/workspaces/<workspace_id>/dashboards/` `{enabled}` for instance admins (data-model.md `WorkspaceDashboardSetting.is_enabled`; contracts/settings-api.md)
- [X] T021 [P] Unit tests for `resolve_visibility` / `visible_issues` in `apps/api/plane/tests/unit/utils/dashboards/test_visibility.py`. Cover: full member, member of one project only, restricted guest (`created_by` only), guest with `guest_view_all_features=True`, archived/deleted project, inactive workspace member
- [X] T022 [P] Unit tests for `resolve_dashboard_role`, `capabilities` and `eligible_projects` in `apps/api/plane/tests/unit/utils/dashboards/test_access.py`. Cover all R-17 rules, including an editor downgraded to guest ⇒ viewer, an owner downgraded to guest ⇒ not owner, and `admin_manager` with and without `access=workspace`
- [X] T023 [P] Unit tests for cache keys and fingerprints in `apps/api/plane/tests/unit/utils/dashboards/test_cache_keys.py`. Check that the key changes with `config_version`, filters and visibility; that restricted guests get per-user keys; and that identical visibility shares a key

### Shared frontend skeleton

- [X] T024 [P] Create the TS types in `packages/types/src/workspace-dashboard/` (`index.ts`, `dashboard.ts`, `widget.ts`, `digest.ts`, `public.ts`, `settings.ts`, `activity.ts`) mirroring the payloads in contracts/app-api.md, contracts/public-api.md and contracts/settings-api.md (`TWorkspaceDashboard`, `TWorkspaceDashboardListItem`, `TDashboardWidget`, `TDashboardWidgetWrite`, `TWidgetResult`, `TDashboardDigest`, `TPublicDashboard`, `TWorkspaceDashboardSettings`, `TDashboardActivity`, …), and export them from `packages/types/src/index.ts`
- [X] T025 [P] Create `packages/constants/src/workspace-dashboard.ts` (widget types, measures, group-bys, date intervals, table columns/order-by allow-lists, saved-filter presets, refresh intervals `[5,15,60]`, limits `MAX_WIDGETS=24`, `MAX_DIGESTS=5`, `MAX_EXTERNAL_RECIPIENTS=20`, `MAX_TABLE_LIMIT=50`, `GRID_COLUMNS=12`, `PRESENTATION_REFRESH_MS=300000`, error codes from contracts/app-api.md), and export it from `packages/constants/src/index.ts`
- [X] T026 Create `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts` and `packages/services/src/workspace-dashboard/index.ts` (exported from `packages/services/src/index.ts`) with a `WorkspaceDashboardService` class that follows the existing `APIService` pattern and has `getSettings` / `updateSettings` methods; stories add endpoint methods
- [X] T027 Create `apps/web/store/workspace-dashboard/dashboard.store.ts` (an empty `WorkspaceDashboardStore` holding workspace settings), register it in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-workspace-dashboard.ts`
- [X] T028 Add web routes to `apps/web/app/routes/core.ts` for `:workspaceSlug/dashboards`, `:workspaceSlug/dashboards/:dashboardId`, `:workspaceSlug/dashboards/:dashboardId/present` (outside the sidebar layout) and Workspace settings → Dashboards. Create placeholder route modules at `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx`

**Checkpoint**: Migration applies, settings/flag endpoints respond, the foundational unit tests pass, `pnpm check:types` passes — user stories can begin

---

## Phase 3: User Story 1 - Build a dashboard and view it with my own visibility (Priority: P1) 🎯 MVP

**Goal**: Admins and members create dashboards and lay out Number/Bar/Line/Pie/Table widgets on a 12-column grid (≤ 24). Every viewer sees data computed only over work they can open, with personal filters, drill-in, view as table, PNG and CSV.

**Independent Test**: quickstart.md S1. Create a dashboard with each Plane-data widget type over projects A and B, then open it as `owner@`, as `tomasz@` (A only) and as the restricted `guest@` (the access mode can be set directly in the DB/shell until US2 lands). Each sees different, correct totals, and nobody sees work from a project they cannot open.

### Tests for User Story 1 ⚠️

- [X] T029 [P] [US1] Unit tests for `aggregate.py` in `apps/api/plane/tests/unit/utils/dashboards/test_aggregate.py`. Cover: `work_item_count`, `estimate_points` (points projects only ⇒ `points_estimates_only`), `cycle_progress` forcing `group_by=cycle`, every `group_by`, day/week/month buckets, table ordering/limit/columns allow-list, `no_projects` and `no_data_for_filters` empty reasons, and HMAC segment sign/verify (tampered segment rejected)
- [X] T030 [P] [US1] Contract tests for dashboard CRUD and widgets in `apps/api/plane/tests/contract/app/test_dashboard_widgets_app.py`. Cover: create ⇒ requester is owner, `access=private`; a guest cannot create; widget config validation (`invalid_config`); layout bounds (`invalid_layout`); the 25th widget ⇒ `400 widget_limit_reached`, including two parallel adds at 23; `config_version` bump on config change only; `layout_version` bump and last-write-wins `PUT layout/`; saved filters schema rejects unknown keys
- [X] T031 [P] [US1] Contract tests for visibility parity in `apps/api/plane/tests/contract/app/test_dashboard_visibility_app.py`. Cover: bar over A+B gives different totals for owner vs A-only member vs restricted guest; the owner's cached result is not served to a narrower viewer within the TTL (US1-5); personal filter query params change only that response and are never stored (US1-7); `rows/` drill-in by segment and `export.csv` include only visible items, with CSV columns `ID,Title,State,Assignees,Due date` formula-sanitised; deleted/archived projects drop out
- [X] T032 [P] [US1] Vitest tests in `packages/utils/src/workspace-dashboard/__tests__/layout.test.ts`, `filters.test.ts` and `chart-data.test.ts` covering layout validation/normalisation (12 cols, bounds, 24 max), saved ⊕ personal filter merge and query-param serialisation, and `WidgetResult` → `@plane/blocks` chart props mapping

### Backend implementation for User Story 1

- [X] T033 [US1] Create `apps/api/plane/utils/dashboards/aggregate.py` reusing `get_x_axis_field()` and the response builders from `apps/api/plane/utils/build_chart.py` (research R-04):
  - measures `work_item_count`, `estimate_points`, `cycle_progress`, with group-bys and `TruncDay/Week/Month` buckets
  - `compute_widget_result(widget, effective_filters, visibility)` returning the `WidgetResult` shape from contracts/app-api.md
  - `table_rows(...)` returning at most 50 rows from allow-listed columns/order-by
  - `sign_segment` / `verify_segment` (HMAC) for drill-in
  - all data must come from `visible_issues` (T014)
- [X] T034 [US1] Create `apps/api/plane/app/serializers/dashboard.py`, exported from `apps/api/plane/app/serializers/__init__.py`, with:
  - `DashboardCreateSerializer` / `DashboardUpdateSerializer` (data-model.md `Dashboard.name` trimmed, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.saved_filters` against the "Saved filters schema", ids validated against the workspace)
  - `DashboardListItemSerializer` and a base `DashboardSerializer` (role-shaped fields are added in T057)
  - `WidgetWriteSerializer` / `WidgetSerializer` for Plane-data types, validating data-model.md `DashboardWidget.widget_type`, `DashboardWidget.title`, `DashboardWidget.x, y, w, h` and `DashboardWidget.config` (the Plane-data config rules for `project_ids` count/workspace membership, `measure`/`group_by`/`date_interval`/`table`/`filters`). The `project_ids` eligibility check is added in T058
- [X] T035 [US1] Implement in `apps/api/plane/app/views/dashboard/base.py`:
  - `GET dashboards/` (default scope: viewable only)
  - `POST dashboards/` (ADMIN/MEMBER only, owner = requester; data-model.md `Dashboard.owner`, `Dashboard.access` default; writes a `created` activity)
  - `GET dashboards/<id>/`
  - `PATCH dashboards/<id>/` for `name, description, logo_props, saved_filters` by O/E
  - `POST dashboards/<id>/opened/`, updating data-model.md `Dashboard.last_opened_at` at most once per minute
- [X] T036 [US1] Implement in `apps/api/plane/app/views/dashboard/widget.py`:
  - `GET eligible-projects/`
  - `POST widgets/` (transaction with `select_for_update` on the dashboard, 24 limit per data-model.md `DashboardWidget.dashboard`, bump data-model.md `Dashboard.layout_version`, `X-Layout-Version` header)
  - `PATCH widgets/<wid>/` (bump data-model.md `DashboardWidget.config_version` only when `config` changes)
  - `DELETE widgets/<wid>/`
  - `PUT layout/` (last write wins, returns the authoritative layout)
  - `POST widgets/preview/` (requester visibility, never cached; external refused)
- [X] T037 [US1] Implement in `apps/api/plane/app/views/dashboard/data.py`:
  - `GET data/` (batch, all widgets, includes `layout_version`)
  - `GET widgets/<wid>/data/`
  - `GET widgets/<wid>/rows/` (segment + cursor pagination, `per_page ≤ 100`)
  - `GET widgets/<wid>/export.csv` (sanitised with `apps/api/plane/utils/csv_utils.py`)
  - all four merge `saved_filters` ⊕ query overrides into `effective_filters`, resolve the requester's visibility, read/write the cache via T015, and call `record_fingerprint`
- [X] T038 [US1] Register the US1 endpoints (dashboards list/create/detail/opened, eligible-projects, widgets, layout, preview, data, widget data, rows, export.csv) in `apps/api/plane/app/urls/dashboard.py`

### Frontend implementation for User Story 1

- [X] T039 [P] [US1] Implement the pure helpers in `packages/utils/src/workspace-dashboard/layout.ts`, `filters.ts`, `chart-data.ts` and `index.ts`, and export them from `packages/utils/src/index.ts` (makes T032 pass)
- [X] T040 [P] [US1] Add US1 methods to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`: `list`, `create`, `retrieve`, `update`, `markOpened`, `getEligibleProjects`, `createWidget`, `updateWidget`, `deleteWidget`, `updateLayout`, `previewWidget`, `getData`, `getWidgetData`, `getWidgetRows` and `getExportCsvUrl`
- [X] T041 [US1] Extend `apps/web/store/workspace-dashboard/dashboard.store.ts` with the list, create, fetch-detail and update-saved-filters actions, plus per-user personal filter overrides persisted in `localStorage` with a reset to saved defaults (research R-06)
- [X] T042 [US1] Create `apps/web/store/workspace-dashboard/widget.store.ts` (widgets by dashboard, add/update/delete, layout update, batch data fetch with personal filters, per-widget results) and register it in `apps/web/store/root.store.ts`
- [X] T043 [P] [US1] Create the widget renderers in `apps/web/components/workspace-dashboard/widgets/` (`number-widget.tsx`, `bar-widget.tsx`, `line-widget.tsx`, `pie-widget.tsx` (donut option), `table-widget.tsx`, `widget-empty-state.tsx` for `no_projects` / `no_data_for_filters` / `points_estimates_only`) using `@plane/blocks/charts/*`
- [X] T044 [P] [US1] Create `apps/web/components/workspace-dashboard/widget-frame.tsx` and `widget-menu.tsx`: title bar plus menu with *View as table* (modal using `rows/`), *Download PNG* (SVG → canvas, client-side, research R-08) and *Download CSV* (`export.csv`)
- [X] T045 [P] [US1] Create `apps/web/components/workspace-dashboard/drill-in-modal.tsx`, which opens on bar/slice click and lists `rows/?segment=…` with links to the work items
- [X] T046 [US1] Create `apps/web/components/workspace-dashboard/dashboard-grid.tsx` using `react-grid-layout` (12 columns, `compactType="vertical"`, edit mode with drag/resize, debounced `PUT layout/`, the 24-widget limit message from `MAX_WIDGETS`)
- [X] T047 [US1] Create the widget editor in `apps/web/components/workspace-dashboard/widget-editor/` (`widget-editor-modal.tsx`, `project-picker.tsx` fed by `eligible-projects/`, `measure-group-fields.tsx`, `widget-filters-fields.tsx`, `display-fields.tsx`, `table-fields.tsx`, and a live preview via `widgets/preview/`)
- [X] T048 [P] [US1] Create `apps/web/components/workspace-dashboard/filters-bar.tsx`: date range, priority, label and assignee pickers; "Save as default" for O/E; personal-change indicator and reset for everyone
- [X] T049 [P] [US1] Create `apps/web/components/workspace-dashboard/dashboard-list.tsx` and `create-dashboard-modal.tsx` (name, description, emoji/icon via the existing logo picker; hidden for guests)
- [X] T050 [US1] Wire the list page `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` and the detail page `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` (header, filters bar, grid, add-widget button, calls `opened/` on load)
- [X] T051 [US1] Update `apps/web/components/workspace/sidebar/user-menu.tsx`: the existing `dashboards` item links to the new route, gains `GUEST` access, and is hidden when the workspace settings report `is_enabled=false` (FR-043, research R-19)
- [X] T052 [US1] Add every US1 string to `packages/i18n/src/locales/en/dashboard.json` and use them via `useTranslation` in the components above

**Checkpoint**: US1 passes quickstart.md S1, and T029–T032 are green

---

## Phase 4: User Story 2 - Share and co-edit a dashboard (Priority: P1)

**Goal**: Access modes (Private / Specific people / Workspace), editors and viewers, an editor project picker limited to owner ∩ editor projects with hidden projects preserved, the permission matrix enforced server-side, ownership transfer/delete, admin management list, activity, presentation mode, and last-write-wins co-editing.

**Independent Test**: quickstart.md S2. Set each access mode and check list/open/edit/manage for owner, editor, member viewer, guest viewer, admin not on the dashboard, and a signed-out caller against FR-040.

### Tests for User Story 2 ⚠️

- [X] T053 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`:
  - call every US1/US2 endpoint once for each of the six roles in the FR-040 matrix (owner, editor, viewer-member, viewer-guest, admin not on the dashboard, no session) and assert the 200/201/204/403/404/401 codes from contracts/app-api.md
  - the Private dashboard is absent from the member list and returns 404
  - `scope=manage` gives admins metadata only, with no `widgets`
  - removal from the dashboard or workspace takes effect on the next request
  - keep the endpoint table data-driven so T081, T104, T122, T132 and T141 can append rows
- [X] T054 [P] [US2] Contract tests for co-editing in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py`:
  - `eligible-projects/` = owner ∩ editor projects
  - an editor saving a newly added project outside that set ⇒ `400 project_not_allowed`
  - stored projects hidden from the editor are omitted from `config.project_ids`, reported as `hidden_project_count`, and preserved after the editor's save
  - adding a guest as editor ⇒ `400 editor_must_be_member`
  - transfer to a guest ⇒ `400 owner_must_be_member`; the previous owner becomes editor unless `remove_previous_owner`
  - access/member changes write `DashboardActivity` rows

### Backend implementation for User Story 2

- [X] T055 [US2] Add `DashboardMemberSerializer` to `apps/api/plane/app/serializers/dashboard.py`, enforcing data-model.md `DashboardMember.member` (active workspace member), `DashboardMember.role` (editor requires workspace role ≥ MEMBER ⇒ `editor_must_be_member`), the owner cannot be a member, and one role per person. Responses never include email addresses
- [X] T056 [US2] Implement `GET/POST members/` and `PATCH/DELETE members/<member_id>/` (O, A manage; O/E/V/A list) in `apps/api/plane/app/views/dashboard/member.py`, writing `member_added` / `member_removed` / `member_role_changed` activities, and route them in `apps/api/plane/app/urls/dashboard.py`
- [X] T057 [US2] Make `DashboardSerializer` in `apps/api/plane/app/serializers/dashboard.py` role-shaped per contracts/app-api.md "`Dashboard` response":
  - `role`, `capabilities` (from T013) and `owner_active`
  - `widgets` omitted for an `admin_manager` without viewer rights
  - `public` placeholder `{enabled:false}`, filled in T094
  - `WidgetSerializer` narrows `config.project_ids` to the requester's active memberships and adds `hidden_project_count`
  - `source: null` for everyone except O/E
- [X] T058 [US2] Enforce the data-model.md `DashboardWidget.config` `project_ids` save rules in `WidgetWriteSerializer` (`apps/api/plane/app/serializers/dashboard.py`) and `apps/api/plane/app/views/dashboard/widget.py`. Each id not already stored must be in `eligible_projects(owner, requester)` (otherwise `400 project_not_allowed`), and stored ids invisible to the requester are re-added on save
- [X] T059 [US2] In `apps/api/plane/app/views/dashboard/base.py`, add:
  - `PATCH access` by O/A (data-model.md `Dashboard.access`, `access_changed` activity)
  - `DELETE dashboards/<id>/` by O/A: soft delete; soft-delete any live `DeployBoard(entity_name="dashboard")` row; set every digest's data-model.md `DashboardDigest.is_active` to false; call `invalidate_share_state`; `deleted` activity
  - `POST transfer-ownership/` by O/A (data-model.md `Dashboard.owner` must be ADMIN/MEMBER ⇒ `owner_must_be_member`; Dashboard "Validation" rules for the previous owner/new-owner member row; clear `Dashboard.owner_inactive_notified_at`; `invalidate_share_state`; `ownership_transferred` activity)
  - `GET dashboards/?scope=manage` (admins, metadata only)
  - `GET dashboards/<id>/activity/` (O, A, cursor-paginated)
- [X] T060 [US2] Implement `GET dashboard-activity/` (workspace ADMIN, paginated `ActivityEntry`) in `apps/api/plane/app/views/dashboard/settings.py`, and register it plus the transfer/activity routes in `apps/api/plane/app/urls/dashboard.py`

### Frontend implementation for User Story 2

- [X] T061 [P] [US2] Add US2 methods to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`: `listMembers`, `addMember`, `updateMember`, `removeMember`, `transferOwnership`, `destroy`, `listManage`, `getActivity` and `getWorkspaceActivity`
- [X] T062 [US2] Extend `apps/web/store/workspace-dashboard/dashboard.store.ts` with member actions, access change, transfer, delete, manage-scope list and `capabilities` getters. In `apps/web/store/workspace-dashboard/widget.store.ts`, reload the layout whenever a response carries a `layout_version` greater than the local one (research R-07, concurrent edits)
- [X] T063 [P] [US2] Create `apps/web/components/workspace-dashboard/share-modal.tsx`: access mode selector, editor picker (workspace admins and members only), viewer picker (members and guests, shown for `specific`), and remove/role change, all gated by `capabilities.manage_members`
- [X] T064 [P] [US2] Create `apps/web/components/workspace-dashboard/transfer-ownership-modal.tsx` and `delete-dashboard-modal.tsx`, gated by capabilities
- [X] T065 [US2] Gate every edit control in `apps/web/components/workspace-dashboard/dashboard-grid.tsx`, `filters-bar.tsx` and `widget-editor/widget-editor-modal.tsx` on `capabilities`, and show the "N projects hidden" notice in `widget-editor/project-picker.tsx` from `hidden_project_count`
- [X] T066 [P] [US2] Create `apps/web/components/workspace-dashboard/presentation-view.tsx` and wire `apps/web/app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx`: no app chrome, Fullscreen API, batch data refetch every `PRESENTATION_REFRESH_MS`, and on 401/403/404 clear all widget data and show "access ended" (research R-18)
- [X] T067 [US2] Add the admin "Manage all dashboards" view (scope=manage list with transfer/delete/public-off actions) and an Activity tab in `apps/web/components/workspace-dashboard/settings/workspace-dashboard-settings.tsx`, and wire `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` (adding the settings sidebar entry in the existing workspace-settings navigation constants)
- [X] T068 [US2] Add every US2 string to `packages/i18n/src/locales/en/dashboard.json`

**Checkpoint**: US1 + US2 pass quickstart.md S1–S2, and T053–T054 are green. This is the P1 release scope.

---

## Phase 5: User Story 3 - Scheduled email digests (Priority: P2)

**Goal**: Owners/editors schedule up to 5 digests (daily/weekly/monthly, time, IANA timezone, subject). Only the owner/admin manage recipients (members + ≤ 20 external) and use Send now. Editors get Send preview. Every recipient gets one owner-view snapshot email (images + numbers; member-only CSVs) with a personal unsubscribe link. Sends are DST-correct and paused while the owner is inactive.

**Independent Test**: quickstart.md S3. Create a weekly digest with 3 member recipients and 1 external, force it due, inspect the 4 emails in Mailpit, check the unsubscribe flow, send-now limits, preview, the 6th-digest refusal and the owner-inactive pause.

### Tests for User Story 3 ⚠️

- [X] T069 [P] [US3] Unit tests for `next_run` in `apps/api/plane/tests/unit/utils/dashboards/test_schedule.py` (freezegun): daily; weekly on several weekdays; monthly days 1–28 and `-1`; Europe/Warsaw spring-forward gap (sent at the first valid minute) and fall-back ambiguity (`fold=0`); timezone validation
- [X] T070 [P] [US3] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_digest_task.py` (locmem email backend):
  - claiming is exactly-once under overlapping dispatch, and `next_run_at` advances in the claim transaction
  - one message per recipient with its own `List-Unsubscribe`
  - member messages carry a CSV per Table widget; external messages carry only "N work items" with no titles/ids/CSV/app link
  - no message contains another recipient's token, any external-source settings or error excerpts
  - unsubscribed and inactive members are skipped
  - an SMTP refusal is recorded per recipient
  - owner inactive ⇒ `skipped_owner_inactive`, with admins notified once
  - workspace flag off ⇒ `skipped_disabled`
  - the sender display name comes from the workspace setting
- [X] T071 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_digests_app.py`:
  - CRUD by O/E; the 6th ⇒ `400 digest_limit_reached`
  - subject with CR/LF rejected
  - `PUT recipients/`: E ⇒ 403; >20 external ⇒ `400 external_recipient_limit`; replacement keeps existing tokens/unsubscribe state
  - `send-now/` 202, then 429 within 5 min
  - `send-preview/` goes to the requester only, is rendered with the requester's visibility, and is throttled
  - `sends/` is visible to O/A only
  - E sees `recipient_count` but not `recipients`
- [X] T072 [P] [US3] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_unsubscribe.py`: GET returns state/subject/masked recipient and never unsubscribes; POST (JSON and RFC 8058 form) unsubscribes only that row and is idempotent; a tampered/unknown token or a deleted dashboard/digest ⇒ `inactive` with no other fields

### Backend implementation for User Story 3

- [X] T073 [P] [US3] Create `apps/api/plane/utils/dashboards/schedule.py` with `next_run(digest, after)` using `zoneinfo` and the DST rules in research R-11 (data-model.md `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.send_time`, `DashboardDigest.timezone`, `DashboardDigest.next_run_at`)
- [X] T074 [US3] Add `DigestSerializer` / `DigestWriteSerializer` / `DigestRecipientsSerializer` to `apps/api/plane/app/serializers/dashboard.py`:
  - validate data-model.md `DashboardDigest.subject` (no CR/LF), `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.send_time` and `DashboardDigest.timezone`
  - validate recipients against data-model.md `DashboardDigestRecipient.kind`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email` (lower-cased, `EmailValidator`) and the ≤ 20 external rule
  - generate `secrets.token_urlsafe(32)` for new recipients and store only data-model.md `DashboardDigestRecipient.unsubscribe_token_hash`
  - make the output role-shaped (`recipients` for O/A only) with `paused_reason`
- [X] T075 [P] [US3] Create `apps/api/plane/throttles/dashboard.py` with `DashboardDigestPreviewThrottle` (scope `dashboard_digest_preview`, 5/hour/user), and register the rate in the DRF throttle settings in `apps/api/plane/settings/common.py` (research R-20)
- [X] T076 [US3] Create `apps/api/plane/utils/dashboards/digest_render.py`:
  - one snapshot per send from a given visibility + `saved_filters` via `aggregate.py`
  - matplotlib Agg light-theme PNG per chart widget (2× DPI, ≤ 120 KB) and sparklines for external widgets
  - key-number text (total + top 5 groups)
  - Table CSVs (`ID,Title,State,Assignees,Due date`, sanitised by `csv_utils`)
  - `build_message(snapshot, recipient, token, sender)` producing an `EmailMultiAlternatives` with inline CID images, member-only CSV attachments and the headers in contracts/digest-email.md "Envelope"
- [X] T077 [P] [US3] Create the email templates `apps/api/templates/emails/dashboards/digest.html`, `apps/api/templates/emails/dashboards/digest.txt` and `apps/api/templates/emails/dashboards/owner_inactive.html` with the body order, member/external differences and footer in contracts/digest-email.md
- [X] T078 [US3] Create `apps/api/plane/bgtasks/dashboard_digest_task.py`:
  - `dispatch_due_digests` claims rows with `select_for_update(skip_locked=True)` where `is_active` and `next_run_at ≤ now`, advances `next_run_at`, and enqueues sends
  - `send_dashboard_digest(digest_id, trigger, triggered_by=None, scheduled_for=None)`:
    - check the workspace flag and `owner_active`
    - render once
    - send per recipient, skipping unsubscribed/inactive members
    - update data-model.md `DashboardDigestRecipient.last_delivery_status`, `DashboardDigestRecipient.last_error` and `DashboardDigestRecipient.last_attempt_at`
    - write data-model.md `DashboardDigestSend.trigger`, `DashboardDigestSend.status`, `DashboardDigestSend.recipient_count`, `DashboardDigestSend.triggered_by` and `DashboardDigestSend.scheduled_for`
    - set `DashboardDigest.last_sent_at`
  - when the owner is inactive, notify admins with `owner_inactive.html` once per dashboard (data-model.md `Dashboard.owner_inactive_notified_at`)
  - log with `log_exception`
- [X] T079 [US3] Add a preview path in `apps/api/plane/bgtasks/dashboard_digest_task.py` (`send_dashboard_digest_preview(digest_id, user_id)`): rendered with the requester's visibility, sent only to the requester as a member-kind message, logged as trigger `preview`
- [X] T080 [US3] Add the beat entry `dispatch-due-dashboard-digests` (`crontab(minute="*")`) to `apps/api/plane/celery.py`, and import the new task module wherever existing bgtasks are registered
- [X] T081 [US3] Implement the following in `apps/api/plane/app/views/dashboard/digest.py`, route them in `apps/api/plane/app/urls/dashboard.py`, and append their rows to the matrix in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`:
  - `GET/POST digests/` (≤ 5 per data-model.md `DashboardDigest.dashboard`, checked under `select_for_update`)
  - `PATCH/DELETE digests/<did>/` (recompute `next_run_at`)
  - `PUT digests/<did>/recipients/` (O/A; `digest_recipients_changed` activity)
  - `POST send-now/` (O/A; 1 per 5 min under lock on data-model.md `DashboardDigest.last_manual_send_at` ⇒ `429 rate_limited` with `retry_after`; trigger `manual`)
  - `POST send-preview/` (O/E, throttled)
  - `GET sends/` (O/A)
- [X] T082 [US3] Create `apps/api/plane/space/views/dashboard.py` with `GET/POST /api/public/dashboard-digests/unsubscribe/<token>/` per contracts/public-api.md "Unsubscribe": lookup by `sha256(token)`; set data-model.md `DashboardDigestRecipient.unsubscribed_at`; masked recipient; `inactive` for a deleted dashboard/digest; `AnonRateThrottle`. Create `apps/api/plane/space/urls/dashboard.py` and include it from `apps/api/plane/space/urls/__init__.py`

### Frontend implementation for User Story 3

- [X] T083 [P] [US3] Add digest methods to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts` (`listDigests`, `createDigest`, `updateDigest`, `deleteDigest`, `setRecipients`, `sendNow`, `sendPreview`, `listSends`). Create `packages/services/src/workspace-dashboard/sites-workspace-dashboard.service.ts` with `getUnsubscribeState` and `unsubscribe`, following the existing `sites-*.service.ts` pattern, and export it
- [X] T084 [US3] Create `apps/web/store/workspace-dashboard/digest.store.ts` (digests by dashboard, CRUD, recipients, send-now/preview with 429 handling, sends log) and register it in `apps/web/store/root.store.ts`
- [X] T085 [P] [US3] Create `apps/web/components/workspace-dashboard/digests/` with:
  - `digest-list.tsx`
  - `digest-editor-modal.tsx` (frequency, weekday chips, month day 1–28/"last day", time, IANA timezone picker, subject)
  - `digest-recipients.tsx` (member picker + external emails ≤ 20, delivery status/last error; O/A only)
  - `digest-send-log.tsx`
  - Send now / Send preview buttons gated by capabilities
  - a "paused: transfer ownership" banner when `paused_reason=owner_inactive`
- [X] T086 [US3] Add a "Digests" entry point to the dashboard header in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx`, and the digest sender name field to `apps/web/components/workspace-dashboard/settings/workspace-dashboard-settings.tsx`
- [X] T087 [US3] Add the space unsubscribe route `dashboards/unsubscribe/:token` to `apps/space/app/routes.ts`, with the route module `apps/space/app/dashboards/unsubscribe/[token]/page.tsx` and the component `apps/space/components/workspace-dashboard/unsubscribe-page.tsx`. It shows the state and an **Unsubscribe** button that POSTs, and it never acts on GET
- [X] T088 [US3] Add every US3 string to `packages/i18n/src/locales/en/dashboard.json`

**Checkpoint**: US3 passes quickstart.md S3, and T069–T072 are green

---

## Phase 6: User Story 4 - Public page and wiki embed (Priority: P2)

**Goal**: The owner/admin toggle and rotate public access on `DeployBoard(entity_name="dashboard")`. Owners/editors copy the public link and 365-day signed embed codes. Public and embed views are read-only, owner-view and allow-listed, and they are revoked within 60 s on any change.

**Independent Test**: quickstart.md S4. Enable public access, load the page and an embed signed out, inspect the JSON for forbidden keys, call the authenticated CSV/rows routes without a session (401), then disable, rotate, expire, and switch the instance/workspace settings off.

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Unit tests for `embed_token.py` in `apps/api/plane/tests/unit/utils/dashboards/test_embed_token.py`: issue/verify round trip; a bad signature or `v` ⇒ invalid; `exp` past ⇒ expired; `gen` = `sha256(anchor)[:16]`; the purpose-derived key differs from `SECRET_KEY` usage elsewhere
- [X] T090 [P] [US4] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_public_payload.py`:
  - recursively scan every anchor and embed response for forbidden keys/values: work-item ids/sequence ids/titles, comments, emails, user ids, project/state/label/cycle/module ids or identifiers, external `url`/`header_name`/`header_value`/`json_path`/excerpt/HTTP status, segment tokens
  - Table widgets carry `row_count` only; external widgets carry `value, unit, history, fetched_at, stale`
  - responses carry `Cache-Control: public, max-age=30` and `X-Robots-Tag: noindex`
  - data is computed from the owner's view
  - `rows/` and `export.csv` without a session ⇒ 401, and anchors/tokens are not accepted there
- [X] T091 [P] [US4] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_embed_revocation.py`. Each of these makes the page and existing embeds return `404 unavailable` immediately (cache key deleted), and within 60 s even without deletion: public off, rotate (old anchor and old embeds dead, new ones work), re-enable (new anchor), dashboard delete, workspace flag off, workspace `allow_public_dashboards=false`, instance `ENABLE_PUBLIC_DASHBOARDS=0`, owner inactive. Also cover: an expired token ⇒ `410 expired`; `wid` mismatch ⇒ 404; enabling while disallowed ⇒ `400 public_dashboards_disabled`; embed-code while off ⇒ `409 public_access_off`

### Backend implementation for User Story 4

- [X] T092 [P] [US4] Create `apps/api/plane/utils/dashboards/embed_token.py` with `issue_embed_token(dashboard, anchor, theme)` and `verify_embed_token(token) -> (claims | "expired" | "invalid")`, using PyJWT HS256 and a key derived from `SECRET_KEY` with salt `"plane.dashboard.embed"`. Claims per data-model.md "Embed code" (`Embed code.v`, `Embed code.did`, `Embed code.wid`, `Embed code.gen`, `Embed code.th`, `Embed code.iat`, `Embed code.exp` = iat + 365 days)
- [X] T093 [US4] Implement the share-state functions in `apps/api/plane/utils/dashboards/cache.py`:
  - `get_share_state(dashboard_id)` builds `{enabled, gen, workspace_id, owner_active, flags_ok}` from the live `DeployBoard` row (data-model.md `DeployBoard.anchor`), dashboard not deleted, workspace flag, `allow_public_dashboards`, instance `ENABLE_PUBLIC_DASHBOARDS` and `owner_active`, with a 60 s TTL
  - `invalidate_share_state` / `invalidate_workspace_share_states` delete the keys
- [X] T094 [US4] Create `apps/api/plane/app/views/dashboard/public.py`, route it in `apps/api/plane/app/urls/dashboard.py`, and fill `public.enabled` / `public.url` in `DashboardSerializer` (url for O/E only) in `apps/api/plane/app/serializers/dashboard.py`. Endpoints:
  - `POST public/` `{enabled}` (O/A): create a `DeployBoard(entity_name="dashboard", entity_identifier=dashboard.id)` with a fresh `uuid4().hex` anchor, or soft-delete it; refused with `public_dashboards_disabled` when the instance/workspace disallows it
  - `POST public/rotate/` (O/A): new anchor
  - `POST public/embed-code/` (O/E): `{token, url, html, expires_at}`, `409 public_access_off` when off
  - every transition writes `public_enabled` / `public_disabled` / `public_rotated` activity and calls `invalidate_share_state`
- [X] T095 [US4] Create `apps/api/plane/space/serializer/dashboard.py` with the allow-list `PublicDashboardSerializer` and `PublicWidgetResultSerializer` per contracts/public-api.md. Widget `key` is an HMAC of the widget UUID stable per anchor. Group keys are re-indexed `g0…`, and assignee labels use `display_name` only. Table gives `row_count` only. External gives `{value, unit, history, fetched_at, stale}` or `{disabled:true}`. Export the serializers from `apps/api/plane/space/serializer/__init__.py`
- [X] T096 [US4] Add to `apps/api/plane/space/views/dashboard.py`:
  - `GET /api/public/anchor/<anchor>/dashboard/` and `…/dashboard/data/`
  - `GET /api/public/dashboard-embeds/<token>/` and `…/<token>/data/` (validation order: signature/v → exp (410) → share state incl. `gen` → `wid`)
  - compute data with the **owner's** visibility and `saved_filters` via `cache.get_or_compute` (owner fingerprint)
  - neutral `404 {"error":"unavailable"}` on any failure
  - headers `Cache-Control: public, max-age=30`, `X-Robots-Tag: noindex`; `AnonRateThrottle`
  - route everything in `apps/api/plane/space/urls/dashboard.py`
- [X] T097 [US4] Call share-state invalidation from every state change outside `public.py`:
  - dashboard delete and transfer in `apps/api/plane/app/views/dashboard/base.py`
  - `allow_public_dashboards` change in `apps/api/plane/app/views/dashboard/settings.py`
  - the per-workspace flag in `apps/api/plane/license/api/views/workspace.py`
  - instance `ENABLE_PUBLIC_DASHBOARDS` changes in the instance configuration view under `apps/api/plane/license/api/views/` (`invalidate` all dashboard share keys)

### Frontend implementation for User Story 4

- [X] T098 [P] [US4] Add `setPublic`, `rotatePublic` and `getEmbedCode` to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`, and `getPublicDashboard`, `getPublicData`, `getEmbedDashboard` and `getEmbedData` to `packages/services/src/workspace-dashboard/sites-workspace-dashboard.service.ts`
- [X] T099 [P] [US4] Create `apps/web/components/workspace-dashboard/public-embed-panel.tsx`: public toggle and rotate (O/A, with a confirmation explaining that old links/embeds stop working), copy link and copy embed code with a light/dark choice (O/E, only while public is on). Mount it as a tab in `share-modal.tsx`, and add the "Allow public dashboards" toggle to `apps/web/components/workspace-dashboard/settings/workspace-dashboard-settings.tsx`
- [X] T100 [US4] Create `apps/space/store/workspace-dashboard.store.ts` (public/embed dashboard + data, a 5-minute re-poll, unavailable/expired state) and register it in the space root store
- [X] T101 [P] [US4] Create the read-only components in `apps/space/components/workspace-dashboard/`:
  - `public-dashboard-grid.tsx` (CSS grid, 12 columns from x/y/w/h)
  - `public-widget.tsx` (`@plane/blocks/charts/*`, table row count only, external value with "Data may be out of date" and "disabled by administrator"; no menus, filters or drill-in)
  - `unavailable-view.tsx` and `expired-view.tsx`, which reveal no dashboard details
- [X] T102 [US4] Add the routes `dashboards/:anchor` and `embed/dashboards/:token` to `apps/space/app/routes.ts`, with the route modules `apps/space/app/dashboards/[anchor]/page.tsx` and `apps/space/app/embed/dashboards/[token]/page.tsx`. The embed page is chrome-less, fills the iframe, and applies the theme from the response (410 ⇒ expired view, anything else ⇒ unavailable view)
- [X] T103 [US4] Add every US4 string to `packages/i18n/src/locales/en/dashboard.json`
- [X] T104 [US4] Append the `public/`, `public/rotate/` and `public/embed-code/` rows to the role matrix in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`

**Checkpoint**: US4 passes quickstart.md S4, and T089–T091 plus the extended matrix are green

---

## Phase 7: User Story 5 - External metric widget (Priority: P3)

**Goal**: Owners/editors add a widget that reads one number (plus sparkline) from a JSON endpoint, with a write-only header, a JSON path, unit and a 5/15/60-min refresh. Test connection is available. Fetches are SSRF-contained on every hop, with no cross-host header forwarding and a capped size/time. Failure details go to O/E only. Workspace internal sources are allowed only when the instance allows them.

**Independent Test**: quickstart.md S5. Configure against a public JSON endpoint and an allowed internal host. Check the value, refresh and failure badge; that blocked destinations are refused on save, on test connection and at fetch time (including via redirect); that the header is dropped on cross-host redirect; and that viewers never see source settings.

### Tests for User Story 5 ⚠️

- [X] T105 [P] [US5] Extend `apps/api/plane/tests/unit/bg_tasks/test_url_security.py` (mocked DNS):
  - `drop_headers_on_host_change=True` strips caller headers after a cross-host hop and keeps them for a same-host hop
  - `never_allow` refuses loopback/link-local even when they are inside `allowed_ips` or the host is in `allowed_hosts`
  - default arguments keep the existing behaviour, and the existing tests in `test_url_security.py` and `test_ssrf_advisories.py` still pass
- [X] T106 [P] [US5] Unit tests for `json_path.py` in `apps/api/plane/tests/unit/utils/dashboards/test_json_path.py`: `$`, `.key`, `['key']`, `[index]`, nested paths, invalid syntax ⇒ compile error, non-numeric ⇒ `path_not_number`, numeric strings (e.g. Prometheus `"12.5"`) accepted
- [X] T107 [P] [US5] Unit tests for `external_metric.py` in `apps/api/plane/tests/unit/utils/dashboards/test_external_metric.py` (mocked transport):
  - each error code `not_json`, `path_not_number`, `too_large` (>1 MiB), `timeout` (>10 s), `too_many_redirects` (>5), `destination_not_allowed` (direct and via redirect to `169.254.169.254`, `127.0.0.1`, an unlisted private range), `http_error`
  - non-http(s) schemes refused
  - `HARD_BLOCKED` covers IPv4-mapped forms
  - internal sources apply only when the instance allows them
- [X] T108 [P] [US5] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_external_metric_task.py`:
  - due sources are dispatched and `next_fetch_at` advances by `refresh_minutes`
  - success updates `last_value` and appends to `history` (capped at 30)
  - failure keeps `last_value`, sets `status=stale` and records `last_error` (excerpt ≤ 4096)
  - skipped when the instance has external metrics disabled, the dashboard is deleted or the workspace flag is off
  - `credentials_needed` sources are not fetched
- [X] T109 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_external_app.py`:
  - `header_value` is never returned (`header_value_set` only)
  - PATCH without `header_value` keeps it, and `null` clears it
  - viewers get `source: null` and data without `error`
  - blocked URLs on save ⇒ `400 destination_not_allowed` / `invalid_url`
  - `ENABLE_EXTERNAL_METRIC_WIDGETS=0` ⇒ `400 external_metrics_disabled` on add, with existing widgets showing `disabled`
  - `test-connection/` is O/E only, uses the stored header when omitted, returns an excerpt ≤ 4096, a blocked destination gives `200 {ok:false, error:{code:"destination_not_allowed"}}`, and the 11th call in a minute ⇒ 429
- [X] T110 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_settings_app.py`:
  - `internal_sources` PATCH ⇒ `400 internal_sources_not_allowed` when the instance key is 0
  - `invalid_internal_source` for overlap with loopback/link-local/unspecified/multicast/broadcast, wider than /8 (v4) or /32 (v6), a bad hostname, or > 50 entries
  - `10.20.0.0/16` accepted, with an `internal_sources_changed` activity written
  - non-admin GET hides `internal_sources` / `digest_sender_name`

### Backend implementation for User Story 5

- [X] T111 [P] [US5] Extend `apps/api/plane/utils/ip_address.py` so `resolve_and_validate(..., never_allow=None)` refuses any resolved address in `never_allow` before the `allowed_ips` / `allowed_hosts` bypass. Defaults must stay unchanged (research R-09)
- [X] T112 [US5] Extend `apps/api/plane/utils/url_security.py`: `pinned_fetch_following_redirects(..., drop_headers_on_host_change=False, never_allow=None)` and the `_fetch_validated_hop` pass-through. Drop caller headers once a hop's normalised host differs from the original. Default behaviour must stay the same for webhooks and link previews
- [X] T113 [P] [US5] Create `apps/api/plane/utils/dashboards/json_path.py` with `compile(path)` and `extract_number(compiled, data)` supporting `$`, `.key`, `['key']` and `[index]` (research R-09)
- [X] T114 [US5] Create `apps/api/plane/utils/dashboards/external_metric.py` with:
  - `HARD_BLOCKED` networks (research R-09)
  - `validate_destination(url, workspace)` for save/test-connection (http/https only, `validate_url`, internal-source rule)
  - `fetch_metric(source)`: calls the extended `pinned_fetch_following_redirects` with `timeout=10`, `max_redirects=5`, `stream=True`, `read_capped_body(1 MiB, 10 s)`, `drop_headers_on_host_change=True`, `never_allow=HARD_BLOCKED`, and `allowed_ips` / `allowed_hosts` from data-model.md `WorkspaceDashboardSetting.internal_sources` only when `ALLOW_INTERNAL_DASHBOARD_SOURCES=1`; decrypts data-model.md `DashboardExternalSource.header_value_encrypted` via `plane.license.utils.encryption`
  - mapping of every failure to the stable error codes
- [X] T115 [US5] Add `ExternalSourceWriteSerializer` / `ExternalSourceSerializer` to `apps/api/plane/app/serializers/dashboard.py`:
  - validate data-model.md `DashboardExternalSource.url` (via `validate_destination`), `DashboardExternalSource.header_name` (RFC 7230 token, refused names) and `DashboardExternalSource.json_path` (compiles)
  - store `header_value` only as data-model.md `DashboardExternalSource.header_value_encrypted`, never serialize it, expose `header_value_set`; omitted = keep, `null` = clear
  - expose data-model.md `DashboardExternalSource.status` (computed `disabled` from the instance key) and `DashboardExternalSource.last_error` for O/E only
  - validate the external variant of data-model.md `DashboardWidget.config` (`refresh_minutes`, `unit`, `show_sparkline`, `decimals`)
- [X] T116 [US5] Extend `apps/api/plane/app/views/dashboard/widget.py` for `widget_type="external"`:
  - create/patch the `DashboardExternalSource` in the same transaction
  - bump `config_version` when the config or source changes
  - reset data-model.md `DashboardExternalSource.next_fetch_at` to now on create/change
  - a header set on a `credentials_needed` source moves it to `never_fetched`
  - `400 external_metrics_disabled` when the instance key is 0
- [X] T117 [P] [US5] Add `DashboardTestConnectionThrottle` (scope `dashboard_test_connection`, 10/min/user) to `apps/api/plane/throttles/dashboard.py` and its rate to `apps/api/plane/settings/common.py`
- [X] T118 [US5] Implement `POST widgets/test-connection/` (O/E) in `apps/api/plane/app/views/dashboard/widget.py`, routed in `apps/api/plane/app/urls/dashboard.py`: uses the stored header when `widget_id` is given and `header_value` is omitted; returns `{ok, http_status, content_type, excerpt ≤ 4096, value?, error?}` to the requester only; stores nothing
- [X] T119 [US5] Create `apps/api/plane/bgtasks/dashboard_external_metric_task.py`:
  - `dispatch_due_fetches` (sources with `next_fetch_at ≤ now`, skipping the disabled instance key, deleted dashboards, workspaces with the flag off and `credentials_needed`)
  - `fetch_external_metric(source_id)`: on success update data-model.md `DashboardExternalSource.last_value`, `DashboardExternalSource.history` (≤ 30), `DashboardExternalSource.last_success_at` and `DashboardExternalSource.status`; on failure keep the value, set `stale` and `last_error`; always set `last_attempt_at` / `next_fetch_at`
  - add the beat entry `dispatch-due-dashboard-external-fetches` (every minute) in `apps/api/plane/celery.py`
- [X] T120 [US5] Return external results from `apps/api/plane/utils/dashboards/aggregate.py` / `apps/api/plane/app/views/dashboard/data.py` as `WidgetResult.external` (`error` only for O/E; viewers get `stale` only; `disabled` when the instance key is off), and make sure the public serializer in `apps/api/plane/space/serializer/dashboard.py` and the digest renderer in `apps/api/plane/utils/dashboards/digest_render.py` use the stripped shape (no error details)
- [X] T121 [US5] Add `internal_sources` handling to `PATCH dashboard-settings/` in `apps/api/plane/app/views/dashboard/settings.py`:
  - `internal_sources_not_allowed` when the instance key is 0
  - validation per data-model.md `WorkspaceDashboardSetting.internal_sources` (≤ 50, CIDR via `ip_network(strict=False)` with no `HARD_BLOCKED` overlap and ≤ /8 v4 / ≤ /32 v6, valid DNS hostnames ⇒ `invalid_internal_source` with `{index, reason}`)
  - write an `internal_sources_changed` activity
- [X] T122 [US5] Append the `widgets/test-connection/` row to the role matrix in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`

### Frontend implementation for User Story 5

- [X] T123 [P] [US5] Add `testConnection` to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`
- [X] T124 [P] [US5] Create `apps/web/components/workspace-dashboard/widget-editor/external-source-fields.tsx`: URL, header name, header value shown as "set (hidden)" with replace/clear, JSON path, unit, refresh 5/15/60, sparkline toggle, and a **Test connection** panel showing the status and 4 KB excerpt. Mount it in `widget-editor-modal.tsx` for the `external` type, hidden when `external_metrics_available=false`
- [X] T125 [P] [US5] Create `apps/web/components/workspace-dashboard/widgets/external-widget.tsx`: value + unit, optional sparkline, warning badge when stale (O/E tooltip with code/status/excerpt; viewers see "Data may be out of date"), and "credentials needed" / "disabled by administrator" states
- [X] T126 [P] [US5] Render external results in `apps/space/components/workspace-dashboard/public-widget.tsx` (value, unit, sparkline, generic stale notice, disabled state)
- [X] T127 [US5] Add the "Internal sources" editor (CIDR/host list with per-row validation errors, shown only when `internal_sources_available`) to `apps/web/components/workspace-dashboard/settings/workspace-dashboard-settings.tsx`
- [X] T128 [US5] Add every US5 string to `packages/i18n/src/locales/en/dashboard.json`

**Checkpoint**: US5 passes quickstart.md S5, and T105–T110 are green with the existing SSRF tests unchanged

---

## Phase 8: User Story 6 - Duplicate a dashboard (Priority: P3)

**Goal**: Any admin or member who can view a dashboard duplicates it into a new Private dashboard they own. Widgets, layout and saved filters are copied. Inaccessible projects are dropped. Credentials are copied only for owners/editors. Members, digests and public access are never copied. Guests cannot duplicate.

**Independent Test**: quickstart.md S6 (and S5.7). Duplicate as an editor and as a member viewer, and compare widgets, access, digests, public state and external credentials. As a guest, the action is hidden and the API returns 403.

### Tests for User Story 6 ⚠️

- [X] T129 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_duplicate_app.py`:
  - a viewer-member gets a new Private dashboard they own, with the same widgets/layout/saved filters and `config_version=1`
  - projects outside the requester's memberships are dropped
  - no members/digests/share
  - an external source copied by a viewer has no header and `status=credentials_needed`; one copied by an owner/editor keeps the header
  - a guest ⇒ `403 guest_cannot_duplicate`
  - a `duplicated` activity is written
  - the copy holds 24 widgets when the source had 24

### Implementation for User Story 6

- [X] T130 [US6] Create `apps/api/plane/utils/dashboards/duplicate.py` with `duplicate_dashboard(source, requester, name=None)` in one transaction (research R-22):
  - new dashboard with data-model.md `Dashboard.owner` = requester, `Dashboard.access` = `private`, copied `Dashboard.saved_filters` / `Dashboard.logo_props` / `Dashboard.description`, `Dashboard.layout_version` reset
  - widgets with positions and data-model.md `DashboardWidget.config` minus projects outside the requester's active memberships, `DashboardWidget.config_version` = 1
  - `DashboardExternalSource` copies with data-model.md `DashboardExternalSource.header_value_encrypted` only when the requester is owner/editor of the source, otherwise null with `DashboardExternalSource.status` = `credentials_needed`, and `next_fetch_at` = now
  - a `duplicated` activity (`{"duplicated_from": source_id}`)
- [X] T131 [US6] Implement `POST dashboards/<id>/duplicate/` `{name?}` (O, E, VM, A*; guest ⇒ `403 guest_cannot_duplicate`) in `apps/api/plane/app/views/dashboard/base.py`, routed in `apps/api/plane/app/urls/dashboard.py`
- [X] T132 [US6] Append the `duplicate/` row to the role matrix in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`
- [X] T133 [P] [US6] Add `duplicate` to `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts` and a `duplicateDashboard` action to `apps/web/store/workspace-dashboard/dashboard.store.ts` (adds the copy to the list and navigates to it)
- [X] T134 [US6] Create `apps/web/components/workspace-dashboard/duplicate-dashboard-modal.tsx` (name prefilled "<name> (copy)", with a note that inaccessible projects are dropped and credentials may need re-entry), and add a **Duplicate** action gated by `capabilities.duplicate` to the dashboard header and the list item menu in `apps/web/components/workspace-dashboard/dashboard-list.tsx`
- [X] T135 [US6] Add every US6 string to `packages/i18n/src/locales/en/dashboard.json`

**Checkpoint**: All six stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Cache warming and performance, admin instance settings, translations and the final quality gates

- [X] T136 [P] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_cache_warm_task.py`:
  - only dashboards with `last_opened_at` in the last 7 days are selected, in chunks of 200
  - only fingerprints past soft expiry are recomputed
  - a fingerprint whose representative user's visibility changed is dropped
  - the owner fingerprint is always warmed
  - workspaces with the flag off are skipped
- [X] T137 Create `apps/api/plane/bgtasks/dashboard_cache_warm_task.py` (`warm_active_dashboards` fan-out plus a `warm_dashboard_chunk(ids)` sub-task; research R-05), and add the beat entry `warm-active-dashboards` (every 5 min) to `apps/api/plane/celery.py`
- [X] T138 [P] Create the admin Dashboards page `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx` with `dashboards-config-form.tsx` for the four instance keys (data-model.md "Instance configuration keys"), saved through the existing instance configuration endpoint. Include help text about allowing `frame-ancestors` for `/embed/dashboards/*` behind strict proxies. Add the page to the admin sidebar menu in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [X] T139 Add a per-workspace "Dashboards enabled" toggle to the instance workspace list in `apps/admin/app/(all)/(dashboard)/workspace/` that calls `PATCH /api/instances/workspaces/<id>/dashboards/`, and add the matching method to the instance/workspace service in `packages/services/src/`
- [X] T140 Use the `translate` skill to translate `packages/i18n/src/locales/<lang>/dashboard.json` for every non-`en` locale, plus any keys added to `apps/admin` strings, and run `pnpm --filter=@plane/i18n sync:check --ci`
- [X] T141 Review `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py` against the full contracts/app-api.md "Permission matrix → endpoint map". Every endpoint must have a row for all six roles
- [X] T142 [P] Verify that every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`), then run `pnpm fix` and `pnpm check` (format, OxLint, types) across `apps/web`, `apps/space`, `apps/admin` and `packages/*`
- [X] T143 [P] Run `cd apps/api && uv run ruff check .`, then `uv run python manage.py makemigrations --check --dry-run` to confirm `apps/api/migrations_lockfile.txt` is consistent
- [X] T144 Run `pnpm --filter=@plane/utils test` and the full backend suite (`docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, then `down -v`). Fix any regressions, especially the existing `test_url_security.py` / `test_ssrf_advisories.py` tests
- [X] T145 Run quickstart.md sections 5 (S1–S7) and 6 (SC-002 p95 < 800 ms with ≥ 90% cache hits at 300 viewers, SC-003 embed p95 < 300 ms, SC-005 warm cycle < 5 min at 20k dashboards). Record the results in `specs/001-workspace-dashboards/quickstart.md` under a "Validation results" heading, and tune the cache TTL / chunk size in `apps/api/plane/utils/dashboards/cache.py` and `apps/api/plane/bgtasks/dashboard_cache_warm_task.py` if targets are missed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup. **Blocks all user stories**
- **US1 (Phase 3, P1)**: depends on Foundational only. This is the MVP
- **US2 (Phase 4, P1)**: depends on Foundational. It extends US1's serializers and views (`apps/api/plane/app/serializers/dashboard.py`, `views/dashboard/base.py`, `widget.py`) and US1's web grid/editor components, so it runs after US1 in practice; its backend tests can be written in parallel with US1
- **US3 (Phase 5, P2)**: depends on Foundational and US1 (dashboards and widgets to render). It uses the US2 capability gating in the UI but can be tested via the API with owner-only access
- **US4 (Phase 6, P2)**: depends on Foundational and US1 (data computation). It shares `apps/api/plane/space/views/dashboard.py` / `space/urls/dashboard.py` with US3: whichever lands first creates them (T082 or T096)
- **US5 (Phase 7, P3)**: depends on Foundational and US1 (widget endpoints). T120 touches the US4 public serializer and the US3 digest renderer; skip those parts if those stories are not done yet
- **US6 (Phase 8, P3)**: depends on Foundational and US1. Its credential rule uses the `DashboardExternalSource` model (Foundational T007) and is fully verifiable once US5 exists
- **Polish (Phase 9)**: depends on all desired stories

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─▶ US1 (MVP) ─┬─▶ US2 ─────────────┐
                                    ├─▶ US3 ─┐           │
                                    ├─▶ US4 ─┼─▶ US5 ────┼─▶ Polish
                                    └─▶ US6 ─┘           │
                                    (US3/US4/US5/US6 can proceed in parallel after US1)
```

### Within Each User Story

- Write the tests first and confirm they fail
- Helpers (`plane/utils/dashboards/*`) before serializers, serializers before views, views before URL registration
- Services before stores, stores before components, components before route modules
- Add `en` strings with the components; other locales are filled in Polish (T140)
- Finish at the story checkpoint before moving on

### Shared-file hotspots (avoid parallel edits)

- `apps/api/plane/db/models/dashboard.py`: T006 → T007 → T008
- `apps/api/plane/app/serializers/dashboard.py`: T034 → T055 → T057 → T058 → T074 → T094 → T115
- `apps/api/plane/app/urls/dashboard.py`: touched by every story's route task
- `apps/api/plane/celery.py`: T080, T119, T137
- `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`: T053 → T081 → T104 → T122 → T132 → T141
- `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts` and `packages/i18n/src/locales/en/dashboard.json`: one story at a time

---

## Parallel Example: Foundational

```bash
# After T006–T010 (models + migration):
Task: "T011 Instance config keys in apps/api/plane/utils/instance_config_variables/core.py"
Task: "T012 Factories in apps/api/plane/tests/factories.py"
Task: "T014 visibility.py"   Task: "T015 cache.py"   Task: "T016 activity.py"
Task: "T024 TS types"        Task: "T025 TS constants"
# Then the tests T021, T022 and T023 together
```

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T029 test_aggregate.py"  Task: "T030 test_dashboard_widgets_app.py"
Task: "T031 test_dashboard_visibility_app.py"  Task: "T032 vitest helpers"
# Frontend leaf components together (after T039–T042):
Task: "T043 widget renderers"  Task: "T044 widget frame/menu"
Task: "T045 drill-in modal"    Task: "T048 filters bar"   Task: "T049 list + create modal"
```

## Parallel Example: User Story 2

```bash
Task: "T053 test_dashboard_permissions_app.py"  Task: "T054 test_dashboard_sharing_app.py"
Task: "T063 share-modal.tsx"  Task: "T064 transfer/delete modals"  Task: "T066 presentation view"
```

## Parallel Example: User Story 3

```bash
Task: "T069 test_schedule.py"  Task: "T070 test_dashboard_digest_task.py"
Task: "T071 test_dashboard_digests_app.py"  Task: "T072 test_dashboard_unsubscribe.py"
Task: "T073 schedule.py"  Task: "T075 throttles/dashboard.py"  Task: "T077 email templates"
```

## Parallel Example: User Story 4

```bash
Task: "T089 test_embed_token.py"  Task: "T090 public payload tests"  Task: "T091 revocation tests"
Task: "T092 embed_token.py"  Task: "T098 services"  Task: "T099 public/embed panel"  Task: "T101 space components"
```

## Parallel Example: User Story 5

```bash
Task: "T105 url_security tests"  Task: "T106 json_path tests"  Task: "T107 external_metric tests"
Task: "T108 fetch task tests"    Task: "T109 external contract tests"  Task: "T110 settings contract tests"
Task: "T111 ip_address.py never_allow"  Task: "T113 json_path.py"  Task: "T117 test-connection throttle"
Task: "T124 editor fields"  Task: "T125 external widget"  Task: "T126 space external renderer"
```

## Parallel Example: User Story 6

```bash
Task: "T129 test_dashboard_duplicate_app.py"  Task: "T133 service + store action"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational. Visibility, access and cache keys are the safety core (SC-006)
3. Phase 3: US1
4. **Stop and validate** with quickstart.md S1 and T029–T032. Dashboards stay Private/owner-only, unless access is set directly for testing, until US2 ships

### Incremental Delivery

1. Setup + Foundational ⇒ foundation ready
2. US1 ⇒ MVP (build and view with own visibility)
3. US2 ⇒ sharing, co-editing and presentation. **P1 release**
4. US3 (digests) and US4 (public/embed) ⇒ P2 increments, each validated with S3/S4
5. US5 (external metric) and US6 (duplicate) ⇒ P3 increments, validated with S5/S6
6. Polish ⇒ warmer/performance (SC-002/003/005), admin page, translations, full gates

### Parallel Team Strategy

After Foundational and US1:

- Developer A: US2 (sharing, permission matrix)
- Developer B: US3 (digests, email, unsubscribe)
- Developer C: US4 (public page, embeds, revocation)
- Then US5 (needs care in shared `url_security`) and US6

Coordinate on the shared-file hotspots listed above.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map tasks to spec.md user stories for traceability
- data-model.md is the canonical source for field constraints. Tasks cite `data-model.md` `Entity.field` instead of restating rules
- The server enforces every FR-040 rule. UI gating via `capabilities` is a convenience only
- Commit after each task or logical group; open the PR against `preview`
- Decisions made during task generation (nobody was available to confirm them):
  1. Tests are included, because AGENTS.md mandates unit tests for every feature.
  2. Workspace-flag/settings resolution lives in `access.py`, not a separate module.
  3. The sharing and external contract tests are split into `test_dashboard_sharing_app.py` and `test_dashboard_external_app.py`, in addition to the plan's file list, to keep files focused.
  4. The admin instance settings page and cache warmer go in Polish, because the APIs/env vars already cover the story tests.
  5. The workspace settings web page is built incrementally: US2 activity/manage, US3 sender name, US4 public toggle, US5 internal sources.
