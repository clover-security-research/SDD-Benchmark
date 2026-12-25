# Tasks: Plugin Hub

Use [the plan](plan.md), [stories](spec.md), [research](research.md), [contract](contracts/hub.md) and [validation guide](quickstart.md). Paths are repository-relative. [P] marks independent work within a ready group. Model citations use the record and descriptive field names from [data-model.md](data-model.md), retaining grouped fields.

## Phase 1: Setup

- [ ] T001 [P] Register disabled pluginHub in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [ ] T002 [P] Build test-only account, principal, directory, signer, distributor, outbound recorder and queryable signed fixtures for quickstart.md in pkg/services/pluginhub/testutil/fixtures.go.

## Phase 2: Foundational prerequisites

- [ ] T003 Define authenticated directory, authorization and executor interfaces in pkg/services/pluginhub/deployment.go and deny-by-default OSS, configured single-stack Enterprise and injected Cloud providers in pkg/services/pluginsintegration/pluginhub/deployment.go using data-model.md `Stack.Account`, `Stack.stack`, `Stack.destination org`, `Stack.canonical root URL`, `Stack.participating flag`, `Stack.granting principal`, `Stack.revision`.
- [ ] T004 Register independent submit and curate grants in pkg/services/pluginsintegration/pluginaccesscontrol/hub.go and enforce live membership, licensing, flag, switch, admin bootstrap exception and exact destination ActionInstall in pkg/services/pluginhub/access.go for requests and workers.
- [ ] T005 Add and register all model tables, account-qualified foreign keys, uniqueness, queue indexes and revision checks in pkg/services/sqlstore/migrations/pluginhub.go and pkg/services/sqlstore/migrations/migrations.go. Implement scoped transactions, opaque IDs and UTC clocks in pkg/services/pluginhub/store.go using data-model.md `Account policy.Account`, `Account policy.enabled`, `Account policy.revision`, `Account policy.isolation mode`, `Account policy.active signer`, `Account policy.internal IDs`, `Account policy.allowed host and network rules`, `Account policy.concurrency limit`.
- [ ] T006 [P] Implement transactional append-only events for every subsequent mutation and target transition including failures in pkg/services/pluginhub/audit.go using data-model.md `Audit.account`, `Audit.actor or automation principal`, `Audit.action`, `Audit.UTC time`, `Audit.outcome`, `Audit.explicit account scope or stack`, `Audit.applicable plugin/version`, `Audit.correlation ID`, `Audit.reason codes`.
- [ ] T007 [P] Add authenticated route group in pkg/api/api.go and shared DTO allowlists, If-Match, request IDs and contract error mapping in pkg/api/pluginhub.go.
- [ ] T008 [P] Exercise migration round trips and account partitioning across identifiers, caches and cursors in pkg/services/pluginhub/store_test.go with TestIntegration cases for all three SQL engines.

## Phase 3: User Story 1 - Publish and review a private build (P1, MVP)

**Goal** Authors submit signed builds and curators decide on immutable evidence.

**Independent test** Compare first and second versions without installing. Deny author approval and unrelated account reads. Confirm approved visibility across authorized stacks.

### Tests

- [ ] T009 [P] [US1] Cover catalog, detail, submission, public review, decision, settings and key routes against contracts/hub.md in pkg/api/pluginhub_catalog_test.go including disabled bootstrap, separate grants, stale revisions and safe failures.
- [ ] T010 [P] [US1] Test signing failure, duplicate and conflicting evidence, diff baselines, terminal revocation, rotation, retirement, public outages and isolated local trust in pkg/services/pluginhub/catalog_test.go.
- [ ] T011 [P] [US1] Test member visibility, role controls, safe rendering and stale review refresh with React Testing Library in public/app/features/plugins/admin/hub/Catalog.test.tsx.

### Implementation

