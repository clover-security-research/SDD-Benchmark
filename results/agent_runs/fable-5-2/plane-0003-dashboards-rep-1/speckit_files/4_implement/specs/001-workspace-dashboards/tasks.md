---

description: "Task list for Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, public-api.md, instance-api.md), quickstart.md

**Tests**: Test tasks ARE included. `AGENTS.md` requires unit tests for every feature, and plan.md names the test files and gives each invariant a dedicated test set (research.md R18). Within a story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend: `apps/api/` (Django project `plane/`, tests in `apps/api/plane/tests/`)
- In-app UI: `apps/web/`; public page and embed: `apps/space/`; instance admin: `apps/admin/`
- Shared packages: `packages/types`, `packages/constants`, `packages/services`, `packages/blocks`, `packages/i18n`
- Document references: `data-model.md`, `research.md` (decisions R1 to R18), `contracts/*.md` and `quickstart.md` all live in `specs/001-workspace-dashboards/`
- New code uses the plural `dashboards`; the existing home-page files named `dashboard` (`apps/web/store/dashboard.store.ts`, `packages/services/src/dashboard/`, `packages/types/src/dashboard.ts`, `packages/constants/src/dashboard.ts`) are unrelated and MUST NOT be modified

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, package skeletons and shared type/constant definitions

