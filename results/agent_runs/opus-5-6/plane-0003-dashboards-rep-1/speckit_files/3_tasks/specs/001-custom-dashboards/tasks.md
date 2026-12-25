---

description: "Task list for Custom Workspace Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-custom-dashboards/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for all features, and the plan requires an automated test for each risk control. Within a story, write the tests first and check that they fail.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the neighbouring [P] tasks (different files, no dependency on unfinished tasks)
- **[Story]**: The user story the task belongs to
- "Per data-model.md: `Entity.field`" means the field's rules are defined there and are not repeated here

## Path and Naming Conventions

- Backend: `apps/api/plane/`. Web: `apps/web/`. Public pages: `apps/space/`. Instance admin: `apps/admin/`. Rendering: `apps/live/`. Shared code: `packages/`.
- Backend test files are named `test_dashboard_*.py`, so `pytest -k dashboard` runs them all.
- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- `apps/web` and `apps/space` have no test runner. Put logic worth testing in `packages/utils/src/dashboards/`.
- Interface text goes in `packages/i18n/src/locales/<lang>/dashboard.json` for all 22 languages, using the `translate` skill.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, dependencies and names the feature needs

- [ ] T001 Add `DASHBOARDS_DEFAULT_ENABLED` (on), `DASHBOARD_TASK_QUEUE` (default: the existing queue), `DASHBOARD_WARM_SCOPES` (3) and `LIVE_SERVER_SECRET_KEY` to `apps/api/plane/settings/common.py`, and document them in `apps/api/.env.example`
- [ ] T002 [P] Add `react-grid-layout` to the catalog in `pnpm-workspace.yaml`, reference it as `catalog:` in `apps/web/package.json`, and update `pnpm-lock.yaml` with `pnpm install`
- [ ] T003 [P] Add the catalog's Vitest with a `test` script to `packages/utils/package.json` and create `packages/utils/vitest.config.ts`
- [ ] T004 [P] Remove the old home-dashboard code. Search for remaining uses first and keep anything still imported: `apps/web/store/dashboard.store.ts`, `apps/web/hooks/store/use-dashboard.ts`, `apps/web/services/dashboard.service.ts`, their entries in `apps/web/store/root.store.ts`, `packages/services/src/dashboard/` and the old types in `packages/types/src/dashboard.ts`
- [ ] T005 [P] Reserve the workspace slugs `dashboards`, `embed` and `digests` in `apps/api/plane/utils/constants.py` and in `RESTRICTED_URLS` in `packages/constants/src/workspace.ts`
- [ ] T006 [P] Register the `dashboard` namespace in `packages/i18n/src/constants/namespaces.ts` and create `dashboard.json` with the shared strings (feature name, error codes from `contracts/app-api.md`) in every folder of `packages/i18n/src/locales/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, access rules and data scope that every story relies on, then the outputs shared by the later stories

### 2A. Blocks all user stories

- [ ] T007 Create `Dashboard`, `DashboardCollaborator` and `DashboardWidget` in `apps/api/plane/db/models/dashboard.py` with their constraints. Per data-model.md: `Dashboard.workspace`, `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `Dashboard.owner`, `Dashboard.access`, `Dashboard.filters`, `Dashboard.version`, `Dashboard.last_opened_at`, `Dashboard.owner_notice_sent_at`, `DashboardCollaborator.dashboard`, `DashboardCollaborator.user`, `DashboardCollaborator.role`, `DashboardWidget.dashboard`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h`, `DashboardWidget.project_ids`, `DashboardWidget.config`, `DashboardWidget.version`, `DashboardWidget.config_version`
- [ ] T008 Add `DashboardExternalSource` to `apps/api/plane/db/models/dashboard.py`. Per data-model.md: `DashboardExternalSource.url`, `DashboardExternalSource.header_name`, `DashboardExternalSource.header_value_encrypted`, `DashboardExternalSource.header_origin`, `DashboardExternalSource.value_path`, `DashboardExternalSource.unit`, `DashboardExternalSource.show_trend`, `DashboardExternalSource.interval_minutes`, `DashboardExternalSource.next_refresh_at`, `DashboardExternalSource.last_value`, `DashboardExternalSource.last_success_at`, `DashboardExternalSource.history`, `DashboardExternalSource.last_error_code`, `DashboardExternalSource.last_error_status`, `DashboardExternalSource.last_error_excerpt`, `DashboardExternalSource.last_error_at`
- [ ] T009 Add the four digest models to `apps/api/plane/db/models/dashboard.py`. Per data-model.md: `DashboardDigest.dashboard`, `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.local_time`, `DashboardDigest.timezone`, `DashboardDigest.next_run_at`, `DashboardDigest.paused_reason`, `DashboardDigest.last_sent_at`, `DashboardDigestRecipient.digest`, `DashboardDigestRecipient.user`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.is_active`, `DashboardDigestRecipient.unsubscribed_at`, `DashboardDigestRecipient.token`, `DashboardDigestRun.digest`, `DashboardDigestRun.trigger`, `DashboardDigestRun.scheduled_for`, `DashboardDigestRun.triggered_by`, `DashboardDigestRun.status`, `DashboardDigestRun.recipient_count`, `DashboardDigestRun.started_at`, `DashboardDigestRun.finished_at`, `DashboardDigestDelivery.run`, `DashboardDigestDelivery.recipient`, `DashboardDigestDelivery.status`, `DashboardDigestDelivery.attempts`, `DashboardDigestDelivery.sent_at`, `DashboardDigestDelivery.error_code`
- [ ] T010 Add the share, settings and supporting models to `apps/api/plane/db/models/dashboard.py`, export all dashboard models from `apps/api/plane/db/models/__init__.py`, and add `DASHBOARDS` to `UserPreferenceKeys` in `apps/api/plane/db/models/workspace.py`. Per data-model.md: `DashboardPublicShare.dashboard`, `DashboardPublicShare.token`, `DashboardPublicShare.issued_for`, `DashboardPublicShare.is_active`, `DashboardPublicShare.revoked_at`, `DashboardPublicShare.revoked_reason`, `WorkspaceDashboardSettings.is_enabled`, `WorkspaceDashboardSettings.allow_public_dashboards`, `WorkspaceDashboardSettings.digest_sender_name`, `WorkspaceDashboardSettings.internal_sources`, `DashboardVisit.dashboard`, `DashboardVisit.user`, `DashboardVisit.last_viewed_at`, `DashboardActivity.workspace`, `DashboardActivity.dashboard_ref`, `DashboardActivity.dashboard_name`, `DashboardActivity.actor`, `DashboardActivity.verb`, `DashboardActivity.metadata`, `DashboardMetricDaily.date`, `DashboardMetricDaily.metric`, `DashboardMetricDaily.count`, `DashboardMetricDaily.sum`
- [ ] T011 Generate `apps/api/plane/db/migrations/0126_dashboards.py` with `uv run python manage.py makemigrations db -n dashboards`, together with the rewritten `apps/api/migrations_lockfile.txt` (depends on T007 to T010)
- [ ] T012 Create the five people and two projects from `quickstart.md`, plus dashboard factories, in `apps/api/plane/tests/conftest_dashboards.py`, and import them in `apps/api/plane/tests/conftest.py` as `conftest_external.py` is
- [ ] T013 [P] Test uniqueness, check constraints and the one-active-share rule in `apps/api/plane/tests/unit/models/test_dashboard_models.py`
- [ ] T014 [P] Test `DataScope` in `apps/api/plane/tests/unit/utils/test_dashboard_scope.py`: restricted guests, removed and inactive members, archived projects, equal and different fingerprints, and coverage, including two restricted guests who do not cover each other (FR-013, FR-014, FR-016)
- [ ] T015 [P] Test every row of the data-model "Effective role" table and the spec's access matrix in `apps/api/plane/tests/unit/utils/test_dashboard_permissions.py` (FR-004)
- [ ] T016 [P] Test that every dashboard route declares a capability, by walking Django's resolver as `test_routed_action_authorization.py` does, in `apps/api/plane/tests/unit/views/test_dashboard_route_capabilities.py`
- [ ] T017 Implement `scope_for`, the fingerprint and the coverage rule from research §2 in `apps/api/plane/utils/dashboards/scope.py`, reading memberships from the primary database (FR-008, FR-013)
- [ ] T018 Add `ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_DASHBOARD_EXTERNAL_METRICS` and `DASHBOARD_PERMITTED_INTERNAL_RANGES` to `apps/api/plane/utils/instance_config_variables/core.py`, and create `apps/api/plane/utils/dashboards/features.py` to answer whether the feature, public dashboards and external metrics are on for a workspace (FR-060, FR-062)
- [ ] T019 Implement the effective role, owner eligibility and the capability check, with the 404 and 403 rules of `contracts/app-api.md`, in `apps/api/plane/app/permissions/dashboard.py` (depends on T017, T018)
- [ ] T020 Create the base view in `apps/api/plane/app/views/dashboard/base.py`: feature check, loading by workspace and dashboard, required capability, stable error codes and `no-store`. Create `apps/api/plane/app/urls/dashboard.py` and include it in `apps/api/plane/app/urls/__init__.py` (FR-006)
- [ ] T021 Implement the activity recorder in `apps/api/plane/utils/dashboards/activity.py`, refusing secrets, tokens and external addresses in `DashboardActivity.metadata` as defined in data-model.md (FR-064)
- [ ] T022 Add `PATCH /api/instances/workspaces/{id}/dashboards/` for `is_enabled` in `apps/api/plane/license/api/views/workspace.py` and `apps/api/plane/license/urls.py`, with tests in `apps/api/plane/tests/contract/app/test_dashboard_instance_switch_app.py` (FR-062)
- [ ] T023 [P] Define the types for every payload in `contracts/` in `packages/types/src/dashboard.ts`, and the limits, supported combinations and access modes in `packages/constants/src/dashboard-widgets.ts`, exported from `packages/constants/src/index.ts`

