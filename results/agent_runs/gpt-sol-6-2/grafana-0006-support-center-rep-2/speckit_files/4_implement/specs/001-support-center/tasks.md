---
description: "Implementation tasks for Support Center"
---

# Tasks · Support Center

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and UI contract](contracts/http-and-ui.md), [recipe contract](contracts/recipe.md), and [validation guide](quickstart.md).

Paths in task descriptions are relative to the repository root. `[P]` marks work that can run alongside the paired task identified below once its prerequisites are ready. Story labels correspond to the specification. Write each story's regression tests before its implementation.

## Phase 1 · Setup

- [X] T001 [P] Register the `supportCenter` feature gate off by default for 13.4 in `pkg/services/featuremgmt/registry.go` and regenerate feature toggle outputs.
- [X] T002 [P] Define and validate Support Center settings in `conf/defaults.ini` and `pkg/setting/support_bundles.go` for org and share availability, lifetimes, log and endpoint budgets, approved destinations, archive encryption and instance publisher keys. Preserve legacy defaults.

## Phase 2 · Foundational

- [X] T003 [P] Register portable bundle, manifest and binary chunk migrations in `pkg/services/sqlstore/migrations/support_bundle_mig.go` and `pkg/services/sqlstore/migrations/migrations.go`, with indexes for ordered listing, expiry, due work and unique per-run publication.
- [X] T004 [P] Define lifecycle, scope, collector and artifact types in `pkg/services/supportbundles/supportbundlesimpl/models.go`. Apply [data-model.md](data-model.md) definitions for `Bundle.UID`, `Bundle.scope`, `Bundle.owner org`, `Bundle.collector org`, `Bundle.created/completed/expires times`, `Bundle.state`, `Bundle.selected collector IDs`, `Bundle.archive size and encoding`, `Bundle.safe error`, `Bundle.optional run ID`, `Artifact and file entry.Bundle UID`, `Artifact and file entry.artifact kind`, `Artifact and file entry.file ID`, `Artifact and file entry.safe display name`, `Artifact and file entry.content kind`, `Artifact and file entry.byte length`, `Artifact and file entry.ordered binary chunks`, `Collector.Stable ID`, `Collector.scope`, `Collector.required/default selection` and `Collector.capture functions`.
- [X] T005 Implement the shared SQL lifecycle in `pkg/services/supportbundles/supportbundlesimpl/sql_store.go` and `pkg/services/supportbundles/supportbundlesimpl/worker.go`. Use database UTC, bounded worker concurrency and chunk streaming, guarded lease reclaim and publication, parent-row serialization for deletion and cleanup, and bounded cleanup of unreachable staging chunks.
- [X] T006 Add scope resolution, action permissions, service-level resource checks and feature-gated API registration in `pkg/services/supportbundles/supportbundlesimpl/api.go` and `pkg/services/supportbundles/supportbundlesimpl/access.go`. Preserve fixed reader/writer identities, honor delegated org readers and server policy, and use the contract's status mappings and CSRF rules.
- [X] T007 Wire SQL, configuration and service dependencies in `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/sets.go`. Regenerate Wire and update `pkg/services/supportbundles/interface.go` and `pkg/services/supportbundles/supportbundlestest/fake.go` as required by callers.
- [X] T008 Implement allowlisted sanitization, safe manifest validation, persisted encoding and existing age encryption in `pkg/services/supportbundles/supportbundlesimpl/artifacts.go`. Apply the `Artifact and file entry` rules cited in T004 to all persisted outputs, including download archives.

## Phase 3 · US1 · Collect diagnostics for an org (P1, MVP)

**Goal** Give org admins a scoped workflow for collecting, inspecting and downloading diagnostics.

**Independent test** In a two-org fixture, create and download a default bundle, then run a datasource subset with an approved endpoint. Inspect the expected collectors, failure details, capture gaps and sanitized output. Try direct access from the other org and verify role restrictions.

