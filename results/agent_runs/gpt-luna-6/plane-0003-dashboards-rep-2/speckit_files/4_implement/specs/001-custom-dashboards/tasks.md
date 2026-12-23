---
description: "Task list for Custom Workspace Dashboards"
---

# Tasks: Custom Workspace Dashboards

**Input**: Design documents from `/specs/001-custom-dashboards/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/dashboard-api.md`, `quickstart.md`

**Tests**: Unit test tasks are included because the repository's `AGENTS.md` requires unit tests for all features. Each story's tests precede its implementation tasks.

**Organization**: Tasks are grouped by user story to allow incremental implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch independent files and have no unmet dependencies.
- **[Story]**: User story label for implementation tasks.
- Every task names the source file or destination path to change.

## Path Conventions

- Backend: `apps/api/plane/`
- Frontend: `apps/web/`
- Feature design: `specs/001-custom-dashboards/`

---

## Phase 1: Setup

**Purpose**: Wire the new API resource and add the planned server-side image dependency.

- [X] T001 Run `uv add Pillow` from `apps/api` to add Pillow to `apps/api/pyproject.toml` and update the pinned `apps/api/uv.lock` for digest PNG rendering.
- [X] T002 Create `apps/api/plane/app/urls/dashboard.py` for custom-dashboard routes and include it from `apps/api/plane/app/urls/api.py` without changing home-dashboard routes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the shared dashboard persistence and authorization base used by all stories.

