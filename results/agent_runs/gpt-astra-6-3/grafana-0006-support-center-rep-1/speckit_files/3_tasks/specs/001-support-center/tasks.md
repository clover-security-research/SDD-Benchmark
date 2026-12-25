# Tasks: Support Center

**Input** [Specification](spec.md), [plan](plan.md), [contract](contracts/support-center.md), [research](research.md), [model](data-model.md) and [validation guide](quickstart.md).

Paths start at the repository root. New files are created where needed. [P] marks independent work within the indicated batch. Story checks implement the mandatory acceptance scenarios. Use Go synctest for time, TestIntegration names for SQL matrix tests, and React Testing Library for UI checks.

## Phase 1: Setup

- [ ] T001 [P] Register supportCenter off for nightly in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [ ] T002 [P] Extend conf/defaults.ini and pkg/setting/setting.go with the plan's org, sharing, endpoint, log and TTL defaults and operator publisher configuration. Validate bounds and retain the master switch and encryption settings.
- [ ] T003 [P] Prepare isolated two-org actors, team reader, repeated source UIDs and distinct evidence markers in pkg/services/supportbundles/supportbundlesimpl/fixtures_test.go per specs/001-support-center/quickstart.md.

## Phase 2: Foundational prerequisites

- [ ] T004 Implement scope resolution and action checks in pkg/services/supportbundles/supportbundlesimpl/models.go and pkg/services/supportbundles/supportbundlesimpl/policy.go per FR-003. Preserve fixed names and team grants, separate publisher writer, gate org grants and independently enforce instance eligibility including server_admin_only exceptions.
- [ ] T005 Register additive schema and indexes in pkg/services/sqlstore/migrations/migrations.go and pkg/services/sqlstore/migrations/support_center.go for all SQL records cited below, including boot registry per [data-model.md](data-model.md) (`Replica registry.random per-boot ID`, `Replica registry.heartbeat expiry`), uniqueness and deletion markers. Keep legacy KV separate.
- [ ] T006 Map bundle metadata and ordered generation storage in pkg/services/supportbundles/supportbundlesimpl/store.go per [data-model.md](data-model.md) (`Bundle.UID`, `Bundle.scope`, `Bundle.org ID`, `Bundle.creator`, `Bundle.created`, `Bundle.base expiry`, `Bundle.effective expiry`, `Bundle.normalized collector IDs`, `Bundle.options`, `Bundle.originating run`, `Bundle.builder ID`, `Bundle.state`, `Bundle.sanitized failure`, `Bundle.size`, `Bundle.encrypted flag`, `Bundle.generation`, `Bundle.lease owner`, `Bundle.lease until`, `Bundle.version`) and [data-model.md](data-model.md) (`Archive chunk.bundle`, `Archive chunk.generation`, `Archive chunk.ordinal`). Implement scoped parent joins, database clock, conditional version retries and fenced chunk publication.
- [ ] T007 Define authenticated scope groups, CSRF, switch enforcement, safe contract errors and nested ownership checks in pkg/services/supportbundles/supportbundlesimpl/api.go. Deny new paths when disabled and preserve legacy policy.
- [ ] T008 Expose effective controls and permissions in pkg/api/frontendsettings/frontendsettings.go and public/app/types/config.ts. Define scoped RTK Query cache keys and org-switch reset in public/app/features/support-bundles/state/supportApi.ts.
- [ ] T009 Read contribute/backend/instrumentation.md and register FR-022 counters and duration histogram once in pkg/services/supportbundles/supportbundlesimpl/metrics.go. Define sanitized structured event helpers with bounded metric dimensions and separate actor context.

**Checkpoint** Both scopes have guarded routes, durable storage and client capability data before story work.

## Phase 3: User Story 1 - Collect evidence for one organization (P1, MVP)

**Goal** Collect and inspect only the current organization's evidence.
**Independent test** Leave during collection, return to inspect mixed outcomes, copy a safe command, download and delete. Verify a second org cannot read or mutate the bundle.

### Acceptance checks

