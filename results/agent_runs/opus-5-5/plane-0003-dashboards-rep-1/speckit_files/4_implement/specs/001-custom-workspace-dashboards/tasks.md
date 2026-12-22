---

description: "Task list for Custom Workspace Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-custom-workspace-dashboards/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (app-api.md, public-api.md, tokens.md, settings.md, ui-routes.md), quickstart.md

**Tests**: Included. The repository's `AGENTS.md` requires unit tests for every feature, and plan.md (gate G2) and quickstart.md §3 list the required pytest unit/contract files and vitest suites. Backend tests are pytest under `apps/api/plane/tests/` (markers `unit`, `contract`) and run with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract" -k dashboard`. Frontend logic is tested with vitest in `packages/blocks` and `packages/utils` (research R-18), because `apps/web`, `apps/space` and `apps/admin` have no test runner.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names exact file paths

## Conventions that apply to every task

- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (copy it from an existing file such as `apps/api/plane/db/apps.py`).
- Field constraints are defined in `data-model.md`; tasks cite fields as `data-model.md` `Entity.field` instead of restating the rules. Endpoint shapes, permission keys (V/E/A/WM/WA) and error codes come from `contracts/app-api.md`.
- Every in-app endpoint begins with `require_dashboards_enabled` (T017) and evaluates permissions with `utils/dashboards/permissions.py` (T018). A dashboard the caller cannot view returns 404, not 403.
- All new user-facing strings go in the `dashboards` i18n namespace, in `en` and in every locale under `packages/i18n/src/locales/<lang>/dashboards.json`, edited with the `translate` skill.
- Logs record IDs, counts, error classes and hosts only, never email addresses, URL paths/queries, header values or response excerpts.

## Decisions taken while generating tasks (no one was available to answer)

1. **Public service location**: `contracts/ui-routes.md` and plan.md name `apps/space/services/public-dashboard.service.ts`, but `apps/space` has no `services/` folder; it uses `Sites*Service` classes from `@plane/services`. The public client is therefore `SitesDashboardService` in `packages/services/src/workspace-dashboard/sites-dashboard.service.ts` (T120, T130).
2. **Shared prerequisites moved into Foundational**: `public_projection.py` (needed by US5 digests and US6 public pages), the workspace Dashboards settings API and page (needed by US4, US5 and US6), the instance admin page (needed by US4 and US6), the throttles module and the `invalidate_public_status` helper are built in Phase 2 so that later stories don't depend on each other.
3. **Project-options endpoint in US1**: plan.md lists it under US2, but the US1 widget editor needs a project picker. The endpoint (owner ∩ editor intersection, FR-016) is built in US1; US2 adds the editor-specific contract tests.
4. **Signal wiring**: `plane.db` has no `AppConfig.ready()`. Public-status invalidation signals live in `apps/api/plane/utils/dashboards/signals.py` and are connected from a new `ready()` in `apps/api/plane/db/apps.py` (T127).
5. **Guest *Duplicate***: follows research R-21 (guests get `403 GUEST_CANNOT_EDIT`, action hidden). Still pending PM confirmation.
6. **Digest un-pause on transfer**: the transfer endpoint is built in US2; clearing `owner_inactive` pauses is added in US5 (T107), because it needs `schedule.py`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings, configuration keys and empty packages.

- [X] T001 Add the matplotlib backend dependency with `cd apps/api && uv add matplotlib==<current stable pin>` and commit `apps/api/pyproject.toml` and `apps/api/uv.lock` (research R-11; uv must match `required-version`)
- [X] T002 [P] Add `react-grid-layout` (and its `@types` package if it ships no types) and `html-to-image` to the `catalog:` in `pnpm-workspace.yaml`; reference them with `catalog:` from `apps/web/package.json` (`react-grid-layout`) and `packages/blocks/package.json` (`html-to-image`), then run `pnpm install` to update `pnpm-lock.yaml` (research R-06, R-12)
- [X] T003 [P] Add a vitest `unit` project to `packages/utils`: create `packages/utils/vitest.config.ts` modelled on `packages/blocks/vitest.config.ts` and add the `test` script and `vitest` devDependency (`catalog:`) to `packages/utils/package.json` (research R-18)
- [X] T004 [P] Create empty backend packages with the copyright header: `apps/api/plane/utils/dashboards/__init__.py`, `apps/api/plane/utils/dashboards/render/__init__.py`, `apps/api/plane/app/views/dashboard/__init__.py`, `apps/api/plane/tests/unit/utils/dashboards/__init__.py`
- [X] T005 [P] Add the `DASHBOARDS_*` server settings from `contracts/settings.md` §Server settings to `apps/api/plane/settings/common.py` (read from env with the listed defaults; clamp `DASHBOARDS_PUBLIC_STATUS_TTL_SECONDS` to at most 60) and document them in `apps/api/.env.example`
- [X] T006 [P] Declare `dashboards_config_variables` (the four keys in `data-model.md` §Instance configuration, category `DASHBOARDS`, `is_encrypted: False`) in `apps/api/plane/utils/instance_config_variables/core.py` and add them to `core_config_variables` (contracts/settings.md)
- [X] T007 [P] Create `packages/types/src/instance/dashboards.ts` with `TInstanceDashboardsConfigurationKeys`, union it into `TInstanceConfigurationKeys` in `packages/types/src/instance/base.ts`, and export it from `packages/types/src/instance/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models and the single migration, feature gate, permissions, visibility, cache, projection, shared settings, and the frontend types/constants/services/store/i18n scaffolding that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Models and migration (all in one migration, plan gate G5)

- [X] T008 Create `WorkspaceDashboard` (table `workspace_dashboards`, extends `WorkspaceBaseModel`) in `apps/api/plane/db/models/dashboard.py` with fields, choices, defaults and indexes per `data-model.md` `WorkspaceDashboard.name`, `WorkspaceDashboard.description`, `WorkspaceDashboard.logo_props`, `WorkspaceDashboard.owner`, `WorkspaceDashboard.access`, `WorkspaceDashboard.saved_filters`, `WorkspaceDashboard.is_public`, `WorkspaceDashboard.publication_generation`, `WorkspaceDashboard.last_opened_at`, `WorkspaceDashboard.sort_order`
- [X] T009 Add `WorkspaceDashboardMember` (table `workspace_dashboard_members`) to `apps/api/plane/db/models/dashboard.py` per `data-model.md` `WorkspaceDashboardMember.dashboard`, `WorkspaceDashboardMember.member`, `WorkspaceDashboardMember.role`, including the partial unique constraint on `(dashboard, member)` where `deleted_at IS NULL`
- [X] T010 Add `WorkspaceDashboardWidget` (table `workspace_dashboard_widgets`) and the through model `WorkspaceDashboardWidgetProject` (table `workspace_dashboard_widget_projects`, partial unique `(widget, project)`) to `apps/api/plane/db/models/dashboard.py` per `data-model.md` `WorkspaceDashboardWidget.dashboard`, `WorkspaceDashboardWidget.type`, `WorkspaceDashboardWidget.title`, `WorkspaceDashboardWidget.position`, `WorkspaceDashboardWidget.display`, `WorkspaceDashboardWidget.config`, `WorkspaceDashboardWidget.config_version`, `WorkspaceDashboardWidget.projects`, `WorkspaceDashboardWidget.header_value_encrypted`, `WorkspaceDashboardWidget.header_origin`, `WorkspaceDashboardWidget.credentials_needed` (secret fields are model columns outside `config`; content validation is done in serializers, T053 and T093)
- [X] T011 Add `WorkspaceDashboardExternalState` (table `workspace_dashboard_external_states`) to `apps/api/plane/db/models/dashboard.py` per `data-model.md` `WorkspaceDashboardExternalState.widget`, `WorkspaceDashboardExternalState.last_value`, `WorkspaceDashboardExternalState.last_success_at`, `WorkspaceDashboardExternalState.history`, `WorkspaceDashboardExternalState.last_attempt_at`, `WorkspaceDashboardExternalState.last_error_status`, `WorkspaceDashboardExternalState.last_error_excerpt`, `WorkspaceDashboardExternalState.next_fetch_at`
- [X] T012 Add `WorkspaceDashboardDigest`, `WorkspaceDashboardDigestRecipient` and `WorkspaceDashboardDigestSendLog` (tables `workspace_dashboard_digests`, `workspace_dashboard_digest_recipients`, `workspace_dashboard_digest_send_logs`) to `apps/api/plane/db/models/dashboard.py` per `data-model.md` `WorkspaceDashboardDigest.dashboard`, `WorkspaceDashboardDigest.subject`, `WorkspaceDashboardDigest.frequency`, `WorkspaceDashboardDigest.weekdays`, `WorkspaceDashboardDigest.day_of_month`, `WorkspaceDashboardDigest.send_time`, `WorkspaceDashboardDigest.timezone`, `WorkspaceDashboardDigest.next_run_at`, `WorkspaceDashboardDigest.last_sent_at`, `WorkspaceDashboardDigest.is_paused`, `WorkspaceDashboardDigest.pause_reason`; `WorkspaceDashboardDigestRecipient.digest`, `WorkspaceDashboardDigestRecipient.kind`, `WorkspaceDashboardDigestRecipient.member`, `WorkspaceDashboardDigestRecipient.email`, `WorkspaceDashboardDigestRecipient.unsubscribe_nonce`, `WorkspaceDashboardDigestRecipient.unsubscribed_at`, `WorkspaceDashboardDigestRecipient.resubscribed_notice_pending` (with the partial uniques on `(digest, member)` and `(digest, email)`); `WorkspaceDashboardDigestSendLog.digest`, `WorkspaceDashboardDigestSendLog.trigger`, `WorkspaceDashboardDigestSendLog.sent_by`, `WorkspaceDashboardDigestSendLog.recipient_count`, `WorkspaceDashboardDigestSendLog.delivered_count`, `WorkspaceDashboardDigestSendLog.skipped_count`, `WorkspaceDashboardDigestSendLog.failed_count`, `WorkspaceDashboardDigestSendLog.outcome`, `WorkspaceDashboardDigestSendLog.error_class`
- [X] T013 Add `WorkspaceDashboardSetting` (table `workspace_dashboard_settings`) and `WorkspaceDashboardActivity` (table `workspace_dashboard_activities`, ordering `-created_at`, index `(workspace, created_at)`) to `apps/api/plane/db/models/dashboard.py` per `data-model.md` `WorkspaceDashboardSetting.workspace`, `WorkspaceDashboardSetting.is_enabled`, `WorkspaceDashboardSetting.allow_public_dashboards`, `WorkspaceDashboardSetting.digest_sender_name`, `WorkspaceDashboardSetting.internal_sources`; `WorkspaceDashboardActivity.dashboard`, `WorkspaceDashboardActivity.dashboard_name`, `WorkspaceDashboardActivity.actor`, `WorkspaceDashboardActivity.verb` (choices from research R-15), `WorkspaceDashboardActivity.old_value`, `WorkspaceDashboardActivity.new_value`
- [X] T014 [P] Add `("dashboard", "Dashboard")` to `TYPE_CHOICES` in `apps/api/plane/db/models/deploy_board.py` per `data-model.md` `DeployBoard.entity_name` (§DeployBoard)
- [X] T015 Export all ten new models from `apps/api/plane/db/models/__init__.py`
- [X] T016 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n workspace_dashboards` (expected `apps/api/plane/db/migrations/0126_workspace_dashboards.py`) and commit it with the rewritten `apps/api/migrations_lockfile.txt`; never edit the lockfile by hand

