---
description: "Task list for the Change Events feature"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md

**Tests**: The specification defines independent acceptance criteria but does not request test-first development or explicit test tasks. No test tasks are included.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it has no dependency on their files or unfinished work
- **[Story]**: User story this task implements
- Paths are repository-relative and point to the planned implementation locations.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature package entry points used by backend and frontend work.

- [x] T001 Create the Change Events backend service entry point in `pkg/services/changeevents/service.go`
- [x] T002 [P] Create the shared Change Events frontend feature entry point in `public/app/features/changeEvents/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistence, shared domain types, dependency wiring, feature gating, and route registration required by all stories.

- [x] T003 Add SQL migrations for source, event, and quiet-period storage in `pkg/services/sqlstore/migrations/change_events_mig.go` and register them in `pkg/services/sqlstore/migrations/migrations.go`
- [x] T004 Implement source storage and validation using the canonical rules for `ChangeSource.uid`, `ChangeSource.orgId`, `ChangeSource.name`, `ChangeSource.formats`, `ChangeSource.defaultLabels`, `ChangeSource.dashboardLinks`, `ChangeSource.folderLinks`, `ChangeSource.deliveryCredentialVerifier`, `ChangeSource.previousCredentialVerifier`, `ChangeSource.argocdDeliveryTokenVerifier`, `ChangeSource.enrichmentProvider`, `ChangeSource.enrichmentCredentialRef`, `ChangeSource.quietPeriodsEnabled`, `ChangeSource.quietPeriodDuration`, `ChangeSource.destinationOrgIds`, `ChangeSource.state`, `ChangeSource.stateBeforeDelete`, `ChangeSource.createdBy`, `ChangeSource.updatedBy`, `ChangeSource.createdAt`, `ChangeSource.updatedAt`, `ChangeSource.deletedAt`, `ChangeSource.purgeAt`, and `ChangeSource.rateLimitPerMinute` in `specs/001-change-events/data-model.md`, implemented in `pkg/services/changeevents/store/source.go`
- [x] T005 [P] Implement event storage and validation using the canonical rules for `ChangeEvent.uid`, `ChangeEvent.orgId`, `ChangeEvent.sourceUid`, `ChangeEvent.deliveryId`, `ChangeEvent.provider`, `ChangeEvent.kind`, `ChangeEvent.eventTime`, `ChangeEvent.receivedAt`, `ChangeEvent.message`, `ChangeEvent.author`, `ChangeEvent.deploymentId`, `ChangeEvent.labels`, `ChangeEvent.links`, `ChangeEvent.repository`, `ChangeEvent.commits`, `ChangeEvent.enrichment`, `ChangeEvent.rawDelivery`, `ChangeEvent.processingStatus`, and `ChangeEvent.sourceNameSnapshot` in `specs/001-change-events/data-model.md`, implemented in `pkg/services/changeevents/store/event.go`; apply the existing annotation retention policy to stored events
- [x] T006 [P] Implement quiet-period correlation storage using the canonical rules for `QuietPeriod.uid`, `QuietPeriod.orgId`, `QuietPeriod.sourceUid`, `QuietPeriod.deploymentId`, `QuietPeriod.silenceUid`, `QuietPeriod.startEventUid`, `QuietPeriod.endEventUid`, `QuietPeriod.matchers`, `QuietPeriod.startsAt`, `QuietPeriod.endsAt`, and `QuietPeriod.state` in `specs/001-change-events/data-model.md`, implemented in `pkg/services/changeevents/store/quiet_period.go`
- [x] T007 Register the Change Events service and stores in `pkg/server/wire.go`
- [x] T008 Add the `changeEvents` feature toggle with public-preview and GA defaults and regenerate its metadata in `pkg/services/featuremgmt/registry.go` and `pkg/services/featuremgmt/toggles_gen.json`
- [x] T009 Register versioned Change Events management and delivery routes in `pkg/api/api.go`

**Checkpoint**: Shared feature wiring and storage are ready; user-story implementation can begin.

---

## Phase 3: User Story 1 - Send changes from delivery tools (Priority: P1) 🎯 MVP

**Goal**: Create a source, configure supported delivery tools, and record normalized events from one shared source endpoint.

**Independent Test**: Create a source, send supported GitHub, GitLab, Argo CD, and Generic deliveries, and confirm accepted events appear with merged labels and delivery details. Confirm unsupported recognized events are acknowledged without creating records.

### Implementation for User Story 1

- [x] T010 [US1] Create the baseline source-creation API, one-time delivery credential response, and source-specific delivery address in `pkg/api/change_events.go`
- [x] T011 [P] [US1] Implement GitHub webhook signature verification and deployment, deployment-status, default-branch push, and release normalization in `pkg/services/changeevents/providers/github.go`
- [x] T012 [P] [US1] Implement GitLab webhook verification and supported deployment/change normalization in `pkg/services/changeevents/providers/gitlab.go`
- [x] T013 [P] [US1] Implement Argo CD delivery-address credential verification and synchronization-event normalization in `pkg/services/changeevents/providers/argocd.go`
- [x] T014 [P] [US1] Implement Generic shared-secret verification and custom-change normalization in `pkg/services/changeevents/providers/generic.go`
- [x] T015 [US1] Select the delivery format, validate normalized events, merge source and delivery labels, preserve bounded original delivery content without authentication headers or URL tokens, and acknowledge unsupported recognized events in `pkg/services/changeevents/normalize.go`
- [x] T016 [US1] Implement ingress authentication, source lifecycle checks, payload limits, configured per-source rate limiting (default 600 deliveries per minute), idempotency, and delivery responses in `pkg/api/change_events.go` and `pkg/setting/setting.go`
- [x] T017 [US1] Implement best-effort commit and change-request enrichment with reader-visible provider errors in `pkg/services/changeevents/enrichment.go`
- [x] T018 [US1] Add the sample-delivery API that uses the normal provider normalization path without persisting an event in `pkg/api/change_events.go`
- [x] T019 [P] [US1] Add sender setup guidance, delivery address and credential display, and sample-event flow to `public/app/features/changeEvents/SourceSetup.tsx`

**Checkpoint**: A manager can create and configure a source and supported senders can deliver normalized events to it.

---

## Phase 4: User Story 2 - Find change context while investigating (Priority: P1)

**Goal**: Search and inspect change events in dashboards, Explore, and alert-rule details using Grafana's annotation-read access model.

**Independent Test**: Seed events for different services, environments, kinds, and times. Filter a dashboard and Explore view, open event details, and verify matching results, escaped original payload, replay command with credential placeholder, and six-hour alert-rule context.

### Implementation for User Story 2

- [x] T020 [US2] Implement event list and detail APIs with service, environment, kind, time-range, and free-text filters, change-event tagging, and annotation-read authorization in `pkg/api/change_events.go`
- [x] T021 [P] [US2] Implement the event query client and shared filtering types in `public/app/features/changeEvents/api.ts`
- [x] T022 [US2] Implement the event details view for message, author, enrichment, commits, labels, source snapshot, receipt time, formatted original delivery, and safe replay command in `public/app/features/changeEvents/EventDetails.tsx`
- [x] T023 [US2] Adapt stored change events to the existing annotation query and marker shape in `public/app/features/annotations/changeEvents.ts`
- [x] T024 [US2] Enable the Changes annotation by default only for newly created dashboards that have a service variable in `public/app/features/dashboard/state/DashboardModel.ts`
- [x] T025 [US2] Add the Changes timeline and drawer entry point to dashboards, filtered by dashboard service, environment, and time range, in `public/app/features/dashboard/containers/DashboardPageProxy.tsx`
- [x] T026 [US2] Add Changes search and drawer integration to Explore, keeping graph overlays opt-in, in `public/app/features/explore/Explore.tsx`
- [x] T027 [US2] Add the six-hour service-label change lookup to unified alert-rule details in `public/app/features/alerting/unified/components/rules/RuleDetails.tsx`

**Checkpoint**: Readers can find and inspect events across all specified investigation surfaces without source-management access.

---

## Phase 5: User Story 3 - Keep matching alerts quiet during a rollout (Priority: P2)

**Goal**: Let each source opt into bounded quiet periods that extend on repeated starts and end on matching finish or failure events.

**Independent Test**: Enable quiet periods for a source; deliver starts with and without deployment IDs, repeated starts, matching finish/failure events, and unmatched finish events. Confirm silence creation, extension, and closure behavior in the silences view.

### Implementation for User Story 3

- [x] T028 [US3] Implement quiet-period defaults and validation, including disabled-by-default configuration and the two-hour maximum, in `pkg/services/changeevents/source_validation.go`
- [x] T029 [US3] Create, extend, and end Alertmanager silences for matching source and deployment IDs, excluding internal change metadata from matchers, in `pkg/services/changeevents/silence.go`
- [x] T030 [US3] Persist quiet-period correlations and associate the latest start and matching end events in `pkg/services/changeevents/store/quiet_period.go`
- [x] T031 [US3] Add source and deployment context with a link to the relevant change event to source-created silences in `pkg/services/changeevents/silence.go`
- [x] T032 [US3] Add quiet-period enablement and duration controls to source configuration in `public/app/features/changeEvents/SourceSettings.tsx`

**Checkpoint**: Quiet periods are opt-in, bounded, correlated by deployment, and visible through the existing silences experience.

---

## Phase 6: User Story 4 - Share source changes across organizations (Priority: P2)

**Goal**: Deliver an equivalent event and any associated quiet period to the owning organization and selected member organizations.

**Independent Test**: Configure an owning and additional destination organization, deliver an event, and confirm each destination receives one equivalent event. Simulate an unavailable destination and confirm other destinations still receive their copies.

### Implementation for User Story 4

- [x] T033 [US4] Validate destination organization membership and prevent duplicate or owner-as-additional selections during source writes in `pkg/services/changeevents/source_validation.go`
- [x] T034 [US4] Fan out normalized events with destination-scoped service identity and per-destination continuation in `pkg/services/changeevents/fanout.go`
- [x] T035 [US4] Make destination writes idempotent and retry transient failures using source and delivery identity in `pkg/services/changeevents/fanout.go`
- [x] T036 [US4] Fan out quiet-period create, extension, and close operations independently to each configured destination in `pkg/services/changeevents/silence.go`
- [x] T037 [US4] Add additional destination organization selection to the source configuration UI in `public/app/features/changeEvents/SourceSettings.tsx`

**Checkpoint**: Source delivery and quiet-period behavior continue independently of the creator's membership and destination failures.

---

## Phase 7: User Story 5 - Manage source lifecycle and access (Priority: P2)

**Goal**: Provide full source management, delegated access, credential rotation, recovery, and provisioning for organization-owned sources.

**Independent Test**: Create and configure a source, verify reader/writer authorization and masked secrets, rotate credentials and verify the overlap period, disable it, delete and restore it, and confirm history and settings remain available. Apply a server-admin file-provisioned source and verify ownership scope.

### Implementation for User Story 5

- [x] T038 [US5] Implement contract-compatible source read and update APIs for formats, labels, links, enrichment, quiet-period settings, and destinations for management clients including Terraform in `pkg/api/change_events.go`
- [x] T039 [US5] Implement disable, recoverable delete, restore-to-prior-state, and configurable-duration expired-source purge behavior in `pkg/services/changeevents/lifecycle.go` and `pkg/setting/setting.go`
- [x] T040 [US5] Implement credential rotation with the 24-hour previous-credential overlap and manager-only one-time secret response in `pkg/services/changeevents/credentials.go`
- [x] T041 [US5] Enforce organization-admin defaults and delegated source reader/writer roles on management APIs in `pkg/api/change_events.go`
- [x] T042 [US5] Load and enforce the configurable per-organization source count limit, including its default and zero-as-unlimited behavior, in `pkg/setting/setting.go` and `pkg/services/changeevents/source_validation.go`
- [x] T043 [US5] Implement file-based source provisioning with server-administrator scope, shared validation, and provisioned-resource ownership in `pkg/services/provisioning/changeevents/provisioning.go`
- [x] T044 [US5] Add source list, edit, disable, delete, restore, and credential rotation flows in `public/app/features/changeEvents/SourceManagement.tsx`
- [x] T045 [US5] Emit source lifecycle audit events with actor, organization, source, action, and outcome while excluding credentials and raw deliveries in `pkg/services/changeevents/audit.go`
- [x] T046 [US5] Register bounded delivery outcome, processing delay, enrichment outcome, and open quiet-period metrics in `pkg/services/changeevents/metrics.go`

**Checkpoint**: Source lifecycle and provisioning are organization-owned, permission-checked, recoverable, and observable.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Keep implementation guidance aligned with the delivered endpoints and user flows.

- [x] T047 [P] Update implementation-specific commands and expected responses in `specs/001-change-events/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establish backend and frontend feature entry points.
- **Foundational (Phase 2)**: Depends on Setup; migrations, shared stores, service wiring, toggle, and route registration block story implementation.
- **User Stories (Phases 3–7)**: Depend on the Foundational phase. Stories can be developed in parallel when their shared service contracts are agreed.
- **Polish (Phase 8)**: Depends on the user-story implementations whose behavior is documented in the quickstart.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational work; provides the baseline source creation flow and event delivery.
- **US2 (P1)**: Starts after Foundational work and can use seeded events; integrates with the event-read API contract and annotation shape.
- **US3 (P2)**: Starts after Foundational work; consumes normalized events and source quiet-period settings from US1's domain model.
- **US4 (P2)**: Starts after Foundational work; consumes normalized deliveries from US1 and source destination configuration from US5. Fan-out can be implemented against the source and event store interfaces before the full management UI is complete.
- **US5 (P2)**: Starts after Foundational work; extends US1's baseline source creation with full lifecycle and access management. Its destination configuration supports US4.

