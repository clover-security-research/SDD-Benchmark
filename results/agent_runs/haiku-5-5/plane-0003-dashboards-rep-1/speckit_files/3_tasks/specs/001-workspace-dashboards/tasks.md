# Tasks: Workspace Dashboards (Custom Dashboards, Scheduled Digests & Sharing)

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and plan.md's Constitution Check calls for test-first tasks. Within each phase, write the test tasks first and confirm they fail before the implementation tasks.

**Organization**: Tasks are grouped by user story (US1–US6, in spec.md priority order) so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US6). Setup, Foundational and Polish tasks have no story label.
- Every task names exact file paths. Constrained fields cite `data-model.md` by `Entity.field`.

## Path Conventions

- Backend: `apps/api/plane/...` (models, app/space/license surfaces, utils, bgtasks, tests)
- Web: `apps/web/...` (routes, components, MobX store)
- Public pages and embeds: `apps/space/...`
- Shared widget renderers: `packages/blocks/src/dashboards/...`
- Strings: `packages/i18n/src/locales/<lang>/dashboards.json`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, module layout and namespaces that every later phase needs.

- [ ] T001 Add the pinned `matplotlib` dependency (Agg backend only) with `cd apps/api && uv add matplotlib==<latest stable>`; commit `apps/api/pyproject.toml` and `apps/api/uv.lock`; leave `required-version` unchanged (research R-4, plan Technical Context)
- [ ] T002 [P] Create the module and test directories with a `COPYRIGHT.txt` header on each new `.py` file: `apps/api/plane/utils/dashboards/__init__.py`, `apps/api/plane/app/views/dashboard/__init__.py`, `apps/api/plane/tests/unit/dashboards/__init__.py`, `apps/api/plane/tests/contract/dashboards/__init__.py`, `apps/api/plane/tests/integration/dashboards/__init__.py`; read `apps/api/plane/tests/TESTING_GUIDE.md` first and follow its marker and fixture conventions
- [ ] T003 [P] Create `packages/blocks/src/dashboards/` with an `index.ts` and register the `@plane/blocks/dashboards` subpath export in `packages/blocks/package.json` using the same pattern as the existing subpath exports
- [ ] T004 [P] Create `packages/i18n/src/locales/en/dashboards.json` with an empty root object and register the `dashboards` namespace the same way the other namespaces are registered in `packages/i18n/src/` (locate the namespace list first); locale mirroring happens in T097

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, the access policy, the activity service and the workspace settings and flag. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 Write failing model tests in `apps/api/plane/tests/unit/dashboards/test_models.py`: unique (`dashboard`, `member`) on DashboardMember; unique (`digest`, `email`) on DashboardDigestRecipient; unique (`workspace`, `key`) on WorkspaceFeatureFlag; one DashboardPublicLink per dashboard (`DashboardPublicLink.dashboard` OneToOne); unique (`widget`, `widget_version`) on DashboardSnapshot (`data-model.md` · `DashboardSnapshot.widget_version`)
- [ ] T006 Create models `Dashboard`, `DashboardMember`, `DashboardWidget` in `apps/api/plane/db/models/dashboard.py`, using the base class from `apps/api/plane/db/models/base.py`. Cite `data-model.md` for: `Dashboard.name` (varchar 255, required), `Dashboard.owner`, `Dashboard.access` (enum, default `private`), `Dashboard.default_filters`, `Dashboard.layout`, `Dashboard.last_opened_at`, `Dashboard.deleted_at`; `DashboardMember.role` (enum `editor`|`viewer`); `DashboardWidget.type` (enum of six types), `DashboardWidget.position` (12-column grid), `DashboardWidget.settings`, `DashboardWidget.version` (default 1), `DashboardWidget.value_history` (max 48 entries), `DashboardWidget.last_good_value`, `DashboardWidget.last_error`, `DashboardWidget.last_fetched_at`, `DashboardWidget.deleted_at`. Every model carries `workspace`.
- [ ] T007 Create the remaining models in `apps/api/plane/db/models/dashboard.py`: `DashboardSnapshot`, `DashboardPublicLink`, `DashboardDigest`, `DashboardDigestRecipient`, `DashboardDigestDelivery`, `DashboardActivity`, `DashboardWorkspaceSettings`, `WorkspaceFeatureFlag`. Cite `data-model.md` for `DashboardSnapshot.widget_version`, `DashboardPublicLink.slug` (unique, 32 chars), `DashboardDigest.frequency` (`daily`|`weekly`|`monthly`), `DashboardDigest.weekdays` (0–6), `DashboardDigest.day_of_month` (1–31), `DashboardDigest.time_zone`, `DashboardDigest.subject` (varchar 255), `DashboardDigestRecipient.is_external`, `DashboardDigestRecipient.email`, `DashboardDigestDelivery.status` (`running`|`sent`|`partial`|`failed`), `DashboardDigestDelivery.trigger` (`scheduled`|`manual`), `DashboardActivity.verb`, `DashboardWorkspaceSettings.internal_sources`, `DashboardWorkspaceSettings.allow_public_dashboards` (default true), `WorkspaceFeatureFlag.key`. Export all models from `apps/api/plane/db/models/__init__.py`.
- [ ] T008 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n dashboards_init`; commit the migration file and `apps/api/migrations_lockfile.txt` together; never hand-edit the lockfile; confirm `uv run python manage.py makemigrations --check --dry-run` reports nothing pending
- [ ] T009 [P] Add instance switches `ENABLE_PUBLIC_DASHBOARDS` and `ENABLE_EXTERNAL_METRIC_WIDGETS` (default `"1"`) to `apps/api/plane/utils/instance_config_variables/core.py` and expose them through `apps/api/plane/license/api/views/configuration.py` (FR-046, research R-6)
- [ ] T010 Write failing policy tests in `apps/api/plane/tests/unit/dashboards/test_policy.py`: role matrix from `contracts/app-api.md` (owner, editor as admin or member, viewer as member or guest, workspace admin who is not owner, anyone else gets not-visible); `Dashboard.access` values `private`, `specific`, `workspace` (FR-003); a guest cannot hold `DashboardMember.role` `editor`; visible project ids are active `ProjectMember` rows intersected with the widget's projects (research R-1); workspace flag `dashboards` defaults to enabled (FR-046)
- [ ] T011 Implement `apps/api/plane/utils/dashboards/policy.py`: role resolution; `can_view`, `can_edit`, `can_manage_sharing`, `can_manage_public`, `can_transfer`, `can_delete`, `can_duplicate` per the PRD §10 matrix (FR-044); `visible_project_ids(user, workspace, project_ids)` (membership-only, research R-1, delegating to the shared helper in `apps/api/plane/utils/analytics_visibility.py` created in T012; T012 may be implemented first); `dashboards_enabled(workspace)` reading `WorkspaceFeatureFlag` key `dashboards`; `public_dashboards_enabled()` and `external_metric_widgets_enabled()` reading the instance switches from T009. Access is evaluated on every call (FR-043). Not-visible is reported as 404, not 403.
- [ ] T012 Extract the Analytics visibility rule into `apps/api/plane/utils/analytics_visibility.py` (kept outside the dashboard package so Analytics does not import dashboard code), and have `DefaultAnalyticsEndpoint` in `apps/api/plane/app/views/analytic/base.py` (about line 264) call it. Run the existing Analytics tests before and after the change, and add a parity test showing identical results (research R-1 follow-up, R-10 #3). No behavior change.
- [ ] T013 Write failing tests and then implement `apps/api/plane/utils/dashboards/activity.py` with `record_activity(workspace, dashboard, actor, verb, payload)`. Allowed verbs are the `DashboardActivity.verb` values `dashboard.created`, `dashboard.deleted`, `dashboard.sharing_changed`, `dashboard.public_enabled`, `dashboard.public_disabled`, `dashboard.public_rotated`. The payload is sanitized: keys that would hold header values or work-item titles are rejected (FR-010, FR-045, research R-10 #4). Tests in `apps/api/plane/tests/unit/dashboards/test_activity.py`.
- [ ] T014 Implement the settings and flag endpoints in `apps/api/plane/app/views/dashboard/settings.py`, with a serializer in `apps/api/plane/app/serializers/dashboard.py` and routes in `apps/api/plane/app/urls/dashboard.py` registered in `apps/api/plane/app/urls/__init__.py`. Route is `GET`/`PATCH /api/workspaces/{slug}/settings/dashboards/`, workspace admin only, with fields `enabled`, `allow_public_dashboards`, `digest_sender_name`. Add a permission class that returns 404 when the `dashboards` flag is off (FR-046, FR-047). `internal_sources` validation is added in T053.

**Checkpoint**: Models, migration, policy, activity and settings are in place. User story work can now begin.

---

## Phase 3: User Story 1 - Build a dashboard from project widgets and see it respect project visibility (Priority: P1) 🎯 MVP

**Goal**: A member can create a dashboard, add Number, Bar, Line, Pie/Donut and Table widgets over projects, apply dashboard-level and widget-level filters, and see totals computed only over projects that the viewer can open. Each widget offers View as table, PNG and CSV downloads, and clicking a slice drills into the app.

**Independent Test**: Create a dashboard as member A with a Bar chart over P1 and P2 and a Number widget. Open it as B (members of P1 and P2) and as the guest (member of P1 only). The totals differ exactly by the P2 work the guest cannot open. Dashboard-level filters change every Plane-data widget. A viewer's filter change is not saved.

### Tests for User Story 1 ⚠️ (write first, confirm they fail)

- [ ] T015 [US1] Write failing contract tests in `apps/api/plane/tests/contract/dashboards/test_dashboard_crud.py` for `POST /dashboards/` (201, requester becomes owner, guest gets 403), `GET /dashboards/` (list shape and `next_cursor`), `GET /dashboards/{id}/` (`DashboardDetail` with `can` flags), `PATCH /dashboards/{id}/` for name, description, icon and `default_filters`, and 404 for a dashboard the requester cannot view (`contracts/app-api.md`)
- [ ] T016 [P] [US1] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_widget_settings.py`: `DashboardWidget.settings` requires `project_ids` with at least one project chosen from the owner's projects (FR-013); `measure` is one of `work_item_count`, `estimate_points`, `cycle_progress`; `group_by` is one of the nine values in FR-012 and is ignored for `number`; Table `table_limit` ≤ 50 and `table_columns`; `DashboardWidget.position` grid rule (`0 ≤ x`, `x + w ≤ 12`, `w ≥ 1`, `h ≥ 1`); creating the 25th active widget is refused (`DashboardWidget.type` at most 24 per dashboard, FR-005)
- [ ] T017 [P] [US1] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_query.py`: visible-project scoping; dashboard-level filters (`date_range`, `priority`, `label_ids`, `assignee_ids`) apply to every Plane-data widget (FR-006); widget-level filters; archived project appears in `projects_excluded` while non-member projects are never listed (`contracts/app-api.md`); Table returns at most 50 rows with only the chosen columns
- [ ] T018 [P] [US1] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_cache.py`: key includes `DashboardWidget.version`, settings hash, date range, time zone and a sorted-project scope hash; TTL is 600 seconds (FR-017); editing a widget (version bump) makes earlier entries unmatched; two viewers with the same project set share an entry; a guest never reads a wider member entry (research R-3)
- [ ] T019 [P] [US1] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_csv_export.py` and `apps/api/plane/tests/unit/dashboards/test_charts_png.py`: CSV columns `id,title,state,assignee,due_date` limited to visible projects (FR-015); PNG bytes for Number, Bar, Line and Pie with a light theme (FR-028); matplotlib uses the Agg backend
- [ ] T020 [P] [US1] Write the failing integration test `apps/api/plane/tests/integration/dashboards/test_visibility_totals.py` covering US1 acceptance scenarios 1–6: owner, member B and guest totals; the guest's Bar counts only P1 work; a viewer's filter change is not saved (FR-007); dashboard-level filter changes all Plane-data widgets

### Implementation for User Story 1

- [ ] T021 [US1] Implement serializers in `apps/api/plane/app/serializers/dashboard.py`: `DashboardSummary`, `DashboardDetail`, `DashboardCreateSerializer` (`Dashboard.name` required, FR-001), `WidgetView` (viewer variant has no header fields; the external header allow-list is extended in T059), and `WidgetSettingsSerializer` enforcing `DashboardWidget.settings` for Plane-data types and `DashboardWidget.position` as in T016
- [ ] T022 [US1] Implement dashboard views in `apps/api/plane/app/views/dashboard/dashboard.py`: list (cursor, `per_page` ≤ 100, `filter=owned|shared|all`), create (workspace admin or member only, guests get 403, creator is `Dashboard.owner`, records `dashboard.created`), retrieve (sets `Dashboard.last_opened_at`), PATCH for name, description, icon and `default_filters` (owner or editor). Register routes in `apps/api/plane/app/urls/dashboard.py`.
- [ ] T023 [US1] Implement widget views in `apps/api/plane/app/views/dashboard/widget.py`: POST create (owner or editor, refused with 422 at 24 active widgets, starts at `DashboardWidget.version` 1), PATCH (changing `settings` bumps `version`, changing only `position` does not), DELETE (soft delete via `DashboardWidget.deleted_at`), and PATCH `/layout/` for bulk position updates that must satisfy the grid rule. Depends on T021.
- [ ] T024 [US1] Implement `apps/api/plane/utils/dashboards/query.py`: compute Number, Bar, Line, Pie and Table over the viewer's visible projects by reusing `apps/api/plane/utils/build_chart.py` (`get_x_axis_field`, `build_analytics_chart`) and `apps/api/plane/utils/analytics_plot.py`. Support the measures `work_item_count`, `estimate_points` and `cycle_progress`; if `build_chart.py` does not cover the last two, add a measure parameter to it rather than a parallel path (research R-2, R-10 #1). Apply dashboard-level and widget-level filters and the Table row listing (limit ≤ 50). Report only archived projects in `projects_excluded`.
- [ ] T025 [US1] Implement `apps/api/plane/utils/dashboards/cache.py` with the Redis key `dash:wres:{widget_id}:{widget_version}:{sha256(settings_json)}:{date_range}:{tz}:{viewer_scope_hash}`, TTL 600 s, where `viewer_scope_hash` is a hash of the sorted visible project ids (research R-3, FR-017)
- [ ] T026 [US1] Implement GET `/dashboards/{id}/widgets/{widget_id}/data/` in `apps/api/plane/app/views/dashboard/widget.py`: visibility via policy, cache lookup, then query. Returns the response in `contracts/app-api.md` with `cache: hit|miss` and `computed_at`, and the Table variant with `row_count`. Depends on T024 and T025.
- [ ] T027 [US1] Implement `apps/api/plane/utils/dashboards/csv_export.py` (columns `id,title,state,assignee,due_date`, visible projects only). Add a comment marking it as the single decision point for digest CSV exposure (research R-9). Expose GET `/dashboards/{id}/widgets/{widget_id}/export.csv` in `apps/api/plane/app/views/dashboard/widget.py`, available to any viewer (FR-015).
- [ ] T028 [P] [US1] Implement `apps/api/plane/utils/dashboards/charts_png.py`: matplotlib with the Agg backend, light theme, PNG renderers for Number, Bar, Line and Pie. Expose GET `/dashboards/{id}/widgets/{widget_id}/export.png` in `apps/api/plane/app/views/dashboard/widget.py` (FR-015). Digests reuse this renderer in US4.
- [ ] T029 [P] [US1] Implement `apps/web/store/dashboard.store.ts` (MobX): list, detail, widgets, per-widget data, and a client-only viewer filter state that is never persisted (FR-007). Register it in the existing web root store.
- [ ] T030 [P] [US1] Implement `NumberWidget`, `BarWidget`, `LineWidget` and `PieWidget` in `packages/blocks/src/dashboards/` using recharts and `@makeplane/propel` primitives, with a vitest unit test for each (`packages/blocks` runs `vitest run --project=unit --project=dom`)
- [ ] T031 [P] [US1] Implement `TableWidget` in `packages/blocks/src/dashboards/TableWidget.tsx` (chosen columns, max 50 rows, no drill-in prop) with a vitest unit test
- [ ] T032 [US1] Add the dashboards list page `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` with the create dialog (name, description, icon; FR-001), and the viewer page `dashboards/[dashboardId]/page.tsx` with the 12-column grid, components in `apps/web/components/dashboards/`. Depends on T029 and T030/T031.
- [ ] T033 [US1] Add the widget editor `apps/web/components/dashboards/widget-editor.tsx`: type picker, title, project picker limited to the owner's projects (FR-013), measure, group-by, widget filters, Table columns and limit, and drag/resize on the 12-column grid. Show a clear message at the 24-widget limit.
- [ ] T034 [US1] Add the dashboard filter bar in `apps/web/components/dashboards/dashboard-filter-bar.tsx`: date range, priority, label and assignee. Editors save via PATCH `default_filters`; viewers change filters on the client only (FR-006, FR-007).
- [ ] T035 [US1] Add the widget action menu (View as table, Download PNG, Download CSV; FR-015) in `apps/web/components/dashboards/widget-actions.tsx`. Clicking a bar or pie slice opens the existing in-app work-item list with the matching filter query parameters (FR-016); locate the issue list filter URL format first.
- [ ] T036 [US1] Add the "Dashboards" item to the workspace sidebar, shown only when the `dashboards` flag is on, using the existing `workspace_dashboards` text (FR-047, spec Assumptions). Locate the workspace sidebar component under `apps/web/` first.
- [ ] T037 [US1] Add the US1 English strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Story 1 works on its own. A member can build a dashboard whose totals respect project visibility, and the independent test in T020 passes.

---

## Phase 4: User Story 2 - Share a dashboard and invite co-editors (Priority: P1)

**Goal**: The owner sets access (Private, Specific people, Workspace), adds editors and viewers (guests can be viewers, never editors), transfers ownership, and deletes dashboards. Removing a person takes effect on their next request.

**Independent Test**: As the owner, set access to Specific people with one member and one guest, add one editor, then check view, edit and sharing rights for each person. Set access to Private and confirm the guest and the unlisted member get 404 on their next request.

### Tests for User Story 2 ⚠️ (write first, confirm they fail)

- [ ] T038 [US2] Write failing contract tests in `apps/api/plane/tests/contract/dashboards/test_sharing.py`: PATCH `access` by owner or workspace admin (editor gets 403); GET, POST and DELETE on `/dashboards/{id}/members/`; a guest added as editor gets 422; a duplicate member gets 409; a viewer adding a widget gets 403 and nothing changes; `POST /dashboards/{id}/transfer/` returns 200, or 422 for an ineligible target (`contracts/app-api.md`)
- [ ] T039 [P] [US2] Write the failing integration test `apps/api/plane/tests/integration/dashboards/test_sharing_access.py` covering US2 acceptance scenarios 1–7: Specific people with a guest sees only P1 data; Workspace access lets a guest view without a seat; Private returns 404 on the next request; removal takes effect immediately; transfer makes the previous owner an editor
- [ ] T040 [P] [US2] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_ownership.py` for `transfer_dashboards_on_removal(workspace, removed_user, admin)`: ownership passes to the admin, the removed user is dropped from `DashboardMember`, digests and public links keep working, and an activity row is written; a guest is not eligible as owner

