---
description: "Task list for Access Requests feature implementation"
---

# Tasks: Access Requests

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/access-requests-http.md, quickstart.md

**Tests**: The specification includes independent test criteria and the quickstart defines focused backend and frontend validation, so story-specific test tasks are included.

**Organization**: Tasks are grouped by user story to enable independently reviewable increments.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with tasks touching other files and with no unfinished dependency.
- **[Story]**: User story label for story-phase tasks.
- All implementation tasks name concrete repository paths.

## Path Conventions

- Backend Go code: `pkg/`
- Frontend React code: `public/app/`
- Feature specifications and validation guide: `specs/001-access-requests/`

## Phase 1: Setup (Shared Resource Types)

**Purpose**: Define durable, versioned app platform resource records used by the workflow.

- [ ] T001 [P] Define and validate the AccessRequest app resource in `pkg/registry/apis/accessrequests/access_request.go`; use `specs/001-access-requests/data-model.md` as the canonical definition for AccessRequest.uid, AccessRequest.orgId, AccessRequest.requesterUid, AccessRequest.kind, AccessRequest.target, AccessRequest.approvalHome, AccessRequest.access, AccessRequest.requestedDuration, AccessRequest.justification, AccessRequest.resourceSummary, AccessRequest.policyRevision, AccessRequest.approverSubjects, AccessRequest.requiredApprovals, AccessRequest.status, AccessRequest.extensionOfGrantUid, AccessRequest.grantUid, AccessRequest.createdAt, and AccessRequest.updatedAt.
- [ ] T002 [P] Define and validate the ApprovalPolicy app resource in `pkg/registry/apis/accessrequests/approval_policy.go`; use `specs/001-access-requests/data-model.md` as the canonical definition for ApprovalPolicy.uid, ApprovalPolicy.orgId, ApprovalPolicy.home, ApprovalPolicy.revision, ApprovalPolicy.approvers, ApprovalPolicy.requiredApprovals, ApprovalPolicy.allowedKinds, ApprovalPolicy.defaultDuration, ApprovalPolicy.maximumDuration, ApprovalPolicy.allowPermanentTeamMembership, ApprovalPolicy.slackContactPointUid, ApprovalPolicy.onCallSourceRef, ApprovalPolicy.updatedBy, and ApprovalPolicy.updatedAt.
- [ ] T003 [P] Define append-only Decision and AuditEvent app resources in `pkg/registry/apis/accessrequests/decision.go` and `pkg/registry/apis/accessrequests/audit_event.go`; use `specs/001-access-requests/data-model.md` as the canonical definition for Decision.uid, Decision.requestUid, Decision.actor, Decision.outcome, Decision.channel, Decision.createdAt, Decision.idempotencyKey, AuditEvent.actor, AuditEvent.source, AuditEvent.orgId, AuditEvent.requestUid, AuditEvent.policyUid, AuditEvent.eventType, AuditEvent.timestamp, and AuditEvent.beforeAfterStateReferences.
- [ ] T004 [P] Define TemporaryGrant and NotificationDelivery app resources in `pkg/registry/apis/accessrequests/temporary_grant.go` and `pkg/registry/apis/accessrequests/notification_delivery.go`; use `specs/001-access-requests/data-model.md` as the canonical definition for TemporaryGrant.uid, TemporaryGrant.requestUid, TemporaryGrant.orgId, TemporaryGrant.subjectUid, TemporaryGrant.target, TemporaryGrant.access, TemporaryGrant.startsAt, TemporaryGrant.endsAt, TemporaryGrant.status, TemporaryGrant.contributions, TemporaryGrant.lastError, TemporaryGrant.retryAt, NotificationDelivery.recipient, NotificationDelivery.channel, NotificationDelivery.eventUid, NotificationDelivery.deliveryStatus, NotificationDelivery.retryCount, NotificationDelivery.createdAt, and NotificationDelivery.updatedAt.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Register durable resources, provide safe conditional persistence, and make the service available to API and background components.

- [ ] T005 Register Access Requests resource kinds and owning-organization namespaces in `pkg/registry/apis/accessrequests/register.go`.
- [ ] T006 Implement resource-version guarded create, read, update, and paginated list operations in `pkg/services/accessrequests/store.go` using the app platform resource client.
- [ ] T007 Add shared service interfaces, instance feature settings, duration ceiling validation, and dependency providers in `pkg/services/accessrequests/service.go`, `pkg/services/accessrequests/settings.go`, and `pkg/server/bootstrap/wire/sets.go`.
- [ ] T008 Add common authorization, organization scoping, request-version conflict mapping, and additive route registration in `pkg/api/access_requests.go` and `pkg/api/api.go`.

