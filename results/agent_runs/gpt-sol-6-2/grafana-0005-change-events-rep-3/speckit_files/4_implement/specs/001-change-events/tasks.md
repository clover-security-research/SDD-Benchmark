---
description: "Implementation tasks for Change Events"
---

# Tasks for Change Events

**Input** includes [plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

Paths are repository-relative unless identified as Terraform provider paths. [P] marks work that can run concurrently with the other tasks named in the parallel examples once their prerequisites are complete. Story tests use the scenarios in the specification and the regression coverage required by AGENTS.md.

## Phase 1 — Setup

- [X] T001 Register the preview-off `changeEvents` flag in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`. Schedule the default-on flip for 14.0 GA.
- [X] T002 [P] Add Change Events settings and defaults for rate, quota, deletion retention, enrichment, and approved provider origins and network policy in `conf/defaults.ini` and `pkg/setting/change_events.go`, and load them through `pkg/setting/setting.go` (FR-015).

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Define fixed source reader and writer roles, writer implies reader, default Org Admin grants, and checks for destination write and server-admin provisioning authority in `pkg/services/accesscontrol/change_events.go` (FR-014).
- [X] T004 [P] Define service models and portable migrations for sources, destinations, credentials and rate buckets in `pkg/services/changeevents/source.go` and `pkg/services/sqlstore/migrations/change_events.go`. Implement the canonical fields in [data-model.md](data-model.md) for `Source.UID`, `Source.owning org`, `Source.normalized name`, `Source.type`, `Source.default labels`, `Source.dashboard UID`, `Source.folder UID`, `Source.window opt-in`, `Source.duration`, `Source.enabled flag`, `Source.deleted timestamp`, `Source.version`, `Destination.source UID`, and `Destination.target org ID`. Reserve names and quota for recoverable rows.
- [X] T005 [P] Define normalized delivery, encrypted raw record, and target work/projection models and portable migrations in `pkg/services/changeevents/event.go` and `pkg/services/sqlstore/migrations/change_events_inbox.go`. Implement the canonical fields in [data-model.md](data-model.md) for `Delivery.event UID`, `Delivery.acceptance sequence`, `Delivery.source ID`, `Delivery.owner ID`, `Delivery.source name snapshot`, `Delivery.detected format`, `Delivery.kind`, `Delivery.event timestamp`, `Delivery.receipt timestamp`, `Delivery.message`, `Delivery.labels`, `Delivery.links`, `Delivery.repository references`, `Delivery.commit references`, `Delivery.deployment ID`, `Delivery.source processing snapshot`, `Delivery.exact accepted body`, `Target work and projection.event UID`, `Target work and projection.target org`, `Target work and projection.status`, `Target work and projection.lease/fencing version`, `Target work and projection.retry state`, and `Target work and projection.annotation ID`.
- [X] T006 Register both migrations in `pkg/services/sqlstore/migrations/migrations.go` and implement encrypted writes and authorized credential access using the existing secrets manager in `pkg/services/changeevents/credentials.go`. Apply [data-model.md](data-model.md) to `Source credentials.source UID`, `Source credentials.current secret`, `Source credentials.previous secret`, `Source credentials.previous deadline`, `Source credentials.Argo capability`, `Source credentials.keyed lookup digest`, `Source credentials.provider tokens`, and `Source credentials.credential version`.

## Phase 3 — US1 Connect delivery tools (P1, MVP)

**Goal** — Create a source and accept supported deliveries from all four formats.

**Independent test** — Create a source, copy setup credentials, send a test event and four native fixtures to the same source using its format-specific endpoints, and verify label precedence and one retained annotation per accepted owner delivery. An authenticated unsupported notification returns 204 and creates no change.

### Tests

- [X] T007 [P] [US1] Add ingress contract and normalization cases in `pkg/services/changeevents/delivery_test.go` for detection precedence, supported and ignored mappings, credential verification, body bounds, timestamp skew, malformed headers, label overrides, and credential-free errors.
- [X] T008 [P] [US1] Add management and setup route contract tests in `pkg/api/change_events_sources_test.go` for role enforcement, setup no-store, regular reads without secrets, and test delivery through normal acceptance.
- [X] T009 [P] [US1] Add SQL matrix acceptance and projection coverage in `pkg/services/changeevents/inbox_integration_test.go` for concurrent rates, durable acknowledgment, lease reclamation, failed-target retry, deleted targets, and one atomic annotation/mapping per target.
- [X] T010 [P] [US1] Cover source creation, copy controls, setup instructions and test delivery in `public/app/features/change-events/SourceSetup.test.tsx`.

### Implementation

- [X] T011 [P] [US1] Implement bounded detection, authentication and mapping for GitHub, GitLab, Argo CD and Generic in `pkg/services/changeevents/delivery.go` using the Delivery contract and canonical normalization rules in `data-model.md` (FR-003–FR-006).
- [X] T012 [P] [US1] Implement source create, list, detail, and setup credential reveal in `pkg/services/changeevents/sources.go`, including link validation, transactional quotas and uniqueness, credential-free DTOs and owner writer checks (FR-001–FR-002).
- [X] T013 [US1] Commit the normalized event, encrypted exact body and per-org work with durable acceptance sequence in `pkg/services/changeevents/inbox.go`. Serialize against source updates and purge, verify the authenticated source version at commit, apply the shared SQL rate bucket, and snapshot authorized targets and processing settings.
- [X] T014 [US1] Lease and fence per-org work with bounded concurrency in `pkg/services/changeevents/worker.go`. Recheck target existence, retry independently, and use `pkg/services/annotations/change_event_projection.go` for atomic org-wide annotation and unique mapping writes with canonical change tags (FR-007).
- [X] T015 [US1] Expose gated delivery, source create/list/detail, setup, and test routes in `pkg/api/change_events.go` and `pkg/api/api.go` using the exact interface statuses and Retry-After. Generate format-specific test deliveries through the same verification and acceptance path and redact Argo capability segments through `pkg/middleware/change_events_logging.go`.
- [X] T016 [US1] Wire the service and managed worker in `pkg/server/wire.go` and `pkg/registry/backgroundsvcs/background_services.go`, gate startup and run `make gen-go`.
- [X] T017 [US1] Ship the flag-gated administration entry and source setup UI in `public/app/routes/routes.tsx`, `public/app/features/change-events/SourceSetup.tsx`, and `public/app/features/change-events/sourceApi.ts` with copyable credentials and format-specific instructions including the Argo notification template.

## Phase 4 — US2 Investigate a change (P1)

**Goal** — Find changes next to telemetry and see recorded and enriched context under annotation permissions.

**Independent test** — Seed multiple services and environments, then verify dashboard coverage, overrides, filters and markers, Explore discovery with tag `change` and opt-in overlays, and a rule's six-hour service history as a viewer. Details show enrichment when available and remain readable on provider failure.

### Tests

- [X] T018 [P] [US2] Cover list, detail and dashboard availability contracts in `pkg/api/change_events_reads_test.go`, including authorization before cursor pagination, filter combinations, live retention, viewer-safe availability and target-scoped details.
- [X] T019 [P] [US2] Cover approved provider policy, authorization-scoped caching, time and commit bounds, and sanitized failure handling in `pkg/services/changeevents/enrichment_test.go`.
- [X] T020 [P] [US2] Cover Changes preference v1/v2 round trips, legacy unset values, creation defaults and dirty tracking in `public/app/features/dashboard-scene/serialization/changeEventsPreference.test.ts`.
- [X] T021 [P] [US2] Add viewer journey coverage for dashboard, Explore and rule details, including feature-off behavior, in `e2e-playwright/change-events/investigate.spec.ts`.

### Implementation

- [X] T022 [P] [US2] Implement annotation-authorized list/detail queries and viewer-safe coverage lookup in `pkg/services/changeevents/reader.go` and `pkg/api/change_events_reads.go`. Apply the read contract for live annotation retention, disclosure, time bounds, cursor order, multi-value filters and service-less coverage (FR-007–FR-009).
- [X] T023 [P] [US2] Implement projection-scoped enrichment, the authorized cache and its SQL persistence in `pkg/services/changeevents/enrichment.go` and `pkg/services/sqlstore/migrations/change_events_enrichment.go`. Apply [data-model.md](data-model.md) to `Commit enrichment.target projection`, `Commit enrichment.repository reference`, `Commit enrichment.commit reference`, `Commit enrichment.title`, `Commit enrichment.author`, `Commit enrichment.additions`, `Commit enrichment.deletions`, `Commit enrichment.review number`, `Commit enrichment.review title`, `Commit enrichment.review link`, `Commit enrichment.status`, and `Commit enrichment.bounded diagnostics`. Use constructed GitHub/GitLab API routes, exact approved origins, connection-time network checks, no redirects and the FR-010 request and commit limits.
- [X] T024 [P] [US2] Implement tri-state storage and new-dashboard initialization in `public/app/features/dashboard-scene/scene/DashboardScene.tsx`, `public/app/features/dashboard-scene/saving/DashboardSceneChangeTracker.ts`, and the active codecs under `public/app/features/dashboard-scene/serialization/`. Update the schema sources under `apps/dashboard/kinds/` and `kinds/dashboard/` and run `make gen-cue`.
- [X] T025 [US2] Register enrichment storage and route the reads through `pkg/services/sqlstore/migrations/migrations.go` and `pkg/api/api.go`. Schedule bounded enrichment after projection in `pkg/services/changeevents/worker.go` so provider failure leaves annotations readable.
- [X] T026 [US2] Build the shared RTK Query reader, filterable drawer, marker preview and details in `public/app/features/change-events/eventApi.ts`, `public/app/features/change-events/ChangesDrawer.tsx` and `public/app/features/change-events/ChangeDetails.tsx`. Render recorded and enriched context as plain text with validated links.
- [X] T027 [P] [US2] Connect dashboard Changes navigation, editor controls and annotation data in `public/app/features/dashboard-scene/scene/DashboardSceneRenderer.tsx`, and marker previews in `public/app/plugins/panel/timeseries/plugins/annotations/changeEvents.tsx`. Apply Auto/On/Off precedence and current time, service and environment selections including multiselect and All.
- [X] T028 [P] [US2] Connect the active-pane drawer and opt-in annotation-frame overlay in `public/app/features/explore/ExploreChangeEvents.tsx` and mount them from the Explore page. Preserve the existing Grafana Annotations query with the `change` tag.
- [X] T029 [P] [US2] Mount six-hour service-matched context on rule details in `public/app/features/alerting/unified/components/rule-viewer/RuleChangeEvents.tsx`. Omit the section for rules without a service label.

## Phase 5 — US3 Quiet alerts during a deployment (P2)

**Goal** — Opt in to bounded, per-org alert suppression tied to deployment state.

**Independent test** — Seed a source with two authorized targets, start a deployment, verify matching and nonmatching alerts in both orgs, repeat the start, finish or fail it, and check native expiry when completion is omitted. Verify silence origin links.

### Tests

- [X] T030 [P] [US3] Add deterministic clock and SQL matrix cases in `pkg/services/changeevents/windows_integration_test.go` for start, repeat start, terminal and natural expiry, absent window, missing IDs or matchers, acceptance ordering, target isolation and crash recovery.
- [X] T031 [P] [US3] Exercise matching and nonmatching alerts and the silence origin link in `e2e-playwright/change-events/deploy-silences.spec.ts`.

### Implementation

- [X] T032 [P] [US3] Persist and reconcile per-key desired state and ordering in `pkg/services/changeevents/windows.go` and `pkg/services/sqlstore/migrations/change_events_windows.go`. Apply [data-model.md](data-model.md) to `Deploy window.target org`, `Deploy window.source UID`, `Deploy window.deployment ID`, `Deploy window.desired expiry`, `Deploy window.desired state`, `Deploy window.origin event UID`, `Deploy window.accepted sequence`, `Deploy window.version`, and `Deploy window.Alertmanager ID`. Consume terminal events without existing windows and preserve watermarks across retries.
- [X] T033 [P] [US3] Implement an org-scoped Alertmanager adapter and typed source/deployment/change origin in `pkg/services/ngalert/notifier/change_events.go` and `pkg/services/ngalert/models/change_events.go`. Reconcile ambiguous operations using a stable operation identifier, capture returned IDs after updates and include a readable silence comment.
- [X] T034 [US3] Register the window migration in `pkg/services/sqlstore/migrations/migrations.go` and connect the adapter and worker in `pkg/server/wire.go` and `pkg/services/changeevents/worker.go`. Process window operations independently of enrichment and regenerate Wire.
- [X] T035 [P] [US3] Add opt-in and duration controls in `public/app/features/change-events/DeployWindowSettings.tsx` and expose them in source setup.
- [X] T036 [US3] Display the typed origin in the existing silence metadata UI with a validated local link to shared details in `public/app/features/alerting/unified/components/silences/ChangeEventOrigin.tsx`.

## Phase 6 — US4 Manage shared sources safely (P2)

**Goal** — Manage authorized fan-out, credential rotation, disablement and recoverable deletion across clients.

**Independent test** — Add a second org, remove the creator's membership and verify identical labels still arrive. Rotate and test both signing slots across the overlap boundary. Verify Gone after disable, delivery continuity during active-source deletion, and restoration of original credentials, settings and retained history.

### Tests

- [X] T037 [P] [US4] Cover destination, update, lifecycle, rotate and owner raw/replay contracts in `pkg/api/change_events_lifecycle_test.go`, including denial to destination readers, exact bytes, no-store, and sanitized replay metadata.
- [X] T038 [P] [US4] Cover rotation boundaries, capability revocation, concurrent version/quota changes, creator departure, disable during recovery, purge and projection retention in `pkg/services/changeevents/lifecycle_integration_test.go`.
- [X] T039 [P] [US4] Cover explicit declarative transitions, repeated apply, omission of credentials and files removed from configuration in `pkg/services/provisioning/changeevents/change_events_test.go`.
- [X] T040 [P] [US4] Cover the destination picker, Recently deleted, restore/disable actions, rotation and credential-placeholder replay in `public/app/features/change-events/SourceManagement.test.tsx`.

### Implementation

- [X] T041 [P] [US4] Implement source updates with expected version, membership-filtered destination discovery and cross-org authorization on save in `pkg/services/changeevents/source_updates.go` (FR-012). Authorized fan-out remains independent of creator membership.
- [X] T042 [P] [US4] Implement enable, disable, soft delete, restore, purge and credential rotation in `pkg/services/changeevents/lifecycle.go` using the source concurrency and credential rules in `data-model.md`. Preserve active or disabled state through deletion and restore and free quota at purge (FR-004, FR-013).
- [X] T043 [P] [US4] Implement owner-writer raw inspection and history cleanup in `pkg/services/changeevents/raw_delivery.go` and `pkg/services/changeevents/retention.go`. Require a retained owner projection and a manageable source. Keep linked data while annotations survive or work remains, return exact bytes with sanitized replay metadata, and exclude raw data from normal readers.
- [X] T044 [US4] Register lifecycle, update, destinations, rotate and raw inspection handlers in `pkg/api/change_events_management.go` and `pkg/api/api.go`. Add actor-aware Enterprise audit integration in `pkg/services/changeevents/audit.go` for create, update, delete, restore and rotate, and schedule retention in `pkg/services/changeevents/worker.go`.
- [X] T045 [P] [US4] Implement flag-gated versioned file reconciliation in `pkg/services/provisioning/changeevents/change_events.go` and `pkg/services/provisioning/provisioning.go`. Reuse shared lifecycle rules, provisioning values interpolation, owner org and UID, and explicit desired state with omitted secrets preserved.
- [ ] T046 [P] [US4] Implement the provider resource and acceptance suite in the separate Terraform provider checkout at proposed paths `internal/resources/resource_change_event_source.go` and `internal/resources/resource_change_event_source_test.go`. Use the documented org/UID import, explicit restore and lifecycle transitions, read-only refresh and write-only secrets where supported. Coordinate the matching provider release.
- [X] T047 [P] [US4] Implement admin source listing/editing, lifecycle actions, rotation, and owner raw JSON/replay in `public/app/features/change-events/SourceManagement.tsx` and `public/app/features/change-events/RawDelivery.tsx`. Include authorized destination eligibility and reconstruct replay from exact bytes with credential environment placeholders and fresh Generic signatures.

## Phase 7 — Polish and cross-cutting concerns

- [X] T048 [P] Implement bounded delivery/enrichment counters, oldest pending work age and open windows in `pkg/services/changeevents/metrics.go`. Follow `contribute/backend/instrumentation.md`, register once and record credential-free source, format and outcome logs through `pkg/services/changeevents/delivery.go` (FR-016).
- [X] T049 [P] Report source counts by org and type through `pkg/registry/usagestatssvcs/change_events.go` and instrument dashboard adoption and drawer opens via existing interaction reporting in `public/app/features/change-events/analytics.ts`.
- [X] T050 [P] Document native setup, Generic signing, proxy capability redaction, provisioning, Terraform, and migration from CI-built annotation markers in `docs/sources/administration/change-events/index.md`. Follow `docs/AGENTS.md`.
- [ ] T051 Run and record the [quickstart](quickstart.md) validation in `specs/001-change-events/quickstart.md`, including both flag states, SQL matrix, browser journeys and provider convergence. At 50 deliveries/s per instance verify the SC-001 p99 acknowledgment and visibility thresholds and crash recovery. Gate public preview on SC-003.
- [ ] T052 Record preview first-attempt onboarding results against SC-002 and GA source adoption, comparable support ticket volume and IRM incident drawer opens against SC-004 in `specs/001-change-events/quickstart.md`. Coordinate the 14.0 default-on change and regenerate flag artifacts from `pkg/services/featuremgmt/registry.go` for that release.

## Dependencies and execution order

Setup → Foundation → US1. US2 and the backend of US3 build on US1 projection and source snapshots. US3 silence-origin UI also needs US2 shared details. US4 builds on US1 acceptance and projection, and its history cleanup and replay UI integrate with US2 retained context. US3's two-org validation can use an authorized fixture before US4 destination management ships. Polish follows the relevant story dependencies, and final release verification follows all stories.

Within a story, write the specified regression tests before implementing the behavior. Apply migration registration and shared API/worker changes in dependency order. Ship backend changes before the frontend against the documented contract in separate PRs. Follow the scoped alerting instructions for alerting UI and the repository frontend and panel testing conventions.

### Parallel examples

- **US1** — Run T007–T010 together, then work on T011 and T012 concurrently.
- **US2** — Run T018–T021 together. T022–T024 can proceed independently, and T027–T029 can proceed together after T026.
- **US3** — Run T030 and T031 together. T032, T033 and T035 can proceed concurrently before wiring and silence UI integration.
- **US4** — Run T037–T040 together, then T041–T043. Once T044 is complete, implement the provisioning, provider and administration clients concurrently in T045–T047.

## Implementation strategy

The MVP is Phase 1 through Phase 3. Validate source setup and all four formats against the same source, including annotation persistence and ignored deliveries. Add investigation next, then bounded silences and advanced source management. Keep the preview flag off by default until the scheduled GA change.

The plan identifies the provider as a separate release and supplies no provider file layout. T046 uses proposed provider-relative paths, to be confirmed against the provider checkout during implementation.