- [ ] T010 [P] [US1] Cover org collector and bundle contract routes, reader restrictions, direct cross-org denials, invalid submissions without inserts and stale worker recovery in pkg/services/supportbundles/supportbundlesimpl/org_test.go.
- [ ] T011 [P] [US1] Exercise multi-exchange health, redirects, restricted destinations, TLS, timeout, missing measurements and synthetic secret exclusion in pkg/services/supportbundles/supportbundlesimpl/evidence_test.go.
- [ ] T012 [P] [US1] Cover polling after remount, picker defaults, empty results, inert preview and quoted replay in public/app/features/support-bundles/SupportCenter.test.tsx.

### Implementation

- [ ] T013 [US1] Add scoped multi-file adapters in pkg/services/supportbundles/bundleregistry/service.go and pkg/services/supportbundles/supportbundlesimpl/collectors.go. Enforce mandatory basic/logs, default plugins, folder statistics and connectivity, omitted versus empty inputs, permitted source membership and endpoint validation before enqueue. Protect private options with Grafana secrets.
- [ ] T014 [P] [US1] Capture post-filter events once in pkg/infra/log/log.go and snapshot the bounded builder ring in pkg/services/supportbundles/supportbundlesimpl/logs.go. Require trusted org attribution, explain empty excerpts and include builder identity in basic.json.
- [ ] T015 [P] [US1] Implement recursive FR-011 masking, safe field selection and omission of unsafe errors, credentials and unclassifiable content in pkg/services/supportbundles/supportbundlesimpl/disclosure.go for every archive entry and operational log.
- [ ] T016 [P] [US1] Implement bounded request-local HAR 1.2 recording with httptrace in pkg/infra/httpclient/harcapture/health.go per contract, including ordered exchanges, TLS chain, sanitized replay fields, replacement hints and safe response prefix.
- [ ] T017 [US1] Integrate actual datasource health calls from pkg/api/datasources.go with pkg/services/supportbundles/supportbundlesimpl/health.go and plugin health metadata for remote exchanges. Revalidate returned evidence, preserve verdicts and report missing telemetry.
- [ ] T018 [US1] Implement proxy-aware GETs with FR-007 deadline, redirect and resolved dial policy in pkg/services/supportbundles/supportbundlesimpl/connectivity.go. Limit concurrent checks to four, retain partial results, use final 2xx for endpoints and emit collision-safe HAR paths and summary per [data-model.md](data-model.md) (`Connectivity result.target kind`, `Connectivity result.org`, `Connectivity result.UID`, `Connectivity result.safe URL`, `Connectivity result.verdict`, `Connectivity result.status`, `Connectivity result.DNS result`, `Connectivity result.address`, `Connectivity result.latency`, `Connectivity result.certificate expiry`, `Connectivity result.reason`, `Connectivity result.HAR path`).
- [ ] T019 [US1] Assemble sanitized tar.gz streams before optional existing encryption in pkg/services/supportbundles/supportbundlesimpl/service_bundle.go. Persist actual encryption state. Implement bounded regular-file manifests and opaque inert reads in pkg/services/supportbundles/supportbundlesimpl/files.go with contract path and decompression checks.
- [ ] T020 [US1] Start bounded service-owned workers in pkg/services/supportbundles/supportbundlesimpl/service.go and pkg/server/wire.go. Renew leases, recover abandoned jobs, reject late writes, clear stale chunks and expired records, record safe failures and emit creation, selection and duration metrics and creation event. Run make gen-go.
- [ ] T021 [US1] Bind org collectors, pending creation, newest scoped metadata before pagination, detail, complete-only streaming, safe previews and transactional deletion in pkg/services/supportbundles/supportbundlesimpl/api.go. Emit successful download and deletion events and suppress encrypted previews.
- [ ] T022 [P] [US1] Build shared inert file, JSON, log, summary and HAR detail views in public/app/features/support-bundles/EvidenceViewer.tsx. Implement POSIX-quoted Copy as cURL with option termination and replacement guidance in public/app/features/support-bundles/replay.ts.
- [ ] T023 [P] [US1] Add scoped bundle queries, mutations, polling and invalidation in public/app/features/support-bundles/state/supportApi.ts and mandatory/default picker, source subset and limited endpoint controls in public/app/features/support-bundles/BundleForm.tsx.
- [ ] T024 [US1] Compose public/app/features/support-bundles/SupportCenter.tsx with FR-004 rows, failure reasons, permitted actions and viewer. Add lazy Administration → Support access in public/app/routes/routes.tsx and public/app/core/navtree/sections/admin.navEntry.ts using Grafana UI, i18n and useStyles2.

