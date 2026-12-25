---
description: "Implementation tasks for Support Center"
---

# Tasks: Support Center

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/support-center.md) and [validation guide](quickstart.md). Code paths are relative to the repository root. Task IDs indicate delivery order. Tasks marked `[P]` can run together in the batches identified below.

## Phase 1: Setup

- [ ] T001 [P] Register supportCenter disabled for 13.4 nightly in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [ ] T002 [P] Add the six settings and defaults from the configuration contract to `conf/defaults.ini` and parse and validate them at startup in `pkg/services/supportbundles/supportbundlesimpl/service.go`, preserving existing enablement, encryption and instance restrictions.

## Phase 2: Foundation

- [ ] T003 Define scoped actor, collection request, descriptor, capabilities and multi-file sink interfaces in `pkg/services/supportbundles/interface.go`. Adapt existing single-file collectors in `pkg/services/supportbundles/bundleregistry/service.go` and the fake in `pkg/services/supportbundles/supportbundlestest/fake.go`. Preserve legacy wire names and Unix-second times.
- [ ] T004 Implement additive indexed schema and transactions for bundle metadata and private staging in `pkg/services/sqlstore/migrations/support_center.go` and `pkg/services/supportbundles/supportbundlesimpl/store.go`. Implement [data-model.md](data-model.md) fields `Bundle.UID`, `Bundle.scope`, `Bundle.org ID`, `Bundle.actor ID/login`, `Bundle.created time`, `Bundle.base expiry`, `Bundle.state`, `Bundle.selected collector IDs`, `Bundle.connectivity selection`, `Bundle.byte size`, `Bundle.encrypted flag`, `Bundle.optional origin run`, `Bundle.revision`, `Bundle.published generation` and `Evidence generation.Bundle UID`, `Evidence generation.generation`, `Evidence generation.replica ID`, `Evidence generation.chunk ordinal`, `Evidence generation.payload`, `Evidence generation.sanitized file manifest`, `Evidence generation.logical name`, `Evidence generation.content kind`, `Evidence generation.byte size`, `Evidence generation.content references`. Fence terminal publication, stream ordered chunks from any replica, and reap abandoned generations.
- [ ] T005 Implement claim, renewal, takeover and stale-owner rejection for durable jobs in `pkg/services/supportbundles/supportbundlesimpl/claims.go`, registering the work table in `pkg/services/sqlstore/migrations/support_center.go` per [data-model.md](data-model.md) fields `Work claim.Work ID`, `Work claim.due time`, `Work claim.owner/lease expiry`, `Work claim.monotonic generation`, `Work claim.status`, `Work claim.related run or bundle`. Inject store, plugin client, clock and registerer through `pkg/server/wire.go` and regenerate Wire as dependencies change.
- [ ] T006 Extend fixed grants and enforce action, authenticated scope, actual ownership, server_admin_only and capability gates in `pkg/services/supportbundles/supportbundlesimpl/access.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`. Preserve reader/writer, add share and publisher writer, org Admin and Grafana Admin grants, delegated reads and default Editor/Viewer denial per FR-22. Reuse policy on service/worker entry points and expose effective capabilities via `pkg/api/frontendsettings/frontendsettings.go`.

## Phase 3: US1 — Collect evidence for one organization (P1, MVP)

**Independent test** — As org A admin, collect working and failing targets, inspect the failure as text and download the archive. Check the known replica/error, org-only content and denial of direct access to org B resources.

