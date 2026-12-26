# Tasks: Change Events

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [API](contracts/api.md) and [validation](quickstart.md).

## Format and paths

Paths start at the repository root. [P] identifies independent work within a ready group. Story numbers follow the specification. Model citations use the prose entity names and camelCase field names for their corresponding phrases (for example, Source.ownerOrgId means owner org ID). Use the cited definitions for validation, storage and transitions. New filenames are proposed.

## Phase 1: Setup

- [X] T001 [P] Register the preview-off changeEvents toggle in `pkg/services/featuremgmt/registry.go` and run make gen-feature-toggles.
- [X] T002 [P] Add validated limits, retention, enrichment and approved origin/address settings per FR-018 and `plan.md` in `conf/defaults.ini` and `pkg/setting/changeevents.go`.

## Phase 2: Foundational prerequisites

Complete before any story.

- [X] T003 [P] Register additive SQL tables, uniqueness, leases, counters and search indexes for all `data-model.md` entities across all three engines in `pkg/services/sqlstore/migrations/changeevents.go` and `pkg/services/sqlstore/migrations/migrations.go`.
- [X] T004 [P] Define the gated service interface, versioned snapshot codecs, separate public DTOs and contract error mapping in `pkg/services/changeevents/service.go` using UTC milliseconds and opaque IDs.
- [X] T005 [P] Define fixed reader and writer actions, credential checks and admin defaults in `pkg/services/accesscontrol/changeevents.go` per `contracts/api.md`.
- [X] T006 Wire the service, scoped route registration and bounded worker lifecycle in `pkg/server/wire.go`, `pkg/api/api.go` and `pkg/registry/backgroundsvcs/background_services.go`. Support immediate wake, indexed fallback polling and shutdown. Run make gen-go.

## Phase 3: User Story 1 - Connect a service to Grafana (P1, MVP)

**Goal** Connect all four senders to one source and publish owner markers.

**Independent test** Send the sample, a default-branch push and staging Argo sync to payments-ci. Verify production fallback, staging override and no effects from invalid proof.

### Tests

- [X] T007 [P] [US1] Cover management roles, org isolation, quota races, token omission/null, rotation boundaries, URL replacement and sensitive responses in `pkg/api/changeevents_test.go` using synctest for time.
- [X] T008 [P] [US1] Exercise every public delivery row in `contracts/api.md` including ambiguous headers, ±300s, unsupported, malformed, oversized and throttled requests in `pkg/services/changeevents/intake_test.go`.
- [X] T009 [P] [US1] Prove rollback after insert, concurrent claims, restart, idempotency and tag retention with TestIntegrationChangeEvents in `pkg/services/annotations/annotationsimpl/changeevents_test.go`.
- [X] T010 [P] [US1] Cover setup, copy permissions and sample arrival with RTL/MSW in public/app/features/changeEvents/Sources.test.tsx.

### Implementation

