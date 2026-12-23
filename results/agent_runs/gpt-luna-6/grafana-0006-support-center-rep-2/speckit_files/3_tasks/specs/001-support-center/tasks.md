---
description: "Task list for Support Center implementation"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md, spec.md; research.md, data-model.md, contracts/, quickstart.md

**Tests**: Focused backend, API, integration, and frontend test tasks are included because the specification defines independent validation scenarios and the plan describes these test suites.

**Organization**: Tasks are grouped by user story to enable incremental implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it changes a separate file and has no incomplete-task dependency.
- **[Story]**: User story this task belongs to.
- Task descriptions include implementation or test file paths.

## Phase 1: Setup

**Purpose**: Register the feature and establish its administrator-controlled settings while retaining the existing support-bundle configuration.

- [ ] T001 Register the `supportCenter` feature toggle and generated toggle metadata in `pkg/services/featuremgmt/registry.go`, `pkg/services/featuremgmt/toggles_gen.go`, `pkg/services/featuremgmt/toggles_gen.json`, and `pkg/services/featuremgmt/toggles_gen.csv`.
- [ ] T002 [P] Add Support Center enablement, organization-bundle, sharing, endpoint-count, log-line, and link-lifetime defaults and descriptions in `conf/defaults.ini` and `conf/sample.ini`.
- [ ] T003 [P] Expose resolved Support Center settings and retain the legacy `supportBundlesEnabled` setting in `pkg/api/frontendsettings/frontendsettings.go` and `public/app/types/config.ts`.

---

## Phase 2: Foundational

**Purpose**: Add shared persistence, authorization, and service boundaries required before the story-specific features can be implemented.

- [ ] T004 Create and register the SQL migration and indexes for scoped bundle metadata, share links, trusted publishers, and recipe runs in `pkg/services/sqlstore/migrations/support_center_mig.go` and `pkg/services/sqlstore/migrations/migrations.go`.
- [ ] T005 Extend support-bundle service and collector contracts with explicit instance/organization scope and metadata in `pkg/services/supportbundles/interface.go` and `pkg/services/supportbundles/supportbundlesimpl/models.go`.
- [ ] T006 Add shared SQL-backed support-center metadata repository operations and transactional scope filtering in `pkg/services/supportbundles/supportbundlesimpl/store.go` and `pkg/services/supportbundles/supportbundlesimpl/metadata_store.go`.
- [ ] T007 Add scoped access-control actions and fixed reader/writer/publisher/recipe roles for organization and instance operations in `pkg/services/supportbundles/supportbundlesimpl/models.go`.
- [ ] T008 Add feature/configuration gates to authenticated Support Center API registration while keeping existing support-bundle routes available under their current settings in `pkg/services/supportbundles/supportbundlesimpl/api.go`.

**Checkpoint**: Feature registration, persistent metadata boundaries, scope representation, and authorization foundations are ready for user-story work.

---

## Phase 3: User Story 1 - Create an organization support bundle (Priority: P1) 🎯 MVP

**Goal**: Let an organization administrator create, list, inspect, download, and delete bundles scoped to the current organization, with standard environment data and bounded recent server logs.

**Independent Test**: As an organization administrator, create a default bundle and confirm it is visible only in the current organization, contains required standard data and recent logs, can be inspected and downloaded, and preserves the established collector-only create request for instance bundles.

### Tests for User Story 1

- [ ] T009 [P] [US1] Add service and API tests for current-organization scope derivation, cross-organization isolation, collector-only request compatibility, and bundle listing/deletion in `pkg/services/supportbundles/supportbundlesimpl/service_test.go` and `pkg/services/supportbundles/supportbundlesimpl/organization_api_test.go`.
- [ ] T010 [P] [US1] Add frontend tests for organization bundle list metadata, permission-aware create/delete actions, and creation defaults in `public/app/features/support-bundles/SupportBundles.test.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.test.tsx`.

### Implementation for User Story 1

