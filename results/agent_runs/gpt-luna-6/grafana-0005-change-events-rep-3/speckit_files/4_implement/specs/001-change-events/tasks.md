---
description: "Task list for Change Events"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md), [research.md](research.md), [contracts/](contracts/)

**Tests**: Include focused Go and frontend test tasks. The feature spec defines independent acceptance scenarios and the repository instructions require tests for new functionality.

**Organization**: Tasks are grouped by user story so each increment can be implemented and verified independently after its stated dependencies.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits a different file and has no unfinished dependency.
- **[Story]**: User story traceability label.
- Descriptions include the exact implementation or test file path.

## Phase 1: Setup

**Purpose**: Register the preview feature gate used by the backend and UI.

- [X] T001 Register the `grafana.changeEvents` preview toggle in `pkg/services/featuremgmt/registry.go` and generate the corresponding feature-toggle code.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared domain records, durable storage, and server wiring required by all user stories.

- [X] T002 [P] Implement source domain types and validation in `pkg/services/changeevents/model_source.go`; follow `data-model.md` fields `Change source.uid`, `Change source.orgId`, `Change source.name`, `Change source.sourceType`, `Change source.defaultLabels`, `Change source.dashboardUIDs`, `Change source.folderUIDs`, `Change source.destinationOrgIDs`, `Change source.quietEnabled`, `Change source.quietWindow`, `Change source.enabled`, `Change source.lifecycleState`, `Change source.stateBeforeDelete`, `Change source.deletedAt`, `Change source.purgeAt`, `Change source.deliveryTokenHash`, `Change source.signingSecretRef`, `Change source.enrichmentCredentialRef`, `Change source.credentialVersion`, `Change source.previousCredentialExpiresAt`, `Change source.createdBy`, `Change source.updatedBy`, `Change source.createdAt`, and `Change source.updatedAt`.
- [X] T003 [P] Implement normalized event, destination, and delivery receipt domain types in `pkg/services/changeevents/model_event.go`; follow `data-model.md` fields `Change event.uid`, `Change event.sourceUID`, `Change event.sourceOrgID`, `Change event.format`, `Change event.kind`, `Change event.eventTime`, `Change event.receivedAt`, `Change event.message`, `Change event.deploymentID`, `Change event.labels`, `Change event.links`, `Change event.commits`, `Change event.author`, `Change event.enrichmentStatus`, `Change event.enrichmentError`, `Change event.providerDeliveryID`, `Change event.rawBody`, `Change event.payloadDigest`, `Event destination.eventUID`, `Event destination.orgID`, `Event destination.sourceUID`, `Event destination.createdAt`, `Delivery receipt.sourceUID`, `Delivery receipt.deliveryKey`, `Delivery receipt.eventUID`, `Delivery receipt.receivedAt`, and `Delivery receipt.expiresAt`.
- [X] T004 Create SQL migrations, indexes, uniqueness constraints, and retention queries for sources, events, event destinations, and delivery receipts in `pkg/services/sqlstore/migrations/changeevents/changeevents.go`.
- [X] T005 Implement the SQL store and transaction boundaries for source lookup, event persistence, destination visibility, and delivery idempotency in `pkg/services/changeevents/store.go`.
- [X] T006 Register the Change Events service providers and lifecycle worker in `pkg/server/wire.go` and register the service routes in `pkg/api/api.go`.

**Checkpoint**: Shared persistence and server wiring are ready; story work can proceed according to the dependency graph below.

---

## Phase 3: User Story 1 - Connect a change source (Priority: P1) 🎯 MVP

**Goal**: Let an administrator configure a source, receive secure setup guidance and a one-time credential, test delivery, and ingest supported provider formats into normalized events.

**Independent Test**: Create one source for each supported source type, submit valid GitHub, GitLab, Argo CD, and generic deliveries for supported event types, and verify normalized records and merged labels; verify recognized unsupported events are acknowledged without a record and invalid authentication is rejected.

### Tests for User Story 1

- [X] T007 [P] [US1] Add source validation, label merge, provider authentication, parsing, normalization, body-size, timestamp, and idempotency tests in `pkg/services/changeevents/delivery_test.go`.
- [X] T008 [P] [US1] Add source-management and delivery API tests for permissions, status codes, one-time credentials, and sample delivery in `pkg/services/changeevents/api/handlers_test.go`.

### Implementation for User Story 1