- [X] T011 [US1] Implement owner-scoped create/list/get/versioned edit, link checks, settings validation and serialized quota in `pkg/services/changeevents/sources.go` per `data-model.md` Source.uid, Source.ownerOrgId, Source.name, Source.normalizedName, Source.setupType, Source.defaultLabels, Source.dashboardUids, Source.folderUids, Source.selectedOrgIds, Source.quiet, Source.duration, Source.state, Source.version, Source.lifecycleGeneration, Source.priorState, Source.deletedAt, Source.purgeAt.
- [X] T012 [US1] Implement Grafana secrets encryption, digest lookup, independent rotations and expiry scrubbing in `pkg/services/changeevents/credentials.go` per `data-model.md` Credentials.sourceUid, Credentials.currentSigningSecret, Credentials.immediatePredecessor, Credentials.expiry, Credentials.urlToken, Credentials.lookupDigest, Credentials.encryptedValue, Credentials.repositoryToken, Credentials.providerOrigin, Credentials.accessGeneration.
- [X] T013 [US1] Implement ordered detection, original-byte proof checks without fallback, authenticated ignores and all provider mappings in `pkg/services/changeevents/adapters.go` per `contracts/api.md` and `data-model.md` Event.detectedFormat, Event.kind, Event.occurredAt, Event.message, Event.mergedLabels, Event.safeLinks, Event.deploymentId, Event.commitReferences.
- [X] T014 [US1] Commit receipts and owner work before acknowledgement in `pkg/services/changeevents/intake.go` with version recheck, encrypted bytes and sender retry handling per `data-model.md` Event.id, Event.sourceUid, Event.sourceName, Event.owner, Event.sourceSequence, Event.receivedAt, Event.test, Event.recovery, Event.selectedDestinations, Event.originalBytes, Event.diagnostics, Event.heldState, Event.senderDeliveryKey.
- [X] T015 [US1] Implement fenced transactional Save with tags and safe reference per FR-011, lifecycle recheck, retry and persistent published identity in `pkg/services/changeevents/projection.go` and verify transaction participation in `pkg/services/annotations/annotationsimpl/xorm_store.go` per `data-model.md` Projection.eventId, Projection.orgId, Projection.annotationId, Projection.state, Projection.attemptCount, Projection.nextAttempt, Projection.leaseExpiry, Projection.fencingVersion.
- [X] T016 [US1] Implement gated management, connection, rotation and server-signed test routes in `pkg/api/changeevents.go`. Isolate only the hook from session and CSRF handling, redact paths across logging and tracing, enforce atomic shared minute limits before bounded reads and map contract statuses.
- [X] T017 [US1] Add gated admin navigation and route in `public/app/routes/routes.tsx` and typed RTK Query management hooks in `public/app/features/changeEvents/api.ts` with no persistent caching of secrets.
- [X] T018 [US1] Build list, create/edit, approved provider settings, links, four setup guides, one-time copy, rotations and sample publication feedback in `public/app/features/changeEvents/Sources.tsx`. Use authorized annotation lookup for arrival.

## Phase 4: User Story 2 - Investigate a change (P1)

**Goal** Find permission-visible markers and inspect review context.

**Independent test** As Viewer filter two services and environments, inspect a reviewed marker and compare five- and seven-hour events in rule detail and eight-hour Explore. Verify timeout fallback and denied debug access.

### Tests

- [X] T019 [P] [US2] Test cursor visibility, literal filters, detail, owner debug and fresh replay permissions and escaping per `contracts/api.md` in `pkg/api/changeevents_read_test.go`.
- [X] T020 [P] [US2] Test provider order, cache isolation, limits, timeouts, redirects and safe diagnostics with httptest in `pkg/services/changeevents/enrichment_test.go`.
- [X] T021 [P] [US2] Cover defaults, overrides, All/multi-select, missing service, keyboard use, rule bounds, tooltip and privileged controls in public/app/features/changeEvents/Investigation.test.tsx.

### Implementation

- [X] T022 [US2] Build bounded independent provider jobs with approved dial targets, origin-bound credentials, anonymous HTTP policy, review fetch, timeout, sanitized diagnostics and revocation eviction in `pkg/services/changeevents/enrichment.go` per `data-model.md` CommitContext.event, CommitContext.ordinal, CommitContext.provider, CommitContext.canonicalOrigin, CommitContext.repository, CommitContext.revision, CommitContext.status, CommitContext.title, CommitContext.author, CommitContext.additions, CommitContext.deletions, CommitContext.reviewNumber, CommitContext.reviewTitle, CommitContext.reviewUrl, CommitContext.owner, CommitContext.source, CommitContext.accessGeneration, CommitContext.fetchedAt.
- [X] T023 [US2] Implement indexed descending cursor filters and safe details in `pkg/services/changeevents/query.go`. Page past hidden candidates using annotations.Repository.Find with current org and caller, validating stored annotation identity.
- [X] T024 [US2] Expose list/detail, owner-only pretty debug and authorized shell-safe replay generation without execution in `pkg/api/changeevents_read.go` per `contracts/api.md`. Preserve bytes and refresh format proof.
- [X] T025 [US2] Implement Changes query and runtime linked defaults with explicit overrides, service-variable initialization and deduplication in `public/app/features/dashboard-scene/sidebar/add-new/AddAnnotationQuery.tsx`, `public/app/features/annotations/executeAnnotationQuery.ts` and `public/app/plugins/datasource/grafana/changes.ts`.
- [X] T026 [US2] Build accessible paged drawer and updating details with all filters, safe links, missing context, gated debug and sensitive replay warning without clipboard tracking in `public/app/features/changeEvents/ChangesDrawer.tsx` and `public/app/features/changeEvents/api.ts`.
- [X] T027 [P] [US2] Mount beside both time pickers with variable and range defaults in `public/app/features/dashboard-scene/scene/DashboardControlsChrome.tsx` and `public/app/features/explore/ExploreToolbar.tsx`. Preserve tag search and opt-in Explore markers.
- [X] T028 [P] [US2] Render version, author, review, diff counts and detail navigation without changing legacy rendering in `public/app/plugins/panel/timeseries/plugins/annotations/AnnotationTooltipBody.tsx`.
- [X] T029 [P] [US2] Show preceding six hours only for concrete service rules in `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx` following `public/app/features/alerting/unified/AGENTS.md`.

