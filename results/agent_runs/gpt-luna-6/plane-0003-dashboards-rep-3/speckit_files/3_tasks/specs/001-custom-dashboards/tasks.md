---
description: "Task list for Custom Dashboards"
---

# Tasks: Custom Dashboards

**Input**: Design documents from `/specs/001-custom-dashboards/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/dashboard-api.md](contracts/dashboard-api.md)

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request adding tests. Story-level independent validation criteria are listed below.

**Organization**: Tasks are grouped by user story to enable independent implementation and validation of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch separate files and have no unfinished dependencies.
- **[Story]**: User story associated with the task (US1–US6).
- Descriptions include implementation file paths; generated migrations must also update `apps/api/migrations_lockfile.txt`.

## Path Conventions

- API and workers: `apps/api/plane/`
- Authenticated web app: `apps/web/`
- Anonymous public app: `apps/space/`
- Shared TypeScript types: `packages/types/src/dashboard/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish feature-specific types and route registration alongside the existing home dashboard.

- [ ] T001 [P] Define custom dashboard request, response, widget, layout, filter, and role types in `packages/types/src/dashboard/index.ts` and export the subpath from `packages/types/src/index.ts`; keep legacy home-dashboard types separate.
- [ ] T002 Register the custom dashboard API URL module in `apps/api/plane/api/urls/dashboard.py` and `apps/api/plane/api/urls/__init__.py`, reserving authenticated workspace and anonymous public route groups from `contracts/dashboard-api.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create persistent domain records and shared authorization/validation primitives required by all stories.

- [ ] T003 Define custom dashboard, widget, widget-project, access, viewer-preference, metric-sample, digest, digest-recipient, delivery, share, embed-grant, workspace-settings, and activity models in `apps/api/plane/db/models/dashboard.py` and export them from `apps/api/plane/db/models/__init__.py`; follow the canonical definitions for `Dashboard.name`, `Dashboard.description`, `Dashboard.icon`, `Dashboard.owner_id`, `Dashboard.access_mode`, `Dashboard.default_filters`, `Dashboard.revision`, `DashboardWidget.type`, `DashboardWidget.title`, `DashboardWidget.layout`, `DashboardWidget.config`, `DashboardWidget.display_options`, `DashboardWidget.order`, `DashboardWidget.encrypted_authorization_header`, `DashboardWidget.last_successful_value`, `DashboardWidget.last_successful_at`, `DashboardWidget.latest_error_status`, `DashboardWidget.latest_error_excerpt`, `DashboardWidgetProject.widget_id`, `DashboardWidgetProject.project_id`, `DashboardAccess.dashboard_id`, `DashboardAccess.user_id`, `DashboardAccess.role`, `DashboardViewerPreference.filters`, `DashboardMetricSample.value`, `DashboardMetricSample.sampled_at`, `DashboardMetricSample.fetch_status`, `DashboardMetricSample.error_code`, `DashboardMetricSample.error_message`, `DashboardDigest.active`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.delivery_time`, `DashboardDigest.timezone`, `DashboardDigest.next_run_at`, `DashboardDigest.subject`, `DashboardDigestRecipient.member_user_id`, `DashboardDigestRecipient.external_email`, `DashboardDigestRecipient.unsubscribe_token_hash`, `DashboardDigestRecipient.unsubscribed_at`, `DashboardDigestDelivery.trigger`, `DashboardDigestDelivery.idempotency_key`, `DashboardDigestDelivery.recipient_count`, `DashboardShare.enabled`, `DashboardShare.public_token`, `DashboardShare.rotation_version`, `DashboardEmbedGrant.embed_token`, `DashboardEmbedGrant.issued_at`, `DashboardEmbedGrant.expires_at`, `DashboardEmbedGrant.revoked`, `WorkspaceDashboardSettings.public_enabled`, `WorkspaceDashboardSettings.external_metrics_enabled`, `WorkspaceDashboardSettings.approved_internal_sources`, `WorkspaceDashboardSettings.digest_sender_name`, `DashboardActivity.event_type`, and `DashboardActivity.event_metadata` in `specs/001-custom-dashboards/data-model.md`.
- [ ] T004 Generate the dashboard model migration with Django `makemigrations` in `apps/api/plane/db/migrations/` and commit its generated graph update in `apps/api/migrations_lockfile.txt`.
- [ ] T005 Implement shared workspace membership, dashboard role, project-scope, and instance/workspace feature-gate helpers in `apps/api/plane/utils/dashboard/permissions.py` and `apps/api/plane/utils/dashboard/settings.py`; ensure callers can resolve viewer scope and owner scope without changing the request user.
- [ ] T006 Implement shared dashboard configuration validation and revision/cache invalidation helpers in `apps/api/plane/utils/dashboard/validation.py` and `apps/api/plane/utils/dashboard/cache.py` for reuse by API writes and data reads.