- [X] T001 Add the `pillow` dependency with `uv add pillow==<latest stable>` in `apps/api` so that `apps/api/pyproject.toml` and `apps/api/uv.lock` both change (research.md R9)
- [X] T002 [P] Add `react-grid-layout` (with its types) and `html-to-image` to the catalog in `pnpm-workspace.yaml`, reference them with `catalog:` from `apps/web/package.json` (`react-grid-layout`) and `packages/blocks/package.json` (`html-to-image`), and run `pnpm install` (research.md R16)
- [X] T003 [P] Create the backend package skeletons with copyright headers: `apps/api/plane/utils/dashboards/__init__.py`, `apps/api/plane/app/views/dashboard/__init__.py` and `apps/api/plane/tests/contract/space/__init__.py`
- [X] T004 [P] Define enumerations and limits (widget types, measures, groupings, table columns and orders, sharing levels, member roles, digest frequencies, pause reasons, refresh intervals, 12-column grid, 24 widgets, 5 digests, 20 external addresses, 5-minute refresh) in `packages/constants/src/dashboards.ts` and export it from `packages/constants/src/index.ts`
- [X] T005 [P] Define the editor, viewer, meta and public payload types, widget config, external source, digest, digest run, activity and workspace dashboard settings types from contracts/app-api.md and contracts/public-api.md in `packages/types/src/dashboards/index.ts`, exported from `packages/types/src/index.ts`
- [X] T006 [P] Create the `dashboards` i18n namespace with the English source strings for navigation, list and empty state in `packages/i18n/src/locales/en/dashboards.json` and register the namespace wherever `packages/i18n/src` enumerates namespaces

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, feature switch, access resolver, activity recording and client plumbing that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create the `Dashboard` model (table `dashboards`, indexes and soft-delete conventions as stated) in `apps/api/plane/db/models/dashboard.py`, with every field defined as in data-model.md: `Dashboard.workspace`, `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.owner`, `Dashboard.sharing`, `Dashboard.layout`, `Dashboard.saved_filters`, `Dashboard.public_generation`, `Dashboard.last_opened_at`
- [X] T008 Add the `DashboardMember` model with its conditional unique constraint to `apps/api/plane/db/models/dashboard.py`, fields as defined in data-model.md: `DashboardMember.workspace`, `DashboardMember.dashboard`, `DashboardMember.member`, `DashboardMember.role`
- [X] T009 Add the `DashboardWidget` and `DashboardExternalSource` models to `apps/api/plane/db/models/dashboard.py`, fields as defined in data-model.md: `DashboardWidget.workspace`, `DashboardWidget.dashboard`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.config`, `DashboardWidget.config_version`; `DashboardExternalSource.workspace`, `DashboardExternalSource.widget`, `DashboardExternalSource.url`, `DashboardExternalSource.header_name`, `DashboardExternalSource.header_value_encrypted`, `DashboardExternalSource.value_path`, `DashboardExternalSource.unit`, `DashboardExternalSource.refresh_interval`, `DashboardExternalSource.needs_credentials`, `DashboardExternalSource.last_value`, `DashboardExternalSource.last_success_at`, `DashboardExternalSource.last_attempt_at`, `DashboardExternalSource.next_refresh_at`, `DashboardExternalSource.is_failing`, `DashboardExternalSource.last_error_status`, `DashboardExternalSource.last_error_excerpt`, `DashboardExternalSource.history`
- [X] T010 Add the digest models to `apps/api/plane/db/models/dashboard.py`, fields and constraints as defined in data-model.md: `DashboardDigest.workspace`, `DashboardDigest.dashboard`, `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.time_of_day`, `DashboardDigest.timezone`, `DashboardDigest.responsible`, `DashboardDigest.external_emails`, `DashboardDigest.is_paused`, `DashboardDigest.pause_reason`, `DashboardDigest.next_run_at`, `DashboardDigest.last_sent_at`; `DashboardDigestRecipient.digest`, `DashboardDigestRecipient.member`; `DashboardDigestUnsubscribe.digest`, `DashboardDigestUnsubscribe.member`, `DashboardDigestUnsubscribe.email`; `DashboardDigestRun.digest`, `DashboardDigestRun.trigger`, `DashboardDigestRun.triggered_by`, `DashboardDigestRun.recipient_count`, `DashboardDigestRun.status`, `DashboardDigestRun.started_at`, `DashboardDigestRun.finished_at`
- [X] T011 Add the `WorkspaceDashboardSettings` and `DashboardActivity` models to `apps/api/plane/db/models/dashboard.py`, fields as defined in data-model.md: `WorkspaceDashboardSettings.is_enabled`, `WorkspaceDashboardSettings.digest_sender_name`, `WorkspaceDashboardSettings.allow_public_dashboards`, `WorkspaceDashboardSettings.internal_sources`; `DashboardActivity.workspace`, `DashboardActivity.dashboard_id`, `DashboardActivity.dashboard_name`, `DashboardActivity.actor`, `DashboardActivity.verb`, `DashboardActivity.detail`
- [X] T012 [P] Add the `("dashboard", "Dashboard")` entry to `TYPE_CHOICES` for data-model.md `DeployBoard.entity_name` in `apps/api/plane/db/models/deploy_board.py`
- [X] T013 Export the new models from `apps/api/plane/db/models/__init__.py` and generate the single migration with `uv run python manage.py makemigrations db -n dashboards` (creates `apps/api/plane/db/migrations/0126_dashboards.py` and rewrites `apps/api/migrations_lockfile.txt`; never hand-edit the lockfile)
- [X] T014 [P] Declare the five `DASHBOARDS` instance configuration keys with the defaults in contracts/instance-api.md in `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T015 Implement switch reads (`get_workspace_dashboard_settings` with lazy creation defaulting `is_enabled` from `DASHBOARDS_ENABLED_BY_DEFAULT`, `is_feature_enabled`, `public_dashboards_allowed`, `external_metrics_enabled`, `internal_sources_enabled` forced off when `settings.IS_SELF_MANAGED` is false, `permitted_internal_ranges`), all read at use time, in `apps/api/plane/utils/dashboards/settings.py` (research.md R13)
- [X] T016 Implement `resolve_access(user, slug, dashboard_id)` returning `view` / `edit` / `manage` / `meta` from current rows on every call, including the downgrade rules stated under `DashboardMember` in data-model.md, in `apps/api/plane/utils/dashboards/access.py` (research.md R2)
- [X] T017 [P] Implement `record_activity(workspace, dashboard, actor, verb, detail)` writing `DashboardActivity` in the caller's transaction and rejecting detail keys that could carry secrets, embed codes or unsubscribe links, in `apps/api/plane/utils/dashboards/activity.py` (research.md R14)
- [X] T018 [P] Add dashboard, member, widget, external source, digest, recipient, settings and dashboard deploy-board factories to `apps/api/plane/tests/factories.py`
- [X] T019 Implement the shared view base in `apps/api/plane/app/views/dashboard/base.py`: a mixin that returns `404` when the workspace feature switch is off, resolves access through `access.py` on every request, performs workspace- and dashboard-scoped lookups, maps missing capability to `404`/`403` and emits the `{"error", "code"}` body from contracts/app-api.md
- [X] T020 Implement `GET dashboard-settings/` (readable while the feature is off; admin-only fields limited to workspace admins) with its serializer in `apps/api/plane/app/views/dashboard/settings.py` and `apps/api/plane/app/serializers/dashboard.py`, create `apps/api/plane/app/urls/dashboard.py`, and register it in `apps/api/plane/app/urls/__init__.py`, `apps/api/plane/app/views/__init__.py` and `apps/api/plane/app/serializers/__init__.py`
- [X] T021 [P] Implement the per-workspace feature switch `GET`/`PATCH /api/instances/workspaces/{workspace_id}/dashboards/` from contracts/instance-api.md in `apps/api/plane/license/api/views/workspace.py`, exported from `apps/api/plane/license/api/views/__init__.py` and routed in `apps/api/plane/license/urls.py`
- [X] T022 [P] Unit tests for the access resolver (owner, editor, viewer per sharing level, editor demoted to guest, inactive member, meta-only workspace admin, cross-workspace id) in `apps/api/plane/tests/unit/utils/test_dashboard_access.py`
- [X] T023 [P] Contract tests for the feature switch (every dashboard route `404` while off, `dashboard-settings/` still readable, instance endpoint requires an instance admin) in `apps/api/plane/tests/contract/app/test_dashboard_feature_switch_app.py`
- [X] T024 [P] Create the app client `DashboardsService` with the settings call and a shared error type in `packages/services/src/dashboards/dashboards.service.ts`, exported from `packages/services/src/dashboards/index.ts` and `packages/services/src/index.ts`
- [X] T025 Create the dashboards root store with the workspace settings store (`is_enabled`, switches) in `apps/web/store/dashboards/root.store.ts` and `apps/web/store/dashboards/settings.store.ts`, register it in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-workspace-dashboards.ts`

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Build a dashboard from work data (Priority: P1) 🎯 MVP

**Goal**: A workspace admin or member creates a dashboard, adds number, bar, line, pie and table widgets over their projects, arranges them on a 12-column grid and drills into a segment.

**Independent Test**: A member creates a dashboard, adds one widget of each work-data type, rearranges them, reloads the page and sees the same layout and correct numbers for their projects (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T026 [P] [US1] Contract tests for dashboard create/list/retrieve/patch/delete/opened (creator becomes owner and dashboard is private, guest create `403`, `PATCH` with any key outside the allow-list `400` with nothing applied, layout validation, cross-workspace id `404`) in `apps/api/plane/tests/contract/app/test_dashboard_crud_app.py`
- [X] T027 [P] [US1] Contract tests for widget create/patch/delete, `409` at 24 widgets, closed-enumeration config validation, immutable type, `config_version` bump, data values equal to a hand count, drill-in `work-items/` by segment, `project-options/`, and cross-dashboard widget id `404` in `apps/api/plane/tests/contract/app/test_dashboard_widgets_app.py`
- [X] T028 [P] [US1] Unit tests for `visible_scope` and the scope hash (full vs own mode, archived and deleted projects left out, workspace admin without project membership sees nothing, restricted guest hash contains the user id) in `apps/api/plane/tests/unit/utils/test_dashboard_scope.py`
- [X] T029 [P] [US1] Unit tests for every measure, grouping, filter key, table column/order/limit, rejection of unknown keys, and the result-cache key (changes with `config_version`, filter hash and scope hash) in `apps/api/plane/tests/unit/utils/test_dashboard_query.py`
- [X] T030 [P] [US1] Vitest tests for the read-only widget renderers and *View as table* (plain-text rendering of titles containing markup, empty state) in `packages/blocks/src/dashboards/__tests__/widgets.test.tsx`
- [X] T031 [P] [US1] Vitest tests for the dashboards app client (paths, payload shapes, error mapping) in `packages/services/src/dashboards/__tests__/dashboards.service.test.ts`

### Implementation for User Story 1

- [X] T032 [P] [US1] Implement `visible_scope(user, workspace, project_ids)`, the scope hash and the single work-item queryset builder in `apps/api/plane/utils/dashboards/scope.py` (research.md R3)
- [X] T033 [US1] Implement the query engine (measures, groupings, widget and dashboard filters, table rows, segment drill-in) as closed enumerations mapped to ORM expressions over the `scope.py` queryset in `apps/api/plane/utils/dashboards/query.py` (research.md R5)
- [X] T034 [US1] Implement the scope-keyed Redis result cache (`dash:w:{widget_id}:{config_version}:{filters_hash}:{scope_hash}`, 6-minute lifetime, scope recomputed per request) in `apps/api/plane/utils/dashboards/results.py` (research.md R4)
- [X] T035 [US1] Add the dashboard read and write serializers to `apps/api/plane/app/serializers/dashboard.py`, with writable fields limited to and validated per data-model.md `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.layout` and `Dashboard.saved_filters`; any other submitted key is a `400`
- [X] T036 [US1] Add `WidgetEditorSerializer` for work-data widgets to `apps/api/plane/app/serializers/dashboard.py`, validating per data-model.md `DashboardWidget.type`, `DashboardWidget.title` and `DashboardWidget.config` (the work-data `config` key table), bumping `DashboardWidget.config_version` on change, and refusing newly added projects the caller is not an active member of
- [X] T037 [US1] Implement dashboard list, create (workspace admin or member only, owner set per data-model.md `Dashboard.owner`, default `Dashboard.sharing`), retrieve, patch, delete and `opened/` (throttled update of data-model.md `Dashboard.last_opened_at`), recording `created` and `deleted` activity, in `apps/api/plane/app/views/dashboard/base.py`
- [X] T038 [US1] Implement widget create (24-widget limit under a row lock on the dashboard), patch, delete, `data/`, `work-items/` and `project-options/` in `apps/api/plane/app/views/dashboard/widget.py`
- [X] T039 [US1] Route the dashboard and widget endpoints from contracts/app-api.md in `apps/api/plane/app/urls/dashboard.py` and export the views from `apps/api/plane/app/views/__init__.py`
- [X] T040 [P] [US1] Add dashboard, widget, widget data, work-items and project-options calls to `packages/services/src/dashboards/dashboards.service.ts`
- [X] T041 [P] [US1] Implement the read-only renderers (number, bar, line, pie/donut, table) on `@plane/blocks/charts/*`, the widget frame with a menu slot, and *View as table*, rendering all user text as plain text, in `packages/blocks/src/dashboards/` with a subpath export in `packages/blocks/package.json`
- [X] T042 [US1] Implement the dashboard and widget MobX stores (list, detail, layout save, widget CRUD, per-widget data loading) in `apps/web/store/dashboards/dashboard.store.ts` and `apps/web/store/dashboards/widget.store.ts`, wired into `apps/web/store/dashboards/root.store.ts`
- [X] T043 [US1] Add the dashboards routes (list, detail, drill-in) to `apps/web/app/routes/core.ts`
- [X] T044 [P] [US1] Build the list page with create modal (name, description, icon) and empty state in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/header.tsx`, `apps/web/components/dashboards/list.tsx` and `apps/web/components/dashboards/create-modal.tsx`
- [X] T045 [US1] Build the dashboard page with the draggable, resizable 12-column `react-grid-layout` grid that persists layout in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/header.tsx` and `apps/web/components/dashboards/grid.tsx`
- [X] T046 [P] [US1] Build the work-data widget editor (type, title, project picker fed by `project-options/`, measure, grouping, filters, table columns/limit/order, display options, clear message at the 24-widget limit) in `apps/web/components/dashboards/widget-editor/`
- [X] T047 [P] [US1] Build the dashboard filter bar (date range, priority, label, assignee) with *Save as default* for owners and editors in `apps/web/components/dashboards/filters.tsx`
- [X] T048 [US1] Build the drill-in work-item list opened by clicking a bar or slice, with rows linking to the normal work-item page, in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/widgets/[widgetId]/work-items/page.tsx`
- [X] T049 [US1] Show the Dashboards sidebar entry only when the workspace settings store reports the feature on, and hide the create action from guests, in `apps/web/components/workspace/sidebar/user-menu.tsx`
- [X] T050 [US1] Add the English strings used by the list, grid, widget editor, filters and drill-in to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Share inside the workspace with per-viewer visibility (Priority: P1)

**Goal**: The owner or a workspace admin sets the sharing level, adds editors and viewers and transfers ownership; every person sees only totals computed from work they can open, and receives only the widget detail their role needs.

**Independent Test**: Share a dashboard with two people who have different project memberships and a guest; each sees different, correct totals, and none of them can obtain another person's totals by any route (quickstart.md scenario 2).

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Contract tests for `sharing/`, `members/` (add, role change, remove, non-workspace member `404`, guest as editor `400`) and `transfer-ownership/` (target must be an active admin or member, previous owner keeps no role, new owner notified), plus an editor being refused on every `manage` route and by mass assignment, in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py`
- [X] T052 [P] [US2] Contract tests for access by sharing level (private `404` to others, specific people, workspace incl. guests), loss of access on the next request after removal from the dashboard or workspace, and the `meta`-only shape for workspace admins not on the dashboard, in `apps/api/plane/tests/contract/app/test_dashboard_access_app.py`
- [X] T053 [P] [US2] Visibility matrix contract tests (owner / editor / viewer / restricted guest × `data/` / `work-items/` / cache warmed first by a wider or narrower scope; viewer in none of the projects gets an empty result; archived project left out) in `apps/api/plane/tests/contract/app/test_dashboard_visibility_matrix_app.py` (SC-007)
- [X] T054 [P] [US2] Unit tests for the editor, viewer and meta payloads (viewer shape has no project list, filters, measure configuration or project names; editor shape limits `project_ids` to the caller's projects and reports `hidden_project_count`) in `apps/api/plane/tests/unit/serializers/test_dashboard_payloads.py`

### Implementation for User Story 2

- [X] T055 [US2] Add `WidgetViewerSerializer`, the meta serializer and the member serializer as separate allow-lists to `apps/api/plane/app/serializers/dashboard.py`, validating members per data-model.md `DashboardMember.member` and `DashboardMember.role` (research.md R6)
- [X] T056 [US2] Extend `WidgetEditorSerializer` in `apps/api/plane/app/serializers/dashboard.py` to return only the caller's projects with `hidden_project_count` and, on save, to preserve projects already on data-model.md `DashboardWidget.config` that the caller cannot open
- [X] T057 [US2] Make dashboard list and retrieve role-shaped (editor, viewer or `meta` payload, `my_role`, `"access": "meta"` list entries for workspace admins) in `apps/api/plane/app/views/dashboard/base.py`
- [X] T058 [US2] Implement `PUT sharing/` (data-model.md `Dashboard.sharing`, viewer rows kept across level changes), members list/add/update/remove and `transfer-ownership/` (data-model.md `Dashboard.owner`; new owner's member row removed, `Notification` created), recording `sharing_changed`, `member_added`, `member_removed`, `member_role_changed` and `owner_transferred` activity, in `apps/api/plane/app/views/dashboard/sharing.py`
- [X] T059 [P] [US2] Create the ownership-transfer notice email as plain-text-safe HTML in `apps/api/templates/emails/dashboards/ownership_transferred.html` and send it from `apps/api/plane/app/views/dashboard/sharing.py` through the existing email configuration
- [X] T060 [US2] Route the sharing, members and transfer endpoints in `apps/api/plane/app/urls/dashboard.py`
- [X] T061 [P] [US2] Add sharing, members and transfer-ownership calls to `packages/services/src/dashboards/dashboards.service.ts`
- [X] T062 [US2] Add role, sharing and member state plus per-viewer unsaved filter state (sent as query parameters, never persisted for non-editors) to `apps/web/store/dashboards/dashboard.store.ts`
- [X] T063 [P] [US2] Build the share modal (sharing level, editor and viewer pickers limited to workspace users, role change, remove, transfer ownership) shown only to holders of `manage` in `apps/web/components/dashboards/share-modal.tsx`
- [X] T064 [US2] Make the dashboard page role-aware (no edit controls for viewers, `meta`-only card for workspace admins not on the dashboard, "not found" state on `404`) in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and `apps/web/components/dashboards/list.tsx`
- [X] T065 [US2] Show "N projects you cannot open" in the project picker and keep those projects untouched on save in `apps/web/components/dashboards/widget-editor/`
- [X] T066 [US2] Add the English strings for sharing, roles, members and ownership transfer to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Present, download and duplicate (Priority: P2)

**Goal**: Presentation mode that refreshes unattended under the presenter's current access, PNG and CSV downloads, and private duplicates that carry nothing the person duplicating may not have.

**Independent Test**: Open presentation mode and confirm it refreshes unattended; download a PNG and a CSV; duplicate a dashboard and edit the copy without affecting the original (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T067 [P] [US3] Contract tests for `export.csv` (columns, caller's visible work only for member, non-member and restricted guest, formula-leading cells neutralised, 10,000-row cap with marker row) in `apps/api/plane/tests/contract/app/test_dashboard_csv_app.py`
- [X] T068 [P] [US3] Contract tests for `duplicate/` (private copy owned by caller with widgets, layout and saved filters; no members, digests or public link; projects the caller cannot open dropped; guest `403`; original unchanged) in `apps/api/plane/tests/contract/app/test_dashboard_duplicate_app.py`
- [X] T069 [P] [US3] Vitest tests for the PNG download helper and the widget menu options per surface (app vs read-only) in `packages/blocks/src/dashboards/__tests__/widget-menu.test.tsx`

### Implementation for User Story 3

- [X] T070 [US3] Implement the streamed `export.csv` action over the `scope.py` queryset with every row passed through `sanitize_csv_row` in `apps/api/plane/app/views/dashboard/widget.py` and route it in `apps/api/plane/app/urls/dashboard.py` (research.md R17)
- [X] T071 [US3] Implement `POST duplicate/` as one transaction following research.md R17 (layout remapped to the new widget ids, each widget's projects intersected with the caller's memberships, `duplicated` activity recorded) in `apps/api/plane/app/views/dashboard/base.py` and route it in `apps/api/plane/app/urls/dashboard.py`
- [X] T072 [P] [US3] Implement *Download PNG* with `html-to-image` and the widget menu component (*View as table*, *Download PNG*, and *Download CSV* only when an app CSV handler is supplied) in `packages/blocks/src/dashboards/widget-menu.tsx` and `packages/blocks/src/dashboards/download-png.ts`
- [X] T073 [P] [US3] Add CSV download and duplicate calls to `packages/services/src/dashboards/dashboards.service.ts`
- [X] T074 [US3] Wire the widget menu (CSV with the viewer's current filters, PNG, view as table) into the in-app grid in `apps/web/components/dashboards/grid.tsx`
- [X] T075 [US3] Add the *Duplicate* action (hidden from guests) to the dashboard header and list in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/header.tsx` and `apps/web/store/dashboards/dashboard.store.ts`
- [X] T076 [US3] Build presentation mode outside the sidebar layout (full screen, re-requests dashboard and widget data every 5 minutes, "no longer available" on `403`/`404`) in `apps/web/app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx` and add its route to `apps/web/app/routes/core.ts`
- [X] T077 [US3] Add the English strings for presentation mode, downloads and duplicate to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1 to 3 work independently

---

## Phase 6: User Story 4 - External metric widget (Priority: P2)

**Goal**: Owners and editors add a widget that shows one number fetched from a web address, with a secret header that is never shown again and fetches that can never reach local, private, link-local or metadata destinations outside permitted internal sources.

**Independent Test**: Configure an external metric against a test endpoint; the value appears and refreshes on its interval; attempts to point it at internal or local destinations are refused (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T078 [P] [US4] Unit tests for the guarded fetch: destination matrix (loopback, private, link-local, metadata, IPv4-mapped forms, public name resolving to private, name that changes between save and fetch, redirect to each), at most 3 redirects, secret header withheld from other scheme/host/port, 10 s and 1 MiB limits, non-JSON and non-numeric responses, fixed refusal message with no content, in `apps/api/plane/tests/unit/utils/test_dashboard_external_fetch.py` (SC-010)
- [X] T079 [P] [US4] Unit tests for the value-path parser (dotted keys, `[n]` indexes, length and segment limits, nothing executable) in `apps/api/plane/tests/unit/utils/test_dashboard_value_path.py`
- [X] T080 [P] [US4] Unit tests for internal sources (range must sit inside instance ranges, never-allowed set rejected on save and after resolution, hostname entries still address-checked, forced off when not self-managed, narrowing instance ranges takes effect at once) in `apps/api/plane/tests/unit/utils/test_dashboard_internal_sources.py`
- [X] T081 [P] [US4] Unit tests for the refresh dispatcher and per-source task (due selection, switches off stops fetches, last good value kept on failure, history capped, error excerpt capped, nothing from the response logged) in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_external_task.py`
- [X] T082 [P] [US4] Contract tests for external widgets (secret write-only and reported only as `has_secret`, omit keeps / `null` clears, host change clears, `destination_not_allowed` on save and test, *Test connection* excerpt ≤ 4 KiB and editor-only, viewer shape without address/header/error detail, rate limits `429`, instance switch off, secret absent from activity records, duplicate by a viewer yields `needs_credentials`) in `apps/api/plane/tests/contract/app/test_dashboard_external_app.py`

### Implementation for User Story 4

- [X] T083 [P] [US4] Implement the strict encrypt/decrypt wrapper that raises instead of returning an empty string in `apps/api/plane/utils/dashboards/secrets.py` (research.md R7)
- [X] T084 [US4] Implement `fetch_metric(source, workspace)` as the single path for save, test and refresh (per-hop `pinned_fetch`, own redirect loop, header and URL rules, limits, value-path parser, failure recording) in `apps/api/plane/utils/dashboards/external.py` (research.md R7)
- [X] T085 [US4] Implement internal-source validation and the fetch-time effective allow-list with the separately enforced never-allowed set in `apps/api/plane/utils/dashboards/external.py`, validating entries per data-model.md `WorkspaceDashboardSettings.internal_sources` (research.md R8)
- [X] T086 [P] [US4] Add the *Test connection* / manual refresh throttles (per person and per workspace, research.md R7) in `apps/api/plane/throttles/dashboard.py`
- [X] T087 [US4] Add the external-source write and editor/viewer read serializers to `apps/api/plane/app/serializers/dashboard.py`, validating per data-model.md `DashboardExternalSource.url`, `DashboardExternalSource.header_name`, `DashboardExternalSource.value_path`, `DashboardExternalSource.unit` and `DashboardExternalSource.refresh_interval`; treating `DashboardExternalSource.header_value_encrypted` as write-only with the clear-on-host-change rule; exposing `DashboardExternalSource.last_error_status` and `DashboardExternalSource.last_error_excerpt` to editors only and `DashboardExternalSource.is_failing` to viewers
- [X] T088 [US4] Extend widget create/patch for type `external` (instance switch required, save-time validation by a real fetch, `config_version` bump, secret set/cleared recorded only as such, data-model.md `DashboardExternalSource.needs_credentials` cleared when a header value is saved) and the viewer `data/` shape in `apps/api/plane/app/views/dashboard/widget.py`
- [X] T089 [US4] Implement `POST external/test/` and `POST widgets/{wid}/refresh/` in `apps/api/plane/app/views/dashboard/external.py`, routed in `apps/api/plane/app/urls/dashboard.py` and exported from `apps/api/plane/app/views/__init__.py`
- [X] T090 [US4] Implement the refresh dispatcher and per-source task (maintaining data-model.md `DashboardExternalSource.last_value`, `DashboardExternalSource.last_success_at`, `DashboardExternalSource.last_attempt_at`, `DashboardExternalSource.next_refresh_at` and `DashboardExternalSource.history`) in `apps/api/plane/bgtasks/dashboard_external_task.py` and add its one-minute beat entry to `apps/api/plane/celery.py`
- [X] T091 [US4] Extend `duplicate/` to copy the external source, carrying the secret only when the caller has `edit` on the original and otherwise setting data-model.md `DashboardExternalSource.needs_credentials`, in `apps/api/plane/app/views/dashboard/base.py`
- [X] T092 [P] [US4] Add the external-metric renderer (value, unit, optional trend, generic failing/stale warning) to `packages/blocks/src/dashboards/external-widget.tsx`
- [X] T093 [P] [US4] Add test-connection and manual-refresh calls to `packages/services/src/dashboards/dashboards.service.ts`
- [X] T094 [US4] Build the external-metric form (address, header name, header value shown only as "saved", value path, unit, interval, *Test connection* result, "needs credentials" state, last error for editors, hidden when the instance switch is off) in `apps/web/components/dashboards/widget-editor/external-metric-form.tsx` and `apps/web/store/dashboards/widget.store.ts`
- [X] T095 [US4] Add the English strings for external metrics to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1 to 4 work independently (acceptance scenario 8 is exercised through the UI once US7's workspace settings page exists; until then it is covered by T080 with factory-set settings)

---

## Phase 7: User Story 5 - Scheduled digests (Priority: P2)

**Goal**: Owners and editors schedule email digests to workspace users and external addresses; every recipient gets the same snapshot, limited to what both the owner and the responsible person can open, with per-recipient unsubscribe.

**Independent Test**: Create a digest with one member and one external recipient, use *Send now*, and confirm both receive the same snapshot with working unsubscribe links (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T096 [P] [US5] Unit tests for next-run calculation (daily, weekly, monthly, daylight-saving gap and overlap, days 29 to 31 in shorter months, timezone validity) in `apps/api/plane/tests/unit/utils/test_dashboard_schedule.py`
- [X] T097 [P] [US5] Unit tests for widget PNG rendering (each widget type yields a valid image, light palette, empty data) in `apps/api/plane/tests/unit/utils/test_dashboard_render.py`
- [X] T098 [P] [US5] Unit tests for the dispatcher and send task (claimed once, snapshot scope is owner ∩ responsible with restricted-guest projects left out, identical body and attachments per recipient, inactive members skipped, unsubscribed stay unsubscribed after re-adding, each pause reason, run record written, markup in subject/title escaped, sender name applied) in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_digest_task.py`
- [X] T099 [P] [US5] Contract tests for digest CRUD (`409` at 5 digests, `400` for more than 20 external addresses / invalid address / non-active member / missing acknowledgement, caller becomes responsible on create, change and resume), `resume/`, `send-now/` (`429` beyond the limit, `409` when paused), `runs/`, and pause-state visibility in `apps/api/plane/tests/contract/app/test_dashboard_digests_app.py`
- [X] T100 [P] [US5] Contract tests for the unsubscribe endpoint (same `200` body for valid, repeated and invalid tokens; only that recipient stops; no session read; rate limit) in `apps/api/plane/tests/contract/space/test_dashboard_public_unsubscribe.py`

### Implementation for User Story 5

- [X] T101 [P] [US5] Implement next-run calculation with `zoneinfo` in `apps/api/plane/utils/dashboards/schedule.py`, producing data-model.md `DashboardDigest.next_run_at` from `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.time_of_day` and `DashboardDigest.timezone` (research.md R9)
- [X] T102 [P] [US5] Implement server-side PNG rendering of each widget type with Pillow and a fixed light palette in `apps/api/plane/utils/dashboards/render.py`
- [X] T103 [US5] Implement the snapshot scope (owner ∩ responsible, full visibility on both sides), the send gate with pause reasons per data-model.md `DashboardDigest.is_paused` and `DashboardDigest.pause_reason`, recipient resolution against `DashboardDigestUnsubscribe`, and signed unsubscribe tokens in `apps/api/plane/utils/dashboards/digest.py`
- [X] T104 [P] [US5] Create the digest email template (widget images, inline numbers, auto-escaped user text, per-recipient unsubscribe link) in `apps/api/templates/emails/dashboards/digest.html`
- [X] T105 [US5] Add the digest and digest-run serializers to `apps/api/plane/app/serializers/dashboard.py`, validating per data-model.md `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.time_of_day`, `DashboardDigest.timezone`, `DashboardDigest.external_emails` and `DashboardDigestRecipient.member`, and requiring `acknowledged_recipient_notice`
- [X] T106 [P] [US5] Add the *Send now* (per digest) and unsubscribe (per client address) throttles to `apps/api/plane/throttles/dashboard.py`
- [X] T107 [US5] Implement digest list/create/patch/delete (5-digest limit, data-model.md `DashboardDigest.responsible` set to the caller), `resume/`, `send-now/` and `runs/`, recording `digest_created`, `digest_updated` and `digest_deleted` activity with recipient changes, in `apps/api/plane/app/views/dashboard/digest.py`, routed in `apps/api/plane/app/urls/dashboard.py` and exported from `apps/api/plane/app/views/__init__.py`
- [X] T108 [US5] Implement the one-minute dispatcher (`select_for_update(skip_locked=True)`, advance `next_run_at`) and `send_dashboard_digest` (one email per recipient, CSV per table widget through `sanitize_csv_row`, `List-Unsubscribe` headers, workspace sender name, data-model.md `DashboardDigest.last_sent_at` and a `DashboardDigestRun` row with `DashboardDigestRun.trigger`, `DashboardDigestRun.triggered_by`, `DashboardDigestRun.recipient_count`, `DashboardDigestRun.status`, `DashboardDigestRun.started_at`, `DashboardDigestRun.finished_at`) in `apps/api/plane/bgtasks/dashboard_digest_task.py`, and add the beat entry to `apps/api/plane/celery.py`
- [X] T109 [US5] Implement `POST /api/public/dashboards/digests/unsubscribe/` (no authentication classes, generic response, writes data-model.md `DashboardDigestUnsubscribe.member` or `DashboardDigestUnsubscribe.email`) in `apps/api/plane/space/views/dashboard.py`, create `apps/api/plane/space/urls/dashboard.py`, and register both in `apps/api/plane/space/views/__init__.py` and `apps/api/plane/space/urls/__init__.py`
- [X] T110 [P] [US5] Create the public client with the unsubscribe call in `packages/services/src/dashboards/public-dashboards.service.ts`, exported from `packages/services/src/dashboards/index.ts`
- [X] T111 [US5] Build the unsubscribe page that reads the token from the URL fragment and posts it only on a button press in `apps/space/app/dashboards/unsubscribe/page.tsx` and add its route to `apps/space/app/routes.ts`
- [X] T112 [P] [US5] Add digest CRUD, resume, send-now and runs calls to `packages/services/src/dashboards/dashboards.service.ts`
- [X] T113 [US5] Implement the digest store in `apps/web/store/dashboards/digest.store.ts`, wired into `apps/web/store/dashboards/root.store.ts`
- [X] T114 [US5] Build the digest modal (schedule, timezone, subject, member picker, external addresses, the plain recipient notice with the external list to confirm, paused state and reason with *Resume*, *Send now*, recent runs) in `apps/web/components/dashboards/digest-modal.tsx`
- [X] T115 [US5] Add the English strings for digests and the unsubscribe page to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1 to 5 work independently

---

## Phase 8: User Story 6 - Public page and embeds (Priority: P3)

**Goal**: The owner or a workspace admin publishes a dashboard at a hard-to-guess address; owners and editors copy the link and an embed code; visitors see aggregated values only; turning access off or rotating the link kills the old link and every earlier embed code within a minute.

**Independent Test**: Turn on public access, open the public link and an embed while signed out and see charts and totals only; turn public access off and confirm both stop working within a minute (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T116 [P] [US6] Unit tests for embed codes (round trip, tampering, other dashboard, older generation, older than 365 days, malformed) in `apps/api/plane/tests/unit/utils/test_dashboard_embed_code.py`
- [X] T117 [P] [US6] Contract tests for public management (`manage` only for on/off/rotate, editor may read state and issue embed codes, `409` embed code while off, `403 public_dashboards_disabled`, new anchor on every enable and rotate, activity recorded without the code) in `apps/api/plane/tests/contract/app/test_dashboard_public_app.py`
- [X] T118 [P] [US6] Public payload scan: seed work-item titles, comments, emails, project names, widget filters, an external address, header name and value and an error excerpt, then assert none appear in any anchor or embed response body or header; also assert query parameters and request bodies change nothing, tables expose a row count only, required response headers are present and a session cookie is ignored, in `apps/api/plane/tests/contract/space/test_dashboard_public_payload.py` (SC-008)
- [X] T119 [P] [US6] Revocation tests, one per trigger (off, rotate, off-then-on, dashboard deleted, instance switch, workspace switch, feature switch, owner made guest or removed), each asserting the old link and earlier embed codes return the identical `404` with the gate cache in play, and that a deleted widget disappears, in `apps/api/plane/tests/contract/space/test_dashboard_public_revocation.py` (SC-009)
- [X] T120 [P] [US6] Contract tests for the embed endpoint (code accepted only in the `X-Dashboard-Embed` header, same payload as the anchor endpoint, rate limits `429`) in `apps/api/plane/tests/contract/space/test_dashboard_public_embed.py`
- [X] T121 [P] [US6] Anchor isolation tests: every existing `/api/public/anchor/{anchor}/…` endpoint family returns not found for a dashboard anchor, and the dashboard endpoints return not found for a project anchor, in `apps/api/plane/tests/contract/space/test_dashboard_public_anchor_isolation.py`
- [X] T122 [P] [US6] Vitest tests for the static public grid and read-only menu (only *View as table* and *Download PNG*, "not available" state) in `packages/blocks/src/dashboards/__tests__/public-dashboard.test.tsx`

### Implementation for User Story 6

- [X] T123 [US6] Implement enable/disable/rotate on the reused `DeployBoard` row (data-model.md `DeployBoard.entity_name` = `dashboard`, fresh anchor on every enable and rotate) with the increment of data-model.md `Dashboard.public_generation`, `public_gate` with its ≤ 30-second cache and explicit invalidation, embed-code sign/verify, and the from-scratch allow-listed public payload builder using the owner's scope and saved filters, in `apps/api/plane/utils/dashboards/public.py` (research.md R10 to R12)
- [X] T124 [US6] Implement `GET`/`POST`/`DELETE public/`, `POST public/rotate/` and `POST public/embed-code/`, recording `public_enabled`, `public_disabled`, `public_rotated` and `embed_issued` activity, in `apps/api/plane/app/views/dashboard/public.py`, routed in `apps/api/plane/app/urls/dashboard.py` and exported from `apps/api/plane/app/views/__init__.py`
- [X] T125 [US6] Invalidate the public gate from dashboard delete, ownership transfer and widget delete in `apps/api/plane/app/views/dashboard/base.py`, `apps/api/plane/app/views/dashboard/sharing.py` and `apps/api/plane/app/views/dashboard/widget.py`
- [X] T126 [P] [US6] Add the public throttles (per client address and per dashboard) to `apps/api/plane/throttles/dashboard.py`
- [X] T127 [US6] Implement `GET /api/public/dashboards/anchor/{anchor}/` and `GET /api/public/dashboards/embed/` (no authentication classes, gate on every request, identical `404`, response headers from contracts/public-api.md, throttled update of data-model.md `Dashboard.last_opened_at`) in `apps/api/plane/space/views/dashboard.py`, routed in `apps/api/plane/space/urls/dashboard.py` (create and register these files as described in T109 if they do not exist yet)
- [X] T128 [US6] Audit every `DeployBoard` lookup by anchor in `apps/api/plane/space/views/` (`asset.py`, `cycle.py`, `intake.py`, `issue.py`, `label.py`, `meta.py`, `module.py`, `project.py`, `state.py`) so that a board whose `entity_name` is `dashboard` is treated as not found
- [X] T129 [P] [US6] Add anchor and embed fetches to `packages/services/src/dashboards/public-dashboards.service.ts` (create and export the file if US5 has not), sending the embed code only in the `X-Dashboard-Embed` header and never with credentials
- [X] T130 [P] [US6] Implement the static CSS-grid public dashboard renderer with the read-only widget menu in `packages/blocks/src/dashboards/public-dashboard.tsx`
- [X] T131 [US6] Implement the public dashboard store (load, 5-minute re-request, "not available" state) in `apps/space/store/public-dashboard.store.ts`, registered in `apps/space/store/root.store.ts`
- [X] T132 [US6] Build the public page in `apps/space/app/dashboards/[anchor]/page.tsx` with shared view components in `apps/space/components/dashboards/`, keeping `X-Frame-Options: SAMEORIGIN`
- [X] T133 [US6] Build the embed page that reads the code from the URL fragment in `apps/space/app/dashboards/embed/page.tsx`, served without `X-Frame-Options` and with `Content-Security-Policy: frame-ancestors *` on this route only, and add the three dashboards routes to `apps/space/app/routes.ts`
- [X] T134 [P] [US6] Add public state, enable, disable, rotate and embed-code calls to `packages/services/src/dashboards/dashboards.service.ts`
- [X] T135 [US6] Build the public-access modal (on/off and *Rotate link* for `manage` only, copy link and embed snippet for editors, disabled-by-instance/workspace explanation) in `apps/web/components/dashboards/public-access-modal.tsx` and `apps/web/store/dashboards/dashboard.store.ts`
- [X] T136 [US6] Add the English strings for public access, embeds and the "not available" state to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1 to 6 work independently

---

## Phase 9: User Story 7 - Administration and rollout (Priority: P3)

**Goal**: Instance and workspace administrators control public dashboards, external metrics and internal sources, set the digest sender name, switch the feature per workspace and review activity.

**Independent Test**: Turn each control off and confirm the matching capability, including already-published dashboards, stops working (quickstart.md scenario 7).

### Tests for User Story 7 ⚠️

- [X] T137 [P] [US7] Contract tests for `PATCH dashboard-settings/` (workspace admin only, sender-name character set, `403` for internal sources when the instance has not enabled them, `400` outside permitted ranges or in the never-allowed set, permitted ranges visible to workspace admins only, `internal_sources_changed` recorded) in `apps/api/plane/tests/contract/app/test_dashboard_settings_app.py`
- [X] T138 [P] [US7] Contract tests for activity (per-dashboard list needs `view` or workspace admin, workspace list needs workspace admin, records survive dashboard deletion, every verb in data-model.md `DashboardActivity.verb` is produced by its action, no secret, embed code or unsubscribe link in any `detail`) in `apps/api/plane/tests/contract/app/test_dashboard_activity_app.py`
- [X] T139 [P] [US7] Contract tests for instance controls (range validation on write naming the offending entry, the three booleans in the instance info response without the ranges, and each switch turned off stopping creation, test, refresh, public enablement and digests with `feature_disabled`) in `apps/api/plane/tests/contract/app/test_dashboard_instance_app.py`

### Implementation for User Story 7

- [X] T140 [US7] Implement `PATCH dashboard-settings/` with validation per data-model.md `WorkspaceDashboardSettings.digest_sender_name`, `WorkspaceDashboardSettings.allow_public_dashboards` and `WorkspaceDashboardSettings.internal_sources` (using the range validators in `apps/api/plane/utils/dashboards/external.py`), public-gate invalidation and `internal_sources_changed` activity, in `apps/api/plane/app/views/dashboard/settings.py` and `apps/api/plane/app/serializers/dashboard.py`
- [X] T141 [P] [US7] Validate `DASHBOARD_INTERNAL_SOURCE_RANGES` on write and invalidate public gates when `ENABLE_PUBLIC_DASHBOARDS` changes in `apps/api/plane/license/api/views/configuration.py`
- [X] T142 [P] [US7] Add `is_public_dashboards_enabled`, `is_dashboard_external_metrics_enabled` and `is_dashboard_internal_sources_enabled` to the instance info `config` in `apps/api/plane/license/api/views/instance.py` and to the instance config type in `packages/types/src/instance/`
- [X] T143 [US7] Make the per-workspace switch in `apps/api/plane/license/api/views/workspace.py` invalidate public gates and pause that workspace's digests with `feature_disabled` when turned off, per data-model.md `WorkspaceDashboardSettings.is_enabled`
- [X] T144 [P] [US7] Implement the per-dashboard and per-workspace activity list endpoints with their serializer in `apps/api/plane/app/views/dashboard/activity.py` and `apps/api/plane/app/serializers/dashboard.py`, routed in `apps/api/plane/app/urls/dashboard.py` and exported from `apps/api/plane/app/views/__init__.py`
- [X] T145 [P] [US7] Create the instance client (configuration keys, per-workspace switch) in `packages/services/src/dashboards/instance-dashboards.service.ts`, exported from `packages/services/src/dashboards/index.ts`
- [X] T146 [P] [US7] Add settings update and activity calls to `packages/services/src/dashboards/dashboards.service.ts`
- [X] T147 [US7] Build the admin Dashboards page (public dashboards, external metrics, allow internal sources with permitted ranges, enabled-by-default) in `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`, add its route to `apps/admin/app/routes.ts` and its entry to `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [X] T148 [US7] Add the per-workspace Dashboards switch to the admin workspace list in `apps/admin/app/(all)/(dashboard)/workspace/page.tsx`
- [X] T149 [US7] Build the workspace settings page (digest sender name, allow public dashboards, internal sources shown only where permitted) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` and `apps/web/components/dashboards/settings-form.tsx`, with its route in `apps/web/app/routes/core.ts`, its entry in the workspace settings navigation and update actions in `apps/web/store/dashboards/settings.store.ts`
- [X] T150 [US7] Build the activity views (per dashboard and per workspace) on `@plane/blocks/activity` in `apps/web/components/dashboards/activity.tsx`
- [X] T151 [US7] Hide public-access and external-metric controls across the web app when the instance or workspace switches are off, using the instance config booleans, in `apps/web/components/dashboards/public-access-modal.tsx` and `apps/web/components/dashboards/widget-editor/`
- [X] T152 [US7] Add the English strings for workspace settings and activity to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: All user stories should now be independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Background preparation, measurements, translations and whole-feature validation

- [X] T153 [P] Unit tests for background preparation (only dashboards opened within 7 days, owner scope with saved filters plus at most 20 recently used scopes, `own:*` scopes never recorded, a prepared result served only on an exact scope-hash match, feature switch off skipped) in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_prepare_task.py`
- [X] T154 Record recently used scopes per widget (Redis sorted set, 7-day expiry) in `apps/api/plane/utils/dashboards/results.py` and implement the dispatcher and per-dashboard preparation task in `apps/api/plane/bgtasks/dashboard_prepare_task.py` with its 5-minute beat entry in `apps/api/plane/celery.py` (research.md R4, FR-057)
- [X] T155 Implement the OpenTelemetry counters and histograms and the weekly-viewers HyperLogLog in `apps/api/plane/utils/dashboards/telemetry.py` and call them from `apps/api/plane/utils/dashboards/results.py`, `apps/api/plane/utils/dashboards/external.py`, `apps/api/plane/bgtasks/dashboard_digest_task.py`, `apps/api/plane/bgtasks/dashboard_prepare_task.py`, `apps/api/plane/app/views/dashboard/base.py` and `apps/api/plane/space/views/dashboard.py` (research.md R15, FR-055)
- [X] T156 [P] Unit test asserting that request-logger output and telemetry attributes for the embed, unsubscribe, test-connection and widget-save routes contain no secret, embed code or unsubscribe token, in `apps/api/plane/tests/unit/middleware/test_dashboard_logging.py`
- [X] T157 Translate the `dashboards` namespace into every locale under `packages/i18n/src/locales/*/dashboards.json` using the `translate` skill and pass `pnpm --filter=@plane/i18n sync:check`
- [X] T158 [P] Confirm every new `.py`, `.ts` and `.tsx` file under `apps/api/plane`, `apps/web`, `apps/space`, `apps/admin` and `packages` carries the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- [X] T159 Run `pnpm fix` and `pnpm check`, and `pnpm turbo run test --filter=@plane/blocks --filter=@plane/services`, fixing everything reported in the files added by this feature
- [X] T160 Run the full backend suite and the migration lockfile test through `docker-compose-test.yml` as listed under "Automated checks" in `specs/001-workspace-dashboards/quickstart.md`, and `uv run ruff check .` in `apps/api`
- [X] T161 Measure SC-002 to SC-006 (dashboard open time under 300 concurrent openers, prepared-result hit rate, preparation time for 20,000 dashboards, embed display time, digest queue delay); if the hit rate falls short, compute additive measures per project and combine them in `apps/api/plane/utils/dashboards/results.py` rather than relaxing the cache key (plan.md Risks)
- [X] T162 Walk through scenarios 1 to 7 of `specs/001-workspace-dashboards/quickstart.md` against a local stack and fix any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 10)**: Depends on all desired user stories being complete; background preparation needs US1, telemetry call sites need US4 to US6

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. No dependency on other stories. Provides `scope.py`, `query.py`, `results.py`, the widget endpoints, the renderers and the dashboard page that later stories extend.
- **User Story 2 (P1)**: Needs US1 (dashboards and widgets must exist to be shared). Independently testable with dashboards built in US1.
- **User Story 3 (P2)**: Needs US1. Independent of US2 (owner-only works); the visibility of CSV for other roles is exercised once US2 is in.
- **User Story 4 (P2)**: Needs US1 (widget endpoints and editor). Independent of US2, US3, US5. Its duplicate extension applies only if US3 is present. Internal sources are configured through US7's settings endpoint; until then they are covered by unit tests with factories.
- **User Story 5 (P2)**: Needs US1. Editor-created digests and the responsible-person gate need US2. Independent of US3, US4, US6.
- **User Story 6 (P3)**: Needs US1 and the owner checks from the foundation; the "editor cannot enable" rule needs US2. Shares `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py` with US5's unsubscribe endpoint (whichever lands first creates the files).
- **User Story 7 (P3)**: Backend settings and activity endpoints need only the foundation; its switch-off effects are verifiable for whichever of US4, US5 and US6 are present.

```text
Setup ─▶ Foundational ─▶ US1 ─┬▶ US2 ─┬▶ US5
                              │       └▶ US6
                              ├▶ US3
                              ├▶ US4
                              └▶ US7 (settings/activity; switch effects per story present)
                                          └▶ Polish