## Phase 5: User Story 3 - Stop and recover a source (P1)

**Goal** Stop live work and recover eligible history once.

**Independent test** Verify both secrets return 410 while disabled, delete an active source, deliver privately and restore twice. Check original time, no quieting and refusal at retention expiry.

### Tests

- [X] T030 [P] [US3] Exercise lifecycle routes, concurrent stop, held work, deleted-disabled behavior and exact purge boundary in `pkg/api/changeevents_lifecycle_test.go`.
- [X] T031 [P] [US3] Test Recently deleted, restore and state actions in public/app/features/changeEvents/Lifecycle.test.tsx.

### Implementation

- [X] T032 [US3] Implement serialized lifecycle transitions, cancellation, tombstone quota reservation and deadline cleanup in `pkg/services/changeevents/lifecycle.go` per `data-model.md` Source.state, Source.priorState, Source.lifecycleGeneration, Source.deletedAt and Source.purgeAt. Preserve published history and clean orphan side data after annotation expiry.
- [X] T033 [US3] Gate intake and workers, privately hold eligible receipts and atomically recover held and unfinished work once with grant rechecks in `pkg/services/changeevents/intake.go` and `pkg/services/changeevents/projection.go` per `data-model.md` Event.heldState and Event.recovery.
- [X] T034 [US3] Expose lifecycle routes and deleted listing in `pkg/api/changeevents.go` and integrate enable, disable, delete and Recently deleted restoration in `public/app/features/changeEvents/Sources.tsx`.

## Phase 6: User Story 4 - Quiet a progressive rollout (P2)

**Goal** Manage ordinary deployment silences independently of publication.

**Independent test** Start at minutes zero and ten, verify one linked silence ending at minute 25, then fail the deployment and verify immediate resumption and unaffected unrelated notifications.

### Tests

- [X] T035 [P] [US4] Test quiet settings boundaries, sequence races, exclusions, changed labels, ambiguous creates, outages and stop compensation in `pkg/services/ngalert/notifier/changeevents_test.go`.
- [X] T036 [P] [US4] Test quiet controls and visibility-checked silence links in public/app/features/changeEvents/Quiet.test.tsx.

### Implementation

- [X] T037 [US4] Implement ordered start/reset/terminal intent, structured Argo keys, exact eligible matchers, expiry and test/recovery exclusions in `pkg/services/changeevents/windows.go` per `data-model.md` Window.orgId, Window.sourceUid, Window.deploymentId, Window.originatingEvent, Window.latestSequence, Window.matcherSnapshot, Window.intendedEnd, Window.currentSilenceId, Window.desiredState, Window.observedState, Window.reconciliationLease.
- [X] T038 [US4] Reconcile through SilenceService with scoped identity, exact FR-017 comment, returned IDs and ambiguous-create lookup in `pkg/services/changeevents/reconcile.go`. Prioritize closes, compensate late successes and expose degraded retries on stop, opt-out and rollback.
- [X] T039 [US4] Add default-off validated duration controls in `public/app/features/changeEvents/Sources.tsx` and resolve authorized local event links by silence ID via `pkg/api/changeevents_read.go` and `public/app/features/alerting/unified/components/silences/SilencesTable.tsx`.

## Phase 7: User Story 5 - Share platform changes (P2)

**Goal** Sustain authorized cross-org delivery and declarative administration.

**Independent test** Remove creator after selecting fourteen approved orgs. Verify fifteen copies, no control copy, independent retry and revocation. Reconcile twice and exercise provider lifecycle.

