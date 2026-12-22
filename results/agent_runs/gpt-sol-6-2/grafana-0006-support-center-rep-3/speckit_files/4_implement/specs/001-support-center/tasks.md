# Tasks for Support Center

**Input** — [Specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/support-center.md), and [validation quickstart](quickstart.md).

Use repository-relative implementation paths. A [P] task can run alongside the other work named in its parallel example after its prerequisites land. File names for new code and tests are proposed implementation locations. Run backend and frontend changes as separate delivery slices behind the rollout gate.

## Phase 1 — Setup

- [X] T001 Register the opt-in `supportCenter` rollout flag in `pkg/services/featuremgmt/registry.go` and regenerate feature toggle artifacts with `make gen-feature-toggles`.
- [X] T002 [P] Add and validate the plan's independent Support Center settings and defaults in `conf/defaults.ini` and `pkg/setting/support_bundles.go`, including compatibility with the existing enabled, server-admin-only and encryption settings.

## Phase 2 — Foundational

- [X] T003 Define typed scope, bundle lifecycle and authenticated action checks in `pkg/services/supportbundles/interface.go` and `pkg/services/supportbundles/supportbundlesimpl/models.go`. Use the canonical definitions in [data-model.md](data-model.md) for Scope.kind, Scope.org ID, Bundle.UID, Bundle.scope, Bundle.creator ID/display name, Bundle.requested collector IDs and targets, Bundle.state, Bundle.created/completed/base-expiry timestamps, Bundle.archive size, Bundle.encryption mode, Bundle.builder replica, Bundle.sanitized failure summary and Bundle.originating recipe run. Derive org scope from the session, preserve legacy fixed grants and require explicit instance authority for cross-scope access. Grant current-org admin permissions by default when enabled, keep Editor and Viewer defaults empty and separate delegated reads, creation, deletion, share management and publisher management.
- [X] T004 [P] Register additive SQL migrations in `pkg/services/sqlstore/migrations/support_center.go` and `pkg/services/sqlstore/migrations/migrations.go` for new bundle metadata, separate archive bytes and fenced claims. Use the canonical definitions in [data-model.md](data-model.md) for Bundle.originating recipe run, Artifact.Bundle UID, Artifact.archive bytes and Job claim.target run or bundle, Job claim.claim owner, Job claim.lease deadline and Job claim.fencing generation. Preserve legacy KV during rollout.
- [X] T005 Implement scoped SQL listing, conditional state transitions, fenced archive publication and expiry/deletion checks in `pkg/services/supportbundles/supportbundlesimpl/bundle_store.go`. Merge org-zero KV compatibility records with unchanged UID references and legacy usage semantics. Prevent deleted compatibility records from reappearing with transactional deletion or tombstones. Preserve legacy error and timeout wire states.
- [X] T006 Wire the SQL-backed service and background worker lifecycle through `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/server/wire.go`, then run `make gen-go`. Export gated UI capabilities in `pkg/api/frontendsettings/frontendsettings.go`.

## Phase 3 — User Story 1, build a bundle for the current org (P1)

**Goal** — Create, review, download and delete scoped bundles while preserving authorized legacy instance workflows.

**Independent test** — Create and inspect a default bundle in one of two populated orgs. Verify the diagnostics, picker, isolation, delegated access and legacy instance download.

### Tests

- [X] T007 [P] [US1] Cover legacy and scoped collector, bundle, archive and file contracts, settings, compatibility retention and direct authorization on SQLite, PostgreSQL and MySQL in `pkg/services/supportbundles/supportbundlesimpl/bundle_api_test.go`.
- [X] T008 [P] [US1] Cover selected and unsupported health checks, endpoint policy and deadlines, bounded archives and seeded-secret and foreign-org log exclusion in `pkg/services/supportbundles/supportbundlesimpl/diagnostics_test.go`.
- [X] T009 [P] [US1] Add React Testing Library coverage for picker defaults, polling, failure, download-only state and safe viewer output in `public/app/features/support-bundles/SupportCenter.test.tsx`. Apply the repository frontend testing conventions in AGENTS.md.

### Implementation