**Checkpoint**: User Stories 1 and 2 can begin. 2B can run at the same time.

### 2B. Shared outputs: blocks User Stories 3 to 6, not 1 and 2

- [ ] T024 [P] Test the renderer in `packages/utils/src/dashboards/__tests__/svg.test.ts`: every widget type including `external` and donut, every status, escaping of hostile text, and no links, scripts or external references
- [ ] T025 Implement the SVG chart renderer from research §6 in `packages/utils/src/dashboards/svg.ts`, with number and date formatting in `packages/utils/src/dashboards/format.ts`, exported from `packages/utils/src/index.ts` (depends on T003, T023)
- [ ] T026 [P] Test that parallel requests cannot pass a limit, and that public, embed and unsubscribe tokens are redacted from both log fields, in `apps/api/plane/tests/unit/middleware/test_dashboard_limits_and_logging.py`
- [ ] T027 [P] Implement atomic Redis counters and the throttle classes for public links, invalid tokens and unsubscribe in `apps/api/plane/throttles/dashboard.py`, with rates from `contracts/public-api.md`
- [ ] T028 [P] Redact the token segment of the three public prefixes in `apps/api/plane/middleware/logger.py`; existing tests stay unmodified (FR-048)
- [ ] T029 [P] Implement the emails for a missing owner, an external recipient added by an editor, and public access turned on by an admin in `apps/api/plane/bgtasks/dashboard_notice_task.py`, with templates in `apps/api/templates/emails/dashboards/`
- [ ] T030 [P] Move `InstanceProvider` out of `apps/space/app/providers.tsx` into a layout route in `apps/space/app/routes.ts` that wraps the existing pages only, and add shared response headers for the new routes in `apps/space/lib/dashboard-headers.ts`. Check that existing published boards still load
- [ ] T031 Implement `GET, PATCH dashboard-settings/` for `allow_public_dashboards` and `digest_sender_name` in `apps/api/plane/app/views/dashboard/settings.py` and `apps/api/plane/app/serializers/dashboard.py`, with tests in `apps/api/plane/tests/contract/app/test_dashboard_settings_app.py`. Per data-model.md: `WorkspaceDashboardSettings.allow_public_dashboards`, `WorkspaceDashboardSettings.digest_sender_name` (FR-061)
- [ ] T032 Add the workspace settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx`, its route in `apps/web/app/routes/core.ts`, and the tab in `packages/types/src/settings.ts`, `packages/constants/src/settings/workspace.ts` and `apps/web/components/settings/workspace/sidebar/item-icon.tsx` (depends on T031)
- [ ] T033 Expose only the two switches in `GET /api/instances/` in `apps/api/plane/license/api/views/instance.py`, and extend `apps/api/plane/tests/contract/app/test_dashboard_instance_switch_app.py` to check that the permitted ranges never appear there (FR-060)
- [ ] T034 Add the admin page with the two instance switches and the per-workspace switch in `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`, its route in `apps/admin/app/routes.ts`, and its menu item (depends on T022, T033)

**Checkpoint**: Shared outputs are ready for digests, public pages, external metrics and exports

---

## Phase 3: User Story 1 - Build a dashboard and view it safely (Priority: P1) 🎯 MVP

**Goal**: A member builds a dashboard from Plane data on a grid, and everyone who opens it sees figures computed only from work they may see.

**Independent Test**: Run quickstart scenario 1. The sharing interface arrives with User Story 2, so set `Dashboard.access` to Workspace through the test factory or Django shell.

### Tests for User Story 1

- [ ] T035 [P] [US1] Test widget settings, filter validation and every cell of the "Supported combinations" table in `apps/api/plane/tests/unit/utils/test_dashboard_config.py` (FR-012)
- [ ] T036 [P] [US1] Test the query builder in `apps/api/plane/tests/unit/utils/test_dashboard_query.py`: items with several labels and assignees, mixed estimates, cycle progress, workspace-timezone buckets, top 50 plus "Other", deleted or archived references, and the guest rule
- [ ] T037 [P] [US1] Test stored results in `apps/api/plane/tests/unit/utils/test_dashboard_results.py`: key parts, expiry, single flight, a changed `config_version`, and that widening or narrowing access never reuses a result (FR-014, FR-022)
- [ ] T038 [P] [US1] Test the dashboard, widget and layout endpoints in `apps/api/plane/tests/contract/app/test_dashboard_crud_app.py`: guest refusal, unknown fields refused, 24 widgets under parallel requests, stale versions, and widgets addressed through the wrong dashboard or workspace (FR-001, FR-005, FR-006, FR-009)
- [ ] T039 [P] [US1] Test visibility in `apps/api/plane/tests/contract/app/test_dashboard_visibility_app.py`: open as owner, then at once as each other person, comparing figures, rows, drill-in and CSV; then remove a membership and repeat (SC-007)
- [ ] T040 [P] [US1] Test the CSV columns, formula neutralisation, personal filters and the 10,000-row notice in `apps/api/plane/tests/contract/app/test_dashboard_export_app.py` (FR-019, FR-020)
- [ ] T041 [P] [US1] Test layout packing, keyboard move and resize, refetch timing and personal filter merging in `packages/utils/src/dashboards/__tests__/layout.test.ts` and `packages/utils/src/dashboards/__tests__/filters.test.ts`

### Implementation for User Story 1

- [ ] T042 [US1] Implement widget settings and dashboard filter validation in `apps/api/plane/utils/dashboards/config.py`, refusing the `external` type until User Story 5. Per data-model.md: `Dashboard.filters`, `DashboardWidget.type`, `DashboardWidget.config`, `DashboardWidget.project_ids`
- [ ] T043 [US1] Implement the single query builder for totals, rows, row count, drill-in and export in `apps/api/plane/utils/dashboards/query.py`, following research §4 and requiring a `DataScope` in every function (depends on T042)
- [ ] T044 [US1] Implement stored results and the result payload with its statuses in `apps/api/plane/utils/dashboards/results.py`, following research §3 (depends on T043)
- [ ] T045 [US1] Implement the write serializers and separate read serializers for owner or editor and for viewers in `apps/api/plane/app/serializers/dashboard.py`, following the payload table in `contracts/app-api.md`. Per data-model.md: `Dashboard.name`, `Dashboard.description`, `Dashboard.logo_props`, `DashboardWidget.title`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h` (FR-017)
- [ ] T046 [US1] Implement listing, creating, reading, updating and deleting dashboards in `apps/api/plane/app/views/dashboard/base.py`, including hourly `last_opened_at` and visit records and activity for creation and deletion. A new dashboard is private (FR-001, FR-002)
- [ ] T047 [US1] Implement the widget, layout, available-projects and filter-options endpoints in `apps/api/plane/app/views/dashboard/widget.py`, counting widgets under the dashboard lock and enforcing the project rule on save (FR-009, FR-015)
- [ ] T048 [US1] Implement the results, single result, drill-in and streamed CSV endpoints in `apps/api/plane/app/views/dashboard/result.py`, always with the caller's scope (FR-010, FR-019, FR-021)
- [ ] T049 [US1] Route all endpoints of this story in `apps/api/plane/app/urls/dashboard.py` and export the views from `apps/api/plane/app/views/__init__.py` (depends on T046, T047, T048)
- [ ] T050 [P] [US1] Implement layout, refetch timing and personal filter helpers in `packages/utils/src/dashboards/layout.ts` and `packages/utils/src/dashboards/filters.ts`
- [ ] T051 [P] [US1] Add an optional item-click callback to the bar and pie charts in `packages/blocks/src/charts/bar-chart/root.tsx` and `packages/blocks/src/charts/pie-chart/root.tsx`, with a test in `packages/blocks/src/__tests__/chart-item-click.test.tsx`
- [ ] T052 [P] [US1] Add this story's strings to `packages/i18n/src/locales/*/dashboard.json`
- [ ] T053 [US1] Create the service, MobX store and hook in `apps/web/services/dashboard.service.ts`, `apps/web/store/dashboard.store.ts` and `apps/web/hooks/store/use-dashboard.ts`, and register the store in `apps/web/store/root.store.ts`
- [ ] T054 [US1] Add the "Dashboards" item for all roles in `packages/constants/src/workspace.ts` and its icon in `apps/web/components/workspace/sidebar/helper.tsx`, hidden when the list endpoint reports the feature off (FR-063)
- [ ] T055 [US1] Add the list and detail pages in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/` and their routes in `apps/web/app/routes/core.ts`, with create, edit and delete dialogs in `apps/web/components/dashboards/`
- [ ] T056 [US1] Build the 12-column grid with drag, resize and keyboard alternatives in `apps/web/components/dashboards/grid/root.tsx` (depends on T002, T050)
- [ ] T057 [US1] Build the five widget types, all result states, computation time and *View as table* in `apps/web/components/dashboards/widgets/` (FR-011, FR-018, FR-022)
- [ ] T058 [US1] Build the widget editor with project, measure, grouping, filter and column choices in `apps/web/components/dashboards/editor/root.tsx`, offering only supported combinations
- [ ] T059 [US1] Build the filter bar in `apps/web/components/dashboards/filters/root.tsx`, keeping personal changes apart from the saved filters and offering *Save* only to the owner and editors (FR-010)
- [ ] T060 [US1] Build the drill-in side panel and *Download CSV* with its truncation notice in `apps/web/components/dashboards/drill-in/root.tsx` (FR-019, FR-021)

**Checkpoint**: A dashboard can be built and viewed with correct figures for every kind of person

---

## Phase 4: User Story 2 - Share and co-edit with colleagues (Priority: P1)

**Goal**: The owner decides who opens and edits a dashboard. Editors gain no access to data they could not already see.

**Independent Test**: Run quickstart scenario 2, checking each role in the access matrix.

### Tests for User Story 2

- [ ] T061 [P] [US2] Test the three sharing modes, collaborator rules, identical 404 responses, the admin list and removal on the next request in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py` (FR-002, FR-003, FR-006 to FR-008)
- [ ] T062 [P] [US2] Test the coverage rule in `apps/api/plane/tests/contract/app/test_dashboard_editor_coverage_app.py`: project picker, saving a hidden project, `data_locked`, `403 hidden_data` for data settings and saved filters, and permitted move, resize, retitle and removal (FR-015, FR-016)
- [ ] T063 [P] [US2] Test transfer, the owner sweep and activity visibility in `apps/api/plane/tests/contract/app/test_dashboard_transfer_app.py`, including a former owner who is invited back (FR-059, FR-064)