### Domain helpers (`apps/api/plane/utils/dashboards/`)

- [X] T017 [P] Implement `is_dashboards_enabled(workspace)` and `require_dashboards_enabled(workspace)` (raises a DRF exception rendering `404 {"error": "feature_disabled"}`) in `apps/api/plane/utils/dashboards/gate.py`, resolving `data-model.md` `WorkspaceDashboardSetting.is_enabled` with NULL falling back to instance key `DASHBOARDS_ENABLED_BY_DEFAULT` (research R-02)
- [X] T018 [P] Implement `can_view`, `can_edit`, `can_administer`, `is_workspace_member_or_admin` (role ≥ 15) and `owner_active` in `apps/api/plane/utils/dashboards/permissions.py`, exactly as the *Derived rules* under `data-model.md` §WorkspaceDashboard describe (always re-check active `WorkspaceMember` and current workspace role; use `data-model.md` `WorkspaceDashboard.access` and `WorkspaceDashboardMember.role`), plus a `get_viewable_dashboard_or_404(request, slug, dashboard_id)` helper
- [X] T019 [P] Implement `resolve_scope(user, workspace, project_ids) -> VisibilityScope` (`accessible`, `guest_restricted`, `excluded_count`, `unavailable_count`, `fingerprint`, `issue_queryset()`) in `apps/api/plane/utils/dashboards/visibility.py` per research R-03, using `Issue.issue_objects` and the guest `created_by` restriction when `guest_view_all_features` is false
- [X] T020 [P] Implement result-cache helpers in `apps/api/plane/utils/dashboards/cache.py`: `result_key(widget_id, config_version, filters_hash, surface, scope_fp)`, `filters_hash(normalised_filters)`, `get_result`/`set_result` (TTL `DASHBOARDS_RESULT_TTL_SECONDS`) and the single-flight lock `dash:lock:{key}` (30 s, waiters poll ≤ 2 s), per research R-07 and `data-model.md` §Ephemeral state
- [X] T021 [P] Implement `record(workspace, actor, verb, dashboard=None, old_value=None, new_value=None)` in `apps/api/plane/utils/dashboards/activity.py`, writing `WorkspaceDashboardActivity` in the caller's transaction and snapshotting `data-model.md` `WorkspaceDashboardActivity.dashboard_name`; values truncated to the `data-model.md` `WorkspaceDashboardActivity.old_value` / `WorkspaceDashboardActivity.new_value` length and never containing URLs or secrets (research R-15)
- [X] T022 [P] Create `apps/api/plane/utils/dashboards/publication.py` with `bump_generation(dashboard)` (increments `data-model.md` `WorkspaceDashboard.publication_generation` with an `F()` update) and `invalidate_public_status(dashboard_ids)` / `invalidate_workspace_public_status(workspace_id)` that delete `dash:pub:{id}` through `transaction.on_commit` (research R-08); US6 adds `get_public_status` to this module
- [X] T023 [P] Implement `project_public(dashboard, widgets, results, generation)` in `apps/api/plane/utils/dashboards/public_projection.py` as an allow-list builder that returns exactly the `PublicDashboard` shape in `contracts/public-api.md` (opaque `sha256(generation:widget_id)[:12]` ids, allow-listed `display` keys from `data-model.md` `WorkspaceDashboardWidget.display`, assignee relabelling to "Assignee n"/"Unassigned" ordered by value, tables reduced to `row_count`, external widgets reduced to `{state, value, unit, sparkline, stale_since}`) per research R-09
- [X] T024 [P] Create the three throttles `DashboardPublicRateThrottle` (IP, `DASHBOARDS_PUBLIC_THROTTLE_RATE`), `DashboardTestConnectionUserThrottle` and `DashboardTestConnectionWorkspaceThrottle` in `apps/api/plane/throttles/dashboard.py` (research R-17); 429 responses use `{"error": "RATE_LIMITED"}` for in-app endpoints and no body detail for public ones

### Shared API surface

- [X] T025 Create `FiltersSerializer` (contracts/app-api.md §Filters; unknown keys or wrong types → `400 INVALID_FILTERS`) used for `data-model.md` `WorkspaceDashboard.saved_filters`, `WorkspaceDashboardWidget.config.filters` and viewer personal filters, plus `normalise_filters()` for hashing, in `apps/api/plane/app/serializers/dashboard.py`; export from `apps/api/plane/app/serializers/__init__.py`
- [X] T026 Create the base view class `DashboardBaseAPIView` (session auth, active workspace member check, `require_dashboards_enabled`, `get_dashboard()` returning 404 when not viewable, uniform `{"error", "detail"}` error helper) at the top of `apps/api/plane/app/views/dashboard/base.py`
- [X] T027 Create `apps/api/plane/app/urls/dashboard.py` (initially only the settings/activity routes from T030) and include it in `apps/api/plane/app/urls/__init__.py`
- [X] T028 Implement the operator command `dashboards_feature --workspace <slug> (--enable|--disable|--reset)` in `apps/api/plane/db/management/commands/dashboards_feature.py`, writing `data-model.md` `WorkspaceDashboardSetting.is_enabled` and calling `invalidate_workspace_public_status` (contracts/settings.md §Workspace feature flag)
- [X] T029 Add the read-only `dashboards_enabled: bool` field (from `is_dashboards_enabled`) to the workspace serializers used by `GET /api/workspaces/{slug}/` and the user's workspace list in `apps/api/plane/app/serializers/workspace.py` (contracts/app-api.md, last paragraph of §Workspace Dashboards settings)
- [X] T030 Implement `GET/PATCH dashboards-settings/` and `GET dashboards-activity/` (WA only) in `apps/api/plane/app/views/dashboard/settings.py` with `WorkspaceDashboardSettingSerializer` in `apps/api/plane/app/serializers/dashboard.py`, validating `data-model.md` `WorkspaceDashboardSetting.internal_sources` (also `403` when instance `DASHBOARDS_ALLOW_INTERNAL_SOURCES` is `"0"`), `WorkspaceDashboardSetting.digest_sender_name` and `WorkspaceDashboardSetting.allow_public_dashboards` (turning it off calls `invalidate_workspace_public_status`); log `workspace.internal_sources_changed` activity; create the setting row lazily; register the routes in `apps/api/plane/app/urls/dashboard.py`

### Foundational backend tests