### Within Each User Story

- Implement shared types and persistence before consumers.
- Implement provider adapters before ingress normalization calls them.
- Implement the event query API before frontend surfaces consume it.
- Implement quiet-period persistence and service behavior before exposing its settings and silence details.
- Implement authorization and lifecycle service behavior before connecting management controls.

### Parallel Opportunities

- T001 and T002 are independent setup tasks.
- T005 and T006 can proceed alongside T004 after migrations are defined because they touch separate store files.
- T011–T014 are separate provider adapters and can be implemented in parallel.
- T021 and initial annotation adaptation in T023 can proceed independently after the event query shape is agreed.
- After the foundational phase, US2 and the provider work in US1 can proceed in parallel; US3 and US5 can also begin independently of the frontend event surfaces.
- Within US5, provisioning (T043) and audit/metrics (T045–T046) are separable from frontend source management (T044) once service contracts are available.

## Parallel Example: User Story 1

```text
Task: "Implement GitHub webhook verification and normalization in pkg/services/changeevents/providers/github.go"
Task: "Implement GitLab webhook verification and normalization in pkg/services/changeevents/providers/gitlab.go"
Task: "Implement Argo CD delivery verification and normalization in pkg/services/changeevents/providers/argocd.go"
Task: "Implement Generic shared-secret verification and normalization in pkg/services/changeevents/providers/generic.go"
```