### Implementation for User Story 2

- [ ] T064 [US2] Implement sharing and transfer in `apps/api/plane/app/views/dashboard/sharing.py`. Transfer changes the owner, revokes the public share, pauses digests and records activity in one transaction. Per data-model.md: `Dashboard.access`, `Dashboard.owner`, `DashboardCollaborator.role`
- [ ] T065 [US2] Apply the coverage rule to widget changes in `apps/api/plane/app/views/dashboard/widget.py`, to saved filters in `apps/api/plane/app/views/dashboard/base.py`, and to `data_locked` and `hidden_project_count` in `apps/api/plane/app/serializers/dashboard.py` (FR-016, FR-017)
- [ ] T066 [US2] Implement the administration list and both activity endpoints in `apps/api/plane/app/views/dashboard/sharing.py`, without widgets or data (FR-007, FR-064)
- [ ] T067 [US2] Implement the owner sweep in `apps/api/plane/bgtasks/dashboard_refresh_task.py` and schedule it every 5 minutes in `apps/api/plane/celery.py` and `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`: revoke the share, pause digests and notify admins once. It calls the notice from T029. Per data-model.md: `Dashboard.owner_notice_sent_at`, `DashboardPublicShare.revoked_reason`, `DashboardDigest.paused_reason`
- [ ] T068 [US2] Route the sharing, transfer, administration and activity endpoints in `apps/api/plane/app/urls/dashboard.py`
- [ ] T069 [P] [US2] Add this story's strings to `packages/i18n/src/locales/*/dashboard.json`
- [ ] T070 [US2] Build the sharing dialog with collaborators and transfer in `apps/web/components/dashboards/sharing/root.tsx`
- [ ] T071 [US2] Add the administration list with its actions to `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` for workspace admins, and an activity panel in `apps/web/components/dashboards/activity/root.tsx`
- [ ] T072 [US2] Handle version conflicts and locked widgets in `apps/web/store/dashboard.store.ts` and `apps/web/components/dashboards/editor/root.tsx`: keep both changes to different widgets, and tell the later saver of the same widget that it changed

