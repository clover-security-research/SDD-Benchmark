---
description: "Implementation tasks for Change Events"
---

# Tasks: Change Events

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [delivery contract](contracts/delivery.md), [management and timeline contract](contracts/management-and-timeline.md), and [quickstart](quickstart.md).

**Format** — Sequential IDs identify tasks. [P] marks tasks that can run in parallel after their prerequisites. [US1] through [US5] identify story ownership. New filenames identify planned implementation locations. Model citations use field names derived from the descriptive entries in data-model.md.

## Phase 1 — Setup

- [X] T001 [P] Register changeEvents with the 13.6 preview default off and regenerate toggle artifacts from `pkg/services/featuremgmt/registry.go` using make gen-feature-toggles.
- [X] T002 [P] Add instance settings for per-source rate, org quota, deleted retention and enrichment using plan defaults in `conf/defaults.ini` and `pkg/setting/setting.go`.

## Phase 2 — Foundational

- [X] T003 [P] Register Change Events SQL migrations for sources, shared rate buckets, durable accepted events and destination jobs in `pkg/services/sqlstore/migrations/change_events.go` and `pkg/services/sqlstore/migrations/migrations.go`. Implement the initial uniqueness, lease and org/time/event keyset indexes from data-model.md.
- [X] T004 [P] Define owner-scoped source read and write actions and fixed roles, including Org Admin defaults and writer read access, in `pkg/services/changeevents/accesscontrol.go`.
- [X] T005 Add the domain service provider, injectable clock and background lifecycle registration in `pkg/services/changeevents/service.go`, `pkg/registry/backgroundsvcs/background_services.go` and `pkg/server/wire.go`. Regenerate Wire and gate activation with changeEvents.

## Phase 3 — US1 · Connect delivery tools (P1, MVP)

**Goal** — Configure a source and see changes submitted by multiple delivery tools through one URL.

**Independent test** — Create a GitHub source, send its sample, deliver valid GitHub and Argo CD notifications to the same URL and check the annotations and detected formats. Rotate the secret and check the old key on both sides of the grace deadline.

### Tests

- [X] T006 [P] [US1] Add delivery contract tests for all adapters, detection precedence, authentication and grace, status mapping, malformed and authenticated ignored input, size and rate limits, and duplicate delivery IDs in `pkg/services/changeevents/delivery_test.go`.
- [X] T007 [P] [US1] Add management and durable processing tests for source roles, credentials, stale revisions, quotas, production sample ingest, lease recovery, atomic annotation writes and deduplication in `pkg/services/changeevents/acceptance_test.go`.

### Implementation

- [X] T008 [US1] Implement source list, creation, edit, setup and rotation in `pkg/services/changeevents/sources.go`. Apply data-model.md `Source.stableUID`, `Source.ownerOrg`, `Source.name`, `Source.setupType`, `Source.urlTokenDigest`, `Source.urlTokenCiphertext`, `Source.currentSigningSecretCiphertext`, `Source.previousSigningSecretCiphertext`, `Source.graceDeadline`, `Source.defaultLabels`, `Source.dashboardLinks`, `Source.folderLinks` and `Source.revision`. Enforce transactional create quota, preserve omitted credentials and render setup for all four source types.
- [X] T009 [US1] Implement format detection, exact-body authentication, provider mappings and Generic validation from contracts/delivery.md in `pkg/services/changeevents/delivery.go`. Normalize data-model.md `Accepted event.sourceUID`, `Accepted event.sourceDisplaySnapshot`, `Accepted event.detectedFormat`, `Accepted event.providerDeliveryIdentity`, `Accepted event.occurrenceTime`, `Accepted event.receiptTime`, `Accepted event.kind`, `Accepted event.message`, `Accepted event.mergedLabels`, `Accepted event.deploymentID`, `Accepted event.safeLinks` and `Accepted event.repositoryRevisionReferences`.
- [X] T010 [US1] Implement atomic acceptance, authoritative source checks, shared minute quota, body-conflict detection and owner work enqueue in `pkg/services/changeevents/acceptance.go`. Persist data-model.md `Accepted event.eventUID`, `Accepted event.protectedOriginalBody` and `Accepted event.safeDeliveryDiscriminators`.
- [X] T011 [US1] Add the transactional annotation storage entry point in `pkg/services/annotations/annotationsimpl/annotations.go` and the independently retryable base worker in `pkg/services/changeevents/projection.go`. Implement data-model.md `Destination projection.eventUID`, `Destination projection.orgID`, `Destination projection.annotationID`, `Destination projection.coverageReferences`, `Destination projection.processingState`, `Destination projection.leaseFencingToken` and `Destination projection.attempts`. Write an ordinary org-level API annotation tagged change.
- [X] T012 [US1] Expose feature-gated management, setup, rotate, production sample and ingest routes in `pkg/api/change_events.go` and `pkg/api/api.go`. Apply both contracts, safe errors, credential-path redaction across access and telemetry boundaries, no-store responses and Swagger generation.
- [X] T013 [US1] Add routed source list, create and edit forms plus one-time secret display, setup copy and sample actions in `public/app/features/change-events/SourceManagement.tsx` and `public/app/features/change-events/sourceApi.ts`.