- [ ] T011 [US1] Implement scoped bundle metadata, organization-context list/create/read/delete, newest-first summaries, and legacy KV record reads in `pkg/services/supportbundles/supportbundlesimpl/service.go`, `pkg/services/supportbundles/supportbundlesimpl/store.go`, and `pkg/services/supportbundles/supportbundlesimpl/api.go`; follow `data-model.md` fields Support Bundle.uid, Support Bundle.scope, Support Bundle.orgId, Support Bundle.state, Support Bundle.creatorId, Support Bundle.creator, Support Bundle.createdAt, Support Bundle.expiresAt, Support Bundle.selectedCollectors, Support Bundle.sizeBytes, Support Bundle.encrypted, Support Bundle.archiveKey, and Support Bundle.collectorInstanceId.
- [ ] T012 [US1] Classify registered collectors by scope, preserve existing collector UIDs and collector-only create payloads, and apply required/default selections in `pkg/services/supportbundles/interface.go`, `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, and `pkg/services/supportbundles/supportbundlesimpl/api.go`; follow `data-model.md` fields Collector.uid, Collector.displayName, Collector.description, Collector.scope, Collector.includedByDefault, Collector.default, and Collector.enabled.
- [ ] T013 [US1] Add bounded per-replica recent-log capture and expose the configured latest-line excerpt as an always-included collector in `pkg/infra/log/log.go`, `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, and `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`.
- [ ] T014 [US1] Add the canonical redaction stage before archive construction and safe archive-relative file inspection for complete, unencrypted bundles in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` and `pkg/services/supportbundles/supportbundlesimpl/files.go`; follow `data-model.md` fields Bundle File.path, Bundle File.contentType, Bundle File.sizeBytes, and Bundle File.content.
- [ ] T015 [P] [US1] Define shared TypeScript types for scoped bundles, collectors, file summaries, and Support Center settings in `public/app/types/supportBundles.ts`.
- [ ] T016 [US1] Extend the existing bundle list and create pages with scope selection, organization defaults, newest-first status/creator/size/expiry/share metadata, and permission-aware actions in `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`.
- [ ] T017 [US1] Add authenticated file-list and file-content viewer screens that render structured and text content safely in `public/app/features/support-bundles/SupportBundleViewer.tsx` and `public/app/features/support-bundles/SupportBundleFiles.tsx`, and register them in `public/app/routes/routes.tsx`.

**Checkpoint**: Organization administrators can complete and inspect a self-service bundle while existing collector-selection scripts remain compatible.

---

## Phase 4: User Story 2 - Check connectivity from Grafana (Priority: P1)

**Goal**: Run datasource and additional HTTP(S) checks from the Grafana server, retain independent outcomes, and show safe request and response diagnostics.

**Independent Test**: Create a bundle with one reachable and one failing target; verify both results include useful available details, the failure does not fail bundle collection, and copied cURL data contains no redacted credentials.

### Tests for User Story 2

- [ ] T018 [P] [US2] Add connectivity service and API tests for datasource results, endpoint URL/count validation, redirect/deadline/body limits, independent failures, and redaction in `pkg/services/supportbundles/supportbundlesimpl/connectivity_test.go` and `pkg/services/supportbundles/supportbundlesimpl/connectivity_api_test.go`.
- [ ] T019 [P] [US2] Add frontend tests for connectivity result tables, request details, and redacted Copy as cURL behavior in `public/app/features/support-bundles/ConnectivityViewer.test.tsx`.

### Implementation for User Story 2

- [ ] T020 [US2] Implement datasource health checks using Grafana's datasource/plugin health path and normalize per-source diagnostics in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go` and `pkg/api/datasources.go`; follow `data-model.md` fields Connectivity Result.id, Connectivity Result.targetType, Connectivity Result.targetId, Connectivity Result.targetName, Connectivity Result.status, Connectivity Result.statusCode, Connectivity Result.dnsResult, Connectivity Result.resolvedAddress, Connectivity Result.latencyMs, Connectivity Result.tlsCertificateExpiry, Connectivity Result.request, Connectivity Result.response, Connectivity Result.tlsCertificateChain, and Connectivity Result.failureReason.
- [ ] T021 [US2] Implement bounded HTTP(S) endpoint checks with redirect-target validation, per-endpoint deadlines, truncated response capture, and independent failure results in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go`.
- [ ] T022 [US2] Add request options, endpoint and datasource selection validation, connectivity result serialization, and redacted cURL generation to bundle creation and file output in `pkg/services/supportbundles/supportbundlesimpl/api.go`, `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`, and `pkg/services/supportbundles/supportbundlesimpl/connectivity.go`.
- [ ] T023 [P] [US2] Add connectivity request/response and result TypeScript types in `public/app/types/supportBundles.ts`.
- [ ] T024 [US2] Add connectivity selection controls and a result table with request details and Copy as cURL to `public/app/features/support-bundles/SupportBundlesCreate.tsx` and `public/app/features/support-bundles/ConnectivityViewer.tsx`.

**Checkpoint**: Each datasource and endpoint check is visible as an independent result, and unsafe or excessive endpoint selections are rejected before checks run.

---

## Phase 5: User Story 3 - Share a bundle with support (Priority: P1)

**Goal**: Create, inspect, revoke, and use expiring public share links for eligible bundles, with transactional active-link limits and download activity.

**Independent Test**: Create a share link for a completed unencrypted bundle, open it signed out, inspect and download files, then confirm revocation and expiry deny subsequent access and activity metadata updates.

### Tests for User Story 3

- [ ] T025 [P] [US3] Add transactional service/API tests for three-active-link enforcement, single-use token creation, expiry renewal, activity counts, revocation, deletion, and encrypted/incomplete bundle refusal in `pkg/services/supportbundles/supportbundlesimpl/sharing_test.go` and `pkg/services/supportbundles/supportbundlesimpl/sharing_api_test.go`.
- [ ] T026 [P] [US3] Add signed-out route tests for public file listing, safe file rendering, archive download, and invalid/revoked/expired token handling in `public/app/features/support-bundles/SupportBundleShare.test.tsx`.

### Implementation for User Story 3

- [ ] T027 [US3] Implement transactional share-link creation, token hashing, active-link limits, expiry renewal, download activity, revocation, and bundle-retention integration in `pkg/services/supportbundles/supportbundlesimpl/sharing.go` and `pkg/services/supportbundles/supportbundlesimpl/metadata_store.go`; follow `data-model.md` fields Share Link.id, Share Link.bundleUid, Share Link.label, Share Link.tokenHash, Share Link.createdBy, Share Link.createdAt, Share Link.expiresAt, Share Link.revokedAt, Share Link.downloadCount, and Share Link.lastDownloadedAt.
- [ ] T028 [US3] Add authenticated link-management endpoints and unauthenticated token-only public summary, file, and download endpoints with no-store/no-referrer headers in `pkg/services/supportbundles/supportbundlesimpl/api.go` and `pkg/services/supportbundles/supportbundlesimpl/sharing.go`.
- [ ] T029 [US3] Enforce retention through active links, revoke links on bundle deletion, and preserve ordinary retention for bundles without active links in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/store.go`.
- [ ] T030 [P] [US3] Add share-link metadata and public share response types in `public/app/types/supportBundles.ts`.
- [ ] T031 [US3] Add authenticated share-link management controls and the signed-out `/support/share/:token` viewer with safe text rendering in `public/app/features/support-bundles/SupportBundleShare.tsx`, `public/app/features/support-bundles/SupportBundleShareManagement.tsx`, and `public/app/routes/routes.tsx`.

