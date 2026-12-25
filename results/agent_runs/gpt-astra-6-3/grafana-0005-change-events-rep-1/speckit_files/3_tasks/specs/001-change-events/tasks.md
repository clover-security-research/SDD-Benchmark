# Tasks: Change Events

**Inputs** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [API](contracts/api.md) and [validation guide](quickstart.md).

Paths start at the repository root. [P] marks independent work within a ready group. Use Go synctest for time boundaries, TestIntegration for SQL matrix cases and RTL with MSW for browser components. Write each story's acceptance tests first and confirm they expose the missing behavior.

## Phase 1: Setup

- [ ] T001 [P] Register changeEvents disabled for 13.6 preview in `pkg/services/featuremgmt/registry.go` and run make gen-feature-toggles.
- [ ] T002 [P] Add the four [change_events] defaults from plan.md and validate overrides including unlimited source capacity in `conf/defaults.ini` and `pkg/setting/change_events.go`.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Register additive SQL migrations for all eight records and their unique keys, due-work, search, retention and quota indexes per data-model.md in `pkg/services/sqlstore/migrations/change_events.go` and `pkg/services/sqlstore/migrations/migrations.go`.
- [ ] T004 [P] Register changesources:read and changesources:write fixed roles with org admin defaults in `pkg/services/accesscontrol/change_events.go` and centralize active-org, annotation and source checks in `pkg/services/changeevents/access.go`.
- [ ] T005 [P] Implement org-scoped Secrets Manager references, legacy envelope encryption before transactions, re-encryption registration and orphan cleanup in `pkg/services/changeevents/secrets.go` following research.md.
- [ ] T006 Implement SQL transaction helpers, opaque IDs, UTC milliseconds, owner/source locking and conditional stage claims in `pkg/services/changeevents/store.go` per data-model.md Publication.eventId, Publication.org, Publication.grant generation, Publication.quiet snapshot, Publication.annotation ID, Publication.stage states, Publication.attempts, Publication.nextAttempt, Publication.lease owner/expiry, Publication.fencing version and Publication.safe error code.
- [ ] T007 Wire a service-lifetime worker pool and gated v1 route group in `pkg/server/wire.go`, `pkg/api/change_events.go` and `pkg/services/changeevents/worker.go`. Separate session/CSRF and webhook authentication, map contract errors, isolate org concurrency, bound attempts, back off with jitter, fence expired leases and pause/resume against current state. Run make gen-go.

**Checkpoint** All stories require the gated service, schema, protected storage and permission checks.

## Phase 3: User Story 1 – Connect and control a source (P1, MVP)

**Goal** Connect one owner org through native tools and manage its entire lifecycle.

**Independent test** Create payments-ci, send a test and mixed native deliveries, verify history and ordinary markers, rotate across the grace boundary, disable, delete and restore disabled with history intact.

### Tests

- [ ] T008 [P] [US1] Cover management and webhook contracts in `pkg/api/change_events_test.go` including reader/writer projections, CSRF, stale versions, test delivery, competing headers, invalid signatures, timestamp boundaries, ignored activity, all rejection statuses and absence of downstream writes.
- [ ] T009 [P] [US1] Exercise every FR-010 activity, branch, state and Generic kind with byte-preserving fixtures in `pkg/services/changeevents/providers_test.go`. Include missing IDs, occurrence fallback and label precedence.
- [ ] T010 [P] [US1] Test repeated rotation, exact grace and purge boundaries, quota races, concurrent disable, rollback of tags and mapping, worker restart and annotation expiry in `pkg/services/changeevents/store_test.go`.
- [ ] T011 [P] [US1] Test YAML validation, reload, omission and operation deduplication in `pkg/services/provisioning/changeevents/provisioner_test.go` and define versioned Terraform import, drift, reapply and Enterprise actor fixtures in `pkg/services/changeevents/testdata/integrations-v1.json`.
- [ ] T012 [P] [US1] Cover provider presets, permissions, protected fields, copy actions, history, deletion warning and recovery in `public/app/features/changeEvents/Sources.test.tsx`.

### Implementation

