# Tasks: Support Center

Use [plan](plan.md), [specification](spec.md), [research](research.md), [HTTP and UI contract](contracts/support-center.md) and [quickstart](quickstart.md). Paths start at repository root. [P] marks independent work once prerequisites are met. For prose fields in [data-model.md](data-model.md), citations use lower camel case and LoggerOverride denotes “Logger override”. Apply the model's transitions and indexes alongside field definitions.

## Phase 1 — Setup

- [ ] T001 [P] Register supportCenter off for 13.4 nightly in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [ ] T002 [P] Add and validate the plan's support_bundles defaults, switches, limits and publisher settings in conf/defaults.ini and pkg/setting/setting.go while preserving existing keys.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Register additive portable tables and indexes for the durable model records, keeping evidence inside payloads and registry definitions in memory, in pkg/services/sqlstore/migrations/support_center.go and pkg/services/sqlstore/migrations/migrations.go. Verify upgrade and uniqueness in pkg/services/sqlstore/migrations/support_center_test.go.
- [ ] T004 [P] Define immutable actor, organization and instance contexts in pkg/services/supportbundles/interface.go and implement FR-03 fixed grants, separate server eligibility, feature gates and nested ownership checks in pkg/services/supportbundles/supportbundlesimpl/models.go. Cover delegated readers, dual roles, Editors and Viewers in pkg/services/supportbundles/supportbundlesimpl/models_test.go.
- [ ] T005 Implement shared SQL transactions, conditional updates, UTC deadlines, Unix DTO conversion and private chunk staging in pkg/services/supportbundles/supportbundlesimpl/store.go per [data-model.md](data-model.md) (`Bundle.uid`, `Bundle.orgId`, `Bundle.creatorId`, `Bundle.displaySnapshot`, `Bundle.createdAt`, `Bundle.baseExpiry`, `Bundle.collectors`, `Bundle.targetSelection`, `Bundle.runId`, `Bundle.state`, `Bundle.reason`, `Bundle.size`, `Bundle.encrypted`, `Bundle.version`, `Bundle.leaseOwner`, `Bundle.leaseDeadline`, `Bundle.leaseGeneration`) and [data-model.md](data-model.md) (`Payload.bundleUid`, `Payload.generation`, `Payload.ordinal`, `Payload.chunks`). Test stale writers and committed reads in pkg/services/supportbundles/supportbundlesimpl/store_test.go.
- [ ] T006 Wire SQL, secrets, clocks and lifecycle dependencies in pkg/services/supportbundles/supportbundlesimpl/service.go and pkg/server/wire.go, regenerate with make gen-go and preserve legacy dispatch when disabled.

## Phase 3 — US1 Gather evidence for one organization (P1, MVP)

**Goal and independent check** — As admin in A, build with mixed source health and two endpoints, inspect a failure and copy a masked request. Verify a reader can inspect only and B sees no evidence.

### Tests

- [ ] T007 [P] [US1] Cover authenticated organization CRUD, collector and manifest contract responses, CSRF, invalid overrides, foreign IDs, encrypted restrictions and denied instance choices in pkg/services/supportbundles/supportbundlesimpl/api_test.go.
- [ ] T008 [P] [US1] Exercise empty, selected, unsupported and failing checks, proxy redirects, limits, timeout, short logs, tenant markers, recursive masking, truncation and failed publication in pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go.
- [ ] T009 [P] [US1] Cover scope switching, polling, reader controls, inert markup and shell quoting with Testing Library in public/app/features/support-bundles/SupportBundles.test.tsx.

### Implementation

