---
description: "Task list for Support Center implementation"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/support-center.openapi.yaml`, `quickstart.md`

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits separate files and has no unfinished task dependency.
- **[Story]**: User story this task implements; setup, foundational, and polish tasks omit this label.
- All tasks include concrete repository paths.

## Phase 1: Setup

**Purpose**: Register rollout/configuration controls used by all Support Center flows.

- [X] T001 Add the `supportCenter` feature toggle and regenerate its artifacts in `pkg/services/featuremgmt/registry.go`, `pkg/services/featuremgmt/toggles_gen.go`, `pkg/services/featuremgmt/toggles_gen.json`, and `pkg/services/featuremgmt/toggles_gen.csv`.
- [X] T002 Add `[support_bundles] log_lines=2000` and `share_links_enabled=true` defaults and parse them in `conf/defaults.ini` and `pkg/services/supportbundles/supportbundlesimpl/service.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared persistence, authorization, and service wiring required before story work.

- [X] T003 Add SQL migrations and durable row models for bundles, share links, trusted publishers, recipe runs/overrides, and shared work claims in `pkg/services/sqlstore/migrations/migrations.go`, `pkg/services/sqlstore/migrations/support_center_mig.go`, and `pkg/services/supportbundles/supportbundlesimpl/models.go`. Apply canonical field rules from `data-model.md`: Support Bundle.uid, Support Bundle.scope, Support Bundle.orgId, Support Bundle.state, Support Bundle.creatorId, Support Bundle.creator, Support Bundle.collectorIds, Support Bundle.createdAt, Support Bundle.expiresAt, Support Bundle.sizeBytes, Support Bundle.encrypted, Support Bundle.recipeRunId, Support Bundle.archiveKey; Share Link.id, Share Link.bundleUid, Share Link.tokenVerifier, Share Link.label, Share Link.createdAt, Share Link.expiresAt, Share Link.lastDownloadAt, Share Link.downloadCount, Share Link.revokedAt; Trusted Publisher.id, Trusted Publisher.scope, Trusted Publisher.orgId, Trusted Publisher.displayName, Trusted Publisher.keyId, Trusted Publisher.publicKey, Trusted Publisher.createdAt, Trusted Publisher.createdBy; Recipe Run and Temporary Override.id, Recipe Run and Temporary Override.recipeId, Recipe Run and Temporary Override.recipeSnapshot, Recipe Run and Temporary Override.scope, Recipe Run and Temporary Override.orgId, Recipe Run and Temporary Override.requestedBy, Recipe Run and Temporary Override.state, Recipe Run and Temporary Override.createdAt, Recipe Run and Temporary Override.scheduledAt, Recipe Run and Temporary Override.startedAt, Recipe Run and Temporary Override.finishedAt, Recipe Run and Temporary Override.bundleUid, Recipe Run and Temporary Override.overrides, Recipe Run and Temporary Override.failureCode.
- [X] T004 Implement indexed SQL metadata access and the shared-KV archive adapter, including legacy record reads, in `pkg/services/supportbundles/supportbundlesimpl/store.go` and `pkg/services/supportbundles/supportbundlesimpl/sql_store.go`.
- [X] T005 Implement atomic shared claims and lease recovery for pending bundle collection and scheduled recipe work in `pkg/services/supportbundles/supportbundlesimpl/work_queue.go` and register its background service in `pkg/services/supportbundles/supportbundlesimpl/service.go`.
- [X] T006 Add scoped bundle and publisher access-control actions, default organization-admin grants, and Grafana-admin-only instance actions in `pkg/services/supportbundles/supportbundlesimpl/models.go`, `pkg/services/accesscontrol/`, and `public/app/types/accessControl.ts`.
- [X] T007 Wire the SQL store, archive store, connectivity services, recipe services, and workers through `pkg/server/wire_core.go` and regenerate `pkg/server/bootstrap/wire/wire_gen.go`.

**Checkpoint**: Shared feature controls, storage, authorization, and service wiring are ready for user-story work.

