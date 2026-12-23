---

description: "Task list for Custom Workspace Dashboards"
---

# Tasks: Custom Workspace Dashboards

**Input**: Design documents from `/specs/001-custom-dashboards/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/dashboard-api.yaml`, `research.md`, `quickstart.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request automated tests. Each story below has an independent verification criterion.

**Organization**: Tasks are grouped by user story to enable independent implementation and delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the phase because they affect separate files and have no unfinished dependencies.
- **[Story]**: User story from `spec.md` (US1–US6).
- Every task names its implementation file path(s).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare shared dependencies and type contracts used throughout the feature.

- [ ] T001 Add Pillow to `apps/api/pyproject.toml` and regenerate `apps/api/uv.lock` for worker-side dashboard PNG rendering.
- [ ] T002 [P] Define custom dashboard API/widget types in `packages/types/src/custom-dashboard.ts` and dashboard widget, measure, grouping, and layout constants in `packages/constants/src/custom-dashboard.ts`.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the shared persistence and routing foundation required before story-specific API and UI work.

- [ ] T003 Create the Django dashboard domain models and generated migration in `apps/api/plane/db/models/dashboard.py` and `apps/api/plane/migrations/`, then update `apps/api/migrations_lockfile.txt`; implement field and relationship rules with explicit canonical references to `data-model.md` for `Dashboard.workspace_id`, `Dashboard.owner_id`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon`, `Dashboard.sharing_scope`, `Dashboard.default_filters`, `Dashboard.public_enabled`, `Dashboard.public_token_hash`, `Dashboard.public_token_rotated_at`, `Dashboard.deleted_at`; `DashboardMember.dashboard_id`, `DashboardMember.member_id`, `DashboardMember.role`; `DashboardWidget.dashboard_id`, `DashboardWidget.kind`, `DashboardWidget.title`, `DashboardWidget.position`, `DashboardWidget.configuration`, `DashboardWidget.sort_order`; `ExternalMetricSource.widget_id`, `ExternalMetricSource.url`, `ExternalMetricSource.request_header_ciphertext`, `ExternalMetricSource.value_path`, `ExternalMetricSource.unit`, `ExternalMetricSource.show_sparkline`, `ExternalMetricSource.refresh_interval_minutes`, `ExternalMetricSource.next_refresh_at`, `ExternalMetricSource.last_good_value`, `ExternalMetricSource.last_success_at`, `ExternalMetricSource.last_status_code`, `ExternalMetricSource.last_error_excerpt`; `WorkspaceDashboardSettings.workspace_id`, `WorkspaceDashboardSettings.public_dashboards_enabled`, `WorkspaceDashboardSettings.external_metric_allowed_hosts`, `WorkspaceDashboardSettings.external_metric_allowed_networks`, `WorkspaceDashboardSettings.digest_sender_name`; `DashboardDigest.dashboard_id`, `DashboardDigest.created_by_id`, `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.local_time`, `DashboardDigest.timezone`, `DashboardDigest.next_send_at`, `DashboardDigest.is_enabled`; `DigestRecipient.digest_id`, `DigestRecipient.member_id`, `DigestRecipient.email`, `DigestRecipient.recipient_type`, `DigestRecipient.unsubscribe_token_hash`, `DigestRecipient.is_subscribed`, `DigestRecipient.last_delivery_status`, `DigestRecipient.last_delivery_error`; `DigestSend.digest_id`, `DigestSend.idempotency_key`, `DigestSend.trigger`, `DigestSend.scheduled_for`, `DigestSend.status`, `DigestSend.recipient_count`, `DigestSend.started_at`, `DigestSend.completed_at`, `DigestSend.error_summary`; `DashboardEmbedGrant.dashboard_id`, `DashboardEmbedGrant.token_hash`, `DashboardEmbedGrant.expires_at`, `DashboardEmbedGrant.revoked_at`; and `DashboardActivity.workspace_id`, `DashboardActivity.dashboard_id`, `DashboardActivity.actor_id`, `DashboardActivity.event_type`, `DashboardActivity.metadata`, `DashboardActivity.occurred_at`.
- [ ] T004 Export the new models from `apps/api/plane/db/models/__init__.py` and register the dashboard URL module through `apps/api/plane/app/urls/dashboard.py` and `apps/api/plane/app/urls/__init__.py`.
- [ ] T005 [P] Create common dashboard request validation, role/feature permission helpers, and response serialization in `apps/api/plane/app/serializers/dashboard.py` and `apps/api/plane/app/views/dashboard/permissions.py`.
- [ ] T006 [P] Register the custom dashboard store and workspace route in `apps/web/store/root.store.ts` and `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` using the shared contracts from `packages/types/src/custom-dashboard.ts`.