## Phase 4 — US2 · Investigate changes in context (P1)

**Goal** — Investigate relevant changes and commit context from Grafana's existing surfaces.

**Independent test** — As a Viewer, seed varied service, environment and time data and verify dashboard markers and drawer filters, Explore change search, enriched details and a rule's rolling six-hour panel.

### Tests

- [X] T014 [P] [US2] Test timeline and raw contracts, cursor/filter behavior, annotation permission and deletion, linked folder coverage, and owner-only raw access in `pkg/services/changeevents/timeline_test.go`.
- [X] T015 [P] [US2] Test enrichment deadlines, trusted connection destinations, redirects, private host approval, credential scoping, provider order, limits and failure isolation in `pkg/services/changeevents/enrichment_test.go`.
- [X] T016 [P] [US2] Add React Testing Library and MSW coverage for contextual filters, markers, details and locally signed replay, and Playwright coverage across dashboard, Explore and rule detail in `public/app/features/change-events/ChangeDrawer.test.tsx` and `e2e-playwright/change-events.spec.ts`.

### Implementation

- [X] T017 [US2] Implement authorized timeline list/detail and no-store raw routes in `pkg/services/changeevents/timeline.go` and `pkg/api/change_events.go`. Anchor every result to a surviving authorized annotation, apply filters before keyset paging and evaluate captured links against current org folder membership.
- [X] T018 [P] [US2] Add enrichment bindings, encrypted credential management and async provider adapters with safe connection-time destination checks in `pkg/services/changeevents/enrichment.go` and `pkg/services/sqlstore/migrations/change_events_enrichment.go`. Implement data-model.md `Source.enrichmentBindings` and `Enrichment result.provider`, `Enrichment result.trustedAPIOrigin`, `Enrichment result.canonicalRepo`, `Enrichment result.revision`, `Enrichment result.authorizationScope`, `Enrichment result.credentialGeneration`, `Enrichment result.expiry`, `Enrichment result.commitTitle`, `Enrichment result.commitAuthor`, `Enrichment result.addedCount`, `Enrichment result.deletedCount`, `Enrichment result.reviewNumber`, `Enrichment result.reviewTitle`, `Enrichment result.reviewURL` and `Enrichment result.sanitizedDiagnostic`. Use the plan's commit, deadline and cache rules with a separate worker budget.
- [X] T019 [US2] Build the shared timeline client, accessible drawer, safe details and owner-only formatted raw/replay controls in `public/app/features/change-events/timelineApi.ts` and `public/app/features/change-events/ChangeDrawer.tsx`. Copy a command that takes credentials locally and generates fresh delivery identity and Generic signatures as applicable.
- [X] T020 [P] [US2] Wire dashboard time, multi-value service and All into the built-in Changes query and toolbar drawer in `public/app/features/dashboard-scene/scene/ChangeEvents.tsx`. Persist automatic enablement for new eligible and linked dashboards while preserving explicit edits. Reconcile folder links idempotently in `pkg/services/changeevents/dashboard_links.go`.
- [X] T021 [P] [US2] Add Explore drawer and opt-in graph overlay integration in `public/app/features/explore/ExploreChangeEvents.tsx` and verify existing change-tag annotation search.
- [X] T022 [P] [US2] Add the rolling six-hour service timeline to alert rule details in `public/app/features/alerting/unified/components/rule-editor/RuleChangeEvents.tsx`.