- [ ] T010 [P] [US1] Adapt existing registrations to scoped multi-file producers in pkg/services/supportbundles/bundleregistry/service.go and pkg/services/supportbundles/supportbundlesimpl/collectors.go per [data-model.md](data-model.md) (`Collector.uid`, `Collector.scope`, `Collector.enabled`, `Collector.mandatory`, `Collector.default`, `Collector.displayMetadata`, `Collector.scopedProducer`). Enforce FR-04 choices and defaults before dispatch.
- [ ] T011 [P] [US1] Capture a bounded formatted ring with structured attribution at configured levels in pkg/infra/log/support_ring.go and connect it to pkg/infra/log/log.go. Test snapshots and rollover in pkg/infra/log/support_ring_test.go.
- [ ] T012 [US1] Resolve sources within scope before normal health calls, distinguish omitted and empty selections and bound concurrency in pkg/services/supportbundles/supportbundlesimpl/connectivity.go. Apply FR-06 GET policy including DNS destinations, per-hop checks and cross-origin credential stripping. Produce connectivity/summary.json per [data-model.md](data-model.md) (`Target.kind`, `Target.orgId`, `Target.sourceUid`, `Target.endpointOrdinal`, `Target.safeDisplayAddress`, `Target.outcome`, `Target.httpStatus`, `Target.dnsResult`, `Target.ip`, `Target.elapsedMilliseconds`, `Target.certificateExpiry`, `Target.reason`, `Target.exchangeReferences`).
- [ ] T013 [US1] Capture context-bound transport and httptrace data in pkg/services/supportbundles/supportbundlesimpl/har.go and connect plugin health reporting in pkg/services/supportbundles/supportbundlesimpl/connectivity.go per [data-model.md](data-model.md) (`Exchange.request`, `Exchange.response`, `Exchange.timings`, `Exchange.certificateChain`, `Exchange.omission`, `Exchange.truncation`). Write ordered source and endpoint HAR files per contract, marking opaque checks incomplete.
- [ ] T014 [US1] Apply FR-10 masking across producers, errors and exchanges in pkg/services/supportbundles/supportbundlesimpl/sanitize.go. Include replica identity and only attributable or public log lines in pkg/services/supportbundles/supportbundlesimpl/service_bundle.go. Omit unsafe content, stream tar.gz then optional age and fail closed without plaintext previews.
- [ ] T015 [US1] Persist pending work before dispatch in pkg/services/supportbundles/supportbundlesimpl/service.go, encrypt then clear sensitive inputs, publish fenced results, handle errors and timeouts, purge abandoned chunks and enforce base retention and deletion in pkg/services/supportbundles/supportbundlesimpl/store.go.
- [ ] T016 [US1] Implement safe bounded manifest extraction by opaque ID in pkg/services/supportbundles/supportbundlesimpl/files.go and authenticated organization routes in pkg/services/supportbundles/supportbundlesimpl/api.go with contract status codes, newest-first metadata, collector choices and complete-only attachment streaming.
- [ ] T017 [US1] Gate Administration → Support in pkg/services/navtree/navtreeimpl/admin.go and public/app/routes/routes.tsx. Add DTOs in public/app/types/supportBundles.ts and scope/org/UID-keyed RTK Query polling with identity reset in public/app/features/support-bundles/api.ts.
- [ ] T018 [P] [US1] Build translated list and creation controls in public/app/features/support-bundles/SupportBundles.tsx and public/app/features/support-bundles/SupportBundlesCreate.tsx including FR-01 metadata, required notices, selection, errors, download and delete permissions.
- [ ] T019 [P] [US1] Build reusable translated file, summary and HAR detail views in public/app/features/support-bundles/Evidence.tsx with inert text and sanitized shell-quoted Copy as cURL. Connect to public/app/features/support-bundles/SupportBundles.tsx after T018.

## Phase 4 — US2 Keep instance support available (P1)

**Goal and independent check** — Retain a pre-upgrade URL, submit a collector-only request and verify server-wide listing, instance creation and unchanged download with organization access disabled.

### Tests

- [ ] T020 [P] [US2] Verify legacy API aliases, both server_admin_only modes, toggle rollback, ambiguous UIDs, duplicate source names across organizations and legacy deletion in pkg/services/supportbundles/supportbundlesimpl/legacy_test.go.
- [ ] T021 [P] [US2] Verify server defaults, optional choices and disabled legacy Redux flow in public/app/features/support-bundles/SupportBundlesCreate.test.tsx.

### Implementation

- [ ] T022 [US2] Merge org-zero KV and SQL records for server listing in pkg/services/supportbundles/supportbundlesimpl/store.go, retain legacy attachment and deletion paths, exclude legacy previews and shares and preserve supportbundlestats.
- [ ] T023 [US2] Enumerate organizations explicitly in pkg/services/supportbundles/supportbundlesimpl/collectors.go, qualify selections and namespace evidence with summary references in pkg/services/supportbundles/supportbundlesimpl/service_bundle.go. Preserve existing server collector content subject to masking.
- [ ] T024 [US2] Extend server routes in pkg/services/supportbundles/supportbundlesimpl/api.go for both submission formats and scoped responses. Preserve server navigation in pkg/services/navtree/navtreeimpl/admin.go and aliases in public/app/routes/routes.tsx.
- [ ] T025 [US2] Connect all-organization listing and instance-only creation with FR-04 defaults in public/app/features/support-bundles/SupportBundles.tsx and public/app/features/support-bundles/SupportBundlesCreate.tsx, retaining disabled behavior.

## Phase 5 — US3 Share evidence without an account (P2)

**Goal and independent check** — Race four grants across nodes, preview and download over 25 MB signed out, revoke one grant remotely and verify only the successful download counted and the sibling remains valid.

### Tests

