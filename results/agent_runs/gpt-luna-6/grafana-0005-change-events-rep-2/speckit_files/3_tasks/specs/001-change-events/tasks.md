---

description: "Task list for Change Events implementation"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/change-events-api.md, quickstart.md

**Tests**: Included because the implementation plan calls for backend, frontend, provider, worker, handler, and workflow coverage.

**Organization**: Tasks are grouped by user story to support incremental implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks marked [P] in the same phase because files do not overlap and prerequisites are complete.
- **[Story]**: User story traceability label; setup and foundation tasks have no story label.
- Each task names its implementation or test file path.

## Phase 1: Setup

**Purpose**: Establish the dedicated app module and app-platform kind package.

- [ ] T001 Create the Change Events Go module and app build targets in `apps/changeevents/go.mod` and `apps/changeevents/Makefile`
- [ ] T002 [P] Create the app-platform CUE module and manifest in `apps/changeevents/kinds/cue.mod/module.cue` and `apps/changeevents/kinds/manifest.cue`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define generated resource types and the shared app/service wiring required by all stories.

- [ ] T003 Define `ChangeSource`, `ChangeEvent`, `ChangeEventProjection`, and `DeploymentWindow` schemas and selectable fields in `apps/changeevents/kinds/changesource.cue`, `apps/changeevents/kinds/changeevent.cue`, `apps/changeevents/kinds/changeeventprojection.cue`, and `apps/changeevents/kinds/deploymentwindow.cue`; use `specs/001-change-events/data-model.md` as canonical for `ChangeSource.name`, `ChangeSource.state`, `ChangeSource.defaultLabels`, `ChangeSource.credentialRefs`, `ChangeSource.previousValidUntil`, `ChangeSource.quieting`, `ChangeSource.destinationOrgIDs`, `ChangeEvent.kind`, `ChangeEvent.occurredAt`, `ChangeEvent.receivedBody`, `ChangeEvent.processingState`, `ChangeEvent.destinationOrgIDs`, `ChangeEventProjection.labels`, and `DeploymentWindow.state`
- [ ] T004 Generate and register versioned resource types, codecs, schemas, and clients under `apps/changeevents/pkg/apis/changeevents/v1alpha1/` from the CUE kinds
- [ ] T005 [P] Add app registration, resource clients, route registration, and service dependency wiring in `apps/changeevents/pkg/app/app.go` and `apps/changeevents/pkg/app/routes.go`
- [ ] T006 [P] Define the shared source, event, projection, and window service interfaces in `apps/changeevents/pkg/changeevents/service/service.go`

**Checkpoint**: Resource kinds, generated API types, and app wiring are available before story implementation begins.

---

## Phase 3: User Story 1 - Connect delivery sources (Priority: P1) 🎯 MVP

**Goal**: Allow an authorized administrator to create and configure a source, connect supported senders, and durably accept normalized events.

**Independent Test**: Create one source, send valid supported GitHub and Generic deliveries to its unique address, and confirm each normalized event is persisted and visible; verify unsupported events are acknowledged and invalid authentication is rejected.

### Tests for User Story 1

- [ ] T007 [P] [US1] Add provider classification, authentication, and normalization tests in `apps/changeevents/pkg/changeevents/providers/providers_test.go`
- [ ] T008 [P] [US1] Add source creation, default-label merge, deduplication, and durable acceptance tests in `apps/changeevents/pkg/changeevents/service/ingest_test.go`
- [ ] T009 [P] [US1] Add ingest HTTP response, payload limit, and sample-path tests in `apps/changeevents/pkg/app/ingest_test.go`

### Implementation for User Story 1