## Phase 4: User Story 2 - Preserve instance support (P1)

**Goal** Preserve existing scripts and downloads while supporting all-org administration.
**Independent test** Download original KV bytes at the saved URL, submit collectors alone and check encrypted output is download-only.

- [ ] T025 [P] [US2] Cover legacy route vocabulary, attachment names, instance policy, rollback, duplicate source IDs and encryption changes in pkg/services/supportbundles/supportbundlesimpl/legacy_test.go.
- [ ] T026 [P] [US2] Cover all-scope rows, instance defaults, Help and legacy create navigation and hidden encrypted actions in public/app/features/support-bundles/SupportBundles.test.tsx.
- [ ] T027 [US2] Merge scoped metadata with KV entries in pkg/services/supportbundles/supportbundlesimpl/store.go before pagination. Preserve original expiry and bytes, map old states for new views, mark old evidence download-only and retry KV deletion behind tombstones.
- [ ] T028 [US2] Extend pkg/services/supportbundles/supportbundlesimpl/collectors.go for explicit permitted org iteration and org-qualified collisions. Add settings, database and usage defaults plus optional users, LDAP and OAuth under common disclosure rules.
- [ ] T029 [US2] Bind instance contract and legacy aliases in pkg/services/supportbundles/supportbundlesimpl/api.go with all-org listing, instance-zero creation, optional connectivity and unchanged legacy responses and download paths. Isolate org records on rollback.
- [ ] T030 [US2] Mount the instance variant in public/app/features/support-bundles/SupportBundles.tsx and public/app/features/support-bundles/SupportBundlesCreate.tsx through public/app/routes/routes.tsx and public/app/core/navtree/sections/admin.navEntry.ts. Preserve Help and flag-off screens.

## Phase 5: User Story 3 - Hand off a large bundle (P2)

**Goal** Allow revocable signed-out inspection and streaming.
**Independent test** Open two links over 25 MB, check independent counts, revoke one across replicas and verify saved requests fail while the other remains valid.

- [ ] T031 [P] [US3] Cover link CRUD and shared GET contracts, four concurrent creations, interrupted streams, fixed expiry, revoke, deletion, disabled switches and retention in pkg/services/supportbundles/supportbundlesimpl/links_test.go.
- [ ] T032 [P] [US3] Cover one-time display, fragment clearing, signed-out viewer parity and invalidation in e2e-playwright/support-center/sharing.spec.ts.
- [ ] T033 [US3] Implement grant transactions in pkg/services/supportbundles/supportbundlesimpl/links.go per [data-model.md](data-model.md) (`Link.UID`, `Link.bundle`, `Link.creator`, `Link.label`, `Link.SHA-256 token digest`, `Link.created`, `Link.expires`, `Link.revoked time`, `Link.claim pending`, `Link.successful count`, `Link.last download`, `Link.run ID`) and model retention invariants. Serialize cap, parent expiry, cleanup, revoke and cascade invalidation with pkg/services/supportbundles/supportbundlesimpl/store.go. Reject incomplete, encrypted and legacy evidence.
- [ ] T034 [US3] Bind scoped link management in pkg/services/supportbundles/supportbundlesimpl/api.go with contract random token generation, digest-only storage, one-time response, active counts and sanitized share instrumentation.
- [ ] T035 [US3] Serve isolated shared page and header-only GETs in pkg/services/supportbundles/supportbundlesimpl/shared.go and pkg/api/api.go. Recheck primary DB and switches each time, return uniform unavailable responses and apply all signed-out privacy controls. Stream with atomic completion accounting, anonymous events and shared download metric.
- [ ] T036 [P] [US3] Add public/app/features/support-bundles/LinkManager.tsx to public/app/features/support-bundles/SupportCenter.tsx with labeled creation, audience, fixed deadline, one-time uncached copy, activity metadata and revoke.
- [ ] T037 [P] [US3] Mount public/app/features/support-bundles/SharedBundle.tsx at /support/shared via public/app/routes/routes.tsx without login or analytics. Clear fragment immediately, keep token in memory only and use same-origin uncached header requests for shared viewer and streaming download.