**Checkpoint**: Resource types, organization-scoped persistence, shared settings, and API registration are ready for story work.

---

## Phase 3: User Story 1 - Request access to a resource (Priority: P1) 🎯 MVP

**Goal**: Let a signed-in user without access request dashboard, folder, or data source access from its resource context, including a valid cross-organization resource.

**Independent Test**: As a signed-in user without access, open a valid resource link, submit a request, have an eligible approver approve it, and confirm the user can open it during the approved period. Confirm unknown targets and disabled cross-organization requests cannot be submitted.

### Tests for User Story 1

- [ ] T009 [P] [US1] Add service and HTTP tests for safe target resolution, policy options, ownership routing, cross-organization gating, and request submission in `pkg/services/accessrequests/resource_request_test.go` and `pkg/api/access_requests_test.go`.
- [ ] T010 [P] [US1] Add request form and resource entry-point tests for a forbidden or missing-access state in `public/app/features/accessRequests/RequestPage.test.tsx` and `public/app/features/dashboard/containers/DashboardPageError.test.tsx`.

### Implementation for User Story 1

- [ ] T011 [P] [US1] Resolve dashboard, folder, and data source targets to safe summaries, owning organization, approval home, requestable access levels, and policy options in `pkg/services/accessrequests/resource_context.go`.
- [ ] T012 [US1] Implement resource request creation, requester identity derivation, policy snapshot, validation, status reads, and paginated request listing in `pkg/services/accessrequests/resource_requests.go`.
- [ ] T013 [US1] Implement resource grant application through access-control services, including cross-organization membership with no basic role, in `pkg/services/accessrequests/grants/resource.go`.
- [ ] T014 [US1] Expose context, submit, list, and read operations from the HTTP contract in `pkg/api/access_requests.go`.
- [ ] T015 [P] [US1] Build the request context, access-level and duration selection, justification form, status view, and RTK Query client in `public/app/features/accessRequests/RequestPage.tsx`, `public/app/features/accessRequests/api.ts`, and `public/app/features/accessRequests/types.ts`.
- [ ] T016 [US1] Add request links to dashboard and data source access-denied states in `public/app/features/dashboard/containers/DashboardPageError.tsx` and `public/app/features/datasources/components/DataSourceLoadError.tsx`.

**Checkpoint**: Resource requests can be submitted and independently reviewed from a valid target, with cross-organization rules enforced by the server.

---

## Phase 4: User Story 2 - Review and decide a request (Priority: P1)

**Goal**: Let eligible approvers review and decide requests in Grafana or configured Slack, and notify the requester and approvers with a durable decision timeline.

**Independent Test**: Submit under one- and two-approval policies, verify eligible actors and requester exclusion, decide in Grafana and (when configured) Slack, then confirm outcome, history, notifications, and Slack message update.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add tests for one/two approval thresholds, immediate denial, requester exclusion, admin override, version conflicts, and idempotent decision replay in `pkg/services/accessrequests/decisions_test.go`.
- [ ] T018 [P] [US2] Add tests for notification creation, Slack signature/token validation, callback replay, and requester/approver timeline rendering in `pkg/services/accessrequests/notifications_test.go`, `pkg/api/access_requests_slack_test.go`, and `public/app/features/accessRequests/ReviewPage.test.tsx`.

### Implementation for User Story 2

- [ ] T019 [US2] Resolve snapshotted approver subjects and implement atomic one/two-approval decision transitions with server-derived actor and channel in `pkg/services/accessrequests/decisions.go`.
- [ ] T020 [P] [US2] Implement durable Grafana, email, and Slack delivery records, retries, request links, and updateable Slack message IDs in `pkg/services/accessrequests/notifications.go`.
- [ ] T021 [US2] Implement verified Slack interactive callbacks with short-lived signed action tokens and shared decision-service authorization in `pkg/api/access_requests_slack.go` and `pkg/services/accessrequests/slack_actions.go`.
- [ ] T022 [US2] Expose decision operations and notification delivery triggers through `pkg/api/access_requests.go`.
- [ ] T023 [P] [US2] Build approver review, approve/deny actions, decision timeline, and request notification state in `public/app/features/accessRequests/ReviewPage.tsx` and `public/app/features/accessRequests/RequestTimeline.tsx`.
- [ ] T024 [US2] Route supported internal runbook or chatops request creation through the shared request service with validated intended approval home in `pkg/services/accessrequests/integrations.go`.