**Checkpoint**: Dashboards can be shared and co-edited safely. This is the first release candidate.

---

## Phase 5: User Story 3 - Send scheduled digests (Priority: P2)

**Goal**: Owners and editors schedule an email snapshot that reaches each recipient exactly once.

**Independent Test**: Run quickstart scenario 3 against a local mail catcher.

### Tests for User Story 3

- [ ] T073 [P] [US3] Test next-run calculation in `apps/api/plane/tests/unit/utils/test_dashboard_schedule.py`: skipped and repeated local times, short months and weekly days
- [ ] T074 [P] [US3] Test the digest endpoints in `apps/api/plane/tests/contract/app/test_dashboard_digests_app.py`: the limits of 5 digests and 20 addresses under parallel requests, confirmation, `403 owner_required`, 5 manual sends per hour, and tokens never returned (FR-038, FR-041 to FR-043)
- [ ] T075 [P] [US3] Test sending in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_digest_task.py`: overlapping workers, retries, uncertain outcomes, late runs, owner access at send time, duplicate addresses, one address per message, header injection, HTML escaping and missing images (FR-039, FR-040, FR-044, FR-046)
- [ ] T076 [P] [US3] Test unsubscribing in `apps/api/plane/tests/contract/app/test_dashboard_unsubscribe_app.py`: `GET` changes nothing, re-adding keeps the exclusion, opting back in works, and both calls work while the feature is off (FR-045)
- [ ] T077 [P] [US3] Test the request schema, secret key and PNG output in `apps/live/tests/controllers/widget-image.test.ts`

### Implementation for User Story 3

- [ ] T078 [P] [US3] Implement the next-run function in `apps/api/plane/utils/dashboards/schedule.py`. Per data-model.md: `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.local_time`, `DashboardDigest.timezone`, `DashboardDigest.next_run_at`
- [ ] T079 [P] [US3] Implement `POST render-widget` in `apps/live/src/controllers/widget-image.controller.ts` with its Zod schema in `apps/live/src/schema/widget-image.ts`, and register it in `apps/live/src/controllers/index.ts`, following `contracts/external-metrics.md` (depends on T025)
- [ ] T080 [P] [US3] Install `fontconfig` and Noto fonts including CJK in `apps/live/Dockerfile.live` and `deployments/aio/community/Dockerfile`
- [ ] T081 [US3] Implement the digest and recipient serializers in `apps/api/plane/app/serializers/dashboard.py`. Per data-model.md: `DashboardDigest.subject`, `DashboardDigestRecipient.user`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.is_active`, `DashboardDigestRecipient.unsubscribed_at`
- [ ] T082 [US3] Implement the digest endpoints, recipient preview and *Send now* in `apps/api/plane/app/views/dashboard/digest.py`, routed in `apps/api/plane/app/urls/dashboard.py`. Email the owner when an editor adds an external address (FR-038, FR-041 to FR-043)
- [ ] T083 [US3] Implement claiming, the snapshot, image fetching and per-recipient delivery in `apps/api/plane/bgtasks/dashboard_digest_task.py`, following research §9 and the state diagrams in data-model.md. Per data-model.md: `DashboardDigestRun.status`, `DashboardDigestRun.recipient_count`, `DashboardDigestDelivery.status`, `DashboardDigestDelivery.attempts` (FR-039, FR-040, FR-044, FR-046, FR-065)
- [ ] T084 [US3] Create the light-mode digest email with images, figures as text and the unsubscribe link in `apps/api/templates/emails/dashboards/digest.html`, with CSV attachments built through `apps/api/plane/utils/csv_utils.py` (FR-020, FR-039)
- [ ] T085 [US3] Schedule digests every minute and the 30-day delivery clean-up daily in `apps/api/plane/celery.py` and `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`
- [ ] T086 [US3] Implement the subscription endpoints in `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py`, included in `apps/api/plane/space/urls/__init__.py`. Per data-model.md: `DashboardDigestRecipient.token`, `DashboardDigestRecipient.unsubscribed_at`
- [ ] T087 [US3] Add the unsubscribe page with its confirming button in `apps/space/app/digests/unsubscribe/[token]/page.tsx`, routed in `apps/space/app/routes.ts` outside the instance layout (depends on T030)
- [ ] T088 [P] [US3] Add this story's strings to `packages/i18n/src/locales/*/dashboard.json`
- [ ] T089 [US3] Build the digest list, schedule form and confirmation in `apps/web/components/dashboards/digests/root.tsx`. The confirmation lists all recipients and says they see everything the owner can see (FR-042)
- [ ] T090 [US3] Set `LIVE_BASE_URL` and `LIVE_SERVER_SECRET_KEY` for the API and workers in `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env`, `deployments/aio/community/variables.env` and `deployments/aio/community/start.sh`