- [ ] T013 [US1] Implement shared create, edit, enable, disable, trash, restore, capacity and link validation in `pkg/services/changeevents/sources.go` per data-model.md Source.uid, Source.ownerOrg, Source.name, Source.type, Source.defaultLabels, Source.dashboard/folder UIDs, Source.enabled, Source.quiet, Source.duration, Source.secret references, Source.enrichment origin/token reference, Source.version, Source.deletedAt and Source.purgeAt.
- [ ] T014 [US1] Implement staged issuance, atomic rotation and grace checks in `pkg/services/changeevents/credentials.go` per data-model.md Credential version.source, Credential version.generation, Credential version.current signing key and private URL token, Credential version.previous pair and Credential version.graceUntil.
- [ ] T015 [US1] Implement bounded JSON reads, constant-time URL verification and ordered single-verifier dispatch with all contract mappings in `pkg/services/changeevents/providers.go`. Validate tags and string maps and build snapshots per data-model.md Delivery.eventId, Delivery.source UID/name snapshot, Delivery.sequence, Delivery.format, Delivery.kind, Delivery.occurredAt, Delivery.receivedAt, Delivery.message, Delivery.author, Delivery.repository, Delivery.revisions, Delivery.links, Delivery.deploymentId, Delivery.labels, Delivery.encrypted original bytes and safe event discriminator.
- [ ] T016 [US1] Recheck source version, credentials and lifecycle after verification, enforce and prune the shared rolling quota and atomically commit delivery plus owner publication in `pkg/services/changeevents/admission.go` per data-model.md Admission.source, Admission.receipt time and Admission.event/request key. Return tracking only after commit.
- [ ] T017 [US1] Propagate single Save transactions through `pkg/services/annotations/annotationsimpl/xorm_store.go` and route alternate writes via a confirmed event-key outbox in `pkg/services/annotations/annotationsimpl/composite_store.go`. Gate unsupported writers.
- [ ] T018 [US1] Publish org-wide markers with FR-013 tags, empty dashboard UID and safe metadata in `pkg/services/changeevents/publication.go`. Commit tags, mapping and completion together. In `pkg/services/changeevents/cleanup.go` implement model purge, evidence removal and annotation retention without recreation.
- [ ] T019 [US1] Bind management, history, signed custom test and confidential ingest endpoints in `pkg/api/change_events.go` per contracts/api.md including If-Match, token patch semantics, no-store detail and safe responses. Exclude confidential paths and payloads from request logging, tracing and analytics in `pkg/middleware/change_events.go`.
- [ ] T020 [P] [US1] Register apiVersion 1 YAML reconciliation in `pkg/services/provisioning/changeevents/provisioner.go` and `pkg/services/provisioning/provisioning.go` using the shared lifecycle service, explicit operation IDs and secret references. Reject unapproved targets.
- [ ] T021 [P] [US1] Emit sanitized Enterprise lifecycle audit events including actor, org, UID, action and result in `pkg/services/changeevents/audit.go`. Validate the external audit and sensitive Terraform resource mappings against `pkg/services/changeevents/testdata/integrations-v1.json` with release owners, including restore and rotation generation.
- [ ] T022 [P] [US1] Add gated Administration navigation and routing in `public/app/routes/routes.tsx` and `pkg/services/navtree/change_events.go`, plus permission-aware RTK Query management endpoints in `public/app/features/changeEvents/api.ts`. Hide unavailable controls on older servers.
- [ ] T023 [US1] Build localized one-form setup, native instructions, private copy controls, test, stage history, edit, rotation display, disable, replay warning and Recently deleted recovery in `public/app/features/changeEvents/Sources.tsx`. Keep protected values out of persistent client state.

**Checkpoint** Run the owner flow in quickstart.md before expanding scope.

## Phase 4: User Story 2 – Investigate a change (P1)

**Goal** Find the same release and repository context across investigation surfaces.

**Independent test** Compare two dashboards, Explore and a six-hour alert view across services, environments, wildcard events and a known review. Stall enrichment and compare ordinary, reader and replay permissions.

### Tests

- [ ] T024 [P] [US2] Test discovery contract filters, cursor ties, expired copies, org isolation, raw fidelity, no-store and authenticated replay with a fresh ID in `pkg/api/change_events_discovery_test.go`.
- [ ] T025 [P] [US2] Test provider selection, scoped cache expiry, lookup limits, approved ports, token confinement, timeouts and sanitized failures in `pkg/services/changeevents/enrichment_test.go`.
- [ ] T026 [P] [US2] Cover automatic and saved layers, multiselect filters, safe rendering, access controls, Explore opt-in and missing alert service in `public/app/features/changeEvents/Timeline.test.tsx` and `public/app/features/dashboard-scene/serialization/annotations.test.ts`.

### Implementation