- [X] T009 [P] [US1] Add service and HTTP contract tests for org ownership, delegated read access, editor/viewer denial, collector defaults, pending-to-terminal state, safe manifests and archive redaction in `pkg/services/supportbundles/supportbundlesimpl/org_api_test.go`.
- [X] T010 [P] [US1] Add bounded connectivity and log capture cases in `pkg/services/supportbundles/supportbundlesimpl/connectivity_test.go` and `pkg/infra/log/support_capture_test.go`, covering unsupported checks, DNS/TLS failures, timeouts, rejected redirects, capture limits, secret markers and empty or mismatched org logs.
- [X] T011 [P] [US1] Add org picker, polling, connectivity and inert-text viewer tests in `public/app/features/support-bundles/SupportCenter.test.tsx` using the repository frontend testing skill.
- [X] T012 [P] [US1] Implement the scope-aware registry and collector defaults in `pkg/services/supportbundles/bundleregistry/service.go` and `pkg/services/supportbundles/supportbundlesimpl/collectors.go`. Require basic info and logs, expose org-safe plugins and folder statistics, and keep existing collector IDs.
- [X] T013 [P] [US1] Capture bounded, replica-local excerpts at active levels in `pkg/infra/log/support_capture.go`. Filter org records by structured attribution, emit an explicit empty excerpt where needed, and pass records through the shared sanitization boundary.
- [X] T014 [P] [US1] Implement bounded datasource health capture and operator-approved GET checks in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go` and `pkg/services/supportbundles/supportbundlesimpl/endpoint_client.go`. Reuse current-org health authorization, enforce outbound policy and verified connected addresses on each hop, bound response capture and independent probe budgets, and build separate sanitized HARs for supported datasources and extra endpoints. Apply [data-model.md](data-model.md) definitions for `Connectivity result.Bundle`, `Connectivity result.target type`, `Connectivity result.safe display ID`, `Connectivity result.pass/fail`, `Connectivity result.reason`, `Connectivity result.optional HTTP status`, `Connectivity result.DNS result`, `Connectivity result.resolved IP`, `Connectivity result.duration`, `Connectivity result.TLS expiry`, `Connectivity result.capture completeness` and `Connectivity result.optional HAR file ID`.
- [X] T015 [US1] Integrate org-safe basic info, logs, collectors and connectivity in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` and expose the scoped collector, list, create, status, archive, file and delete routes in `pkg/services/supportbundles/supportbundlesimpl/bundles_api.go` per the HTTP contract. Sort newest first with the UID tiebreaker and report safe terminal errors.
- [X] T016 [US1] Add Administration → Support navigation and the org list, collector picker, creation, polling, download and delete flows in `pkg/services/navtree/navtreeimpl/admin.go`, `public/app/routes/routes.tsx`, `public/app/types/supportBundles.ts` and `public/app/features/support-bundles/SupportCenter.tsx`. Use existing Grafana UI and i18n conventions.
- [X] T017 [US1] Connect the safe viewer in `public/app/features/support-bundles/BundleViewer.tsx` to the org page in `public/app/features/support-bundles/SupportCenter.tsx`. Render the summary table, capture gaps and HAR request details as inert text. Offer shell-quoted Copy as cURL only for eligible sanitized exchanges and hide viewer controls for ineligible bundles.

## Phase 4 · US4 · Continue instance-wide support workflows (P1)

**Goal** Preserve upgrade and automation behavior and provide the server Support workflow.

**Independent test** Upgrade a fixture with a legacy archive, verify the original URL and checksum, submit the legacy collector-list request with the gate off and on, and confirm configured encryption produces a decryptable archive with viewer and share controls unavailable.

- [X] T018 [P] [US4] Add server and legacy contract tests in `pkg/services/supportbundles/supportbundlesimpl/legacy_api_test.go` for persisted UID compatibility, configurable admin gating, flag-off automation, instance defaults and encrypted archive access.
- [X] T019 [P] [US4] Add server picker and ineligible-control tests in `public/app/features/support-bundles/ServerSupport.test.tsx`.
- [X] T020 [US4] Implement legacy KV lookup, listing and expiry cleanup in `pkg/services/supportbundles/supportbundlesimpl/store.go` and preserve the legacy API in `pkg/services/supportbundles/supportbundlesimpl/api.go`. Apply [data-model.md](data-model.md) legacy rules for `Bundle.UID`, `Bundle.scope`, `Bundle.owner org` and `Bundle.created/completed/expires times`. Keep existing request shape, status and UID downloads, append scope/org on create, and keep legacy artifacts download-only.
- [X] T021 [US4] Add authorized instance creation, all-scope listing and guarded resource actions in `pkg/services/supportbundles/supportbundlesimpl/bundles_api.go` and `pkg/services/supportbundles/supportbundlesimpl/collectors.go`. Apply instance defaults and use the initiating admin's org for org collectors.
- [X] T022 [US4] Add Server admin → Support in `pkg/services/navtree/navtreeimpl/admin.go`, `public/app/routes/routes.tsx` and `public/app/features/support-bundles/ServerSupport.tsx`. Reuse the shared picker/list and retain the legacy routes and flag-off experience.

## Phase 5 · US2 · Share diagnostics with support (P2)

