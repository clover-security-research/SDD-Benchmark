# Tasks: Workspace Dashboards

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and research.md R15 names the test files. Tests are not written test-first; each story's tests land with that story's implementation.

**Organization**: Tasks are grouped by user story (spec priority order) so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1 to US6, from spec.md. Setup, Foundational and Polish tasks have no story label.
- Constrained fields are cited as "data-model.md" followed by the exact `Entity.field` in code formatting, for example: data-model.md `Dashboard.name`. Config sub-keys are cited as `DashboardWidget.config.<key>`.

## Decisions recorded for this list

- **D1 Story order**: spec priority. P1: US1, US2. P2: US3, US4. P3: US5, US6.
- **D2 Renderer ownership**: Playwright lives in `apps/digest-renderer/` (own `pyproject.toml`, `uv.lock`, Dockerfile), not in `apps/api`. Plan.md mentions an `apps/api` renderer group; that is dropped so Chromium stays out of the API image, which is the stated intent in research R8.
- **D3 Contract gaps filled**: `contracts/dashboards-api.md` has no endpoint for per-widget CSV or PNG download, which FR-009 and FR-014 require. T043 and T088 add them, and the contract is updated in the same task.
- **D4 Personal filters**: a viewer's own filter state is kept client-side (per user and dashboard). The contracts define no server-side store for it. Saved defaults stay server-side (data-model.md `Dashboard.filter_defaults`).
- **D5 Extra service modules**: `access.py`, `duplicate.py`, `snapshot.py` and `csv.py` are added under `plane/services/dashboard/`. Contracts name them, and plan.md does not list them.
- **D6 Read-only render route**: the public read-only data endpoint and the `apps/space` render page are built in US3, because the digest renderer needs them. US5 extends the same endpoint and pages for public links and embeds. US3 therefore depends on nothing in US5, and US5 depends on US3's read-only route.
- **D7 Position field**: data-model.md indexes `DashboardWidget (dashboard, position)` but defines no `position` field. T011 adds `position` (small integer, ordering within a dashboard). This is a task-level addition.
- **D8 Render token acceptance**: contracts/digest-and-metrics.md §3 says the public data route accepts the render token, while public-and-embed.md §1 lists only the public salt. T077 implements acceptance of the render salt and records it in public-and-embed.md.
- **D9 Activity table**: `DashboardActivity` is created only if the T016 check finds no existing workspace activity mechanism.
- **D10 Public serializers**: the public-surface serializers go in `plane/space/serializers/dashboard.py`, a new file that keeps the public shape separate from the app serializers.
- **D11 Metric timestamp**: research R5 names `last_fetched_at`, which data-model.md does not define. The data-model fields (`last_good_at`, `last_error.at`) are used.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, packages and configuration that every later phase uses.