- [ ] T010 [US1] Implement provider recognition order, sender-specific credential verification, Generic timestamp validation, and active/recoverably-deleted versus disabled source acceptance in `apps/changeevents/pkg/changeevents/providers/classify.go` and `apps/changeevents/pkg/changeevents/providers/auth.go`; follow `ChangeSource.supportedFormats`, `ChangeSource.state`, `ChangeSource.ingestPath`, `ChangeSource.credentialRefs`, `ChangeEvent.sourceUID`, and `ChangeEvent.receivedAt` in `specs/001-change-events/data-model.md`
- [ ] T011 [P] [US1] Implement GitHub, GitLab, Argo CD, and Generic event adapters in `apps/changeevents/pkg/changeevents/providers/github.go`, `gitlab.go`, `argocd.go`, and `generic.go`
- [ ] T012 [US1] Normalize supported provider payloads, validate supported kinds, merge source defaults with delivery labels (including events without service/environment labels), enforce bounded body and collection sizes, and retain only the exact body plus allowlisted metadata in `apps/changeevents/pkg/changeevents/providers/normalize.go`; follow `ChangeEvent.kind`, `ChangeEvent.labels`, `ChangeEvent.receivedBody`, `ChangeEvent.links`, and `ChangeEvent.commits` in `specs/001-change-events/data-model.md`
- [ ] T013 [US1] Implement source creation, generated one-time signing credential, setup instructions, and sample submission through the shared ingest pipeline in `apps/changeevents/pkg/changeevents/service/sources.go` and `apps/changeevents/pkg/app/sources.go`; follow `ChangeSource.name`, `ChangeSource.defaultLabels`, `ChangeSource.linkedDashboards`, `ChangeSource.linkedFolders`, `ChangeSource.ingestPath`, and `ChangeSource.credentialRefs` in `specs/001-change-events/data-model.md`
- [ ] T014 [US1] Implement the unauthenticated ingest endpoint with source lookup, rate limiting, retry deduplication, durable event persistence, and contract response codes in `apps/changeevents/pkg/app/ingest.go` and `apps/changeevents/pkg/changeevents/service/ingest.go`; follow `ChangeEvent.sourceUID`, `ChangeEvent.processingState`, and `ChangeEvent.receivedBody` in `specs/001-change-events/data-model.md`
- [ ] T015 [US1] Build the source creation and sender setup flow with format selection, defaults, destinations, copyable ingest address, and one-time secret display in `public/app/features/change-events/SourceCreatePage.tsx` and `public/app/features/change-events/api.ts`

**Checkpoint**: One source can accept multiple supported sender formats through the same ingest path and persist events without a Grafana user credential in CI.

---

## Phase 4: User Story 2 - Find changes in context (Priority: P1)

**Goal**: Let annotation readers find changes in dashboard annotations, the Changes timeline, Explore, and alert rules, and inspect rich event details.

**Independent Test**: Deliver an event with service, environment, commit, and link data; verify an annotation reader can filter and open it in each specified surface, including exact delivery inspection and safe replay guidance.

### Tests for User Story 2

- [ ] T016 [P] [US2] Add projection idempotency, annotation authorization, filtering, and delivery-detail tests in `apps/changeevents/pkg/changeevents/controller/projection_test.go` and `apps/changeevents/pkg/app/search_test.go`
- [ ] T017 [P] [US2] Add event timeline and detail rendering tests in `public/app/features/change-events/ChangesPage.test.tsx` and `public/app/features/change-events/EventDetails.test.tsx`
- [ ] T018 [P] [US2] Add dashboard annotation layer and Explore search integration tests in `public/app/features/dashboard-scene/scene/ChangeAnnotations.test.tsx` and `public/app/features/explore/changeAnnotations.test.ts`
- [ ] T019 [P] [US2] Add alert-rule recent changes rendering tests in `public/app/features/alerting/unified/components/rule-viewer/RecentChanges.test.tsx`

### Implementation for User Story 2