## Phase 5 — US3 · Quiet alerts during deploys (P2)

**Goal** — Manage one linked Grafana-managed silence per deployment key.

**Independent test** — Start, refresh and finish the same deployment and confirm one silence, updated expiry and immediate terminal expiry. Check unmatched terminal events, missing matchers and natural expiry.

- [X] T023 [P] [US3] Test exact matching, ordered operations, ambiguous writes, expiry and no-op cases in `pkg/services/changeevents/windows_test.go`.
- [X] T024 [US3] Add quiet settings validation and scoped window state in `pkg/services/changeevents/windows.go` and `pkg/services/sqlstore/migrations/change_events_windows.go`. Implement data-model.md `Source.quietFlag`, `Source.quietDuration`, `Deployment window.orgID`, `Deployment window.sourceUID`, `Deployment window.deploymentID`, `Deployment window.silenceID`, `Deployment window.desiredState`, `Deployment window.matcherSnapshot`, `Deployment window.eventLink`, `Deployment window.expiry`, `Deployment window.ordering` and `Deployment window.operationIntent`.
- [X] T025 [US3] Reconcile queued operations after base visibility through org-scoped Alertmanager APIs in `pkg/services/ngalert/notifier/change_events.go` and `pkg/services/changeevents/window_worker.go`. Recover ambiguous writes with a stable metadata marker and persist returned silence identities.
- [X] T026 [P] [US3] Add quiet controls in `public/app/features/change-events/QuietSettings.tsx` and the typed same-origin change link in `public/app/features/alerting/unified/components/silences/ChangeEventLink.tsx`. Integrate both controls with their existing surfaces after the backend contract is available.

## Phase 6 — US4 · Share changes across organizations (P2)

**Goal** — Deliver authorized fan-out with identical labels and independent destination processing.

**Independent test** — Configure two destinations, check annotations and enabled windows in all three organizations, then remove the creator's destination memberships and repeat.

- [X] T027 [P] [US4] Test authorized and rejected fan-out, saved grants after membership changes, org isolation and retry of one destination in `pkg/services/changeevents/fanout_test.go`.
- [X] T028 [US4] Validate destination management grants and snapshot distinct recipients and org-local coverage at acceptance in `pkg/services/changeevents/fanout.go`, `pkg/services/changeevents/sources.go` and `pkg/services/changeevents/acceptance.go`. Apply data-model.md `Source.distinctDestinationOrgs`. Process annotation and optional silence work with org-scoped service identity and independent retry.
- [X] T029 [US4] Expose eligible destination options and wire the source picker in `pkg/api/change_events.go` and `public/app/features/change-events/DestinationPicker.tsx`.

## Phase 7 — US5 · Stop or recover a source (P2)

**Goal** — Disable intake immediately, recover retained sources and reconcile lifecycle operations through provisioning.

**Independent test** — Disable one source and delete another, deliver to both, restore the retained source and check URL, credentials and history. Verify expiry and rerun provisioning.

- [X] T030 [P] [US5] Test disabled and deleted states across replicas, restore and purge, raw/projection retention, and provisioning idempotency in `pkg/services/changeevents/lifecycle_test.go` and `pkg/services/provisioning/changeevents/change_events_test.go`.
- [X] T031 [US5] Implement disable, recently deleted, soft delete, restore and purge in `pkg/services/changeevents/lifecycle.go` and `pkg/api/change_events.go`. Apply data-model.md `Source.lifecycleTimestamps`, preserving preceding state and deadline and enforcing current state at acceptance.
- [X] T032 [US5] Add retention reconciliation in `pkg/services/changeevents/retention.go`. Reap orphan projections after annotation removal, protected bodies after the owner projection disappears or source purge and pending base work drains, and expired cache, grace secrets, rate buckets and inactive windows. Preserve safe event context while projections survive.
- [X] T033 [P] [US5] Implement versioned, validated, org/UID-keyed file reconciliation with environment substitution and explicit lifecycle directives in `pkg/services/provisioning/changeevents/change_events.go`, `pkg/services/provisioning/provisioning.go` and `conf/provisioning/change-events/sample.yaml`.
- [X] T034 [P] [US5] Integrate enable, disable, delete and restore with source management using `public/app/features/change-events/SourceLifecycle.tsx`, including the Recently deleted view and retained deadline.
- [ ] T035 [US5] Coordinate implementation, acceptance and release of the external Terraform resource covering apply, refresh, import, drift, soft destroy, restore and write-only secrets. Use `specs/001-change-events/contracts/management-and-timeline.md` as the handoff and contract reference.