**Checkpoint**: Shared schema, API wiring, and web route/store foundation are ready for story implementation.

## Phase 3: User Story 1 - Build a dashboard (Priority: P1) 🎯 MVP

**Goal**: A workspace member can create and own a dashboard, add and configure widgets, arrange them in the 12-column grid, and reopen the saved layout.

**Independent Test**: Create a dashboard with a name and optional description/icon, configure multiple widgets, move and resize them, reload the dashboard, and confirm the saved configuration and positions remain; verify a 25th widget is rejected without changing the dashboard.

### Implementation for User Story 1

- [ ] T007 [US1] Implement dashboard create/list/detail/update/delete endpoints and serializers in `apps/api/plane/app/views/dashboard/dashboard.py` and `apps/api/plane/app/serializers/dashboard.py`, assigning the creator as owner and enforcing owner/admin deletion and owner transfer rules.
- [ ] T008 [US1] Implement widget create/update/delete endpoints and transactional 12-column position validation plus the 24-widget cap in `apps/api/plane/app/views/dashboard/widget.py`; use the canonical widget and layout rules in `data-model.md` (`DashboardWidget.kind`, `DashboardWidget.title`, `DashboardWidget.position`, `DashboardWidget.configuration`).
- [ ] T009 [P] [US1] Build the dashboard list, create form, and dashboard detail route in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` and `apps/web/components/dashboards/dashboard-list.tsx`.
- [ ] T010 [US1] Build the widget add/configure interface (including configurable table columns) and persist widget positions through the 12-column drag/resize grid in `apps/web/components/dashboards/widget-builder.tsx` and `apps/web/components/dashboards/dashboard-grid.tsx`; display the 24-widget limit response without discarding existing widgets.

**Checkpoint**: Dashboard creation and saved widget layout work independently of sharing, analytics exports, and delivery features.

## Phase 4: User Story 2 - Share and view a dashboard (Priority: P1)

**Goal**: Owners choose audience and editor roles; viewers get current project-scoped results, personal filters, and separately owned duplicates.

**Independent Test**: Share a dashboard privately, with selected members/guests, and workspace-wide; confirm editor/viewer capabilities, compare two users with different project access, change a personal filter, and duplicate the dashboard as a viewer.

### Implementation for User Story 2

- [ ] T011 [US2] Implement member replacement, role changes, and owner transfer authorization in `apps/api/plane/app/views/dashboard/members.py`; enforce same-workspace active member/guest rules and editor/viewer permissions using `data-model.md` (`DashboardMember.member_id`, `DashboardMember.role`).
- [ ] T012 [US2] Build the sharing-scope, selected member/guest, and editor management controls in `apps/web/components/dashboards/dashboard-sharing.tsx` and connect them through `apps/web/services/custom-dashboard.service.ts`.
- [ ] T013 [US2] Implement viewer-specific dashboard filters and intersect every authenticated widget query with the viewer's current project memberships in `apps/api/plane/utils/dashboard_metrics.py` and `apps/api/plane/app/views/dashboard/widget_data.py`; keep viewer date, priority, label, and assignee selections client-local in `apps/web/store/custom-dashboard.store.ts`.
- [ ] T014 [US2] Implement dashboard duplication as a newly owned copy, preserving widget configuration and encrypted external metric credentials while creating independent dashboard/member/access records, in `apps/api/plane/app/views/dashboard/duplicate.py`.

**Checkpoint**: Dashboard audience and roles are enforced, viewer queries honor live project access, and viewer filter changes remain personal.

## Phase 5: User Story 3 - Explore and export widget data (Priority: P1)

**Goal**: Viewers can explore Plane work in number, chart, and table widgets, inspect underlying work where permitted, and export widget results.

**Independent Test**: Configure count, estimate-points, and cycle-progress widgets with supported groupings and filters; use table mode, PNG/CSV downloads, and chart drill-in; confirm exports and results respect viewer project access.

### Implementation for User Story 3

- [ ] T015 [US3] Implement validated Plane-data aggregation for counts, estimate points, cycle progress, configured dimensions, date axes, and widget filters in `apps/api/plane/utils/dashboard_metrics.py`; validate configuration against `data-model.md` (`DashboardWidget.configuration`).
- [ ] T016 [US3] Implement the authenticated widget-data endpoint with viewer-safe aggregation and a maximum of 50 table rows in `apps/api/plane/app/views/dashboard/widget_data.py`; enforce `data-model.md` (`DashboardWidget.configuration`) table and measure constraints.
- [ ] T017 [P] [US3] Render number, bar, line, pie/donut, and table widgets using existing analytics/chart/table primitives in `apps/web/components/dashboards/widgets/number-widget.tsx`, `apps/web/components/dashboards/widgets/chart-widget.tsx`, and `apps/web/components/dashboards/widgets/table-widget.tsx`.
- [ ] T018 [US3] Implement view-as-table, PNG download, CSV download with work-item ID/title/state/assignee/due date, and chart bar/slice drill-in to a filtered in-app work-item list in `apps/web/components/dashboards/widget-actions.tsx` and `apps/web/services/custom-dashboard.service.ts`.
- [ ] T019 [US3] Add aggregate-result caching with viewer/project-scope-safe cache keys and revocation-aware expiry in `apps/api/plane/utils/dashboard_metrics.py` to support the dashboard and public-view performance targets.

**Checkpoint**: Plane-data widgets, filters, drill-in, and in-app exports work while excluding inaccessible projects.

## Phase 6: User Story 4 - Add an external metric (Priority: P2)

**Goal**: Editors can configure and test a JSON metric source, view refreshed values and sparklines, and workspace admins can allow trusted internal targets.

**Independent Test**: Configure URL, request header, value path, unit, sparkline, and refresh interval; test status/body preview; confirm rejected schemes and unapproved internal targets, redirect policy, and retained last-good value after a fetch error.

### Implementation for User Story 4

- [ ] T020 [US4] Implement workspace host/CIDR allowlist administration and instance/workspace external-metric feature switches in `apps/api/plane/app/views/dashboard/settings.py` and `apps/api/plane/app/serializers/dashboard.py`; enforce canonical rules in `data-model.md` (`WorkspaceDashboardSettings.external_metric_allowed_hosts`, `WorkspaceDashboardSettings.external_metric_allowed_networks`).
- [ ] T021 [US4] Implement external metric URL policy, encrypted header storage, redirect revalidation, bounded fetches, and JSON numeric value-path parsing in `apps/api/plane/utils/dashboard_external_metrics.py`; enforce `data-model.md` (`ExternalMetricSource.url`, `ExternalMetricSource.request_header_ciphertext`, `ExternalMetricSource.value_path`, `ExternalMetricSource.last_error_excerpt`).
- [ ] T022 [US4] Implement editor source-test and external metric configuration endpoints in `apps/api/plane/app/views/dashboard/external_metrics.py`, returning status and no more than 4 KB of response preview while preserving configured headers for authorized editing.
- [ ] T023 [US4] Implement Celery refresh scheduling for 5-, 15-, and 60-minute intervals and success/failure state transitions that retain the last good value in `apps/api/plane/bgtasks/dashboard_task.py`; follow `data-model.md` (`ExternalMetricSource.refresh_interval_minutes`, `ExternalMetricSource.next_refresh_at`, `ExternalMetricSource.last_good_value`, `ExternalMetricSource.last_success_at`, `ExternalMetricSource.last_status_code`).
- [ ] T024 [P] [US4] Build the external metric editor and value/sparkline/error widget in `apps/web/components/dashboards/external-metric-editor.tsx` and `apps/web/components/dashboards/widgets/external-metric-widget.tsx`.

**Checkpoint**: Editors can configure external metrics safely, and viewers see refreshed values or clear warnings with the last good result.

## Phase 7: User Story 5 - Schedule a dashboard digest (Priority: P2)

**Goal**: Owners and editors can schedule or immediately send owner-scoped dashboard snapshots to workspace and external recipients, with individual unsubscribe and delivery records.

**Independent Test**: Configure daily, weekly, and monthly schedules across timezones, send immediately, inspect PNG/inline-number and table CSV attachments, and unsubscribe one recipient without affecting others.

### Implementation for User Story 5

- [ ] T025 [US5] Implement digest create/update/list and recipient management endpoints with daily/weekly/monthly schedule validation, a five-digest dashboard cap, at least one recipient, a 20-external-address cap, and normalized recipient uniqueness in `apps/api/plane/app/views/dashboard/digests.py`; enforce `data-model.md` (`DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.local_time`, `DashboardDigest.timezone`, `DashboardDigest.next_send_at`, `DigestRecipient.email`, `DigestRecipient.recipient_type`).
- [ ] T026 [US5] Implement timezone-aware due-work scanning, DST-safe occurrence calculation, transactional idempotent send claims, and recipient delivery-state updates in `apps/api/plane/bgtasks/dashboard_task.py`; enforce `data-model.md` (`DashboardDigest.is_enabled`, `DigestSend.idempotency_key`, `DigestSend.trigger`, `DigestSend.scheduled_for`, `DigestSend.status`, `DigestSend.recipient_count`, `DigestSend.started_at`, `DigestSend.completed_at`, `DigestSend.error_summary`, `DigestRecipient.last_delivery_status`, `DigestRecipient.last_delivery_error`).
- [ ] T027 [US5] Render a single owner-scoped aggregate snapshot per send, create widget PNGs and table CSV attachments, and deliver email with the workspace sender name in `apps/api/plane/bgtasks/dashboard_task.py` and `apps/api/plane/utils/dashboard_digest.py`.
- [ ] T028 [US5] Implement immediate-send queueing and token-based per-recipient unsubscribe in `apps/api/plane/app/views/dashboard/digests.py`; hash unsubscribe tokens and update only the matching recipient using `data-model.md` (`DigestRecipient.unsubscribe_token_hash`, `DigestRecipient.is_subscribed`).
- [ ] T029 [P] [US5] Build digest schedule, timezone, subject, member/email recipient, send-now, and delivery-status management UI in `apps/web/components/dashboards/dashboard-digests.tsx`.
- [ ] T030 [US5] Record digest send activity with trigger and recipient count and expose digest send history to managers in `apps/api/plane/app/views/dashboard/activity.py` and `apps/api/plane/db/models/dashboard.py`; follow `data-model.md` (`DashboardActivity.event_type`, `DashboardActivity.metadata`).

**Checkpoint**: Scheduled and immediate sends use the same owner-level snapshot, support recipient-level state, and record operational outcomes.

## Phase 8: User Story 6 - Present and publish a dashboard (Priority: P2)

**Goal**: Viewers can present dashboards full-screen; owners/admins can publish, embed, rotate, and disable aggregate-only public access.

**Independent Test**: Verify presentation hides navigation and refreshes every five minutes; open public and embed pages anonymously, confirm no rows or sensitive details are returned, then rotate and disable access and confirm old links stop working.

### Implementation for User Story 6

- [ ] T031 [P] [US6] Implement full-screen presentation mode with hidden workspace navigation and a five-minute refresh in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/presentation/page.tsx`.
- [ ] T032 [US6] Implement public access enable/disable and link rotation endpoints with token hashing, immediate invalidation, and workspace activity records for each access change in `apps/api/plane/app/views/dashboard/public_access.py` and `apps/api/plane/app/views/dashboard/activity.py`; enforce `data-model.md` (`Dashboard.public_enabled`, `Dashboard.public_token_hash`, `Dashboard.public_token_rotated_at`, `DashboardEmbedGrant.token_hash`, `DashboardEmbedGrant.revoked_at`).
- [ ] T033 [US6] Implement anonymous public dashboard and embed endpoints with owner-scoped aggregate queries, aggregate-only serialization, and per-request feature/token/expiry checks in `apps/api/plane/app/views/dashboard/public.py`; exclude work-item rows and sensitive details per `spec.md` FR-021.
- [ ] T034 [US6] Implement embed grant issuance with 365-day expiry and public/embed read-only pages and copyable embed code in `apps/api/plane/app/views/dashboard/embeds.py` and `apps/web/components/dashboards/public-dashboard.tsx`; follow `data-model.md` (`DashboardEmbedGrant.expires_at`).
- [ ] T035 [US6] Implement instance and workspace public-dashboard feature controls and connect them to every anonymous request check in `apps/api/plane/app/views/dashboard/settings.py` and `apps/api/plane/app/views/dashboard/public.py`; enforce `data-model.md` (`WorkspaceDashboardSettings.public_dashboards_enabled`).