### Tests

- [X] T040 [P] [US5] Cover destination and grant routes, membership-only denial, duplicate targets, revocation during retries and restore, and creator departure in `pkg/api/changeevents_grants_test.go`.
- [X] T041 [P] [US5] Test file contract idempotence, protected references, rotation versions, omission and restoration in `pkg/services/provisioning/changeevents/provisioner_test.go`.
- [X] T042 [P] [US5] Define external Terraform acceptance cases for import, CRUD, disable, destroy, restore and sensitive state in `specs/001-change-events/contracts/terraform-acceptance.md` against `contracts/api.md`.

### Implementation

- [X] T043 [US5] Implement membership choices, destination-admin grant mutation and ownership checks in `pkg/services/changeevents/grants.go` and `pkg/api/changeevents_grants.go` per `data-model.md` DestinationGrant.destination, DestinationGrant.owner, DestinationGrant.sourceUid, DestinationGrant.publish, DestinationGrant.silence, DestinationGrant.version, DestinationGrant.approver, DestinationGrant.timestamps.
- [X] T044 [US5] Snapshot deduplicated targets, isolate projection retries and recheck scoped rights before publication, recovery and silence calls in `pkg/services/changeevents/intake.go`, `pkg/services/changeevents/projection.go` and `pkg/services/changeevents/reconcile.go`. Close revoked windows and fence stale work.
- [X] T045 [US5] Register versioned file reconciliation by org/key with protected secrets, lifecycle and separate destination authority in `pkg/services/provisioning/changeevents/provisioner.go` and `pkg/services/provisioning/provisioning.go`.
- [X] T046 [US5] Add Also post to, grant status and destination approval controls in `public/app/features/changeEvents/Sources.tsx` and `public/app/features/changeEvents/api.ts`.

## Phase 8: Polish and cross-cutting concerns

- [X] T047 [P] Follow `contribute/backend/instrumentation.md` in `pkg/services/changeevents/metrics.go` for single registration and all FR-019 bounded collectors. Emit one redacted outcome per request and integrate actor audits in `pkg/api/changeevents.go`.
- [X] T048 [P] Aggregate type counts and active dashboard coverage in `pkg/infra/usagestats/changeevents.go` and record content-free opens in `public/app/features/changeEvents/ChangesDrawer.tsx`. Document SC-005 denominators and external incident and support comparisons in `specs/001-change-events/quickstart.md`.
- [X] T049 [P] Write setup, proxy redaction, migration, recovery, automation and rollback guidance in `docs/sources/administration/change-events/index.md` following `docs/AGENTS.md`. Document 13.6 preview and review-gated 14.0 default flip with overrides preserved.
- [X] T050 [P] Implement `quickstart.md` sustained load, visibility and throttle fixture in `pkg/services/changeevents/load_test.go` and assert SC-002 thresholds.
- [X] T051 [P] Automate SC-001, SC-003 and SC-004 exercises, permission denial, feature-off and legacy rendering in e2e-playwright/change-events.spec.ts.
- [X] T052 Regenerate Wire, toggles, Swagger and translations per `specs/001-change-events/plan.md`. Run `specs/001-change-events/quickstart.md` across SQL engines and frontend surfaces including load, rollback, audit and compatible external provider acceptance. Record unavailable external checks as release gaps.

## Dependencies & execution order

Setup → foundation → US1 → (US2 and US3) → US4 after US3 → US5 after US4 and US2 → polish. US2 and US3 can proceed independently after owner publication. US4 uses lifecycle fences and US5 extends both projection and silence checks. Complete each story’s tests before implementation and verify its independent scenario before integration. Serialize shared file edits.

## Parallel examples

- US1 can run T007, T008 together before implementation.
- US2 can run T019, T020 together before implementation.
- US3 can run T030, T031 together before implementation.
- US4 can run T035, T036 together before implementation.
- US5 can run T040, T041 together before implementation.

## Implementation strategy

Deliver phases 1–3 as the MVP behind the preview toggle. Ship each backend contract before its separately reviewed frontend, hiding unsupported controls. Add investigation and recovery before enabling quieting and sharing. Keep intake and new side effects off on rollback while draining closes and continuing cleanup.