- [ ] T020 [US2] Project canonical events to destination-local event resources and organization-wide `change` annotation markers idempotently, preserving label ordering and leaving dashboard UID unset, in `apps/changeevents/pkg/changeevents/controller/projection.go`; follow `ChangeEvent.destinationOrgIDs`, `ChangeEventProjection.labels`, `ChangeEventProjection.destinationNamespace`, `ChangeEventProjection.canonicalEventUID`, `Annotation Projection.eventTime`, `Annotation Projection.tags`, and `Annotation Projection.changeEventUID` in `specs/001-change-events/data-model.md`
- [ ] T021 [US2] Implement annotation-compatible search and event list/detail/delivery routes with existing annotation-read authorization in `apps/changeevents/pkg/app/search.go` and `apps/changeevents/pkg/app/events.go`; follow `ChangeEventProjection.labels`, `ChangeEventProjection.receivedBody`, `ChangeEventProjection.destinationNamespace`, and `Annotation Projection.changeEventUID` in `specs/001-change-events/data-model.md`
- [ ] T022 [US2] Implement enrichment for at most 20 commits per event using GitHub and GitLab APIs, supporting public repositories and source-associated self-managed hosts while keeping failures non-blocking, in `apps/changeevents/pkg/changeevents/controller/enrichment.go` and `apps/changeevents/pkg/changeevents/providers/enrichment.go`; follow `ChangeEvent.enrichment` and `EnrichmentDetails.provider`, `EnrichmentDetails.host`, `EnrichmentDetails.sha`, `EnrichmentDetails.title`, `EnrichmentDetails.author`, `EnrichmentDetails.additions`, `EnrichmentDetails.deletions`, `EnrichmentDetails.pullMergeRequestNumber`, `EnrichmentDetails.pullMergeRequestTitle`, `EnrichmentDetails.lookupState`, and `EnrichmentDetails.safeErrorDetail` in `specs/001-change-events/data-model.md`
- [ ] T023 [US2] Add the Changes timeline, service/environment/kind/time/text filters, event detail view, readable delivery body, and environment-variable-based replay command in `public/app/features/change-events/ChangesPage.tsx`, `EventDetails.tsx`, and `DeliveryDetails.tsx`
- [ ] T024 [US2] Integrate change markers with annotation query mapping and default service-variable dashboard annotation behavior in `public/app/features/annotations/api.ts` and `public/app/features/dashboard-scene/scene/DashboardAnnotationsDataLayer.ts`
- [ ] T025 [US2] Add `change` tag search support to Explore annotation results in `public/app/features/explore/changeAnnotations.ts` and integrate it with `public/app/features/explore/state/main.ts`
- [ ] T026 [US2] Show recent service-matched changes in alert rule details in `public/app/features/alerting/unified/components/rule-viewer/RecentChanges.tsx` and `RuleViewer.tsx`

**Checkpoint**: An annotation reader can discover and inspect changes in every specified investigation surface without source-management grants.

---

## Phase 5: User Story 4 - Manage source lifecycle and destinations (Priority: P2)

**Goal**: Support source updates, permission separation, credential rotation, destination fan-out, disable, recoverable deletion, and restoration.

**Independent Test**: Update a source, rotate its credential, fan out an event to a permitted second organization, and verify disable, delete, recovery-period ingest, restore, and reader/writer permission behavior.

### Tests for User Story 4

- [ ] T027 [P] [US4] Add lifecycle, rotation overlap, destination authorization, and retention tests in `apps/changeevents/pkg/changeevents/service/lifecycle_test.go`
- [ ] T028 [P] [US4] Add source reader/writer permission and destination projection authorization tests in `apps/changeevents/pkg/app/permissions_test.go`
- [ ] T029 [P] [US4] Add source edit, rotate, delete, restore, and recently deleted UI tests in `public/app/features/change-events/SourceSettingsPage.test.tsx`

### Implementation for User Story 4

- [ ] T030 [US4] Implement source update, credential rotation, disable, logical delete, restore, and retention purge operations in `apps/changeevents/pkg/changeevents/service/lifecycle.go`; purge expired source configuration and credentials without cascading event history or annotation records; follow `ChangeSource.state`, `ChangeSource.deletedAt`, `ChangeSource.purgeAt`, `ChangeSource.credentialRefs`, `ChangeSource.previousValidUntil`, `ChangeSource.provisionedOwnership`, and `ChangeEventProjection.canonicalEventUID` in `specs/001-change-events/data-model.md`
- [ ] T031 [US4] Implement source-writer/source-reader authorization separately from annotation-reader access in `apps/changeevents/pkg/app/permissions.go` and `apps/changeevents/pkg/app/sources.go`
- [ ] T032 [US4] Implement destination organization selection validation against organizations the manager may select, enforce the destination count limit, and fan out events with preserved labels and destination-local projection state in `apps/changeevents/pkg/changeevents/service/fanout.go`; follow `ChangeSource.destinationOrgIDs` and `ChangeEvent.destinationOrgIDs` in `specs/001-change-events/data-model.md`
- [ ] T033 [US4] Add source settings, rotation, lifecycle actions, and recently deleted views to `public/app/features/change-events/SourceSettingsPage.tsx` and `public/app/features/change-events/SourcesPage.tsx`; keep `ChangeSource.provisionedOwnership` sources read-only in the UI according to `specs/001-change-events/data-model.md`