**Checkpoint**: Presentation and anonymous public/embed views work, and disabling or rotating access revokes previously issued access immediately.

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared activity, localization, and operational integration across the independently delivered stories.

- [ ] T036 Record dashboard creation and deletion events for workspace activity in `apps/api/plane/app/views/dashboard/dashboard.py` and `apps/api/plane/app/views/dashboard/activity.py`; follow `data-model.md` (`DashboardActivity.workspace_id`, `DashboardActivity.dashboard_id`, `DashboardActivity.actor_id`, `DashboardActivity.occurred_at`).
- [ ] T037 Record sharing-scope and membership changes for workspace activity in `apps/api/plane/app/views/dashboard/members.py` and `apps/api/plane/app/views/dashboard/activity.py` using `data-model.md` (`DashboardActivity.event_type`, `DashboardActivity.metadata`).
- [ ] T038 [P] Add localized dashboard UI strings to `packages/i18n/src/locales/*/custom-dashboard.json` and register the namespace in `packages/i18n/src/` so every locale contains the source keys.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Can begin immediately; T002 provides the shared contracts needed by API and web implementation.
- **Foundational (Phase 2)**: Depends on the model/dependency setup as applicable; complete T003–T006 before story work so schema, permissions, routes, and store are available.
- **User Stories (Phases 3–8)**: All depend on Phase 2. Priority order is US1 → US2 → US3 → US4 → US5 → US6 for incremental delivery. US2 project scoping also supports US3; US4 external metrics are needed for full external-metric dashboard duplication in US2; US5/US6 reuse shared aggregate and access services.
- **Polish (Phase 9)**: Complete after the associated story work; activity coverage spans dashboard lifecycle, sharing, public access, and digest sends.

