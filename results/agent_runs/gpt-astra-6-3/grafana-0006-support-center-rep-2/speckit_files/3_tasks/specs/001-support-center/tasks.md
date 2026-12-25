# Tasks: Support Center

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [HTTP contract](contracts/support-center.md) and [validation](quickstart.md).

Paths are repository-relative. [P] marks work that can overlap once its prerequisites are met. Use the model's descriptive column names as field identifiers. Implement each phase against its independent acceptance check.

## Phase 1: Setup

- [ ] T001 [P] Add the disabled 13.4 nightly supportCenter flag in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [ ] T002 [P] Parse and validate the plan's five defaults, publisher keys and existing master, server and encryption settings in conf/defaults.ini and pkg/setting/support_bundles.go.

## Phase 2: Foundational prerequisites

- [ ] T003 Register additive indexed SQLite, MySQL and PostgreSQL migrations for all durable model records in pkg/services/sqlstore/migrations/support_center.go and pkg/services/sqlstore/migrations/migrations.go. Enforce unique identities and generation keys, leaving replica memory local.
- [ ] T004 [P] Implement separate current-org and historical server authorization in pkg/services/supportbundles/interface.go and pkg/services/supportbundles/supportbundlesimpl/policy.go. Bind FR-03 fixed roles, preserve reader-only grants, derive actor and org from session and recheck stored identities for jobs.
- [ ] T005 [P] Implement scoped SQL queries, UTC timestamps, opaque identifiers, protected inputs, version retries and parent lifecycle in pkg/services/supportbundles/supportbundlesimpl/store.go per [data-model.md](data-model.md) (`Bundle.UID`, `Bundle.scope`, `Bundle.org ID`, `Bundle.captured collection org`, `Bundle.creator`, `Bundle.creation`, `Bundle.ordinary expiry`, `Bundle.ordered collector IDs`, `Bundle.selected source UIDs`, `Bundle.protected endpoint input`, `Bundle.run ID`, `Bundle.state`, `Bundle.safe reason`, `Bundle.byte size`, `Bundle.encrypted flag`, `Bundle.storage reference`, `Bundle.generation`, `Bundle.version`). Filter before reading bytes.
- [ ] T006 Add authenticated org/server route groups, mutation protection, switches, safe contract errors and capability responses in pkg/services/supportbundles/supportbundlesimpl/api.go and pkg/api/frontendsettings/support_center.go.
- [ ] T007 Implement bounded chunk streaming, abandoned generation cleanup, conditional job claims, renewal and fenced publication in pkg/services/supportbundles/supportbundlesimpl/archive_store.go per [data-model.md](data-model.md) (`Archive chunk.Bundle UID`, `Archive chunk.generation`, `Archive chunk.ordinal`, `Archive chunk.binary chunks`). Register workers in pkg/registry/backgroundsvcs/background_services.go and pkg/server/wire.go and run make gen-go.
- [ ] T008 Define scope and org keyed RTK Query metadata polling, org-switch reset and uncached sensitive requests in public/app/features/support-bundles/state/supportCenterApi.ts.

## Phase 3: User Story 1 — Collect evidence for one organization (P1, MVP)

**Goal** An authorized admin collects and inspects tenant-safe evidence. **Independent check** Follow quickstart checks 1–2 for org roles, mixed target outcomes, selected sources, sanitized replay, failed publication and encrypted download.

- [ ] T009 [P] [US1] Centralize FR-05 defaults, availability, mandatory additions, safe unique multi-file paths and scope rejection in pkg/services/supportbundles/bundleregistry/service.go and pkg/services/supportbundles/supportbundlesimpl/collectors.go per [data-model.md](data-model.md) (`Collector.Registry UID`, `Collector.display metadata`, `Collector.availability`, `Collector.scope`, `Collector.mandatory/default flags`, `Collector.collection function`). Audit tenant filters and preserve collector output.
- [ ] T010 [P] [US1] Capture effective-level formatted lines in pkg/infra/log/handlers.go per [data-model.md](data-model.md) (`Log buffer.bounded ring`, `Log buffer.formatted records`, `Log buffer.classification`, `Log buffer.tenant attribution`). Expose a filtered snapshot with omission markers.
- [ ] T011 [P] [US1] Extract normal CheckHealth from pkg/api/datasources.go into pkg/services/datasources/health.go. Propagate per-check capture IDs through authenticated final transports and plugin RPC with bounded exchange returns in pkg/services/pluginsintegration/health_capture.go. Report unsupported plugin coverage as failure.
- [ ] T012 [US1] Implement bounded source checks and proxy GETs in pkg/services/supportbundles/supportbundlesimpl/connectivity.go with omitted versus empty source selection, scoped UID validation, URL limits, destination checks through DNS, dial and redirects, ten hops and 15 seconds total per endpoint.
- [ ] T013 [US1] Emit contract HAR 1.2 files and summary.json in pkg/services/supportbundles/supportbundlesimpl/evidence.go per [data-model.md](data-model.md) (`Evidence.archive members`, `Evidence.source UID`, `Evidence.endpoint ordinal`, `Evidence.HAR entry indices`, `Evidence.missing observations`). Tee every exchange including redirects, replay fields, timings, TLS chain, truncation and 64 KiB response prefixes. Preserve per-target failures.
- [ ] T014 [US1] Gate every member in pkg/services/supportbundles/supportbundlesimpl/service_bundle.go with recursive FR-11 masking, credential removal and tenant filtering. Include builder identity and recent server logs, bound spooling, close tar/gzip and optional age streams before publishing and fail closed on errors.
- [ ] T015 [US1] Implement collector choices, pending creation, newest-first rows, detail, validated opaque file lookup, cancelable download and immediate tombstone deletion in pkg/services/supportbundles/supportbundlesimpl/api.go. Enforce 72-hour availability, deferred purge and encrypted download-only access.
- [ ] T016 [P] [US1] Build inert JSON, log, summary and HAR list/detail views with shell-quoted sanitized Copy as cURL and replacement warnings in public/app/features/support-bundles/EvidenceViewer.tsx.
- [ ] T017 [P] [US1] Add capability-gated Administration → Support in public/app/routes/routes.tsx and public/app/core/navtree/sections/support.ts with scoped creation controls, progress, metadata, inspection, download and deletion in public/app/features/support-bundles/SupportCenter.tsx. Connect the viewer after T016.