**Checkpoint**: Persistence, route registration, and authorization primitives are ready for story work.

---

## Phase 3: User Story 1 - Build and co-edit a dashboard (Priority: P1) 🎯 MVP

**Goal**: Create and manage workspace dashboards, collaborate with editors/viewers, and configure a 12-column dashboard containing up to 24 widgets.

**Independent Test**: Create a dashboard with number, chart, and table widgets; arrange them; grant editor and viewer access; verify the editor can change widgets/layout and the viewer cannot; transfer ownership to an active workspace member.

### Implementation for User Story 1

- [ ] T007 Implement dashboard list, create, detail, update, delete, and transfer endpoints in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/api/serializers/dashboard.py`; validate against `Dashboard.name`, `Dashboard.description`, `Dashboard.icon`, `Dashboard.access_mode`, and `Dashboard.owner_id` definitions in `specs/001-custom-dashboards/data-model.md`.
- [ ] T008 Implement specific-people access list/replace endpoints and owner/admin/editor/viewer authorization in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/api/serializers/dashboard.py`; apply the `DashboardAccess.role`, `DashboardAccess.dashboard_id`, and `DashboardAccess.user_id` definitions in `specs/001-custom-dashboards/data-model.md`.
- [ ] T009 Implement widget create, update, delete, and batch layout endpoints in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/api/serializers/dashboard.py`; apply `DashboardWidget.type`, `DashboardWidget.layout`, `DashboardWidget.config`, `DashboardWidgetProject.widget_id`, and `DashboardWidgetProject.project_id` definitions in `specs/001-custom-dashboards/data-model.md`, including transactional enforcement of the dashboard widget cap.
- [ ] T010 Record dashboard creation, deletion, sharing changes, and public-access changes with safe metadata in `apps/api/plane/utils/dashboard/activity.py` and call it from the corresponding dashboard write handlers in `apps/api/plane/api/views/dashboard.py`; follow `DashboardActivity.event_type` and `DashboardActivity.event_metadata` in `specs/001-custom-dashboards/data-model.md`.
- [ ] T011 Add custom dashboard API methods in `apps/web/services/dashboard.service.ts` and an isolated MobX feature store in `apps/web/store/dashboard/custom-dashboard.store.ts` for list/detail/CRUD, role access, widget configuration, and layout persistence.
- [ ] T012 Add authenticated dashboard list, create, and detail routes in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/` and page components in `apps/web/components/dashboard/` for dashboard metadata, access settings, and owner transfer.
- [ ] T013 Implement the widget gallery, widget configuration forms, and draggable/resizable 12-column grid in `apps/web/components/dashboard/`; connect add, edit, remove, and layout-save actions to `apps/web/store/dashboard/custom-dashboard.store.ts`.

**Checkpoint**: A dashboard owner and editor can independently create and manage the dashboard structure; viewers remain read-only.

---

## Phase 4: User Story 2 - View relevant work and explore results (Priority: P1)

**Goal**: Render scoped Plane data, preserve personal filters, support chart/table exploration and exports, and present a dashboard full-screen.

**Independent Test**: Compare two viewers with different project access, change one viewer's filters, and verify scoped results, saved defaults, chart/table exports, drill-in, 50-row table cap, and five-minute presentation refresh.

### Implementation for User Story 2