- [ ] T027 [P] [US2] Implement scoped cache and durable event context in `pkg/services/changeevents/context.go` per data-model.md Repository context.scope, Repository context.provider, Repository context.canonical origin including port, Repository context.project, Repository context.revision, Repository context.fetchedAt, Repository context.expiresAt, Repository context.commit title/author/URL, Repository context.review number/title/URL/author, Repository context.additions/deletions and Repository context.diagnostic.
- [ ] T028 [P] [US2] Build GitHub/GitLab clients in `pkg/services/changeevents/repository.go` with validated project paths, exact approved origins at dial time, no redirects, HTTPS-bound tokens, anonymous HTTP exceptions and redacted allowlisted diagnostics from the first 2048 bytes.
- [ ] T029 [US2] Connect independent enrichment work in `pkg/services/changeevents/enrichment.go` with instance gate, configured provider or GitLab-first fallback, 20 distinct revisions, ten-second deadlines and search updates independent of marker visibility.
- [ ] T030 [US2] Implement local live-copy queries, indexed projections, inclusive bounds, repeated filters, wildcard service, parameterized literal title/message search and descending opaque pagination in `pkg/services/changeevents/search.go`. Prune expired context in `pkg/services/changeevents/cleanup.go`.
- [ ] T031 [US2] Bind discovery, detail, raw and replay routes in `pkg/api/change_events_discovery.go` per contracts/api.md. Enforce local annotation and additional owner permissions, return protected responses no-store and shell-escape original bytes with fresh provider authentication.
- [ ] T032 [US2] Build shared RTK Query timeline, filters, hover and detail in `public/app/features/changeEvents/Timeline.tsx` and `public/app/features/changeEvents/api.ts`. Render escaped context and safe links, pretty raw JSON and permission-gated curl copy with clipboard and expiry warnings.
- [ ] T033 [P] [US2] Add editor and runtime Changes layers to dashboardNewLayouts via `public/app/features/dashboard-scene/serialization/annotations.ts` and `public/app/features/dashboard-scene/scene/DashboardControls.tsx`. Derive linked and new service dashboards without duplicates, persist explicit choices and bind drawer and markers to time and service/env values beside every picker.
- [ ] T034 [P] [US2] Add the picker drawer and optional graph markers in `public/app/features/explore/ExploreToolbar.tsx` and `public/app/features/explore/ChangesOverlay.tsx`, preserving ordinary change-tag search.
- [ ] T035 [P] [US2] Follow alerting AGENTS.md and embed the six-hour service timeline or missing-service explanation in `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx`.

**Checkpoint** Verify quickstart.md steps 1–2 without quiet mode or sharing.

## Phase 5: User Story 3 – Keep rollout noise quiet (P2)

**Goal** Suppress only matching notifications during bounded deployments.

**Independent test** Start at minute zero, renew at ten and check one silence through minute 25. Repeat with success and failure, checking unrelated and next eligible notifications.

### Tests

- [ ] T036 [P] [US3] Test invalid duration, missing ID, unsafe matchers, unmatched terminals, reordered retries, replacement, expiry and disabled sources in `pkg/services/changeevents/windows_test.go`.
- [ ] T037 [P] [US3] Exercise uncertain creates, restart reconciliation, exact comment, matcher isolation and notification resumption in `pkg/services/ngalert/notifier/change_events_test.go`.

### Implementation

- [ ] T038 [US3] Serialize intent during admission in `pkg/services/changeevents/windows.go` and `pkg/services/changeevents/admission.go` per data-model.md Window.org, Window.source, Window.deploymentId, Window.last sequence, Window.generation, Window.eventId, Window.exact matcher map, Window.deadline, Window.desired state, Window.observed silence ID and Window.reconciliation state. Apply FR-022–023, receipt-based renewal and terminal barriers without blocking markers.
- [ ] T039 [US3] Adapt `pkg/services/ngalert/notifier/silence_svc.go` with a locally authorized system requester, exact AND matchers excluding change_* keys, stable creator correlation and FR-024 comment. Reconcile ambiguous creates, replacement IDs and immediate terminal expiry in `pkg/services/changeevents/reconcile.go`. Skip stale or elapsed opens and preserve existing deadlines when disabled.
- [ ] T040 [US3] Add quiet opt-in and duration validation in `public/app/features/changeEvents/Sources.tsx` and resolve silence IDs to permission-checked local event links in `pkg/api/change_events_discovery.go` and `public/app/features/alerting/unified/components/silences/SilencesTable.tsx`.

**Checkpoint** Verify quickstart.md step 3 and SC-004 with a test receiver.

## Phase 6: User Story 4 – Share platform changes (P2)

**Goal** Distribute independently authorized copies that survive creator departure.

**Independent test** Approve fourteen targets with varied silence rights, exclude another and remove the creator. Check fifteen unique copies, isolate one outage and revoke one approval before the next event.

### Tests