---

## Phase 3: User Story 1 - Create an organization support bundle (Priority: P1) 🎯 MVP

**Goal**: Organization admins create scoped bundles with default diagnostic information, connectivity outcomes, redaction, inspection, and download.

**Independent Test**: As an organization admin, create an org bundle with defaults and a controlled endpoint; verify org-only visibility, required files, connectivity summary, redacted text inspection, and archive download.

### Tests for User Story 1

- [X] T008 [P] [US1] Add service/API coverage for org isolation, collector defaults, bundle state, required files, and redaction in `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go` and `pkg/services/supportbundles/supportbundlesimpl/api_test.go`.
- [X] T009 [P] [US1] Add React coverage for organization collector selection, bundle creation/listing, file inspection, connectivity details, and download in `public/app/features/support-bundles/SupportBundles.test.tsx`.

### Implementation for User Story 1

- [X] T010 [US1] Add collector scope, default, always-included, enablement, and archive-path metadata to `pkg/services/supportbundles/interface.go`, `pkg/services/supportbundles/bundleregistry/service.go`, and registrations in `pkg/services/folder/`, `pkg/services/ldap/`, `pkg/infra/usagestats/`, `pkg/login/social/`, and `pkg/services/user/`. Follow `data-model.md` Collector.uid, Collector.displayName, Collector.description, Collector.scope, Collector.includedByDefault, Collector.default, Collector.enabled, and Collector.result files.
- [X] T011 [US1] Implement scope-filtered collector listing, org-bound create/list/delete, legacy archive association, required basic-info and server-log collection, configurable log excerpt size, 72-hour retention, and completion state transitions in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`. Follow `data-model.md` Support Bundle.uid, Support Bundle.scope, Support Bundle.orgId, Support Bundle.state, Support Bundle.creatorId, Support Bundle.creator, Support Bundle.collectorIds, Support Bundle.createdAt, Support Bundle.expiresAt, Support Bundle.sizeBytes, Support Bundle.encrypted, Support Bundle.recipeRunId, and Support Bundle.archiveKey.
- [X] T012 [US1] Implement independent bounded datasource health checks and redacted HAR/result generation with per-exchange body limits in `pkg/services/supportbundles/supportbundlesimpl/connectivity/datasource.go`, `pkg/services/supportbundles/supportbundlesimpl/connectivity/har.go`, and `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`. Follow `data-model.md` Connectivity Result and Exchange.kind, Connectivity Result and Exchange.sourceId, Connectivity Result and Exchange.sourceName, Connectivity Result and Exchange.requestedUrl, Connectivity Result and Exchange.finalUrl, Connectivity Result and Exchange.status, Connectivity Result and Exchange.httpStatus, Connectivity Result and Exchange.dnsResult, Connectivity Result and Exchange.resolvedAddress, Connectivity Result and Exchange.latencyMs, Connectivity Result and Exchange.tlsExpiry, Connectivity Result and Exchange.exchanges, and Connectivity Result and Exchange.failureReason.
- [X] T013 [US1] Implement user endpoint GET checks with HTTP(S)-only validation, redirect limits, timeout, public-address validation at resolution and dial time, and continued collection after failures in `pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoint.go` and `pkg/services/supportbundles/supportbundlesimpl/connectivity/policy.go`.
- [X] T014 [US1] Implement authorized bundle file-list and text-file APIs, safe archive path handling, connectivity result/request detail APIs, and redacted Copy-as-cURL output in `pkg/services/supportbundles/supportbundlesimpl/api.go` and `pkg/services/supportbundles/supportbundlesimpl/viewer.go`.
- [X] T015 [US1] Extend the support-bundles UI with org/instance scope-aware creation, collector defaults, endpoint entry, newest-first bundle metadata, connectivity results, text viewer, and download in `public/app/features/support-bundles/SupportBundles.tsx`, `public/app/features/support-bundles/SupportBundlesCreate.tsx`, `public/app/features/support-bundles/SupportBundleViewer.tsx`, and `public/app/features/support-bundles/state/actions.ts`.

**Checkpoint**: An organization administrator can independently create, inspect, and download a redacted bundle for the current organization.

---

## Phase 4: User Story 2 - Share a bundle with support (Priority: P1)

**Goal**: Administrators issue, inspect, and revoke expiring unauthenticated links to completed unencrypted bundles.

**Independent Test**: Create a share link, inspect and download without signing in, then revoke it and verify access is denied; confirm encrypted bundles cannot be shared.

### Tests for User Story 2

- [X] T016 [P] [US2] Cover one-time token return, verifier-only storage, active-link limit, renewal, expiry, revocation, deletion, disabled sharing, and encrypted-bundle denial in `pkg/services/supportbundles/supportbundlesimpl/share_test.go` and `pkg/services/supportbundles/supportbundlesimpl/api_test.go`.
- [X] T017 [P] [US2] Cover share creation, link metadata, revocation, signed-out viewer, and encrypted-bundle UI states in `public/app/features/support-bundles/SupportBundleShares.test.tsx` and `public/app/features/support-bundles/SupportBundleShared.test.tsx`.

### Implementation for User Story 2

- [X] T018 [US2] Implement transactional share creation/list/revocation with random one-time bearer tokens, one-way verifiers, three-active-link enforcement, seven-day inactivity renewal, and bundle-retention extension in `pkg/services/supportbundles/supportbundlesimpl/shares.go`. Follow `data-model.md` Share Link.id, Share Link.bundleUid, Share Link.tokenVerifier, Share Link.label, Share Link.createdAt, Share Link.expiresAt, Share Link.lastDownloadAt, Share Link.downloadCount, and Share Link.revokedAt.
- [X] T019 [US2] Implement unauthenticated share metadata, file inspection, and archive download handlers with immediate expiry/revocation/deletion checks, disabled-link enforcement, token-log redaction, `no-store`, and `no-referrer` headers in `pkg/services/supportbundles/supportbundlesimpl/share_api.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`.
- [X] T020 [US2] Add authenticated share management controls, one-time URL display, link activity metadata, revoke action, and signed-out shared-bundle viewer routes in `public/app/features/support-bundles/SupportBundleShares.tsx`, `public/app/features/support-bundles/SupportBundleShared.tsx`, `public/app/routes/routes.tsx`, and `public/app/core/navtree/sections/help.navEntry.ts`.

**Checkpoint**: A valid share holder can inspect/download an unencrypted bundle without an account, and revoked/expired/deleted links are denied.

---

## Phase 5: User Story 3 - Apply a trusted diagnostic recipe (Priority: P2)

**Goal**: Admins preview and apply verified recipes that perform bounded diagnostics, temporary runtime logging changes, and delayed bundle creation.

**Independent Test**: Preview and apply a valid trusted recipe; verify publisher and steps before apply, observe and stop a temporary override, and verify the scheduled bundle and requested share link are created once.

### Tests for User Story 3

- [X] T021 [P] [US3] Cover canonical signature verification, trust/expiry/schema/step rejection before side effects, override restore, stop idempotence, countdown, and restart/HA schedule recovery in `pkg/services/supportbundles/supportbundlesimpl/recipes/recipes_test.go` and `pkg/services/supportbundles/supportbundlesimpl/recipes/runner_test.go`.
- [X] T022 [P] [US3] Cover recipe paste/upload preview, publisher/step review, apply, run countdown, stop, and scheduled bundle status in `public/app/features/support-bundles/SupportCenterRecipes.test.tsx`.

### Implementation for User Story 3

- [X] T023 [US3] Implement versioned recipe decoding, input bounds, RFC 8785 canonical payload verification with Ed25519, applicable-scope trust lookup, expiry checks, and strict step/collector/log-level/endpoint validation in `pkg/services/supportbundles/supportbundlesimpl/recipes/verify.go` and `pkg/services/supportbundles/supportbundlesimpl/recipes/schema.go`. Follow `data-model.md` Diagnostic Recipe.schemaVersion, Diagnostic Recipe.recipeId, Diagnostic Recipe.title, Diagnostic Recipe.summary, Diagnostic Recipe.publisherKeyId, Diagnostic Recipe.expiresAt, Diagnostic Recipe.steps, and Diagnostic Recipe.signature.
- [X] T024 [US3] Implement the supported runtime log-level override manager, durable previous-level/expiry state, automatic restoration, restart reconciliation, and early stop in `pkg/services/supportbundles/supportbundlesimpl/recipes/log_overrides.go` and `pkg/services/log/`.
- [X] T025 [US3] Implement durable recipe-run creation, countdown/status, shared scheduled-work claims, idempotent recipe execution, same-scope bundle creation with recipe endpoints/collectors, optional share creation, and missing-org failure handling in `pkg/services/supportbundles/supportbundlesimpl/recipes/runner.go` and `pkg/services/supportbundles/supportbundlesimpl/work_queue.go`. Follow `data-model.md` Recipe Run and Temporary Override.id, Recipe Run and Temporary Override.recipeId, Recipe Run and Temporary Override.recipeSnapshot, Recipe Run and Temporary Override.scope, Recipe Run and Temporary Override.orgId, Recipe Run and Temporary Override.requestedBy, Recipe Run and Temporary Override.state, Recipe Run and Temporary Override.createdAt, Recipe Run and Temporary Override.scheduledAt, Recipe Run and Temporary Override.startedAt, Recipe Run and Temporary Override.finishedAt, Recipe Run and Temporary Override.bundleUid, Recipe Run and Temporary Override.overrides, and Recipe Run and Temporary Override.failureCode.
- [X] T026 [US3] Implement recipe preview/apply/list/stop APIs and scope permission checks in `pkg/services/supportbundles/supportbundlesimpl/recipes/api.go` and register `/api/support-center/recipes` routes in `pkg/services/supportbundles/supportbundlesimpl/api.go`.
- [X] T027 [US3] Add recipe submit/preview/apply screens, plain-language reviewed steps, publisher identity, active-run countdown/status, and stop controls in `public/app/features/support-bundles/SupportCenterRecipes.tsx`, `public/app/features/support-bundles/state/actions.ts`, and `public/app/routes/routes.tsx`.

**Checkpoint**: A valid recipe is verified before application, bounded actions execute in its authorized scope, and temporary changes recover on stop, expiry, or restart.

---

## Phase 6: User Story 4 - Manage trusted recipe publishers (Priority: P2)

**Goal**: Organization admins manage isolated trusted publisher keys; instance admins manage instance trust; built-in Grafana Labs Support trust is available.

**Independent Test**: Add a publisher in one organization, verify it is trusted there and not in another, remove it, and confirm later previews reject its recipes.

### Tests for User Story 4

- [ ] T028 [P] [US4] Cover publisher validation, duplicate key rejection, org isolation, removal, built-in trust, and instance-scope permissions in `pkg/services/supportbundles/supportbundlesimpl/recipes/publishers_test.go`.
- [X] T029 [P] [US4] Cover listing, adding, naming, and removing trusted publishers in `public/app/features/support-bundles/SupportCenterPublishers.test.tsx`.

### Implementation for User Story 4

- [ ] T030 [US4] Implement scoped publisher list/add/remove operations, public-key validation, duplicate detection, audit metadata, built-in Grafana Labs Support key seeding, and trust lookup integration in `pkg/services/supportbundles/supportbundlesimpl/recipes/publishers.go`. Follow `data-model.md` Trusted Publisher.id, Trusted Publisher.scope, Trusted Publisher.orgId, Trusted Publisher.displayName, Trusted Publisher.keyId, Trusted Publisher.publicKey, Trusted Publisher.createdAt, and Trusted Publisher.createdBy.
- [X] T031 [US4] Implement organization and instance publisher-management API handlers with explicit permission/scope enforcement in `pkg/services/supportbundles/supportbundlesimpl/recipes/publishers_api.go` and register `/api/support-center/publishers` routes in `pkg/services/supportbundles/supportbundlesimpl/api.go`.
- [X] T032 [US4] Add trusted publisher management UI for listing, adding display names/keys, and removing keys in `public/app/features/support-bundles/SupportCenterPublishers.tsx`, `public/app/features/support-bundles/state/actions.ts`, and `public/app/routes/routes.tsx`.

**Checkpoint**: Trust changes are limited to their configured organization or authorized instance scope and affect subsequent recipe verification.

---

## Phase 7: User Story 5 - Create an instance-wide support bundle (Priority: P2)

**Goal**: Server administrators retain the existing instance-wide support workflow and legacy collector-only clients while org administrators remain org-scoped.

**Independent Test**: As a Grafana admin, create and manage an instance bundle with all applicable collectors; verify its instance scope and download. Confirm legacy `{collectors: [...]}` requests still work and org users cannot access instance bundles.

### Tests for User Story 5

- [X] T033 [P] [US5] Cover legacy create request compatibility, instance collector set, server-admin-only behavior, and org-to-instance access denial in `pkg/services/supportbundles/supportbundlesimpl/legacy_api_test.go`.
- [X] T034 [P] [US5] Cover instance scope selection and server-admin-only navigation/actions in `public/app/features/support-bundles/SupportBundles.test.tsx` and `public/app/core/navtree/buildNavTree.test.ts`.

### Implementation for User Story 5

- [X] T035 [US5] Preserve collector-only legacy request semantics, default scope resolution, instance-wide collector validation, existing archive download behavior, and `server_admin_only` enforcement in `pkg/services/supportbundles/supportbundlesimpl/api.go`, `pkg/services/supportbundles/supportbundlesimpl/service.go`, and `pkg/services/navtree/navtreeimpl/navtree.go`.
- [X] T036 [US5] Complete instance-admin collector selection and instance bundle management UI while preserving existing support-bundle routes and script/API compatibility in `public/app/features/support-bundles/SupportBundles.tsx`, `public/app/features/support-bundles/SupportBundlesCreate.tsx`, `public/app/routes/routes.tsx`, and `public/app/core/navtree/sections/help.navEntry.ts`.

**Checkpoint**: Existing server-admin bundle workflows remain usable, and instance bundle data remains distinct from organization data.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate the integrated feature against the documented operational scenarios.

- [X] T037 [P] Update the Support Center operator and API documentation for scope permissions, config options, redaction, share-link behavior, recipe trust, and recovery in `docs/sources/administration/support-center.md` and `docs/sources/developers/http_api/support-center.md`.
- [ ] T038 Run the manual single-server and HA scenarios in `specs/001-support-center/quickstart.md`, including migrations, endpoint safety, redaction, share expiry/revocation, encryption, recipe recovery, and organization isolation.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the rollout toggle and settings.
- **Foundational (Phase 2)**: Depends on Setup; blocks all story implementation because storage, authorization, and service wiring are shared prerequisites.
- **User Story 1 (Phase 3)**: Depends on Foundational; creates the bundle lifecycle and viewer used by later stories.
- **User Story 2 (Phase 4)**: Depends on User Story 1 bundle creation, redaction, viewer, and download behavior.
- **User Story 3 (Phase 5)**: Depends on User Story 1 collection/connectivity and User Story 4 publisher trust operations; recipe-run persistence and worker foundations are in Phase 2.
- **User Story 4 (Phase 6)**: Depends on Foundational publisher persistence and authorization; can proceed alongside User Story 1/2. Complete publisher verification integration before applying organization recipes in User Story 3.
- **User Story 5 (Phase 7)**: Depends on Foundational scope authorization and User Story 1 collector/bundle lifecycle; maintains the existing instance workflow.
- **Polish (Phase 8)**: Depends on all desired stories being integrated.

### User Story Dependencies

- **US1 (P1)**: Foundational only; independent MVP.
- **US2 (P1)**: US1 bundle viewer and completed archive lifecycle.
- **US3 (P2)**: US1 bundle/connectivity services and US4 publisher verification/trust management.
- **US4 (P2)**: Foundational only; publisher management can be developed independently of the bundle UI work.
- **US5 (P2)**: US1 shared scoped bundle lifecycle; preserves backward compatibility.

### Parallel Opportunities

- T001 and T002 can be done in parallel.
- After Foundational completes, US1 (T008–T015) and US4 (T028–T032) can start in parallel; US5 test/UI work can begin after the common bundle API contracts stabilize.
- Within US1, T008 and T009 are parallel; datasource capture (T012) and endpoint probing (T013) can proceed in parallel after the connectivity contract is defined.
- Within US2, backend share lifecycle tests (T016), frontend tests (T017), and UI work isolated to share components (T020) can proceed in parallel after US1 viewer contracts are stable.
- Within US3, verification tests (T021) and frontend tests (T022) can proceed in parallel; recipe validation, log override management, and UI work can be split by their listed files after shared recipe types are agreed.
- Within US4, T028 and T029 can proceed in parallel; publisher persistence/API and publisher UI can proceed in parallel after the API contract is fixed.
- US2 and US5 can proceed in parallel once US1 core service behavior is stable; US3 recipe application must wait for US4 trust verification integration.

### Parallel Example: User Story 1

```bash
# Implement independently scoped test files:
Task: "Add service/API coverage for org isolation and bundle lifecycle in pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go and api_test.go"
Task: "Add UI coverage for organization bundle flows in public/app/features/support-bundles/SupportBundles.test.tsx"

