---
description: "Task list for the Access Requests feature"
---

# Tasks: Access Requests

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: `plan.md`, `spec.md`; supporting details from `research.md`, `data-model.md`, `contracts/`, and `quickstart.md`.

**Tests**: Included because the plan and feature scenarios call for service, API, worker, and UI tests.

**Organization**: Tasks are grouped by user story. Backend and frontend tests are placed before their implementation tasks within each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because the task edits distinct files and has no unfinished task dependency.
- **[Story]**: User story associated with the task.
- Descriptions name the implementation or test file paths.

## Path Conventions

- Go backend: `pkg/services/accessrequests/`, `pkg/services/sqlstore/migrations/`, `pkg/api/`, and `pkg/server/`.
- React frontend: `public/app/features/access-requests/`, with entry-point integrations in the existing resource features.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish durable feature records and the storage migration needed by all user stories.

- [X] T001 [P] Define access request, approval policy, decision, access grant, and event/outbox domain records and transition enums in `pkg/services/accessrequests/model.go`; align fields with `data-model.md` Access Request.id, Access Request.org_id, Access Request.requester_user_id, Access Request.kind, Access Request.target_uid, Access Request.requested_access, Access Request.home_kind, Access Request.home_uid, Access Request.justification, Access Request.requested_duration, Access Request.summary, Access Request.policy_revision, Access Request.status, Access Request.extension_of_grant_id, Access Request.created_at, Access Request.updated_at, Access Request.resolved_at; Approval Policy.required_approvals, Approval Policy.allowed_kinds, Approval Policy.default_duration, Approval Policy.maximum_duration, Approval Policy.allow_permanent_team_membership, Approval Policy.slack_contact_point_uid, Approval Policy.on_call_source, Approval Policy.revision; Decision.outcome, Decision.channel; Access Grant.ends_at, Access Grant.status, Access Grant.applied_effect, Access Grant.last_reminder_at; Request Event and Notification Outbox.event_type, Request Event and Notification Outbox.payload, Request Event and Notification Outbox.delivery_status, Request Event and Notification Outbox.attempt_count, Request Event and Notification Outbox.next_attempt_at.
- [X] T002 [P] Add append-only access-request, policy, decision, grant, event, and notification-outbox tables with indexes in `pkg/services/sqlstore/migrations/access_requests_mig.go`, register the migration in `pkg/services/sqlstore/migrations/migrations.go`, and update `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide tenant-scoped persistence, configuration, service construction, and route registration used by all stories.

**⚠️ CRITICAL**: Complete this phase before implementing user-story behavior.

- [X] T003 Implement tenant-scoped SQLStore repositories and transactional request, policy, decision, grant, event, and outbox operations in `pkg/services/accessrequests/store.go`; persist canonical fields from `data-model.md` Access Request.org_id, Access Request.status, Approval Policy.org_id, Approval Policy.home_kind, Approval Policy.home_uid, Decision.request_id, Access Grant.org_id, Access Grant.status, Request Event and Notification Outbox.org_id, Request Event and Notification Outbox.created_at.
- [X] T004 [P] Add feature configuration types and validation for organization enablement, role-elevation enablement, cross-organization requests, grant-duration defaults/ceiling, and Slack signing-secret access in `pkg/services/accessrequests/config.go`.
- [ ] T005 [P] Register access-request service and background-service providers in `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/sets.go`, and regenerate the Wire output required by those providers.
- [ ] T006 [P] Register authenticated Access Requests API routes with the core HTTP API in `pkg/api/api.go`, keeping the Slack action route available for signature-authenticated callbacks.

**Checkpoint**: Migration, storage, configuration, service construction, and API routing are ready for story work.

---

## Phase 3: User Story 1 - Request access to a resource (Priority: P1) 🎯 MVP

**Goal**: Let a signed-in user discover a denied dashboard, folder, or datasource request path, submit a policy-valid request, receive a basic approval, and get time-bounded resource access.

**Independent Test**: Open a denied resource link as a requester, submit a request, approve it as an eligible reviewer, verify the requester receives the requested resource access, then expire the grant and verify independently supplied access remains.

### Tests for User Story 1

- [X] T007 [P] [US1] Add service tests for target/home resolution, sanitized target context, request validation, single-approval resolution, resource grant application, and grant expiry behavior in `pkg/services/accessrequests/service_test.go`.
- [ ] T008 [P] [US1] Add API tests for target-context visibility, request creation, unauthorized access, and request status retrieval in `pkg/services/accessrequests/api/api_test.go`.
- [ ] T009 [P] [US1] Add request-form and denied-resource entry-point tests in `public/app/features/access-requests/pages/RequestPage.test.tsx` and `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.test.ts`.

### Implementation for User Story 1

- [ ] T010 [US1] Implement canonical target lookup, policy-home resolution, redacted summaries, allowed access/duration choices, and request validation in `pkg/services/accessrequests/policy.go` and `pkg/services/accessrequests/service.go`; enforce `data-model.md` Access Request.kind, Access Request.target_uid, Access Request.requested_access, Access Request.home_kind, Access Request.home_uid, Access Request.justification, Access Request.requested_duration, Access Request.summary, and Access Request.policy_revision.
- [ ] T011 [US1] Implement resource request creation, requester status reads, one-approval decision transition, resource access application, and attributable grant recording in `pkg/services/accessrequests/service.go` and `pkg/services/accessrequests/grant.go`; enforce `data-model.md` Access Request.status, Decision.outcome, Decision.channel, Access Grant.org_id, Access Grant.user_id, Access Grant.target_kind, Access Grant.target_uid, Access Grant.access_level, Access Grant.starts_at, Access Grant.ends_at, Access Grant.status, and Access Grant.applied_effect.
- [X] T012 [US1] Implement Grafana-authenticated `GET /target-context`, `GET /requests`, `POST /requests`, and `GET /requests/{requestId}` handlers in `pkg/services/accessrequests/api/api.go` using the API contract request and target-context schemas.
- [X] T013 [P] [US1] Add typed request, target-context, and request-status API hooks and shared feature types in `public/app/features/access-requests/api/accessRequestsApi.ts` and `public/app/features/access-requests/types.ts`.
- [X] T014 [US1] Build the target summary, allowed access/duration selector, justification form, approver/destination display, and submission status page in `public/app/features/access-requests/pages/RequestPage.tsx` and `public/app/features/access-requests/components/RequestForm.tsx`.
- [X] T015 [US1] Add request actions for denied dashboard, folder, and datasource views in `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts`, `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`, and `public/app/features/datasources/components/DataSourceLoadError.tsx`.
- [X] T016 [US1] Register request, request-detail, and requester-inbox routes in `public/app/routes/routes.tsx` and implement the requester request list in `public/app/features/access-requests/pages/RequestsPage.tsx`.

**Checkpoint**: A requester can discover and submit a valid resource request, an eligible reviewer can approve it, and the resulting resource grant can expire safely.

---

## Phase 4: User Story 2 - Review and decide a request (Priority: P1)

**Goal**: Give eligible reviewers an authorized inbox and history, support one- or two-approval decisions, notify the right people, and accept verified Slack decisions.

**Independent Test**: Submit a request under a known policy; verify only eligible reviewers and organization administrators can inspect and decide it, verify one/two-approval resolution and requester exclusion, and confirm the decision channel and requester notification.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add tests for reviewer eligibility, requester self-approval exclusion, one/two-approval transitions, denial precedence, decision concurrency, and notification outbox records in `pkg/services/accessrequests/service_test.go`.
- [ ] T018 [P] [US2] Add Slack callback tests for invalid/stale signatures, mismatched request/channel/message, unknown or ineligible actor, idempotent delivery, and successful decision in `pkg/services/accessrequests/api/api_test.go`.
- [X] T019 [P] [US2] Add reviewer inbox and decision-history UI tests in `public/app/features/access-requests/pages/ReviewPage.test.tsx`.

### Implementation for User Story 2

- [X] T020 [US2] Implement reviewer authorization, request inbox queries, append-only decision recording, atomic approval-count evaluation, and requester-exclusion fallback in `pkg/services/accessrequests/service.go` and `pkg/services/accessrequests/policy.go`; enforce `data-model.md` Approval Policy.required_approvals, Approval Policy.approver_user_ids, Approval Policy.approver_team_ids, Decision.actor_user_id, Decision.outcome, Decision.channel, Decision.created_at, and Access Request.status.
- [ ] T021 [US2] Implement sanitized in-app/email notification delivery and retryable outbox processing for request submission and decisions in `pkg/services/accessrequests/notifier.go` and `pkg/services/accessrequests/worker.go`; enforce `data-model.md` Request Event and Notification Outbox.event_type, Request Event and Notification Outbox.channel, Request Event and Notification Outbox.recipient_user_id, Request Event and Notification Outbox.payload, Request Event and Notification Outbox.delivery_status, Request Event and Notification Outbox.attempt_count, and Request Event and Notification Outbox.next_attempt_at.
- [X] T022 [US2] Implement Slack interactive callback signature/timestamp verification, originating message and channel binding, actor-to-Grafana eligibility mapping, and idempotent decision dispatch in `pkg/services/accessrequests/api/api.go` and `pkg/services/accessrequests/notifier.go`.
- [X] T023 [US2] Implement reviewer inbox, request detail, decision history, and approve/deny actions in `public/app/features/access-requests/pages/ReviewPage.tsx` and `public/app/features/access-requests/components/DecisionHistory.tsx`.
- [X] T024 [US2] Add typed reviewer-list and decision mutations in `public/app/features/access-requests/api/accessRequestsApi.ts` and register reviewer routes in `public/app/routes/routes.tsx`.

**Checkpoint**: Requests can be reviewed only by authorized users; decisions, notifications, and supported Slack actions follow the same serialized decision rules.

---

## Phase 5: User Story 3 - Manage approval policies (Priority: P2)

**Goal**: Let home administrators manage approvers, thresholds, request kinds, duration limits, Slack destination, on-call source, and organization feature settings.

**Independent Test**: Create or update a home policy, submit requests against it, and verify approver routing, folder inheritance, allowed kinds, duration limits, notifications, and organization controls.

### Tests for User Story 3

- [X] T025 [P] [US3] Add tests for policy validation, folder inheritance/override, home-administrator authorization, allowed request kinds, duration limits, and organization settings in `pkg/services/accessrequests/policy_test.go`.
- [X] T026 [P] [US3] Add policy editor and organization-settings UI tests in `public/app/features/access-requests/pages/PolicyPage.test.tsx` and `public/app/features/access-requests/pages/OrganizationSettingsPage.test.tsx`.

### Implementation for User Story 3

- [X] T027 [US3] Implement policy read/write, revision history, approver validation, folder ancestor inheritance, and per-home administrator authorization in `pkg/services/accessrequests/policy.go` and `pkg/services/accessrequests/service.go`; enforce `data-model.md` Approval Policy.home_kind, Approval Policy.home_uid, Approval Policy.approver_user_ids, Approval Policy.approver_team_ids, Approval Policy.required_approvals, Approval Policy.allowed_kinds, Approval Policy.default_duration, Approval Policy.maximum_duration, Approval Policy.allow_permanent_team_membership, Approval Policy.slack_contact_point_uid, Approval Policy.on_call_source, and Approval Policy.revision.
- [X] T028 [US3] Implement `GET/PUT /policies/{homeKind}`, `/policies/{homeKind}/on-call-test`, and `GET/PUT /settings/organization` handlers in `pkg/services/accessrequests/api/api.go`, including redacted integration responses and instance/organization setting enforcement.
- [X] T029 [US3] Build home policy editor and organization Access Requests settings pages in `public/app/features/access-requests/pages/PolicyPage.tsx` and `public/app/features/access-requests/pages/OrganizationSettingsPage.tsx`.
- [X] T030 [US3] Add policy/settings API hooks and contextual folder, team, and datasource policy entry points in `public/app/features/access-requests/api/accessRequestsApi.ts`, `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`, `public/app/features/teams/TeamPages.tsx`, and `public/app/features/datasources/components/DataSourceTabPage.tsx`.

**Checkpoint**: Administrators can configure policy at each supported home, and requests use the nearest applicable validated policy.

---

## Phase 6: User Story 4 - Request membership or role elevation (Priority: P2)

**Goal**: Support team membership and temporary organization Editor/Admin elevation with the specified home routing and safe restoration behavior.

**Independent Test**: Submit and approve team membership and organization role requests under their respective policies; verify correct routing and that grant expiry/revocation removes only grant-attributed changes.

### Tests for User Story 4

- [ ] T031 [P] [US4] Add service tests for team membership, permanent-membership policy, dashboard-context role home resolution, cross-organization no-basic-role membership, and conditional prior-role restoration in `pkg/services/accessrequests/grant_test.go`.
- [ ] T032 [P] [US4] Add team membership and role-elevation request UI tests in `public/app/features/access-requests/pages/RequestPage.test.tsx` and `public/app/features/teams/TeamPages.test.tsx`.

### Implementation for User Story 4

- [ ] T033 [US4] Implement team and organization-role request validation and canonical home resolution in `pkg/services/accessrequests/policy.go` and `pkg/services/accessrequests/service.go`; enforce `data-model.md` Access Request.kind, Access Request.target_uid, Access Request.requested_access, Access Request.home_kind, Access Request.home_uid, Access Request.requested_duration, Approval Policy.allowed_kinds, and Approval Policy.allow_permanent_team_membership.
- [ ] T034 [US4] Implement membership and basic-role mutations through Grafana team and organization services, record their attributable effects, and restore prior role only when the current role still matches the grant-applied role in `pkg/services/accessrequests/grant.go`; enforce `data-model.md` Access Grant.target_kind, Access Grant.target_uid, Access Grant.access_level, Access Grant.ends_at, Access Grant.status, and Access Grant.applied_effect.
- [X] T035 [US4] Add team-membership and role-elevation submission context and controls to `public/app/features/access-requests/pages/RequestPage.tsx`, and add team request/policy entry points in `public/app/features/teams/TeamPages.tsx`.

**Checkpoint**: Team and role requests route to the proper home and reversible grants preserve unrelated membership or role changes.

---

## Phase 7: User Story 5 - Receive on-call access and manage an active grant (Priority: P2)

**Goal**: Approve confirmed responders immediately, fall back safely on on-call failures, and support reminders, extension approval, early revocation, and multi-node expiry processing.

**Independent Test**: Submit as an on-call responder and non-responder, verify immediate approval versus human review, then exercise reminder, approved extension, early revocation, and scheduled expiry with safe retries.

### Tests for User Story 5

- [ ] T036 [P] [US5] Add tests for affirmative on-call approval, provider failure fallback/health events, reminder timing, extension linkage, idempotent revocation/expiry, worker retries, and server-lock coordination in `pkg/services/accessrequests/worker_test.go` and `pkg/services/accessrequests/oncall/oncall_test.go`.
- [ ] T037 [P] [US5] Add grant lifecycle UI tests for extension request, expiry reminder, and authorized early revocation in `public/app/features/access-requests/components/GrantControls.test.tsx`.

### Implementation for User Story 5

- [ ] T038 [US5] Implement `OnCallResolver` and Grafana IRM, PagerDuty, Opsgenie, and bounded custom-endpoint adapters with fail-closed human-review fallback in `pkg/services/accessrequests/oncall/resolver.go`, `pkg/services/accessrequests/oncall/grafana_irm.go`, `pkg/services/accessrequests/oncall/pagerduty.go`, `pkg/services/accessrequests/oncall/opsgenie.go`, `pkg/services/accessrequests/oncall/custom.go`, and `pkg/services/accessrequests/service.go`; record the provider/schedule decision in `pkg/services/accessrequests/model.go` using `data-model.md` Decision.outcome, Decision.channel, Decision.actor_label, Decision.provider_reference, and Decision.created_at.
- [X] T039 [US5] Implement bounded, server-lock-coordinated scans for due reminders, outbox retries, grant expiry, grant reversion, and extension end-time updates in `pkg/services/accessrequests/worker.go` and `pkg/services/accessrequests/grant.go`; enforce `data-model.md` Access Grant.ends_at, Access Grant.status, Access Grant.applied_effect, Access Grant.last_reminder_at, Access Grant.revoked_by, Request Event and Notification Outbox.next_attempt_at, and Request Event and Notification Outbox.delivered_at.
- [X] T040 [US5] Implement extension request and authorized early-revocation endpoints in `pkg/services/accessrequests/api/api.go`, including the `POST /grants/{grantId}/extensions` and `POST /grants/{grantId}/revoke` contract operations; link each new extension request to its active grant as defined by `data-model.md` Access Request.extension_of_grant_id.
- [X] T041 [US5] Add extension and revoke API hooks and active-grant controls in `public/app/features/access-requests/api/accessRequestsApi.ts` and `public/app/features/access-requests/components/GrantControls.tsx`.
- [X] T042 [US5] Connect policy source testing and on-call health results to the policy editor in `public/app/features/access-requests/pages/PolicyPage.tsx`.

**Checkpoint**: On-call, extension, reminder, expiry, and revocation paths are durable, retryable, and safe across Grafana nodes.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete integrations and verify the end-to-end quickstart and security boundaries.

- [ ] T043 [P] Register the access-request worker in the lifecycle and server-lock setup required by `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/sets.go`, and confirm generated Wire output includes the service and worker.
- [X] T044 [P] Review API and UI summaries, logs, events, notifications, and Slack payload handling for tenant isolation and removal of credentials/secure values in `pkg/services/accessrequests/` and `public/app/features/access-requests/`.
- [X] T045 Run the implementation checks documented by `specs/001-access-requests/quickstart.md`, including `go test ./pkg/services/accessrequests/...` and `pnpm exec jest --no-watch public/app/features/access-requests`.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; defines feature records and the durable migration.
- **Foundational (Phase 2)**: Depends on Setup and blocks all stories through persistence, config, service wiring, and route registration.
- **User Stories (Phases 3-7)**: Start after Phase 2. Story 2 builds on the basic single-approval path from US1; US3 policy management is needed to configure policy variants used by US4/US5. US4 and US5 reuse request/review and policy foundations.
- **Polish (Phase 8)**: Depends on the desired user stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational; provides the MVP resource request and basic approval/grant path.
- **US2 (P1)**: Depends on US1's request records and decision service; adds the full reviewer workflow, multi-approval, notifications, and Slack actions.
- **US3 (P2)**: Depends on shared request/policy storage; provides administrator-managed home policies and organization settings.
- **US4 (P2)**: Depends on US1 request/grant flows and US3 policy controls for team and role-specific configuration.
- **US5 (P2)**: Depends on US2 decisions, US3 policy configuration, and US1 grants; adds on-call and lifecycle handling.

### Within Each User Story

- Tests precede implementation tasks for that story.
- Domain and policy behavior precedes API/UI integration where applicable.
- API hooks precede pages that consume them.
- Grant lifecycle work uses the persisted grant effects and transitions defined in Phase 1.

### Parallel Opportunities

- T004 can proceed alongside T003 after the domain model is in place; T005 and T006 can proceed in parallel once service interfaces are defined.
- Within each story, test files can be drafted in parallel when they target distinct files. UI tests and backend tests can proceed in parallel.
- In US1, target/request backend work and typed frontend API work can proceed in parallel after shared types/interfaces are agreed; denied dashboard, folder, and datasource entry points target separate resource feature areas.
- In US2, Slack callback implementation and reviewer UI work can proceed in parallel after the decision service contract is stable.
- In US3, policy editor and organization settings pages are separate files and can be implemented in parallel after policy API shapes are stable.
- US4 and US5 are parallelizable after US1, US2, and US3 foundations are complete; their test files can be prepared alongside implementation in separate files.

## Parallel Example: User Story 1

```text
Task: T007 service tests in pkg/services/accessrequests/service_test.go
Task: T008 API tests in pkg/services/accessrequests/api/api_test.go
Task: T009 request UI tests in public/app/features/access-requests/pages/RequestPage.test.tsx
Task: T013 typed feature API in public/app/features/access-requests/api/accessRequestsApi.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2 so the domain data, persistence, and service are available.
2. Complete Phase 3 to deliver denied-resource request submission, basic approval, and time-bounded resource grants.
3. Validate the US1 independent test from `spec.md` before expanding the workflow.

### Incremental Delivery

1. Add US2 for reviewer inbox, decision history, multi-approval, notifications, and Slack decisions.
2. Add US3 for policy administration and organization settings.
3. Add US4 for team membership and organization role elevation.
4. Add US5 for on-call approval, reminders, extensions, revocation, and durable expiry processing.
5. Complete Phase 8 cross-cutting verification using `quickstart.md`.

## Notes

- Every task follows the required checkbox, sequential task ID, optional parallel marker, story label for story work, and file-path description format.
- `[P]` marks only work that can proceed independently in distinct files after its stated prerequisites.
- Constrained domain fields are cited using their canonical `data-model.md` entity and field names in the implementing task descriptions.