## Phase 4: User Story 2 — Share evidence with support (P1)

**Goal** Grant independent temporary access. **Independent check** Follow quickstart check 3 with four competing grants, a signed-out transfer above 25 MB, sibling revocation, deletion, encryption and controlled deadlines.

- [ ] T018 [P] [US2] Implement transactional issue, revoke, parent retention recomputation and cleanup in pkg/services/supportbundles/supportbundlesimpl/links.go per [data-model.md](data-model.md) (`Link.ID`, `Link.bundle UID`, `Link.digest`, `Link.creator`, `Link.label`, `Link.created`, `Link.fixed expiry`, `Link.revoked time`, `Link.count`, `Link.last successful download`). Serialize with deletion, cap active grants at three, enforce fixed TTL and reject disabled, legacy, incomplete or encrypted parents.
- [ ] T019 [P] [US2] Suppress bearer paths before logging, tracing and analytics in pkg/middleware/support_shared.go. Set no-store and no-referrer headers and isolate the public shell from third-party resources.
- [ ] T020 [US2] Add writer link endpoints and minimal shared shell, manifest, member and download handlers in pkg/services/supportbundles/supportbundlesimpl/shared_api.go. Return configured HTTPS URL once using contract randomness, revalidate every request, use uniform 404s and atomically count only completed full downloads.
- [ ] T021 [P] [US2] Add label, one-time URL, expiry, count, last download and independent revoke controls to public/app/features/support-bundles/SupportCenter.tsx.
- [ ] T022 [P] [US2] Mount public/app/features/support-bundles/SharedViewer.tsx at /support/shared/:token in public/app/routes/routes.tsx using uncached token-only reads, the shared evidence viewer and download, clearing content on denial.

## Phase 5: User Story 4 — Preserve instance support (P1)

**Goal** Keep historical access working across upgrades. **Independent check** Replay quickstart check 1 before and after rollout, comparing legacy UID, bytes, filename, permissions and full instance choices.

- [ ] T023 [P] [US4] Adapt org-zero KV metadata lazily in pkg/services/supportbundles/supportbundlesimpl/store.go, deduplicate by UID, preserve expiry and original bytes, restrict legacy content to authorized downloads and retain tombstones through successful KV removal. Transfer cleanup ownership in pkg/services/supportbundles/supportbundlesimpl/service.go only after replica upgrade.
- [ ] T024 [P] [US4] Preserve legacy Help and Redux when disabled and add Server admin → Support with all-scope rows and instance creation in public/app/routes/routes.tsx, public/app/core/navtree/sections/support.ts and public/app/features/support-bundles/SupportBundles.tsx.
- [ ] T025 [US4] Wire server policy to every scoped operation and preserve original collectors-only POST, status codes, fields, error/timeout states and download URLs in pkg/services/supportbundles/supportbundlesimpl/api.go. Return scope and orgId and map failures for new views.

## Phase 6: User Story 3 — Collect temporary debug evidence (P2)

**Goal** Apply verified actions with explicit consent. **Independent check** Run quickstart check 4 with two replicas, conflicting and invalid recipes, four-hour restoration, Stop now, restart, failover and lost authority. Expect one authorized result and no duplicate link.