### Implementation for User Story 2

- [ ] T041 [US2] Implement the members service and views in `apps/api/plane/app/views/dashboard/members.py` with serializers in `apps/api/plane/app/serializers/dashboard.py`: `DashboardMember.role` (`editor`|`viewer`); a guest cannot be `editor` (422); unique (`dashboard`, `member`) (409); removal is effective on the next request. Owner or workspace admin only (FR-044).
- [ ] T042 [US2] Implement PATCH `access` in `apps/api/plane/app/views/dashboard/dashboard.py` for `Dashboard.access` (`private`|`specific`|`workspace`), owner or workspace admin only, and record `dashboard.sharing_changed` (FR-003, FR-044, FR-045)
- [ ] T043 [US2] Implement POST `/dashboards/{id}/transfer/` in `apps/api/plane/app/views/dashboard/dashboard.py`: the new `Dashboard.owner` must be a workspace admin or member (not a guest, not the current owner); the previous owner becomes a `DashboardMember` with role `editor` in the same transaction (FR-002). Records an activity row.
- [ ] T044 [US2] Implement DELETE `/dashboards/{id}/` in `apps/api/plane/app/views/dashboard/dashboard.py` as a soft delete (`Dashboard.deleted_at`) by owner or workspace admin, and record `dashboard.deleted`. Add `stop_dashboard_outputs(dashboard)` in `apps/api/plane/utils/dashboards/ownership.py`; it disables the public link and pauses digests. US4 and US5 extend it when those features exist (FR-010, spec Edge Cases).
- [ ] T045 [US2] Implement `transfer_dashboards_on_removal(workspace, removed_user, admin)` in `apps/api/plane/utils/dashboards/ownership.py` (spec Assumptions, research R-10 #6) and call it from the workspace member removal handler. Locate the DELETE handler for workspace members under `apps/api/plane/app/views/workspace/` first.
- [ ] T046 [P] [US2] Implement `apps/web/components/dashboards/sharing-dialog.tsx`: access radio (Private, Specific people, Workspace), a people picker for viewers and editors (guests appear as viewers only), and the owner transfer action. Add the sharing actions to `apps/web/store/dashboard.store.ts`.
- [ ] T047 [US2] Gate controls by role in `apps/web/components/dashboards/`: viewers and guests see no edit controls; editors see widget and digest controls but not sharing or transfer. Drive this from the `can` flags in `DashboardDetail`.
- [ ] T048 [US2] Add the US2 English strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1 and 2 both work. Sharing, co-editing, transfer and removal are enforced by the server.

---

## Phase 5: User Story 3 - Show an external metric next to Plane charts (Priority: P2)

**Goal**: An External metric widget reads one number from a JSON HTTP endpoint with an optional header. It supports Test connection, keeps the last good value on failure, and never exposes the header to viewers. SSRF protections apply.

**Independent Test**: Configure an external widget against a test JSON endpoint that requires a header. Confirm Test connection returns the status and body excerpt, the value shows after save, and after the endpoint fails the widget shows the last good value with a badge whose tooltip gives the status and excerpt.

### Tests for User Story 3 ⚠️ (write first, confirm they fail)

- [ ] T049 [P] [US3] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_external_guard.py`: localhost, non-http(s) schemes, and loopback, link-local, unspecified and multicast addresses are refused even when listed in `DashboardWorkspaceSettings.internal_sources` (research R-5, FR-021, FR-022); a listed private address is allowed (FR-022); every redirect hop is re-validated (FR-020); the response cap is 1 MB and the timeout is 10 s (FR-023)
- [ ] T050 [P] [US3] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_secrets.py`: the header value is encrypted at rest (`header_value_encrypted`); viewer serializers never contain `header_name` or the value; the test endpoint never echoes `header_value`
- [ ] T051 [P] [US3] Write failing contract tests in `apps/api/plane/tests/contract/dashboards/test_external.py`: POST `/dashboards/{id}/widgets/external/test/` returns `http_status`, `body_excerpt` ≤ 4096 bytes, `value` and `path_found`; 422 with a `reason` for non-http(s), localhost, blocked address, redirect to a blocked address, non-JSON, over 1 MB, or timeout; omitting `header_value` with `widget_id` reuses the stored header; a viewer response has no header fields; `DashboardWidget.settings.refresh_minutes` accepts only 5, 15 or 60
- [ ] T052 [P] [US3] Write the failing integration test `apps/api/plane/tests/integration/dashboards/test_external_refresh.py`: after a success followed by a failure, `DashboardWidget.last_good_value` is kept and `last_error` is set to `{status, body_excerpt, reason, at}`; `DashboardWidget.value_history` is capped at 48 entries; a redirect to link-local is refused (US3 scenarios 1–7)

### Implementation for User Story 3

- [ ] T053 [US3] Extend `apps/api/plane/app/views/dashboard/settings.py` and its serializer with `DashboardWorkspaceSettings.internal_sources` validation: host syntax or CIDR checked with `ipaddress.ip_network`; loopback and link-local entries are rejected with 422 (FR-022, research R-5)
- [ ] T054 [US3] Implement `apps/api/plane/utils/dashboards/external_fetch.py` on top of `apps/api/plane/utils/url_security.py` (`pinned_fetch_following_redirects`, `read_capped_body`) and `apps/api/plane/utils/ip_address.py` (`validate_url`). Pass `allowed_ips` and `allowed_hosts` from Internal sources. Reject loopback, link-local, unspecified and multicast addresses before consulting the allow-list. Reject non-http(s) schemes and `localhost` (webhook rules). Timeout 10 s, body cap 1 MB, `max_redirects` 5 (research R-5, FR-020, FR-021, FR-023).
- [ ] T055 [US3] Implement `apps/api/plane/utils/dashboards/secrets.py` with `cryptography` symmetric encryption for the header value stored as `header_value_encrypted` in `DashboardWidget.settings`. Decrypt only on owner and editor requests (research R-10 #8, FR-025).
- [ ] T056 [US3] Add external widget save validation in `apps/api/plane/app/serializers/dashboard.py`: `DashboardWidget.settings.url` must be http(s), not localhost, and not a private address outside Internal sources (US3 scenario 5 message); `refresh_minutes` ∈ {5, 15, 60}; `json_path`, `unit` and `show_trend`. On update with no `header_value`, keep the stored header (US3 scenario 2).
- [ ] T057 [US3] Implement POST `/dashboards/{id}/widgets/external/test/` in `apps/api/plane/app/views/dashboard/external.py` (owner or editor, completes within 10 s, `contracts/app-api.md` response shape, never echoes the header value)
- [ ] T058 [US3] Implement `apps/api/plane/bgtasks/dashboard_external_task.py`: refresh due External widgets per `refresh_minutes`; on success set `last_good_value` and append to `value_history` (cap 48); on failure set `last_error` and keep the last good value. Register the beat entry `refresh-external-metrics` in `apps/api/plane/celery.py`. Gate on `ENABLE_EXTERNAL_METRIC_WIDGETS` (FR-024).
- [ ] T059 [US3] Update the viewer serializer in `apps/api/plane/app/serializers/dashboard.py`: viewers get `status`, `last_good_value`, and `last_error` with `reason`. Only owners and editors get the excerpt and `header_name` with a masked value. The value is never returned (FR-024, FR-025).
- [ ] T060 [P] [US3] Implement `packages/blocks/src/dashboards/ExternalMetricWidget.tsx` with the optional trend line from `show_trend`, and a warning badge whose tooltip shows status and excerpt to owners and editors, and reason only to others. Add a vitest unit test.
- [ ] T061 [US3] Add the external settings form to `apps/web/components/dashboards/external-settings.tsx`: URL, header name and masked value, JSON path, unit, refresh interval, and a Test connection button that shows the status and excerpt. The header stays filled when only the path changes (FR-019).
- [ ] T062 [US3] Add the Internal sources settings section (list of hosts and CIDR ranges, validation errors displayed) to the workspace dashboards settings page. Locate the existing workspace settings route pattern under `apps/web/app/(all)/[workspaceSlug]/settings/` first. Add the `digest_sender_name` field here as well, for US4.
- [ ] T063 [US3] Add the US3 English strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1–3 work. External metrics are fetched safely and the header stays hidden from viewers.

---

## Phase 6: User Story 4 - Receive a scheduled digest by email, including people outside Plane (Priority: P2)

**Goal**: Owners and editors create up to 5 digests per dashboard. Each digest sends one email per recipient at the scheduled time, with light-theme widget pictures, numbers in the text, a CSV per Table widget and an unsubscribe link. Send now is supported, and every send is recorded.

**Independent Test**: Create a digest scheduled one minute ahead with one member and one external address. Confirm both get an email with pictures, numbers and a Table CSV. Press Send now and confirm immediate delivery. Unsubscribe the external address and confirm the next digest still goes to the member.

### Tests for User Story 4 ⚠️ (write first, confirm they fail)

- [ ] T064 [P] [US4] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_schedule.py`: daily; weekly on `DashboardDigest.weekdays` (0–6); monthly on `DashboardDigest.day_of_month` (1–31), where shorter months send on the last day; DST spring-forward sends at the first instant after the change; fall-back sends once; `next_run_at` is stored in UTC (`DashboardDigest.time_zone`, IANA, defaults to the workspace time zone)
- [ ] T065 [P] [US4] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_digest_limits.py`: at most 5 digests per dashboard, checked under a row lock on create (`DashboardDigest`); at most 20 external recipients (`DashboardDigestRecipient.is_external`); unique (`digest`, `email`); a member recipient is a workspace member
- [ ] T066 [P] [US4] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_unsubscribe.py`: the token uses the `dashboards.digest.unsubscribe` salt with payload `{digest_id, recipient_id}` and no email; an invalid or foreign token returns the generic "link not valid" response
- [ ] T067 [P] [US4] Write failing contract tests in `apps/api/plane/tests/contract/dashboards/test_digest_email.py` against `contracts/digest-email.md`: subject ≤ 255 characters; text part holds widget numbers and the unsubscribe URL; HTML holds one inline `cid:` PNG per Number, Bar, Line and Pie widget with alt text; Table shows row count and "CSV attached"; one CSV per Table named `{dashboard-slug}-{table-title-slug}-{YYYYMMDD}.csv`; `From` uses the sender name, defaulting to the workspace name
- [ ] T068 [US4] Write the failing integration test `apps/api/plane/tests/integration/dashboards/test_digest_delivery.py` (Django locmem mail backend): one email per recipient; trigger `scheduled` recorded; Send now returns 202 and records trigger `manual` with `recipient_count`; an unsubscribed recipient is skipped only for that digest; a refused address sets `DashboardDigestRecipient.bounced_at` and increments `failed_count` while others still get the email; a PNG render failure still sends the text with a note (US4 scenarios 1–8)

### Implementation for User Story 4

- [ ] T069 [US4] Implement `apps/api/plane/utils/dashboards/schedule.py`: next-run computation with `zoneinfo`, covering the daily, weekly, monthly and DST rules from T064 (`DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.time_zone`)
- [ ] T070 [US4] Implement the digest service, serializers and views: `apps/api/plane/app/views/dashboard/digest.py` with `apps/api/plane/app/serializers/dashboard.py` serializers. GET and POST `/dashboards/{id}/digests/` (at most 5, row lock; at most 20 external emails, 422 on the 21st; member recipients must be workspace members); PATCH and DELETE (schedule changes recompute `next_run_at`); POST `send-now/` (202, records a `DashboardDigestDelivery` row); GET `deliveries/`. Owner or editor only (FR-026, FR-027, FR-031, FR-033).
- [ ] T071 [US4] Implement `apps/api/plane/utils/dashboards/snapshot.py`: computes the owner-view payload for each widget once per digest run, stored as `DashboardSnapshot` (unique `widget`, `widget_version`), using the owner's visible projects (FR-029). Deletes old versions. Rows are kept only for the CSV path.
- [ ] T072 [P] [US4] Add the digest email templates `apps/api/templates/emails/dashboards/digest.html` and `apps/api/templates/emails/dashboards/digest.txt`: light theme, inline `cid:` images with alt text equal to the widget title and key number, and the unsubscribe link in both parts
- [ ] T073 [US4] Implement the sending tasks in `apps/api/plane/bgtasks/dashboard_digest_task.py`: `dispatch_due_digests` (due `next_run_at`, one snapshot per digest, fan-out per recipient) and `send_digest_to_recipient` (`render_to_string`, `EmailMultiAlternatives`, `get_connection`, following `apps/api/plane/bgtasks/forgot_password_task.py`). Skip unsubscribed recipients. Set `bounced_at` on SMTP refusal. Update `DashboardDigestDelivery` counts and `status`. A paused or deleted digest is not sent. Register the beat entry `dispatch-due-dashboard-digests` (every minute) in `apps/api/plane/celery.py` (FR-030, FR-032, research R-7).
- [ ] T074 [US4] Implement the anonymous unsubscribe endpoints in `apps/api/plane/space/views/dashboard.py` with routes in `apps/api/plane/space/urls/dashboard.py`: GET confirmation, POST sets `DashboardDigestRecipient.unsubscribed_at` on that recipient row only (FR-032, SC-011)
- [ ] T075 [P] [US4] Add the unsubscribe page `apps/space/app/digests/unsubscribe/[token]/page.tsx` (works without sign-in; generic error for an invalid token)
- [ ] T076 [US4] Add the digests panel in `apps/web/components/dashboards/digests/`: list up to 5, the schedule form (subject, frequency, weekdays or day of month, send time, time zone defaulting to the workspace zone), member picker, external email input capped at 20, Send now, and deliveries with trigger, recipient count and bounces
- [ ] T077 [US4] Add the US4 English strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1–4 work. Digests reach members and external recipients on time, and every send is recorded.

---

## Phase 7: User Story 5 - Publish a dashboard on a public page or embed it in a wiki (Priority: P2)

**Goal**: Owners and workspace admins can turn on Public access. This produces a read-only page and an iframe embed that show charts and totals only, with no titles, comments or contact details. Rotate and disable take effect immediately. Embeds expire after 365 days.

**Independent Test**: Turn on Public access. Open the page logged out and load the embed in a test page. Confirm charts render, totals match the owner's view, and no titles, comments or contact details appear. Rotate the link and confirm the old link fails. Turn Public access off and confirm the page and embeds stop.

### Tests for User Story 5 ⚠️ (write first, confirm they fail)

- [ ] T078 [US5] Write failing contract tests in `apps/api/plane/tests/contract/dashboards/test_public_contract.py` for the allow-list in `contracts/public-and-embed.md`: no work-item titles, comments, rows, person fields, emails or header data; Table shows `row_count` only; assignee groups become "Assignee 1", "Assignee 2" in stable order; external `last_error` reduced to `{status: "warning"}`; unknown, rotated and disabled links all return the same 404 `not_available`
- [ ] T079 [P] [US5] Write failing unit tests in `apps/api/plane/tests/unit/dashboards/test_embed_token.py`: the `dashboards.embed` salt; the payload carries `dashboard_id` and `link_version`; valid only while age ≤ 365 days (FR-041); invalid after rotation or disable (FR-039, FR-040)
- [ ] T080 [P] [US5] Write the failing integration test `apps/api/plane/tests/integration/dashboards/test_public_lifecycle.py`: enabling needs both `DashboardWorkspaceSettings.allow_public_dashboards` and the instance switch (403 with a reason); rotate invalidates the old slug and earlier embeds; disable stops the page and embeds immediately (SC-007); a 365-day-old token is refused; public totals match the owner snapshot (US5 scenarios 1–8)

### Implementation for User Story 5

- [ ] T081 [US5] Implement `apps/api/plane/utils/dashboards/embed_token.py` with `django.core.signing` (`TimestampSigner`, salt `dashboards.embed`) carrying `{dashboard_id, link_version}`. Accept only when age ≤ 365 days, the link is enabled, and `DashboardPublicLink.link_version` matches (FR-041).
- [ ] T082 [US5] Implement the authenticated public-link endpoints in `apps/api/plane/app/views/dashboard/public.py` with routes in `apps/api/plane/app/urls/dashboard.py`: GET `/public/` (`link_allowed` and `reason`); POST `/public/` (owner or workspace admin, requires `confirm_owner_view`, records `dashboard.public_enabled`); POST `/public/rotate/` (new `DashboardPublicLink.slug` from `secrets.token_urlsafe(16)`, `link_version` +1, records `dashboard.public_rotated`); DELETE `/public/` (`is_enabled` false, `link_version` +1, records `dashboard.public_disabled`); POST `/public/embed/` (owner or editor, returns a 365-day code and `expires_at`). Extend `stop_dashboard_outputs` in `apps/api/plane/utils/dashboards/ownership.py` to disable the link (FR-034 to FR-036, FR-039 to FR-041).
- [ ] T083 [US5] Implement the anonymous read endpoints in `apps/api/plane/space/views/dashboard.py` with routes in `apps/api/plane/space/urls/dashboard.py`: GET `/api/public/dashboards/{slug}/` and GET `/api/public/dashboards/embed/{token}/`. Use an allow-list serializer and read `DashboardSnapshot`; on a miss, compute once under a lock. Set `Cache-Control: public, max-age=60` and `X-Robots-Tag: noindex`, and apply per-IP throttling (FR-037, FR-038, FR-042, `contracts/public-and-embed.md`).
- [ ] T084 [US5] Implement `apps/api/plane/bgtasks/dashboard_refresh_task.py`: every 10 minutes, batch-refresh snapshots for dashboards with an enabled public link or an active digest, plus dashboards opened in the last 24 hours (research R-10 #7). Prune old snapshot versions. Register `refresh-dashboard-snapshots` in `apps/api/plane/celery.py`.
- [ ] T085 [P] [US5] Make the widget renderers in `packages/blocks/src/dashboards/` accept a `readOnly` mode that removes drill-in and export and shows only the row count for Table. Add vitest coverage.
- [ ] T086 [P] [US5] Add the public page `apps/space/app/dashboards/[publicSlug]/page.tsx` (read-only, no chrome, no drill-in or export, "not available" state) and the embed route `apps/space/app/embed/dashboards/[embedToken]/page.tsx` with `Content-Security-Policy: frame-ancestors *` and no other relaxed framing headers
- [ ] T087 [US5] Add the public access panel `apps/web/components/dashboards/public-access.tsx`: enable with a confirmation dialog that says totals include all of the owner's projects; copy link; copy embed code (owner and editors); rotate; disable; explained unavailable state when `allow_public_dashboards` is off (US5 scenario 8)
- [ ] T088 [US5] Add the US5 English strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: User Stories 1–5 work. Public and embedded views share numbers but no work-item data, and revocation is immediate.

---

## Phase 8: User Story 6 - Duplicate a dashboard and present it on a screen (Priority: P3)

**Goal**: A viewer can duplicate a dashboard into their own copy with widgets and settings (including external header, owner-only), without digests, public access or other people's roles. Anyone who can view can enter presentation mode, which is full screen, hides chrome and refreshes every 5 minutes.

**Independent Test**: Duplicate a dashboard with an external widget. Confirm the copy has the same widgets and settings, is owned by the duplicator, and has no digests, public access or editors. Open presentation mode and confirm it fills the screen and refreshes every 5 minutes.

### Tests for User Story 6 ⚠️ (write first, confirm they fail)

- [ ] T089 [US6] Write failing contract and integration tests in `apps/api/plane/tests/contract/dashboards/test_duplicate.py`: POST `/dashboards/{id}/duplicate/` by a viewer returns 201 with the requester as `Dashboard.owner`; all widgets copied with their settings; the external header is kept for the copy's owners and editors and never returned to viewers (US6 scenario 2); digests, public link and members are not copied; the copy counts toward the 24-widget rule (FR-008)
- [ ] T090 [P] [US6] Write a failing vitest unit test in `packages/blocks/src/dashboards/presentation.test.ts` that the presentation refresh interval is exactly 5 minutes (FR-009)

### Implementation for User Story 6

- [ ] T091 [US6] Implement the duplicate service and endpoint in `apps/api/plane/app/views/dashboard/dashboard.py` (or a helper in `apps/api/plane/utils/dashboards/`): copies `DashboardWidget` rows including external settings only; default name "<name> (copy)"; the requester becomes owner (FR-008, `contracts/app-api.md`)
- [ ] T092 [P] [US6] Implement `presentation.ts` in `packages/blocks/src/dashboards/` exporting the 5-minute refresh constant, to satisfy T090
- [ ] T093 [US6] Add the duplicate action to the dashboard list and viewer in `apps/web/components/dashboards/` and navigate to the copy
- [ ] T094 [US6] Add presentation mode at `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/present/page.tsx`: full screen via the Fullscreen API, navigation and editing controls hidden, data refreshed every 5 minutes through the store (FR-009, US6 scenarios 3–4)
- [ ] T095 [US6] Add the US6 English strings to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: All six user stories work independently.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, translations, documentation, quality gates and the GA checks.

- [ ] T096 [P] Implement `apps/api/plane/utils/dashboards/metrics.py` and record the FR-048 metrics (dashboards created per workspace, weekly viewers per dashboard, digests sent per week, share with public access on, embeds loaded per week, widget compute time, cache hit rate, refresher run duration, external fetch success and latency per workspace), instrumented in `cache.py`, `query.py`, `dashboard_digest_task.py`, `dashboard_external_task.py` and the public endpoints
- [ ] T097 [P] Add the dashboards strings to every locale with the `translate` skill, mirroring `packages/i18n/src/locales/en/dashboards.json`
- [ ] T098 Run `pnpm --filter=@plane/i18n sync:check --ci` and fix any mismatch
- [ ] T099 [P] Write the help-center articles (building, digests, embedding; PRD §11). Find the in-repo help content first; if none exists in the repository, list the articles as an out-of-repo follow-up in the PR description.
- [ ] T100 [P] Run `pnpm fix`, then `pnpm check:lint` and `pnpm check:types`, and fix any issues in `apps/web`, `apps/space` and `packages/blocks`
- [ ] T101 Run the backend checks: `cd apps/api && uv run ruff check .`, `uv run python manage.py makemigrations --check --dry-run`, and the full suite `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` (see `apps/api/tests/RUNNING_TESTS.md`)
- [ ] T102 [P] Check that every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`)
- [ ] T103 Re-run the existing Analytics tests to confirm the visibility extraction in T012 changed no results
- [ ] T104 Run the performance checks in `quickstart.md` section 5 against the test stack (SC-002, SC-003, SC-005, SC-008, SC-010) and record the results in the PR description
- [ ] T105 Run the security checkpoints in `quickstart.md` section 6: the public and embed boundary sweep (SC-006), SSRF redirects to loopback and link-local (FR-020, FR-022), header secrecy sweep (FR-025), and the digest CSV decision (research R-9) reviewed with `/security-review` before GA. If the review rejects the risk, the fallback is a one-function change in `csv_export.py` (drop CSVs for external recipients).
- [ ] T106 Run the end-to-end validation in `quickstart.md` section 4 for US1–US6 and record the outcome of each step in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3–8)**: Depend on Foundational. US1 and US2 are both P1 and can run in parallel after Foundational. US3, US4 and US5 are P2. US6 is P3.
- **Polish (Final Phase)**: Depends on all user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after Foundational. Uses the policy from Foundational. Its UI integrates with US1's dashboard views.
- **US3 (P2)**: Uses the widget settings and serializers from US1 (T021, T023). Independent of US2 beyond the policy.
- **US4 (P2)**: Uses US1 for widgets, CSV (T027) and PNG (T028). Uses US2 member rules for recipients. The `stop_dashboard_outputs` hook (T044) is extended here.
- **US5 (P2)**: Uses US1 compute and the snapshot service from US4 (T071). Its `stop_dashboard_outputs` extension (T082) follows T044.
- **US6 (P3)**: Uses US1 widgets and US3 external settings (the header is copied). Uses US2 rules so digests, public access and members are not copied.