- [ ] T026 [P] [US3] Test create, revoke and public contract routes, indistinguishable denials, encrypted parents, disabled switches, HEAD, partial and aborted transfers in pkg/services/supportbundles/supportbundlesimpl/shared_api_test.go.
- [ ] T027 [P] [US3] Race independent SQL services and exercise retention boundaries, deletion and counts with controlled clocks in pkg/services/supportbundles/supportbundlesimpl/links_test.go.
- [ ] T028 [P] [US3] Verify fragment removal, token isolation, signed-out viewing and one-time disclosure in public/app/features/support-bundles/SharedBundle.test.tsx.

### Implementation

- [ ] T029 [US3] Implement issuance, history and revocation in pkg/services/supportbundles/supportbundlesimpl/links.go per [data-model.md](data-model.md) (`Link.id`, `Link.bundleUid`, `Link.creator`, `Link.label`, `Link.digest`, `Link.createdAt`, `Link.expiresAt`, `Link.revokedAt`, `Link.pendingClaim`, `Link.downloadCount`, `Link.lastDownloadAt`). Serialize limits, claims, deletion and retention via parent versions with conflict retries in pkg/services/supportbundles/supportbundlesimpl/store.go. Tombstone immediately and purge in batches.
- [ ] T030 [US3] Add authenticated link routes in pkg/services/supportbundles/supportbundlesimpl/api.go and public shell and API registration in pkg/api/api.go. In pkg/services/supportbundles/supportbundlesimpl/shared_api.go enforce authoritative per-request checks, redacted header, contract privacy headers, read-only files and atomic full-transfer accounting.
- [ ] T031 [P] [US3] Add translated link history, effective expiry, optional label, revoke and uncached one-time URL display in public/app/features/support-bundles/Links.tsx and public/app/features/support-bundles/SupportBundles.tsx.
- [ ] T032 [P] [US3] Register the analytics-free public route in public/app/routes/routes.tsx and implement fragment clearing, memory-only header requests without cookies, evidence viewing and streamed download in public/app/features/support-bundles/SharedBundle.tsx.

## Phase 6 — US4 Collect temporary debug evidence (P2)

**Goal and independent check** — Preview a signed Labs fixture without writes, apply two overrides and delayed sharing, stop logging and kill the scheduler. Verify restoration, one surviving result and one successful actor claim.

### Tests

- [ ] T033 [P] [US4] Cover preview, apply, list, detail, stop and claim contracts with test-only keys, canonical vectors, invalid envelopes, hash changes, expiry, invalid steps, durations and permissions in pkg/services/supportbundles/supportbundlesimpl/recipes_test.go.
- [ ] T034 [P] [US4] Test overlap rollback, natural expiry, restart, stop, lease loss, permission changes, sharing disabled and concurrent claims with synctest and independent SQL services in pkg/services/supportbundles/supportbundlesimpl/worker_test.go.
- [ ] T035 [P] [US4] Verify paste/upload parity, verified effects, explicit Apply, countdowns, errors and single disclosure in public/app/features/support-bundles/Recipes.test.tsx.

### Implementation

- [ ] T036 [US4] Pin a reviewed RFC 8785 dependency in go.mod and go.sum. Resolve immutable configured and authenticated Labs keys in pkg/services/supportbundles/supportbundlesimpl/publishers.go per [data-model.md](data-model.md) (`Publisher.displayName`, `Publisher.publicKey`, `Publisher.fingerprintPrefix`, `Publisher.keyId`). Fail closed for unavailable Labs trust.
- [ ] T037 [US4] Implement strict envelope parsing, duplicate and Unicode rejection, canonical Ed25519 verification, step union and full contract validation in pkg/services/supportbundles/supportbundlesimpl/recipes.go. Keep preview read-only and repeat validation with matching hash at Apply.
- [ ] T038 [US4] Atomically reserve loggers and persist normalized history in pkg/services/supportbundles/supportbundlesimpl/runs.go per [data-model.md](data-model.md) (`Run.id`, `Run.actorId`, `Run.orgId`, `Run.publisherType`, `Run.publisherKey`, `Run.publisherName`, `Run.canonicalDocumentHash`, `Run.normalizedSteps`, `Run.appliedAt`, `Run.dueAt`, `Run.leaseGeneration`, `Run.leaseDeadline`, `Run.bundleUid`, `Run.linkId`, `Run.phase`, `Run.safeError`) and [data-model.md](data-model.md) (`LoggerOverride.loggerName`, `LoggerOverride.runId`, `LoggerOverride.level`, `LoggerOverride.start`, `LoggerOverride.deadline`, `LoggerOverride.stopTime`, `LoggerOverride.version`, `LoggerOverride.previousLevel`). Protect sensitive inputs.
- [ ] T039 [P] [US4] Reconcile running replicas in pkg/services/supportbundles/supportbundlesimpl/overrides.go with local restoration timers and restart handling in pkg/infra/log/overrides.go. Stop logging independently of scheduled work.
- [ ] T040 [P] [US4] Implement renewable fenced claims, recovery, original actor reauthorization, unique bundle allocation and atomic publication with optional pending grant in pkg/services/supportbundles/supportbundlesimpl/worker.go. Preserve evidence on sharing denial and reconcile both completion states.
- [ ] T041 [US4] Start and stop both loops in pkg/services/supportbundles/supportbundlesimpl/service.go and expose scoped recipe and run routes in pkg/services/supportbundles/supportbundlesimpl/api.go including actor-only transactional claim rotation preserving expiry and slot.
- [ ] T042 [US4] Mount translated Recipes in both creator areas in public/app/features/support-bundles/SupportBundles.tsx and public/app/features/support-bundles/Recipes.tsx. Show verified publisher, title, scope, expiry, global impact and all effects before Apply. Poll status, support Stop now and show results with direct uncached claim.