- [X] T031 [P] Unit tests for `resolve_scope` (owner of A+B, member of A only, restricted guest in A, archived/deleted project, fingerprint equality for identical scopes and difference for restricted guests) in `apps/api/plane/tests/unit/utils/dashboards/test_visibility.py`
- [X] T032 [P] Unit tests for cache keys (version, filters hash, surface and scope all present; differing scopes never share a key; lock behaviour) in `apps/api/plane/tests/unit/utils/dashboards/test_cache_keys.py`
- [X] T033 [P] Unit tests for `project_public` (allow-listed keys only, assignee relabelling, table → row_count, external without url/excerpt, alias changes with generation) in `apps/api/plane/tests/unit/utils/dashboards/test_public_projection.py`
- [X] T034 [P] Unit tests for `gate.py` and `permissions.py` (flag NULL/True/False with instance default; view/edit/administer for owner, editor, editor demoted to guest, member viewer, guest viewer, admin not on dashboard, user who left the workspace) in `apps/api/plane/tests/unit/utils/dashboards/test_permissions.py`
- [X] T035 [P] Contract tests for `dashboards-settings/` and `dashboards-activity/` (WA only; loopback/link-local/IPv4-mapped/unspecified CIDRs → 400; instance disallow → 403; feature flag off → 404 `feature_disabled`; activity row written) in `apps/api/plane/tests/contract/app/test_dashboard_settings_app.py`

### Frontend scaffolding