- [X] T010 [P] [US1] Enforce required, default, opt-in and scope eligibility for pickers, manual requests and recipes in `pkg/services/supportbundles/supportbundlesimpl/collectors.go` and `pkg/services/supportbundles/bundleregistry/service.go`. Include org-filtered plugin and folder statistics and preserve eligible legacy collector IDs and content. Use [data-model.md](data-model.md) for Collector.stable ID, Collector.display label, Collector.allowed scopes, Collector.default/required/opt-in classification and Collector.implementation.
- [X] T011 [P] [US1] Implement one typed pre-persistence redaction and bounded artifact pipeline in `pkg/services/supportbundles/supportbundlesimpl/artifacts.go`. Mask sensitive setting keys, strip credentials and signed/session material, withhold ambiguous content, and use manifest-only safe reads. Use [data-model.md](data-model.md) for Artifact.Bundle UID, Artifact.archive bytes, Artifact.filename and format, Artifact.sanitized manifest and Artifact.content eligibility.
- [X] T012 [P] [US1] Add bounded structured log snapshots with trusted org attribution and explicit shared eligibility in `pkg/infra/log/support_excerpt.go`. Return a point-in-time excerpt for the collecting replica.
- [X] T013 [P] [US1] Reuse Grafana's normal scoped plugin health-check flow in `pkg/api/datasources.go` and implement bounded, observable exchange capture in `pkg/infra/httpclient/support_capture.go`. Preserve health results when HTTP captures are unavailable and validate explicit data source ownership.
- [X] T014 [P] [US1] Implement operator-approved credential-free GET checks in `pkg/infra/httpclient/support_endpoints.go`. Enforce the configured endpoint limit, existing outbound proxy policy and the contract's redirect and time bounds. Check approved destinations at resolution, connection and every redirect, including via a compatible proxy enforcement path.
- [X] T015 [US1] Assemble per-source and endpoint HARs and the connectivity summary through the artifact pipeline in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go`. Apply the contract's capture bounds, org-qualified identifiers and unavailable field indicators. Use [data-model.md](data-model.md) for Connectivity result.scope-qualified target identifier, Connectivity result.display name, Connectivity result.outcome, Connectivity result.status, Connectivity result.DNS outcome, Connectivity result.resolved address, Connectivity result.latency, Connectivity result.certificate expiry and Connectivity result.manifest reference to sanitized HAR.
- [X] T016 [US1] Reserve pending records, execute bounded collectors, include basic information with replica identity and the required scoped log excerpt, and publish sanitized artifacts or a visible failure in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`. Preserve archive naming and encryption. Run ordinary retention and fence retries and deletion against archive publication.
- [X] T017 [US1] Add both scoped collector, bundle, archive and manifest/file HTTP contracts in `pkg/services/supportbundles/supportbundlesimpl/api.go`. Gate each action and resource resolution, preserve legacy collector-only requests and download URLs, expose scope and org ID in creation responses and keep historical and encrypted archives download-only.
- [X] T018 [P] [US1] Build the reusable safe connectivity and file viewer in `public/app/features/support-bundles/BundleViewer.tsx`. Show summary rows and HAR list and details, render payloads as text and construct shell-quoted cURL from sanitized fields.
- [X] T019 [P] [US1] Add scoped RTK Query bundle endpoints and response types in `public/app/features/support-bundles/supportCenterApi.ts` and `public/app/types/supportBundles.ts` using the interface contract.
- [X] T020 [US1] Integrate scoped list, create, delete, detail and download flows into `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`. Display newest-first state, creator, size, expiry and share status, with scope for authorized instance lists. Poll pending records and expose failure state.
- [X] T021 [US1] Wire Administration and Server admin Support navigation and legacy route compatibility in `public/app/routes/routes.tsx`, `public/app/core/navtree/supportCenter.ts` and `pkg/services/navtree/navtreeimpl/support_center.go`.

## Phase 4 — User Story 2, share a finished bundle with support (P2)

**Goal** — Create labeled, revocable links and use the same safe viewer in a signed-out browser.

**Independent test** — Open an active link signed out, view files and download, verify usage and unchanged expiry, then revoke and retry all surfaces. Verify the fourth concurrent link is refused and encrypted bundles stay download-only.

### Tests

- [X] T022 [P] [US2] Cover authenticated share and signed-out contracts, concurrent fourth-link rejection, expiry, retention, revocation, deletion, encrypted states and usage accounting in `pkg/services/supportbundles/supportbundlesimpl/share_api_test.go`.
- [X] T023 [P] [US2] Cover labeled link management, one-time presentation, encrypted download-only behavior and signed-out rendering in `public/app/features/support-bundles/BundleShares.test.tsx`.

### Implementation

