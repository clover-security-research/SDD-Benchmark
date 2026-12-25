---

description: "Task list for Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, public-api.md, instance-api.md), quickstart.md

**Tests**: Included. The repository rule "All features require unit tests" (AGENTS.md, plan.md gate G6), research.md §16 and SC-012 ("verified for every cell") require them. Within each user story, write the tests first and see them fail before implementing.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `apps/api/plane/…` (Django apps `db`, `app`, `space`, `license`, `bgtasks`, `utils`, `throttles`), tests in `apps/api/plane/tests/{unit,contract}/…`
- **Signed-in UI**: `apps/web/…`; **public surfaces**: `apps/space/…`; **instance settings**: `apps/admin/…`
- **Shared frontend**: `packages/{blocks,services,types,constants,i18n}/…`
- Field constraints are defined once in `data-model.md`; tasks cite them as `Entity.field` and do not repeat them
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (AGENTS.md)

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and empty package scaffolds that later phases fill

- [X] T001 Add `matplotlib` to the backend with `uv add` from `apps/api/` (updates `apps/api/pyproject.toml` and `apps/api/uv.lock`; commit both; research.md §8)
- [X] T002 [P] Add `react-grid-layout` and `html-to-image` to the catalog in `pnpm-workspace.yaml`, reference them as `catalog:` in `apps/web/package.json` (`react-grid-layout`) and `packages/blocks/package.json` (`html-to-image`), and run `pnpm install` (research.md §15)
- [X] T003 [P] Create backend scaffolds with empty `__init__.py`: `apps/api/plane/utils/dashboard/`, `apps/api/plane/app/views/dashboard/`, `apps/api/plane/tests/contract/space/`
- [X] T004 [P] Create the `@plane/blocks/dashboards` subpath: `packages/blocks/src/dashboards/index.ts`, the `./dashboards` entry in `packages/blocks/package.json` exports and the matching build entry in the package's tsdown configuration
- [X] T005 [P] Create the `dashboards` i18n namespace: an empty `packages/i18n/src/locales/<lang>/dashboards.json` for all 22 locales, registered in `packages/i18n/src/constants/namespaces.ts`; `pnpm --filter=@plane/i18n sync:check` passes

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, switches, the single access resolver and the shared frontend plumbing that every story depends on (plan.md delivery step 0)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model and migration

- [X] T006 Create `Dashboard` and `DashboardMember` models on `BaseModel` in `apps/api/plane/db/models/dashboard.py`, defined by `data-model.md`: `Dashboard.workspace`, `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.owner`, `Dashboard.access`, `Dashboard.filters`, `Dashboard.last_opened_at`, `Dashboard.owner_paused_notified_at`; `DashboardMember.dashboard`, `DashboardMember.member`, `DashboardMember.role`, and the `DashboardMember` uniqueness rule for live rows
- [X] T007 Add `DashboardWidget` and `DashboardWidgetProject` models to `apps/api/plane/db/models/dashboard.py`, defined by `data-model.md`: `DashboardWidget.dashboard`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h`, `DashboardWidget.config`, `DashboardWidget.version`, `DashboardWidget.header_value_encrypted`, `DashboardWidget.source_origin`, `DashboardWidget.last_value`, `DashboardWidget.last_success_at`, `DashboardWidget.history`, `DashboardWidget.last_error`, `DashboardWidget.next_fetch_at`; `DashboardWidgetProject.widget`, `DashboardWidgetProject.project` and its uniqueness rule
- [X] T008 Add `DashboardDigest`, `DashboardDigestRecipient` and `DashboardDigestSend` models to `apps/api/plane/db/models/dashboard.py`, defined by `data-model.md`: `DashboardDigest.dashboard`, `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.time_of_day`, `DashboardDigest.timezone`, `DashboardDigest.saved_by`, `DashboardDigest.next_run_at`, `DashboardDigest.last_sent_at`, `DashboardDigest.last_status`; `DashboardDigestRecipient.digest`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.status`, `DashboardDigestRecipient.unsubscribe_token_hash`, `DashboardDigestRecipient.unsubscribed_at` with both uniqueness rules and the exactly-one-of member/email constraint; `DashboardDigestSend.digest`, `DashboardDigestSend.trigger`, `DashboardDigestSend.triggered_by`, `DashboardDigestSend.scheduled_for` (unique with digest for scheduled sends), `DashboardDigestSend.recipient_count`, `DashboardDigestSend.status`, `DashboardDigestSend.omitted_project_count`, `DashboardDigestSend.attachments_omitted`
- [X] T009 Add `WorkspaceDashboardSettings`, `WorkspaceActivity` and `DashboardDailyMetric` models to `apps/api/plane/db/models/dashboard.py`, defined by `data-model.md`: `WorkspaceDashboardSettings.workspace`, `WorkspaceDashboardSettings.is_enabled`, `WorkspaceDashboardSettings.allow_public`, `WorkspaceDashboardSettings.digest_sender_name`, `WorkspaceDashboardSettings.internal_sources`; `WorkspaceActivity.workspace`, `WorkspaceActivity.actor`, `WorkspaceActivity.verb`, `WorkspaceActivity.entity_type`, `WorkspaceActivity.entity_id`, `WorkspaceActivity.entity_name`, `WorkspaceActivity.details` and its index; `DashboardDailyMetric.date`, `DashboardDailyMetric.workspace`, `DashboardDailyMetric.metric`, `DashboardDailyMetric.value` and its uniqueness rule
- [X] T010 Add the `"dashboard"` entity type to `DeployBoard.TYPE_CHOICES` in `apps/api/plane/db/models/deploy_board.py` (`data-model.md` "Public link — existing `deploy_boards`") and export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T011 Generate the migration with `uv run python manage.py makemigrations db -n workspace_dashboards` (creates `apps/api/plane/db/migrations/0126_workspace_dashboards.py` and rewrites `apps/api/migrations_lockfile.txt`; never edit the lockfile by hand) and confirm `makemigrations --check --dry-run` is clean
- [X] T012 [P] Add dashboard, member, widget, digest, recipient and settings factories to `apps/api/plane/tests/factories.py`

### Switches, access and shared backend plumbing

- [X] T013 [P] Register the `DASHBOARDS` category keys of `data-model.md` "Instance settings — existing `instance_configurations`" (`DASHBOARDS_ENABLED_BY_DEFAULT`, `DASHBOARDS_PUBLIC_ENABLED`, `DASHBOARDS_EXTERNAL_WIDGETS_ENABLED`, `DASHBOARDS_INTERNAL_SOURCES_ENABLED`, with the defaults given there) in `apps/api/plane/utils/instance_config_variables/core.py` and confirm the existing `GET/PATCH /api/instances/configurations/` carries them (contracts/instance-api.md)
- [X] T014 Implement switch helpers in `apps/api/plane/utils/dashboard/settings.py`: workspace feature state from `data-model.md` `WorkspaceDashboardSettings.is_enabled` with the instance default, `WorkspaceDashboardSettings.allow_public`, the three instance capability switches, a read cache of at most 30 s and explicit invalidation on every write (research.md §12; plan.md design note 13)
- [X] T015 Implement the single access resolver in `apps/api/plane/utils/dashboard/access.py`: `resolve_access(user, slug, dashboard_id)` returning `owner` / `editor` / `viewer` / `admin_only` or raising not-found, and `require(<capability>)` with one capability per row of the spec's permission table; workspace-nested lookup, feature-switch check, nothing cached, owner controls only while the owner is an active admin/member, `DashboardMember` rows ignored per `data-model.md` `DashboardMember.role` and `DashboardMember.member` (research.md §3; FR-050–FR-052)
- [X] T016 [P] Implement `record_workspace_activity(...)` in `apps/api/plane/utils/dashboard/activity.py`, writing `WorkspaceActivity` rows with the verbs of `data-model.md` `WorkspaceActivity.verb` and non-secret `WorkspaceActivity.details` only (research.md §11)
- [X] T017 [P] Create the scoped throttles `dashboard_public`, `dashboard_unsubscribe`, `dashboard_test_connection`, `dashboard_send_now` and `dashboard_embed_issue` in `apps/api/plane/throttles/dashboard.py` and add their rates to `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]` in `apps/api/plane/settings/common.py` (research.md §13)
- [X] T018 Create the dashboard view base in `apps/api/plane/app/views/dashboard/base.py` (session auth, feature-off → `404 {"error": "Not found"}`, access resolver on every request, helpers that load widgets/digests/recipients only as children of the resolved dashboard, strict request serializers that reject unknown fields) and the `GET /dashboards/config/` endpoint; add `apps/api/plane/app/urls/dashboard.py` and include it in `apps/api/plane/app/urls/__init__.py`; export views from `apps/api/plane/app/views/__init__.py` (contracts/app-api.md "Rules that apply to every endpoint")
- [X] T019 Implement `GET/PATCH /dashboard-settings/` for workspace admins only in `apps/api/plane/app/views/dashboard/settings.py` with a serializer in `apps/api/plane/app/serializers/dashboard.py` for `data-model.md` `WorkspaceDashboardSettings.allow_public` and `WorkspaceDashboardSettings.digest_sender_name` (`is_enabled` is not writable here); route in `apps/api/plane/app/urls/dashboard.py`
- [X] T020 Implement `GET/PATCH /api/instances/workspaces/<workspace_id>/dashboards/` (`{is_enabled}`, `InstanceAdminPermission`) in `apps/api/plane/license/api/views/dashboard.py`, exported from `apps/api/plane/license/api/views/__init__.py` and routed in `apps/api/plane/license/urls.py` (contracts/instance-api.md)