- [X] T003 Add failing unit coverage for dashboard defaults, widget layout constraints, viewer preference uniqueness, and model-level limits in `apps/api/plane/tests/unit/db/test_dashboard_models.py` before implementing the corresponding models.
- [X] T004 Implement `Dashboard`, `DashboardWidget`, and `DashboardViewerPreference` models in `apps/api/plane/db/models/dashboard.py`; use `specs/001-custom-dashboards/data-model.md` as the canonical definition for `Dashboard.id`, `Dashboard.workspace`, `Dashboard.owner`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon`, `Dashboard.access_level`, `Dashboard.default_filters`, `Dashboard.last_viewed_at`, `Dashboard.last_refreshed_at`, `Dashboard.public_enabled`, `Dashboard.deleted_at`, dashboard widget/collaborator/preference/digest/public-link relationships and cardinalities, `DashboardWidget.id`, `DashboardWidget.dashboard`, `DashboardWidget.kind`, `DashboardWidget.title`, `DashboardWidget.config`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, `DashboardWidget.h`, `DashboardWidget.external_header_ciphertext`, `DashboardWidget.external_last_value`, `DashboardWidget.external_history`, `DashboardWidget.external_last_error`, `DashboardWidget.external_last_fetched_at`, `DashboardWidget.external_last_success_at`, `DashboardViewerPreference.dashboard`, `DashboardViewerPreference.member`, `DashboardViewerPreference.filters`, `DashboardViewerPreference.last_viewed_at`, and their stated validation and uniqueness rules.
- [X] T005 Generate the initial dashboard schema migration under `apps/api/plane/db/migrations/` and commit the generated `apps/api/migrations_lockfile.txt` update.
- [X] T006 Implement reusable dashboard access and role checks in `apps/api/plane/app/permissions/dashboard.py` and `apps/api/plane/utils/dashboard/access.py`; resolve active workspace membership and apply owner, admin, editor, viewer, and configured access-level policy on each request.
- [X] T007 Implement shared dashboard request/response serializers in `apps/api/plane/app/serializers/dashboard.py`, keeping persisted configuration separate from computed widget data and ensuring external credentials are never serialized.

**Checkpoint**: Dashboard models, migrations, route registration, and shared request authorization are ready for story implementation.

---

## Phase 3: User Story 1 - Build and view a dashboard (Priority: P1) 🎯 MVP

**Goal**: Create and share dashboards with configurable Plane-data widgets, personal filters, responsive layouts, and viewer-scoped results.

**Independent Test**: Create a dashboard with Number, chart, and Table widgets; share it with a member and a project-limited guest; verify movable/resizable 12-column layout, per-viewer filter persistence, a 50-row table limit, chart drill-in, exports, and that each viewer sees only the intersection of configured projects and their current project access.

### Implementation for User Story 1

- [X] T008 [US1] Add failing API unit tests for dashboard CRUD, role and project scoping, widget configuration/layout limits, personal filters, table limits, exports, and chart drill-in in `apps/api/plane/tests/unit/views/test_dashboard.py` before implementing these endpoints.
- [X] T009 [US1] Implement dashboard list, create, retrieve, update, and delete API views in `apps/api/plane/app/views/dashboard/dashboard.py` using the dashboard API contract and the shared permission/serializer layer.
- [X] T010 [US1] Implement owner-accessible project listing and project-intersection aggregation for all supported Plane measures, groupings, axes, and widget filters in `apps/api/plane/utils/dashboard/query.py`; cite `DashboardWidget.config` and its project-scope validation in `specs/001-custom-dashboards/data-model.md`.
- [X] T011 [US1] Implement dashboard data and table view endpoints in `apps/api/plane/app/views/dashboard/data.py`; apply saved defaults plus request/viewer filters and cap table pages at the canonical `DashboardWidget` limit in `specs/001-custom-dashboards/data-model.md`.
- [X] T012 [US1] Implement atomic widget create/update/delete and 12-column layout replacement endpoints in `apps/api/plane/app/views/dashboard/widgets.py`; enforce the canonical `DashboardWidget.kind`, `DashboardWidget.config`, `DashboardWidget.x`, `DashboardWidget.y`, `DashboardWidget.w`, and `DashboardWidget.h` constraints in `specs/001-custom-dashboards/data-model.md`, validate layout collisions, and reject a 25th widget.
- [X] T013 [US1] Implement caller-specific filter persistence in `apps/api/plane/app/views/dashboard/filters.py`; save `DashboardViewerPreference.filters` independently from `Dashboard.default_filters` as defined in `specs/001-custom-dashboards/data-model.md`.
- [X] T014 [US1] Implement authorized CSV export, PNG widget rendering, and chart drill-in endpoints in `apps/api/plane/app/views/dashboard/export.py` and `apps/api/plane/app/views/dashboard/drill.py`; exports must reapply the viewer's current project access, CSV must include ID, title, state, assignee, and due date, and CSV must include the full authorized widget query even though table pages are capped at 50 rows.
- [X] T015 [P] [US1] Define dashboard, widget, filter, and data response types in `apps/web/types/dashboard.ts`.
- [X] T016 [P] [US1] Implement the authenticated dashboard API client in `apps/web/services/dashboard.service.ts` for collection, detail, widget, layout, filter, data, export, and drill-in routes.
- [X] T017 [US1] Implement observable dashboard collection/editor/view state in `apps/web/store/dashboard.store.ts`, including load/error states, viewer role, and personal filter state.
- [X] T018 [US1] Build the workspace dashboard collection route in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` and add its navigation entry in `apps/web/components/sidebar/sidebar-navigation.tsx`.
- [X] T019 [US1] Build the dashboard viewer route in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and render the saved dashboard name, access role, filters, and widget collection.
- [X] T020 [P] [US1] Build the 12-column CSS Grid editor, drag/resize interactions, and persisted layout controls in `apps/web/components/dashboard/dashboard-grid.tsx` using `@atlaskit/pragmatic-drag-and-drop`.
- [X] T021 [US1] Build the widget picker and editor forms for Number, Bar, Line, Pie/Donut, and Table configuration in `apps/web/components/dashboard/widget-editor.tsx`; expose only owner-accessible projects and enforce the 24-widget editor limit.
- [X] T022 [US1] Build Number, Recharts chart, and TanStack Table renderers in `apps/web/components/dashboard/widget-renderer.tsx`; keep table columns configurable, rows capped at 50, and chart points linked to the authorized drill-in flow.
- [X] T023 [US1] Implement personal date, priority, label, and assignee filters plus viewer-authorized CSV/PNG download controls in `apps/web/components/dashboard/dashboard-controls.tsx`.
- [X] T024 [US1] Implement Redis result caching and cache-key construction in `apps/api/plane/utils/dashboard/cache.py`, including widget configuration, normalized effective project scope, filters, and viewer/owner scope so cached results cannot cross authorization scopes.
- [X] T025 [US1] Implement dashboard-view tracking and a one-minute Celery Beat dispatcher in `apps/api/plane/bgtasks/dashboard_tasks.py` and `apps/api/plane/settings/common.py`; refresh saved-default dashboard data at least every ten minutes for dashboards viewed in the preceding seven days, enqueue due external metric refreshes, and re-resolve current access before computing results.
- [X] T026 [US1] Implement presentation mode and five-minute data refresh in `apps/web/components/dashboard/presentation-mode.tsx`, hiding dashboard controls while preserving the normal authenticated data scope.