- [X] T024 [US2] Register the additive share table and active lookup indexes in `pkg/services/sqlstore/migrations/support_center.go`. Use [data-model.md](data-model.md) for Share link.independent link ID, Share link.bundle UID, Share link.unique token digest, Share link.sanitized optional label, Share link.created/expiry/revoked timestamps, Share link.download count and Share link.last download timestamp.
- [X] T025 [US2] Implement secure random token issuance, digest lookup, fixed lifetime, active-link ceiling and atomic usage accounting in `pkg/services/supportbundles/supportbundlesimpl/share_store.go`. Serialize issuance, revocation, deletion and cleanup against the bundle record using database time. Extend ordinary retention only through the latest active link.
- [X] T026 [US2] Implement scoped list, create and revoke plus public manifest, file and archive handlers in `pkg/services/supportbundles/supportbundlesimpl/share_api.go` and register signed-out routing in `pkg/api/support_center.go`. Reauthorize each request against shared state, enforce share gates and bundle eligibility, return uniform unavailable results and suppress caching, referrers and token logging across route, proxy and telemetry paths.
- [X] T027 [P] [US2] Build share management with metadata and one-time link display in `public/app/features/support-bundles/BundleShares.tsx` against the share contract.
- [X] T028 [P] [US2] Build the signed-out share page in `public/app/features/support-bundles/SharedBundle.tsx` using the shared safe viewer. Keep the token out of persisted client state.
- [X] T029 [US2] Connect share endpoints, management controls and the signed-out route in `public/app/features/support-bundles/supportCenterApi.ts`, `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/routes/routes.tsx`.

## Phase 5 — User Story 3, apply a verified diagnostic recipe (P3)

**Goal** — Manage org publisher trust and run verified, scoped temporary diagnostics with observable status.

**Independent test** — Register a test publisher, preview and apply a signed recipe, then verify countdowns, restoration on expiry and stop, and one scheduled bundle. Check invalid and foreign signatures and unavailable sharing.

### Tests

- [X] T030 [P] [US3] Cover publisher and recipe contracts, trust removal between preview and apply, strict parsing, canonical signature vectors, expiry, duplicates, scope and unsupported steps in `pkg/services/supportbundles/supportbundlesimpl/recipe_api_test.go`.
- [X] T031 [P] [US3] Cover cross-replica claims, restart, conflicts, local expiry, stop races, one scheduled bundle and independent sharing outcomes in `pkg/services/supportbundles/supportbundlesimpl/recipe_worker_test.go`. Use deterministic time control and `testing/synctest` for local concurrent behavior.
- [X] T032 [P] [US3] Cover publisher forms, preview-before-apply, countdowns, stop, collection and share results in `public/app/features/support-bundles/Recipes.test.tsx`.

### Implementation

- [X] T033 [US3] Register publisher, run and logger reservation migrations in `pkg/services/sqlstore/migrations/support_center.go`. Keep execution and lease state durable and support scoped uniqueness and conflict checks.
- [X] T034 [P] [US3] Implement scope-local publisher CRUD and shared trust resolution in `pkg/services/supportbundles/supportbundlesimpl/publishers.go`. Resolve the Grafana Labs key from authorized release configuration, expose built-in and configured keys as read-only and reject ambiguous matches. Use [data-model.md](data-model.md) for Trusted publisher.trust scope, Trusted publisher.name, Trusted publisher.public key, Trusted publisher.fingerprint prefix, Trusted publisher.origin type and Trusted publisher.creator and registration time.
- [X] T035 [P] [US3] Implement strict envelope parsing, RFC 8785 canonicalization, Ed25519 verification and normalized step validation in `pkg/services/supportbundles/supportbundlesimpl/recipe_validation.go`. Reuse scope, collector and endpoint policies. Reject malformed fields, duplicate members, expired or unsupported recipes, ineligible loggers and invalid step combinations before any effects.
- [X] T036 [P] [US3] Register eligible logging sites and implement replica-local scoped override reconciliation in `pkg/infra/log/support_overrides.go`. Require trusted org attribution and instance authority for global effects. Restore the prior effective level on expiry, stop or lost authorization lease and restore configured baseline after restart before reconciling active overrides. Use [data-model.md](data-model.md) for Logger override.run ID, Logger override.scope, Logger override.registered logger ID, Logger override.desired level and Logger override.start and expiry.
- [X] T037 [US3] Implement transactional apply, active-run deduplication, logger conflict reservations, stop and status in `pkg/services/supportbundles/supportbundlesimpl/recipe_store.go`. Recheck authorization, current trust and expiry at apply. Serialize stop with collection claims and cancel unstarted collection. Use [data-model.md](data-model.md) for Recipe run.run ID, Recipe run.canonical recipe digest, Recipe run.scope, Recipe run.publisher fingerprint and trusted type, Recipe run.actor, Recipe run.status, Recipe run.apply and stop times, Recipe run.validated steps, Recipe run.scheduled time and outcome and Recipe run.resulting bundle UID and share link ID.
- [X] T038 [US3] Reconcile logger overrides across serving replicas and execute scheduled collection in `pkg/services/supportbundles/supportbundlesimpl/recipe_worker.go` through the shared worker lifecycle. Resume eligible overrides after restart, reserve one bundle per run and fence claim retries and archive publication. Record sharing and collection independently, including disabled sharing and encryption.
- [X] T039 [US3] Register publisher, preview, apply, status, stop and run-share endpoints in `pkg/services/supportbundles/supportbundlesimpl/recipe_api.go`. Apply scoped permissions and issue the run share once through the normal share transaction for an authorized manager. Return metadata on later reads and support replacement after revocation through ordinary share management.
- [X] T040 [P] [US3] Build the paste/upload, verified preview, apply and status workflow in `public/app/features/support-bundles/Recipes.tsx` and `public/app/features/support-bundles/RecipeStatus.tsx` against the recipe contract, including per-step countdowns and unavailable sharing reasons.
- [X] T041 [P] [US3] Build org Trusted publishers management in `public/app/features/support-bundles/TrustedPublishers.tsx` against the publisher contract.
- [X] T042 [US3] Connect RTK Query, scope-aware navigation and access gates for recipes and publishers in `public/app/features/support-bundles/supportCenterApi.ts`, `public/app/routes/routes.tsx`, `public/app/core/navtree/supportCenter.ts` and `pkg/services/navtree/navtreeimpl/support_center.go`.