```

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Utilities (`plane/utils/dashboards/*`) before serializers, serializers before views, views before URL routing
- Backend endpoints before the services client methods that call them, client and store before pages and components
- English strings last in each story; other locales in Polish
- Story complete before moving to next priority

### Parallel Opportunities

- Setup: everything after the `pillow` task is [P]
- Foundational: the five model tasks share one file and run in order; the `DeployBoard` choice, instance keys, activity helper, factories, instance switch endpoint, tests and the services client are [P] once the migration exists
- All test tasks within a story are [P] (one file each)
- Backend and frontend tracks of a story can run side by side once the contract is fixed, since the contract documents define the payloads
- `apps/api/plane/app/serializers/dashboard.py`, `apps/api/plane/app/urls/dashboard.py`, `packages/services/src/dashboards/dashboards.service.ts` and `packages/i18n/src/locales/en/dashboards.json` are touched by several stories: stories worked in parallel must merge these files carefully
- After US1 and US2: US3, US4, US5, US6 and US7 can be staffed in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract tests for dashboard CRUD in apps/api/plane/tests/contract/app/test_dashboard_crud_app.py"
Task: "Contract tests for widgets in apps/api/plane/tests/contract/app/test_dashboard_widgets_app.py"
Task: "Unit tests for visible_scope in apps/api/plane/tests/unit/utils/test_dashboard_scope.py"
Task: "Unit tests for the query engine in apps/api/plane/tests/unit/utils/test_dashboard_query.py"
Task: "Vitest tests for widget renderers in packages/blocks/src/dashboards/__tests__/widgets.test.tsx"
Task: "Vitest tests for the app client in packages/services/src/dashboards/__tests__/dashboards.service.test.ts"

# Then, in parallel, the backend scope module and the frontend pieces that need no backend code:
Task: "Implement visible_scope in apps/api/plane/utils/dashboards/scope.py"
Task: "Add dashboard and widget calls to packages/services/src/dashboards/dashboards.service.ts"
Task: "Implement the read-only renderers in packages/blocks/src/dashboards/"
```

## Parallel Example: User Story 2

```bash
Task: "Contract tests for sharing in apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py"
Task: "Contract tests for access in apps/api/plane/tests/contract/app/test_dashboard_access_app.py"
Task: "Visibility matrix in apps/api/plane/tests/contract/app/test_dashboard_visibility_matrix_app.py"
Task: "Payload unit tests in apps/api/plane/tests/unit/serializers/test_dashboard_payloads.py"
```

## Parallel Example: User Story 3

```bash
Task: "CSV contract tests in apps/api/plane/tests/contract/app/test_dashboard_csv_app.py"
Task: "Duplicate contract tests in apps/api/plane/tests/contract/app/test_dashboard_duplicate_app.py"
Task: "Download PNG and widget menu in packages/blocks/src/dashboards/widget-menu.tsx"
Task: "CSV and duplicate calls in packages/services/src/dashboards/dashboards.service.ts"
```

## Parallel Example: User Story 4

```bash
Task: "Guarded fetch tests in apps/api/plane/tests/unit/utils/test_dashboard_external_fetch.py"
Task: "Value-path tests in apps/api/plane/tests/unit/utils/test_dashboard_value_path.py"
Task: "Internal-source tests in apps/api/plane/tests/unit/utils/test_dashboard_internal_sources.py"
Task: "Strict secrets wrapper in apps/api/plane/utils/dashboards/secrets.py"
Task: "Throttles in apps/api/plane/throttles/dashboard.py"
Task: "External renderer in packages/blocks/src/dashboards/external-widget.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "Schedule tests in apps/api/plane/tests/unit/utils/test_dashboard_schedule.py"
Task: "Render tests in apps/api/plane/tests/unit/utils/test_dashboard_render.py"
Task: "Next-run calculation in apps/api/plane/utils/dashboards/schedule.py"
Task: "PNG rendering in apps/api/plane/utils/dashboards/render.py"
Task: "Digest email template in apps/api/templates/emails/dashboards/digest.html"
```

## Parallel Example: User Story 6

```bash
Task: "Embed code tests in apps/api/plane/tests/unit/utils/test_dashboard_embed_code.py"
Task: "Payload scan in apps/api/plane/tests/contract/space/test_dashboard_public_payload.py"
Task: "Revocation tests in apps/api/plane/tests/contract/space/test_dashboard_public_revocation.py"
Task: "Anchor isolation tests in apps/api/plane/tests/contract/space/test_dashboard_public_anchor_isolation.py"
Task: "Static public renderer in packages/blocks/src/dashboards/public-dashboard.tsx"
```

## Parallel Example: User Story 7

```bash
Task: "Settings contract tests in apps/api/plane/tests/contract/app/test_dashboard_settings_app.py"
Task: "Activity contract tests in apps/api/plane/tests/contract/app/test_dashboard_activity_app.py"
Task: "Instance range validation in apps/api/plane/license/api/views/configuration.py"
Task: "Instance info booleans in apps/api/plane/license/api/views/instance.py"
Task: "Activity endpoints in apps/api/plane/app/views/dashboard/activity.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 (enable the feature for the workspace through the instance endpoint first)
5. Demo if ready. Because US1 dashboards are private to their owner, nothing is exposed to other people yet

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → private dashboards from work data (MVP)
3. US2 → sharing with per-viewer visibility; the visibility matrix (SC-007) must pass before any wider exposure
4. US3 → present, download, duplicate
5. US4 → external metrics; the fetch destination matrix and secret tests (SC-010) must pass
6. US5 → digests
7. US6 → public page and embeds; the payload scan (SC-008), revocation (SC-009) and anchor-isolation tests must pass, and the existing-anchor audit must land in the same change
8. US7 → administration; then Polish (background preparation, measurements, translations, performance checks)

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. One backend and one frontend developer take US1, then US2
3. After US2: Developer A takes US4, Developer B takes US5, Developer C takes US3 then US7; US6 starts when US5 or its shared `space` files are settled
4. Shared files listed under Parallel Opportunities are merged story by story

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Every new `.py`, `.ts` and `.tsx` file needs the `COPYRIGHT.txt` header; PRs target `preview`
- Field constraints are defined once in data-model.md; tasks cite `Entity.field` instead of repeating them
- Invariants in plan.md ("Invariants every task must preserve") apply to every task; a task that touches `scope.py`, `access.py`, `external.py`, `secrets.py` or `public.py` re-runs that invariant's test set
- Never log or record external response bodies, secrets, embed codes or unsubscribe links
- Commit after each task or logical group; stop at any checkpoint to validate the story independently

### Decisions made during task generation

Nobody was available to answer questions, so these were decided here and should be reviewed:

- **Tests are included.** The specification does not ask for TDD, but `AGENTS.md` requires unit tests for every feature and plan.md names the test files and ties four test sets to SC-007 to SC-010.
- **Constitution.** `.specify/memory/constitution.md` is still the unfilled template, so, as in plan.md, the `AGENTS.md` rules are the gates.
- **All models and the single migration are foundational**, including tables first used by later stories, because plan.md calls for one `db` migration and the lockfile discourages several.
- **The feature switch API and `GET dashboard-settings/` are foundational** (nothing can be tried without enabling a workspace); the admin and workspace settings screens, `PATCH dashboard-settings/` and the activity endpoints stay in US7.
- **Internal-source validation and the fetch-time allow-list are built in US4**; the endpoint that lets a workspace admin edit the list is in US7. US4 acceptance scenario 8 is therefore covered by tests in US4 and through the UI after US7.
- **Background preparation (FR-057) and measurements (FR-055) are in the final phase** rather than under US7, because they cut across stories and are not needed to demonstrate any of them. Public pages and digests compute the owner's result on demand when no prepared result exists.
- **The duplicate rule for external secrets is implemented in US4**, not US3, so US3 does not depend on external metrics.
- **English strings are added story by story; all other locales are translated once in the final phase** with the `translate` skill, so `sync:check` is expected to pass only after that task.
- **Research items marked Review** (digest scope intersection, font coverage, who flips the feature switch, two new frontend dependencies, the 10,000-row CSV cap, rate-limit numbers) are implemented as recorded in research.md.

### Decisions made during implementation

Nobody was available to answer questions, so these were decided during `/speckit-implement` and should be reviewed:

- **T161 was measured at reduced scale, not under production load.** One process, sequential requests, 20,000 work items, a 12-widget dashboard, five people with three distinct scopes: a whole warm dashboard open (detail plus 12 data calls) took 337 ms median and 413 ms at the 95th percentile; the first open per scope took 0.3 to 2.3 s; preparing one dashboard (24 results) took 1.5 s; the public payload took 62 ms at the 95th percentile; 500 due digests were queued in 0.4 s. The 300-concurrent-opener run, the Monday-peak hit rate, the 20,000-dashboard preparation run and browser display time for embeds (SC-002 to SC-006 as worded) were not run and still need a load environment. Nothing measured called for the per-project additive fallback, so it was not built.
- **T162 was walked through at the API level only.** Every quickstart scenario is exercised by the contract tests against real Postgres and Redis; the three apps build and were checked for response headers, but no scenario was clicked through in a browser against a running stack, and no email was sent through a real SMTP server.
- **T160 was run locally with `uv run pytest`** against throwaway Postgres 15, Valkey and RabbitMQ containers rather than through `docker-compose-test.yml`: 4,952 tests passed, including the migration lockfile test; `ruff check .` passed.
- **A copy made by someone without `edit` carries no source address.** FR-008 only withholds the secret, but acceptance scenario 2.10 says viewers get no external-source address, and the copy's owner sees the editor shape. Such a copy keeps the external widget with a blank address, header name and value path, is never fetched, and has to be pointed at a source again.
- **Saving an external widget counts against the FR-030 rate limits**, because a save fetches the source; otherwise saving would be an unlimited probe.
- **Never-allowed destinations were widened** to the Azure, Alibaba and Oracle metadata addresses and to NAT64, 6to4, Teredo and IPv4-compatible IPv6 forms. `168.63.129.16` was added to the shared block list in `plane/utils/ip_address.py`, which also applies to webhooks and link unfurling. `100.64.0.0/10` and `192.0.0.0/24` can no longer be permitted as whole instance ranges.
- **A response that echoes the secret header has it redacted** before the *Test connection* excerpt or stored error excerpt is cut.
- **A fetch that fails for a reason other than a refused destination still saves the widget** and records it as failing; only refused destinations block the save.
- **One-click unsubscribe carries the token in the query string of the API URL** (mail clients post to the link as given); the request logger drops the query string for every public dashboards path. Django's own `django.request` records for 4xx responses still hold the request object; no configured handler prints it.
- **Unsubscribe always answers `200`** with the same body, including for malformed bodies, and the public endpoints always answer in JSON whatever the visitor asks for.
- **A member who unsubscribed is also skipped when listed again as an external address.**
- **Public access stops on the next request when the owner stops being an active admin or member**, not after the 30-second gate cache.
- **Public series carry labels and values only** (no segment keys), an email address used as a display name is masked in public labels, and the public `logo_props` is cut down to the emoji or icon fields.
- **An owner who has become a guest is view-only** but can still read the digest list to see why digests are paused.
- **State grouping is by state name**, so same-named states across projects form one segment.
- **Table widget rows carry every allowed column**; the widget's `columns` setting says which to show.
- **`GET dashboard-settings/` reports the workspace's own `allow_public_dashboards` value**; the instance switch is reported separately in the instance configuration.
- **The duplicate activity record is written on the copy**, with the source dashboard's id and name in its detail.
- **Digest sender names accept ASCII letters, digits, spaces and `.-_&'` only.**
- **Frontend.** The Dashboards sidebar entry is shown to guests too (they can open dashboards shared with them) once the feature is on; create and duplicate are offered to admins and members only. Layout is saved on each drag or resize stop. Pickers are plain multi-selects without search. The widget editor offers date presets but not a custom range or the trend option. `apps/web`, `apps/space` and `apps/admin` have no test runner, so frontend tests cover `@plane/services` and `@plane/blocks` only.
- **Dependencies pinned**: `pillow==13.0.0`, `react-grid-layout` 2.4.0 and `html-to-image` 1.11.13 (the last long-lived 1.x; 2.x was days old).
- **Translations are machine-produced** for all 21 locales and have had no native review.