**Checkpoint**: User Story 1 works end to end and can be validated without implementing the later stories.

---

## Phase 4: User Story 2 - Co-edit, duplicate, and present a dashboard (Priority: P2)

**Goal**: Support editor collaboration, independently owned duplicates, presentation, ownership transfer, and durable dashboard activity history.

**Independent Test**: Grant an eligible member editor access and verify allowed/denied operations; duplicate as a viewer and confirm ownership/configuration isolation; transfer ownership; inspect activity records for create, delete, sharing, and transfer actions.

### Implementation for User Story 2

- [X] T027 [US2] Add failing unit tests for collaborator role enforcement, ownership transfer, duplicate ownership/configuration isolation, and audit events in `apps/api/plane/tests/unit/views/test_dashboard_collaboration.py` before implementing collaboration endpoints.
- [X] T028 [US2] Add `DashboardCollaborator` and append-only `DashboardAuditEvent` models to `apps/api/plane/db/models/dashboard.py`; use `specs/001-custom-dashboards/data-model.md` as canonical for `DashboardCollaborator.dashboard`, `DashboardCollaborator.member`, `DashboardCollaborator.role`, the unique active pair and editor eligibility, and `DashboardAuditEvent.workspace`, `DashboardAuditEvent.dashboard_id`, `DashboardAuditEvent.dashboard_name`, `DashboardAuditEvent.actor`, `DashboardAuditEvent.action`, `DashboardAuditEvent.metadata`, `DashboardAuditEvent.created_at`, append-only behavior, and indexes.
- [X] T029 [US2] Generate the collaboration and audit migration under `apps/api/plane/db/migrations/` and update the generated `apps/api/migrations_lockfile.txt`.
- [X] T030 [US2] Implement collaborator replacement/listing, ownership transfer, dashboard duplication, and dashboard activity endpoints in `apps/api/plane/app/views/dashboard/collaboration.py`; enforce eligible editor roles, caller ownership of duplicates, 24-widget limit, transfer target membership, copy widget configurations including external metric settings, and omit source grants, public tokens, digest recipients, and audit history from duplicates.
- [X] T031 [US2] Write transactional audit events for create, delete, sharing changes, and ownership transfer in `apps/api/plane/utils/dashboard/audit.py`; store action identity without bearer tokens, external headers, or result data.
- [X] T032 [US2] Extend `apps/api/plane/app/serializers/dashboard.py` to return caller-visible collaborator roles and audit event summaries while omitting hidden grants and secret metadata.
- [X] T033 [US2] Add collaboration, transfer, duplicate, and activity methods to `apps/web/services/dashboard.service.ts` and state handling to `apps/web/store/dashboard.store.ts`.
- [X] T034 [P] [US2] Build collaborator, role, ownership-transfer, and duplicate controls in `apps/web/components/dashboard/collaboration-controls.tsx` with UI affordances matching the server-enforced permissions.
- [X] T035 [US2] Add presentation-mode entry/exit and full-screen layout integration to `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and `apps/web/components/dashboard/presentation-mode.tsx`; reuse the five-minute refresh implemented for User Story 1.

**Checkpoint**: User Story 2 collaboration actions work independently on a dashboard created by User Story 1.

---

## Phase 5: User Story 3 - Add an external metric (Priority: P2)

**Goal**: Let editors configure, test, and display safe external JSON metrics while retaining last-good values on fetch errors.

**Independent Test**: Configure and test a permitted JSON endpoint, verify status and response excerpt are capped, observe the parsed metric and refresh interval, then simulate a failure and confirm the prior value remains with an editor/viewer warning.

### Implementation for User Story 3

- [X] T036 [US3] Add failing unit tests for destination validation, redirect safety, response/body caps, header secrecy, JSON-path parsing, and last-good-value retention in `apps/api/plane/tests/unit/utils/test_dashboard_external.py` before implementing external metric handling.
- [X] T037 [US3] Add external metric configuration validation and encrypted-header handling to `apps/api/plane/app/serializers/dashboard.py`; cite `DashboardWidget.external_header_ciphertext`, `DashboardWidget.config`, and the external fetch-state fields in `specs/001-custom-dashboards/data-model.md`.
- [X] T038 [US3] Implement the shared safe JSON fetch helper in `apps/api/plane/utils/dashboard/external.py` using `plane.utils.url_security.pinned_fetch_following_redirects`, with HTTP(S)-only URLs, localhost rejection, redirect-hop validation, allowlisted internal host/CIDR support, ten-second timeout, 1 MB streamed-body cap, and numeric JSON-path validation.
- [X] T039 [US3] Implement editor-only external source testing in `apps/api/plane/app/views/dashboard/external.py`; return HTTP status and at most 4 KB of body excerpt, preserve an omitted saved header on edits, and never return header values.
- [X] T040 [US3] Implement Celery external metric refresh in `apps/api/plane/bgtasks/dashboard_tasks.py`; honor 5/15/60-minute intervals, persist bounded history and latest error details, and retain `DashboardWidget.external_last_value` when a fetch fails as specified in `specs/001-custom-dashboards/data-model.md`.
- [X] T041 [US3] Add the instance-level external-metrics disable control in `apps/api/plane/license/api/views/configuration.py` and `apps/api/plane/license/api/serializers/configuration.py`, plus workspace external host/CIDR allowlist validation in `apps/api/plane/app/views/dashboard/settings.py`; cite `WorkspaceDashboardSettings.external_metrics_enabled`, `WorkspaceDashboardSettings.allowed_external_cidrs`, and `WorkspaceDashboardSettings.allowed_external_hosts` in `specs/001-custom-dashboards/data-model.md`.
- [X] T042 [P] [US3] Implement external metric editor fields, source-test feedback, last-good value, sparkline, and stale/error warning in `apps/web/components/dashboard/external-metric-editor.tsx` and `apps/web/components/dashboard/external-metric-widget.tsx`.
- [X] T043 [US3] Add external metric service/store methods and response types in `apps/web/services/dashboard.service.ts`, `apps/web/store/dashboard.store.ts`, and `apps/web/types/dashboard.ts`, including `has_external_header` without exposing credential material.

**Checkpoint**: User Story 3 can be validated with a controlled JSON source while dashboard viewer access remains project-scoped.

---

## Phase 6: User Story 4 - Schedule a dashboard digest (Priority: P2)

**Goal**: Schedule or immediately send owner-scoped dashboard snapshots with widget images, table CSVs, and independent recipient unsubscribe.

**Independent Test**: Configure a daily/weekly/monthly digest with workspace and external recipients, send immediately, verify identical owner-scoped snapshots and per-table CSV attachments, then unsubscribe one recipient and confirm other recipients continue receiving.

### Implementation for User Story 4

- [X] T044 [US4] Add failing unit tests for digest schedule validation, recipient limits, owner-scoped snapshot selection, individual unsubscribe, and delivery status in `apps/api/plane/tests/unit/views/test_dashboard_digests.py` before implementing digest endpoints and workers.
- [X] T045 [US4] Add `DashboardDigest` and `DashboardDigestRecipient` models to `apps/api/plane/db/models/dashboard.py`; use `specs/001-custom-dashboards/data-model.md` as canonical for `DashboardDigest.dashboard`, `DashboardDigest.created_by`, `DashboardDigest.name`, `DashboardDigest.schedule_type`, `DashboardDigest.schedule_days`, `DashboardDigest.send_time`, `DashboardDigest.timezone`, `DashboardDigest.subject`, `DashboardDigest.is_enabled`, `DashboardDigest.next_send_at`, `DashboardDigest.last_sent_at`, `DashboardDigestRecipient.digest`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.unsubscribe_token_hash`, `DashboardDigestRecipient.unsubscribed_at`, `DashboardDigestRecipient.last_delivery_status`, and `DashboardDigestRecipient.last_delivery_at`, including schedule, uniqueness, recipient-count, and identity constraints.
- [X] T046 [US4] Generate the digest schema migration under `apps/api/plane/db/migrations/` and update the generated `apps/api/migrations_lockfile.txt`.
- [X] T047 [US4] Implement digest CRUD, schedule validation, immediate-send queueing, and unsubscribe endpoints in `apps/api/plane/app/views/dashboard/digests.py`; enforce five digests per dashboard, at least one eligible recipient, a maximum of 20 external addresses, and per-recipient idempotent unsubscribe.
- [X] T048 [US4] Extend the Celery Beat dispatcher and implement one-delivery-per-recipient tasks in `apps/api/plane/bgtasks/dashboard_tasks.py` and `apps/api/plane/settings/common.py`; calculate daily, selected-weekday, and monthly schedules in the configured IANA timezone and render the same owner-scoped result for every recipient.
- [X] T049 [US4] Implement light-theme per-widget PNG and Table-widget CSV rendering in `apps/api/plane/utils/dashboard/digest_render.py` using Pillow and the shared owner-scoped query service.
- [X] T050 [US4] Implement individual unsubscribe token generation, one-way token hashing, validation, recipient-only opt-out, inline widget numbers, and one-email-per-recipient delivery in `apps/api/plane/utils/dashboard/digest_delivery.py` using rendered attachments from T049 and existing Django email infrastructure.
- [X] T051 [US4] Record digest send audit events and per-recipient delivery results in `apps/api/plane/utils/dashboard/audit.py` and `apps/api/plane/utils/dashboard/digest_delivery.py` without recording recipient tokens or dashboard result data.
- [X] T052 [US4] Implement digest schedule/recipient controls, preview messaging, and Send Now action in `apps/web/components/dashboard/digest-controls.tsx`; connect through `apps/web/services/dashboard.service.ts` and `apps/web/store/dashboard.store.ts`.