**Checkpoint**: Digests arrive once, on time and with the same content for everyone

---

## Phase 6: User Story 4 - Publish and embed a dashboard, and take it back (Priority: P2)

**Goal**: Visitors see charts and totals through a link or embed, and access ends everywhere when it is turned off.

**Independent Test**: Run quickstart scenario 4 signed out, inspecting every network response.

### Tests for User Story 4

- [ ] T091 [P] [US4] Test the exact key set, email masking, that rows are never loaded, refused query parameters, and refused methods and routes in `apps/api/plane/tests/contract/app/test_dashboard_public_payload_app.py` (FR-049 to FR-052, SC-008)
- [ ] T092 [P] [US4] Test that each unmet "Servable" condition in data-model.md gives the same 404 for link and embed, that old links and codes never revive, and that codes expire, in `apps/api/plane/tests/contract/app/test_dashboard_public_state_app.py` (FR-053 to FR-055, SC-009)
- [ ] T093 [P] [US4] Test turning on, off, rotating, link and embed creation for each role, confirmation and the owner's email in `apps/api/plane/tests/contract/app/test_dashboard_public_management_app.py` (FR-047, FR-048)

### Implementation for User Story 4

- [ ] T094 [US4] Implement issuing, rotating, revoking and the single servable query, and signing and checking embed codes, in `apps/api/plane/utils/dashboards/sharing.py`. Per data-model.md: `DashboardPublicShare.token`, `DashboardPublicShare.issued_for`, `DashboardPublicShare.is_active`, `DashboardPublicShare.revoked_reason`
- [ ] T095 [US4] Implement the public access and embed endpoints in `apps/api/plane/app/views/dashboard/public.py`, routed in `apps/api/plane/app/urls/dashboard.py`, with activity records and the owner's email
- [ ] T096 [P] [US4] Implement the allow-list serializer, built field by field from `contracts/public-api.md`, in `apps/api/plane/space/serializer/dashboard.py` (FR-050, FR-052)
- [ ] T097 [US4] Implement the public and embed bundle and widget endpoints in `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py`, without authentication, using the owner's current scope and the throttles from T027 (depends on T094, T096)
- [ ] T098 [P] [US4] Build the read-only grid, *View as table* and *Download PNG* from bundle data in `apps/space/components/dashboards/`, drawing charts with the shared SVG renderer (FR-051)
- [ ] T099 [US4] Add the public page and embed in `apps/space/app/dashboards/[token]/page.tsx` and `apps/space/app/embed/dashboards/[code]/page.tsx`, routed in `apps/space/app/routes.ts` outside the instance layout, with the headers of `contracts/public-api.md`, browser fetching without credentials and the "no longer available" state (FR-056, FR-057)
- [ ] T100 [P] [US4] Add this story's strings to `packages/i18n/src/locales/*/dashboard.json`
- [ ] T101 [US4] Build the public access dialog in `apps/web/components/dashboards/sharing/public-access.tsx` with the warnings before turning on and rotating, link and embed copying with expiry date, the persistent indicator, and a notice when saving a widget on a public dashboard (FR-047, FR-048, FR-054, FR-058)
- [ ] T102 [P] [US4] Document in `deployments/cli/community/README.md` and `deployments/aio/community/README.md` that proxies adding framing headers must exclude `/spaces/embed/`