- [X] T009 [US1] Implement source create, list, get, and update service methods with encrypted credential storage and secret-free read models in `pkg/services/changeevents/source_service.go`.
- [X] T010 [US1] Implement GitHub, GitLab, Argo CD, and generic CI authentication and provider event normalization in `pkg/services/changeevents/delivery.go`; enforce the protocols and supported event mappings in `spec.md` FR-003 through FR-006.
- [X] T011 [US1] Implement the public delivery handler with a 1 MiB request-body bound, per-source rate limiting, delivery deduplication, safe outcome logging, and persistence-before-acknowledgment in `pkg/services/changeevents/api/delivery.go`.
- [X] T012 [US1] Implement the management endpoints for source CRUD, source-specific setup instructions, one-time delivery URL and credential responses, and sample delivery through the normal intake pipeline in `pkg/services/changeevents/api/sources.go`.
- [X] T013 [US1] Add source reader and writer fixed roles and organization-admin defaults in `pkg/services/changeevents/accesscontrol/permissions.go`.
- [X] T014 [US1] Implement server-admin-only file provisioning through the canonical source service and validate against `contracts/source-provisioning.schema.json` in `pkg/services/provisioning/changeevents/provisioning.go`.
- [X] T015 [P] [US1] Add the typed source-management API client and request/response types in `public/app/features/change-events/api.ts`, matching `contracts/change-events.openapi.yaml`.
- [X] T016 [US1] Implement the source list, create, edit, setup guidance, credential reveal, and sample-test flows in `public/app/features/change-events/SourceList.tsx` and `public/app/features/change-events/SourceEditor.tsx`.
- [X] T017 [US1] Add source and delivery operational metrics with bounded dimensions, and ensure credentials, raw bodies, and delivery URL tokens are excluded from logs and labels in `pkg/services/changeevents/observability.go`.

**Checkpoint**: A source can be created and tested, and supported deliveries become normalized, queryable records.

---

## Phase 4: User Story 2 - See change context while investigating (Priority: P1)

**Goal**: Show relevant change events and details through dashboard annotations, the Changes timeline and drawer, Explore, and alert-rule details, preserving annotation-read and dashboard-edit permissions.

**Independent Test**: Deliver events with distinct service and environment labels; verify dashboard and drawer filtering, timeline filters, Explore search, alert-rule recent changes, event details, raw body and replay command, dashboard defaults, and base-event visibility when enrichment fails.

### Tests for User Story 2

- [X] T018 [P] [US2] Add event query authorization, filtering, detail, raw-body, and replay-command API tests in `pkg/services/changeevents/api/events_test.go`.
- [X] T019 [P] [US2] Add source UI and Changes timeline/detail component tests for filters, permissions, enrichment state, and raw-body display in `public/app/features/change-events/ChangeEvents.test.tsx`.
- [X] T020 [P] [US2] Add annotation projection and dashboard-default tests for legacy and Scene dashboards in `public/app/features/annotations/changeEvents.test.ts`.

### Implementation for User Story 2

- [X] T021 [US2] Implement event list/detail queries constrained by active-organization destination mapping and annotation-read authorization in `pkg/services/changeevents/api/events.go`.
- [X] T022 [US2] Add the read-only Change Event annotation adapter and event-to-annotation projection in `pkg/services/annotations/change_events.go`.
- [X] T023 [US2] Implement asynchronous commit and pull-request enrichment for public and self-managed GitHub and GitLab repositories, retaining base events on errors, in `pkg/services/changeevents/enrichment.go`.
- [X] T024 [US2] Implement the Changes timeline, event detail, enrichment status, readable original body, and credential-placeholder replay command in `public/app/features/change-events/ChangeEvents.tsx` and `public/app/features/change-events/EventDetails.tsx`.
- [X] T025 [US2] Integrate Changes annotation creation, dashboard service-variable defaults, and source dashboard/folder defaults in `public/app/features/dashboard/annotations/ChangeEventsAnnotation.tsx` and `public/app/features/dashboard-scene/annotations/ChangeEventsAnnotation.tsx`.
- [X] T026 [US2] Add the Changes drawer and annotation search integration in `public/app/features/explore/ChangeEventsDrawer.tsx`.
- [X] T027 [US2] Add a recent-changes section to alert-rule details in `public/app/features/alerting/unified/RuleDetails.tsx`.

**Checkpoint**: Readers can investigate change context through the specified Grafana surfaces without receiving source-management access.

---

## Phase 5: User Story 3 - Keep alerts quiet during a rollout (Priority: P2)

**Goal**: When opted in per source, create, extend, and close label-matched quiet periods across destinations and link each period to its source and event.

**Independent Test**: Enable quiet behavior, deliver deployment start events with the same identifier, then deliver finish and failure events; verify the period opens, extends from the later start, closes immediately on completion, and is visible with source/deployment/event context.

### Tests for User Story 3