**Checkpoint**: Source management remains organization-owned, event reading follows annotation permissions, and source lifecycle and destinations preserve event history and delivery semantics.

---

## Phase 6: User Story 3 - Quiet alerts during a rollout (Priority: P2)

**Goal**: Create, extend, identify, and expire deployment quieting windows through the trusted internal Alertmanager boundary.

**Independent Test**: Enable quieting, deliver a deployment start, repeat the start, then deliver a matching finish or failure; verify silence creation, extension, identification, and immediate expiration per destination.

### Tests for User Story 3

- [ ] T034 [P] [US3] Add deployment-window transition and reconciliation tests in `apps/changeevents/pkg/changeevents/controller/quieting_test.go`
- [ ] T035 [P] [US3] Add trusted internal create/extend/find/expire silence operation tests in `pkg/services/ngalert/notifier/change_events_silence_test.go`

### Implementation for User Story 3

- [ ] T036 [US3] Implement deployment-window uniqueness by source, destination, and deployment ID; create, extend, close, and retry-safely reconcile windows in `apps/changeevents/pkg/changeevents/controller/quieting.go`; follow `DeploymentWindow.sourceUID`, `DeploymentWindow.destinationOrgID`, `DeploymentWindow.deploymentID`, `DeploymentWindow.startTime`, `DeploymentWindow.endTime`, `DeploymentWindow.state`, and `DeploymentWindow.latestChangeEventUID` in `specs/001-change-events/data-model.md`
- [ ] T037 [US3] Add the narrowly scoped internal Alertmanager silence operations with Change Events identity and idempotency metadata in `pkg/services/ngalert/notifier/change_events_silence.go`
- [ ] T038 [US3] Build silence matchers from event labels while excluding internal change-management labels, apply the configured duration and two-hour maximum, and expire matching silence on finish/failure in `apps/changeevents/pkg/changeevents/controller/quieting.go`; follow `ChangeSource.quieting.duration` and `DeploymentWindow.relatedSilenceID` in `specs/001-change-events/data-model.md`
- [ ] T039 [US3] Include source, deployment, and related event identity in quieting-created silences and preserve destination-specific behavior in `apps/changeevents/pkg/changeevents/controller/quieting.go`

**Checkpoint**: Matching alert silences are destination-local, retry-safe, visible with identifying context, extended on repeated starts, and ended on finish or failure.

---

## Phase 7: User Story 5 - Provision sources for an organization (Priority: P3)

**Goal**: Give server administrators feature controls, quotas, rate limits, and file provisioning for organization-owned sources.

**Independent Test**: Enable or disable the feature, set instance limits, provision sources in multiple organizations, and verify those sources and configured limits are applied without relying on the provisioning user's membership.

### Tests for User Story 5

- [ ] T040 [P] [US5] Add feature setting, source quota, and per-source rate-limit tests in `apps/changeevents/pkg/changeevents/service/limits_test.go`
- [ ] T041 [P] [US5] Add file-provisioning parse, apply, and ownership tests in `pkg/services/provisioning/changeevents/provisioner_test.go`
- [ ] T042 [P] [US5] Add public-preview and GA default feature-toggle tests in `pkg/services/featuremgmt/registry_test.go`

### Implementation for User Story 5

- [ ] T043 [US5] Add the Change Events feature toggle with public-preview-off and GA-on defaults in `pkg/services/featuremgmt/registry.go`
- [ ] T044 [US5] Implement instance settings for per-source rate, organization source quota, deleted-source retention, and enrichment availability in `apps/changeevents/pkg/changeevents/service/limits.go`
- [ ] T045 [US5] Enforce configured source quotas during source creation and per-source delivery limits before durable acceptance in `apps/changeevents/pkg/changeevents/service/sources.go` and `apps/changeevents/pkg/changeevents/service/ingest.go`; follow `ChangeSource.state` and `ChangeSource.defaultLabels` limits in `specs/001-change-events/data-model.md`
- [ ] T046 [US5] Integrate organization-scoped source file provisioning with the provisioning orchestration in `pkg/services/provisioning/changeevents/provisioner.go` and `pkg/services/provisioning/provisioning.go`
- [ ] T047 [US5] Add source lifecycle audit events and bounded-cardinality delivery, worker, enrichment, and open-window metrics in `apps/changeevents/pkg/changeevents/service/audit.go` and `apps/changeevents/pkg/changeevents/metrics/metrics.go`