**Checkpoint**: A dashboard can be published, embedded and withdrawn with immediate effect

---

## Phase 7: User Story 5 - Show a metric from another system (Priority: P2)

**Goal**: A widget shows one number from another system without leaking its token or reaching forbidden destinations.

**Independent Test**: Run quickstart scenario 5 against the small test server it describes.

### Tests for User Story 5

- [ ] T103 [P] [US5] Test the address policy, header per hop, deadline and URL credentials in `apps/api/plane/tests/unit/utils/test_dashboard_fetch_policy.py`: every row of the policy table directly, by name and by redirect, and a chain that leaves the saved origin and returns. `test_url_security.py` stays unmodified (FR-030 to FR-034, SC-010)
- [ ] T104 [P] [US5] Test header rules, the value path, masking in all listed encodings before cutting, encryption failures and error codes in `apps/api/plane/tests/unit/utils/test_dashboard_source.py` (FR-028, FR-032, FR-035)
- [ ] T105 [P] [US5] Test saving, testing and source status in `apps/api/plane/tests/contract/app/test_dashboard_source_app.py`: token never returned, re-entry for a new origin, 10 tests per minute under parallel requests, generic refusals, and viewers never seeing addresses or errors (FR-029, FR-035, FR-036)
- [ ] T106 [P] [US5] Test refreshing in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_source_task.py`: intervals, a failed refresh keeping the last value, settings changed during a fetch, the feature switched off, and no secrets in logs (FR-027, FR-036, FR-060)
- [ ] T107 [P] [US5] Test permitted ranges and internal sources, including Cloud and always-blocked addresses, in `apps/api/plane/tests/contract/app/test_dashboard_internal_sources_app.py` (FR-033, FR-034)

### Implementation for User Story 5

- [ ] T108 [US5] Add the optional address policy, header control per hop and total deadline to `apps/api/plane/utils/url_security.py` and `apps/api/plane/utils/ip_address.py`, with defaults that keep today's behaviour (research §8)
- [ ] T109 [US5] Implement header rules, the encryption wrapper, value path, masking and fetching in `apps/api/plane/utils/dashboards/source.py`. Per data-model.md: `DashboardExternalSource.header_name`, `DashboardExternalSource.header_value_encrypted`, `DashboardExternalSource.header_origin`, `DashboardExternalSource.value_path`, `DashboardExternalSource.last_error_excerpt` (depends on T108)
- [ ] T110 [US5] Validate permitted ranges in `apps/api/plane/license/api/views/configuration.py` and add `internal_sources` with activity records to `apps/api/plane/app/views/dashboard/settings.py` and `apps/api/plane/app/serializers/dashboard.py`. Per data-model.md: `WorkspaceDashboardSettings.internal_sources`
- [ ] T111 [US5] Accept the `external` type in `apps/api/plane/utils/dashboards/config.py`, and save and read sources in `apps/api/plane/app/serializers/dashboard.py` and `apps/api/plane/app/views/dashboard/widget.py`, with the reset rules in data-model.md. Per data-model.md: `DashboardExternalSource.url`, `DashboardExternalSource.unit`, `DashboardExternalSource.show_trend`, `DashboardExternalSource.interval_minutes`
- [ ] T112 [US5] Implement *Test connection* and source status in `apps/api/plane/app/views/dashboard/source.py`, routed in `apps/api/plane/app/urls/dashboard.py` and limited through `apps/api/plane/throttles/dashboard.py`
- [ ] T113 [US5] Implement the refresh in `apps/api/plane/bgtasks/dashboard_source_task.py` and schedule it every minute in `apps/api/plane/celery.py` and `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`. Per data-model.md: `DashboardExternalSource.next_refresh_at`, `DashboardExternalSource.last_value`, `DashboardExternalSource.last_success_at`, `DashboardExternalSource.history`, `DashboardExternalSource.last_error_code`
- [ ] T114 [US5] Return external results with the `stale` and `no_value` statuses from `apps/api/plane/utils/dashboards/results.py`, for the app, digests and public output alike (FR-036)
- [ ] T115 [P] [US5] Add this story's strings to `packages/i18n/src/locales/*/dashboard.json`
- [ ] T116 [US5] Build the external widget in `apps/web/components/dashboards/widgets/external.tsx` and its settings with *Test connection* in `apps/web/components/dashboards/editor/external-source.tsx`. State who can see the value, that only a stored token's presence is shown, and that narrowly scoped tokens are advised (FR-028, FR-037)
- [ ] T117 [US5] Add internal sources to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` on self-managed instances, and permitted ranges to `apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`

**Checkpoint**: External metrics refresh next to Plane charts, with tokens and internal systems protected

---

## Phase 8: User Story 6 - Present, duplicate and export (Priority: P3)

**Goal**: Teams show dashboards on a wall screen, copy them and download images. CSV download was delivered with User Story 1.

**Independent Test**: Run quickstart scenario 6.

### Tests for User Story 6

- [ ] T118 [P] [US6] Test duplicating as owner, editor, viewer and guest in `apps/api/plane/tests/contract/app/test_dashboard_duplicate_app.py`: projects kept, token and address rules, and no digests, collaborators, shares or stored results carried over (FR-024 to FR-026)
- [ ] T119 [P] [US6] Test PNG size and file naming helpers in `packages/utils/src/dashboards/__tests__/png.test.ts`

### Implementation for User Story 6

- [ ] T120 [US6] Implement duplicating in `apps/api/plane/app/views/dashboard/base.py`, routed in `apps/api/plane/app/urls/dashboard.py`, returning what each widget is missing
- [ ] T121 [P] [US6] Implement drawing the shared SVG to a canvas in `packages/utils/src/dashboards/png.ts`
- [ ] T122 [P] [US6] Add this story's strings to `packages/i18n/src/locales/*/dashboard.json`
- [ ] T123 [US6] Add *Download PNG* to the widget menu in `apps/web/components/dashboards/widgets/menu.tsx`, as the only download for external widgets (FR-018)
- [ ] T124 [US6] Build presentation mode in `apps/web/components/dashboards/present/root.tsx`: full screen, no navigation, refresh every 5 minutes, and a clear message when access has ended (FR-008, FR-023)
- [ ] T125 [US6] Add *Duplicate* and the "missing details" state in `apps/web/components/dashboards/duplicate-modal.tsx` and `apps/web/components/dashboards/widgets/needs-setup.tsx`

**Checkpoint**: All user stories work

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Performance at scale, measurement and release checks

- [ ] T126 [P] Test warming and metrics in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_refresh_task.py`: the 8-day window, the most common current scopes, skipping fresh entries, and metrics without names or addresses
- [ ] T127 Add warming to `apps/api/plane/bgtasks/dashboard_refresh_task.py` following research §3, scheduled every 5 minutes in `apps/api/plane/celery.py` and sent to `DASHBOARD_TASK_QUEUE`
- [ ] T128 Implement counters and the minute flush in `apps/api/plane/utils/dashboards/metrics.py`, record each measurement in FR-066 from the views and tasks, and export totals in `apps/api/plane/license/bgtasks/telemetry_metrics.py`
- [ ] T129 [P] Create a command that seeds dashboards for load checks in `apps/api/plane/db/management/commands/seed_dashboard_load.py`, and a load script in `apps/api/tests/load/dashboards.py` covering the table in `quickstart.md`
- [ ] T130 [P] Document the new settings, `LIVE_BASE_URL` and turning the feature off per workspace in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`, and add the settings to both `variables.env` files
- [ ] T131 [P] Test that each switch stops in-app, public, embed, digest and refresh behaviour and deletes nothing in `apps/api/plane/tests/contract/app/test_dashboard_switches_app.py` (FR-060, FR-062)
- [ ] T132 Review the finished code against "Key Risks and Controls" in `specs/001-custom-dashboards/plan.md`. Confirm each control has a passing test, and add missing tests to the matching `apps/api/plane/tests/**/test_dashboard_*.py` file
- [ ] T133 Run the `react-doctor` skill on the new code in `apps/web/components/dashboards/` and `apps/space/components/dashboards/`, and check keyboard use and dark mode
- [ ] T134 Run every command under "Automated checks" in `specs/001-custom-dashboards/quickstart.md` and fix failures
- [ ] T135 Run scenarios 1 to 7 in `specs/001-custom-dashboards/quickstart.md` and fix failures
- [ ] T136 Run the load checks in `specs/001-custom-dashboards/quickstart.md` on a production-like stack and record the results, hardware, worker count and scope count there. These gate the release (SC-002 to SC-006)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ──► 2A ──┬──► US1 (P1) ──► US2 (P1) ──┬──► US3 (P2) ──┐
               │                            ├──► US4 (P2) ──┤
               │                            ├──► US5 (P2) ──┼──► Polish
               └──► 2B ─────────────────────┴──► US6 (P3) ──┘
```