**Goal** Provide managed, revocable access for signed-out recipients.

**Independent test** Create three links for a completed bundle over 25 MB, reject a fourth, view and download while signed out, verify fixed expiry and download-only statistics, and verify expiry, revocation and deletion denial across replicas.

- [X] T023 [P] [US2] Add share contract and SQL race tests in `pkg/services/supportbundles/supportbundlesimpl/shares_api_test.go` and `pkg/services/supportbundles/supportbundlesimpl/shares_integration_test.go` for cross-org denial, eligibility, active limits, fixed expiry, counts, retention and immediate denial after mutations.
- [X] T024 [P] [US2] Add browser coverage in `e2e-playwright/support-center-share.spec.ts` for admin management, signed-out viewing, fragment handling and streamed archive downloads above 25 MB.
- [X] T025 [US2] Add portable share persistence and indexes in `pkg/services/sqlstore/migrations/support_bundle_mig.go` and transactional lifecycle logic in `pkg/services/supportbundles/supportbundlesimpl/shares.go`. Mint 256 random bits, return the link once, serialize admission and retention with parent writes, and apply [data-model.md](data-model.md) definitions for `Share.Share ID`, `Share.bundle UID`, `Share.secret digest`, `Share.optional label`, `Share.created/expires/revoked timestamps` and `Share.count and last download`.
- [X] T026 [US2] Expose authenticated share management and signed-out file and archive routes in `pkg/services/supportbundles/supportbundlesimpl/shares_api.go` and `pkg/api/api.go`. Enforce eligibility on every request, return uniform public 404s, set safe cache, referrer and content headers, and exclude bearer secrets from instrumentation.
- [X] T027 [US2] Add create, copy-once, metadata and revoke controls in `public/app/features/support-bundles/ShareManagement.tsx` and mount them on eligible org and server bundles in `public/app/features/support-bundles/SupportCenter.tsx` and `public/app/features/support-bundles/ServerSupport.tsx`.
- [X] T028 [US2] Register the signed-out shell in `public/app/routes/routes.tsx` and implement fragment consumption, history clearing, shared viewing and header-authenticated streaming downloads in `public/app/features/support-bundles/SharedBundle.tsx`.

## Phase 6 · US3 · Apply a signed diagnostic recipe (P3)

**Goal** Review trusted instructions and execute scoped, temporary diagnostics with visible progress.

**Independent test** Register an org publisher, verify and apply its signed recipe, check scoped logging and observe the resulting bundle and eligible share pickup. Exercise stop, expiry and replica restart independently. Submit invalid or untrusted inputs and verify zero effects.

- [X] T029 [P] [US3] Add strict envelope, canonical signing, trust, verify/apply and status contract tests in `pkg/services/supportbundles/supportbundlesimpl/recipes_api_test.go` and SQL reservation, pickup and lease reclaim cases in `pkg/services/supportbundles/supportbundlesimpl/recipes_integration_test.go`.
- [X] T030 [P] [US3] Test scoped logging, prior-level restoration, deadline enforcement during SQL interruption and restart cutoff in `pkg/infra/log/support_override_test.go` using controlled time and `testing/synctest`.
- [X] T031 [P] [US3] Add publisher management, recipe review/apply, countdown, stop and share pickup UI tests in `public/app/features/support-bundles/DiagnosticRecipes.test.tsx`.
- [X] T032 [US3] Implement publisher migrations and scoped trust in `pkg/services/sqlstore/migrations/support_bundle_mig.go` and `pkg/services/supportbundles/supportbundlesimpl/publishers.go`. Load Grafana Labs Support's key through verified release configuration and serialize publisher mutations with recipe admission. Apply [data-model.md](data-model.md) definitions for `Publisher.Fingerprint ID`, `Publisher.name`, `Publisher.public key`, `Publisher.scope/org` and `Publisher.type`.
- [X] T033 [US3] Implement side-effect-free strict decoding, RFC 8785 canonicalization, Ed25519 verification, step preview and shared apply validation in `pkg/services/supportbundles/supportbundlesimpl/recipes.go`. Enforce the recipe contract, including live trust, scope, expiry, logger and collector rules, endpoint approval and share permission before admission.
- [X] T034 [US3] Add persisted run, override and delayed work state in `pkg/services/sqlstore/migrations/support_bundle_mig.go` and `pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go`. Atomically reserve logger keys and enqueue work. Apply [data-model.md](data-model.md) definitions for `Recipe run.Run ID`, `Recipe run.actor`, `Recipe run.scope/collector org`, `Recipe run.verified publisher and type`, `Recipe run.payload digest`, `Recipe run.applied time`, `Recipe run.validated instructions`, `Recipe run.step state`, `Recipe run.due time`, `Recipe run.lease owner/deadline/generation`, `Recipe run.bundle UID`, `Recipe run.optional resulting share ID`, `Logging override.Run ID`, `Logging override.logger`, `Logging override.effective scope`, `Logging override.level`, `Logging override.start/deadline` and `Logging override.stopped time`.
- [X] T035 [US3] Reconcile overrides on each running replica in `pkg/infra/log/support_override.go` and `pkg/services/supportbundles/supportbundlesimpl/recipe_reconcile.go`. Support isolated org filters and authorized instance filters, honor stop and deadlines even through transient SQL failures, and restore configured levels at restart using a startup cutoff.
- [X] T036 [US3] Execute scheduled bundles through the existing scoped workflow in `pkg/services/supportbundles/supportbundlesimpl/worker.go` and implement one-time share pickup in `pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go`. Recheck live authorization, policy and eligibility, publish once per run, persist safe outcomes, and atomically record pickup and share digest. Keep scheduled work active after Stop now.
- [X] T037 [US3] Register publisher management, recipe verify/apply, run list/status, stop and pickup routes in `pkg/services/supportbundles/supportbundlesimpl/recipes_api.go` and enforce dedicated org publisher-writer and scoped run permissions in `pkg/services/supportbundles/supportbundlesimpl/access.go`.
- [X] T038 [US3] Integrate signed recipe paste/upload, publisher management, verified step review and run status cards in `public/app/features/support-bundles/DiagnosticRecipes.tsx`, `public/app/features/support-bundles/SupportCenter.tsx` and `public/app/features/support-bundles/ServerSupport.tsx`.