- [ ] T014 Implement batched dashboard widget aggregation in `apps/api/plane/utils/dashboard/queries.py` and the dashboard data endpoint in `apps/api/plane/api/views/dashboard.py`; intersect selected projects with current viewer project access, support the measures/groupings/filters in `DashboardWidget.config`, and apply the `DashboardWidgetProject.project_id` definition in `specs/001-custom-dashboards/data-model.md`.
- [ ] T015 Implement per-viewer filter preference read/write in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/api/serializers/dashboard.py`; persist only the fields defined for `DashboardViewerPreference.filters` in `specs/001-custom-dashboards/data-model.md` and keep saved dashboard defaults unchanged.
- [ ] T016 Implement capped table and chart-work-item CSV responses in `apps/api/plane/api/views/dashboard.py`; enforce the table row constraint from `DashboardWidget.config` in `specs/001-custom-dashboards/data-model.md` and emit `id`, `title`, `state`, `assignee`, and `due_date` columns.
- [ ] T017 [P] Implement number, chart, and table renderers plus view-as-table, client-side PNG download, CSV download, and chart-segment navigation in `apps/web/components/dashboard/widgets/` and `apps/web/components/dashboard/`.
- [ ] T018 [P] Implement the full-screen presentation mode and five-minute refresh behavior in `apps/web/components/dashboard/presentation-mode.tsx` and connect it to the authenticated dashboard detail route.
- [ ] T019 Cache batched aggregate results by dashboard revision and effective project scope in `apps/api/plane/utils/dashboard/cache.py`; recheck access before cache reads and invalidate results after dashboard, widget, access, or project-scope changes from `apps/api/plane/api/views/dashboard.py`.

**Checkpoint**: Each viewer sees only currently accessible project data and can explore it without changing another viewer's filters.

---

## Phase 5: User Story 3 - Add a metric from another service (Priority: P2)

**Goal**: Configure, test, and refresh a secure external JSON metric with last-good-value recovery and administrator-approved internal sources.

**Independent Test**: Configure and test a redirecting JSON endpoint, save a numeric JSON path and interval, verify refresh, then fail the source and confirm the last successful value and error warning remain available; verify admin-approved private destinations.

### Implementation for User Story 3

- [ ] T020 Implement external metric configuration and connection-test endpoints in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/api/serializers/dashboard.py`; apply `DashboardWidget.config` and `DashboardWidget.encrypted_authorization_header` definitions in `specs/001-custom-dashboards/data-model.md` and use the existing pinned-fetch and capped-body helpers for URL and refresh validation.
- [ ] T021 Implement encrypted header persistence, metric refresh scheduling, sample retention, and last-good-value/error updates in `apps/api/plane/bgtasks/dashboard_task.py` and `apps/api/plane/utils/dashboard/external_metrics.py`; apply `DashboardMetricSample.value`, `DashboardMetricSample.sampled_at`, `DashboardMetricSample.fetch_status`, `DashboardMetricSample.error_code`, `DashboardMetricSample.error_message`, `DashboardWidget.last_successful_value`, `DashboardWidget.last_successful_at`, `DashboardWidget.latest_error_status`, and `DashboardWidget.latest_error_excerpt` definitions from `specs/001-custom-dashboards/data-model.md`.
- [ ] T022 Implement workspace dashboard settings and instance configuration catalog integration in `apps/api/plane/api/views/dashboard.py` and the existing instance configuration catalog; apply `WorkspaceDashboardSettings.public_enabled`, `WorkspaceDashboardSettings.external_metrics_enabled`, `WorkspaceDashboardSettings.approved_internal_sources`, and `WorkspaceDashboardSettings.digest_sender_name` definitions in `specs/001-custom-dashboards/data-model.md` and restrict setting changes to workspace/instance admins.
- [ ] T023 Build external metric editor, connection-test result, last-updated/error state, sparkline, and admin approved-source controls in `apps/web/components/dashboard/` and `apps/web/services/dashboard.service.ts`.

**Checkpoint**: Owners/editors can safely configure metrics and admins can control permitted internal sources.

---

## Phase 6: User Story 4 - Send scheduled dashboard digests (Priority: P2)

**Goal**: Schedule and immediately send owner-scoped dashboard snapshots to member and external email recipients with individual unsubscribe controls.

**Independent Test**: Schedule an upcoming digest, check one shared owner-scoped snapshot and attachments, send it immediately, unsubscribe one recipient, and verify delivery timing and other recipients are unaffected.

### Implementation for User Story 4

