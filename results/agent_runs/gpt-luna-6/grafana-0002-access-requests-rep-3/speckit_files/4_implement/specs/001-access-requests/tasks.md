---
description: "Task list for implementing Access Requests"
---

# Tasks: Access Requests

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/access-requests.openapi.yaml`, `research.md`, `quickstart.md`

**Tests**: Include focused Go and frontend tests as required by the repository guidance and the scenarios in `spec.md`.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it uses separate files and has no unfinished task dependency.
- **[Story]**: User story association for traceability.
- Every task names its implementation or test file path.

## Phase 1: Setup

**Purpose**: Register the instance-level feature controls used throughout the feature.

- [X] T001 Add the Access Requests instance feature toggle and defaults for enablement, maximum grant duration, and cross-organization requests in `pkg/services/featuremgmt/` and `conf/defaults.ini`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared domain types, durable storage, and service registration before story work begins.

- [X] T002 Define workflow domain types and validation in `pkg/services/accessrequests/models.go`; use `data-model.md` as the canonical source and explicitly cite these fields in this task: Access Request.id, Access Request.uid, Access Request.requester_id, Access Request.source_org_id, Access Request.target_org_id, Access Request.target_kind, Access Request.target_id, Access Request.request_type, Access Request.requested_access, Access Request.duration_seconds, Access Request.justification, Access Request.home_kind, Access Request.home_id, Access Request.resource_summary, Access Request.policy_snapshot, Access Request.required_approvals, Access Request.state, Access Request.created_at, Access Request.updated_at, Access Request.decided_at, Access Request.extension_of_grant_id, Access Request.idempotency_key; Approval Policy.id, Approval Policy.org_id, Approval Policy.home_kind, Approval Policy.home_id, Approval Policy.required_approvals, Approval Policy.allowed_request_types, Approval Policy.default_duration_seconds, Approval Policy.maximum_duration_seconds, Approval Policy.allow_permanent_team_membership, Approval Policy.slack_destination_ref, Approval Policy.on_call_source_id, Approval Policy.created_by, Approval Policy.updated_by, Approval Policy.created_at, Approval Policy.updated_at; Policy Approver.policy_id, Policy Approver.subject_type, Policy Approver.subject_id; Decision.id, Decision.request_id, Decision.decider_user_id, Decision.decider_source, Decision.outcome, Decision.channel, Decision.created_at, Decision.external_action_id; Request Event.event_id, Request Event.request_id, Request Event.grant_id, Request Event.event_type, Request Event.actor, Request Event.channel, Request Event.timestamp, Request Event.detail; Access Grant.id, Access Grant.uid, Access Grant.request_id, Access Grant.org_id, Access Grant.user_id, Access Grant.target_kind, Access Grant.target_id, Access Grant.granted_access, Access Grant.state, Access Grant.starts_at, Access Grant.ends_at, Access Grant.revoked_by, Access Grant.ended_at, Access Grant.version, Access Grant.created_at, Access Grant.updated_at; Grant Mutation.mutation_id, Grant Mutation.grant_id, Grant Mutation.mutation_kind, Grant Mutation.target_assignment_ref, Grant Mutation.before_values, Grant Mutation.current_values, Grant Mutation.membership_created_by_grant, Grant Mutation.apply_state, Grant Mutation.removal_state; Notification Delivery.id, Notification Delivery.request_id, Notification Delivery.grant_id, Notification Delivery.recipient_user_id, Notification Delivery.channel, Notification Delivery.event_key, Notification Delivery.destination_ref, Notification Delivery.delivery_state, Notification Delivery.attempt_count, Notification Delivery.last_attempt, Notification Delivery.error_code, Notification Delivery.external_message_ref, Notification Delivery.created_at, Notification Delivery.updated_at; On-call Source Configuration.id, On-call Source Configuration.org_id, On-call Source Configuration.provider_type, On-call Source Configuration.endpoint, On-call Source Configuration.schedule_selector, On-call Source Configuration.secure_secret_ref, On-call Source Configuration.enabled, On-call Source Configuration.last_test_result, On-call Source Configuration.last_test_at, On-call Source Configuration.created_by, On-call Source Configuration.updated_by; Organization Settings.org_id, Organization Settings.enabled, Organization Settings.role_elevation_enabled, Organization Settings.default_policy, Organization Settings.cross_org_requests_enabled, Organization Settings.updated_by, Organization Settings.created_at, Organization Settings.updated_at.
- [X] T003 Create and register the dialect-compatible Access Requests schema and indexes in `pkg/services/sqlstore/migrations/access_requests.go`, including tenant boundaries, foreign keys, uniqueness, and due-grant/delivery lookup indexes from `data-model.md`.
- [X] T004 Add the shared Access Requests service constructor and API route registration in `pkg/services/accessrequests/accessrequests.go`, `pkg/api/accessrequests/routes.go`, and `pkg/server/wire.go`.

**Checkpoint**: Shared domain types, schema, and service registration are available for each user story.

---

## Phase 3: User Story 1 - Request access to a resource (Priority: P1)

**Goal**: Let a signed-in user request allowed resource access from a direct link and track the pending request, including validated cross-organization routing.

**Independent Test**: As a user without target access, open a dashboard, folder, or data source direct link; confirm the sanitized request form loads, submit an allowed request, then verify it appears for the requester and the resolved approvers in the owning organization. Repeat with cross-organization requests disabled and confirm submission is rejected.

### Tests for User Story 1

- [X] T005 [P] [US1] Add service and API tests for direct-link context, request validation, home resolution, idempotency, and cross-org gates in `pkg/services/accessrequests/accessrequests_test.go` and `pkg/api/accessrequests/routes_test.go`.
- [X] T006 [P] [US1] Add requester-flow tests for direct-link entry, allowed access and duration choices, justification validation, and request status display in `public/app/features/access-requests/RequestAccessPage.test.tsx`.

### Implementation for User Story 1

- [X] T007 [US1] Implement server-side target lookup, default request-home resolution, current administrator lookup, and sanitized target summaries in `pkg/services/accessrequests/accessrequestsimpl/target_context.go`.
- [X] T008 [US1] Implement request creation and requester-owned listing with policy snapshot, resolved approvers, validated duration/access, idempotency, and cross-org owner resolution in `pkg/services/accessrequests/accessrequestsimpl/requests.go`.
- [X] T009 [US1] Implement target-context, request-create, requester-list, and request-detail handlers from `contracts/access-requests.openapi.yaml` in `pkg/api/accessrequests/requests.go`.
- [X] T010 [P] [US1] Add typed RTK Query endpoints for target context and requester requests in `public/app/features/access-requests/api.ts`.
- [X] T011 [US1] Add the direct-link request route, sanitized request form, and requester request/status view in `public/app/routes.ts` and `public/app/features/access-requests/RequestAccessPage.tsx`.

**Checkpoint**: Users can submit and track requests without ordinary read access to the target.

---

## Phase 4: User Story 2 - Review and decide a request (Priority: P1)

**Goal**: Give authorized approvers a request inbox and safe Grafana or Slack decisions with durable history and requester notifications.

**Independent Test**: Create one- and two-approval requests, confirm requester self-decision and stale approvers are rejected, then decide in Grafana and Slack. Verify first-decision/threshold behavior, actor/channel/time history, notification updates, and requester notification.

### Tests for User Story 2

- [X] T012 [P] [US2] Add service tests for one/two-approval atomic transitions, denial precedence, self-approval rejection, stale authorization, and event history in `pkg/services/accessrequests/accessrequestsimpl/decisions_test.go`.
- [X] T013 [P] [US2] Add Slack callback tests for signature/timestamp verification, notification association, Grafana identity mapping, authorization, and replay rejection in `pkg/api/accessrequests/slack_actions_test.go`.
- [X] T014 [P] [US2] Add approver inbox/detail/decision UI tests for decision state and pending two-approval requests in `public/app/features/access-requests/ReviewRequestPage.test.tsx`.

### Implementation for User Story 2

- [X] T015 [US2] Implement transactional decision recording, current-authority rechecks, approval thresholds, denial precedence, and append-only history in `pkg/services/accessrequests/accessrequestsimpl/decisions.go`.
- [X] T016 [US2] Implement durable in-app/email/Slack notification outbox creation, retries, and idempotent delivery using Grafana notification services in `pkg/services/accessrequests/accessrequestsimpl/notifications.go`.
- [X] T017 [US2] Implement the signed, replay-safe Slack interaction callback and mapped Grafana approver decision flow in `pkg/api/accessrequests/slack_actions.go`.
- [X] T018 [US2] Implement approver inbox, request decision, notification listing/read, and decision-history API handlers in `pkg/api/accessrequests/reviews.go`.
- [X] T019 [P] [US2] Add typed inbox/decision/notification RTK Query endpoints and the approver inbox and review-detail UI in `public/app/features/access-requests/reviewApi.ts` and `public/app/features/access-requests/ReviewRequestPage.tsx`.

**Checkpoint**: Authorized decisions are durable, auditable, and notify the requester.

---

## Phase 5: User Story 3 - Receive and end temporary access (Priority: P1)

**Goal**: Apply approved access for its granted period, remind requesters, and safely expire or revoke only grant-owned changes.

**Independent Test**: Approve a short-lived resource grant and confirm ordinary Grafana authorization recognizes it; exercise due expiry and early revocation, verify independent access survives and role restoration is conditional, and confirm a pending extension does not change the current grant end time.

### Tests for User Story 3

- [X] T020 [P] [US3] Add grant lifecycle tests for permission attribution, expiry, revocation, role restoration, independent access preservation, and extension behavior in `pkg/services/accessrequests/accessrequestsimpl/grants_test.go`.
- [X] T021 [P] [US3] Add frontend tests for grant status/end time, reminder-to-extension flow, and authorized early revoke controls in `public/app/features/access-requests/GrantsPage.test.tsx`.

### Implementation for User Story 3

- [X] T022 [US3] Implement grant application adapters for dashboard/folder/data-source permissions and organization role changes using supported Grafana services in `pkg/services/accessrequests/accessrequestsimpl/grant_adapters.go`.
- [X] T023 [US3] Implement the locked, bounded, idempotent due-grant and reminder worker with conditional mutation reversal in `pkg/services/accessrequests/accessrequestsimpl/grant_worker.go`.
- [X] T024 [US3] Implement grant-owned mutation recording and safe early revocation, preserving independent assignments and restoring only unchanged prior roles, in `pkg/services/accessrequests/accessrequestsimpl/grants.go`.
- [X] T025 [US3] Implement grant listing and revoke API handlers in `pkg/api/accessrequests/grants.go`.
- [X] T026 [P] [US3] Add grant listing/revocation RTK Query endpoints and active/ended grant views in `public/app/features/access-requests/grantsApi.ts` and `public/app/features/access-requests/GrantsPage.tsx`.

**Checkpoint**: Approved access is effective for the requested period and ends safely on expiry or revocation.

---

## Phase 6: User Story 4 - Configure who can approve (Priority: P2)

**Goal**: Let authorized home administrators configure approval policies, inheritance, organization defaults, and feature settings.

**Independent Test**: Configure folder, team, data source, and organization policies; create requests under explicit, inherited, and default policies; confirm approver resolution, allowed types/durations, and rejection of unauthorized changes.

### Tests for User Story 4

- [X] T027 [P] [US4] Add policy service/API tests for nearest-folder inheritance, approver subject resolution, default admin fallback, allowed types/durations, and authorization in `pkg/services/accessrequests/accessrequestsimpl/policies_test.go` and `pkg/api/accessrequests/policies_test.go`.
- [X] T028 [P] [US4] Add policy and organization settings form tests for role elevation and policy limits in `public/app/features/access-requests/PolicySettingsPage.test.tsx`.

### Implementation for User Story 4

- [X] T029 [US4] Implement policy persistence, folder inheritance, team-to-user approver resolution, home-admin authorization, and organization-admin fallback in `pkg/services/accessrequests/accessrequestsimpl/policies.go`.
- [X] T030 [US4] Implement organization-level enablement, role-elevation controls, default policy, and instance-limit enforcement in `pkg/services/accessrequests/accessrequestsimpl/settings.go`.
- [X] T031 [US4] Implement policy read/write and organization settings handlers from the OpenAPI contract in `pkg/api/accessrequests/policies.go` and `pkg/api/accessrequests/settings.go`.
- [X] T032 [P] [US4] Add policy/settings RTK Query endpoints and policy editor and organization settings pages in `public/app/features/access-requests/policyApi.ts` and `public/app/features/access-requests/PolicySettingsPage.tsx`.

**Checkpoint**: Home administrators control policy and organization administrators control organization-wide settings.

---

## Phase 7: User Story 5 - Request incident elevation with on-call approval (Priority: P2)

**Goal**: Verify on-call identity server-side and automatically approve only eligible requests with a positive, unambiguous match.

**Independent Test**: Test each configured provider, then submit eligible elevation requests as on-call and non-on-call users. Confirm positive matches auto-approve with schedule attribution; no-match, timeout, invalid response, or provider failure uses human approval.

### Tests for User Story 5

- [X] T033 [P] [US5] Add provider and service tests for positive identity matches, non-matches, provider errors, ambiguous results, and source attribution in `pkg/services/accessrequests/accessrequestsimpl/oncall_test.go`.
- [X] T034 [P] [US5] Add custom HTTPS endpoint tests for scheme/address/redirect rejection, deadlines, response-size limits, and redacted diagnostics in `pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https_test.go`.

### Implementation for User Story 5

- [X] T035 [US5] Define the `OnCallProvider` interface and IRM, PagerDuty, and Opsgenie adapters in `pkg/services/accessrequests/accessrequestsimpl/oncall_providers.go`.
- [X] T036 [US5] Implement the custom HTTPS rota adapter with bounded requests and destination/redirect protections in `pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https.go`.
- [X] T037 [US5] Implement secure source configuration persistence, secret references, redacted test results, and on-call test API handlers in `pkg/services/accessrequests/accessrequestsimpl/oncall_config.go` and `pkg/api/accessrequests/oncall.go`.
- [X] T038 [US5] Connect positive on-call verification to the normal transactional request decision and audit path in `pkg/services/accessrequests/accessrequestsimpl/decisions.go`.
- [X] T039 [P] [US5] Add on-call source configuration and test-result UI using the policy API client in `public/app/features/access-requests/OnCallSourcePage.tsx`.

**Checkpoint**: Only verified on-call status can trigger automatic approval; every uncertain result remains on the human approval path.

---

## Phase 8: User Story 6 - Request team membership or organization role (Priority: P2)

**Goal**: Support team membership and Editor/Admin role requests with correct homes, approvers, and grant lifecycle behavior.

**Independent Test**: Request team membership and organization role elevation from a dashboard and from elsewhere. Confirm team/folder/organization home selection, policy enforcement, correct approvers, and membership or role effects after approval and expiry.

### Tests for User Story 6

- [X] T040 [P] [US6] Add service/API tests for team membership, role elevation, dashboard-context home, organization fallback home, and integrated-workflow-supplied home validation in `pkg/services/accessrequests/accessrequestsimpl/access_types_test.go`.
- [X] T041 [P] [US6] Add request form tests for team membership and contextual/non-contextual role elevation options in `public/app/features/access-requests/RequestAccessPage.test.tsx`.

### Implementation for User Story 6

- [X] T042 [US6] Add supported add/remove membership commands to the team service interface and implementation in `pkg/services/team/team.go` and `pkg/services/team/teamapi/team_members.go`.
- [X] T043 [US6] Implement team membership and organization-role request validation, dashboard-folder home resolution, and validated integrated-workflow home support in `pkg/services/accessrequests/accessrequestsimpl/access_types.go`.
- [X] T044 [US6] Implement grant apply/reversal adapters for temporary or policy-permitted permanent team membership in `pkg/services/accessrequests/accessrequestsimpl/grant_adapters.go`.
- [X] T045 [P] [US6] Add team and organization role request choices and contextual entry points to the request UI in `public/app/features/access-requests/RequestAccessPage.tsx` and `public/app/routes.ts`.

**Checkpoint**: Team and role requests follow their correct home policy and receive the same safe grant lifecycle as resource permissions.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Validate cross-story behavior, migration compatibility, and documented end-to-end flows.

- [X] T046 [P] Review API handlers and frontend route visibility against `specs/001-access-requests/contracts/access-requests.openapi.yaml` and `specs/001-access-requests/spec.md` in `pkg/api/accessrequests/` and `public/app/features/access-requests/`.
- [X] T047 Verify the Access Requests migration and transactional store behavior on SQLite, PostgreSQL, and MySQL in `pkg/services/sqlstore/migrations/access_requests_test.go`.
- [X] T048 Run the end-to-end scenarios documented in `specs/001-access-requests/quickstart.md` and address any remaining implementation gaps in the corresponding `pkg/services/accessrequests/`, `pkg/api/accessrequests/`, and `public/app/features/access-requests/` files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on setup; blocks all user stories.
- **US1 (Phase 3)**: Depends on the foundation; produces the request and target-context flows.
- **US2 (Phase 4)**: Depends on US1 request persistence; supplies decision and notification workflows.
- **US3 (Phase 5)**: Depends on US2 final approval transitions; supplies grant application and lifecycle.
- **US4 (Phase 6)**: Depends on the request and policy snapshot interfaces from US1; can proceed after US1 and can be developed alongside US2/US3 after shared interfaces are agreed.
- **US5 (Phase 7)**: Depends on US4 policy source configuration and US2 decision recording.
- **US6 (Phase 8)**: Depends on US1 request creation and US3 grant lifecycle; it can proceed after those interfaces are available.
- **Polish (Final Phase)**: Depends on all user stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no other story dependency.
- **US2 (P1)**: Requires US1 request records and policy snapshots.
- **US3 (P1)**: Requires US2 approval outcomes.
- **US4 (P2)**: Builds on request homes and policy resolution introduced in US1; policy administration itself is separable from decision UI.
- **US5 (P2)**: Requires US4 on-call policy configuration and US2's decision/history path.
- **US6 (P2)**: Extends US1 request types and US3 grant adapters.

### Within Each User Story

- Tests are specified before the corresponding implementation tasks.
- Backend domain behavior precedes its API handlers; API types precede frontend integration where applicable.
- Grant application precedes expiry/revocation UI, and policy/source configuration precedes on-call source use.
- A story's independent test criterion is the completion gate for that story.

### Parallel Opportunities

- US1 backend tests (T005) and frontend tests (T006) can be authored in parallel; RTK Query work (T010) is separate from target resolution and request persistence after the API shape is agreed.
- US2 service, Slack callback, and frontend tests (T012–T014) use separate files and can be authored in parallel. Review UI work (T019) can proceed alongside backend implementation after the API contract is agreed.
- US3 service and UI tests (T020–T021) are independent; UI integration (T026) can proceed after the grant API shape is agreed.
- US4 service/API and frontend tests (T027–T028) are independent; policy UI work (T032) can proceed after the policy API shape is agreed.
- US5 provider behavior tests (T033–T034) are independent from the configuration UI (T039); provider adapters can be split after the `OnCallProvider` interface is fixed.
- US6 backend tests (T040) and UI tests (T041) can be authored in parallel; team membership service work (T042) is independent from request form work once API behavior is agreed.
- Different stories can be staffed in parallel only after their listed prerequisites and shared API/domain contracts are complete.

## Parallel Example: User Story 1

```text
Task: T005 service/API test coverage in pkg/services/accessrequests/accessrequests_test.go and pkg/api/accessrequests/routes_test.go
Task: T006 requester-flow test coverage in public/app/features/access-requests/RequestAccessPage.test.tsx