- **Setup**: No dependencies
- **2A**: Needs Setup, and blocks every story
- **2B**: Needs 2A. It can run beside US1 and US2 and must finish before US3 to US6. The exception is T029, which US2's owner sweep (T067) also needs
- **Polish**: Needs the stories being released

### User Story Dependencies

- **US1**: Needs 2A only
- **US2**: Needs US1, because it shares and protects existing widgets
- **US3, US4, US5, US6**: Each needs US2 and 2B, and none needs another
- US3 and US4 both create `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py`. Whichever comes second adds to them
- US3 and US4 output, and US6 duplicating, must handle `external` widgets even if US5 is not finished. Their models exist from 2A

### Within Each User Story

- Tests first, then utilities, serializers, views, routes, and the interface last
- Tasks in one file run in ID order. The files most shared are `apps/api/plane/app/urls/dashboard.py`, `apps/api/plane/app/serializers/dashboard.py`, `apps/api/plane/celery.py`, `apps/api/plane/settings/common.py`, `apps/space/app/routes.ts` and `packages/i18n/src/locales/*/dashboard.json`. People working on different stories should expect small merge conflicts there

---

## Parallel Examples

```bash
# Setup, after T001
T002, T003, T004, T005, T006

# Foundational 2A, once the migration and fixtures exist
T013, T014, T015, T016, T023

# Foundational 2B
T024, T026, T027, T028, T029, T030

# User Story 1: tests together, then frontend helpers beside the backend work
T035, T036, T037, T038, T039, T040, T041
T050, T051, T052

# User Story 2
T061, T062, T063

# User Story 3: tests together, then
T073, T074, T075, T076, T077
T078, T079, T080, T088

# User Story 4: tests together, then
T091, T092, T093
T096, T098, T100, T102

# User Story 5
T103, T104, T105, T106, T107

# User Story 6
T118, T119, T121, T122
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and 2A
2. Complete User Story 1, then stop and run quickstart scenario 1
3. Demo it. User Story 1 alone has no sharing interface, so **the smallest version worth releasing is User Stories 1 and 2**, both P1

### Incremental Delivery

1. Setup, 2A, US1 and US2: release behind the per-workspace switch
2. 2B, alongside step 1 if there is capacity
3. US3, US4 and US5 in any order, each released when its checkpoint passes
4. US6
5. Polish, with the load checks before general availability

### Parallel Team Strategy

- One person takes 2B while others take US1 and US2
- Then one person each on US3, US4 and US5, and whoever finishes first takes US6

---

## Decisions Made While Generating Tasks

Nobody was available to answer questions. These choices can be changed cheaply:

1. **The SVG renderer moves from the plan's phase 3 to 2B.** Digests, public pages and PNG download all need it, and this way those stories do not depend on each other.
2. **Work-item CSV stays in US1**, as in the plan, although US6 has acceptance scenarios for it. The US1 tests cover them.
3. **In-app *Download PNG* comes with US6**, as in the plan. FR-018 is therefore complete only after US6.
4. **All tables ship in one migration in 2A**, as in the plan, so transfer and duplicate can handle digests, shares and tokens from the start.
5. **Two small modules not named in the plan**, `features.py` and `activity.py`, are added under `apps/api/plane/utils/dashboards/` so that views and tasks share one implementation.
6. **The web app treats a 404 from the dashboard list as "feature off"** and hides the sidebar item, because the contracts expose no separate flag.
7. **SC-001, SC-011 and SC-012 have no tasks.** They are measured with people after release. The help articles named in the spec's rollout live outside this repository and also have no task.