- [ ] T024 Implement digest schedule and recipient CRUD endpoints in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/api/serializers/dashboard.py`; follow `DashboardDigest.active`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.delivery_time`, `DashboardDigest.timezone`, `DashboardDigest.next_run_at`, `DashboardDigest.subject`, `DashboardDigestRecipient.member_user_id`, and `DashboardDigestRecipient.external_email` in `specs/001-custom-dashboards/data-model.md`.
- [ ] T025 Implement the one-minute due-digest dispatcher, transactional delivery claims, and retry-safe idempotency in `apps/api/plane/bgtasks/dashboard_task.py` and the existing Celery beat configuration; apply `DashboardDigestDelivery.trigger` and `DashboardDigestDelivery.idempotency_key` definitions in `specs/001-custom-dashboards/data-model.md`.
- [ ] T026 Implement owner-scoped snapshot generation, email rendering, per-table CSV attachments, manual send, unsubscribe endpoint/token hashing, and delivery activity metadata in `apps/api/plane/bgtasks/dashboard_task.py` and `apps/api/plane/api/views/dashboard.py`; follow `DashboardDigestRecipient.unsubscribe_token_hash`, `DashboardDigestRecipient.unsubscribed_at`, and `DashboardDigestDelivery.recipient_count` in `specs/001-custom-dashboards/data-model.md`.
- [ ] T027 Build digest schedule and recipient management, send-now action, delivery status, and recipient unsubscribe status UI in `apps/web/components/dashboard/digests/` and `apps/web/services/dashboard.service.ts`.

**Checkpoint**: Scheduled and manual sends use one owner-authorized snapshot and preserve independent recipient unsubscribe state.

---

## Phase 7: User Story 5 - Share a read-only dashboard publicly or by embed (Priority: P2)

**Goal**: Publish aggregate-only dashboard views with revocable public links and renewable embed grants.

**Independent Test**: Open public and embed views signed out, confirm only aggregates and table counts appear, rotate the link, disable sharing, and confirm all prior public/embed access is unavailable.

### Implementation for User Story 5

