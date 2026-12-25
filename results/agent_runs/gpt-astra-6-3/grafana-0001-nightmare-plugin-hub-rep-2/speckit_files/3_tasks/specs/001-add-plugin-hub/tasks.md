# Tasks: Plugin Hub

**Inputs** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/hub.md) and [acceptance walkthrough](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within a ready group. US labels match spec.md. Model citations use the table record and descriptive field names. Apply the model's account scoping, opaque IDs and UTC conventions throughout. Write the listed tests first and verify failure before implementing each behavior.

## Phase 1: Setup

- [ ] T001 [P] Register disabled pluginHub in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [ ] T002 [P] Parse operator source limits, allowed_hosts and custom-source settings in pkg/setting/pluginhub.go and document safe defaults in conf/defaults.ini.
- [ ] T003 [P] Build isolated two-account fixtures with fake clocks, stack identities, private store and encrypted test credentials in pkg/services/pluginhub/fixtures_test.go following research.md.

## Phase 2: Foundational prerequisites

- [ ] T004 [P] Test disabled, unlicensed, inactive, missing binding, ambiguous runtime, foreign IDs and independent permissions in pkg/services/pluginhub/authority_test.go including unchanged local workflows.
- [ ] T005 [P] Add TestIntegration coverage for scoped uniqueness, foreign references, concurrent revision writes and queue indexes in pkg/services/pluginhub/store_test.go across all three SQL engines.
- [ ] T006 Implement authenticated deployment interfaces, local Enterprise binding, Cloud provider injection and deny-by-default OSS behavior in pkg/services/pluginhub/authority.go. Resolve membership, exclusive stack, org, target grants, licensing FeatureEnabled and toggle on every operation with only admin activation exempt from active state.
- [ ] T007 Register independent submit and curate roles in pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go and enforce target ActionInstall directly in pkg/services/pluginhub/authority.go.
- [ ] T008 Create additive tables for all data-model.md records with scoped constraints and work indexes in pkg/services/sqlstore/migrations/pluginhub.go and register in pkg/services/sqlstore/migrations/migrations.go.
- [ ] T009 Implement account transactions, revision locking and append-only outcome recording in pkg/services/pluginhub/store.go following data-model.md — `Audit and observations.actor or automation`, `Audit and observations.grantor`, `Audit and observations.action`, `Audit and observations.account`, `Audit and observations.publisher`, `Audit and observations.plugin`, `Audit and observations.version`, `Audit and observations.stack or account scope`, `Audit and observations.UTC time`, `Audit and observations.correlation ID`, `Audit and observations.outcome`, `Audit and observations.entitlement`, `Audit and observations.eligibility`, `Audit and observations.adoption`, `Audit and observations.unsigned policy`.
- [ ] T010 Implement authenticated route registration in pkg/api/api.go and shared guards, cursor handling, If-Match, Idempotency-Key, allowlisted responses and safe correlated status mapping from contracts/hub.md in pkg/api/pluginhub.go.
- [ ] T011 Wire shared providers and deployment dependencies in pkg/server/wire.go and run make gen-go.

**Checkpoint** Require isolation and migration tests to pass before story work.

## Phase 3: User Story 1 - Publish a signed build (P1) 🎯 MVP

**Goal** Enable account trust and verified publication.
**Independent test** Sign a legacy panel for A and confirm only A lists it. Failed signing of an internal ID yields no reviewable or loadable build.

### Tests

- [ ] T012 [P] [US1] Test settings, keys, submission and member listing contracts including role denials, stale revisions and safe responses in pkg/api/pluginhub_publish_test.go.
- [ ] T013 [P] [US1] Cover key migration, invalid bundles, signing failure, identity mismatch, duplicate versions, template secrecy and digest changes in pkg/services/pluginhub/publish_test.go.
- [ ] T014 [P] [US1] Test archive confinement, exact inventory, asset checksums, redirect policy, cache invalidation and offline network isolation in pkg/services/pluginhub/artifacts_test.go.
- [ ] T015 [P] [US1] Test member access, admin and author controls and uncached secret submission in public/app/features/plugins/hub/Publish.test.tsx.

### Implementation

- [ ] T016 [US1] Implement admin activation, policy revision changes and operator-bounded settings in pkg/services/pluginhub/policy.go per data-model.md — `Account policy.active flag`, `Account policy.revision`, `Account policy.internal IDs`, `Account policy.allowed origins`, `Account policy.offline mode`, `Account policy.concurrency limit`.
- [ ] T017 [US1] Implement encrypted server signing, bootstrap, rotation, retirement with job/cache invalidation, connected Grafana key sync and authenticated offline import in pkg/services/pluginhub/keys.go per data-model.md — `Trust key.fingerprint`, `Trust key.purpose`, `Trust key.public material`, `Trust key.encrypted signing handle`, `Trust key.state`, `Trust key.timestamps`.
- [ ] T018 [US1] Build bounded HTTPS retrieval in pkg/services/pluginhub/fetch.go with normalized origin/path and port checks, dial-time network restrictions, metadata and loopback denial, TLS verification, credential stripping on redirects and partitioned cache revalidation of chain, policy and bytes. Restrict public downloads to Grafana and offline traffic to registered internal services.
- [ ] T019 [US1] Implement private quarantine and bounded regular-file extraction in pkg/services/pluginhub/archive.go rejecting traversal, links, normalized duplicates and excess sizes, counts or time.
- [ ] T020 [US1] Sign validated private builds and verify MANIFEST.txt, plugin.json identity, permissions, key purpose/status/full fingerprint, signed roots and exact file hashes in pkg/services/pluginhub/manifest.go. Verify signed asset references before retrieval and hashes before use per data-model.md — `Manifest.key fingerprint`, `Manifest.signed roots`, `Manifest.ID`, `Manifest.version`, `Manifest.file path/hash map`, `Manifest.external URL/hash map`, `Manifest.parsed permissions`.
- [ ] T021 [US1] Implement reviewed data source schemas, envelope encryption, opaque secret revisions and safe projections in pkg/services/pluginhub/template.go per data-model.md — `Template.destination`, `Template.auth mode`, `Template.allowlisted defaults`, `Template.encrypted secret references`, `Template.configured flags`.
- [ ] T022 [US1] Persist immutable verified submissions, private objects and upstream-only public references in pkg/services/pluginhub/publish.go with retry deduplication, conflict rejection, digest binding and audit per data-model.md — `Release.publisher`, `Release.plugin ID`, `Release.semantic version`, `Release.signature class`, `Release.source`, `Release.manifest digest`, `Release.template revision`, `Release.review digest`, `Release.author`, `Release.decision actor/time`, `Release.state`.
- [ ] T023 [US1] Implement settings, key management, multipart or locator submission and scoped release search in pkg/api/pluginhub_publish.go per contracts/hub.md. Register handlers in pkg/api/api.go and refresh pkg/server/wire.go providers with make gen-go.
- [ ] T024 [US1] Add capability-aware member navigation in public/app/features/plugins/routes.tsx and typed RTK Query operations in public/app/features/plugins/hub/api.ts. Send sensitive fields directly via authenticated multipart client outside Redux.
- [ ] T025 [US1] Build localized Grafana UI settings, key lifecycle, submission and searchable submitted list in public/app/features/plugins/hub/Publish.tsx using useStyles2 and server capabilities.

## Phase 4: User Story 2 - Review a release once (P1)

**Goal** Bind a curator's account-wide decision to reviewed contents.
**Independent test** Compare a changed version with its approved predecessor. Deny a submit-only author and show the delegated curator's approval across A only.

### Tests

- [ ] T026 [P] [US2] Exercise detail and decision contracts, stale digest and predecessor races, revocation and atomic intent in pkg/api/pluginhub_review_test.go.
- [ ] T027 [P] [US2] Test first review, historical predecessor, same-ID publishers, sensitive diffs and privilege warnings in public/app/features/plugins/hub/Review.test.tsx.

### Implementation

- [ ] T028 [US2] Compute complete first inventory or path/hash, asset, permission, root, signer, source and safe template differences including credential indicators in pkg/services/pluginhub/review.go using latest approval time for publisher and ID even after revocation.
- [ ] T029 [US2] Implement curator-only digest and predecessor compare-and-swap in pkg/services/pluginhub/decision.go. Commit decision, audit and durable rollout intent together. On revocation advance policy, cancel affected jobs and flag running and pinned copies without terminating processes.
- [ ] T030 [US2] Expose scoped release detail and decision routes in pkg/api/pluginhub_review.go and pkg/api/api.go with capabilities, prior version, privilege implications and approver.
- [ ] T031 [US2] Add detail and decision operations with cache invalidation in public/app/features/plugins/hub/api.ts and render publisher, manifest, safe diff, approval and revocation controls in public/app/features/plugins/hub/Review.tsx linked from public/app/features/plugins/hub/Publish.tsx.

## Phase 5: User Story 3 - Install from one catalog (P1)

**Goal** Activate approved public or private versions with reviewed connections.
**Independent test** Install once, query a dashboard and repeat without duplication. Altered content, destination denial or local conflict preserves prior state. Readers and exports reveal no credentials.

### Tests

- [ ] T032 [P] [US3] Test combined search, upstream outage, install and installation list contracts, target denial, publisher switch and idempotency in pkg/api/pluginhub_install_test.go.
- [ ] T033 [P] [US3] Test authenticated worker claims, expired reports, lost responses, replica failures and crash recovery using synctest in pkg/services/pluginhub/worker_test.go.
- [ ] T034 [P] [US3] Cover invalid loads at activation, startup, reload and restart including wrong subpath, local unsigned allowance, retired key, revoked approval and unavailable authority in pkg/services/pluginsintegration/pipeline/pluginhub_test.go.
- [ ] T035 [P] [US3] Test destination restrictions, managed field removal, rollback, ordinary views, exports and log/trace redaction with a unique dummy secret in pkg/services/pluginhub/connection_test.go.
- [ ] T036 [P] [US3] Test public outage, publisher identity, install implications, pending status and safe previews in public/app/features/plugins/hub/Install.test.tsx.

### Implementation

- [ ] T037 [US3] Merge upstream discovery with scoped private results in pkg/services/pluginhub/catalog.go preserving separate publishers, signature classes, availability and approval through outages and offline mode. Connect search in pkg/api/pluginhub_publish.go.
- [ ] T038 [US3] Implement authorized manual selection, approved-only eligibility, local collision refusal, pin protection and acknowledged fresh publisher switches in pkg/services/pluginhub/install.go per data-model.md — `Installation.stack`, `Installation.plugin ID`, `Installation.publisher`, `Installation.active release`, `Installation.requested pin`, `Installation.confirmed pin`, `Installation.latest eligible version`, `Installation.revision`, `Installation.health`, `Installation.owned connection UID/version`, `Installation.generation`.
- [ ] T039 [US3] Implement durable deduplicated dispatch, transactional account slots, renewable fenced leases, backoff and safe outcome audit in pkg/services/pluginhub/delivery.go per data-model.md — `Delivery.rollout`, `Delivery.stack`, `Delivery.desired release`, `Delivery.action`, `Delivery.actor/grant`, `Delivery.expected revisions`, `Delivery.idempotency key`, `Delivery.attempt`, `Delivery.lease epoch/expiry`, `Delivery.timestamps`, `Delivery.outcome`, `Delivery.safe reason`, `Delivery.state`, `Delivery.next attempt`, `Delivery.prior generation`, `Delivery.candidate generation`, `Delivery.encrypted recovery references`.
- [ ] T040 [US3] Implement stack-bound encrypted claim, short-lived template access and phase reporting in pkg/services/pluginhub/transport.go and pkg/api/pluginhub_worker.go. Reject stale epochs and reconcile lost responses by generation.
- [ ] T041 [US3] Stage verified immutable generations outside discovery and asset serving in pkg/services/pluginhub/stage.go using the publication verifier and current source policy. Keep prefetch separate from activation.
- [ ] T042 [US3] Inject a narrow load validator in pkg/plugins/manager/pluginhub.go and wire dedicated PluginSource into pkg/services/pluginsintegration/pipeline/pluginhub.go. Persist provenance and enforce current approval, bytes, assets, trust and exact private external root on every load path with no local bypass.
- [ ] T043 [US3] Validate outbound destination, redirects and auth schema before decryption in pkg/services/pluginhub/connection.go. Use AddDataSource or UpdateDataSource with org, ownership and version checks, remove obsolete managed fields and restrict secrets to reviewed destinations. Enforce safe ordinary views and exports in pkg/api/datasources.go.
- [ ] T044 [US3] Implement serialized cutover and encrypted recovery journal in pkg/services/pluginhub/activation.go. Gate traffic, fence final commit against policy, entitlement, grant, lease, pin and approval changes, check initialized registry identity/version and connection health on all replicas, then publish success. Restore revalidated prior state on failure or interruption and block access if recovery fails.
- [ ] T045 [US3] Integrate worker startup, journal recovery before retry and shutdown in pkg/services/pluginhub/worker.go and pkg/server/wire.go. Register worker routes in pkg/api/api.go and regenerate Wire.
- [ ] T046 [US3] Expose install and installation status routes in pkg/api/pluginhub_install.go and pkg/api/api.go with target visibility, safe summaries and recovery states.
- [ ] T047 [US3] Extend public/app/features/plugins/hub/api.ts and public/app/features/plugins/hub/Install.tsx with combined catalog, outage notice, explicit stack/org and publisher selection, switch acknowledgment, privileges, destination and auth preview, one-click install and polling through verified completion. Link from public/app/features/plugins/hub/Review.tsx.

## Phase 6: User Story 4 - Govern fleet changes (P2)

**Goal** Govern first installs, upgrades, pins and recovery across stacks.
**Independent test** Enroll six empty stacks and exclude another. Verify five concurrent deliveries by default, pinned stability, compatible catch-up after unpin and isolated retry after a failed upgrade.

### Tests

- [ ] T048 [P] [US4] Test enrollment, pin PUT/DELETE, rollout visibility, retry and usage contracts with foreign and unauthorized targets in pkg/api/pluginhub_fleet_test.go.
- [ ] T049 [P] [US4] Use synctest barriers and TestIntegration transactions in pkg/services/pluginhub/fleet_test.go for multi-worker limits, approval snapshots, SemVer, pin/revoke races, expired grants, failed restoration and selective retry.
- [ ] T050 [P] [US4] Test seeded cohorts, incomplete waits, unreached percentiles, offline reporting and operator isolation in pkg/services/pluginhub/usage_test.go.
- [ ] T051 [P] [US4] Test capability controls, pending versus confirmed pins, recovery actions and dashboard series in public/app/features/plugins/hub/Fleet.test.tsx.

### Implementation

- [ ] T052 [US4] Implement target-authorized opt-in and grant revalidation in pkg/services/pluginhub/enrollment.go per data-model.md — `Enrollment.stack`, `Enrollment.target org`, `Enrollment.grant reference`, `Enrollment.grantor`, `Enrollment.enabled flag`, `Enrollment.revision`. Snapshot eligible empty targets and enqueue first installs inside approval transactions in pkg/services/pluginhub/decision.go.
- [ ] T053 [US4] Schedule hourly jittered reconciliation in pkg/services/pluginhub/reconcile.go for existing installations regardless of enrollment. Select highest eligible same-publisher stable upgrade within major ignoring build metadata, preserve explicit major selection and reuse full delivery checks.
- [ ] T054 [US4] Implement exact-version pin changes and unpin in pkg/services/pluginhub/pins.go with immediate revision fencing, atomic confirmation on success in pkg/services/pluginhub/activation.go, prior pin preservation on failure, conflict denial, audit and unpin catch-up.
- [ ] T055 [US4] Implement scoped rollout progress and failed-target-only retry in pkg/services/pluginhub/rollout.go with grant checks, bounded transient retries, policy correction waits and successful peer preservation.
- [ ] T056 [US4] Implement local snapshots and date-range aggregation in pkg/services/pluginhub/usage.go for SC-001–004, approval counts, installation outcomes, pin coverage and major gaps. Include right-censored waits and unreached percentiles, restrict cross-account totals to operators and suppress external telemetry offline.
- [ ] T057 [US4] Expose enrollment, pins, rollout, retry and usage routes in pkg/api/pluginhub_fleet.go and pkg/api/api.go. Wire recurring jobs in pkg/server/wire.go and run make gen-go.
- [ ] T058 [US4] Implement typed fleet operations in public/app/features/plugins/hub/api.ts and localized enrollment, version selection, pin state, per-stack progress, warnings and authorized retries in public/app/features/plugins/hub/Fleet.tsx linked from public/app/features/plugins/hub/Install.tsx.
- [ ] T059 [US4] Render account-admin usage dashboards with date filters, cohort denominators and outstanding waits in public/app/features/plugins/hub/Usage.tsx and connect to public/app/features/plugins/hub/Fleet.tsx.

## Phase 7: Polish and cross-cutting concerns

- [ ] T060 [P] Follow docs/AGENTS.md and write docs/sources/administration/plugin-management/plugin-hub.md covering enablement, roles, signing migration, offline sources, review, provisioning, pins, retry, recovery and toggle rollback.
- [ ] T061 [P] Automate member, curator and installer journeys including a working dashboard query and isolated fleet recovery in e2e-playwright/plugin-hub.spec.ts using specs/001-add-plugin-hub/quickstart.md.
- [ ] T062 Run specs/001-add-plugin-hub/quickstart.md build, generation, Go, SQL matrix, Jest and Playwright checks on entitled builds and verify OSS defaults. Check SC-006 across responses, exports, audit, errors, traces and offline outbound traffic.
- [ ] T063 Execute partner preview gates in specs/001-add-plugin-hub/quickstart.md and record evidence in the release review. Require SC-005, SC-006 and security sign-off before Enterprise GA, then stage Cloud cohorts, monitor SC-001–004 and halt regressions while retaining trust, audit and journals.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → final validation. US2 consumes verified submissions, US3 consumes decisions, and US4 reuses manual delivery. Use seeded prior states for independent story checks. Keep automation disabled until fleet workers are ready.

### Parallel examples

- US1 — Run T012, T013, T014, T015 concurrently in separate test files before implementation.
- US2 — Run T026, T027 concurrently in separate test files before implementation.
- US3 — Run T032, T033, T034, T035, T036 concurrently in separate test files before implementation.
- US4 — Run T048, T049, T050, T051 concurrently in separate test files before implementation.

## Implementation strategy

Deliver setup, foundation and US1 as the signed-publication MVP. Demonstrate each subsequent checkpoint with fixtures before adding the next story. Keep backend and frontend changes in separate PRs, stabilize each API before connecting its UI and serialize shared route, Wire and API edits. Run focused tests at each checkpoint. Keep the toggle off by default throughout staged delivery.