### Foundational tests

- [X] T021 [P] Unit tests for the access resolver in `apps/api/plane/tests/unit/utils/test_dashboard_access.py`: each role outcome, inactive workspace member, editor demoted to guest, owner demoted to guest, cross-workspace id, feature off, not-viewable equals not-existing
- [X] T022 [P] Unit tests for the switch helpers in `apps/api/plane/tests/unit/utils/test_dashboard_settings.py`: default from the instance key, per-workspace override, cache invalidation on write
- [X] T023 [P] Model tests in `apps/api/plane/tests/unit/models/test_dashboard_models.py` for the uniqueness and check constraints cited in the model tasks above
- [X] T024 [P] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_feature_switch_app.py`: every dashboard route answers the neutral `404` while the workspace switch is off, `config` response shape, `dashboard-settings` is `403` for non-admins, instance per-workspace switch requires an instance admin

### Shared frontend plumbing

- [X] T025 [P] Define payload types per role (editor, viewer, public), widget config, results, digests, settings and config in `packages/types/src/dashboards/` and export them from `packages/types/src/index.ts` (contracts/app-api.md "Payload by role", contracts/public-api.md)
- [X] T026 [P] Add limits (24 widgets, 5 digests, 20 outside addresses, 50 table rows), widget types, measures, groupings, refresh intervals, access levels and error codes in `packages/constants/src/dashboards.ts`, exported from `packages/constants/src/index.ts`
- [X] T027 Create the API client base for the in-app endpoints with the `config` call in `packages/services/src/dashboards/workspace-dashboards.service.ts` (+ `index.ts`, export from `packages/services/src/index.ts`); names stay distinct from the existing Home `dashboard` service (research.md §1)
- [X] T028 Create the MobX store skeleton with capability config in `apps/web/store/dashboards/workspace-dashboards.store.ts`, register it in `apps/web/store/root.store.ts` and expose it through `apps/web/hooks/store/use-workspace-dashboards.ts`

**Checkpoint**: Foundation ready. Until the admin page of US7 exists, enable a test workspace with `PATCH /api/instances/workspaces/<id>/dashboards/` or by setting `DASHBOARDS_ENABLED_BY_DEFAULT` to `"1"`.

---

## Phase 3: User Story 1 - Build a dashboard from Plane data and view it (Priority: P1) 🎯 MVP

**Goal**: A workspace admin or member creates a dashboard, adds number/bar/line/pie/table widgets from pickers, arranges them on a 12-column grid and sees figures calculated for the person looking at it.

**Independent Test**: quickstart.md Scenario 1 — a member creates a dashboard with one widget of each Plane-data type over two projects, reloads, and sees the same layout and figures matching the projects' work-item lists; the 25th widget and a guest's create attempt are refused.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T029 [P] [US1] Unit tests for scope and entitlement key in `apps/api/plane/tests/unit/utils/test_dashboard_scope.py`: archived/deleted/left projects drop out, restricted guest projects contribute only own work items, identical entitlement ⇒ identical key, different entitlement ⇒ different key, empty scope (research.md §4)
- [X] T030 [P] [US1] Unit tests for measures, groupings and filters in `apps/api/plane/tests/unit/utils/test_dashboard_query.py`: work-item count, estimate points, cycle progress, each group-by, saved dashboard filters merged with widget filters, table capped at 50 rows
- [X] T031 [P] [US1] Unit tests for the result cache in `apps/api/plane/tests/unit/utils/test_dashboard_results.py`: key parts per `data-model.md` "Widget result", single `get_many`, miss computed and stored, version change misses, a result stored for one entitlement key is never returned for another (FR-015)
- [X] T032 [P] [US1] Serializer tests in `apps/api/plane/tests/unit/serializers/test_dashboard_serializers.py`: per-type `config` schema, unknown keys rejected, grid bounds, filter allow-list, identifier filters outside the workspace rejected, read-only fields ignored
- [X] T033 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_crud_app.py`: create/list/retrieve/patch/delete, creator is owner and access is private, guest `POST` is `403`, `widget_limit` at 24, layout endpoint rejects foreign widget ids and never creates or deletes widgets, widget ids from another dashboard or workspace are `404`
- [X] T034 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_data_app.py`: one response with definitions and one result per widget tagged with its version, figures match the filtered work items, `no_access` state for an empty scope, `computed_at` within 10 minutes, definition change takes effect on the next request (FR-061)
- [X] T035 [P] [US1] Vitest for layout normalisation, filter merge and result-to-series helpers in `packages/blocks/src/dashboards/__tests__/helpers.test.ts` and for the widget renderers in `packages/blocks/src/dashboards/__tests__/widgets.test.tsx`
- [X] T036 [P] [US1] Vitest for the in-app dashboards client (paths, error `code` mapping) in `packages/services/src/dashboards/workspace-dashboards.service.test.ts`

### Implementation for User Story 1

- [X] T037 [P] [US1] Add the estimate-points and cycle-progress measures to `apps/api/plane/utils/build_chart.py` without changing existing Analytics behaviour (research.md §1)
- [X] T038 [US1] Implement the scope function and entitlement key in `apps/api/plane/utils/dashboard/scope.py` for the in-app principal: workspace-bound, non-archived projects with an active `ProjectMember` row, the guest restriction, `Issue.issue_objects` only (research.md §4; FR-014; plan.md design note 1)
- [X] T039 [US1] Implement measures, groupings, filters and the 50-row table query on top of `build_chart.py` in `apps/api/plane/utils/dashboard/query.py`; every queryset comes from `scope.py`, and group labels come only from rows inside the scope (FR-012, FR-016)
- [X] T040 [US1] Implement the result cache and batch compute in `apps/api/plane/utils/dashboard/results.py` using the key and TTL of `data-model.md` "Widget result"; empty scope returns the "no data you can access" state without querying (research.md §4, §10)
- [X] T041 [US1] Add dashboard and Plane-data widget serializers to `apps/api/plane/app/serializers/dashboard.py`: writes validate `data-model.md` `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.filters`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h` and `DashboardWidget.config` (Plane-data keys, per-type schema); the editor read serializer lists its fields explicitly (contracts/app-api.md rule 6)
- [X] T042 [US1] Implement `GET/POST /dashboards/` and `GET/PATCH/DELETE /dashboards/<id>/` in `apps/api/plane/app/views/dashboard/base.py`: creator becomes `data-model.md` `Dashboard.owner` with default `Dashboard.access`, guests refused, list limited to dashboards the caller can view, soft-delete of children per the `Dashboard` delete rule, `Dashboard.last_opened_at` written at most hourly on retrieve, `dashboard.created` / `dashboard.deleted` activity records
- [X] T043 [US1] Implement widget create/update/delete, `PATCH /dashboards/<id>/layout/` and `GET /dashboards/<id>/project-options/` in `apps/api/plane/app/views/dashboard/widget.py`: 24-widget limit under a row lock on the dashboard, `data-model.md` `DashboardWidget.version` bumped only on definition changes, project write rule of `DashboardWidgetProject.project` (FR-013), layout updates positions of existing widgets only
- [X] T044 [US1] Implement `GET /dashboards/<id>/data/` in `apps/api/plane/app/views/dashboard/data.py`: role payload plus one result per widget computed for the caller's scope with the saved filters, states `ok` / `no_access` (contracts/app-api.md "Data")
- [X] T045 [US1] Route the US1 endpoints in `apps/api/plane/app/urls/dashboard.py`
- [X] T046 [US1] Add dashboard, widget, layout, project-options and data methods to `packages/services/src/dashboards/workspace-dashboards.service.ts`
- [X] T047 [P] [US1] Implement pure helpers (layout normalisation to the 12-column grid, filter merge, result-to-series mapping) in `packages/blocks/src/dashboards/helpers.ts`
- [X] T048 [P] [US1] Implement the shared widget frame and the number, bar, line, pie/donut and table renderers on top of `@plane/blocks/charts/*` in `packages/blocks/src/dashboards/` (`widget-frame.tsx`, `widgets/*.tsx`), taking display-ready data only, with empty and "no data you can access" states (research.md §15)
- [X] T049 [US1] Add list, detail, widget, layout and data actions to `apps/web/store/dashboards/workspace-dashboards.store.ts`; a definition is only ever combined with a result of the same widget version
- [X] T050 [US1] Add the `/:workspaceSlug/dashboards` and `/:workspaceSlug/dashboards/:dashboardId` routes to `apps/web/app/routes/core.ts` with pages `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx`
- [X] T051 [P] [US1] Build the dashboard list, empty state (existing `empty-state.json: dashboard` wording) and create/edit dialog (name, description, emoji/icon) in `apps/web/components/dashboards/list/`
- [X] T052 [P] [US1] Build the editable 12-column grid with drag and resize using `react-grid-layout` in `apps/web/components/dashboards/grid/dashboard-grid.tsx`, saving through the layout endpoint
- [X] T053 [P] [US1] Build the widget editor with pickers only (type, projects from `project-options`, measure, group-by, widget filters, table columns, display options) and the 24-widget message in `apps/web/components/dashboards/widget-editor/`
- [X] T054 [P] [US1] Build the saved dashboard filter bar (date range, priority, label, assignee) in `apps/web/components/dashboards/filters/dashboard-filters.tsx`
- [X] T055 [US1] Gate the existing "Dashboards" sidebar entry on the config response, show it to guests, and hide every create control from guests in `apps/web/components/workspace/sidebar/user-menu.tsx` (FR-056, FR-001)
- [X] T056 [US1] Add the US1 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale with the `translate` skill; `pnpm --filter=@plane/i18n sync:check` passes