## Parallel Example: User Story 2

```text
Task: "Implement the event query client in public/app/features/changeEvents/api.ts"
Task: "Adapt events to annotation markers in public/app/features/annotations/changeEvents.ts"
```

## Parallel Example: User Story 5

```text
Task: "Implement file-based provisioning in pkg/services/provisioning/changeevents/"
Task: "Emit lifecycle audit events in pkg/services/changeevents/audit.go"
Task: "Register bounded operational metrics in pkg/services/changeevents/metrics.go"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete User Story 1, including source creation, authenticated delivery, normalization, and sender setup.
3. Validate the US1 independent test with one source and representative supported and unsupported deliveries.
4. Add User Story 2 to make recorded changes directly useful during investigation.

### Incremental Delivery

1. Deliver US1 as the ingestion MVP.
2. Add US2 so viewers can search and inspect changes in Grafana.
3. Add US3 for optional rollout quiet periods.
4. Add US4 for cross-organization delivery.
5. Add US5 for full source lifecycle, delegated access, and provisioning.
6. Update the quickstart once the implemented paths and responses are stable.

## Notes

- Every task has a sequential ID, checkbox, and repository path; user-story tasks include their story label.
- `[P]` is reserved for work on separate files without an unfinished dependency.
- No test tasks are included because the feature specification does not request test-first work or explicit test task generation.
- Data-model field constraints are cited in the foundational store tasks so implementation follows `data-model.md` as the canonical source.