**Checkpoint**: Eligible bundles can be shared without accounts; links stop granting access immediately after revocation, expiry, or bundle deletion.

---

## Phase 6: User Story 4 - Apply a trusted diagnostic recipe (Priority: P2)

**Goal**: Let administrators verify signed recipes, manage scoped trusted publishers, apply bounded temporary logging and scheduled diagnostics, and inspect or stop recipe runs.

**Independent Test**: Verify a valid recipe from a trusted publisher, review its actions, apply it, observe temporary logging and scheduled bundle status, then stop it and confirm only its logger overrides are restored.

### Tests for User Story 4

- [ ] T032 [P] [US4] Add recipe verification tests for valid, expired, malformed, invalid-signature, untrusted-publisher, and unsupported-version envelopes in `pkg/services/supportbundles/supportbundlesimpl/recipes_test.go`.
- [ ] T033 [P] [US4] Add recipe-run tests for logger expiry/stop/restart cleanup, delayed bundle creation, scope checks, and optional share creation in `pkg/services/supportbundles/supportbundlesimpl/recipe_runs_test.go`.
- [ ] T034 [P] [US4] Add publisher and recipe UI tests for publisher identity, proposed actions, countdowns, and Stop now behavior in `public/app/features/support-bundles/SupportCenterRecipes.test.tsx`.

### Implementation for User Story 4