- [ ] T012 [US1] Implement revisioned account settings, signer bootstrap, protected rotation, retirement impact preview and dependent invalidation in pkg/services/pluginhub/policy.go using data-model.md `Trust key.Account`, `Trust key.purpose (private or Grafana)`, `Trust key.fingerprint`, `Trust key.public material`, `Trust key.protected signer handle`, `Trust key.activated and retired times`. Require replacement before active retirement.
- [ ] T013 [US1] Implement restricted streaming transport in pkg/services/pluginhub/transport.go for listings, keys, images, builds and assets per plan.md. Check HTTPS authorities, paths, DNS-bound addresses, TLS, limits and each redirect before contact. Revalidate cache hits and restrict private networks to configured stores.
- [ ] T014 [US1] Adapt connected repo listings and Grafana key refresh in pkg/services/pluginsintegration/pluginhub/sources.go through T013. In isolation construct only local providers and suppress external refresh, tracking and reporting.
- [ ] T015 [US1] Validate confined inventory and metadata, sign MANIFEST.txt via protected account provider and verify returned signatures with purpose-separated keyrings in pkg/services/pluginhub/manifest.go using data-model.md `Manifest.Signer fingerprint`, `Manifest.ID`, `Manifest.version`, `Manifest.private origins`, `Manifest.normalized relative paths with SHA-256 digests`, `Manifest.asset locations and hashes`, `Manifest.parsed plugin summary`, `Manifest.permissions`.
- [ ] T016 [US1] Persist complete private submissions from upload or registered location and transiently verified upstream public reviews in pkg/services/pluginhub/catalog.go using data-model.md `Release.account`, `Release.source`, `Release.publisher`, `Release.plugin ID`, `Release.SemVer`, `Release.signature class`, `Release.immutable location`, `Release.artifact digest`, `Release.manifest`, `Release.template ID`, `Release.evidence digest`, `Release.submitter`, `Release.time`, `Release.status`. Merge scoped listings before pagination, proxy permitted images and retain private results on public outage.
- [ ] T017 [US1] Build first-release and baseline file, permission and safe template diffs, digest-bound approval and revocation with stale review rejection in pkg/services/pluginhub/review.go using data-model.md `Decision.Release`, `Decision.evidence digest`, `Decision.previous approved baseline`, `Decision.curator`, `Decision.timestamp`, `Decision.action`. Expose a transactional approval hook for fleet intent and flag affected copies on trust loss.
- [ ] T018 [US1] Wire T009 endpoints including internal designation and legacy signing through pkg/api/pluginhub_catalog.go and register providers in pkg/server/wire.go. Run make gen-go.
- [ ] T019 [US1] Add capability-aware RTK Query endpoints in public/app/features/plugins/admin/hub/api.ts and member navigation, disabled-state admin bootstrap and unavailable endpoint handling in public/app/features/plugins/routes.tsx without widening plugin admin access.
- [ ] T020 [P] [US1] Build source-distinguished catalog, private submission and public import in public/app/features/plugins/admin/hub/Catalog.tsx with safe text and proxied images.
- [ ] T021 [P] [US1] Build review comparison, approval and revocation with refresh on conflict in public/app/features/plugins/admin/hub/Review.tsx.
- [ ] T022 [P] [US1] Build enablement, source, internal ID, concurrency and trust controls with impact preview in public/app/features/plugins/admin/hub/Settings.tsx.
- [ ] T023 [US1] Connect pages in public/app/features/plugins/admin/hub/Hub.tsx and verify quickstart.md scenarios 1–2 with independent principals.

## Phase 4: User Story 2 - Install a verified plugin (P1)

**Goal** Activate approved public or private builds after one confirmation.

**Independent test** Query both sources on an authorized stack. A wrong origin or unsigned legacy copy must produce zero imports or backend starts. Repeat after signing and review.

### Tests

- [ ] T024 [P] [US2] Test stack inventory, install, operation and retry contracts including 202 replay, target filtering and denied deployments in pkg/api/pluginhub_install_test.go.
- [ ] T025 [P] [US2] Test authenticated executor bindings, stale fences, unavailable authority, cache policy, redirects, archive confinement, origin variants and asset integrity in pkg/services/pluginhub/executor_test.go.
- [ ] T026 [P] [US2] Test skipped registration, failed readiness, crash recovery, revoked restart, unsigned allowance and unchanged local plugins in pkg/plugins/manager/managed_test.go.
- [ ] T027 [P] [US2] Test one confirmation, scoped outcomes and retry in public/app/features/plugins/admin/hub/Install.test.tsx.

### Implementation