- [ ] T026 [P] [US3] Provision release-verified Grafana Labs Support and configured global keys plus org-only management in pkg/services/supportbundles/supportbundlesimpl/publishers.go per [data-model.md](data-model.md) (`Publisher.Origin`, `Publisher.owner org`, `Publisher.display name`, `Publisher.raw 32-byte Ed25519 key`, `Publisher.keyId`, `Publisher.added/removed times`, `Publisher.actors`). Enforce global precedence, local removal and publisher writer authorization.
- [ ] T027 [P] [US3] Pin a reviewed RFC 8785 implementation in go.mod after conformance checks and implement strict contract envelope decoding, Ed25519 verification, expiry and step normalization in pkg/services/supportbundles/supportbundlesimpl/recipes.go. Reject overflow, duplicates, unknowns and invalid combinations.
- [ ] T028 [P] [US3] Implement replica polling, acknowledgments, dynamic filters, local expiry during SQL outages and restoration on stop or restart in pkg/infra/log/overrides.go and pkg/services/supportbundles/supportbundlesimpl/overrides.go per [data-model.md](data-model.md) (`Override.logger name`, `Override.run ID`, `Override.level`, `Override.start`, `Override.deadline`, `Override.stop time`, `Override.revision`, `Override.previous effective level`, `Override.boot ID`).
- [ ] T029 [US3] Implement effect-free verified previews and Apply revalidation in pkg/services/supportbundles/supportbundlesimpl/preview.go per [data-model.md](data-model.md) (`Preview.Random ID`, `Preview.actor`, `Preview.scope`, `Preview.collection org`, `Preview.envelope digest`, `Preview.deadline`). Check publisher, actor, scope, destinations, aggregate limits, collectors, logger conflicts and sharing eligibility.
- [ ] T030 [US3] Atomically consume preview, reserve all loggers and persist protected work in pkg/services/supportbundles/supportbundlesimpl/runs.go per [data-model.md](data-model.md) (`Run.ID`, `Run.preview ID`, `Run.recipe ID/title`, `Run.publisher origin and fingerprint`, `Run.actor`, `Run.scope`, `Run.collection org`, `Run.applied time`, `Run.normalized steps`, `Run.due time`, `Run.lease owner/deadline/generation`, `Run.share digest`, `Run.bundle/link references`, `Run.per-step status/reason`). Expose scoped publisher, preview, Apply, status and idempotent Stop routes in pkg/services/supportbundles/supportbundlesimpl/api.go. Stop only active overrides.
- [ ] T031 [US3] Execute delayed work independently in pkg/services/supportbundles/supportbundlesimpl/recipe_worker.go. Reauthorize original scope, resume one fenced bundle, erase used inputs and activate the digest once after completion in a separate transaction. Preserve successful collection on sharing failure.
- [ ] T032 [P] [US3] Build org Trusted publishers listing, addition and removal with immutable globals in public/app/features/support-bundles/TrustedPublishers.tsx.
- [ ] T033 [P] [US3] Add creator-only paste/upload, verified publisher, plain actions, instance impact, explicit Apply, countdowns, Stop and result cards on both pages in public/app/features/support-bundles/Recipes.tsx and public/app/features/support-bundles/SupportCenter.tsx. Send only a browser-generated secret's digest, display URL once after activation and explain tab loss and replacement.
- [ ] T034 [US3] Mount authorized org management in public/app/features/support-bundles/SupportCenter.tsx and expose recipe and publisher capabilities through public/app/features/support-bundles/state/supportCenterApi.ts without caching secrets.

## Phase 7: Polish and cross-cutting concerns

- [ ] T035 [P] Implement FR-23 bounded counters and duration histogram in pkg/services/supportbundles/supportbundlesimpl/metrics.go following contribute/backend/instrumentation.md. Emit one sanitized informational event per specified operation in pkg/services/supportbundles/supportbundlesimpl/service.go with anonymous attribution where applicable.
- [ ] T036 [P] Localize new controls under public/app/features/support-bundles/SupportCenter.tsx and sibling components, run make i18n-extract and check public/locales/en-US/grafana.json.
- [ ] T037 Complete specs/001-support-center/quickstart.md acceptance checks across SQLite and shared SQL, including real plugin capture, ingress redaction, role and switch matrix, HA races, performance and SC-01–04 participant outcomes. Track missing transport coverage as a release gap.
- [ ] T038 Stage schema and adapter before new writes, verify rollback and schedule pkg/services/featuremgmt/registry.go updates and flag regeneration for 13.5 preview across Cloud and self-managed on 2027-02-23 and flag removal at 13.6 GA on 2027-04-20. Track SC-05 per specs/001-support-center/quickstart.md for 90 days after GA.

## Dependencies & Execution Order

Setup → foundation → US1 → {US2, US4} → US3 → polish. US4 uses the shared scope pipeline and can proceed independently of sharing. Merge shared route and API edits serially. Complete US4 compatibility before enabling new writes. Keep cleanup and restoration active when workflows are disabled.

## Parallel examples

- US1 pairs T009 registry work with T010 logging and T011 health capture.
- US2 pairs T018 transactions with T019 middleware, then T021 controls with T022 viewer.
- US4 pairs T023 legacy storage with T024 server navigation.
- US3 pairs T026 trust management with T027 verification and T028 logger handling.

## Implementation strategy

Demonstrate US1 behind the disabled flag first. Deliver backend and frontend changes separately against the contract. Validate each increment independently before integrating recipes. Treat preview, GA and post-GA measurement as dated follow-up work.