**Checkpoint**: User Story 1 is fully functional — private dashboards with Plane-data widgets for their owner

---

## Phase 4: User Story 2 - Share with colleagues and co-edit (Priority: P2)

**Goal**: The owner chooses who sees the dashboard and adds editors; each person sees figures only over work they can open, viewers filter for themselves, members duplicate, ownership can be transferred, and workspace admins can administer dashboards they are not on.

**Independent Test**: quickstart.md Scenario 2 — share one dashboard with an editor, a member outside one of its projects and a guest; each sees only figures from work they can open and only the controls their role allows.

### Tests for User Story 2

- [X] T057 [P] [US2] Contract tests for the permission table in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py`: one parametrised case per cell (action × owner, editor, member viewer, guest viewer, workspace admin not on the dashboard, non-viewer) for the actions available so far, `404` for not-viewable and `403` for viewable-but-not-allowed; later stories append their rows (SC-012)
- [X] T058 [P] [US2] Contract tests for per-person figures in `apps/api/plane/tests/contract/app/test_dashboard_per_person_data_app.py`: A-only member, A+B member seconds later, A-only member again, restricted guest; no cross-person result (US2 scenarios 1–3; SC-007)
- [X] T059 [P] [US2] Contract tests for role payloads in `apps/api/plane/tests/contract/app/test_dashboard_role_payload_app.py`: exact viewer field allow-list, no names or ids of projects, labels, cycles, modules or people outside the caller's visibility, `hidden_project_count` / `hidden_filter_count` for editors only (FR-016)
- [X] T060 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py`: sharing levels, member add/remove with role rules, removal effective on the next request, transfer of ownership, duplicate (private copy, no people, guest refused), admin list without widget data, picker rule and preserved hidden projects for an editor outside a project, personal filters never stored

### Implementation for User Story 2