- [X] T036 [P] Create the types `TWorkspaceDashboard`, `TWorkspaceDashboardListItem`, `TWorkspaceDashboardWidget`, `TWidgetType`, `TWidgetDisplay`, `TGridPosition`, `TPlaneDataWidgetConfig`, `TExternalWidgetConfig`, `TDashboardFilters`, `TWidgetResult`, `TTableRow`, `TWidgetRenderData`, `TPublicDashboard`, `TDashboardDigest`, `TDashboardDigestInput`, `TDashboardMember`, `TWorkspaceDashboardSettings`, `TDashboardActivity` from the shapes in `contracts/app-api.md` and `contracts/public-api.md` in `packages/types/src/workspace-dashboard/` (`index.ts` plus one file per area), export them from `packages/types/src/index.ts`, add `"dashboards"` to `TWorkspaceSettingsTabs` in `packages/types/src/settings.ts`, and add `dashboards_enabled?: boolean` to `IWorkspace` in `packages/types/src/workspace.ts`
- [X] T037 [P] Create `packages/constants/src/workspace-dashboard.ts` (widget types, `MAX_WIDGETS=24`, `MAX_DIGESTS=5`, `MAX_EXTERNAL_RECIPIENTS=20`, `GRID_COLS=12`, `ROW_HEIGHT=80`, refresh intervals, presentation refresh 5 min, filter presets, table column allow-list) and export it from `packages/constants/src/index.ts` (contracts/ui-routes.md)
- [X] T038 [P] Add the `dashboards` sidebar item (`labelTranslationKey: "workspace_dashboards"`, `href: "/dashboards/"`, icon `DashboardsOutline`, access admin/member/guest) to `WORKSPACE_SIDEBAR_STATIC_NAVIGATION_ITEMS` and its links list in `packages/constants/src/workspace.ts`, and the admin-only `dashboards` entry under `FEATURES` in `WORKSPACE_SETTINGS` / `GROUPED_WORKSPACE_SETTINGS` in `packages/constants/src/settings/workspace.ts` (research R-20, contracts/ui-routes.md)
- [X] T039 [P] Create `WorkspaceDashboardService extends APIService` in `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts` with one method per endpoint in `contracts/app-api.md` (dashboards, widgets, test-connection, data, items, export CSV as blob, members, public controls, digests, settings, activity), add `packages/services/src/workspace-dashboard/index.ts`, and export from `packages/services/src/index.ts`
- [X] T040 [P] Create the `dashboards` namespace: `packages/i18n/src/locales/<lang>/dashboards.json` for every locale directory (bg, cs, de, en, es, fr, id, it, ja, ka-ge, ko, nl, pl, pt-BR, ro, ru, sk, tr-TR, ua, vi-VN, zh-CN, zh-TW) with the existing-referenced keys `dashboards.widget.color_palettes.{modern,horizon,earthen}` and common state strings ("No data you can access", "Some projects are not included", "Some projects are no longer available", "No data yet", "This dashboard is not available"); register it in `packages/i18n/src/constants/namespaces.ts`; run `pnpm --filter=@plane/i18n sync:check` (research R-19; use the `translate` skill)
- [X] T041 [P] Implement layout helpers (`clampPosition`, `toGridLayout`, `fromGridLayout` enforcing `data-model.md` `WorkspaceDashboardWidget.position`) in `packages/utils/src/dashboards/layout.ts` and filter helpers (`normaliseFilters`, `mergeFilters`, `isEmptyFilters` matching contracts/app-api.md §Filters) in `packages/utils/src/dashboards/filters.ts`, export via `packages/utils/src/dashboards/index.ts` and `packages/utils/src/index.ts`, with tests `packages/utils/src/dashboards/layout.test.ts` and `packages/utils/src/dashboards/filters.test.ts`
- [X] T042 Create the store skeleton `WorkspaceDashboardStore` in `apps/web/store/workspace-dashboard/workspace-dashboard.store.ts`, register it as `workspaceDashboard` on `CoreRootStore` (including `resetOnSignOut`) in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-workspace-dashboard.ts`
- [X] T043 Render the `dashboards` sidebar item only when `currentWorkspace.dashboards_enabled` is true in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx` (FR-055)
- [X] T044 Add the `"./dashboards"` subpath export to `packages/blocks/package.json` and create `packages/blocks/src/dashboards/index.ts` (picked up by the `src/*/index.ts` entry in `packages/blocks/tsdown.config.ts`)
- [X] T045 Build the workspace Dashboards settings page: route in `apps/web/app/routes/core.ts`, page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx`, icon in `apps/web/components/settings/workspace/sidebar/item-icon.tsx`, and components in `apps/web/components/workspace-dashboards/settings/` (internal-sources editor shown read-only with a notice when `internal_sources_allowed_by_instance` is false, digest sender name, allow-public switch, paginated activity feed); add its strings to every `dashboards.json`
- [X] T046 Build the instance admin page with three toggles (*Enable public dashboards*, *Enable external metric widgets*, *Allow workspace internal sources*) calling `PATCH /api/instances/configurations/`: `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx` and `apps/admin/app/(all)/(dashboard)/dashboards/form.tsx`, route in `apps/admin/app/routes.ts`, sidebar entry in `apps/admin/hooks/use-sidebar-menu/core.ts` (contracts/settings.md)

**Checkpoint**: Migration applies, the gate and settings endpoints work, the sidebar item appears for enabled workspaces, and foundational unit tests pass.

---

## Phase 3: User Story 1 - Build a dashboard and view it with my own visibility (Priority: P1) 🎯 MVP

**Goal**: Admins and members create dashboards, lay out Number/Bar/Line/Pie/Table widgets on a 12-column grid, and every viewer sees each widget computed only over work they can see, with personal filters and drill-in.

**Independent Test**: quickstart.md S1. Create a dashboard with every Plane-data widget type over projects A and B; open it as owner, member-of-A-only and restricted guest; compare numbers, series and rows with what each sees in Plane; check the 25th-widget refusal, layout persistence, personal filters and drill-in.

### Tests for User Story 1 ⚠️

> Write these first and make sure they fail before implementing.

- [X] T047 [P] [US1] Unit tests for `query.py` (each measure; each group-by including date bucketing; `segment_by`; dashboard → widget → personal filter AND-combination; `cycle_progress` only with `cycle`/number; table ≤ 50 rows with chosen sort; estimate points skip non-numeric systems) in `apps/api/plane/tests/unit/utils/dashboards/test_query.py`
- [X] T048 [P] [US1] Contract tests for dashboard CRUD (create → private, caller is owner, activity `dashboard.created`; guest create → 403; list returns only viewable; `PATCH saved_filters` by E bumps every widget's `config_version`; viewer PATCH → 404/403; delete soft-deletes and bumps generation) in `apps/api/plane/tests/contract/app/test_dashboard_crud_app.py`
- [X] T049 [P] [US1] Contract tests for widgets and layout (24-widget limit → `400 WIDGET_LIMIT_REACHED`, invalid positions → 400, type immutable, config validation errors, project the saver or owner isn't a member of → `400 PROJECT_NOT_ACCESSIBLE`, bulk layout last write wins, project-options returns owner ∩ caller non-archived projects) in `apps/api/plane/tests/contract/app/test_dashboard_widgets_app.py`
- [X] T050 [P] [US1] Contract tests for data visibility (owner, member-of-A, restricted guest each get their own numbers; `partial=true` without project names; `state=no_access`; `state=projects_unavailable`; personal filters change results but are not persisted; hidden label/assignee IDs are ignored silently; results are never shared across scopes; drill-in `items/` rows limited to the viewer's scope) in `apps/api/plane/tests/contract/app/test_dashboard_data_visibility_app.py`

### Implementation for User Story 1

- [X] T051 [US1] Implement `compute_widget_result(widget, scope, filters, *, surface)` in `apps/api/plane/utils/dashboards/query.py` per research R-04 (measures, group-by via `utils/build_chart.py::build_analytics_chart`, segments, date buckets, table rows and `row_count`, states `ok`/`no_access`/`no_data`/`projects_unavailable`, `partial`), plus `segment_queryset(widget, scope, filters, segment_key)` for drill-in; wrap computation with the cache and single-flight lock from `cache.py`
- [X] T052 [US1] Implement `DashboardListItemSerializer`, `DashboardSerializer` (with `role`, `can`, `owner_active`, widgets; `public_url` left `null` until US6) and `DashboardCreateUpdateSerializer` in `apps/api/plane/app/serializers/dashboard.py`, validating `data-model.md` `WorkspaceDashboard.name`, `WorkspaceDashboard.description`, `WorkspaceDashboard.logo_props` and `WorkspaceDashboard.saved_filters` (via `FiltersSerializer`)
- [X] T053 [US1] Implement `DashboardWidgetSerializer` for Plane-data widgets in `apps/api/plane/app/serializers/dashboard.py`, validating `data-model.md` `WorkspaceDashboardWidget.type`, `WorkspaceDashboardWidget.title`, `WorkspaceDashboardWidget.position`, `WorkspaceDashboardWidget.display`, `WorkspaceDashboardWidget.config.project_ids` (saver **and** owner must be active members, else `PROJECT_NOT_ACCESSIBLE`), `WorkspaceDashboardWidget.config.measure`, `WorkspaceDashboardWidget.config.group_by`, `WorkspaceDashboardWidget.config.segment_by`, `WorkspaceDashboardWidget.config.filters`, `WorkspaceDashboardWidget.config.table`; sync `WorkspaceDashboardWidget.projects`; bump `WorkspaceDashboardWidget.config_version` on every config/display save; output the reduced `config` (`{project_count}`) for viewers per contracts/app-api.md §Widget
- [X] T054 [US1] Implement dashboard views in `apps/api/plane/app/views/dashboard/base.py`: `GET/POST dashboards/` (POST requires WM, records `dashboard.created`), `GET dashboards/{id}/` (updates `data-model.md` `WorkspaceDashboard.last_opened_at` at most once per 5 min using `dash:opened:{id}`), `PATCH dashboards/{id}/` for E fields (bumps all widget versions when `saved_filters` changes; `access` is rejected here until US2), `DELETE dashboards/{id}/` (A: soft-delete dashboard and children, soft-delete its DeployBoard, `bump_generation`, `invalidate_public_status`, record `dashboard.deleted`), and `GET dashboards/{id}/project-options/` (E; owner ∩ caller active, non-archived projects)
- [X] T055 [US1] Implement widget views in `apps/api/plane/app/views/dashboard/widget.py`: `POST dashboards/{id}/widgets/` (E; count non-deleted widgets under `select_for_update` on the dashboard row, refuse the 25th with `WIDGET_LIMIT_REACHED` per `data-model.md` `WorkspaceDashboardWidget.dashboard`), `PATCH`/`DELETE dashboards/{id}/widgets/{wid}/`, and `PATCH dashboards/{id}/layout/` (E; bulk positions, last write wins)
- [X] T056 [US1] Implement data views in `apps/api/plane/app/views/dashboard/data.py`: `POST dashboards/{id}/data/` (V; validates personal filters with `FiltersSerializer`, never persists them, resolves the caller's scope per widget, returns `{results: {widget_id: WidgetResult}}`) and `GET dashboards/{id}/widgets/{wid}/items/` (V; drill-in rows for a segment, paginated with the existing `GlobalPaginator` pattern)
- [X] T057 [US1] Register the US1 routes (dashboards, detail, project-options, widgets, layout, data, items) in `apps/api/plane/app/urls/dashboard.py`
- [X] T058 [P] [US1] Build `WidgetFrame`, `NumberWidget`, `ChartWidget` (bar grouped/stacked/horizontal, line/area, pie/donut over `@plane/blocks/charts/*`), `TableWidget` (rows in app, row count otherwise) and state messages in `packages/blocks/src/dashboards/` (`widget-frame.tsx`, `number-widget.tsx`, `chart-widget.tsx`, `table-widget.tsx`, `widget-state.tsx`) with the `WidgetFrameProps` contract from `contracts/ui-routes.md`; export from `packages/blocks/src/dashboards/index.ts`
- [X] T059 [P] [US1] Vitest tests in `packages/blocks/src/dashboards/widget-frame.test.tsx` (each state renders its message, partial note shows without project names, `onSegmentClick` fires only for `surface="app"`, `extras` ignored for `surface="public"`)
- [X] T060 [US1] Implement list/CRUD actions and session-scoped personal filters (`sessionStorage` key `dashboard-filters:{dashboardId}`, research R-13) in `apps/web/store/workspace-dashboard/workspace-dashboard.store.ts`, and widgets, layout and results in `apps/web/store/workspace-dashboard/widget.store.ts`, using `@plane/utils` dashboard helpers
- [X] T061 [US1] Add the `:workspaceSlug/dashboards` and `:workspaceSlug/dashboards/:dashboardId` routes to `apps/web/app/routes/core.ts` (contracts/ui-routes.md)
- [X] T062 [US1] Build the list page `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/layout.tsx` and `page.tsx` with components in `apps/web/components/workspace-dashboards/list/` (list rows, empty state leading to *New dashboard* for admins/members only, create modal with name, description and emoji/icon picker)
- [X] T063 [US1] Build the detail page `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and the grid in `apps/web/components/workspace-dashboards/grid/` (`react-grid-layout`, 12 columns, row height 80, drag/resize only in edit mode for E, layout saved through the layout endpoint, widgets rendered with `WidgetFrame` `surface="app"`, toast on `WIDGET_LIMIT_REACHED`)
- [X] T064 [US1] Build the Plane-data widget editor in `apps/web/components/workspace-dashboards/widget-editor/` (type, title, project picker fed by `project-options/`, measure, group-by, segment-by, widget filters, table columns/sort, display options) with client-side rules mirroring T053
- [X] T065 [US1] Build the filter bar in `apps/web/components/workspace-dashboards/filters/` (date range, priority, label, assignee; personal filters for everyone, *Save as default* only for E)
- [X] T066 [US1] Build the drill-in modal in `apps/web/components/workspace-dashboards/drill-in-modal/` calling `items/` for the clicked segment, with rows linking to the normal work-item peek and detail routes
- [X] T067 [US1] Add all US1 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale's `dashboards.json` with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1 is fully usable and testable on its own (MVP).

---

## Phase 4: User Story 2 - Share and co-edit a dashboard inside the workspace (Priority: P1)

**Goal**: Owners and admins manage access levels, editors and viewers; editors co-edit within the project intersection; ownership transfer, duplicate and the admin listing work, with activity recorded.

**Independent Test**: quickstart.md S2 and every row of the FR-007 matrix for owner, editor, member viewer, guest viewer, admin not on the dashboard, and a member it is not shared with.

### Tests for User Story 2 ⚠️

- [X] T068 [P] [US2] Contract tests for the permission matrix rows that exist after US2 (view, data/personal filters, duplicate, edit widgets/layout/saved filters, manage members/access, transfer, delete) × the six roles, 404 for non-viewers, admin listing contents without widgets, and FR-005 (removed member, changed access level, user removed from workspace → next request 404) in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`
- [X] T069 [P] [US2] Contract tests for sharing (guest as editor → `400 GUEST_CANNOT_EDIT`; editor project-options = owner ∩ editor; editor saving a project they aren't in → `400 PROJECT_NOT_ACCESSIBLE`; transfer → new owner, old owner editor, new owner's member row removed, generation bumped, activity; duplicate → private "(copy)" owned by caller, widgets copied without header ciphertext and with `credentials_needed` where a header name exists, no members/digests/public; guest duplicate → `403 GUEST_CANNOT_EDIT`) in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py`

### Implementation for User Story 2

- [X] T070 [US2] Implement `DashboardMemberSerializer` and member views `GET/POST dashboards/{id}/members/`, `PATCH/DELETE dashboards/{id}/members/{mid}/` in `apps/api/plane/app/serializers/dashboard.py` and `apps/api/plane/app/views/dashboard/member.py`, validating `data-model.md` `WorkspaceDashboardMember.member` and `WorkspaceDashboardMember.role` (owner never gets a row), and recording `dashboard.member_added` / `member_removed` / `member_role_changed`
- [X] T071 [US2] Allow A to change `data-model.md` `WorkspaceDashboard.access` through `PATCH dashboards/{id}/` in `apps/api/plane/app/views/dashboard/base.py`, recording `dashboard.access_changed`
- [X] T072 [US2] Implement `POST dashboards/{id}/transfer-ownership/` (A) in `apps/api/plane/app/views/dashboard/base.py`: new owner must satisfy `data-model.md` `WorkspaceDashboard.owner`; soft-delete the new owner's member row, add an `editor` row for the previous owner, `bump_generation`, `invalidate_public_status`, record `dashboard.ownership_transferred`
- [X] T073 [US2] Implement `POST dashboards/{id}/duplicate/` (V and WM, research R-21) in `apps/api/plane/app/views/dashboard/base.py`: new private dashboard owned by the caller named "{name} (copy)" (task-specific narrowing: truncate the original name so the suffixed name still satisfies `data-model.md` `WorkspaceDashboard.name`), copy layout, saved filters and every widget's `config`/`display`/`position`, set `data-model.md` `WorkspaceDashboardWidget.header_value_encrypted` and `WorkspaceDashboardWidget.header_origin` to NULL and `WorkspaceDashboardWidget.credentials_needed` true where `config.header_name` is set; do not copy members, digests, external state or public access
- [X] T074 [US2] Implement `GET dashboards/admin/` (WA; all workspace dashboards with owner, access, public status and widget count, no widget content) in `apps/api/plane/app/views/dashboard/base.py`
- [X] T075 [US2] Register the US2 routes (members, transfer-ownership, duplicate, admin) in `apps/api/plane/app/urls/dashboard.py`
- [X] T076 [US2] Add members, access level, transfer, duplicate and admin-list actions to `apps/web/store/workspace-dashboard/workspace-dashboard.store.ts`
- [X] T077 [US2] Build the share modal in `apps/web/components/workspace-dashboards/share-modal/` (access level selector and member management for A; guests offered only as viewers; transfer ownership dialog for A; read-only member list for others)
- [X] T078 [US2] Add the "All dashboards" admin tab to the list page, the *Duplicate* action (hidden for guests) to list and detail, and the "transfer ownership" banner when `owner_active=false`, in `apps/web/components/workspace-dashboards/list/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx`
- [X] T079 [US2] Add all US2 strings to every `packages/i18n/src/locales/<lang>/dashboards.json` with the `translate` skill and run `sync:check`

**Checkpoint**: US1 and US2 work independently; the matrix is enforced on the server.

---

## Phase 5: User Story 3 - Download and inspect widget data (Priority: P2)

**Goal**: Each widget's ⋯ menu offers *View as table*, *Download PNG* and (in the app only) *Download CSV* limited to the viewer's visibility.

**Independent Test**: quickstart.md S3. For each widget type, use the three actions as viewers with different visibility; check CSV columns, rows and formula neutralisation; confirm public surfaces offer only *View as table* and *Download PNG*.

### Tests for User Story 3 ⚠️

- [X] T080 [P] [US3] Contract tests for `export.csv` (columns `ID,Title,State,Assignee,Due date`; rows limited to the viewer's scope including restricted guests; values starting with `=`, `+`, `-`, `@` neutralised; 50,000-row cap; non-viewer → 404; no such route under `/api/public/`) in `apps/api/plane/tests/contract/app/test_dashboard_export_app.py`
- [X] T081 [P] [US3] Vitest tests in `packages/blocks/src/dashboards/widget-menu.test.tsx` (app menu has three actions; public menu has exactly *View as table* and *Download PNG* and ignores `extras`; *View as table* renders the series; `useWidgetPng` calls a mocked `html-to-image.toPng` and names the file `${slug(title)}.png`)

### Implementation for User Story 3

- [X] T082 [US3] Implement `GET dashboards/{id}/widgets/{wid}/export.csv` (V) in `apps/api/plane/app/views/dashboard/data.py` with `StreamingHttpResponse`, `segment_queryset` under the caller's scope, `plane.utils.csv_utils.sanitize_csv_row`, and a 50,000-row cap; register it in `apps/api/plane/app/urls/dashboard.py`
- [X] T083 [P] [US3] Implement the ⋯ menu (`widget-menu.tsx`), *View as table* dialog (`view-as-table.tsx`) and `useWidgetPng` hook (`use-widget-png.ts`) in `packages/blocks/src/dashboards/`, wire them into `WidgetFrame` per the surface rules in `contracts/ui-routes.md`, and export from `packages/blocks/src/dashboards/index.ts`
- [X] T084 [US3] Pass `extras.onDownloadCsv` (download the blob from the service and save it) and `extras.rows` from the grid's widget wrapper in `apps/web/components/workspace-dashboards/grid/`
- [X] T085 [US3] Add all US3 strings to every `packages/i18n/src/locales/<lang>/dashboards.json` with the `translate` skill and run `sync:check`

**Checkpoint**: Export and inspection work for every widget type and respect visibility.

---

## Phase 6: User Story 4 - Show an external metric next to Plane charts (Priority: P2)

**Goal**: Editors configure External metric widgets that fetch a JSON number safely (SSRF-hardened, write-only header secret, internal sources only with instance opt-in) and show the last good value with failure badges.

**Independent Test**: quickstart.md S4. Public JSON endpoint with a header, a redirecting endpoint, blocked destinations, an allow-listed private host; check values, Test connection output, failure badges, rate limit, and that the secret never appears.

### Tests for User Story 4 ⚠️

- [X] T086 [P] [US4] Unit tests in `apps/api/plane/tests/unit/utils/dashboards/test_external_fetch.py`: scheme and userinfo refusal; loopback, link-local, metadata (`169.254.169.254`), private, unique-local, multicast, unspecified blocked; private allowed only when listed and the instance key is `"1"`; listed loopback/link-local still blocked; host entries resolved and checked; DNS-rebind pinned to the checked address; ≤ 5 redirects with each hop re-checked; redirect to blocked destination fails; header dropped on cross-origin hop; 1 MB cap; 10 s deadline; GET only; each error class mapped
- [X] T087 [P] [US4] Unit tests for `secret_box` (round-trip, tampered ciphertext and wrong key raise `SecretUnavailable`) in `apps/api/plane/tests/unit/utils/dashboards/test_secret_box.py`
- [X] T088 [P] [US4] Unit tests for the JSON-path subset (dotted keys, indexes, invalid grammar, non-numeric and non-finite values rejected, `Decimal` coercion) in `apps/api/plane/tests/unit/utils/dashboards/test_jsonpath.py`
- [X] T089 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_external_secret_app.py`: header value never in GET/list/detail/duplicate/activity/data responses; `has_header_value` shown; keep/replace/clear protocol; origin change without a value nulls the secret and sets `credentials_needed`; test-connection only for E, uses the stored header only on the saved origin else `HEADER_REQUIRED_FOR_ORIGIN`, returns ≤ 4096-byte excerpt; 11th test in a minute → 429; kill switch → `EXTERNAL_DISABLED` on create/test and `state=disabled` on data; `error` excerpt returned only to E, viewers get `stale_since` only

### Implementation for User Story 4

- [X] T090 [P] [US4] Implement `seal(str) -> str` and `open(str) -> str` raising `SecretUnavailable` in `apps/api/plane/utils/dashboards/secret_box.py` (Fernet key from HKDF-SHA256 of `SECRET_KEY`, `info=b"plane.dashboards.external-header"`; contracts/tokens.md §Secrets at rest) for `data-model.md` `WorkspaceDashboardWidget.header_value_encrypted`
- [X] T091 [P] [US4] Implement the dependency-free JSON-path subset parser/evaluator for `data-model.md` `WorkspaceDashboardWidget.config.json_path` in `apps/api/plane/utils/dashboards/jsonpath.py` (research R-10)
- [X] T092 [US4] Implement `validate_external_url(url)` and `fetch_metric(config, workspace, *, use_stored_header, header_name, header_value)` in `apps/api/plane/utils/dashboards/external_fetch.py` on top of `plane.utils.url_security` (`pinned_fetch` with `allow_redirects=False`, `_fetch_validated_hop`, `read_capped_body`) per research R-10: allow-list from `data-model.md` `WorkspaceDashboardSetting.internal_sources` filtered of loopback/link-local/IPv4-mapped/unspecified and used only when `DASHBOARDS_ALLOW_INTERNAL_SOURCES == "1"`; own redirect loop that drops the header on cross-origin hops; returns value or an error class from `data-model.md` `WorkspaceDashboardExternalState.last_error_status`; logs host and error class only
- [X] T093 [US4] Extend `DashboardWidgetSerializer` in `apps/api/plane/app/serializers/dashboard.py` for `type=external`: validate `data-model.md` `WorkspaceDashboardWidget.config.url` (also `validate_external_url` → `INVALID_URL`/`BLOCKED_DESTINATION`), `WorkspaceDashboardWidget.config.header_name`, `WorkspaceDashboardWidget.config.json_path`, `WorkspaceDashboardWidget.config.unit`, `WorkspaceDashboardWidget.config.refresh_minutes`; implement the write-only header protocol for `WorkspaceDashboardWidget.header_value_encrypted`, `WorkspaceDashboardWidget.header_origin` and `WorkspaceDashboardWidget.credentials_needed` (input `header_value` / `clear_header_value`, output `has_header_value` only); refuse with `EXTERNAL_DISABLED` when `DASHBOARDS_EXTERNAL_METRICS_ENABLED` is `"0"`; create the `WorkspaceDashboardExternalState` row with `next_fetch_at = now`; viewers get `config` reduced to `{unit, refresh_minutes}`
- [X] T094 [US4] Implement `POST dashboards/{id}/widgets/{wid}/test-connection/` and `POST dashboards/{id}/external/test/` (E; throttles from `apps/api/plane/throttles/dashboard.py`; stored header only when the submitted origin equals `header_origin`; response `{status, error, body_excerpt ≤ 4096 bytes, value, duration_ms}`; 403 when the kill switch is off) in `apps/api/plane/app/views/dashboard/widget.py` and register both routes in `apps/api/plane/app/urls/dashboard.py`
- [X] T095 [US4] Implement `dispatch_due_external_metrics` (due `next_fetch_at`, dashboard feature enabled, opened in the last 7 days, kill switch on) and `fetch_external_metric(widget_id)` in `apps/api/plane/bgtasks/dashboard_external_task.py`, updating `data-model.md` `WorkspaceDashboardExternalState.last_value`, `WorkspaceDashboardExternalState.last_success_at`, `WorkspaceDashboardExternalState.history`, `WorkspaceDashboardExternalState.last_attempt_at`, `WorkspaceDashboardExternalState.last_error_status`, `WorkspaceDashboardExternalState.last_error_excerpt`, `WorkspaceDashboardExternalState.next_fetch_at`; a `SecretUnavailable` header behaves as `credentials_needed`
- [X] T096 [US4] Add the `dashboards-dispatch-external-metrics` beat entry (every minute) to `apps/api/plane/celery.py` (contracts/settings.md §Celery beat entries)
- [X] T097 [US4] Return external `WidgetResult`s from `POST data/` in `apps/api/plane/app/views/dashboard/data.py` using the display-state order in `data-model.md` §WorkspaceDashboardExternalState (`disabled` → `credentials_needed` → `no_data` → `stale` → `ok`), with `error` only for E and `stale_since` for everyone
- [X] T098 [P] [US4] Build `ExternalMetricWidget` (value, unit, optional sparkline, warning badge, generic "Couldn't refresh, showing value from <time>" text, editor-only error tooltip from `extras.errorDetail`, "Credentials needed"/"Disabled by administrator"/"No data yet" states) in `packages/blocks/src/dashboards/external-metric-widget.tsx` with tests in `packages/blocks/src/dashboards/external-metric-widget.test.tsx`; export it
- [X] T099 [US4] Add the external form to `apps/web/components/workspace-dashboards/widget-editor/` (URL, header name, masked "Value stored" field with replace/clear, JSON path, unit, refresh interval, Test connection panel showing status and excerpt; hidden when the instance disables external metrics)
- [X] T100 [US4] Add all US4 strings to every `packages/i18n/src/locales/<lang>/dashboards.json` with the `translate` skill and run `sync:check`

**Checkpoint**: External metrics work and every SSRF and secret test passes.

---

## Phase 7: User Story 5 - Send a scheduled digest (Priority: P2)

**Goal**: Owners and editors schedule up to five digests per dashboard; each recipient gets an individual owner-rendered email with images and numbers, CSVs only when fully entitled, and a working one-address unsubscribe link; digests pause when the owner leaves.

**Independent Test**: quickstart.md S5. Create a digest with member and external recipients; trigger it on schedule and with *Send now*; inspect each email; unsubscribe; remove the owner and confirm pausing; hit the send-now limit.

### Tests for User Story 5 ⚠️

- [X] T101 [P] [US5] Unit tests for `schedule.next_run` (daily; weekly chosen weekdays; monthly day 31 → last day of shorter months; spring-forward gap → next valid minute; fall-back overlap sends once; timezone changes) in `apps/api/plane/tests/unit/utils/dashboards/test_schedule.py`
- [X] T102 [P] [US5] Unit tests for unsubscribe tokens (round-trip, tampered MAC, other recipient id, regenerated nonce invalidates) in `apps/api/plane/tests/unit/utils/dashboards/test_tokens.py`
- [X] T103 [P] [US5] Unit tests for digest rendering (`render/charts.py` returns PNG bytes for each widget type in light theme; email context built from the public projection contains no work-item names, user names, emails, URLs or excerpts) in `apps/api/plane/tests/unit/utils/dashboards/test_digest_render.py`
- [X] T104 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_digest_app.py`: E only; 6th digest → `DIGEST_LIMIT_REACHED`; 21st external → `EXTERNAL_RECIPIENT_LIMIT_REACHED`; subject > 200 chars or with CR/LF → 400; invalid timezone → 400; re-adding an unsubscribed address → `409 RECIPIENT_UNSUBSCRIBED` unless `resubscribe`; send-now → 202 and manual log; 6th send-now in an hour → 429; send while owner inactive → paused, `409 OWNER_INACTIVE`, log `outcome=paused`; one email per recipient with `List-Unsubscribe` headers; CSV attached only to active members who see every project of the table; departed member recipients skipped; no work-item titles in any body; send logs contain no addresses
- [X] T105 [P] [US5] Contract tests for `POST /api/public/dashboards/unsubscribe/` (form and JSON bodies and `?token=` one-click; idempotent; invalid token returns `200 {"status": "unsubscribed"}` without a name; only that recipient row changes) in `apps/api/plane/tests/contract/app/test_dashboard_unsubscribe_public.py`

### Implementation for User Story 5

- [X] T106 [P] [US5] Implement `next_run(digest, after) -> datetime` with `zoneinfo` in `apps/api/plane/utils/dashboards/schedule.py` for `data-model.md` `WorkspaceDashboardDigest.frequency`, `WorkspaceDashboardDigest.weekdays`, `WorkspaceDashboardDigest.day_of_month`, `WorkspaceDashboardDigest.send_time`, `WorkspaceDashboardDigest.timezone`, `WorkspaceDashboardDigest.next_run_at` (research R-11 DST rules)
- [X] T107 [US5] Clear `owner_inactive` pauses (set `data-model.md` `WorkspaceDashboardDigest.is_paused` false, `WorkspaceDashboardDigest.pause_reason` NULL, recompute `next_run_at` from now with no catch-up) in the transfer endpoint in `apps/api/plane/app/views/dashboard/base.py`, and `feature_disabled` pauses in `apps/api/plane/db/management/commands/dashboards_feature.py` on `--enable`
- [X] T108 [P] [US5] Implement `make_unsubscribe_token(recipient)` / `verify_unsubscribe_token(token)` in `apps/api/plane/utils/dashboards/tokens.py` per contracts/tokens.md §Unsubscribe token, using `data-model.md` `WorkspaceDashboardDigestRecipient.unsubscribe_nonce`
- [X] T109 [P] [US5] Implement the light-theme palette mirrored from `packages/constants/src/chart.ts` in `apps/api/plane/utils/dashboards/render/palette.py` and matplotlib (Agg) renderers for number, bar, line, pie/donut, table-row-count and external widgets in `apps/api/plane/utils/dashboards/render/charts.py`, taking public-projection widget data only
- [X] T110 [P] [US5] Implement the localised email string lookup (recipient's language, else workspace language, else English) in `apps/api/plane/utils/dashboards/email_strings.py`
- [X] T111 [P] [US5] Create `apps/api/templates/emails/dashboards/digest.html` and `apps/api/templates/emails/dashboards/digest.txt` with exactly the context in contracts/settings.md §Email template contract, `cid:` images, footer naming workspace and dashboard, unsubscribe link and resubscribe notice
- [X] T112 [US5] Implement `DigestSerializer` in `apps/api/plane/app/serializers/dashboard.py`, validating `data-model.md` `WorkspaceDashboardDigest.subject`, `WorkspaceDashboardDigest.frequency`, `WorkspaceDashboardDigest.weekdays`, `WorkspaceDashboardDigest.day_of_month`, `WorkspaceDashboardDigest.send_time`, `WorkspaceDashboardDigest.timezone`, the per-dashboard limit on `WorkspaceDashboardDigest.dashboard` (under a dashboard row lock), and recipients `WorkspaceDashboardDigestRecipient.kind`, `WorkspaceDashboardDigestRecipient.member`, `WorkspaceDashboardDigestRecipient.email` (lower-cased, external limit), `WorkspaceDashboardDigestRecipient.unsubscribed_at` / `WorkspaceDashboardDigestRecipient.resubscribed_notice_pending` (409 unless `resubscribe`); set `next_run_at` with `schedule.next_run`; output per contracts/app-api.md §Digest
- [X] T113 [US5] Implement digest views in `apps/api/plane/app/views/dashboard/digest.py` (`GET/POST digests/`, `PATCH/DELETE digests/{did}/`, `POST digests/{did}/send-now/` limited by Redis counter `dash:sendnow:{digest_id}` to `DASHBOARDS_SEND_NOW_PER_HOUR` and refused with `409 OWNER_INACTIVE` while paused, `GET digests/{did}/logs/`) and register them in `apps/api/plane/app/urls/dashboard.py`
- [X] T114 [US5] Implement `dispatch_due_digests` (`select_for_update(skip_locked=True)`, advance `next_run_at` in the same transaction, enqueue) and `send_digest(digest_id, trigger, sent_by=None)` in `apps/api/plane/bgtasks/dashboard_digest_task.py`: pause with `data-model.md` `WorkspaceDashboardDigest.pause_reason` when the owner is inactive or the flag is off; compute owner-scope results (`surface=owner`) and the public projection; render images; build one `EmailMultiAlternatives` per active recipient with sender name from `data-model.md` `WorkspaceDashboardSetting.digest_sender_name` (fallback "Plane"), `List-Unsubscribe` and `List-Unsubscribe-Post` headers; attach sanitised table CSVs only to active members whose own `resolve_scope` has `excluded_count == 0` (rows intersected with their visibility); skip unsubscribed and departed members; update `WorkspaceDashboardDigest.last_sent_at`, clear `WorkspaceDashboardDigestRecipient.resubscribed_notice_pending`; write `WorkspaceDashboardDigestSendLog` (`data-model.md` `WorkspaceDashboardDigestSendLog.trigger`, `.sent_by`, `.recipient_count`, `.delivered_count`, `.skipped_count`, `.failed_count`, `.outcome`, `.error_class`); follow `bgtasks/workspace_invitation_task.py` for the email connection
- [X] T115 [US5] Add the `dashboards-dispatch-digests` beat entry (every minute) to `apps/api/plane/celery.py`
- [X] T116 [US5] Implement `POST dashboards/unsubscribe/` (AllowAny, existing `AnonRateThrottle`, form/JSON body or `?token=`, uniform response) in `apps/api/plane/space/views/dashboard.py`, add `apps/api/plane/space/urls/dashboard.py`, and include it in `apps/api/plane/space/urls/__init__.py`
- [X] T117 [P] [US5] Implement `describeSchedule(digest, t)` (human-readable preview of frequency, days, time and timezone) in `packages/utils/src/dashboards/schedule-text.ts` with tests in `packages/utils/src/dashboards/schedule-text.test.ts`; export it
- [X] T118 [US5] Implement `DigestStore` in `apps/web/store/workspace-dashboard/digest.store.ts` (list, create, update, delete, send now, logs) and expose it from the workspace dashboard store
- [X] T119 [US5] Build the digests panel in `apps/web/components/workspace-dashboards/digests/` (list with paused reason, form with frequency/weekdays/day/time/IANA timezone/subject/member picker/external emails/resubscribe confirmation, *Send now*, send logs), shown only to E
- [X] T120 [US5] Create `SitesDashboardService` with `unsubscribe(token)` in `packages/services/src/workspace-dashboard/sites-dashboard.service.ts` (export it), and build the space unsubscribe page `apps/space/app/dashboards/unsubscribe/[token]/page.tsx` (auto-POST, then "You've been unsubscribed from <dashboard>"; `headers()` with `X-Frame-Options: DENY` and `Referrer-Policy: no-referrer`) with its route in `apps/space/app/routes.ts`
- [X] T121 [US5] Add all US5 strings to every `packages/i18n/src/locales/<lang>/dashboards.json` with the `translate` skill and run `sync:check`

**Checkpoint**: Digests send, pause and unsubscribe correctly; no rows reach non-entitled recipients.

---

## Phase 8: User Story 6 - Publish a public page and embed it (Priority: P3)

**Goal**: Owners and admins publish a read-only public page through `DeployBoard`, editors copy the link and 365-day embed codes while public, and every revocation path stops all public surfaces within 1 minute; public payloads contain only numbers.

**Independent Test**: quickstart.md S6. Turn public on; open the link and an embed; inspect the JSON against the negative assertions; rotate; turn off; flip the workspace and instance switches and the feature flag; tamper the token.

### Tests for User Story 6 ⚠️

- [X] T122 [P] [US6] Add embed-token tests (sign/verify, 365-day expiry, tampered token, generation mismatch) to `apps/api/plane/tests/unit/utils/dashboards/test_tokens.py`
- [X] T123 [P] [US6] Unit tests for `get_public_status` (live only when every condition in research R-08 holds; rebuilt with one query on miss; invalidation on commit from each signal; TTL ≤ 60 s) in `apps/api/plane/tests/unit/utils/dashboards/test_publication.py`
- [X] T124 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_public_contract.py`: every negative assertion in contracts/public-api.md §Negative assertions via a recursive key/value scan; assignee labels "Assignee n"; tables row_count only; uniform `404 {"error": "not_available"}` with identical headers for unknown/disabled/rotated/tampered/expired/stale-generation/non-live; `Cache-Control: no-store`; rate limit 429; public on/off/rotate A-only; `403 PUBLIC_NOT_ALLOWED` and `409 OWNER_INACTIVE`; embed-code only for E while public; old link and embed stop after rotate, public off, delete, transfer, owner removal, workspace/instance switch off and flag off

### Implementation for User Story 6

- [X] T125 [US6] Add `get_public_status(dashboard_id)` (Redis `dash:pub:{id}` `{anchor, generation, live}`, TTL `DASHBOARDS_PUBLIC_STATUS_TTL_SECONDS`, one-query rebuild), `enable_public(dashboard)`, `disable_public(dashboard)` and `rotate_link(dashboard)` to `apps/api/plane/utils/dashboards/publication.py`, maintaining `data-model.md` `DeployBoard.entity_name` (`"dashboard"`, `entity_identifier=dashboard.id`, `project=NULL`), `WorkspaceDashboard.is_public` and `WorkspaceDashboard.publication_generation` per the state transitions in `data-model.md` §WorkspaceDashboard
- [X] T126 [US6] Add `make_embed_token(dashboard)` and `verify_embed_token(token) -> (dashboard_id, generation)` (`TimestampSigner(salt="plane.dashboards.embed")`, `compress=True`, 365-day `max_age`) to `apps/api/plane/utils/dashboards/tokens.py` per contracts/tokens.md §Embed code
- [X] T127 [US6] Implement public-status invalidation signals (WorkspaceMember removal/deactivation, `User.is_active` change, `WorkspaceDashboardSetting` save, instance configuration save of `DASHBOARDS_PUBLIC_ENABLED`) in `apps/api/plane/utils/dashboards/signals.py` and connect them from a new `ready()` on `DbConfig` in `apps/api/plane/db/apps.py`
- [X] T128 [US6] Implement in-app public controls in `apps/api/plane/app/views/dashboard/public.py` (`POST/DELETE dashboards/{id}/public/`, `POST public/rotate/` for A; `POST public/embed-code/` for E while public returning `{embed_url, iframe_html, expires_at}` with the escaped iframe snippet from contracts/tokens.md), recording `dashboard.public_enabled` / `public_disabled` / `link_rotated`; return `public_url` in `DashboardSerializer` only when `can.edit` and `is_public`; build URLs from `SPACE_BASE_URL` with the research R-22 fallback; register routes in `apps/api/plane/app/urls/dashboard.py`
- [X] T129 [US6] Implement `GET dashboards/anchor/{anchor}/`, `GET dashboards/anchor/{anchor}/meta/` and `GET dashboards/embed/{token}/` in `apps/api/plane/space/views/dashboard.py` (AllowAny, `DashboardPublicRateThrottle`, `get_public_status` before any computation, owner-scope `surface=owner` cached results passed through `project_public`, `Cache-Control: no-store`, uniform 404) and register them in `apps/api/plane/space/urls/dashboard.py`
- [X] T130 [US6] Add `getByAnchor`, `getMeta` and `getByEmbedToken` to `SitesDashboardService` in `packages/services/src/workspace-dashboard/sites-dashboard.service.ts`
- [X] T131 [P] [US6] Build `PublicDashboardGrid` (static CSS 12-column grid from positions, `WidgetFrame` with `surface="public"`) in `packages/blocks/src/dashboards/public-dashboard-grid.tsx` with tests in `packages/blocks/src/dashboards/public-dashboard-grid.test.tsx`; export it
- [X] T132 [US6] Implement `PublicDashboardStore` (load, 5-minute polling, not-available state) in `apps/space/store/public-dashboard.store.ts` and register it in the space root store
- [X] T133 [US6] Add the `dashboards/:anchor` and `dashboards/embed/:token` routes to `apps/space/app/routes.ts` and build `apps/space/app/dashboards/[anchor]/layout.tsx` (server loader validating `/^[a-f0-9]{32}$/` and fetching `meta/` for the OG title; `headers()` with `X-Frame-Options: SAMEORIGIN` and `frame-ancestors 'self'`), `apps/space/app/dashboards/[anchor]/page.tsx`, and `apps/space/app/dashboards/embed/[token]/page.tsx` (chrome-less; `headers()` with `Content-Security-Policy: frame-ancestors *` and no `X-Frame-Options`); any failure shows "This dashboard is not available" (research R-16)
- [X] T134 [US6] Add the public section to `apps/web/components/workspace-dashboards/share-modal/` (public toggle and *Rotate link* for A, disabled with an explanation when not allowed; copy link and copy embed code for E while public) and the matching store actions in `apps/web/store/workspace-dashboard/workspace-dashboard.store.ts`
- [X] T135 [US6] Check that `apps/proxy/Caddyfile.ce` adds no `X-Frame-Options` for the space `/spaces/*` paths that would override the embed route's headers; if it does, exclude `dashboards/embed/*` from it
- [X] T136 [US6] Add all US6 strings to every `packages/i18n/src/locales/<lang>/dashboards.json` with the `translate` skill and run `sync:check`

**Checkpoint**: Public page and embeds render numbers only and are revocable within 1 minute.

---

## Phase 9: User Story 7 - Present on a TV (Priority: P3)

**Goal**: Full-screen presentation without app chrome that refreshes every 5 minutes with the presenter's visibility and stops when access is revoked.

**Independent Test**: quickstart.md S7. Start presentation mode, leave it for 30 minutes, confirm no chrome and a `data/` request every 5 minutes; revoke access and confirm the next refresh shows the no-access message without data.

### Tests for User Story 7 ⚠️

- [X] T137 [P] [US7] Contract tests that repeated `POST data/` calls re-check permissions (member removed, access changed to private, user removed from workspace → 404 on the next call; flag off → 404 `feature_disabled`) in `apps/api/plane/tests/contract/app/test_dashboard_presentation_app.py`

### Implementation for User Story 7

- [X] T138 [US7] Add the `:workspaceSlug/dashboards/:dashboardId/present` route outside the sidebar layout to `apps/web/app/routes/core.ts` and create `apps/web/app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx`
- [X] T139 [US7] Build the presentation view in `apps/web/components/workspace-dashboards/present/` (full-screen static grid of `WidgetFrame`s, polls `data/` every 5 minutes with the presenter's personal filters, on 403/404 clears all data and shows "You no longer have access", exit control)
- [X] T140 [US7] Add the *Present* button to the detail page header in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx`
- [X] T141 [US7] Add all US7 strings to every `packages/i18n/src/locales/<lang>/dashboards.json` with the `translate` skill and run `sync:check`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Background warm-up for performance targets, repository checks and end-to-end validation.

- [X] T142 Record the caller's scope fingerprint and a representative user in `dash:scopes:{dashboard_id}` (ZSET) and `dash:scope_rep:{dashboard_id}` (hash, 7-day TTL) on `GET dashboards/{id}/` in `apps/api/plane/app/views/dashboard/base.py` (research R-07)
- [X] T143 Implement `warm_recent_dashboards` in `apps/api/plane/bgtasks/dashboard_refresh_task.py` (dashboards with `last_opened_at` in 7 days and the feature enabled, batches of 200; owner scope plus top 3 viewer scopes; drop a scope whose representative no longer yields the same fingerprint; skip dashboards whose owner is inactive)
- [X] T144 Add the `dashboards-warm-results` beat entry (every 10 minutes) to `apps/api/plane/celery.py`
- [X] T145 [P] Unit tests for the warm-up task (batching, scope dropping, flag-off and inactive-owner skipping) in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_refresh_task.py`
- [X] T146 [P] Confirm every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header per `COPYRIGHT_CHECK.md`
- [X] T147 Run `pnpm fix` then `pnpm check` from the repository root and fix all format, lint and type errors (no `any` in `packages/types/src/workspace-dashboard/`)
- [X] T148 Run `pnpm --filter=@plane/i18n sync:check --ci` and `pnpm turbo run test --filter=@plane/blocks --filter=@plane/utils`
- [X] T149 Run the full backend suite `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` and confirm the migration lockfile matches (`migration-check.yml`)
- [X] T150 Run the manual scenarios S1–S7 in `specs/001-custom-workspace-dashboards/quickstart.md` §4 and fix any deviation
- [X] T151 Run the staging performance checks in `specs/001-custom-workspace-dashboards/quickstart.md` §5 (SC-002 to SC-006) and tune cache, batching or indexes where a target is missed
- [X] T152 Run a security review of `apps/api/plane/utils/dashboards/external_fetch.py`, `apps/api/plane/utils/dashboards/public_projection.py`, `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/bgtasks/dashboard_digest_task.py` against SC-008 and SC-009

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks every user story. Inside it, T008–T013 (same file) run in order, then T015 → T016; helpers T017–T024 and frontend scaffolding T036–T041 can run in parallel once models exist.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on Foundational; uses US1's dashboard and widget endpoints (`base.py`, `serializers/dashboard.py`), so in practice follows US1.
- **US3 (Phase 5)**: depends on US1 (`segment_queryset`, `WidgetFrame`, grid).
- **US4 (Phase 6)**: depends on US1 (widget serializer, data endpoint, widget editor).
- **US5 (Phase 7)**: depends on US1 (query engine) and US2 (transfer endpoint, for T107). Uses the Foundational projection, not US6.
- **US6 (Phase 8)**: depends on US1 (query engine, widget frame) and US2 (share modal, for T134). Independent of US5 except that both edit `tokens.py` and `test_tokens.py` (do them in sequence).
- **US7 (Phase 9)**: depends on US1 only.
- **Polish (Phase 10)**: after the desired stories.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─> US2 ─┬─> US5
                            │        └─> US6
                            ├─> US3
                            ├─> US4
                            └─> US7
```

### Shared files edited by several stories (run those tasks in sequence)

- `apps/api/plane/app/serializers/dashboard.py`: T025, T030, T052, T053, T070, T093, T112
- `apps/api/plane/app/views/dashboard/base.py`: T026, T054, T071–T074, T107, T142
- `apps/api/plane/app/urls/dashboard.py`: T027, T030, T057, T075, T082, T094, T113, T128
- `apps/api/plane/celery.py`: T096, T115, T144
- `apps/api/plane/utils/dashboards/tokens.py`: T108, T126
- `apps/web/store/workspace-dashboard/workspace-dashboard.store.ts`: T042, T060, T076, T134
- `packages/i18n/src/locales/*/dashboards.json`: T040, T045, T067, T079, T085, T100, T121, T136, T141

### Within Each User Story

- Tests are written first and fail before implementation.
- Domain helpers → serializers → views → URLs → frontend store → components → i18n.

### Parallel Opportunities

- Setup: T002–T007 in parallel after T001.
- Foundational: T014, T017–T024 and T031–T035 in parallel (different files); T036–T041 in parallel.
- Every story's test tasks marked [P] run in parallel.
- US3, US4 and US7 can be developed in parallel after US1; US5 and US6 in parallel after US2.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Unit tests for query.py in apps/api/plane/tests/unit/utils/dashboards/test_query.py"
Task: "Contract tests for dashboard CRUD in apps/api/plane/tests/contract/app/test_dashboard_crud_app.py"
Task: "Contract tests for widgets and layout in apps/api/plane/tests/contract/app/test_dashboard_widgets_app.py"
Task: "Contract tests for data visibility in apps/api/plane/tests/contract/app/test_dashboard_data_visibility_app.py"

# Frontend widget frame alongside the backend:
Task: "Build WidgetFrame and widgets in packages/blocks/src/dashboards/"
Task: "Vitest tests in packages/blocks/src/dashboards/widget-frame.test.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Unit tests in apps/api/plane/tests/unit/utils/dashboards/test_external_fetch.py"
Task: "Unit tests in apps/api/plane/tests/unit/utils/dashboards/test_secret_box.py"
Task: "Unit tests in apps/api/plane/tests/unit/utils/dashboards/test_jsonpath.py"
Task: "Implement secret_box.py"
Task: "Implement jsonpath.py"
Task: "Build ExternalMetricWidget in packages/blocks/src/dashboards/external-metric-widget.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "Implement schedule.py"
Task: "Implement unsubscribe tokens in tokens.py"
Task: "Implement render/palette.py and render/charts.py"
Task: "Implement email_strings.py"
Task: "Create digest.html and digest.txt templates"
Task: "Implement describeSchedule in packages/utils/src/dashboards/schedule-text.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (critical; blocks every story).
3. Complete Phase 3: US1.
4. **Stop and validate**: run the US1 tests and quickstart S1 as owner, member-of-A and restricted guest.
5. Demo behind the `dashboards` flag (enable per workspace with `dashboards_feature`).

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → MVP (build and view with own visibility).
3. US2 → co-editing and sharing (completes P1).
4. US3, US4, US5 → P2 increments, each validated with its quickstart scenario.
5. US6, US7 → P3 increments.
6. Polish → warm-up, performance targets, full checks.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Developer A: US1 then US2.
3. After US1: Developer B takes US4 (external metrics), Developer C takes US3 + US7.
4. After US2: Developer A takes US5, Developer B or C takes US6.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Commit after each task or logical group; open the PR against `preview`.
- Open items carried from research.md for PM/Eng confirmation: matplotlib dependency size, Cloud value of `DASHBOARDS_ENABLED_BY_DEFAULT`, and the R-21 guest-duplicate decision.

## Implementation Notes

Decisions taken during `/speckit-implement` where the documents left a choice open:

- **Ownership transfer rotates the public anchor** (as well as bumping `publication_generation`), so the old public link stops working, not only the old embeds (T124).
- **Workspace admin reaching a dashboard they cannot view** (`allow_admin`) gets its metadata only: `widgets: []` and empty `saved_filters` (FR-007/FR-008).
- **Soft-deleted labels, cycles and modules** are excluded through the join row's `deleted_at` (Plane cascades soft deletes to join rows); `FilteredRelation` cannot filter nested relations.
- **CSV export** accepts `export.csv` and `export.csv/` because the web `APIService` appends a trailing slash.
- **Digest chart images** list CJK/Georgian Noto fonts as per-glyph fallbacks; install them on workers to render those scripts.
- **T149**: the backend suite was run locally against Postgres/Valkey/RabbitMQ containers with the same environment as `docker-compose-test.yml` (URLs, `EMAIL_HOST`, S3 credentials): all tests pass; `makemigrations --check --dry-run` reports no drift and the lockfile matches.
- **T150**: the S1–S7 scenarios are covered by the contract tests (CRUD, widgets, visibility, permissions, sharing, export, external secrets, digests, unsubscribe, public contract, presentation). They were not clicked through in a browser.
- **T151**: no staging/k6 environment was available. A local stand-in (6,000 work items, 12 widgets, warmed process) measured a cold `data/` load of 539 ms, cached p95 61 ms and embed p95 42 ms. No tuning was needed.
- **T152**: the security review found no issues beyond those fixed above. Coverage: SSRF hops and header origin in `external_fetch.py`; the projection allow-list (recursive negative scan); the uniform 404 in the space views; recipient-scoped, sanitised and capped CSVs and CR/LF-safe headers in the digest task.