- [ ] T007 [P] [US1] Add Go API and worker tests in `pkg/services/supportbundles/supportbundlesimpl/scoped_bundle_test.go` for the authenticated bundle contract, picker defaults, omitted versus empty selections, forged scope, cross-org UID operations, encryption, stale leases and loss of authority before collection.
- [ ] T008 [P] [US1] Add React Testing Library coverage in `public/app/features/support-bundles/SupportBundles.test.tsx` for capabilities, org changes, progress, terminal errors, locked collectors, inert previews and sanitized clipboard output.
- [ ] T009 [P] [US1] Classify every registered collector against the FR-03 table in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, scope folder counts in `pkg/services/folder/folderimpl/folder.go` and filter plugin settings by owning org at their registration/collection site. Enforce defaults, mandatory exceptions and allowed IDs at submission and execution.
- [ ] T010 [P] [US1] Capture ordered post-filter events once per emitted line in a bounded per-process ring in `pkg/infra/log/log.go`. Select org-attributed or safe common events before truncating. Supply the mandatory log excerpt and collecting replica identity to the bundle writer.
- [ ] T011 [US1] Instrument actual CheckHealth HTTP exchanges using `pkg/api/datasources.go` context and `pkg/infra/httpclient/harcapture/harcapture.go`. Propagate check correlation across supported SDK/plugin transports, preserve client body consumption, and mark opaque results unavailable. Verify capture with transport fixtures in `pkg/infra/httpclient/harcapture/harcapture_test.go`.
- [ ] T012 [US1] Implement bounded concurrent target checks and HAR/summary output in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go` per [data-model.md](data-model.md) fields `Connectivity target.Bundle`, `Connectivity target.owning org`, `Connectivity target.data source UID or endpoint index`, `Connectivity target.display identifier`, `Connectivity target.ordered exchanges`, `Connectivity target.outcome`, `Connectivity target.DNS result`, `Connectivity target.IP`, `Connectivity target.status`, `Connectivity target.latency`, `Connectivity target.TLS expiry`, `Connectivity target.error`. Enforce selection membership, order, org-disambiguated filenames, HTTP(S), configured limits/proxy and destination checks at resolution and every redirect. Implement FR-07–09 timeout, hop and preview bounds, TLS details, nullable observations and independent failures.
- [ ] T013 [US1] Implement a common archive sink in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` that validates paths, masks sensitive settings with the FR-11 mask and strips reusable secrets across headers, URLs, bodies and logs before any output. Preserve tar.gz layout, stream through optional age encryption and publish only eligible sanitized inspection manifests.
- [ ] T014 [US1] Wire scoped creation, newest-first metadata, terminal polling, download, opaque manifest/file reads and deletion in `pkg/services/supportbundles/supportbundlesimpl/api.go` and `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`. Enforce expiry, encrypted download-only access, pending-delete protection, atomic invalidation and contract status codes.
- [ ] T015 [US1] Add Administration → Support navigation in `pkg/services/navtree/navtreeimpl/navtree.go`, routes in `public/app/routes/routes.tsx`, DTOs in `public/app/types/supportBundles.ts` and identity/org/scope-keyed requests in `public/app/features/support-bundles/state/actions.ts`. Clear stale data on switch and gate entry points on backend capabilities.
- [ ] T016 [US1] Extend `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx` with org inventory, selections, endpoints, progress, download and delete. Implement reusable summary table, JSON/log text, HAR list/details and safely shell-quoted Copy as cURL in `public/app/features/support-bundles/BundleViewer.tsx`.

## Phase 4: US2 — Keep instance support working (P1)

**Independent test** — Compare a pre-upgrade archive byte-for-byte at its original URL, submit a collector-only request and check instance/0 in Server admin → Support. Repeat legacy operations with the flag off.

- [ ] T017 [P] [US2] Add upgrade/contract tests in `pkg/services/supportbundles/supportbundlesimpl/legacy_test.go` using pre-upgrade KV fixtures, old pending writers, age bytes, existing counts and both server_admin_only settings. Verify original download behavior and collector-only 201 creation with flag on/off.
- [ ] T018 [P] [US2] Add server-admin picker and inventory coverage in `public/app/features/support-bundles/InstanceBundles.test.tsx` for all collectors, scope labels and legacy UI fallback.
- [ ] T019 [US2] Implement global KV fallback, terminal-only idempotent import, deduplicated inventory/counts and authoritative deletion across stores in `pkg/services/supportbundles/supportbundlesimpl/store.go`. Preserve historic bytes, names, times and UIDs, detect age from stored bytes and keep historic evidence download-only.
- [ ] T020 [US2] Preserve no-scope instance requests and original download route in `pkg/services/supportbundles/supportbundlesimpl/api.go`. Authorize the all-bundle inventory separately, preserve enabled instance collectors and handle same-UID data sources in different orgs in instance collections.
- [ ] T021 [US2] Wire Server admin → Support to the instance picker and all-scope inventory in `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`, retaining the original client flow on older or disabled backends.

## Phase 5: US3 — Share evidence with an engineer (P2)

**Independent test** — Open two links signed out. Browse and download across replicas, check per-link accounting, revoke one, then delete the bundle and verify all remaining access ends.