### Within Each User Story

- Test tasks come first, and must fail before implementation starts.
- Models before services, services before endpoints, endpoints before web UI.
- The story is complete before moving to the next priority.

### Parallel Opportunities

- Setup: T002, T003 and T004 touch separate directories.
- Foundational: T009 can run alongside T005–T008.
- US1: the test tasks T016–T019 touch separate files. Renderers T030 and T031 touch separate files. T028 is separate from the query work.
- US2: T039 and T040 run alongside T038. T046 is web-only.
- US3: T049–T052 run together. T060 is a separate package.
- US4: T064–T067 run together. T072 and T075 run separately.
- US5: T079 and T080 run together. T085 and T086 touch separate packages.
- US6: T090 and T092 touch packages/blocks and do not conflict with the API tasks.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 test tasks together (separate files, all failing first):
Task: "Unit tests for widget settings in apps/api/plane/tests/unit/dashboards/test_widget_settings.py"
Task: "Unit tests for query scoping in apps/api/plane/tests/unit/dashboards/test_query.py"
Task: "Unit tests for cache keys in apps/api/plane/tests/unit/dashboards/test_cache.py"
Task: "Unit tests for CSV and PNG in apps/api/plane/tests/unit/dashboards/test_csv_export.py and test_charts_png.py"