# After the connectivity record contract is agreed, split independent probe implementations:
Task: "Implement datasource health checks and redacted HAR capture in pkg/services/supportbundles/supportbundlesimpl/connectivity/datasource.go and har.go"
Task: "Implement validated endpoint GET checks in pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoint.go and policy.go"
```

### Implementation Strategy

#### MVP First (User Story 1)

1. Complete Phase 1 setup and Phase 2 shared prerequisites.
2. Complete Phase 3 to let an organization admin create, inspect, and download an org bundle.
3. Validate US1 against its independent test criteria and the org isolation/redaction checks.
4. Deliver US1 as the first usable increment; continue with sharing and recipes in later increments.

#### Incremental Delivery

1. Setup and Foundational phases establish toggle, storage, permissions, and HA claims.
2. Add US1 bundle collection and inspection, then validate independently.
3. Add US2 anonymous sharing and validate lifecycle enforcement.
4. Add US4 trust administration, then US3 signed recipe execution.
5. Add US5 instance workflow compatibility and finish with quickstart validation.

#### Parallel Team Strategy

1. Complete Setup and Foundational tasks together.
2. Split US1 backend and UI tests/implementation after API and collector contracts are agreed.
3. In parallel, implement US4 publisher trust and management; start US2 once US1 viewer behavior is stable.
4. Implement US3 after bundle collection and publisher trust APIs are available; implement US5 against the same scope contract.

## Notes

- `[P]` marks tasks that can be done concurrently without editing the same files or depending on unfinished work.
- `[US#]` maps implementation and test tasks to the corresponding feature story.
- The SQL metadata store owns queryable lifecycle records; shared KV continues to hold archive bytes.
- Endpoint probes must validate each redirect target and resolved address at dial time; datasource checks retain their configured health-check path.
- Every archive and preview must be redacted before persistence or distribution; text and response bodies remain inert in the viewer.

### Outstanding validation inputs

- T028 and T030 need the release-managed Grafana Labs Support Ed25519 public key. No key was available in the repository or feature inputs, so no key was invented or seeded.
- T038's manual single-server and two-node HA scenarios were not run in this environment. Focused automated checks cover migrations, scoped access, redaction, share lifecycle, recipe overrides, and work-claim lease recovery.