- [ ] T035 [US4] Implement scoped trusted publisher CRUD, built-in Grafana Support trust, key fingerprint display, and publisher isolation in `pkg/services/supportbundles/supportbundlesimpl/recipes.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`; follow `data-model.md` fields Trusted Publisher.id, Trusted Publisher.scope, Trusted Publisher.orgId, Trusted Publisher.displayName, Trusted Publisher.publicKey, Trusted Publisher.createdBy, Trusted Publisher.createdAt, and Trusted Publisher.builtIn.
- [ ] T036 [US4] Implement versioned recipe envelope parsing, exact-payload Ed25519 verification, expiry/trust checks, and side-effect-free proposed-step validation in `pkg/services/supportbundles/supportbundlesimpl/recipes.go`; follow `data-model.md` fields Diagnostic Recipe.formatVersion, Diagnostic Recipe.publisherId, Diagnostic Recipe.expiresAt, Diagnostic Recipe.payload, Diagnostic Recipe.signature, and Diagnostic Recipe.steps.
- [ ] T037 [US4] Implement recipe apply, run-state persistence, delayed bundle scheduling, scoped endpoint/collector validation, and optional permitted share creation in `pkg/services/supportbundles/supportbundlesimpl/recipes.go`, `pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go`, and `pkg/services/supportbundles/supportbundlesimpl/metadata_store.go`; follow `data-model.md` fields Recipe Run.id, Recipe Run.recipePublisherId, Recipe Run.recipeDigest, Recipe Run.scope, Recipe Run.orgId, Recipe Run.startedBy, Recipe Run.startedAt, Recipe Run.state, Recipe Run.loggingChanges, Recipe Run.scheduledAt, Recipe Run.bundleUid, and Recipe Run.shareLinkId.
- [ ] T038 [US4] Implement owned temporary logger overrides capped at 1,440 minutes, automatic expiry restoration, idempotent Stop now restoration, and restart reconciliation in `pkg/infra/log/log.go` and `pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go`.
- [ ] T039 [US4] Add authenticated publisher, recipe verify/apply, run status, and stop endpoints with scope-aware permissions in `pkg/services/supportbundles/supportbundlesimpl/api.go`.
- [ ] T040 [P] [US4] Add publisher, signed recipe, recipe-run, step-status, and logging-countdown frontend types in `public/app/types/supportBundles.ts`.
- [ ] T041 [US4] Add publisher management, recipe review/apply, run status/countdowns, and Stop now pages in `public/app/features/support-bundles/SupportCenterRecipes.tsx` and register them in `public/app/routes/routes.tsx`.

**Checkpoint**: Verification remains side-effect free; applying trusted recipes produces bounded, scoped, observable runs that can be stopped safely.

---

## Phase 7: User Story 5 - Continue instance-wide support work (Priority: P2)

**Goal**: Preserve the established server-administrator bundle workflow and make legacy records available as instance-wide bundles.

**Independent Test**: As a server administrator, create an instance-wide bundle with eligible collectors and verify an existing legacy bundle remains listed and downloadable; with `server_admin_only` enabled, confirm non-server users cannot open instance management.

### Tests for User Story 5

- [ ] T042 [P] [US5] Add regression tests for instance-wide collector eligibility, server-admin-only access, legacy KV list/download behavior, and existing create payload compatibility in `pkg/services/supportbundles/supportbundlesimpl/api_test.go` and `pkg/services/supportbundles/supportbundlesimpl/store_test.go`.
- [ ] T043 [P] [US5] Add frontend tests for instance-scope navigation, collector selection, and server-admin-only visibility in `public/app/features/support-bundles/SupportBundles.test.tsx` and `public/app/core/navtree/buildNavTree.test.ts`.

### Implementation for User Story 5

- [ ] T044 [US5] Complete instance-wide list/create/delete behavior with all eligible collectors, required standard information, and legacy records treated as instance scope in `pkg/services/supportbundles/supportbundlesimpl/service.go`, `pkg/services/supportbundles/supportbundlesimpl/store.go`, and `pkg/services/supportbundles/supportbundlesimpl/api.go`.
- [ ] T045 [US5] Preserve the existing server-administration routes and apply `server_admin_only` visibility alongside organization-bundle navigation in `public/app/routes/routes.tsx` and `public/app/core/navtree/sections/help.navEntry.ts`.
- [ ] T046 [US5] Update instance-scope collector defaults and legacy bundle summaries without changing established collector IDs or the `{ "collectors": [...] }` request contract in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, `public/app/features/support-bundles/SupportBundlesCreate.tsx`, and `public/app/types/supportBundles.ts`.

**Checkpoint**: Server administrators retain instance-wide support workflows and pre-feature bundles while organization scope remains isolated.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close cross-story integration gaps and align implementation with the feature's validation scenarios and repository configuration.