**Checkpoint**: Administrators can control availability and limits, provision sources independently of user ownership, and observe service health without per-source metric labels.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete operational guidance and end-to-end acceptance coverage across stories.

- [ ] T048 [P] Document Change Events source setup, permissions, limits, and provisioning in `docs/sources/change-events.md`
- [ ] T049 Add an end-to-end integration test for webhook-to-marker, destination fan-out, and quieting workflows in `apps/changeevents/pkg/changeevents/integration/change_events_test.go`
- [ ] T050 Validate the documented delivery, lifecycle, provisioning, and load scenarios against `specs/001-change-events/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 establish the app module and CUE module; no story work starts before both are complete.
- **Foundational (Phase 2)**: T003 depends on T002; T004 depends on T003; T005 and T006 depend on T001 and can proceed alongside kind generation. All user stories depend on T003-T006.
- **User Stories (Phase 3+)**: Stories can be worked in priority order. US2 depends on US1's durable normalized event path; US4 depends on US1 source records and US2 destination projections; US3 depends on US1 event kinds and US4 quieting settings and destinations; US5 depends on US1 source creation and US4 lifecycle/provisioning ownership behavior.
- **Polish (Phase 8)**: Depends on all desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P1)**: Requires US1's persisted canonical events and source identities.
- **US4 (P2)**: Requires US1's source and event resources; its destination projection behavior integrates with US2.
- **US3 (P2)**: Requires US1's normalized deployment events and US4's source quieting configuration and destination fan-out.
- **US5 (P3)**: Builds on source creation/lifecycle from US1 and US4.

### Parallel Opportunities

- T005 and T006 can proceed in parallel after T001; T003 follows T002 and T004 follows T003.
- Within US1, provider tests (T007), service tests (T008), and handler tests (T009) can be authored in parallel; provider adapters in T011 can proceed independently after the shared interfaces exist.
- Within US2, backend tests (T016), reader UI tests (T017), dashboard/Explore tests (T018), and alert-rule tests (T019) touch separate files and can proceed in parallel. Frontend surfaces T023-T026 can be split after the shared API and projection contract is stable.
- Within US3, controller transition tests (T034) and notifier boundary tests (T035) can proceed in parallel.
- Within US4, lifecycle tests (T027), permissions tests (T028), and UI tests (T029) can proceed in parallel.
- Within US5, limits tests (T040), provisioning tests (T041), and feature-toggle tests (T042) can proceed in parallel.
- T048 can proceed independently after the API and user-facing behavior stabilize; T049 and T050 require implementation completion.

## Parallel Example: User Story 1

```text
Task: T007 provider classification, authentication, and normalization tests in apps/changeevents/pkg/changeevents/providers/providers_test.go
Task: T008 source creation, label merge, deduplication, and durable acceptance tests in apps/changeevents/pkg/changeevents/service/ingest_test.go
Task: T009 ingest HTTP response and sample-path tests in apps/changeevents/pkg/app/ingest_test.go
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 to create sources and durably accept normalized provider deliveries.
3. Validate US1 independently using the Generic and provider delivery scenarios in `specs/001-change-events/quickstart.md`.
4. Add US2 to deliver the core reader experience, then implement US4 and US3 for lifecycle and rollout operations.

### Incremental Delivery

1. Setup and Foundation → app-platform resources and service wiring.
2. US1 → source setup and durable ingest MVP.
3. US2 → searchable markers and event details.
4. US4 and US3 → source lifecycle/destinations and alert quieting.
5. US5 and Polish → administration, provisioning, metrics, and operational documentation.

## Notes

- Every implementation task has a concrete repository path; the Terraform provider itself remains out of scope because its repository is separate, while this repository implements the shared source API contract.
- Data-model citations identify the canonical constrained fields; task-specific behavior should follow those definitions instead of duplicating their constraint prose.
- Test tasks are planned from the implementation plan and quickstart; no tests were executed during task generation.