**Checkpoint**: Eligible decisions are authorized and recorded consistently across Grafana and Slack, with notification delivery state visible in the request timeline.

---

## Phase 5: User Story 3 - Receive temporary access and let it end (Priority: P1)

**Goal**: Apply approved grants with attributable contributions, expire or revoke them safely, remind requesters, and process extensions against the existing grant.

**Independent Test**: Approve a time-limited request, verify access, then expire or revoke it and confirm only grant-owned access is removed. Confirm a separate access assignment remains and an approved extension updates the existing grant end time.

### Tests for User Story 3

- [ ] T025 [P] [US3] Add lifecycle tests for idempotent grant retries, expiry, authorized revocation, reminder timing, extension, and preservation of independently assigned access in `pkg/services/accessrequests/grants/lifecycle_test.go`.
- [ ] T026 [P] [US3] Add API and frontend tests for grant period, extension request, revocation controls, and terminal lifecycle status in `pkg/api/access_requests_lifecycle_test.go` and `public/app/features/accessRequests/GrantDetails.test.tsx`.

### Implementation for User Story 3

- [ ] T027 [US3] Implement durable grant state transitions and idempotent grant application; validate TemporaryGrant.uid, TemporaryGrant.requestUid, TemporaryGrant.orgId, TemporaryGrant.subjectUid, TemporaryGrant.target, TemporaryGrant.access, TemporaryGrant.startsAt, TemporaryGrant.endsAt, TemporaryGrant.status, TemporaryGrant.contributions, TemporaryGrant.lastError, and TemporaryGrant.retryAt against `specs/001-access-requests/data-model.md` in `pkg/services/accessrequests/grants/lifecycle.go`.
- [ ] T028 [US3] Add grant-source attribution and removal for resource permission contributions without replacing direct or inherited ACL assignments in `pkg/services/accessrequests/grants/resource_contributions.go`.
- [ ] T029 [US3] Implement leader-coordinated, bounded processing for expiry, 15-minute reminders, failed grant retries, and delivery retries in `pkg/services/accessrequests/worker.go` and register it in `pkg/server/bootstrap/wire/sets.go`.
- [ ] T030 [US3] Implement authorized early revoke and reminder-generated extension request validation in `pkg/services/accessrequests/grants/operations.go` and expose them from `pkg/api/access_requests.go`.
- [ ] T031 [P] [US3] Show grant start/end and lifecycle history, offer extension at reminder, and expose authorized revoke actions in `public/app/features/accessRequests/GrantDetails.tsx` and `public/app/features/accessRequests/RequestTimeline.tsx`.

**Checkpoint**: Temporary resource access can be retried, extended, expired, or revoked without removing independent access sources.

---

## Phase 6: User Story 4 - Get access automatically while on call (Priority: P1)

**Goal**: Approve eligible requests synchronously when a trusted on-call resolver confirms the requester is currently on call; fall back to human review on any lookup failure.

**Independent Test**: Configure an on-call source, submit as the current on-call user, and verify an on-call decision and usable grant within one minute. Confirm non-on-call, timeout, invalid identity, and provider-error cases remain pending for human review.

### Tests for User Story 4

- [ ] T032 [P] [US4] Add on-call resolver and submission tests for successful identity matching, timeout, invalid response, provider errors, and human-review fallback in `pkg/services/accessrequests/oncall_test.go`.

### Implementation for User Story 4

- [ ] T033 [US4] Define an injected OnCallResolver and supported-source adapter with strict timeout and Grafana identity validation in `pkg/services/accessrequests/oncall.go`.
- [ ] T034 [US4] Run on-call resolution during request submission, record automatic approval as the on-call schedule, and route unresolved cases to the normal approver set in `pkg/services/accessrequests/decisions.go` and `pkg/services/accessrequests/resource_requests.go`.
- [ ] T035 [US4] Add the on-call resolver provider to service initialization in `pkg/server/bootstrap/wire/sets.go`.

**Checkpoint**: On-call requests receive immediate grants only after a successful, current identity match; all uncertain results remain in human review.

---