## Phase 6 — Polish and cross-cutting validation

- [X] T043 [P] Add operational metrics and structured audit events in `pkg/services/supportbundles/supportbundlesimpl/telemetry.go` and integrate them at creation, download, sharing, deletion and recipe application boundaries. Follow `contribute/backend/instrumentation.md`, use the plan's bounded scope/collector/publisher dimensions and capture bundle duration and share downloads. Log applicable identifiers and sanitized labels, identify account-free downloads and suppress bearer material.
- [X] T044 [P] Add Playwright coverage for all three independent stories in `e2e-playwright/support-center.spec.ts` using the fixture and scenarios in `specs/001-support-center/quickstart.md`.
- [X] T045 Extract UI translations using `make i18n-extract` for strings in `public/app/features/support-bundles/SupportBundles.tsx`, `public/app/features/support-bundles/BundleViewer.tsx`, `public/app/features/support-bundles/BundleShares.tsx`, `public/app/features/support-bundles/Recipes.tsx` and their companion screens.
- [X] T046 Run the targeted Go, SQL matrix, Jest, Playwright and two-replica restart and revocation checks from `specs/001-support-center/quickstart.md`. Verify audit output, secret exclusion, compatibility and the 95% within 60 seconds pilot fixture threshold.
- [ ] T047 At release milestones, update `pkg/services/featuremgmt/registry.go` and regenerate rollout artifacts for default-on 13.5 preview including Cloud and 13.6 GA flag removal. Use `specs/001-support-center/quickstart.md` to measure preview pilot completion, active-link download success and median ticket turnaround against the specification.

Local validation passed on SQLite, PostgreSQL, and MySQL. The three Playwright stories ran against a local Grafana instance with Chromium in a Playwright container. In the two-replica PostgreSQL fixture, 20 of 20 bundles finished within 60 seconds, with a maximum of 2.38 seconds. The fixture verified healthy and failing Graphite checks, secret exclusion, cross-replica revocation, and recipe resumption after restart.

T047 is scheduled for the 13.5 preview and 13.6 GA release milestones. The 13.4 rollout remains opt-in.

## Dependencies and execution order

```mermaid
flowchart LR
    A[Setup] --> B[Foundation]
    B --> C[US1 Scoped bundles and viewer]
    C --> D[US2 Sharing]
    C --> E[US3 Recipes and publishers]
    D --> E
    E --> F[Full validation and release milestones]
```

US2 uses US1's scoped bundle lifecycle and viewer. US3 uses US1's bundle, logging and target validation and US2's link issuance for its full acceptance. US3 publisher, signature and logging work can begin after the US1 policies are available while US2 progresses. Serialize story edits to shared migration, navigation and RTK Query files. Within each story, write contract and acceptance tests against the design before landing implementation. Integration follows the components it connects.

## Parallel examples

- **US1** — T007–T009 can be authored in separate test files. After foundation, T010–T014 can proceed in parallel. T018 and T019 can proceed together against the artifact and HTTP contracts before T020 integrates them.
- **US2** — T022 and T023 can be authored together. T027 and T028 can proceed in separate UI files once US1's viewer is available, alongside T024–T026 on the backend. T029 connects the flows.
- **US3** — T030–T032 can be authored together. T034–T036 edit separate files after the relevant US1 policies are ready. T040 and T041 can proceed together against the contract before T042.

## Implementation strategy

Deliver Setup, Foundation and US1 as the opt-in MVP. Check current-org isolation, legacy access, diagnostics and redaction before enabling US2. Deliver US2 after the signed-out and multi-replica access checks, then US3 after verifying logging restoration and scheduled work across replicas. Run cross-cutting validation before public preview and follow the planned release milestones.