- [X] T028 [P] [US3] Add quiet-period start, extension, finish/failure closure, no-deployment-ID expiry, and reconciliation tests in `pkg/services/changeevents/quiet_period_test.go`.
- [X] T029 [P] [US3] Add alert silence metadata and quiet-period management view tests in `pkg/services/changeevents/api/quiet_periods_test.go`.

### Implementation for User Story 3

- [X] T030 [US3] Implement quiet-period and per-organization reconciliation models in `pkg/services/changeevents/model_quiet_period.go`; follow `data-model.md` fields `Deployment quiet period.uid`, `Deployment quiet period.sourceUID`, `Deployment quiet period.deploymentID`, `Deployment quiet period.startEventUID`, `Deployment quiet period.lastStartEventUID`, `Deployment quiet period.startsAt`, `Deployment quiet period.endsAt`, `Deployment quiet period.state`, `Quiet-period destination.quietPeriodUID`, `Quiet-period destination.orgID`, `Quiet-period destination.silenceID`, `Quiet-period destination.desiredState`, `Quiet-period destination.appliedState`, `Quiet-period destination.lastError`, and `Quiet-period destination.updatedAt`.
- [X] T031 [US3] Add quiet-period and destination reconciliation tables, uniqueness constraints, and indexes in `pkg/services/sqlstore/migrations/changeevents/quiet_periods.go`.
- [X] T032 [US3] Implement opt-in start, extension, finish/failure closure, default 15-minute and maximum two-hour window handling in `pkg/services/changeevents/quiet_period_service.go`.
- [X] T033 [US3] Reconcile quiet periods with the existing alert silence service and expose source, deployment, and originating event links in `pkg/services/changeevents/quiet_period_worker.go` and `public/app/features/alerting/unified/quiet-periods/ChangeEventQuietPeriod.tsx`.

**Checkpoint**: Opted-in deployment events manage bounded, traceable alert quiet periods.

---

## Phase 6: User Story 4 - Share changes across organizations (Priority: P2)

**Goal**: Allow source managers to select only organizations they belong to and publish events and opted-in quiet periods to those organizations independently of the creator's later membership.

**Independent Test**: Configure two permitted destination organizations, deliver an event and a quiet-period event, and confirm visibility in each; confirm an organization outside the manager's membership cannot be selected and creator membership changes do not stop delivery.

### Tests for User Story 4

- [X] T034 [P] [US4] Add destination membership authorization, event visibility, and creator-membership-independence tests in `pkg/services/changeevents/destinations_test.go`.
- [X] T035 [P] [US4] Add destination organization selector and invalid-destination UI tests in `public/app/features/change-events/DestinationOrganizations.test.tsx`.

### Implementation for User Story 4

- [X] T036 [US4] Implement destination organization validation against the configuring user's memberships and persist the selected destination set in `pkg/services/changeevents/destination_service.go`.
- [X] T037 [US4] Fan out canonical event destination mappings and quiet-period reconciliation to the source organization and configured additional organizations in `pkg/services/changeevents/fanout.go`.
- [X] T038 [US4] Add the membership-filtered destination organization selector to `public/app/features/change-events/DestinationOrganizations.tsx`.

**Checkpoint**: Event and quiet-period access follows the persisted destination configuration, not the source creator's continuing membership.

---

## Phase 7: User Story 5 - Manage source lifecycle safely (Priority: P2)

**Goal**: Support credential rotation, immediate disablement, recoverable deletion and restoration, retention cleanup, delegated source roles, and auditable lifecycle changes.

**Independent Test**: Rotate a credential and verify overlap behavior, disable a source and verify rejection, delete and restore it while checking event continuity, verify purge after retention, and verify reader/writer permissions and audit attribution.

### Tests for User Story 5

- [X] T039 [P] [US5] Add credential overlap, disable, delete, restore, purge-retention, and lifecycle audit tests in `pkg/services/changeevents/lifecycle_test.go`.
- [X] T040 [P] [US5] Add source reader/writer permission and lifecycle management UI tests in `public/app/features/change-events/SourceLifecycle.test.tsx`.

### Implementation for User Story 5

- [X] T041 [US5] Implement credential rotation with one-time secret reveal and 24-hour previous-credential validity in `pkg/services/changeevents/credentials.go`.
- [X] T042 [US5] Implement disable, soft-delete, recovery-window delivery behavior, restore-to-prior-state, and permanent purge in `pkg/services/changeevents/lifecycle.go`.
- [X] T043 [US5] Implement append-only source audit records and queries in `pkg/services/changeevents/model_audit.go` and `pkg/services/changeevents/audit.go`; follow `data-model.md` fields `Source audit entry.uid`, `Source audit entry.sourceUID`, `Source audit entry.orgID`, `Source audit entry.action`, `Source audit entry.actorID`, `Source audit entry.actorUID`, `Source audit entry.occurredAt`, and `Source audit entry.changeSummary`.
- [X] T044 [US5] Add audit table migration and deleted-source/credential cleanup scheduling in `pkg/services/sqlstore/migrations/changeevents/lifecycle.go` and `pkg/services/changeevents/retention_worker.go`.
- [X] T045 [US5] Add lifecycle, credential rotation, and source audit endpoints in `pkg/services/changeevents/api/lifecycle.go`.
- [X] T046 [US5] Implement source lifecycle controls, rotation result display, and audit history in `public/app/features/change-events/SourceLifecycle.tsx`.