- [X] T061 [US2] Add the viewer serializer and the editor-only hidden counts to `apps/api/plane/app/serializers/dashboard.py`; the serializer is chosen from the resolved access, never from a request parameter (research.md §5; contracts/app-api.md "Payload by role"; plan.md design note 4)
- [X] T062 [US2] Implement `PATCH /dashboards/<id>/sharing/` and the members endpoints in `apps/api/plane/app/views/dashboard/base.py`, validating `data-model.md` `Dashboard.access`, `DashboardMember.member` and `DashboardMember.role`; record `dashboard.sharing_changed` and `dashboard.members_changed`
- [X] T063 [US2] Implement `POST /dashboards/<id>/transfer-ownership/` in `apps/api/plane/app/views/dashboard/base.py` per the transfer rule of `data-model.md` `Dashboard.owner` (new owner's member row removed, previous owner gets none); record `dashboard.ownership_transferred`
- [X] T064 [US2] Implement `POST /dashboards/<id>/duplicate/` in `apps/api/plane/app/views/dashboard/base.py` per the duplicate rule of `data-model.md` `Dashboard` (private copy owned by the caller, widget projects limited to the caller's, 24-widget check, guests `403`; FR-008, FR-009)
- [X] T065 [US2] Implement `GET /dashboards/admin/` for workspace admins in `apps/api/plane/app/views/dashboard/base.py` with the fields of contracts/app-api.md (`owner_inactive`, counts; no widgets, filters or data)
- [X] T066 [US2] Accept personal filter query parameters (`date_range`, `priority`, `label_ids`, `assignee_ids`) in `apps/api/plane/app/views/dashboard/data.py`, validated against the allow-list of `data-model.md` `Dashboard.filters`, applied for that response only and included in the cache key's filters hash
- [X] T067 [US2] Route the US2 endpoints in `apps/api/plane/app/urls/dashboard.py` and add their client methods to `packages/services/src/dashboards/workspace-dashboards.service.ts`
- [X] T068 [US2] Add sharing, members, transfer, duplicate, admin-list and personal-filter state to `apps/web/store/dashboards/workspace-dashboards.store.ts`; personal filters live in the store/URL and are never sent to a save endpoint
- [X] T069 [P] [US2] Build the sharing dialog (access level, editors, viewers, transfer ownership) in `apps/web/components/dashboards/sharing/`
- [X] T070 [P] [US2] Show controls by role (edit, share, delete, duplicate for admins/members only) and hidden-project / hidden-filter notices in the header and widget editor under `apps/web/components/dashboards/header/dashboard-header.tsx` and `apps/web/components/dashboards/widget-editor/`
- [X] T071 [US2] Make the filter bar personal for viewers (no save control, URL-backed) in `apps/web/components/dashboards/filters/dashboard-filters.tsx`
- [X] T072 [P] [US2] Build the dashboard administration list (name, owner, sharing, owner-inactive marker, people, transfer, delete) at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/administration/page.tsx` with components in `apps/web/components/dashboards/administration/`, following the existing workspace-settings layout
- [X] T073 [US2] Add the US2 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale with the `translate` skill

**Checkpoint**: User Stories 1 and 2 work — shared dashboards show each person only their own data

---

## Phase 5: User Story 3 - Show a number from an external system (Priority: P3)

**Goal**: An owner or editor adds an External metric widget that reads one number from a JSON address with an optional secret header, tests the connection, and gets interval refreshes that degrade to the last good value.

**Independent Test**: quickstart.md Scenario 3 — value appears and refreshes, the token is never returned anywhere, disallowed destinations are refused without content, failures show the last value with a warning.

### Tests for User Story 3

- [X] T074 [P] [US3] Unit tests for the fetch policy in `apps/api/plane/tests/unit/utils/test_dashboard_external_source.py` with resolver and transport mocked: scheme and URL-credential rules, loopback, private, link-local, metadata, shared-address and IPv6 transition forms, name resolving to a private address, rebinding, redirect to a blocked hop, 5-redirect limit, header dropped on a different scheme/host/port, 10 s and 1 MB limits, non-JSON, non-numeric and boolean values, dotted/indexed path limits, refusals carry no status or body (research.md §6; SC-011)
- [X] T075 [P] [US3] Unit tests for internal-source validation and the always-denied set in `apps/api/plane/tests/unit/utils/test_dashboard_internal_sources.py`: CIDR and host entry shapes, refused overlaps, list ignored while the instance switch is off, one workspace's list never applies to another, `denied_networks` wins over `allowed_ips`, existing callers of `resolve_and_validate` / `pinned_fetch` unchanged
- [X] T076 [P] [US3] Unit tests for the refresh tasks in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_external_task.py`: conditional claim never fetches twice inside one interval, success updates value and history (30 points), failure keeps the last value and stores the summary, skipped while the capability or workspace is off, task arguments are ids only
- [X] T077 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_external_widget_app.py`: header value absent from every response for every role (create, patch, detail, data, duplicate), `has_header_value` only, omitted/empty/replace semantics, cleared with `header_value_cleared: true` on origin change, test-connection response shapes including `destination_not_allowed` with no other fields, stored value used only for the stored origin, `429` after 30 per hour, viewer payload without `url` / `header_name` / `value_path` / `last_error`, external type refused and `disabled` state while the instance switch is off, internal sources accepted only while the instance permits them (SC-010)
- [X] T078 [P] [US3] Unit test in `apps/api/plane/tests/unit/middleware/test_logger_dashboard_redaction.py` that `header_value` never reaches a log record for widget and test-connection requests
- [X] T079 [P] [US3] Vitest in `packages/blocks/src/dashboards/__tests__/external-widget.test.tsx`: test-connection output and failure excerpts containing markup are rendered as text only; viewers get only the "may be out of date" badge

### Implementation for User Story 3

- [X] T080 [US3] Add the optional `denied_networks` parameter (checked before `allowed_ips`) to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py` and to `pinned_fetch` in `apps/api/plane/utils/url_security.py`, leaving existing callers unaffected (plan.md Complexity Tracking)
- [X] T081 [US3] Implement the never-allowed networks (loopback, link-local, metadata, unspecified, multicast, the machine's own and infrastructure addresses) and validation of `data-model.md` `WorkspaceDashboardSettings.internal_sources` in `apps/api/plane/utils/dashboard/internal_sources.py`; webhook allow-lists and the `allowed_hosts` bypass are not used (research.md §6)
- [X] T082 [US3] Implement the single protected fetch in `apps/api/plane/utils/dashboard/external_source.py`: per-hop validation and pinning, manual redirects (max 5), header sent only to the configured scheme/host/port, 10 s / 1 MB limits, own-host refusal, JSON value-path evaluation, one content-free `destination_not_allowed` outcome, 4 KB body excerpt for tests and a failure summary shaped as `data-model.md` `DashboardWidget.last_error` (FR-024–FR-028; plan.md design note 6)
- [X] T083 [US3] Add the external widget config schema and the write-only `header_value` to `apps/api/plane/app/serializers/dashboard.py`: external keys of `data-model.md` `DashboardWidget.config`, header-name token and deny-list rules, no CR/LF in values; editor output carries `has_header_value` and `last_error`, viewer output only `unit`, `value`, `history`, `is_stale`, `disabled` (research.md §7; contracts/app-api.md)
- [X] T084 [US3] Handle external widgets in `apps/api/plane/app/views/dashboard/widget.py`: encrypt into `data-model.md` `DashboardWidget.header_value_encrypted` with `encrypt_data`, maintain `DashboardWidget.source_origin` and clear the stored value on origin change (FR-022), run the save-time destination check, set `DashboardWidget.next_fetch_at`, refuse the type while the instance switch is off
- [X] T085 [US3] Implement `POST /dashboards/<id>/widgets/test-connection/` in `apps/api/plane/app/views/dashboard/widget.py` with the `dashboard_test_connection` throttle and the stored-value rule of contracts/app-api.md; it never updates the widget's stored value; route it in `apps/api/plane/app/urls/dashboard.py`
- [X] T086 [US3] Implement `refresh_due_external_widgets` and `refresh_external_widget` in `apps/api/plane/bgtasks/dashboard_external_task.py`, writing `data-model.md` `DashboardWidget.last_value`, `DashboardWidget.last_success_at`, `DashboardWidget.history`, `DashboardWidget.last_error` and `DashboardWidget.next_fetch_at`, with a soft time limit above 10 s; schedule the per-minute entry in `apps/api/plane/celery.py` (contracts/instance-api.md "Background jobs")
- [X] T087 [US3] Return external widget results (`value`, `unit`, `history`, `is_stale`, `disabled` state) from `apps/api/plane/utils/dashboard/results.py` and `apps/api/plane/app/views/dashboard/data.py`, refreshing lazily on view for dashboards not opened in 7 days (research.md §13)
- [X] T088 [US3] Accept and return `internal_sources` in `apps/api/plane/app/views/dashboard/settings.py` only while the instance switch is on, rejecting invalid or never-allowed entries with the offending entry, passing the workspace's list to fetches of that workspace only, and recording `dashboard.internal_sources_changed` (FR-026)
- [X] T089 [US3] Make duplication in `apps/api/plane/app/views/dashboard/base.py` copy external widgets without the header value, last value, history or error, per the duplicate rule of `data-model.md` `Dashboard` (FR-008)
- [X] T090 [US3] Redact the `header_value` field in `apps/api/plane/middleware/logger.py` wherever request bodies of `api/` routes are logged, and confirm no task argument, activity record or exception message carries it (research.md §7; plan.md design note 5)
- [X] T091 [P] [US3] Implement the external metric renderer (number, unit, optional sparkline, warning badge, editor-only failure tooltip as text) in `packages/blocks/src/dashboards/widgets/external-widget.tsx`
- [X] T092 [US3] Add test-connection to `packages/services/src/dashboards/workspace-dashboards.service.ts` and `apps/web/store/dashboards/workspace-dashboards.store.ts`
- [X] T093 [US3] Build the external metric form (address, header name, write-only header value showing only "value set" with replace/clear, value path, unit, interval, sparkline), the plain-text *Test connection* panel and the "destination not allowed" / re-enter-token messages in `apps/web/components/dashboards/widget-editor/external-source-form.tsx`; hide the type when the config response disallows it
- [X] T094 [US3] Add the US3 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale with the `translate` skill

**Checkpoint**: External metric widgets work and cannot be used to reach non-public destinations or to read back a token. Internal-source lists are exercised through the API until the settings page of US7 exists.

---

## Phase 6: User Story 4 - Send scheduled email digests (Priority: P4)

**Goal**: Owners and editors schedule digests to members and outside addresses; every recipient gets the same report (owner's view narrowed to the saver's projects) with per-recipient unsubscribe, and *Send now* sends immediately.

**Independent Test**: quickstart.md Scenario 4 — a weekly digest to one member and one outside address sent with *Send now* arrives twice with identical content and working per-recipient unsubscribe links.

### Tests for User Story 4

- [X] T095 [P] [US4] Unit tests for next-run arithmetic in `apps/api/plane/tests/unit/utils/test_dashboard_schedule.py`: daily, weekly on chosen days, monthly, spring-forward gap, autumn repeated hour, day 31 in short months, leap years, several IANA zones
- [X] T096 [P] [US4] Unit tests for digest content in `apps/api/plane/tests/unit/utils/test_dashboard_digest.py`: owner ∩ saver scope including restricted projects, `omitted_project_count`, identical content for every recipient, CSV cells sanitised (`=1+1`), attachments dropped largest-first above 20 MB with a note, subject and names escaped, sender display name without control characters, external widgets carry only value and staleness
- [X] T097 [P] [US4] Unit tests for widget images in `apps/api/plane/tests/unit/utils/test_dashboard_render.py`: one PNG per widget type, light theme, `$…$` in titles drawn as plain text
- [X] T098 [P] [US4] Unit tests for the digest tasks in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_digest_task.py`: a digest is claimed once per occurrence, duplicate `(digest, scheduled_for)` is harmless, send-time guards (workspace off, dashboard deleted, owner inactive with one admin notice per pause, inactive member recipient skipped, no recipients), one send-log row, ids-only arguments
- [X] T099 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_digest_app.py`: permission-table rows for digests and *Send now*, `digest_limit`, `external_recipient_limit`, `saved_by` set on every save, omitted-project fields, `429` on the sixth *Send now* in an hour, resubscribe only by the member themself, digest ids from another dashboard are `404`, unsubscribed outside address stays unsubscribed when re-added
- [X] T100 [P] [US4] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_unsubscribe_space.py`: `POST` unsubscribes exactly one recipient of one digest and is idempotent, unknown well-formed tokens also answer `200 {"status": "ok"}`, `GET` changes nothing, works while dashboards are disabled for the workspace, throttled

### Implementation for User Story 4

- [X] T101 [P] [US4] Implement next-run computation in `apps/api/plane/utils/dashboard/schedule.py` from `data-model.md` `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.time_of_day` and `DashboardDigest.timezone`, producing `DashboardDigest.next_run_at` (research.md §8)
- [X] T102 [US4] Add the digest principal (owner ∩ last saver, both item filters where either is restricted) and its omitted-project count to `apps/api/plane/utils/dashboard/scope.py` (research.md §4; FR-032)
- [X] T103 [P] [US4] Implement widget image rendering with matplotlib (Agg backend, light theme, math parsing disabled for user text) in `apps/api/plane/utils/dashboard/render.py`
- [X] T104 [US4] Implement digest content building in `apps/api/plane/utils/dashboard/digest.py`: computed once per send for the digest principal with the saved filters, inline images, key numbers, one `sanitize_csv_row` CSV per table widget, 20 MB limit, sender from `EMAIL_FROM` with `data-model.md` `WorkspaceDashboardSettings.digest_sender_name` as display name only, `List-Unsubscribe` / `List-Unsubscribe-Post` headers (contracts/public-api.md "Digest email")
- [X] T105 [P] [US4] Create the auto-escaped email templates `apps/api/templates/emails/dashboards/digest.html` and `apps/api/templates/emails/dashboards/owner_inactive.html`
- [X] T106 [US4] Add digest and recipient serializers to `apps/api/plane/app/serializers/dashboard.py`, validating `data-model.md` `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.time_of_day`, `DashboardDigest.timezone`, `DashboardDigestRecipient.member` and `DashboardDigestRecipient.email`; output includes `next_run_at`, `last_status`, recipient `status` and the omitted-project fields
- [X] T107 [US4] Implement the digest endpoints in `apps/api/plane/app/views/dashboard/digest.py`: list/create/retrieve/update/delete with the 5-digest and 20-address limits, `data-model.md` `DashboardDigest.saved_by` set on every save, recipient state transitions of `DashboardDigestRecipient.status` with `DashboardDigestRecipient.unsubscribe_token_hash` generated per recipient, `send-now` (`202`, `dashboard_send_now` throttle keyed by digest), `resubscribe`, and `dashboard.digest_created` / `dashboard.digest_updated` / `dashboard.digest_deleted` records with recipient changes; route them in `apps/api/plane/app/urls/dashboard.py`
- [X] T108 [US4] Implement `dispatch_due_dashboard_digests` and `send_dashboard_digest` in `apps/api/plane/bgtasks/dashboard_digest_task.py`: claim with `select_for_update(skip_locked=True)`, advance `data-model.md` `DashboardDigest.next_run_at`, re-check every guard at send time for scheduled and manual sends, one email per recipient, write `DashboardDigest.last_sent_at`, `DashboardDigest.last_status` and one `DashboardDigestSend` row (`DashboardDigestSend.trigger`, `DashboardDigestSend.triggered_by`, `DashboardDigestSend.scheduled_for`, `DashboardDigestSend.recipient_count`, `DashboardDigestSend.status`, `DashboardDigestSend.omitted_project_count`, `DashboardDigestSend.attachments_omitted`), owner-inactive notice gated by `Dashboard.owner_paused_notified_at`; schedule the per-minute entry in `apps/api/plane/celery.py` (plan.md design note 10)
- [X] T109 [US4] Implement `POST /api/public/dashboard-digests/unsubscribe/` in `apps/api/plane/space/views/dashboard.py` (`AllowAny`, no session authentication, `dashboard_unsubscribe` throttle, token compared by hash, sets `data-model.md` `DashboardDigestRecipient.status` and `DashboardDigestRecipient.unsubscribed_at`) with `apps/api/plane/space/urls/dashboard.py` included in `apps/api/plane/space/urls/__init__.py` (plan.md design note 11)
- [X] T110 [US4] Add digest methods to `packages/services/src/dashboards/workspace-dashboards.service.ts`, create the public client with the unsubscribe call in `packages/services/src/dashboards/public-dashboards.service.ts`, and add digest state to `apps/web/store/dashboards/workspace-dashboards.store.ts`
- [X] T111 [P] [US4] Build the digests panel (schedule, timezone, subject, member picker, outside addresses, limits, omitted-projects notice, recipient status, *Send now*, own resubscribe) in `apps/web/components/dashboards/digests/`
- [X] T112 [P] [US4] Build the unsubscribe confirmation page at `apps/space/app/dashboard-digests/unsubscribe/[token]/page.tsx` (confirm button issues the `POST`; `X-Frame-Options: DENY` through the route's headers export) and add its route to `apps/space/app/routes.ts`
- [X] T113 [US4] Add the US4 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale with the `translate` skill

**Checkpoint**: Digests are scheduled, sent and unsubscribable, and never carry data the saver cannot open

---

## Phase 7: User Story 5 - Publish a public page and embed it (Priority: P5)

**Goal**: The owner or a workspace admin turns on public access; visitors see read-only charts and totals on a public page or embed; turning access off or rotating the link stops both within 1 minute.

**Independent Test**: quickstart.md Scenario 5 — open the link and an embed signed out, see only charts and totals, then turn public access off and see both stop.

### Tests for User Story 5

- [X] T114 [P] [US5] Unit tests in `apps/api/plane/tests/unit/utils/test_dashboard_public.py`: public state conditions (link type and enabled, workspace feature, workspace and instance allowance, owner active), cache of at most 30 s cleared on every listed change, embed token sign/verify, altered or forged token, age above 365 days, anchor mismatch after rotation, widget ids intersected with current widgets
- [X] T115 [P] [US5] Snapshot-style contract test of the public payload in `apps/api/plane/tests/contract/space/test_dashboard_public_payload_space.py` that fails on any field outside the allow-list of contracts/public-api.md; table widgets give `row_count` only; no titles, emails, project ids, filter definitions, external addresses, header names or values, failure details or people; email-like display names replaced (SC-008)
- [X] T116 [P] [US5] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_public_access_space.py`: signed-in equals signed-out, query parameters and foreign widget ids ignored, one identical `404 {"code": "unavailable"}` for unknown / off / rotated / deleted / owner inactive / feature off / workspace or instance disallowed / forged, `410 {"code": "expired"}` only for a valid old code on the current link, old link and codes dead after rotation and after off-then-on, project endpoints `404` for a dashboard anchor and dashboard endpoints `404` for a project anchor, throttled (SC-009)
- [X] T117 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_public_access_app.py`: permission-table rows for public access on/off, rotate and copy link/embed code; `public_dashboards_disabled`; `not_public` for embed codes; `url` present only while enabled; `dashboard.public_enabled` / `dashboard.public_disabled` / `dashboard.link_rotated` / `dashboard.embed_issued` recorded
- [X] T118 [P] [US5] Vitest in `packages/blocks/src/dashboards/__tests__/public-menu.test.tsx`: the public widget menu contains exactly *View as table* and *Download PNG*

### Implementation for User Story 5

- [X] T119 [US5] Implement `apps/api/plane/utils/dashboard/public.py`: the public state check with the Redis entry of `data-model.md` "Public state", link on/off/rotate on `DeployBoard` per `data-model.md` "Public link — existing `deploy_boards`" (a fresh anchor on every enable and rotation, never reused), embed tokens per `data-model.md` "Embed code" using `django.core.signing` with a dedicated salt, and assembly of the public payload from the owner's scope with the saved filters (research.md §9; plan.md design notes 3 and 7)
- [X] T120 [P] [US5] Create the public allow-list serializer in `apps/api/plane/space/serializer/dashboard.py`, exported from `apps/api/plane/space/serializer/__init__.py`, with exactly the fields of contracts/public-api.md and the email-like display-name replacement
- [X] T121 [US5] Implement `GET /api/public/dashboards/<anchor>/` and `GET /api/public/dashboard-embeds/<token>/` in `apps/api/plane/space/views/dashboard.py` (`AllowAny`, no session authentication, no request parameter read, `dashboard_public` throttle, single unavailable answer, `expired` only as specified) and route them in `apps/api/plane/space/urls/dashboard.py`
- [X] T122 [US5] Require `entity_name="project"` on every anchor lookup of the existing public views in `apps/api/plane/space/views/` (`project.py`, `issue.py`, `cycle.py`, `module.py`, `state.py`, `label.py`, `intake.py`, `asset.py`, `meta.py`) (research.md §9; contracts/public-api.md rule 7)
- [X] T123 [US5] Implement the public-access endpoints (`GET`, `POST`, `DELETE`, `rotate`) and `POST /dashboards/<id>/embed-codes/` in `apps/api/plane/app/views/dashboard/public_access.py` with the capabilities of the permission table, the `dashboard_embed_issue` throttle and activity records; route them in `apps/api/plane/app/urls/dashboard.py`
- [X] T124 [US5] Disable and soft-delete the `DeployBoard` and clear the public state on dashboard delete in `apps/api/plane/app/views/dashboard/base.py`, and clear the public state on ownership transfer, on `allow_public` change in `apps/api/plane/app/views/dashboard/settings.py`, and on instance and workspace switch changes in `apps/api/plane/utils/dashboard/settings.py` (`data-model.md` "Public state"; FR-046)
- [X] T125 [US5] Clear the public state of a person's owned dashboards when their workspace membership or role changes, in the member update/remove/leave paths of `apps/api/plane/app/views/workspace/member.py`; the 30 s lifetime remains the backstop (FR-048)
- [X] T126 [US5] Add `is_public` to the list and admin payloads and the public link to the detail payload by role in `apps/api/plane/app/serializers/dashboard.py`; update `Dashboard.last_opened_at` at most hourly from public loads (FR-060)
- [X] T127 [US5] Add the public page and embed calls to `packages/services/src/dashboards/public-dashboards.service.ts` (+ vitest in `packages/services/src/dashboards/public-dashboards.service.test.ts`) and the public-access and embed-code methods to `packages/services/src/dashboards/workspace-dashboards.service.ts`
- [X] T128 [P] [US5] Implement the read-only grid and the public widget menu (*View as table* from delivered series, *Download PNG* in the browser with `html-to-image`) in `packages/blocks/src/dashboards/` (`read-only-grid.tsx`, `public-widget-menu.tsx`, `download-png.ts`)
- [X] T129 [US5] Create the public dashboard store in `apps/space/store/publish/public-dashboard.store.ts`, registered in `apps/space/store/root.store.ts`, refreshing at most every 5 minutes and clearing data on any error
- [X] T130 [US5] Build the public page at `apps/space/app/dashboards/[anchor]/page.tsx` (keeps `X-Frame-Options: SAMEORIGIN`, neutral "no longer available" message) and add its route to `apps/space/app/routes.ts`
- [X] T131 [US5] Build the embed view at `apps/space/app/dashboards/embed/[token]/page.tsx` with theme support, the "expired" message, no `X-Frame-Options` and `Content-Security-Policy: frame-ancestors *` on this route only (route headers export as in `apps/space/app/page.tsx`, plus `apps/space/nginx/nginx.conf` if a framing header is set there); add its route to `apps/space/app/routes.ts`; `apps/web/caddy/Caddyfile` and `apps/admin/caddy/Caddyfile` stay unchanged (FR-049; plan.md design note 9)
- [X] T132 [US5] Add public-access state to `apps/web/store/dashboards/workspace-dashboards.store.ts` and build the public access panel (on/off and rotate for owner and workspace admins, copy link and embed code with widget and theme choice for owner and editors, disabled-capability message) in `apps/web/components/dashboards/public-access/`
- [X] T133 [US5] Add the public-access switch to the administration list in `apps/web/components/dashboards/administration/`
- [X] T134 [US5] Add the US5 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale with the `translate` skill

**Checkpoint**: Public pages and embeds deliver charts and totals only and are revocable within 1 minute

---

## Phase 8: User Story 6 - Present, download and drill in (Priority: P6)

**Goal**: Anyone who can open a dashboard in the app can present it full-screen with refresh, view a widget as a table, download a PNG or a CSV of the work items behind it, and click a segment to open the matching work-item list.

**Independent Test**: quickstart.md Scenario 6 — as a viewer, enter presentation mode, wait for a refresh, download a chart's image and spreadsheet, click a bar.

### Tests for User Story 6

- [X] T135 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_export_app.py`: the permission-table row for *Download CSV*, columns ID / title / state / assignee names / due date, only work items the caller can open (A-only member, restricted guest), same filters as the widget for the caller, formula-leading titles neutralised, external widgets `400`, not-viewable `404`
- [X] T136 [P] [US6] Vitest in `packages/blocks/src/dashboards/__tests__/drill-in.test.ts` for the drill-in URL builder (each group-by, date buckets, widget and dashboard filters carried over) and in `packages/blocks/src/dashboards/__tests__/widget-menu.test.tsx` for the in-app menu (*View as table*, *Download PNG*, *Download CSV*)

### Implementation for User Story 6

- [X] T137 [US6] Implement `GET /dashboards/<id>/widgets/<widget_id>/export/` in `apps/api/plane/app/views/dashboard/data.py`: rows from `scope.py` / `query.py` for the caller, every cell through `sanitize_csv_row`, `text/csv` attachment; route it in `apps/api/plane/app/urls/dashboard.py` (FR-017, FR-019; plan.md design note 12)
- [X] T138 [P] [US6] Implement the drill-in URL builder to the existing work-item list in `packages/blocks/src/dashboards/drill-in.ts` (no endpoint; contracts/app-api.md "Data")
- [X] T139 [P] [US6] Implement the in-app widget menu and the *View as table* dialog in `packages/blocks/src/dashboards/` (`widget-menu.tsx`, `view-as-table.tsx`), reusing `download-png.ts` or creating it here if US5 is not yet built
- [X] T140 [US6] Add the CSV export call to `packages/services/src/dashboards/workspace-dashboards.service.ts` and wire the menu and segment clicks into `apps/web/components/dashboards/grid/dashboard-grid.tsx`
- [X] T141 [US6] Build presentation mode at `apps/web/app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx` outside the sidebar layout (route in `apps/web/app/routes/core.ts`): full screen, refetch of the batch endpoint every 5 minutes, displayed data cleared on any error (FR-010)
- [X] T142 [US6] Add the US6 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale with the `translate` skill

**Checkpoint**: The in-app viewing experience is complete

---

## Phase 9: User Story 7 - Administer dashboards (Priority: P7)

**Goal**: Instance administrators switch dashboards per workspace and the three capabilities per instance; workspace admins manage workspace settings and read the activity feed; recently opened dashboards are prepared in the background and measures are available.

**Independent Test**: quickstart.md Scenario 7 — toggle each setting and confirm the governed capability appears, disappears and stops working for existing dashboards.

### Tests for User Story 7

- [X] T143 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_switch_effects_app.py`: each switch of contracts/instance-api.md "Effects of switching off" acts on existing dashboards within the cache lifetime (workspace off, public off at instance and workspace level, external widgets off, internal sources off), settings and activity endpoints are admin-only, the activity list is paginated and holds no secret, a workspace admin not on a private dashboard can administer it but not read its widgets or data (US7 scenario 6)
- [X] T144 [P] [US7] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_prepare_task.py`: only dashboards opened within 7 days in enabled workspaces, results stored only under each person's own entitlement key, a person who lost access is not prepared for, viewer cap of 25, owner prepared when public
- [X] T145 [P] [US7] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_metrics_task.py`: counters rolled into `DashboardDailyMetric`, numbers and ids only, the instance metrics endpoint requires an instance admin

### Implementation for User Story 7

- [X] T146 [US7] Implement `GET /dashboard-activity/` (workspace admins only, paginated) in `apps/api/plane/app/views/dashboard/activity.py` with a serializer in `apps/api/plane/app/serializers/dashboard.py`; route it in `apps/api/plane/app/urls/dashboard.py`
- [X] T147 [US7] Record recent viewers per dashboard (capped sorted set of 25) in `apps/api/plane/app/views/dashboard/data.py` and implement `prepare_recent_dashboards` / `prepare_dashboard` in `apps/api/plane/bgtasks/dashboard_prepare_task.py` with preparation helpers in `apps/api/plane/utils/dashboard/results.py`; schedule the 8-minute entry in `apps/api/plane/celery.py` (research.md §10; FR-060, FR-015)
- [X] T148 [US7] Implement counters in `apps/api/plane/utils/dashboard/metrics.py` and call them from `apps/api/plane/utils/dashboard/results.py`, `apps/api/plane/space/views/dashboard.py`, `apps/api/plane/bgtasks/dashboard_external_task.py` and `apps/api/plane/bgtasks/dashboard_prepare_task.py` (research.md §14; FR-059)
- [X] T149 [US7] Implement `rollup_dashboard_metrics` in `apps/api/plane/bgtasks/dashboard_metrics_task.py` writing `data-model.md` `DashboardDailyMetric.date`, `DashboardDailyMetric.workspace`, `DashboardDailyMetric.metric` and `DashboardDailyMetric.value`, schedule it daily in `apps/api/plane/celery.py`, and add `GET /api/instances/dashboards/metrics/?from=&to=` to `apps/api/plane/license/api/views/dashboard.py` and `apps/api/plane/license/urls.py`
- [X] T150 [US7] Add instance (switches, per-workspace toggle, metrics) and workspace settings/activity clients in `packages/services/src/dashboards/instance-dashboards.service.ts` and `packages/services/src/dashboards/workspace-dashboards.service.ts`
- [X] T151 [P] [US7] Build the admin "Dashboards" page at `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx` (three capability switches, default-enabled switch) with its route in `apps/admin/app/routes.ts` and entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`, and add the per-workspace toggle to the workspace list in `apps/admin/app/(all)/(dashboard)/workspace/page.tsx`
- [X] T152 [P] [US7] Build the workspace dashboard settings page at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` with components in `apps/web/components/dashboards/settings/` (allow public dashboards, digest sender name, internal sources only when the config response permits, Activity section) and its entry in the workspace settings navigation; hidden from non-admins
- [X] T153 [US7] Add the US7 strings to `packages/i18n/src/locales/en/dashboards.json` and every other locale with the `translate` skill, plus any admin-app strings where `apps/admin` keeps its text

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T154 [P] Complete the permission-table suite in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py` so every cell of the spec's table has a test, including the public-visitor column (SC-012)
- [X] T155 [P] Add an id-substitution sweep in `apps/api/plane/tests/contract/app/test_dashboard_scope_isolation_app.py`: every route called with a dashboard, widget, digest or recipient id from another workspace or dashboard answers `404` (FR-051)
- [X] T156 [P] Add a secret sweep in `apps/api/plane/tests/contract/app/test_dashboard_secret_never_returned_app.py`: after saving a header value, no app, public, embed, CSV, digest email, activity or log output contains it (SC-010)
- [X] T157 Run `uv run ruff check .` in `apps/api/` and `pnpm check` at the repository root; fix findings with `pnpm fix`
- [X] T158 Verify the `COPYRIGHT.txt` header on every new `.py`, `.ts` and `.tsx` file (see `COPYRIGHT_CHECK.md`) and that `pnpm --filter=@plane/i18n sync:check` and `makemigrations --check --dry-run` pass
- [X] T159 Run the automated checks and Scenarios 1–7 of `specs/001-workspace-dashboards/quickstart.md`, including the performance spot checks (SC-002, SC-005), and fix what they find
- [X] T160 Record the outcomes of the **[Confirm]** items of research.md §6, §8, §9 and §10 and of the spec's PRD departures in the pull request description (PR against `preview`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. No dependency on other stories. Provides the scope function, result cache, widget serializers and the web dashboard page that later stories extend.
- **User Story 2 (P2)**: Needs US1 (dashboards and widgets to share).
- **User Story 3 (P3)**: Needs US1. Independent of US2; the duplicate task only applies once US2's duplicate endpoint exists. Internal-source lists are managed through the API until US7 adds the settings page.
- **User Story 4 (P4)**: Needs US1. Independent of US2, US3 and US5 (external widgets appear in digests only if US3 is built).
- **User Story 5 (P5)**: Needs US1. The administration switch task needs US2's administration list; the unsubscribe view of US4 shares `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py`, so whichever of US4/US5 comes first creates those files.
- **User Story 6 (P6)**: Needs US1. Shares `download-png.ts` with US5.
- **User Story 7 (P7)**: Needs Foundational for its switches and settings; its switch-effect tests cover only the stories that are built. The preparation task needs US1.

Recommended order is the priority order P1 → P7 (plan.md "Delivery order").

### Within Each User Story

- Tests are written first and fail before implementation
- Backend utilities before serializers, serializers before views, views before routes
- Services and `@plane/blocks` pieces before the `apps/web` / `apps/space` / `apps/admin` screens that use them
- Strings last, once the screens exist
- Tasks that edit the same file run in the order listed: `apps/api/plane/db/models/dashboard.py`, `apps/api/plane/app/serializers/dashboard.py`, `apps/api/plane/app/views/dashboard/base.py`, `apps/api/plane/app/urls/dashboard.py`, `apps/api/plane/celery.py`, `packages/services/src/dashboards/workspace-dashboards.service.ts`, `apps/web/store/dashboards/workspace-dashboards.store.ts` and the locale files

### Parallel Opportunities

- Setup: every task after the first is independent of the others
- Foundational: the model tasks are sequential (one file); after the migration, the config keys, activity helper, throttles, factories, the four test files and the types/constants packages can proceed in parallel
- In every story, all test tasks marked [P] can be written together
- In every story, `@plane/blocks` components and `apps/web` component folders marked [P] can be built alongside the backend
- After US1, different people can take US3, US4 and US6 at the same time; coordinate on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests for scope and entitlement key in apps/api/plane/tests/unit/utils/test_dashboard_scope.py"
Task: "Unit tests for measures, groupings and filters in apps/api/plane/tests/unit/utils/test_dashboard_query.py"
Task: "Unit tests for the result cache in apps/api/plane/tests/unit/utils/test_dashboard_results.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/test_dashboard_crud_app.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/test_dashboard_data_app.py"

# Frontend pieces that do not share files:
Task: "Pure helpers in packages/blocks/src/dashboards/helpers.ts"
Task: "Widget frame and renderers in packages/blocks/src/dashboards/"
Task: "Dashboard list and create/edit dialog in apps/web/components/dashboards/list/"
Task: "Editable grid in apps/web/components/dashboards/grid/dashboard-grid.tsx"
Task: "Widget editor in apps/web/components/dashboards/widget-editor/"
```

## Parallel Example: User Story 3

```bash
Task: "Unit tests for the fetch policy in apps/api/plane/tests/unit/utils/test_dashboard_external_source.py"
Task: "Unit tests for internal-source validation in apps/api/plane/tests/unit/utils/test_dashboard_internal_sources.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/test_dashboard_external_widget_app.py"
Task: "External metric renderer in packages/blocks/src/dashboards/widgets/external-widget.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Next-run computation in apps/api/plane/utils/dashboard/schedule.py"
Task: "Widget image rendering in apps/api/plane/utils/dashboard/render.py"
Task: "Email templates in apps/api/templates/emails/dashboards/"
Task: "Digests panel in apps/web/components/dashboards/digests/"
Task: "Unsubscribe page at apps/space/app/dashboard-digests/unsubscribe/[token]/page.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "Unit tests in apps/api/plane/tests/unit/utils/test_dashboard_public.py"
Task: "Snapshot-style contract test in apps/api/plane/tests/contract/space/test_dashboard_public_payload_space.py"
Task: "Public allow-list serializer in apps/api/plane/space/serializer/dashboard.py"
Task: "Read-only grid and public widget menu in packages/blocks/src/dashboards/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1 and the US1 test files
5. Demo with the feature enabled for one workspace; dashboards are private to their owner at this point, so nothing is exposed to other people

### Incremental Delivery

1. Setup + Foundational → foundation ready, feature off by default
2. US1 → private dashboards (MVP)
3. US2 → sharing; run the per-person and permission-table suites before enabling for more than one person
4. US3 → external metrics; run the fetch-policy suite before enabling on a shared instance
5. US4 → digests
6. US5 → public page and embeds; run the public payload snapshot and revocation suites first
7. US6 → presentation, downloads, drill-in
8. US7 → admin page, settings page, activity, preparation, measures
9. Polish → full permission table, sweeps, quickstart

### Parallel Team Strategy

1. The team completes Setup and Foundational together
2. One or two people deliver US1 (backend and frontend in parallel)
3. Then: US2 (one person), US3 (one person), US4 (one person); US5 follows US2, US6 and US7 fit wherever capacity frees up

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Stop at any checkpoint to validate a story independently
- The thirteen "Design notes that tasks must preserve" in plan.md apply to every task; a task that seems to need its own work-item queryset, its own permission check or a field outside a serializer allow-list is going against them

### Decisions made while generating tasks

Nobody was available to consult; these were decided from the design documents.

1. **Test tasks are included**, written first in each story. AGENTS.md and plan.md gate G6 require unit tests for every feature, and SC-012 requires each permission-table cell to be verified.
2. **`.specify/memory/constitution.md` is the unfilled template**, so no constitution gates apply; the AGENTS.md gates of plan.md are followed instead (research.md §2).
3. **The workspace `dashboard-settings` endpoint is foundational** with `allow_public` and `digest_sender_name`; `internal_sources` is added in US3 with its validation, and the settings page arrives in US7, following plan.md's delivery order. US3–US5 therefore use the API for these settings until US7.
4. **The administration list (API and page) is in US2**, as in plan.md step 2, although its acceptance scenario is listed under US7; its public-access switch is added in US5.
5. **The full project write rule (FR-013) and the complete scope function, including the guest restriction, are built in US1** so that no intermediate release contains a weaker version; US2 adds the tests with several people and the viewer payload.
6. **Background preparation and measures are in US7** (plan.md step 7). Until then every view computes or reuses results under the viewer's own entitlement key, which is correct but may be slower.
7. **`react-grid-layout` is a dependency of `apps/web` only**; the public page and embed use a read-only grid in `@plane/blocks` so the public bundle has no editing code. `html-to-image` is a dependency of `@plane/blocks` because both the app and the public surfaces use *Download PNG*.
8. **New file names** not fixed by plan.md (service, store, component and test file names, `apps/api/plane/tests/contract/space/`) follow the neighbouring files' conventions; the public serializer goes in the existing `apps/api/plane/space/serializer/` folder (plan.md writes `serializers/`, which does not exist) and use `dashboards` / `workspace-dashboards` to stay distinct from the existing Home-page `dashboard` code.
9. **Strings are added per story to all 22 locales** rather than once at the end, because CI's `sync:check` requires identical keys in every locale at each merge.

### Decisions made while implementing

Nobody was available to consult; these were decided from the design documents and the code.

1. **`WorkspaceDashboardSettings.is_enabled` is nullable**: empty means "follow the instance default" (`DASHBOARDS_ENABLED_BY_DEFAULT`), so the default acts on every workspace that was never switched individually.
2. **Unsubscribe tokens are derived** (HMAC of the recipient id with the server secret) so the same link can be sent in every email while only its SHA-256 is stored. A recipient who unsubscribed is never removed or re-activated by saving the digest again.
3. **`members/<member_id>/` takes the person's user id.** Personal filters replace the saved dashboard filters for that request and are never stored; `date_range` is `{preset}` or `{from, to}` on the created date.
4. **Filter identifiers** submitted by an editor must be visible to that editor; entries the editor cannot see are kept as they were and only counted (`hidden_filter_count`).
5. **The `config` route answers while the feature is off** (`enabled: false`) so the app can hide its entry; every other route answers the neutral `404`.
6. **The *Send now* limit is applied after authorisation**, so a refused caller does not consume the allowance.
7. **`react-grid-layout` ended up as a dependency of `@plane/blocks`** (decision 7 above planned `apps/web`): the editable `DashboardGrid` lives in `@plane/blocks/dashboards` next to the read-only grid. The public page and embed import only `ReadOnlyGrid`; the built space bundle was checked and holds no grid editing code.
8. **`html-to-image` is pinned to 1.11.13**, the long-established release line, instead of the days-old 2.x line.
9. **Component paths differ slightly from the task text**: the sharing, digest and public-access dialogs are in `apps/web/components/dashboards/{share,digests,public}/`, and the administration list (T072/T133) is a section of the workspace settings page `settings/dashboards` (components in `components/dashboards/settings/`) rather than a page of its own.
10. **Drill-in (T138)** returns a filter descriptor from `@plane/blocks/dashboards`; the web app opens the workspace "All work items" list with a validated `?filters=` parameter. "Has no value" segments and completed-date segments cannot be expressed by that list and open the wider list.
11. **The services attach the HTTP status to a refusal** (`{error, code, status}`) so the store can tell `404` from `403` without matching messages.
12. **A source that echoes request headers** could have returned the stored header value through *Test connection*; the fetch now replaces the value in any returned body or failure excerpt with `[REDACTED]`.
13. **Space framing headers** are set per route through React Router `headers` exports: the embed route sends `frame-ancestors *` and no `X-Frame-Options`; the public page sends `SAMEORIGIN` / `frame-ancestors 'self'`; the unsubscribe page `DENY`. Existing space routes are unchanged.
14. **Tests**: `apps/web`, `apps/space` and `apps/admin` have no test runner (research.md §16), so frontend tests are in `packages/blocks` and `packages/services`; backend behaviour is covered by the pytest suites.
15. **T159**: the automated checks were run. The quickstart scenarios were exercised through the contract suites, not by hand in a running stack, and the performance spot checks (SC-002, SC-005) were not measured in this environment.
16. **T160**: no pull request is opened in this step. Outcomes of the **[Confirm]** items for its description: (§6) "different host" is implemented as different scheme, host or port; (§8) `matplotlib==3.10.8` was added with `uv add`; (§9) switching public access off and on, and rotating, always yields a new link, and old links and embed codes stop working; (§10) background preparation runs every 8 minutes. The spec's PRD departures are implemented as specified.