**Checkpoint**: User Story 4 can render and send a digest without relying on a viewer session and gives each recipient an independent unsubscribe.

---

## Phase 7: User Story 5 - Publish and embed read-only dashboards (Priority: P2)

**Goal**: Provide revocable public links and expiring embed grants with aggregate-only, owner-scoped responses.

**Independent Test**: Enable public access, open the page and embed without authentication, inspect payloads for aggregate-only content, rotate the link and verify the prior token fails, then disable access and verify public and embed reads fail immediately.

### Implementation for User Story 5

- [X] T053 [US5] Add failing unit tests for public/embed payload redaction, token expiration and revocation, live settings checks, and table row-count-only output in `apps/api/plane/tests/unit/views/test_dashboard_public.py` before implementing public access endpoints.
- [X] T054 [US5] Add `DashboardPublicGrant` and `WorkspaceDashboardSettings` models to `apps/api/plane/db/models/dashboard.py`; use `specs/001-custom-dashboards/data-model.md` as canonical for `DashboardPublicGrant.dashboard`, `DashboardPublicGrant.kind`, `DashboardPublicGrant.token_hash`, `DashboardPublicGrant.issued_at`, `DashboardPublicGrant.expires_at`, `DashboardPublicGrant.revoked_at`, `WorkspaceDashboardSettings.workspace`, `WorkspaceDashboardSettings.dashboards_enabled`, `WorkspaceDashboardSettings.public_dashboards_enabled`, `WorkspaceDashboardSettings.external_metrics_enabled`, `WorkspaceDashboardSettings.allowed_external_cidrs`, and `WorkspaceDashboardSettings.allowed_external_hosts`, including uniqueness, expiry, revocation, and switch constraints.
- [X] T055 [US5] Generate the public-access/settings migration under `apps/api/plane/db/migrations/` and update the generated `apps/api/migrations_lockfile.txt`.
- [X] T056 [US5] Implement public enable, rotate, disable, and embed-grant issuance endpoints in `apps/api/plane/app/views/dashboard/public_access.py`; generate random bearer tokens, persist only hashes, enforce owner/admin/editor distinctions, issue embed grants expiring 365 days after creation, and write transactional public-access audit events through `apps/api/plane/utils/dashboard/audit.py`.
- [X] T057 [US5] Implement unauthenticated public and embed token resolution in `apps/api/plane/app/views/dashboard/public.py`; check token status and live workspace/instance switches on every request and return only owner-scoped aggregates, with row counts only for Table widgets.
- [X] T058 [US5] Implement dedicated public/embed serializers and data mode in `apps/api/plane/app/serializers/dashboard.py` and `apps/api/plane/utils/dashboard/query.py`; exclude item rows, titles, comments, contact details, credentials, filters, exports, and drill-in controls.
- [X] T059 [US5] Add workspace feature, public-dashboard, external-metric, and approved internal destination controls to `apps/api/plane/app/views/dashboard/settings.py`; prevent workspace settings from overriding instance-level disables.
- [X] T060 [P] [US5] Implement public link and embed management controls in `apps/web/components/dashboard/public-access-controls.tsx` and add settings state to `apps/web/store/dashboard.store.ts`.
- [X] T061 [P] [US5] Build the unauthenticated public/embed presentation route in `apps/web/app/public/dashboards/[token]/page.tsx`; render aggregate-only widget views with no table rows, filter/edit controls, downloads, or drill-in links.
- [X] T062 [US5] Add a workspace-level dashboards feature setting and hide dashboard navigation/routes when disabled in `apps/web/components/dashboard/dashboard-navigation.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx`.