- [ ] T028 Implement public enable/disable, public-link rotation, and embed-grant issuance endpoints in `apps/api/plane/api/views/dashboard.py`; follow `DashboardShare.enabled`, `DashboardShare.public_token`, `DashboardShare.rotation_version`, `DashboardEmbedGrant.embed_token`, `DashboardEmbedGrant.issued_at`, `DashboardEmbedGrant.expires_at`, and `DashboardEmbedGrant.revoked` in `specs/001-custom-dashboards/data-model.md`.
- [ ] T029 Implement anonymous public/embed aggregate endpoints and a dedicated allowlisted response serializer in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/api/serializers/dashboard.py`; compute as the current owner, emit table counts only, and recheck tokens and instance/workspace gates before cache reads.
- [ ] T030 Implement public dashboard and embed routes, data client, and aggregate-only widget renderers in `apps/space/app/dashboards/[shareToken]/`, `apps/space/components/dashboards/`, and `apps/space/services/dashboard.service.ts`; omit work-item rows/details, comments, contact fields, filters, and drill-in controls.
- [ ] T031 Add owner/editor public-link and embed-code controls, rotation, and public-access status to `apps/web/components/dashboard/` using the public lifecycle API methods in `apps/web/services/dashboard.service.ts`.

**Checkpoint**: Public access can be revoked immediately and anonymous responses contain only the approved aggregate DTO.

---

## Phase 8: User Story 6 - Reuse a dashboard as a starting point (Priority: P3)

**Goal**: Let any dashboard viewer create an independently editable copy that they own.

**Independent Test**: Duplicate a dashboard as a viewer, confirm the copy retains widget and external metric settings under the duplicator's ownership, then edit the copy and verify the original is unchanged.

### Implementation for User Story 6

- [ ] T032 Implement the duplicate endpoint in `apps/api/plane/api/views/dashboard.py` and `apps/api/plane/utils/dashboard/duplicate.py`; copy dashboard defaults, widgets, layout, selected projects, and external metric configuration according to `specs/001-custom-dashboards/contracts/dashboard-api.md`, assign the caller as owner, and omit original access, share, digest, delivery, sample, and preference records.
- [ ] T033 Add the duplicate-dashboard action and success navigation to `apps/web/components/dashboard/` and `apps/web/services/dashboard.service.ts`, exposing it to authorized viewers.

**Checkpoint**: A viewer-owned copy can be edited without mutating the source dashboard.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete feature-wide activity coverage and document validation against the design scenarios.

- [ ] T034 Complete safe workspace activity integration for dashboard lifecycle and digest delivery in `apps/api/plane/utils/dashboard/activity.py` and `apps/api/plane/bgtasks/dashboard_task.py`, ensuring event metadata excludes secrets, tokens, recipient emails, and work-item payloads per `specs/001-custom-dashboards/data-model.md`.
- [ ] T035 Update `specs/001-custom-dashboards/quickstart.md` with any final route or UI entry-point changes made during implementation so the documented manual scenarios remain executable.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes shared type exports and API route registration.
- **Foundational (Phase 2)**: Depends on Setup and blocks story implementation; provides persistence, migration, permission, validation, and cache primitives.
- **User Stories (Phases 3–8)**: Depend on Foundational. Stories are ordered by specification priority; after the foundation, stories can be developed in parallel when changes remain in their separate API, worker, and frontend files.
- **Polish (Phase 9)**: Depends on the stories whose activity or validation docs it updates.

### User Story Dependencies

- **User Story 1 (P1)**: Can begin after Phase 2; establishes the dashboard and widget authoring APIs and UI.
- **User Story 2 (P1)**: Can begin after Phase 2; uses dashboard/widget resources from US1 and completes authenticated data viewing.
- **User Story 3 (P2)**: Can begin after Phase 2; adds the external-metric widget lifecycle and settings.
- **User Story 4 (P2)**: Can begin after Phase 2; uses dashboard/widget data and owner-scope helpers, but digest schedules and recipients are independently managed.
- **User Story 5 (P2)**: Can begin after Phase 2; uses dashboards/widgets and settings gates, with isolated anonymous rendering.
- **User Story 6 (P3)**: Can begin after Phase 2; duplicates dashboard/widget configuration and can follow US1/US3 for complete UI integration.

### Within Each User Story

- API resources and permission checks precede their frontend integration.
- Persistence and foundational authorization are complete before story work.
- Widget/data rendering precedes presentation mode and export interactions.
- Digest configuration precedes dispatch and delivery rendering.
- Public share lifecycle precedes anonymous rendering and web controls.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- After Phase 2, US1 service/store setup can proceed alongside US2 query/export work and US3/US4/US5 backend work when files do not overlap.
- Within US2, T017 and T018 can proceed in parallel with backend aggregation and preference work after shared API types are ready.
- Within US3, external metric worker/service work and settings/catalog work touch separate modules and can proceed in parallel after the model layer is ready.
- US4 worker delivery and frontend schedule UI can proceed in parallel after digest API shapes are established.
- US5 anonymous Space rendering and authenticated web share controls can proceed in parallel after share endpoints and DTOs are defined.
- US6 duplication UI and backend clone logic can proceed in parallel after the duplicate request/response shape is agreed.

---

## Parallel Example: User Story 2

```text
After Phase 2 and agreement on the dashboard data response type:
Task: "Implement per-viewer filters and preferences in apps/api/plane/api/views/dashboard.py and apps/api/plane/api/serializers/dashboard.py"
Task: "Implement number, chart, and table renderers in apps/web/components/dashboard/widgets/"
Task: "Implement full-screen presentation mode in apps/web/components/dashboard/presentation-mode.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. Validate dashboard creation, widget layout, editor/viewer roles, and ownership transfer independently.
5. Deliver the collaboration and authoring increment before adding viewing, metrics, digests, public access, and duplication.

### Incremental Delivery

1. Complete Setup and Foundational, then implement US1 for dashboard creation and co-editing.
2. Add US2 for scoped data viewing and exploration.
3. Add US3, US4, and US5 as separate P2 increments for external metrics, digests, and public sharing.
4. Add US6 for duplication.
5. Complete cross-cutting activity and quickstart updates after the desired stories are implemented.

## Notes

- Every task uses the required checkbox, sequential ID, optional parallel marker, story label where applicable, and concrete file paths.
- Tests are omitted as task items because the feature specification does not explicitly request new test implementation; independent validation criteria remain documented per story.
- Data-model field citations identify canonical constraints instead of duplicating them in task prose.