### User Story Dependencies

- **US1 (P1)**: Depends on the foundation only; delivers the MVP dashboard builder.
- **US2 (P1)**: Depends on US1 dashboard records and widgets. Full duplication of external metric credentials also uses US4's metric model/service.
- **US3 (P1)**: Depends on US1 widget configuration and US2 viewer project scoping.
- **US4 (P2)**: Depends on US1 widget configuration and shared feature/permission helpers.
- **US5 (P2)**: Depends on US1 dashboards/widgets and the shared owner-scoped aggregation pipeline; US3 aggregation and US4 metric rendering are needed for complete reports.
- **US6 (P2)**: Depends on US1 dashboards and US3 aggregate data; anonymous access is independently gated by public feature settings.

### Parallel Opportunities

- T002 can run alongside T001; T005 and T006 can proceed independently after their referenced shared files exist.
- Within each story, tasks marked `[P]` touch separate frontend or infrastructure files and can proceed alongside backend tasks once their stated prerequisites are available.
- US4 and US5 can be implemented in parallel after Phase 2, except digest rendering that depends on the aggregate/widget renderers.
- US6 presentation UI can proceed in parallel with public access API work; public page rendering depends on the anonymous aggregate response contract.

## Parallel Examples

```text
US1: T009 (dashboard list/create UI) can proceed alongside T007/T008 (dashboard and widget APIs).
US2: T012 (sharing UI) can proceed alongside T011 (membership API); T013 requires the shared project-scoped metric query.
US3: T017 (widget rendering) can proceed alongside T015/T016 (aggregation and data API) once the shared widget types exist.
US4: T024 (metric editor/widget UI) can proceed alongside T020–T023 (settings, fetch, API, and refresh work) against the documented contract.
US5: T029 (digest manager UI) can proceed alongside T025/T026 (digest API and scheduling); attachment rendering follows the aggregate pipeline.
US6: T031 (presentation mode) can proceed alongside T032/T035 (public access and settings); T033/T034 complete public data and embed behavior.
```

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1): create dashboards, configure widgets, arrange and persist the grid.
3. Validate US1 against its independent criterion and deliver the builder as the MVP increment.

### Incremental Delivery

1. Add US2 sharing, roles, viewer isolation, and duplication.
2. Add US3 Plane-data exploration, drill-in, and exports.
3. Add US4 external metrics, US5 digests, and US6 presentation/public access as separate increments after their shared dependencies are ready.
4. Complete cross-cutting activity and localization tasks.

## Notes

- `[P]` marks tasks that can proceed in parallel on separate files once their prerequisites are met.
- User-story labels preserve traceability to the specification; the foundational schema task cites every constrained data-model field by its canonical `Entity.field` name.
- Feature-specific automated test tasks are omitted because tests were not explicitly requested in the feature specification.