- [ ] T001 Add `react-grid-layout` to the pnpm catalog in `pnpm-workspace.yaml` and reference it as `catalog:` in `apps/web/package.json`; check its licence and bundle size (research.md §4 item 5)
- [ ] T002 [P] Create the digest renderer project in `apps/digest-renderer/`: `pyproject.toml` (Playwright dependency), `uv.lock`, and `Dockerfile`. Set `required-version` to match `apps/api/pyproject.toml`, and use the same uv image version as the API Dockerfiles.
- [ ] T003 [P] Add a `dashboard-renderer` service to `docker-compose-local.yml`: builds `apps/digest-renderer`, reachable on the internal network only, with a memory limit and `DASHBOARD_RENDERER_TOKEN` from env (plan.md, Structure; research.md R8)
- [ ] T004 [P] Add settings to `apps/api/plane/settings/common.py`: `DASHBOARD_RENDERER_URL`, `DASHBOARD_RENDERER_TOKEN`, render-token lifetime 10 min, embed lifetime 365 days, digest artifact retention 30 days (contracts/digest-and-metrics.md §6). Document the variables in the env example file used by `setup.sh`.
- [ ] T005 [P] Create the English source namespace `packages/i18n/src/locales/en/dashboards.json` (empty object for now) and register the namespace wherever the i18n package lists namespaces (check `packages/i18n/src` for the registry)
- [ ] T006 [P] Create package skeletons, each with the COPYRIGHT header: `apps/api/plane/services/dashboard/__init__.py`, `apps/api/plane/app/views/dashboard/__init__.py`, `apps/api/plane/app/serializers/dashboard.py`, `apps/api/plane/app/urls/dashboard.py`, `apps/api/plane/space/views/dashboard.py`, `apps/api/plane/space/urls/dashboard.py`, `apps/api/plane/space/serializers/dashboard.py`, `apps/api/plane/bgtasks/dashboard_digest_task.py`, `apps/api/plane/bgtasks/dashboard_metric_task.py`, `apps/api/plane/bgtasks/dashboard_precompute_task.py`
- [ ] T007 [P] Create test package directories with `__init__.py`: `apps/api/plane/tests/unit/services/dashboard/`, `apps/api/plane/tests/contract/space/` (the `apps/api/plane/tests/contract/app/` directory already exists)
- [ ] T008 [P] Create frontend folders with index files: `apps/web/components/dashboards/`, `apps/web/store/dashboards/`, `apps/space/app/dashboards/`, `apps/space/store/dashboards/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, feature gate, token and settings plumbing, and URL registration. No user story can start until this phase is complete.

**⚠️ CRITICAL**: All tasks in this phase must be done before any user story starts.

- [ ] T009 Create `Dashboard` (WorkspaceBaseModel, soft delete through BaseModel) in `apps/api/plane/db/models/dashboard.py` with fields `name` (data-model.md `Dashboard.name`), `description` (data-model.md `Dashboard.description`), `icon` (data-model.md `Dashboard.icon`), `owner` (data-model.md `Dashboard.owner`), `access` (data-model.md `Dashboard.access`), `layout_columns` (data-model.md `Dashboard.layout_columns`), `filter_defaults` (data-model.md `Dashboard.filter_defaults`), `public_enabled` (data-model.md `Dashboard.public_enabled`), `public_epoch` (data-model.md `Dashboard.public_epoch`). Add indexes `(workspace, owner)` and `(workspace, access)`. Add the derived `widget_count` property from child rows (data-model.md `Dashboard.widget_count`).
- [ ] T010 Add `DashboardShare` to `apps/api/plane/db/models/dashboard.py` with unique `(dashboard, user)`, fields `dashboard` (data-model.md `DashboardShare.dashboard`), `user` (data-model.md `DashboardShare.user`), `role` (data-model.md `DashboardShare.role`)
- [ ] T011 Add `DashboardWidget` to `apps/api/plane/db/models/dashboard.py` with fields `dashboard` (data-model.md `DashboardWidget.dashboard`), `widget_type` (data-model.md `DashboardWidget.widget_type`), `title` (data-model.md `DashboardWidget.title`), `layout` (data-model.md `DashboardWidget.layout`), `config` (data-model.md `DashboardWidget.config`, with the external sub-keys listed in T012 and T029), `revision` (data-model.md `DashboardWidget.revision`), `last_updated_by` (data-model.md `DashboardWidget.last_updated_by`), and `position` (added per D7). Add index `(dashboard, position)`.
- [ ] T012 Add `DashboardMetricSample` to `apps/api/plane/db/models/dashboard.py` with index `(widget, fetched_at)`, fields `widget` (data-model.md `DashboardMetricSample.widget`), `fetched_at` (data-model.md `DashboardMetricSample.fetched_at`), `status` (data-model.md `DashboardMetricSample.status`), `value` (data-model.md `DashboardMetricSample.value`), `status_code` (data-model.md `DashboardMetricSample.status_code`), `response_excerpt` (data-model.md `DashboardMetricSample.response_excerpt`)
- [ ] T013 Add `DashboardDigest` to `apps/api/plane/db/models/dashboard.py` with index `(enabled, next_run_at)`, fields `dashboard` (data-model.md `DashboardDigest.dashboard`), `subject` (data-model.md `DashboardDigest.subject`), `frequency` (data-model.md `DashboardDigest.frequency`), `weekdays` (data-model.md `DashboardDigest.weekdays`), `day_of_month` (data-model.md `DashboardDigest.day_of_month`), `local_time` (data-model.md `DashboardDigest.local_time`), `time_zone` (data-model.md `DashboardDigest.time_zone`), `enabled` (data-model.md `DashboardDigest.enabled`), `next_run_at` (data-model.md `DashboardDigest.next_run_at`), `last_run_at` (data-model.md `DashboardDigest.last_run_at`), `last_run_status` (data-model.md `DashboardDigest.last_run_status`), `last_manual_send_at` (data-model.md `DashboardDigest.last_manual_send_at`)
- [ ] T014 Add `DashboardDigestRecipient` to `apps/api/plane/db/models/dashboard.py` with unique `(digest, email)`, fields `digest` (data-model.md `DashboardDigestRecipient.digest`), `member` (data-model.md `DashboardDigestRecipient.member`), `email` (data-model.md `DashboardDigestRecipient.email`), `is_external` (data-model.md `DashboardDigestRecipient.is_external`), `unsubscribed_at` (data-model.md `DashboardDigestRecipient.unsubscribed_at`), `unsubscribe_token_hash` (data-model.md `DashboardDigestRecipient.unsubscribe_token_hash`), `bounced_at` (data-model.md `DashboardDigestRecipient.bounced_at`)
- [ ] T015 Add `WorkspaceDashboardSettings` to `apps/api/plane/db/models/dashboard.py` as a OneToOne with Workspace, fields `workspace` (data-model.md `WorkspaceDashboardSettings.workspace`), `is_enabled` (data-model.md `WorkspaceDashboardSettings.is_enabled`), `internal_sources` (data-model.md `WorkspaceDashboardSettings.internal_sources`), `digest_sender_name` (data-model.md `WorkspaceDashboardSettings.digest_sender_name`), `public_dashboards_allowed` (data-model.md `WorkspaceDashboardSettings.public_dashboards_allowed`)
- [ ] T016 Check for an existing workspace activity model (search `apps/api/plane/db/models` and `apps/api/plane/bgtasks` for activity models that accept non-issue entities). Record the result in research.md R12. Only if none fits, add `DashboardActivity` to `apps/api/plane/db/models/dashboard.py` with the fields in data-model.md §2.8 (data-model.md `DashboardActivity.verb`, `trigger`, `recipient_count`, and so on; no recipient addresses).
- [ ] T017 Export all new models from `apps/api/plane/db/models/__init__.py`
- [ ] T018 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n dashboards`. This creates `apps/api/plane/db/migrations/0126_dashboards.py` and updates `apps/api/migrations_lockfile.txt`. Commit both. Do not hand-edit either file.
- [ ] T019 [P] Add instance switches `ENABLE_PUBLIC_DASHBOARDS` (default "1") and `ENABLE_EXTERNAL_METRIC_WIDGETS` (default "1") in `apps/api/plane/utils/instance_config_variables/core.py`, and expose them through the existing instance-config endpoint (research R10, FR-045)
- [ ] T020 [P] Create `apps/api/plane/services/dashboard/access.py`: the feature gate (data-model.md `WorkspaceDashboardSettings.is_enabled`, created lazily), caller role resolution (owner, editor, viewer, none) against `Dashboard.owner` and `DashboardShare.role`, the workspace admin check, and the `instance_disabled` and `workspace_disabled` checks (contracts/dashboards-api.md, Feature gate and Permissions table)
- [ ] T021 [P] Create `apps/api/plane/services/dashboard/tokens.py`: public and embed token sign and verify (salt `plane.dashboard.public`, payload `{d, e, i}`, check order from contracts/public-and-embed.md §1), render token sign and verify (salt `plane.dashboard.render`, 10-minute lifetime, `{dashboard_id, epoch, run_id}`), and unsubscribe token generation with SHA-256 hashing for `DashboardDigestRecipient.unsubscribe_token_hash`
- [ ] T022 [P] Create `apps/api/plane/services/dashboard/activity.py`: a single writer for dashboard activity, using whichever target T016 chose. It must never record recipient addresses (FR-044, FR-032).
- [ ] T023 Create `apps/api/plane/app/views/dashboard/settings.py`: `GET` and `PATCH workspaces/{slug}/dashboard-settings/`, workspace admin only. Fields `is_enabled`, `internal_sources`, `digest_sender_name`, `public_dashboards_allowed`. Validate internal sources as contracts/dashboards-api.md §7 requires (FR-020, FR-046, FR-047).
- [ ] T024 Register dashboard URLs: `apps/api/plane/app/urls/dashboard.py`, included from `apps/api/plane/app/urls/__init__.py`, and export the views from `apps/api/plane/app/views/__init__.py`
- [ ] T025 [P] Register space URLs: `apps/api/plane/space/urls/dashboard.py`, included from the space URL configuration, and export the views from the space views package
- [ ] T026 [P] Add shared test fixtures and factories in `apps/api/plane/tests/unit/services/dashboard/conftest.py` and `apps/api/plane/tests/contract/app/conftest.py`: workspace, admin, member, guest, projects A and B, a dashboard with widgets, and a flag-on settings row. Follow `apps/api/plane/tests/TESTING_GUIDE.md`.
- [ ] T027 [P] Create the dashboard API client and root MobX store in `apps/web/store/dashboards/` and the API service module, following the existing patterns in `apps/web/store`