## Phase 6: User Story 4 - Gather temporary debug evidence (P2)

**Goal** Approve signed diagnostics and follow logging, collection and sharing across replicas.
**Independent test** Approve two four-hour overrides with delayed collection and sharing. Verify restoration, one bundle and one claim. Repeat with early stop and restart.

- [ ] T038 [P] [US4] Add v1 interoperability vectors and verify/apply contract cases for tampering, duplicate keys, invalid steps, scope, deadlines and atomic rejection in pkg/services/supportbundles/supportbundlesimpl/recipes_test.go.
- [ ] T039 [P] [US4] Exercise run list/detail, stop and claim contracts, overlapping timers, worker loss, permission changes and independent share failures in pkg/services/supportbundles/supportbundlesimpl/runs_test.go.
- [ ] T040 [P] [US4] Check paste/upload parity, explicit approval, impact disclosure, countdowns and one-time claim in public/app/features/support-bundles/Recipes.test.tsx.
- [ ] T041 [US4] Implement global trust resolution in pkg/services/supportbundles/supportbundlesimpl/publishers.go per [data-model.md](data-model.md) (`Publisher.origin`, `Publisher.org`, `Publisher.name`, `Publisher.normalized name`, `Publisher.raw public key`, `Publisher.fingerprint`, `Publisher.creator`, `Publisher.creation time`) using operator keys and Grafana Labs Support as sole built-in. Fail closed without authenticated material and isolate fixture keys.
- [ ] T042 [US4] Implement strict v1 parsing, reviewed RFC 8785 canonicalization and Ed25519 verification in pkg/services/supportbundles/supportbundlesimpl/recipes.go. Validate every typed step, deadline, additions, delay and sharing against the contract and manual policy. Reverify original document and matching preview digest on Apply.
- [ ] T043 [US4] Commit normalized approval and live boot targets atomically in pkg/services/supportbundles/supportbundlesimpl/runs.go per [data-model.md](data-model.md) (`Run.UID`, `Run.actor`, `Run.scope`, `Run.org`, `Run.recipe ID`, `Run.recipe title`, `Run.canonical digest`, `Run.publisher fingerprint`, `Run.publisher origin`, `Run.approved time`, `Run.normalized steps`, `Run.due time`, `Run.collection state`, `Run.sharing state`, `Run.result IDs`, `Run.safe error`, `Run.version`) and [data-model.md](data-model.md) (`Override.Run`, `Override.step index`, `Override.logger`, `Override.level`, `Override.start sequence`, `Override.end time`, `Override.stopped time`, `Override.target process IDs`). Emit one application event and publisher-origin counter.
- [ ] T044 [P] [US4] Implement dynamic filters for existing and new loggers in pkg/infra/log/log.go and heartbeat, one-second reconciliation, ordered overlap, timers and idempotent logging-only stop in pkg/services/supportbundles/supportbundlesimpl/overrides.go. Restore sink filters on expiry, coordination loss, disablement or shutdown and exclude new boots.
- [ ] T045 [P] [US4] Implement durable due polling in pkg/services/supportbundles/supportbundlesimpl/scheduler.go. Reload original permissions and controls for collection and sharing, atomically insert one bundle, reconcile disabled work, preserve successful archives and reserve a grant on completion. Rotate discarded-secret digest once on authorized claim per research.md.
- [ ] T046 [US4] Wire both loops in pkg/services/supportbundles/supportbundlesimpl/service.go and expose scoped verify, apply, run list/detail, stop and original-actor claim with server time and safe action states in pkg/services/supportbundles/supportbundlesimpl/api.go.
- [ ] T047 [US4] Add public/app/features/support-bundles/Recipes.tsx to both public/app/features/support-bundles/SupportCenter.tsx variants with paste/upload, verified name, title, deadline, full ordered effects and server-wide impact before Apply. Poll cards for countdowns, Stop now, failures, result and uncached one-time claim.