- [ ] T028 [US2] Implement slot ownership, collision prevention, generation locking and trusted recovery pointers in pkg/services/pluginhub/installation.go using data-model.md `Installation.account`, `Installation.stack`, `Installation.plugin ID`, `Installation.source/publisher owner`, `Installation.current and prior release pointers`, `Installation.pin`, `Installation.generation`, `Installation.managed data source UID`, `Installation.health`, `Installation.failure code`.
- [ ] T029 [US2] Implement durable manual operations, Idempotency-Key replay, coalesced waiters, transactional account capacity, renewable leases, fenced reclamation and bounded retry transitions in pkg/services/pluginhub/queue.go using data-model.md `Rollout and target.rollout/stack`, `Rollout and target.Approval time`, `Rollout and target.eligible stack snapshot`, `Rollout and target.trigger`, `Rollout and target.actor`, `Rollout and target.desired release`, `Rollout and target.slot generation`, `Rollout and target.attempts`, `Rollout and target.lease owner/expiry`, `Rollout and target.fencing token`, `Rollout and target.next retry`, `Rollout and target.outcome`, `Rollout and target.completion time`.
- [ ] T030 [US2] Stage bounded archives and prefetched assets from recorded locations in pkg/services/pluginhub/stage.go. Reject escaping, duplicate, linked or special entries and discard failures. Verify exact inventory, checksums, approval digest, public rules or mandatory private root against T015.
- [ ] T031 [US2] Bind every contracts/hub.md dispatch field to authenticated local and remote calls in pkg/services/pluginhub/executor.go. Fence at destination and serialize final activation with fresh authority, ownership, generation, policy, trust, decision and pin checks.
- [ ] T032 [US2] Inject narrow manager hooks in pkg/plugins/manager/managed.go and pkg/plugins/manager/loader/loader.go for isolated immutable directories, journaled atomic switch, expected registration and readiness, reverified rollback and recovery before discovery. Gate every managed reload and asset read, prevent unsigned fallback and preserve ordinary runtime permissions.
- [ ] T033 [US2] Connect execution, registration and metadata/cache invalidation in pkg/services/pluginsintegration/pluginhub/runtime.go and expose T024 routes in pkg/api/pluginhub_install.go. Register worker and adapters in pkg/server/wire.go and regenerate Wire.
- [ ] T034 [US2] Add stack and operation queries, confirmation showing publisher, version and target, browser refresh, health flags and retry controls in public/app/features/plugins/admin/hub/api.ts and public/app/features/plugins/admin/hub/Install.tsx. Mount in public/app/features/plugins/admin/hub/Hub.tsx and run quickstart.md scenario 3.

## Phase 5: User Story 3 - Provision a fleet with shared settings (P2)

**Goal** Deliver reviewed connections independently to participating stacks.

**Independent test** Approve with A2 offline and A3 excluded. Query A1, retry recovered A2 twice and verify one connection each, unchanged A3 and no credential marker in outputs.

### Tests

- [ ] T035 [P] [US3] Cover participation revisions, standing authority withdrawal, template submission, safe previews and protected executor transfer in pkg/api/pluginhub_fleet_test.go.
- [ ] T036 [P] [US3] Exercise six targets across replicas, worker loss, duplicate retries, incomplete credentials and org ownership in pkg/services/pluginhub/fleet_test.go using synctest and TestIntegration SQL cases.
- [ ] T037 [P] [US3] Test secret-free client state, preview indicators and independent retry in public/app/features/plugins/admin/hub/Fleet.test.tsx.

### Implementation

- [ ] T038 [US3] Implement validated templates with SecretsService.EncryptJsonData in pkg/services/pluginhub/template.go using data-model.md `Template.Account`, `Template.release`, `Template.data source type`, `Template.allowlisted defaults`, `Template.auth mode`, `Template.encrypted credential map`, `Template.immutable secret revision`. Bind immutable revision and defaults into pkg/services/pluginhub/review.go and expose only safe diffs and presence indicators through pkg/api/pluginhub_catalog.go.
- [ ] T039 [US3] Implement stack admin participation with install grant in pkg/api/pluginhub_fleet.go and persist approval-time eligible targets atomically in pkg/services/pluginhub/fleet.go. Dispatch immediately through T029, rechecking standing grants, membership, pins and same-major eligibility for existing slots.
- [ ] T040 [US3] Provision via destination secrets and data source services over protected channels in pkg/services/pluginsintegration/pluginhub/datasource.go. Preserve settings except explicit reapply, keep incomplete connections unavailable and retry configuration alone by owned UID in pkg/services/pluginhub/executor.go.
- [ ] T041 [US3] Integrate write-only submission outside Redux, persistence and analytics in public/app/features/plugins/admin/hub/Catalog.tsx, safe before/after previews in public/app/features/plugins/admin/hub/Review.tsx and participation, progress, retry and explicit reapply in public/app/features/plugins/admin/hub/Fleet.tsx and public/app/features/plugins/admin/hub/Hub.tsx. Validate quickstart.md scenarios 4 and 6.