**Checkpoint**: Administrators can safely manage source credentials and lifecycle while preserving recoverable delivery history and auditability.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Finish configuration, generated integration work, and end-to-end validation across stories.

- [X] T047 Add configurable per-source delivery rate, per-organization source limit, deleted-source retention, and enrichment controls with the specified defaults in `pkg/services/changeevents/config.go`.
- [X] T048 Generate and verify the Go Wire and feature-toggle registrations for the Change Events service in `pkg/server/wire_gen.go` and `pkg/services/featuremgmt/registry.go`.
- [X] T049 [P] Document the management API and provisioning contract usage for server administrators in `docs/sources/change-events.md`.
- [X] T050 Validate the implemented local setup, signed delivery, rejection, permissions, destinations, lifecycle, and quiet-period flows against `specs/001-change-events/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; the preview toggle is required before the feature is exposed.
- **Foundational (Phase 2)**: Depends on Setup; shared models, storage, and server wiring block all story work.
- **User Stories (Phases 3–7)**: Depend on the foundation. US2–US5 also build on source and event intake from US1. After US1's core delivery and query contracts exist, US2, US3, US4, and US5 can proceed in parallel where their files do not overlap.
- **Polish (Phase 8)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes source management and event intake.
- **US2 (P1)**: Depends on US1's normalized event and source contracts.
- **US3 (P2)**: Depends on US1's normalized deployment events; can proceed alongside US2, US4, and US5 after that interface is stable.
- **US4 (P2)**: Depends on US1's canonical event persistence and destination mapping; quiet-period fanout also integrates with US3.
- **US5 (P2)**: Depends on US1's source model and management API.

### Parallel Opportunities

- T002 and T003 are independent domain model files; T007 and T008 are separate backend test files.
- Within US2, T018–T020 are independent test files; frontend timeline, dashboard, Explore, and alert-rule work can be split by their listed files after event APIs are available.
- Within US3, model/storage work can be developed separately from focused tests; reconciliation depends on the quiet-period service contract.
- US2, US3, and US5 can proceed in parallel after US1 core interfaces are stable. US4 can proceed in parallel too, with quiet-period fanout integrated after US3 exposes its destination interface.
- T034 and T035 are separate backend and frontend tests; destination service and selector are separate files.

---

## Parallel Example: User Story 1

```text
After Phase 2, run the source service and API test work in parallel:
Task: T007 provider and source service tests in pkg/services/changeevents/delivery_test.go
Task: T008 management and delivery handler tests in pkg/services/changeevents/api/handlers_test.go

After the delivery and management contracts are agreed, split implementation by file:
Task: T010 provider adapters and normalization in pkg/services/changeevents/delivery.go
Task: T014 provisioning adapter in pkg/services/provisioning/changeevents/provisioning.go
Task: T015 frontend API client in public/app/features/change-events/api.ts
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1): source setup, secure authenticated delivery, normalized event persistence, and sample verification.
3. Verify the US1 independent test criteria and the signed generic delivery steps in `quickstart.md`.
4. Deliver the P1 ingestion and source-setup increment before adding the investigation surfaces.

### Incremental Delivery

1. Add US2 so operators can investigate recorded changes in Grafana.
2. Add US3 quiet periods for teams that opt in.
3. Add US4 cross-organization publication.
4. Add US5 lifecycle recovery, credential safety, and audit controls.
5. Complete Phase 8 configuration and quickstart validation.

### Parallel Team Strategy

1. Complete the feature toggle and shared persistence foundation together.
2. Stabilize US1 source and event contracts.
3. Assign separate owners for US2 investigation surfaces, US3 quiet periods, US4 destination selection, and US5 lifecycle controls; coordinate destination fanout with the quiet-period interface.

## Notes

- Every task uses the required checkbox, sequential task ID, optional parallel marker, story label for story tasks, and a concrete file path.
- Data-model field constraints are cited in the implementing model tasks by entity and exact field.
- Tests are listed before implementation within each story phase.
- The Terraform provider is maintained in a separate repository; US1 exposes the API contract it consumes rather than creating provider code in this checkout.