## Phase 7: User Story 5 - Request team membership or role elevation (Priority: P2)

**Goal**: Route team membership to team owners and role elevation to dashboard folder owners or organization administrators, then apply grants through existing domain services.

**Independent Test**: Submit team membership and Editor/Admin role requests from dashboard and non-dashboard contexts; verify the approval home and confirm an approved grant follows its configured duration.

### Tests for User Story 5

- [ ] T036 [P] [US5] Add routing and grant tests for team ownership, dashboard-folder role requests, organization role requests, permanent team membership policy, and preservation of independent membership/role assignments in `pkg/services/accessrequests/team_role_test.go`.
- [ ] T037 [P] [US5] Add tests for team and role request entry points and disabled role-elevation states in `public/app/features/accessRequests/TeamRoleRequest.test.tsx`.

### Implementation for User Story 5

- [ ] T038 [US5] Resolve team membership and organization role request targets and approval homes, enforcing role elevation setting and excluding Server Admin, in `pkg/services/accessrequests/team_role_requests.go`.
- [ ] T039 [US5] Implement team membership grant contributions through `team.Service`, preserving independently sourced membership on expiry, in `pkg/services/accessrequests/grants/team.go`.
- [ ] T040 [US5] Implement Editor/Admin organization role grant contributions through `org.Service`, preserving independently assigned membership and role access on expiry, in `pkg/services/accessrequests/grants/org_role.go`.
- [ ] T041 [P] [US5] Add team membership and role elevation request choices and team-page entry points in `public/app/features/accessRequests/TeamRoleRequest.tsx` and `public/app/features/teams/TeamPages.tsx`.

**Checkpoint**: Team and role requests use the correct owners and their grant contributions can be ended independently.

---

## Phase 8: User Story 6 - Manage who approves requests (Priority: P2)

**Goal**: Let authorized home administrators manage approval policies, inheritance, organization settings, approvers, constraints, Slack destinations, on-call sources, and policy history.

**Independent Test**: Configure policies as administrators of folders, teams, data sources, and organizations; submit requests and verify inheritance, approver fallback, allowed kinds, duration limits, feature gates, on-call testing, and audited history.

### Tests for User Story 6

- [ ] T042 [P] [US6] Add policy tests for home authorization, folder inheritance, approver fallback, revision snapshots, duration/kind constraints, feature settings, and audit history in `pkg/services/accessrequests/policies_test.go`.
- [ ] T043 [P] [US6] Add on-call test endpoint, policy editor, settings page, and feature-disable UI tests in `pkg/api/access_requests_policies_test.go` and `public/app/features/accessRequests/PolicyPage.test.tsx`.

### Implementation for User Story 6

- [ ] T044 [US6] Implement policy read/write, revision preconditions, folder inheritance, home administrator fallback, and approver eligibility in `pkg/services/accessrequests/policies.go`.
- [ ] T045 [US6] Validate policy administrators and policy contents, append policy audit events, and expose policy history in `pkg/services/accessrequests/policy_audit.go` and `pkg/api/access_requests.go`.
- [ ] T046 [US6] Expose policy CRUD, organization settings, and on-call resolver test operations from the HTTP contract in `pkg/api/access_requests.go`.
- [ ] T047 [P] [US6] Build policy and organization settings pages for approvers, required approvals, allowed kinds, duration defaults/maximums, Slack contact point, on-call source, feature enablement, and role elevation in `public/app/features/accessRequests/PolicyPage.tsx` and `public/app/features/accessRequests/SettingsPage.tsx`.
- [ ] T048 [US6] Add policy and organization setting entry points for authorized folder, team, data source, and organization administrators in `public/app/features/accessRequests/AccessRequestRoutes.tsx`.

**Checkpoint**: Administrators can configure and audit policies at each supported approval home, with server-side enforcement matching the UI.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete generated registration, verify documented flows, and align operational behavior across the stories.