## Phase 8 — Polish and cross-cutting concerns

- [X] T036 [P] Add bounded delivery and enrichment counters, lag histogram and a nonduplicating open-window gauge using the injected registry in `pkg/services/changeevents/metrics.go`. Instrument one redacted info record per delivery and Enterprise actor audit events in `pkg/api/change_events.go`. Review against `contribute/backend/instrumentation.md`.
- [X] T037 [P] Add usage statistics for source type and dashboard coverage, drawer-open reporting and GA measurement for adoption, support tickets and permitted IRM correlation in `pkg/services/changeevents/usage.go`, `public/app/features/change-events/ChangeDrawer.tsx` and `specs/001-change-events/quickstart.md`.
- [X] T038 [P] Publish four-format setup, operational settings and migration guidance that preserves existing annotations in `docs/sources/observability-as-code/change-events/index.md`. Regenerate translation artifacts for the UI.
- [ ] T039 Run `specs/001-change-events/quickstart.md` across the SQL matrix, frontend and browser suites, 14-destination rollout and load exercise. Verify 50 deliveries/sec, acknowledgment p99 below 150 ms and base visibility within five seconds during slow enrichment.
- [ ] T040 Enable the default for 14.0 after acceptance and external provider availability in `pkg/services/featuremgmt/registry.go` and regenerate toggle metadata.

## Dependencies and parallel execution

- Setup → Foundation → US1. US2, US3 and US5 consume the accepted-event and source foundations from US1. US4 consumes US1 projections and US3 window processing for the quiet-enabled case. US5 retention can start with base projections and must verify enrichment and window cleanup after US2 and US3. Complete all stories before final validation and the GA switch.
- Write the story tests first and confirm they exercise the missing behavior. Keep backend and frontend review changes separate.
- US1 can run T006 and T007 together. US2 can run T014–T016 together, then T020–T022 after the shared timeline is ready. US3 can run the backend worker and quiet/silence UI work on separate files after T024. US4 can develop the picker against the destination contract while fan-out storage is implemented, then integrate after T028. US5 can run T033 and T034 together once lifecycle transitions are defined.
- Follow the phase order for shared source and API files. Run T036–T038 after the affected implementations stabilize.

## Implementation strategy

Deliver US1 after setup and foundation as the MVP. Validate source setup, mixed-format delivery and worker restart recovery before adding contextual reads, quieting, fan-out and lifecycle automation. Use the independent criteria at each story checkpoint and run the full quickstart before the GA default change.


## Implementation notes

- The deployment-window migration lives in `pkg/services/sqlstore/migrations/change_events_window_state.go` because Go treats a filename ending in `_windows.go` as Windows-only.
- The browser suite lives under `e2e-playwright/various-suite/` so the existing Playwright project discovers it.
- T035 requires implementation and release in the separate Terraform provider repository. The management contract contains the handoff and acceptance scenarios.
- T040 remains gated on provider availability and completion of rollout acceptance.
- The backend and frontend builds, TypeScript check, targeted Jest suites, the Playwright dashboard, Explore and alert rule scenario, Swagger validation, and SQLite, PostgreSQL and MySQL integration checks passed. A live HTTP smoke test verified the owner and 14 destinations, owner-only raw delivery access, and preservation of disabled state after restore.
- T039 remains open. The tuned PostgreSQL trial accepted 6,000 deliveries at 50 per second, with a client acknowledgment p99 of 5.84 seconds and maximum measured base projection lag of 18.59 seconds. An isolated change was visible in 0.338 seconds while its enrichment service delayed each request by six seconds. The initial SQLite load trial encountered lock contention and returned HTTP 503 responses.