**Checkpoint**: Models, migration, feature gate, token helpers, settings endpoint and URL registration exist. User stories can start.

---

## Phase 3: User Story 1 - Build and view a dashboard of project charts (Priority: P1) 🎯 MVP

**Goal**: A workspace member creates a dashboard, adds Plane-data widgets (number, bar, line, pie, table), and every viewer sees each widget computed only over projects they can open.

**Independent Test**: Create a dashboard as a member with a bar chart over projects A and B, a number widget and a table. Open it as a member of A only. Totals exclude B, the notice says one project is hidden, and the table shows at most 50 rows.

### Tests for User Story 1

- [ ] T028 [P] [US1] Unit tests for the visibility intersection, `hidden_project_count` and empty versus zero handling in `apps/api/plane/tests/unit/services/dashboard/test_visibility.py` (research R2, FR-013, SC-008)
- [ ] T029 [P] [US1] Unit tests for the Plane-data query over `build_graph_plot`: each widget type, each measure, the table 50-row cap, and the `DashboardWidget.config` allowlists, in `apps/api/plane/tests/unit/services/dashboard/test_widget_query.py`
- [ ] T030 [P] [US1] Contract tests for dashboard create, list and detail in `apps/api/plane/tests/contract/app/test_dashboard_base_app.py`: member creates (201), guest refused (403), owner set, empty widgets with `empty_state`, role-shaped detail
- [ ] T031 [P] [US1] Contract tests for data scoping in `apps/api/plane/tests/contract/app/test_dashboard_data_app.py`: member of A only gets `hidden_project_count` = 1, guests get the same result, all-hidden gives `empty_reason` `no_visible_projects` and not zero
- [ ] T032 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_widget_app.py`: personal filters do not change saved defaults, only owner or editor can save `filter_defaults`, the 25th widget is refused with `widget_limit`

### Implementation for User Story 1

- [ ] T033 [US1] Implement `apps/api/plane/services/dashboard/visibility.py`: intersect `DashboardWidget.config.project_ids` with the caller's active `ProjectMember` rows (`is_active`, `deleted_at` null, the same rule as `apps/api/plane/app/views/analytic/base.py`), compute `hidden_project_count`, and set `empty_reason` to `no_visible_projects` or `projects_archived`
- [ ] T034 [US1] Implement `apps/api/plane/services/dashboard/widget_query.py`: Plane-data queries through `build_graph_plot`, `issue_filters` and `get_analytics_filters`. Measures `DashboardWidget.config.measure`, grouping `DashboardWidget.config.group_by`, and table columns `DashboardWidget.config.table_columns` (table capped at 50). Result shapes follow contracts/dashboards-api.md §4.
- [ ] T035 [US1] Implement `apps/api/plane/services/dashboard/precompute.py` as the cache layer: key `dash:w:{widget_id}:r{revision}:p{sha256(sorted visible project ids)}:f{sha256(filters)}`, 10-minute TTL, and a `cached` flag (research R3). Bumping `DashboardWidget.revision` invalidates old keys.
- [ ] T036 [US1] Implement the owner and editor serializer and the viewer serializer in `apps/api/plane/app/serializers/dashboard.py`. The viewer shape omits shares, digest details, and external header fields (contracts/dashboards-api.md §1, FR-024).
- [ ] T037 [US1] Implement `GET` and `POST workspaces/{slug}/dashboards/`, and `GET` and `PATCH workspaces/{slug}/dashboards/{id}/` in `apps/api/plane/app/views/dashboard/base.py`. Create refuses guests (FR-001) and returns the `empty_state` hint. PATCH saves `filter_defaults` for owner and editor only (FR-006).
- [ ] T038 [US1] Implement Plane-data widget create, update and delete in `apps/api/plane/app/views/dashboard/widget.py`. Project ids must be the owner's active projects (FR-012). The 24-widget limit is checked under a row lock on the dashboard and returns `widget_limit` (FR-005; `Dashboard.widget_count`). `revision` starts at 1 and increments on each save (data-model.md `DashboardWidget.revision`).
- [ ] T039 [US1] Implement `PUT workspaces/{slug}/dashboards/{id}/layout/` in `widget.py`: bulk move and resize on the 12-column grid (data-model.md `DashboardWidget.layout`). Layout-only changes do not bump `revision` (contracts/dashboards-api.md §3).
- [ ] T040 [US1] Implement `GET workspaces/{slug}/dashboards/{id}/data/` in `apps/api/plane/app/views/dashboard/data.py`. It applies the viewer's query parameters over `Dashboard.filter_defaults`, uses visibility, widget_query and precompute, and returns `results`, `hidden_project_count`, `empty_reason`, `computed_at` and `cached` (contracts/dashboards-api.md §4, FR-013).
- [ ] T041 [US1] Implement `GET workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/csv/` in `apps/api/plane/app/views/dashboard/data.py`: one row per work item behind the chart, with columns id, title, state, assignee and due date (FR-009, FR-014). Add the endpoint to `contracts/dashboards-api.md` §4 (D3).
- [ ] T042 [US1] Add the "Dashboards" sidebar item behind the `dashboards` flag in `apps/web/components/workspace/sidebar/helper.tsx`, using the settings endpoint from T023 (FR-048)
- [ ] T043 [US1] Add the dashboard routes to `apps/web/app/routes/core.ts`, and create `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` (list), `[dashboardId]/layout.tsx` and `[dashboardId]/page.tsx` (grid view and edit, with the empty-grid explanation from US1 scenario 1)
- [ ] T044 [US1] Create the grid component `apps/web/components/dashboards/dashboard-grid.tsx` on react-grid-layout with 12 columns, movable and resizable widgets, saved through the layout endpoint (FR-005)
- [ ] T045 [US1] Create `apps/web/components/dashboards/widget-card.tsx` and `apps/web/components/dashboards/widget-editor.tsx` for Plane-data widgets: project multi-select from the owner's projects (FR-012), measure, group-by, widget filters, table columns, and charts from `@plane/blocks/charts/*` (FR-010, FR-011)
- [ ] T046 [US1] Create `apps/web/components/dashboards/empty-states.tsx`: empty grid explanation, the `no_visible_projects` message (not zero), the `projects_archived` notice for editors, and the "N projects hidden" notice
- [ ] T047 [US1] Add a "View as table" toggle and "Download CSV" to `widget-card.tsx` (FR-014, FR-009)
- [ ] T048 [US1] Create `apps/web/components/dashboards/filter-bar.tsx` for date range, priority, label and assignee. Owner and editor can save defaults. Other viewers' changes are personal, stored client-side per user and dashboard (D4, FR-006).
- [ ] T049 [US1] Implement drill-in in `widget-card.tsx`: clicking a bar or slice opens the filtered work-item list in the app (FR-015). Drill-in is not rendered on public surfaces.
- [ ] T050 [US1] Add English strings for US1 UI to `packages/i18n/src/locales/en/dashboards.json`
- [ ] T051 [US1] Add component tests for the widget editor and the filter store using the `apps/web` test runner (check `apps/web/package.json` for its command)

**Checkpoint**: US1 is functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Co-edit and share dashboards (Priority: P1)

**Goal**: The owner adds editors and viewers, sets access to Private, Specific people or Workspace, transfers ownership, duplicates, and deletes. Edits to the same widget resolve as last save wins with a notice.

**Independent Test**: As owner, add an editor, share with a guest and set access to Workspace. Verify each person's access against the permissions table. As a viewer, duplicate the dashboard and check that the copy is owned by the viewer and has every widget.

### Tests for User Story 2

- [ ] T052 [P] [US2] Contract tests for the permissions matrix on sharing and access in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py`: editor add and remove, viewer add and remove, editors cannot change access (403), guests cannot be editors, private dashboards are hidden (404), workspace dashboards visible to guests
- [ ] T053 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_duplicate_app.py`: the copy is owned by the caller with all widgets, layout and filter defaults, no digests or shares, `public_enabled` false; transfer is allowed to admin or member only and refused for guests
- [ ] T054 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_conflict_app.py`: a removed editor is refused on the next request (FR-043), and a stale `base_revision` still saves and returns the `conflict` block

### Implementation for User Story 2

- [ ] T055 [US2] Implement `PUT` and `GET workspaces/{slug}/dashboards/{id}/shares/` in `apps/api/plane/app/views/dashboard/base.py`. Editors must be admin or member; viewers may be member or guest (FR-003, FR-004, FR-043). Cite `DashboardShare.user`, `DashboardShare.role`.
- [ ] T056 [US2] Add access changes to PATCH in `base.py`: owner or workspace admin only, using the `Dashboard.access` enum (FR-003, FR-042)
- [ ] T057 [US2] Implement `apps/api/plane/services/dashboard/duplicate.py` and `POST workspaces/{slug}/dashboards/{id}/duplicate/` (research R14, FR-007). Copy widgets with new ids and `revision` 1. Reset `Dashboard.public_enabled` to false and `Dashboard.public_epoch` to 0. Do not copy digests or shares.
- [ ] T058 [US2] Implement `POST workspaces/{slug}/dashboards/{id}/transfer/` in `base.py`: owner or workspace admin; the target must be an admin or member. Changes `Dashboard.owner` (FR-002).
- [ ] T059 [US2] Implement soft delete in `DELETE workspaces/{slug}/dashboards/{id}/` in `base.py`: owner or workspace admin. Cascades to widgets, shares and digests, and digests stop at once (FR-044).
- [ ] T060 [US2] Record activity for dashboard create, delete and share changes through `apps/api/plane/services/dashboard/activity.py` (FR-044)
- [ ] T061 [US2] Return the `conflict: {widget_changed_since_open, updated_by}` block on widget PATCH when `base_revision` differs, and let the save proceed (research R11). Uses `DashboardWidget.last_updated_by` and `DashboardWidget.revision`. Edit `apps/api/plane/app/views/dashboard/widget.py`.
- [ ] T062 [US2] Create `apps/web/components/dashboards/sharing-dialog.tsx`: access selector (Private, Specific people, Workspace), editor picker (admin or member), viewer picker (member or guest)
- [ ] T063 [US2] Create `apps/web/components/dashboards/dashboard-actions.tsx` with Duplicate, Transfer ownership and Delete (with confirm)
- [ ] T064 [US2] Show the widget-changed notice in `widget-editor.tsx` when PATCH returns `conflict` (edge case, research R11)
- [ ] T065 [US2] Add English strings for sharing and actions to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Scheduled digests to members and external recipients (Priority: P2)

**Goal**: An editor schedules a digest of a dashboard to workspace members and up to 20 external addresses. Each recipient gets their own email with the owner's snapshot: a PNG per widget, numbers inline, and a CSV per table. Send now is available, with a 5-minute limit.

**Independent Test**: Create a digest for two minutes ahead with one member and one external address. Both receive an email within two minutes that shows the owner's view. Then press Send now and confirm an immediate email.

**Cross-story note**: this story creates the read-only public data endpoint and render page (D6). US5 extends them.

### Tests for User Story 3

- [ ] T066 [P] [US3] Unit tests for schedule math in `apps/api/plane/tests/unit/services/dashboard/test_digest_schedule.py`: daily, weekly and monthly; a time zone of Europe/Warsaw; a DST gap runs at the first valid instant; a DST fold runs once; `next_run_at` is UTC and `next_run_local` is in the dashboard's time zone (research R7)
- [ ] T067 [P] [US3] Unit tests for dispatch in `apps/api/plane/tests/unit/bgtasks/test_dashboard_digest_task.py` with mocks: skips when the owner is inactive, skips and records `skipped_no_widgets` when there are no widgets, advances `next_run_at` in the same transaction, and uses `SKIP LOCKED`
- [ ] T068 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_digest_app.py`: 6th digest refused with `digest_limit`; 21 external addresses refused with `external_recipient_limit`; Send now returns 202; a second send within 5 minutes returns 429 `manual_send_rate_limited`
- [ ] T069 [P] [US3] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_unsubscribe_space.py`: unsubscribe affects only that digest, is idempotent, reveals nothing for an unknown token, and the public data endpoint accepts a render token but rejects a tampered one

### Implementation for User Story 3

- [ ] T070 [US3] Implement schedule math in `apps/api/plane/services/dashboard/digest.py` with stdlib `zoneinfo` (research R7). Inputs `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.local_time`, `DashboardDigest.time_zone`. Output `DashboardDigest.next_run_at`.
- [ ] T071 [US3] Implement `apps/api/plane/services/dashboard/snapshot.py`: builds the owner snapshot once per run with a new `run_id`, using the owner's visible projects at send time (contracts/digest-and-metrics.md §2 step 1, D5)
- [ ] T072 [US3] Implement `apps/api/plane/services/dashboard/csv.py`: work-item CSV (id, title, state, assignee, due date) for Plane-data widgets (FR-014), and table CSV of up to 50 rows (FR-027)
- [ ] T073 [US3] Implement `apps/api/plane/services/dashboard/render.py`: the renderer client for `POST /render/widgets` using a render token (contracts/digest-and-metrics.md §3). Store PNG and CSV files in S3 under `dashboards/digests/{digest_id}/{run_id}/`. If the attachments exceed 10 MB, link them with signed URLs valid for 7 days (contracts/digest-and-metrics.md §4).
- [ ] T074 [US3] Implement the public read-only data endpoint `GET /api/public/dashboards/{token}/` in `apps/api/plane/space/views/dashboard.py`, accepting render-salt tokens (D8). Use the public serializer in `apps/api/plane/space/serializers/dashboard.py`: no titles, emails or contact details; table shows `row_count` only; external shows `status` only.
- [ ] T075 [US3] Create the read-only render page in `apps/space/app/dashboards/` for `/public/dashboards/:token?theme=light&render=1`, with a `data-widget-ready="true"` attribute per widget. Register the route in `apps/space/app/routes.ts`. US5 reuses this page (D6).
- [ ] T076 [US3] Implement the renderer service in `apps/digest-renderer/`: `POST /render/widgets` with bearer auth from `DASHBOARD_RENDERER_TOKEN`, headless Chromium through Playwright, element screenshot at device scale factor 2, 60 s timeout, browser recycled after 50 renders, at most 4 concurrent pages, no request bodies logged (contracts/digest-and-metrics.md §3)
- [ ] T077 [US3] Accept render-salt tokens in `apps/api/plane/services/dashboard/tokens.py` and check the epoch on each call. Record the acceptance in `contracts/public-and-embed.md` §1 (D8).
- [ ] T078 [US3] Create email templates `apps/api/templates/emails/dashboards/digest.html` and `digest.txt`: light theme, PNG via `cid:`, numbers inline, "no-data" notice for failed PNGs, per-recipient unsubscribe footer, no recipient list (contracts/digest-and-metrics.md §4, FR-027, FR-028)
- [ ] T079 [US3] Implement `send_dashboard_digest(digest_id, trigger, scheduled_for=None)` in `apps/api/plane/bgtasks/dashboard_digest_task.py`. Build the snapshot once, then send one email per active recipient. Set `From` from `WorkspaceDashboardSettings.digest_sender_name` with `DEFAULT_FROM_EMAIL` (FR-031), and add `List-Unsubscribe` headers (FR-030). Skip `DashboardDigestRecipient.unsubscribed_at` and `bounced_at`. Set `DashboardDigest.last_run_status`. A single failed render adds a text notice. If every render fails, the run fails and retries once after 2 minutes.
- [ ] T080 [US3] Implement `dispatch_due_digests` in `dashboard_digest_task.py`: select due enabled digests with `FOR UPDATE SKIP LOCKED` and limit 200. Skip and notify admins when the owner is gone. Mark `skipped_no_widgets` when there are no widgets. Advance `next_run_at` in the same transaction as the queueing (contracts/digest-and-metrics.md §1).
- [ ] T081 [US3] Add the beat entry for `dispatch_due_digests` every minute in `apps/api/plane/celery.py`
- [ ] T082 [US3] Implement digest CRUD and `POST .../digests/{digest_id}/send-now/` in `apps/api/plane/app/views/dashboard/digest.py`. Owner and editor only. The 5-digest limit is checked under a row lock on the dashboard. Send-now uses a cache lock and `DashboardDigest.last_manual_send_at` for the 5-minute limit, returning 429. The default subject follows the Assumptions: "{dashboard name} – {send date}" (data-model.md `DashboardDigest.subject`).
- [ ] T083 [US3] Add digest and recipient serializers in `apps/api/plane/app/serializers/dashboard.py`. External addresses are visible to editors only. Limit 20 external addresses per digest (FR-026; `DashboardDigestRecipient.is_external`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.member`).
- [ ] T084 [US3] Implement the unsubscribe page `apps/space/app/routes.ts` plus `apps/space/app/dashboards/unsubscribe` at `GET /public/dashboards/unsubscribe/:token`, and `POST /api/public/dashboards/unsubscribe/{token}/` in `apps/api/plane/space/views/dashboard.py`. It is per digest and per recipient, has no login, is idempotent, and reveals no dashboard, email or workspace name (contracts/public-and-embed.md §5, FR-030).
- [ ] T085 [US3] Record digest created, deleted and sent activity with trigger and recipient count through `activity.py` (FR-032). No recipient addresses.
- [ ] T086 [US3] Implement `GET workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/png/` in `apps/api/plane/app/views/dashboard/data.py`, rendered through the renderer (FR-009, FR-014). Add the endpoint to `contracts/dashboards-api.md` §4 (D3).
- [ ] T087 [US3] Create `apps/web/components/dashboards/digest-dialog.tsx` and `digest-list.tsx`: frequency, time, time zone, subject, member picker and up to 20 external emails, next run in the time zone, the reason for `skipped_no_widgets`, and Send now with the rate-limit message
- [ ] T088 [US3] Add English strings for digests to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 to US3 work independently, and the renderer runs in the local stack.

---

## Phase 6: User Story 4 - External metric widgets (Priority: P2)

**Goal**: An editor adds a widget showing one number from an external HTTP(S) endpoint, tests the connection, sets the JSON path and refresh interval, and keeps the last good value when a fetch fails. Viewers never see the header.

**Independent Test**: Point a metric widget at a JSON endpoint that needs a token header. Use Test connection, set the JSON path and confirm the number. Make the endpoint fail and confirm the last value stays with a warning badge.

### Tests for User Story 4

- [ ] T089 [P] [US4] Unit tests for URL rules in `apps/api/plane/tests/unit/services/dashboard/test_metric_url_rules.py` with a fake resolver: scheme, localhost, internal sources, re-validation on each redirect, and the 5-redirect cap (FR-018 to FR-020)
- [ ] T090 [P] [US4] Unit tests for JSON path extraction in `apps/api/plane/tests/unit/services/dashboard/test_metric_json_path.py`: non-number, boolean, string and missing path produce the error codes from contracts/digest-and-metrics.md §5
- [ ] T091 [P] [US4] Unit tests for header encryption in `apps/api/plane/tests/unit/services/dashboard/test_secrets.py`: round trip, and decryption failure gives `header_unreadable`
- [ ] T092 [P] [US4] Unit tests for `fetch_metric_widget` in `apps/api/plane/tests/unit/bgtasks/test_dashboard_metric_task.py` with a mocked fetch: 10 s timeout, 1 MB cap, last good value kept on failure, error sample stored with a 4 KB excerpt
- [ ] T093 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_external_app.py`: test-connection responses and error codes, the header never appears in viewer or duplicate responses, saves refused for `http` schemes other than allowed, and `instance_disabled` when the instance switch is off

### Implementation for User Story 4

- [ ] T094 [US4] Implement `apps/api/plane/services/dashboard/secrets.py`: Fernet with a key derived from `SECRET_KEY` by HKDF with salt `plane.dashboard.header` (research R6). Stores `DashboardWidget.config.header_value_ciphertext`.
- [ ] T095 [US4] Implement `apps/api/plane/services/dashboard/metrics.py`: URL validation on save and on every redirect (data-model.md `DashboardWidget.config.url`), through `validate_url` and `resolve_and_validate` in `apps/api/plane/utils/ip_address.py`. Fetch through `pinned_fetch_following_redirects` with a 10 s timeout, `read_capped_body` at 1 MB, and at most 5 redirects. Extract the number at `DashboardWidget.config.json_path`. Update `DashboardWidget.config.last_good_value`, `last_good_at`, `last_error` and `next_fetch_at`, following `DashboardWidget.config.refresh_minutes`.
- [ ] T096 [US4] Extend `apps/api/plane/app/views/dashboard/widget.py` for external metric widgets: `DashboardWidget.config.header_name`, and `header_value`, where omitted keeps the saved value and an empty string clears it. Return `has_header_value` only. `refresh_minutes` uses the enum (FR-016, FR-024). `unit` is `DashboardWidget.config.unit`.
- [ ] T097 [US4] Implement `apps/api/plane/app/views/dashboard/external.py`: `POST .../widgets/{widget_id}/test-connection/` (owner and editor, one fetch, `persist=False`, 200 or 422 with the codes in contracts/dashboards-api.md §4) and `GET .../widgets/{widget_id}/sparkline/` (last 7 days, `ok` only, max 200 points). Test connection never echoes the header (FR-017).
- [ ] T098 [US4] Implement `dispatch_due_metric_fetches` and `fetch_metric_widget` in `apps/api/plane/bgtasks/dashboard_metric_task.py`. Select with `FOR UPDATE SKIP LOCKED`. Write `DashboardMetricSample` rows with `status`, `value`, `status_code` and `response_excerpt` (4 KB cap). The header is never logged.
- [ ] T099 [US4] Add beat entries in `apps/api/plane/celery.py`: `dispatch_due_metric_fetches` every minute and `prune_metric_samples` daily at 04:00 UTC. Implement `prune_metric_samples` in `apps/api/plane/bgtasks/dashboard_precompute_task.py`, removing samples older than 7 days (FR-023).
- [ ] T100 [US4] Enforce `ENABLE_EXTERNAL_METRIC_WIDGETS` and return 403 `instance_disabled` on external widget create and test-connection, in `widget.py` and `external.py`
- [ ] T101 [US4] Make duplicate copy the header ciphertext and never return the value. Edit `apps/api/plane/services/dashboard/duplicate.py` (FR-024, research R14).
- [ ] T102 [US4] Return the viewer shape `{value, unit, status, sparkline}` for external widgets, with `last_error` for the badge tooltip. Make sure no read-only response carries the header name or value. Edit `apps/api/plane/app/serializers/dashboard.py` and `data.py`.
- [ ] T103 [US4] Create `apps/web/components/dashboards/external-metric-editor.tsx`: URL, header name and value (masked as "saved" after save), JSON path, unit, refresh of 5, 15 or 60 minutes, and Test connection with status and 4 KB excerpt (FR-017, SC-009)
- [ ] T104 [US4] Add the external-metric card in `apps/web/components/dashboards/widget-card.tsx`: the number, sparkline, and warning badge with a tooltip showing status and excerpt (FR-022)
- [ ] T105 [US4] Add the "Internal sources" section under the dashboard settings in the workspace settings routes, backed by the settings endpoint from T023 (FR-020, FR-046)
- [ ] T106 [US4] Add English strings for external metrics to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 to US4 work independently.

---

## Phase 7: User Story 5 - Public page and embedded dashboards (Priority: P3)

**Goal**: The owner or a workspace admin turns on public access. Owners and editors copy a public link or an embed code. Visitors see read-only charts and totals with no titles, comments or contacts. Rotate and turn-off invalidate every link and embed.

**Independent Test**: Turn on public access, copy the embed code and open it in a page with no Plane login. Charts and totals show, with no titles, comments or contacts. Turn access off and confirm the embed shows unavailable.

### Tests for User Story 5

- [ ] T107 [P] [US5] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_public_data_space.py`: the SC-006 scan of every public JSON response for work-item titles, comments and emails; a `format=csv` request is not accepted; tables show `row_count` only; PNG only
- [ ] T108 [P] [US5] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_public_epoch_space.py`: rotate, turn-off, turn-on-again, 365-day expiry, tampered token, and workspace-disallowed. Each case gives `dashboard_unavailable` with no data.
- [ ] T109 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_public_app.py`: on, off, rotate, links and embed codes, with the permission matrix and `instance_disabled` and `workspace_disabled` codes
- [ ] T110 [P] [US5] Test in `apps/api/plane/tests/contract/space/test_dashboard_embed_frame_space.py`: only `/embed/dashboards/*` sends `frame-ancestors *`, and other space routes keep their existing policy

### Implementation for User Story 5

- [ ] T111 [US5] Implement `apps/api/plane/app/views/dashboard/public.py`: `POST .../public/` (on or off, with `Dashboard.public_epoch` incremented, and the instance and workspace check through `WorkspaceDashboardSettings.public_dashboards_allowed`), `POST .../public/rotate/`, `GET .../public/links/` (owner and editor), and `POST .../public/embed-codes/` (owner and editor, `expires_at` = issued + 365 days). Uses `Dashboard.public_enabled` and `Dashboard.public_epoch` (contracts/dashboards-api.md §5, FR-033 to FR-040).
- [ ] T112 [US5] Extend the public data endpoint in `apps/api/plane/space/views/dashboard.py` to accept public and embed tokens. Add the PNG endpoint `.../widgets/{widget_id}/png/`. Failures return 404 `dashboard_unavailable` with no hint of which check failed. Data responses send `Cache-Control: private, no-store`, and HTML sends `max-age=60` (contracts/public-and-embed.md §2 to §3).
- [ ] T113 [US5] Confirm the public serializer in `apps/api/plane/space/serializers/dashboard.py` returns no titles, emails or contact details, and external widgets return `status` only (FR-035, FR-036, FR-037)
- [ ] T114 [US5] Create the public page and embed routes in `apps/space/app/routes.ts` (`/public/dashboards/:token` and `/embed/dashboards/:token`), the shells in `apps/space/app/dashboards/`, and the read-only store in `apps/space/store/dashboards/`. Read-only with no controls, and the unavailable message "This dashboard is unavailable."
- [ ] T115 [US5] Send `Content-Security-Policy: frame-ancestors *` only on the embed route, leaving other space routes unchanged (contracts/public-and-embed.md §4)
- [ ] T116 [US5] Create `apps/web/components/dashboards/public-access-dialog.tsx`: toggle, copy public link and embed code (owner and editor), rotate, and the reason shown when the instance or workspace disallows public dashboards (FR-033, FR-034, US5 scenario 8)
- [ ] T117 [US5] Add English strings for public access to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 to US5 work independently.

---

## Phase 8: User Story 6 - Presentation mode (Priority: P3)

**Goal**: Anyone who can view a dashboard can open it full screen, with navigation hidden and data refreshing every 5 minutes.

**Independent Test**: Open a dashboard in presentation mode, confirm navigation is hidden, and confirm the figures refresh within 5 minutes of a source change.

- [ ] T118 [P] [US6] Component test in `apps/web/components/dashboards/__tests__/presentation-mode.test.tsx`: navigation hidden, data refreshes every 5 minutes, exit returns to the normal view with the viewer's own filters
- [ ] T119 [US6] Create `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/present/page.tsx`: full screen, navigation hidden, refresh every 5 minutes, personal filters kept (FR-008, research R13)
- [ ] T120 [US6] Add a "Present" action for all viewers in `apps/web/components/dashboards/dashboard-actions.tsx` (permissions table)
- [ ] T121 [US6] Add English strings for presentation mode to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: All six stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Scheduled jobs that remain, cross-story rules, localisation, observability, and the verification gates.

- [ ] T122 [P] Add the beat entry for `precompute_owner_views` every 5 minutes in `apps/api/plane/celery.py`, implemented in `apps/api/plane/bgtasks/dashboard_precompute_task.py`. It fills the owner-view cache for active dashboards, those with public access on, and those with an enabled digest (research R3).
- [ ] T123 [P] Add the beat entry for `delete_digest_artifacts` daily at 04:30 UTC in `apps/api/plane/celery.py`, implemented in `dashboard_digest_task.py`, deleting artifacts older than 30 days (contracts/digest-and-metrics.md §6)
- [ ] T124 Handle the owner leaving or being removed from the workspace: digests stop, public page and embeds show unavailable, admins are notified (spec Edge Cases and Assumptions). Implement in `apps/api/plane/services/dashboard/access.py` and hook into workspace member removal. Add a contract test in `apps/api/plane/tests/contract/app/test_dashboard_owner_removed_app.py`.
- [ ] T125 [P] Add observability: structured logs and metrics per contracts/digest-and-metrics.md §7. Add `apps/api/plane/tests/unit/services/dashboard/test_logging_redaction.py` to verify no tokens, header names or values, addresses or work-item titles appear in logs.
- [ ] T126 Add the renderer integration test in `apps/digest-renderer/tests/test_render_widgets.py`. Add the renderer to `docker-compose-test.yml`. Check the image size and memory-per-render budget (research R8 risk).
- [ ] T127 Add the `dashboards` namespace to every locale in `packages/i18n/src/locales/*/dashboards.json` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`
- [ ] T128 Check that every new `.py`, `.ts` and `.tsx` file has the COPYRIGHT header (`COPYRIGHT_CHECK.md`)
- [ ] T129 Run the backend dashboard suite with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard`, then the full suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`
- [ ] T130 Run repo checks: `pnpm check`, `pnpm check:lint`, `pnpm check:types`, and `cd apps/api && uv run ruff check .`
- [ ] T131 Confirm `apps/api/migrations_lockfile.txt` matches the migration graph (`migration-check.yml` rule, AGENTS.md)
- [ ] T132 Privacy review gate: digest CSVs sent to external recipients include work-item titles (spec Assumptions, research §4 item 2). Record the sign-off in `specs/001-workspace-dashboards/research.md` §4 before beta. **Needs a human reviewer; code can merge without it, beta cannot ship without it.**
- [ ] T133 Document in the release notes that rotating `SECRET_KEY` makes stored header values unreadable, and that editors must re-enter them (research R6 open item)
- [ ] T134 Walk through quickstart.md scenarios V1 to V9 against the local stack and record the results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: depends on Foundational. This is the MVP.
- **US2 (Phase 4)**: depends on US1 (dashboard and widget endpoints). Independent of US3 to US6.
- **US3 (Phase 5)**: depends on US1 and US2, and on the renderer from Setup (T002, T076).
- **US4 (Phase 6)**: depends on US1 (widget endpoints), and on Foundational (secrets, settings). Independent of US2, US3, US5.
- **US5 (Phase 7)**: depends on US3 (T074, T075, T077: read-only route and render page) and US1 (data).
- **US6 (Phase 8)**: depends on US1 only.
- **Polish (Phase 9)**: depends on the stories it covers. T122 to T123 can follow US3 and US4. T127 to T134 wait until all stories land.