**Checkpoint**: User Story 5 is independently revocable and public responses remain aggregate-only even when the dashboard contains Table widgets.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Integrate route documentation and perform feature-wide validation against the design scenarios.

- [X] T063 Add drf-spectacular request/response documentation to `apps/api/plane/app/views/dashboard/dashboard.py`, `data.py`, `widgets.py`, `filters.py`, `export.py`, `drill.py`, `collaboration.py`, `external.py`, `digests.py`, `public_access.py`, `public.py`, and `settings.py` to match `specs/001-custom-dashboards/contracts/dashboard-api.md`.
---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; API routing and Pillow dependency can be prepared first.
- **Foundational (Phase 2)**: Depends on setup and blocks story implementation with core persistence, access rules, and serialization.
- **User Stories (Phase 3+)**: Each story depends on the foundation. The story phases are ordered by the feature priorities; later stories extend the shared dashboard models and API.
- **Polish (Phase 8)**: Depends on all desired user stories being implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; it is the MVP and establishes the dashboard used by later stories.
- **User Story 2 (P2)**: Depends on US1's dashboard lifecycle and uses its persisted widgets for collaboration, duplication, and presentation.
- **User Story 3 (P2)**: Depends on US1's widget configuration and renderer/query flow.
- **User Story 4 (P2)**: Depends on US1's owner-scoped query and widget rendering; it adds its own schedule, email, and recipient models.
- **User Story 5 (P2)**: Depends on US1's owner-scoped aggregate service; public access state is independent of digest delivery.
- The story phases are listed sequentially for incremental delivery because they append migrations and features to shared API modules. After US1 stabilizes the shared dashboard contract, US2–US5 can be split across independent files when contributors coordinate edits to shared models, serializers, tasks, and stores.