## Phase 7 · Polish and cross-cutting concerns

- [X] T039 [P] Add usage reporting, a scoped duration histogram, an aggregate download counter and structured lifecycle events in `pkg/services/supportbundles/supportbundlesimpl/telemetry.go` and cover committed-count and safe logging behavior in `pkg/services/supportbundles/supportbundlesimpl/telemetry_test.go`. Connect events at committed creation, deletion, share creation, admitted download and recipe apply boundaries. Preserve existing counts, follow `contribute/backend/instrumentation.md`, and keep resource identifiers, labels and secrets out of metric dimensions.
- [X] T040 [P] Add org, server and recipe acceptance journeys in `e2e-playwright/support-center.spec.ts` using the corresponding quickstart scenarios.
- [X] T041 Run focused backend, frontend and browser suites, SQLite and PostgreSQL/MySQL lifecycle checks and the HA quickstart. Record upgrade, replica failure/reclaim, authorization, artifact safety, telemetry and streaming results in `specs/001-support-center/quickstart.md`.
- [ ] T042 At the corresponding release milestones, enable the preview default including Cloud and remove the gate at GA in `pkg/services/featuremgmt/registry.go`, regenerating outputs and coordinating schema deployment before enabling new writes. Record first-attempt success, default duration and support follow-up comparisons against SC-001 through SC-006 in `specs/001-support-center/quickstart.md`.

## Dependencies and execution order

Setup → Foundation → US1 → US4 → US2 → US3 → cross-cutting validation and release milestones.

US1 delivers the reusable bundle surface. US4 extends it for server support and can be verified without shares or recipes. US2 management and recipient flows use completed bundles, with server integration following US4. US3 uses scoped collectors, persisted scheduling and the US2 share admission flow for optional pickup. Each phase can use fixtures to exercise its independent test. Story implementation follows its regression test tasks. Within each story, sequence shared-file edits by task ID.

## Parallel execution examples

| Phase | Work that can proceed together |
| --- | --- |
| Setup | T001 feature gate and T002 settings |
| Foundation | T003 migrations and T004 data types before T005 |
| US1 | T009–T011 test authoring, then T012–T014 registry, logs and connectivity before T015 |
| US4 | T018 backend contract tests and T019 server UI tests |
| US2 | T023 lifecycle tests and T024 signed-out browser tests |
| US3 | T029–T031 backend, logging and frontend tests |
| Polish | T039 telemetry implementation and T040 browser acceptance coverage |

## Implementation strategy

Deliver US1 as the MVP after setup and foundation. Run its independent test before extending the shared surface. Complete US4 compatibility before enabling the feature for existing installations, then deliver US2 and US3 in order. Keep backend and frontend changes in separate PRs with compatible interfaces. Run the full quickstart before enabling preview, then evaluate preview outcomes before removing the rollout gate.