### Within Each User Story

- Tests are written with their implementation and must pass before the checkpoint.
- Models (Phase 2) before services, services before views, views before frontend.
- Each story ends with its checkpoint, which is the point to validate it independently.

### Parallel Opportunities

- Setup: T002 to T008 can run in parallel (different files).
- Foundational: T019, T020, T021, T022, T025, T026 and T027 can run in parallel after the models (T009 to T018) are done.
- Within each story: all test tasks marked [P] can run in parallel.
- Across stories: once Foundational and US1 are done, US2, US4 and US6 can proceed in parallel. US3 waits for US2. US5 waits for US3.

---

## Parallel Example: User Story 1

```bash
# Tests for US1, in parallel:
Task: "Unit tests for visibility intersection in apps/api/plane/tests/unit/services/dashboard/test_visibility.py"
Task: "Unit tests for widget query in apps/api/plane/tests/unit/services/dashboard/test_widget_query.py"
Task: "Contract tests for dashboard base in apps/api/plane/tests/contract/app/test_dashboard_base_app.py"

# Backend services for US1, after the tests exist:
Task: "visibility.py in apps/api/plane/services/dashboard/visibility.py"
Task: "precompute.py in apps/api/plane/services/dashboard/precompute.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1
4. **Stop and validate** against US1's independent test and quickstart V1 to V2
5. Demo: a dashboard of project-scoped charts, with the hidden-project notice

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: MVP
3. US2: co-edit and share
4. US3: digests (needs the renderer container running)
5. US4: external metrics
6. US5: public page and embeds (privacy review gate T132 applies before beta)
7. US6: presentation mode
8. Polish

---

## Notes

- [P] tasks touch different files and have no dependency on each other
- [Story] labels map each task to a spec user story for traceability
- Every constrained data-model field is cited in at least one implementing task (T009 to T016 and the story tasks that use them)
- Each story is independently completable and testable at its checkpoint
- Commit after each task or logical group, following repo conventions
- Digest CSVs to external recipients are the main privacy risk (T132)