## Phase 7 — US5 Trust an internal support team (P3)

**Goal and independent check** — Trust Kestrel L2 only in A. Verify B and instance rejection, then remove trust between preview and Apply and confirm zero effects.

### Tests

- [ ] T043 [P] [US5] Test publisher contract permissions, malformed keys, collisions, foreign access, global immutability and concurrent removal at Apply in pkg/services/supportbundles/supportbundlesimpl/publishers_test.go.
- [ ] T044 [P] [US5] Verify local writer controls and organization switching in public/app/features/support-bundles/Publishers.test.tsx.

### Implementation

- [ ] T045 [US5] Implement scoped local registration, listing, removal and collision checks in pkg/services/supportbundles/supportbundlesimpl/publishers.go per [data-model.md](data-model.md) (`Publisher.orgId`, `Publisher.displayName`, `Publisher.publicKey`, `Publisher.fingerprintPrefix`, `Publisher.keyId`, `Publisher.addedBy`, `Publisher.addedAt`). Resolve local trust only for matching organization preview and recheck transactionally in pkg/services/supportbundles/supportbundlesimpl/runs.go.
- [ ] T046 [US5] Expose organization-only publisher writer endpoints in pkg/services/supportbundles/supportbundlesimpl/api.go and add scoped cache invalidation in public/app/features/support-bundles/api.ts.
- [ ] T047 [US5] Add translated Trusted publishers list, add and remove controls in public/app/features/support-bundles/Publishers.tsx and mount under organization Support in public/app/features/support-bundles/SupportBundles.tsx.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T048 [P] Follow contribute/backend/instrumentation.md in pkg/services/supportbundles/supportbundlesimpl/metrics.go and pkg/services/supportbundles/supportbundlesimpl/service.go. Implement FR-22 usage totals across both stores, bounded dimensions, duration histogram, shared counter and single sanitized events for manual, scheduled and anonymous actions. Verify registration, counts and secret exclusion in pkg/services/supportbundles/supportbundlesimpl/metrics_test.go.
- [ ] T049 [P] Automate quickstart exercises 1–4 in e2e-playwright/support-center/support-center.spec.ts for managed and external HA runs. Check route discovery and keyboard access. Refresh public/locales/en-US/grafana.json with make i18n-extract.
- [ ] T050 Run specs/001-support-center/quickstart.md Go, Jest, browser and SQLite/PostgreSQL/MySQL checks. Record SC-01–05 results including the four-hour failover, isolation and rollback trials there. Verify authenticated Labs key provisioning and plugin exchange coverage before enablement.
- [ ] T051 Document staged release checks in specs/001-support-center/quickstart.md for homogeneous fleets, Cloud, switch rollback, worker shutdown and override restoration. Schedule pkg/services/featuremgmt/registry.go default enablement for 13.5 preview on 2027-02-23 and toggle retirement for 13.6 GA on 2027-04-20 with regeneration. Assign the 90-day SC-06 ticket comparison outside Grafana metrics.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → polish. This is delivery order. US2 and US3 both reuse US1 and can prepare fixtures independently. US4 needs both areas and US3 grant transactions. US5 needs US4 verification and Apply. Complete T003 and T004 before T005. Write each story's tests first, confirm the intended failures, then implement and rerun before advancing. Use TestIntegration names for database matrix cases.

## Parallel examples

- US1 pairs T010 with T011. T018 and T019 can build separate components before serial list integration.
- US2 pairs T020 with T021.
- US3 runs T026–T028 together, then pairs T031 with T032 after T030.
- US4 runs T033–T035 together and pairs T039 with T040 after T038.
- US5 pairs T043 with T044.

## Implementation strategy

Demonstrate US1 on SQLite behind the disabled-by-default flag as the MVP. Require US2 compatibility before rollout. Deliver sharing, automation and delegated trust incrementally with each independent check. Split backend and frontend changes into separate reviews, landing API support first. Coordinate edits to shared handlers and pages serially. Keep future release changes separate from nightly implementation.