## Phase 7: User Story 5 - Trust an internal support team (P3)

**Goal** Manage organization-only publishers without shadowing global trust.
**Independent test** Verify one signed document in two orgs before registration, after registration and after removal. Withdraw trust between preview and Apply and confirm no effects.

- [ ] T048 [P] [US5] Test publisher contract permissions, identity collisions, global precedence, instance isolation and removal racing approval in pkg/services/supportbundles/supportbundlesimpl/publishers_test.go.
- [ ] T049 [P] [US5] Test local-only list, add/remove, conflicts and restricted navigation in public/app/features/support-bundles/TrustedPublishers.test.tsx.
- [ ] T050 [US5] Persist local trust in pkg/services/supportbundles/supportbundlesimpl/publishers.go per [data-model.md](data-model.md) (`Publisher.origin`, `Publisher.org`, `Publisher.name`, `Publisher.normalized name`, `Publisher.raw public key`, `Publisher.fingerprint`, `Publisher.creator`, `Publisher.creation time`). Enforce normalized identity, key and fingerprint conflict checks, global precedence and org-only lookup. Serialize removal with approval in pkg/services/supportbundles/supportbundlesimpl/runs.go.
- [ ] T051 [US5] Bind publisher-writer-only org list, add and delete by fingerprint in pkg/services/supportbundles/supportbundlesimpl/api.go and resolve current trust at verify and Apply in pkg/services/supportbundles/supportbundlesimpl/recipes.go.
- [ ] T052 [US5] Implement localized name/key form, fingerprint list, removal and cache refresh in public/app/features/support-bundles/TrustedPublishers.tsx. Gate Administration → Support → Trusted publishers in public/app/core/navtree/sections/admin.navEntry.ts and public/app/routes/routes.tsx.

## Phase 8: Polish & cross-cutting concerns

- [ ] T053 [P] Run generation, focused Go suites and SQLite/PostgreSQL/MySQL checks from specs/001-support-center/quickstart.md. Verify two-replica recovery, event counts, metric cardinality and flag rollback.
- [ ] T054 [P] Run i18n extraction, frontend checks, non-watch Jest and Playwright per specs/001-support-center/quickstart.md. Verify both admin paths, signed-out privacy and secret-free files, logs and copied commands.
- [ ] T055 Record SC-001–005 trials against specs/001-support-center/quickstart.md including queue time, memory and SQL latency. Gate enablement on multi-exchange fixtures for each supported plugin transport and authenticated Labs key and signed fixture in pkg/services/supportbundles/supportbundlesimpl/publishers.go and pkg/services/supportbundles/supportbundlesimpl/recipes_test.go.
- [ ] T056 Stage FR-021 rollout in pkg/services/featuremgmt/registry.go after compatible replicas deploy. Enable 13.5 Cloud-wide preview on 2027-02-23, retire flag at 13.6 GA on 2027-04-20 retaining operator controls, regenerate toggles at each change and track SC-006 for 90 GA days per specs/001-support-center/quickstart.md.

## Dependencies & execution order

Setup → foundation → US1 → {US2, US3} → US4 → US5 → polish.

US2 and US3 can start together after US1. Serialize edits to store.go, api.go and routes.tsx. US4 needs both pages and the grant service. US5 extends US4 verification. Write each story's acceptance checks first, deliver backend contracts before UI in separate changes and rerun the independent scenario before advancing.

## Parallel examples by story

- US1 runs T010–T012 together, then T014–T016 after T013 and T022–T023 after T021.
- US2 pairs T025 with T026.
- US3 pairs T031 with T032 and later T036 with T037.
- US4 runs T038–T040 together and pairs T044 with T045 after T043.
- US5 pairs T048 with T049.

## Implementation strategy

Validate US1 as the internal MVP behind the disabled flag. Complete both P1 stories before broader trials. Add signed-out handoff, then scheduled diagnostics, then local trust. Keep future release and pilot checks separate from implementation sign-off.