- [ ] T022 [P] [US3] Add grant API and SQL matrix tests in `pkg/services/supportbundles/supportbundlesimpl/share_test.go` for racing last-slot issuance, fixed expiry, retention after revocation, identical denial responses, encrypted/incomplete bundles and successful versus interrupted downloads.
- [ ] T023 [P] [US3] Add viewer and management coverage in `public/app/features/support-bundles/SharedBundle.test.tsx` for signed-out browsing, one-time URL display, link labels, revocation and encrypted/disabled states.
- [ ] T024 [US3] Implement grant schema, issuance, revocation and revision-checked retention/cleanup in `pkg/services/sqlstore/migrations/support_center.go` and `pkg/services/supportbundles/supportbundlesimpl/grants.go` per [data-model.md](data-model.md) fields `Share grant.Internal ID`, `Share grant.bundle UID`, `Share grant.unique digest`, `Share grant.optional label`, `Share grant.creator`, `Share grant.issued time`, `Share grant.fixed expiry`, `Share grant.revoked time`, `Share grant.download count`, `Share grant.last successful download`. Serialize against delete and cleanup, index digest/expiry, enforce cap and fixed deadlines at access time and return the secret only on issuance.
- [ ] T025 [US3] Add authenticated link management and public files/file/streamed archive handlers in `pkg/services/supportbundles/supportbundlesimpl/api.go`, and a minimal public shell route in `pkg/api/index.go`. Resolve each request afresh, scope file IDs, apply contract headers and uniform denial, suppress token exposure across logs/traces and update accounting only after a completed archive transfer.
- [ ] T026 [US3] Add row-level link creation, metadata, copy and revoke controls to `public/app/features/support-bundles/SupportBundles.tsx`. Mount the common viewer with a token-only adapter at `public/app/features/support-bundles/SharedBundle.tsx` without signed-in bootstrap, tracking or referrers.

## Phase 6: US4 — Collect debug evidence during an incident (P2)

**Independent test** — Preview a trusted four-hour recipe before applying it. Verify peer countdowns, restoration and exactly one bundle/link on failover. Repeat with stop, overlap, restart and invalid envelopes.

- [ ] T027 [P] [US4] Add verification/API tests in `pkg/services/supportbundles/supportbundlesimpl/recipes_test.go` with canonicalization vectors and independently signed fixtures covering both input methods, all four step types, expiry, malformed or altered documents, changed permissions and zero side effects on rejection.
- [ ] T028 [P] [US4] Add synctest timer/overlap cases and SQL matrix tests for stop/claim races, worker failure and idempotent apply in `pkg/services/supportbundles/supportbundlesimpl/runs_test.go`. Cover peer restart, local expiry during disconnect and one follow-up per run.
- [ ] T029 [P] [US4] Cover preview, explicit Apply, per-logger deadlines, stop and resulting bundle/link in `public/app/features/support-bundles/Recipes.test.tsx` for both scope pages.
- [ ] T030 [US4] Build the effective trust resolver in `pkg/services/supportbundles/supportbundlesimpl/publishers.go` for the verified production Grafana Labs Support anchor and configured keys, with scope-aware org lookup ready for US5. Implement [data-model.md](data-model.md) fields `Publisher.Tier`, `Publisher.org ID`, `Publisher.display name`, `Publisher.raw Ed25519 public key`, `Publisher.derived keyId`. Keep fixture keys confined to tests.
- [ ] T031 [US4] Implement shared strict JSON parser, RFC 8785 canonicalization, Ed25519 verification and whole-recipe validator in `pkg/services/supportbundles/supportbundlesimpl/recipes.go` using established Go libraries. Resolve current trust, authority, expiry, effective endpoints, collector set, deadlines and share/encryption eligibility at both verify and apply.
- [ ] T032 [US4] Transactionally persist runs, overrides and delayed work in `pkg/services/supportbundles/supportbundlesimpl/runs.go` and `pkg/services/sqlstore/migrations/support_center.go` per [data-model.md](data-model.md) fields `Recipe run.Unique run ID`, `Recipe run.recipe ID/title`, `Recipe run.verified publisher/key/tier`, `Recipe run.actor ID/login`, `Recipe run.scope/org`, `Recipe run.applied time`, `Recipe run.validated steps`, `Recipe run.status`, `Recipe run.optional due time`, `Recipe run.stop time`, `Recipe run.resulting bundle UID`, `Recipe run.optional reserved token digest`, `Recipe run.link ID`, `Recipe run.client application ID` and `Logger override.Run ID`, `Logger override.step ordinal`, `Logger override.logger`, `Logger override.level`, `Logger override.ordered application sequence`, `Logger override.starts/ends at`. Deduplicate application retries, reserve the future share digest and return its URL only on initial apply.
- [ ] T033 [US4] Add runtime overlay lookup to existing logger handles in `pkg/infra/log/log.go` and reconcile peers in `pkg/services/supportbundles/supportbundlesimpl/overrides.go`. Implement startup watermark, ordered revisions, local expiration and stop acknowledgements, restoring the next effective level.
- [ ] T034 [US4] Implement fenced follow-up processing in `pkg/services/supportbundles/supportbundlesimpl/runs.go`. Reauthorize at execution, combine required and requested evidence, create one scoped bundle and activate its reserved link on eligible publication. Serialize stop against pending work and publication and track timers separately from job status.
- [ ] T035 [US4] Expose verify/apply/status/stop per contract in `pkg/services/supportbundles/supportbundlesimpl/api.go`. Implement paste/upload, named publisher preview, instance-wide logger warning, explicit Apply, countdowns, Stop now and resulting bundle/link in `public/app/features/support-bundles/Recipes.tsx` on both Support routes. Keep the initial secret in the originating tab only.