# Launch the renderers together (separate packages/blocks files):
Task: "NumberWidget, BarWidget, LineWidget, PieWidget in packages/blocks/src/dashboards/"
Task: "TableWidget in packages/blocks/src/dashboards/TableWidget.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run the US1 independent test (T020) and the US1 steps in `quickstart.md`
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: the foundation is ready
2. US1 (P1): build and visibility (MVP)
3. US2 (P1): sharing and co-editing, required for the first beta
4. US3 (P2): external metric widgets
5. US4 (P2): digests
6. US5 (P2): public pages and embeds
7. US6 (P3): duplicate and presentation mode
8. Polish: metrics, translations, quality gates, load and security checks

---

## Notes

- **Task checklist format**: every task starts with `- [ ] Txxx`. Setup, Foundational and Polish tasks have no story label. Story phases always carry `[USn]`.
- **Test-first**: test tasks are written before the implementation tasks they cover, and must fail first.
- **Frontend test runner**: only `packages/blocks` has a `test` script (vitest). `apps/web` and `apps/space` have none, so logic that needs unit tests is placed in `packages/blocks` or covered by API tests. Do not add a new test runner without a reason.
- **Decision, PNG placement**: `charts_png.py` and the `export.png` endpoint are built in US1 (T028), because FR-015 requires Download PNG in US1. US4 reuses the renderer. This differs from plan.md's phasing, which put charts in the digest phase.
- **Decision, embed and unsubscribe surfaces**: the anonymous read endpoints and the unsubscribe endpoints are served from `apps/api/plane/space`, and the pages from `apps/space`, following `contracts/`.
- **Decision, Analytics helper location**: the extracted visibility helper lives in `apps/api/plane/utils/analytics_visibility.py` (T012), not inside `plane/utils/dashboards/`, so Analytics does not import dashboard code.
- **Risk kept as the spec requires**: digest CSV attachments reach external recipients with work-item titles (research R-9). It is implemented as FR-029 requires and must be reviewed before GA (T105).
- **Commit after each task or logical group**; stop at any checkpoint to validate a story on its own.