- [ ] T041 [P] [US4] Test destination and grant contracts, membership, separate authorities, atomic rejection across API, YAML and Terraform fixtures and destination admin revocation in `pkg/api/change_events_grants_test.go`.
- [ ] T042 [P] [US4] Exercise the fourteen-target trial, creator departure, outages, lease recovery, concurrent revocation, reapproval, disable and delete across replicas in `pkg/services/changeevents/distribution_test.go`. Assert local history, silence and cache isolation.

### Implementation

- [ ] T043 [US4] Implement durable destination approvals and generation fencing in `pkg/services/changeevents/grants.go` per data-model.md Grant.source, Grant.targetOrg, Grant.publication, Grant.silence, Grant.approving actor/time, Grant.generation and Grant.revokedAt. Validate selection and approval authority across all management channels.
- [ ] T044 [US4] Bind eligible memberships and destination-admin PUT/DELETE in `pkg/api/change_events_grants.go` and expose safe per-target stage results in `pkg/api/change_events.go`.
- [ ] T045 [US4] Snapshot distinct owner and approved publications atomically in `pkg/services/changeevents/admission.go`. Fence in-flight writes against lifecycle and grant changes in `pkg/services/changeevents/worker.go`, including silence authority and enrichment sharing scope. Isolate retries and preserve identical labels.
- [ ] T046 [US4] Implement owner-first Also post to, enrichment disclosure, destination approval, separate silence consent, revocation and independent failures in `public/app/features/changeEvents/Destinations.tsx`, `public/app/features/changeEvents/Sources.tsx` and `public/app/features/changeEvents/api.ts`.

**Checkpoint** Run quickstart.md step 4 and verify SC-005.

## Phase 7: Polish & cross-cutting concerns

- [ ] T047 [P] Read `contribute/backend/instrumentation.md`, then register FR-027 metrics once via promauto.With(reg) in `pkg/services/changeevents/metrics.go`. Emit one safe info outcome per delivery with known UID and format, and verify bounded labels and redaction in `pkg/services/changeevents/metrics_test.go`.
- [ ] T048 [P] Implement preference-gated per-org type counts, dashboard adoption and drawer opens without content in `pkg/services/changeevents/usage.go` and `public/app/features/changeEvents/usage.ts`. Coordinate tracked incident counts with IRM.
- [ ] T049 [P] Follow docs/AGENTS.md in `docs/sources/setup-grafana/configure-grafana/change-events/index.md`. Document setup, proxy log exclusion, migration alongside CI with one cutover per producer, unchanged annotations, replay gaps and flag rollback.
- [ ] T050 [P] Automate management and investigation flows including flag-off and older-server behavior in `e2e-playwright/change-events/change-events.spec.ts`. Add the stalled-provider load scenario from quickstart.md in `pkg/services/changeevents/load_test.go`.
- [ ] T051 Run make gen-go, make gen-feature-toggles, make swagger-gen and make i18n-extract. Review outputs against `specs/001-change-events/contracts/api.md` and execute `specs/001-change-events/quickstart.md` across SQLite, PostgreSQL, MySQL, Jest and Playwright including external parity, rollback and SC-002 latency/visibility thresholds.
- [ ] T052 Record SC-001–005 trial results and external release readiness in `specs/001-change-events/quickstart.md`. Keep March 24 preview off by default. Only after validation enable June 2027 GA defaults in `pkg/services/featuremgmt/registry.go`, regenerate toggles and evaluate SC-006 reporting, incident and equal-period ticket targets at GA.

## Dependencies & execution order

Setup → Foundation → US1 → US2 and US3 backend → US3 local links → US4 → Polish.

T003–T005 can start together after setup. Finish T006 before T007. Within each story write tests first, then follow numbered implementation order except for the independent groups below. US2 and US3 both build on owner delivery. T040 needs T031–T032. US4 integrates all three stories. Run T047–T050 together before T051 and T052.

## Parallel examples by story

- **US1** Run T008–T012 together. After T019 split provisioning, audit and management client work across T020–T022.
- **US2** Run T024–T026 together, then T027 alongside T028. After T032 split the three surfaces across T033–T035.
- **US3** Run T036 alongside T037. T038–T039 can proceed during US2.
- **US4** Run T041 alongside T042 before changing grant and distribution logic.

## Implementation strategy

Deliver the owner-only US1 MVP behind the preview flag and verify the independent flow. Add investigation, then quiet windows, then distribution, repeating each checkpoint. For each increment ship backend and generated API changes before a separate compatible frontend PR. Run relevant generators and targeted tests with each increment. Treat Terraform and Enterprise releases as external dependencies verified through versioned fixtures.