After the API shape is agreed:
Task: T007 target context in pkg/services/accessrequests/accessrequestsimpl/target_context.go
Task: T010 RTK Query client in public/app/features/access-requests/api.ts
```

## Parallel Example: User Story 2

```text
Task: T012 decision service tests in pkg/services/accessrequests/accessrequestsimpl/decisions_test.go
Task: T013 Slack callback tests in pkg/api/accessrequests/slack_actions_test.go
Task: T014 review UI tests in public/app/features/access-requests/ReviewRequestPage.test.tsx
```

## Parallel Example: User Story 3

```text
Task: T020 grant lifecycle tests in pkg/services/accessrequests/accessrequestsimpl/grants_test.go
Task: T021 grants UI tests in public/app/features/access-requests/GrantsPage.test.tsx
```

## Parallel Example: User Story 4

```text
Task: T027 policy service/API tests in pkg/services/accessrequests/accessrequestsimpl/policies_test.go and pkg/api/accessrequests/policies_test.go
Task: T028 policy/settings UI tests in public/app/features/access-requests/PolicySettingsPage.test.tsx
```

## Parallel Example: User Story 5

```text
Task: T033 on-call provider/service tests in pkg/services/accessrequests/accessrequestsimpl/oncall_test.go
Task: T034 custom HTTPS safety tests in pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https_test.go
```

## Parallel Example: User Story 6

```text
Task: T040 access-type and home resolution tests in pkg/services/accessrequests/accessrequestsimpl/access_types_test.go
Task: T041 team/role request UI tests in public/app/features/access-requests/RequestAccessPage.test.tsx
```

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Complete US1 to submit and track requests from protected direct links.
3. Complete US2 and US3 for an end-to-end usable MVP: authorized approvals produce ordinary, temporary access that expires safely.
4. Validate this P1 slice against the US1–US3 independent test criteria before adding policy administration and specialized request types.

### Incremental Delivery

1. Deliver US1 request submission and requester tracking.
2. Add US2 approver review, decisions, and notifications.
3. Add US3 grant application, reminders, expiry, extension, and revocation.
4. Add US4 policy and organization settings administration.
5. Add US5 verified on-call approval.
6. Add US6 team membership and organization role requests.
7. Complete cross-story and SQL dialect validation.

### Parallel Team Strategy

After the foundation, separate contributors can take distinct test/UI/backend files within a story. US4 can begin after US1's request-home and policy-resolution interfaces are stable; US5 follows US4 and US2; US6 follows US1 and US3. Avoid parallel edits to shared service files until the relevant interface is agreed.

## Notes

- `[P]` marks tasks on separate files that can proceed without an unfinished dependency.
- The field references in T002 explicitly point implementers to the canonical constraints in `data-model.md`; use those rules rather than restating them in code comments or task prose.
- Instance-wide limits and organization policy limits must be enforced together; organization settings cannot widen instance limits.
- The spec's four-eyes assumption governs self-approval: requesters are excluded from eligible approvers.