## Phase 6: User Story 4 - Keep stacks current under change control (P2)

**Goal** Advance eligible installations while respecting pins and review.

**Independent test** Pin A1 and advance the clock. Only A2 adopts the approved minor. Unpin for catch-up, require explicit major selection and preserve trusted service on altered updates.

### Tests

- [ ] T042 [P] [US4] Test pin PUT/DELETE revisions, independent authority, inventory and manual conflicts in pkg/api/pluginhub_pins_test.go.
- [ ] T043 [P] [US4] Use synctest in pkg/services/pluginhub/updates_test.go for hourly selection, supersession, withdrawn authority, pin and trust races, prereleases, tampering and prior-version recovery.
- [ ] T044 [P] [US4] Test version displays and pin edits without implicit deployment in public/app/features/plugins/admin/hub/Versions.test.tsx.

### Implementation

- [ ] T045 [US4] Implement account admin pin validation and edits serialized with activation in pkg/services/pluginhub/pins.go and expose revisioned routes in pkg/api/pluginhub_pins.go. Reevaluate queued work and block conflicting manual and fleet requests.
- [ ] T046 [US4] Share newest higher approved stable same-owner same-major selection between pkg/services/pluginhub/updates.go and pkg/services/pluginhub/fleet.go. Schedule hourly authorized reconciliation through T031, preserve outstanding ages across supersession and reserve major changes for explicit installs.
- [ ] T047 [US4] Connect current, pinned and available versions, pin controls and separate authorized major confirmation in public/app/features/plugins/admin/hub/Versions.tsx, public/app/features/plugins/admin/hub/api.ts and public/app/features/plugins/admin/hub/Hub.tsx. Run quickstart.md scenario 5.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T048 Read contribute/backend/instrumentation.md and register bounded metrics once in pkg/services/pluginhub/metrics.go for publications, decisions, installs, outcomes, pending ages, adoption lag and pin coverage. Include open cohorts from approval and keep isolated measurements local.
- [ ] T049 [P] Validate cohort percentiles, identifier-free labels, duplicate registration and SQL counts with synthetic clocks in pkg/services/pluginhub/metrics_test.go.
- [ ] T050 [P] Provision dashboards in devenv/dashboards/plugin-hub.json for T048 and document SC-001–006 denominators, thresholds, day-90 comparisons and local evaluation in specs/001-plugin-hub/quickstart.md.
- [ ] T051 [P] Read docs/AGENTS.md and write docs/sources/administration/plugin-management/plugin-hub.md covering enablement, signing, review, isolation, sources, provisioning, rotation, pins, recovery and switch rollback retaining records and local plugins.
- [ ] T052 Automate dashboard query, denial, credential-marker and zero-egress scenarios in e2e-playwright/plugin-hub.spec.ts. Run specs/001-plugin-hub/quickstart.md suites including SQL matrix, API and adapter tests, non-watch Jest and Playwright. Regenerate Wire and verify disabled OSS and mixed deployment behavior.
- [ ] T053 Record preview trial outcomes and security review status in specs/001-plugin-hub/quickstart.md before Enterprise GA. Track phased Cloud readiness and schedule day-90 measures separately from pre-release checks.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US2 consumes approved evidence. US3 reuses manual execution. US4 shares fleet eligibility and preserves provisioned settings. Use approved fixtures for independent downstream checks. Keep fleet dispatch disabled until its eligibility checks are ready.

## Parallel examples by story

- US1 runs T009–T011 together, then T020–T022 after T019.
- US2 runs T024–T027 together before slot and executor work.
- US3 runs T035–T037 together against the fleet contract.
- US4 runs T042–T044 together before pin and scheduler changes.

## Implementation Strategy

Deliver T001–T023 as the review-only MVP. At each story checkpoint run its focused suites and independent scenario. Ship additive disabled backend changes before separate frontend changes. Use Grafana UI and Emotion, follow frontend-testing-strategy for client tests and use non-watch Jest. Complete the operational checks before rollout.