- [ ] T047 [P] Add authorization and scope-isolation regression coverage across bundles, share links, publishers, and recipe runs in `pkg/services/supportbundles/supportbundlesimpl/access_control_test.go`.
- [ ] T048 Add frontend navigation and feature-toggle regression coverage for authenticated and signed-out routes in `public/app/routes/routes.test.tsx` and `public/app/core/navtree/buildNavTree.test.ts`.
- [ ] T049 Verify Support Center settings descriptions and defaults match the feature contract in `conf/defaults.ini`, `conf/sample.ini`, and `specs/001-support-center/quickstart.md`.
- [ ] T050 Validate the end-to-end scenarios in `specs/001-support-center/quickstart.md` across organization isolation, connectivity redaction, public sharing lifecycle, recipe trust, and instance administration.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; feature registration and settings can begin immediately.
- **Foundational (Phase 2)**: Depends on Setup; SQL metadata, scope contracts, authorization roles, and API gates block story implementation.
- **User Stories (Phases 3–7)**: Depend on the Foundational phase. US2 and US3 build on the shared bundle and file pipeline from US1; US4 uses scoped bundles, connectivity limits, and optional sharing; US5 preserves the instance path while using the shared scope model.
- **Polish (Phase 8)**: Depends on all selected stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; delivers the MVP bundle lifecycle.
- **US2 (P1)**: Starts after Phase 2 and uses US1's bundle collection/file pipeline; connectivity can be validated independently with seeded bundles.
- **US3 (P1)**: Starts after Phase 2 and uses US1's completed bundle/archive lifecycle; sharing can be validated independently with a seeded eligible bundle.
- **US4 (P2)**: Starts after Phase 2; scheduled recipes invoke the bundle, connectivity, and sharing capabilities from US1–US3.
- **US5 (P2)**: Starts after Phase 2 and integrates with US1's scope-aware bundle model; legacy listing/download can be validated independently.

### Within Each User Story

- Add the story's focused tests before its implementation tasks.
- Implement persistence and service behavior before exposing corresponding API/UI flows.
- Keep story-specific API, UI, and tests independently reviewable.
- Complete one story checkpoint before treating that increment as ready to deliver.

### Parallel Opportunities

- T002 and T003 can run in parallel after T001's feature name/settings contract is agreed.
- T004 and T005 can be developed in parallel; T006 and T007 follow their respective storage and scope contracts.
- Within each story, marked backend and frontend test tasks can be prepared in parallel because they use separate files.
- T015 and T016 can be split between frontend types and page work after the US1 API shape is set.
- T023 and T024, T030 and T031, and T040 and T041 can be split between frontend types and UI work after their corresponding API shapes are set.
- US2 and US3 implementation can proceed in parallel after US1's bundle lifecycle/API shape is stable; US5 regression work can proceed alongside either.

## Parallel Example: User Story 1

```bash
# Prepare backend and frontend story tests in separate files:
Task: "Add service and API tests for organization scope in pkg/services/supportbundles/supportbundlesimpl/service_test.go and api_test.go"
Task: "Add frontend list and create tests in public/app/features/support-bundles/SupportBundles.test.tsx and SupportBundlesCreate.test.tsx"

# Once the shared API shapes are agreed, divide the frontend types and page work:
Task: "Define scoped bundle and collector types in public/app/types/supportBundles.ts"
Task: "Extend the bundle list and create pages in public/app/features/support-bundles/SupportBundles.tsx and SupportBundlesCreate.tsx"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational prerequisites.
3. Complete Phase 3: User Story 1.
4. Validate organization scope, bundle creation, file inspection, download, and legacy request compatibility using the US1 tests and quickstart scenarios.
5. Deliver the organization bundle lifecycle as the first usable increment.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Add US1 for organization bundles and inspection.
3. Add US2 for server-side connectivity evidence.
4. Add US3 for public share links.
5. Add US4 for trusted diagnostic recipes.
6. Complete US5 compatibility checks and cross-cutting polish.

### Parallel Team Strategy

1. Complete Setup and Foundational tasks together.
2. After US1's shared bundle interfaces stabilize, divide US2 connectivity, US3 sharing, and US5 compatibility work across contributors.
3. Implement US4 after its bundle, connectivity, and optional sharing dependencies are available.

## Notes

- `[P]` tasks affect separate files and have no dependency on unfinished work.
- Story labels map directly to the user stories in `spec.md`.
- Field citations point to canonical constraints in `data-model.md`; implementers should follow those definitions rather than duplicating their constraint text.
- Preserve the existing `/api/support-bundles` route, collector UIDs, KV archives, tar.gz format, age encryption, and 72-hour retention behavior where specified.