### Within Each User Story

- Complete model changes and migrations before views rely on them.
- Complete server-side authorization and data shaping before exposing UI actions.
- Frontend API clients/types can proceed alongside independent backend implementation files after the contract is stable.
- Preserve the current viewer scope for interactive data, and use owner scope only for digest/public/embed rendering.

### Parallel Opportunities

- T015 and T016 can proceed in parallel after the API contract is stable.
- T020 can proceed in parallel with T014's backend export/drill implementation after the grid contract is established.
- T034 can proceed alongside T030's backend collaboration endpoints after the collaborator request shape is settled.
- T042 can proceed alongside T040's external fetch worker once the external metric response shape is agreed.
- T060 and T061 can proceed in parallel after the public response contract is defined.

---

## Parallel Example: User Story 1

```text
After T009–T014 establish the API contract and data response shape:
Task: T015 Define dashboard types in apps/web/types/dashboard.ts
Task: T016 Implement dashboard API client in apps/web/services/dashboard.service.ts

After the widget layout contract is stable:
Task: T020 Build the CSS Grid editor in apps/web/components/dashboard/dashboard-grid.tsx
Task: T014 Implement export and drill-in handlers in apps/api/plane/app/views/dashboard/export.py and apps/api/plane/app/views/dashboard/drill.py
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational persistence, access, and serialization.
3. Complete Phase 3: User Story 1 dashboard creation, widget authoring, scoped viewing, filters, exports, and refresh.
4. Validate the independent test criteria for User Story 1 using `specs/001-custom-dashboards/quickstart.md`.
5. Stop with a usable dashboard MVP before adding collaboration, external metrics, digests, or public access.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver User Story 1 as the dashboard MVP.
3. Add User Story 2 collaboration and presentation.
4. Add User Story 3 external metrics.
5. Add User Story 4 scheduled and immediate digests.
6. Add User Story 5 public pages and embeds.
7. Complete Phase 8 cross-cutting validation.

### Parallel Team Strategy

After Phase 2, assign independent frontend and backend files within a story to different contributors. Keep changes to shared model, serializer, route, task, and store files coordinated, and integrate each user story against its independent test criteria before moving to the next story.