## Phase 7: US5 — Trust an internal support publisher (P3)

**Independent test** — Enroll Kestrel L2 in org A and verify its named preview. Org B still rejects it. Remove the key between preview and Apply and confirm nothing runs.

- [ ] T036 [P] [US5] Add scoped publisher API and revalidation tests in `pkg/services/supportbundles/supportbundlesimpl/publishers_test.go` covering conflicting fingerprints, separate enrollment, immutable global trust, revoked keys and missing writer permission.
- [ ] T037 [P] [US5] Cover enrollment, trust tier, removal and named re-verification in `public/app/features/support-bundles/TrustedPublishers.test.tsx`.
- [ ] T038 [US5] Implement org trust rows and effective scope lookup in `pkg/services/sqlstore/migrations/support_center.go` and `pkg/services/supportbundles/supportbundlesimpl/publishers.go`. Wire scoped inventory and org-only add/remove endpoints in `pkg/services/supportbundles/supportbundlesimpl/api.go`, applying current publisher writer authority and scoped fingerprint uniqueness.
- [ ] T039 [US5] Add Administration → Support → Trusted publishers in `public/app/features/support-bundles/TrustedPublishers.tsx` and `public/app/routes/routes.tsx`, with named key enrollment, origin tiers, scoped removal and fresh verification after changes.

## Phase 8: Polish and release gates

- [ ] T040 [P] Implement FR-24 usage counts, registered-once duration histogram by scope, unlabeled successful share download counter and one sanitized service info event per specified action in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/metrics.go`. Verify registration, cardinality and fields against `contribute/backend/instrumentation.md`.
- [ ] T041 [P] Automate browser acceptance paths in `e2e-playwright/support-center.spec.ts` with two orgs, signed-out access, inert evidence, clipboard contents, large downloads and recipe controls. Follow repo frontend testing conventions.
- [ ] T042 Run the Go/SQL, Jest and browser matrix in `specs/001-support-center/quickstart.md`, including mixed versions and two replicas. Record SC-01–05 observations, actual four-hour trial and worker failover separately from accelerated timer tests. Qualify supported plugin transports and verify the production trust anchor before preview.
- [ ] T043 Stage release changes in `pkg/services/featuremgmt/registry.go` per FR-25. Keep nightly off and complete backend rollout before new writes. At 13.5 preview (2027-02-23) enable by default including Cloud, regenerate flags and validate client compatibility. At 13.6 GA (2027-04-20) remove the toggle and its call sites and regenerate. Preserve stored data and deadline cleanup through rollback.

## Dependencies and parallel execution

Setup → foundation → US1 and US2 (P1) → US3 → US4 → US5 → release gates. US2 compatibility fixtures can run alongside US1. Sequence changes to shared API, store and picker files. US3 uses the US1 viewer and archive. US4 uses US3 grant issuance. US4 can be accepted with a configured publisher before US5 adds org enrollment.

| Story | Parallel example |
| --- | --- |
| US1 | T007 and T008 cover separate layers. T009 and T010 implement independent evidence sources after the contract tests are in place. |
| US2 | T017 and T018 prepare legacy server and client fixtures independently. |
| US3 | T022 and T023 exercise the grant contract and public UI separately. |
| US4 | T027, T028 and T029 cover verification, scheduling and UI in separate files. |
| US5 | T036 and T037 cover trust and enrollment UI independently. |

## Implementation strategy

Deliver foundation and US1 as the org evidence MVP with the flag off by default. Use US2 as the compatibility gate before enabling the MVP. Add sharing, recipes, then org trust as individually verifiable increments. For each increment write the listed tests first, ship the additive backend before the frontend in separate PRs, and run the story's independent test before advancing.