- [ ] T049 Regenerate Wire output for Access Requests providers and worker registration in `pkg/server/bootstrap/wire/wire_gen.go` using the repository's Go generation workflow.
- [ ] T050 Review request, policy, grant, notification, and audit access boundaries against the HTTP contract in `pkg/api/access_requests.go`, `pkg/services/accessrequests/service.go`, and `pkg/services/accessrequests/policies.go`.
- [ ] T051 Update `specs/001-access-requests/quickstart.md` if implemented route details or local validation prerequisites changed, and verify its documented scenarios against the finished feature.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; resource model files can be implemented in parallel after agreeing on the canonical data model.
- **Foundational (Phase 2)**: Depends on Setup; organization-scoped persistence and registration block all user stories.
- **User Stories (Phases 3–8)**: Depend on the Foundational phase. Complete stories in priority order for the simplest integrated delivery; parallel work is possible when tasks touch separate files and interfaces are agreed.
- **Polish (Phase 9)**: Depends on all selected stories and generated service providers being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another user story. This is the MVP slice.
- **User Story 2 (P1)**: Starts after Phase 2; consumes the request and policy snapshot records established by US1 and Setup. Its decision service is required by US3 and US4.
- **User Story 3 (P1)**: Starts after Phase 2; approval decisions from US2 trigger grant application. US5 adds team and organization role grant adapters to the lifecycle.
- **User Story 4 (P1)**: Starts after Phase 2; uses US1 submission and US2 decision/grant operations. On-call policy fields can be seeded for service validation before US6 exposes their administrator UI.
- **User Story 5 (P2)**: Starts after Phase 2; uses the shared request, decision, and grant lifecycle from US1–US3.
- **User Story 6 (P2)**: Starts after Phase 2; policy and settings enforcement is consumed by US1–US5. Complete its UI before declaring administration workflows fully delivered.

### Within Each User Story

- Story tests are separate files and may be authored in parallel before implementation.
- Implement target/policy resolution before service operations, service operations before HTTP/UI integration, and grant lifecycle before grant-specific UI.
- Every decision and grant mutation uses the shared service and resource-version checks; UI visibility does not replace server authorization.

### Parallel Opportunities

- T001–T004 create separate resource definition files and can run in parallel.
- T009 and T010 can run in parallel; T011 is independent of the frontend work in T015/T016.
- T017 and T018 can run in parallel; T020 and T023 can proceed independently after decision and notification interfaces are agreed.
- T025 and T026 can run in parallel; T028 and T031 touch separate backend/frontend files after T027's lifecycle contract is agreed.
- T036 and T037 can run in parallel; T039 and T040 use separate grant adapters after T038 defines the request shapes.
- T042 and T043 can run in parallel; T047 can proceed independently from backend implementation once policy API shapes are stable.
- User stories can be assigned to separate implementers after Phase 2, with the dependencies above observed for integrated validation.

## Parallel Example: User Story 1

```bash
# These tests cover separate backend and frontend files:
Task: "T009 service and HTTP tests in pkg/services/accessrequests/resource_request_test.go and pkg/api/access_requests_test.go"
Task: "T010 request page and dashboard error entry-point tests in public/app/features/accessRequests/RequestPage.test.tsx and public/app/features/dashboard/containers/DashboardPageError.test.tsx"

# These implementation tasks touch separate backend and frontend areas:
Task: "T011 resource context resolver in pkg/services/accessrequests/resource_context.go"
Task: "T015 request page and API client in public/app/features/accessRequests/RequestPage.tsx, public/app/features/accessRequests/api.ts, and public/app/features/accessRequests/types.ts"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3: User Story 1.
3. Validate resource context, request submission, cross-organization restrictions, approval, and usable resource access independently.
4. Add US2 for review/decision notifications, followed by US3 for durable temporary-grant expiry and revocation.

### Incremental Delivery

1. Deliver resource request submission and resource access as the first usable increment.
2. Add approver review, decisions, notification delivery, and supported workflow integration.
3. Add grant expiry, reminders, extensions, and early revocation.
4. Add on-call approvals, then team and role request kinds.
5. Add policy administration, organization settings, and audited history to complete configuration workflows.

### Parallel Team Strategy

1. Complete Phase 1 and Phase 2 together to establish shared resource and service contracts.
2. Assign US1 request entry and resource context, US2 decision/notification, and US3 grant lifecycle to separate contributors after interfaces are agreed.
3. Implement US4, US5, and US6 against those shared contracts; keep backend service and frontend page work in separate files.

## Notes

- `[P]` marks tasks that can work in parallel without editing the same files or depending on incomplete tasks.
- User story labels are limited to their corresponding story phases; Setup, Foundational, and Polish tasks have no story label.
- Tasks cite `data-model.md` for canonical field constraints instead of duplicating those rules in implementation prose.
- The plan uses app platform resources and resource-version preconditions; no legacy SQL migration or unified storage protobuf change is planned.
