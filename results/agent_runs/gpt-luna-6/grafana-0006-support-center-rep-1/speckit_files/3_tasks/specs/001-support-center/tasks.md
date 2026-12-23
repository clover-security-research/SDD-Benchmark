---

description: "Task list for the Support Center feature"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/, and quickstart.md

**Tests**: Include targeted Go and frontend tests because the repository guidance requires tests for new functionality. The quickstart also defines manual and HA scenarios.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because the task edits separate files and has no incomplete-task dependency
- **[Story]**: User story served by the task
- Every task names the source, test, or configuration file to change

## Path Conventions

Paths are repository-root relative. The feature extends the existing Go support-bundle service and React support-bundles feature described in `plan.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register feature rollout and configurable limits used across the Support Center.

- [ ] T001 Add the `supportCenter` feature toggle metadata in `pkg/services/featuremgmt/toggles_gen.csv` and regenerate `pkg/services/featuremgmt/toggles_gen.go` using the repository feature-toggle workflow
- [ ] T002 Add Support Center organization-bundle, sharing, share-expiry, endpoint-count, and server-log-line defaults in `conf/defaults.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared persistence, authorization identifiers, and service wiring required before story implementation.

- [ ] T003 Create SQL migrations for share, publisher, recipe-run/action, and audit records in `pkg/services/sqlstore/migrations/support_center_mig.go` and register them in `pkg/services/sqlstore/migrations/migrations.go`
- [ ] T004 [P] Define shared Support Center persistence interfaces and relational record types in `pkg/services/supportbundles/supportbundlesimpl/support_center_store.go`, citing `data-model.md` Support bundle.scope, Support bundle.organization ID, Support bundle.state, Support bundle.expiry time, Share link.protected credential digest, Recipe publisher.key fingerprint ID, Recipe run.run ID, and Support Center audit event.event ID
- [ ] T005 [P] Add Support Center access-control action identifiers and organization/server scope permissions in `pkg/services/supportbundles/supportbundlesimpl/models.go`
- [ ] T006 Wire the shared Support Center store and service dependencies in `pkg/server/wire.go` and generated `pkg/server/bootstrap/wire/wire_gen.go`
- [ ] T007 Add migration coverage for Support Center relational tables in `pkg/services/sqlstore/migrations/migrations_test.go`

**Checkpoint**: Shared storage, feature configuration, and authorization identifiers are ready for story work.

---

## Phase 3: User Story 1 - Create an org support bundle (Priority: P1) 🎯 MVP

**Goal**: Organization admins create, list, inspect, download, and delete bundles that contain only diagnostics for their organization.

**Independent Test**: In a two-organization setup, create a default bundle as an org admin, inspect its scope and contents, verify the other organization cannot access it, and confirm encrypted content is download-only.

### Tests for User Story 1

- [ ] T008 [P] [US1] Add service and API tests for organization bundle authorization, collection isolation, legacy scope interpretation, and lifecycle in `pkg/services/supportbundles/supportbundlesimpl/support_center_test.go`
- [ ] T009 [P] [US1] Add React tests for organization bundle list, creation, detail, and encrypted viewer behavior in `public/app/features/support-bundles/SupportCenter.test.tsx`

### Implementation for User Story 1

- [ ] T010 [US1] Extend bundle and collector domain types with scope, organization, creator, state, selected collectors, source replica, and expiry metadata in `pkg/services/supportbundles/interface.go`, citing `data-model.md` Support bundle.scope, Support bundle.organization ID, Support bundle.creator identity, Support bundle.state, Support bundle.expiry time, Support bundle.selected collector IDs, Support bundle.creation replica ID, Collector.scope, Collector.always-included flag, and Collector.default-selected flag
- [ ] T011 [US1] Implement organization-scoped bundle creation, listing, retrieval, deletion, legacy-record fallback, and scope-filtered collection in `pkg/services/supportbundles/supportbundlesimpl/service.go`, citing `data-model.md` Support bundle.scope, Support bundle.organization ID, Support bundle.state, Support bundle.expiry time, Collector.scope, Collector.always-included flag, Collector.default-selected flag, and Collector.execution callback
- [ ] T012 [P] [US1] Mark existing collectors as organization-scoped or instance-scoped and register the always-included environment and server-log collectors in `pkg/services/supportbundles/bundleregistry/service.go`, citing `data-model.md` Collector.scope, Collector.always-included flag, Collector.default-selected flag, and Collector.execution callback
- [ ] T013 [US1] Add organization-aware bundle API handlers and preserve the existing collectors-only create request in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [ ] T014 [US1] Implement environment metadata, creator-replica identity, recent server-log collection, and sensitive-setting redaction in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, citing `data-model.md` Collector.execution callback, Collector.always-included flag, and the collector validation rules for server-log inclusion and sensitive-setting redaction
- [ ] T015 [P] [US1] Add frontend API models and client calls for scoped bundle and collector operations in `public/app/types/supportBundles.ts` and `public/app/features/support-bundles/api.ts`
- [ ] T016 [US1] Implement organization bundle list and creation views in `public/app/features/support-bundles/SupportCenter.tsx`
- [ ] T017 [US1] Implement bundle detail, file listing, inert text/JSON viewer, and encrypted-bundle download-only behavior in `public/app/features/support-bundles/BundleViewer.tsx`
- [ ] T018 [US1] Add authenticated Support Center routes and organization-aware Help navigation visibility in `public/app/routes/routes.tsx` and `public/app/core/navtree/sections/help.navEntry.ts`

**Checkpoint**: An organization admin can create and review an isolated bundle; this is the MVP increment.

---

## Phase 4: User Story 2 - Check connectivity and include recent logs (Priority: P1)

**Goal**: Bundles record bounded checks for organization data sources and added endpoints, including safe-to-review exchanges and Copy as cURL.

**Independent Test**: Collect one reachable and one failing data source plus one reachable and one failing endpoint; verify independent outcomes, captured exchange details and limits, cURL credential filtering, and included recent logs.

### Tests for User Story 2

- [ ] T019 [P] [US2] Add tests for endpoint URL validation, redirect validation, timeout, truncation, per-target failure isolation, and exchange sanitization in `pkg/services/supportbundles/supportbundlesimpl/connectivity_test.go`
- [ ] T020 [P] [US2] Add frontend tests for connectivity summary, exchange details, and Copy as cURL credential omission in `public/app/features/support-bundles/ConnectivityViewer.test.tsx`

### Implementation for User Story 2

- [ ] T021 [US2] Define connectivity target, result, exchange, and captured TLS/request metadata types in `pkg/services/supportbundles/interface.go`, citing `data-model.md` Connectivity result and exchange.target type, Connectivity result and exchange.stable target ID, Connectivity result and exchange.sanitized URL, Connectivity result and exchange.pass/fail, Connectivity result and exchange.HTTP status, Connectivity result and exchange.DNS result, Connectivity result and exchange.resolved address, Connectivity result and exchange.latency, Connectivity result and exchange.TLS expiry, Connectivity result and exchange.sequence number, Connectivity result and exchange.request method and URL, Connectivity result and exchange.sanitized request headers, Connectivity result and exchange.response status and headers, Connectivity result and exchange.elapsed time, Connectivity result and exchange.TLS certificate chain summary, Connectivity result and exchange.response content, and Connectivity result and exchange.truncation indicator
- [ ] T022 [US2] Implement bounded additional endpoint checks with HTTP/HTTPS-only URLs, redirect revalidation, per-target timeout, response truncation, and failure isolation in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go`, citing `data-model.md` Connectivity result and exchange.sanitized URL, Connectivity result and exchange.elapsed time, Connectivity result and exchange.response content, Connectivity result and exchange.truncation indicator, and the Connectivity result and exchange validation rules for URL scheme, endpoint count, timeout, redirects, and response size
- [ ] T023 [US2] Add request-scoped HTTP exchange capture for data-source health checks without changing ordinary health-check behavior in `pkg/api/datasources.go`
- [ ] T024 [US2] Implement organization data-source selection and connectivity collector integration in `pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go`, citing `data-model.md` Connectivity result and exchange.target type, Connectivity result and exchange.stable target ID, Connectivity result and exchange.sanitized URL, and Collector.execution callback
- [ ] T025 [P] [US2] Extend bundle-create request handling to accept endpoint URLs and optional data-source UIDs in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [ ] T026 [P] [US2] Add connectivity request/response types and endpoint selection controls to `public/app/types/supportBundles.ts` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`
- [ ] T027 [US2] Render connectivity summaries and sanitized exchange details as inert content, with a per-exchange Copy as cURL action, in `public/app/features/support-bundles/ConnectivityViewer.tsx`

**Checkpoint**: Network failures are represented per target, bounded collection continues, and users can inspect safe diagnostic details.

---

## Phase 5: User Story 3 - Share a bundle with support (Priority: P2)

**Goal**: Admins create, inspect, revoke, and track expiring anonymous links for completed bundles.

**Independent Test**: Open a share while signed out, inspect and download an unencrypted bundle, verify download accounting and rolling expiry, then revoke it and confirm access ends; verify encrypted shares allow downloads only.

### Tests for User Story 3

- [ ] T028 [P] [US3] Add tests for share credential storage, concurrent active-link limits, expiry, download extension, revocation, bundle deletion, and encrypted access in `pkg/services/supportbundles/supportbundlesimpl/shares_test.go`
- [ ] T029 [P] [US3] Add frontend tests for share creation, details, revoke flow, and anonymous bundle view in `public/app/features/support-bundles/ShareBundle.test.tsx`

### Implementation for User Story 3

- [ ] T030 [P] [US3] Implement transactional share creation and lifecycle persistence, generating 32 random bytes and storing only the digest, in `pkg/services/supportbundles/supportbundlesimpl/share_store.go`, citing `data-model.md` Share link.protected credential digest, Share link.optional label, Share link.expiry time, Share link.download count, and Share link.revoked time or active state
- [ ] T031 [US3] Implement authenticated share list/create/revoke handlers and bundle retention extension in `pkg/services/supportbundles/supportbundlesimpl/shares_api.go`, citing `data-model.md` Share link.expiry time and Support bundle.expiry time; enforce the Share link validation rule limiting active links per bundle
- [ ] T032 [US3] Implement anonymous share view, file read, and download handlers with per-request state validation and download accounting in `pkg/services/supportbundles/supportbundlesimpl/public_shares_api.go`, citing `data-model.md` Share link.protected credential digest, Share link.expiry time, Share link.revoked time or active state, Share link.download count, and Share link.last successful download time
- [ ] T033 [US3] Add share response security headers and redact share credentials from request logging in `pkg/services/supportbundles/supportbundlesimpl/public_shares_api.go`
- [ ] T034 [P] [US3] Add share API models and authenticated share-management components in `public/app/types/supportBundles.ts` and `public/app/features/support-bundles/ShareBundle.tsx`
- [ ] T035 [US3] Implement the anonymous share page and download-only encrypted share state in `public/app/features/support-bundles/SharedBundle.tsx` and `public/app/routes/routes.tsx`

**Checkpoint**: A valid link grants access to only its bundle and stops working after expiry, revocation, or deletion.

---

## Phase 6: User Story 5 - Continue instance-wide support (Priority: P2)

**Goal**: Server admins retain the existing instance-wide Support workflow, collector behavior, request compatibility, and download path.

**Independent Test**: As a server admin, create and download an instance bundle using the existing collectors-only body; confirm scope is instance-wide and legacy records remain visible as instance-wide.

### Tests for User Story 5

- [ ] T036 [P] [US5] Add API regression tests for the existing create body, existing download route, server-admin authorization, and pre-feature records in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`
- [ ] T037 [P] [US5] Add frontend tests for server-level Support navigation, all-applicable collector discovery, and instance bundle labeling in `public/app/features/support-bundles/InstanceSupport.test.tsx`

### Implementation for User Story 5

- [ ] T038 [US5] Preserve instance-wide collector selection and execution while applying explicit instance scope and server-admin access checks in `pkg/services/supportbundles/supportbundlesimpl/service.go`, citing `data-model.md` Support bundle.scope, Support bundle.organization ID, and Collector.scope
- [ ] T039 [US5] Keep existing bundle download behavior and response compatibility while returning scope metadata from the existing API in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [ ] T040 [US5] Implement server-level bundle list/create controls and instance scope presentation in `public/app/features/support-bundles/InstanceSupport.tsx`

**Checkpoint**: Existing server-admin clients and UI continue creating and downloading instance-wide bundles.

---

## Phase 7: User Story 4 - Apply a trusted diagnostic recipe (Priority: P3)

**Goal**: Admins verify signed recipes, review safe previews, apply bounded actions, and monitor or stop durable recipe runs.

**Independent Test**: Preview and apply a trusted signed recipe with a logger and bundle step, confirm status and share output, stop the logger and verify restoration; verify invalid, unknown-publisher, expired, and malformed recipes cause no action.

### Tests for User Story 4

- [ ] T041 [P] [US4] Add tests for canonical Ed25519 verification, publisher scope, schema/step validation, expiry, and no side effects on invalid recipes in `pkg/services/supportbundles/supportbundlesimpl/recipes_test.go`
- [ ] T042 [P] [US4] Add tests for durable logger override expiry, stop, restart restoration, and replica reconciliation in `pkg/infra/log/log_support_center_test.go`
- [ ] T043 [P] [US4] Add frontend tests for publisher management, recipe preview/apply, run status, remaining time, and Stop now in `public/app/features/support-bundles/Recipes.test.tsx`

### Implementation for User Story 4

- [ ] T044 [US4] Define strict typed recipe and action models, canonical serialization, validation, and Ed25519 verification in `pkg/services/supportbundles/supportbundlesimpl/recipe_verifier.go`, citing `data-model.md` Diagnostic recipe.schema version, Diagnostic recipe.recipe ID, Diagnostic recipe.publisher fingerprint, Diagnostic recipe.expiry, Diagnostic recipe.signature, Diagnostic recipe.canonical signed content, Diagnostic recipe.typed steps, Recipe log-level step.duration, Recipe endpoint step.endpoint checks, Recipe collector-selection step.collector IDs, and Recipe bundle step.delay
- [ ] T045 [P] [US4] Implement scoped publisher CRUD, built-in Grafana Labs publisher protection, key validation, fingerprinting, and duplicate rejection in `pkg/services/supportbundles/supportbundlesimpl/publishers.go`, citing `data-model.md` Recipe publisher.public key, Recipe publisher.key fingerprint ID, Recipe publisher.display name, Recipe publisher.publisher type, and Recipe publisher.organization ID
- [ ] T046 [US4] Implement recipe preview and apply APIs, ensuring all steps validate before run creation and scheduling scope-bound collection actions in `pkg/services/supportbundles/supportbundlesimpl/recipes_api.go`, citing `data-model.md` Diagnostic recipe.signature, Diagnostic recipe.typed steps, and Recipe run.applying scope
- [ ] T047 [US4] Implement durable recipe run and per-step state transitions, bundle result tracking, and requested share creation in `pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go`, citing `data-model.md` Recipe run.state, Recipe run.applying scope, Recipe run.per-step state, Recipe run.resulting bundle UID, and Recipe run.share URL
- [ ] T048 [US4] Add runtime per-logger overrides with expiry, explicit stop, and restoration on startup in `pkg/infra/log/log.go`, citing `data-model.md` Recipe run and logger override.logger name, Recipe run and logger override.requested level, Recipe run and logger override.previous configured level, Recipe run and logger override.expiry time, and Recipe run and logger override.stopped/restored status
- [ ] T049 [US4] Propagate logger override changes across replicas and reconcile shared active state through Grafana's internal notification path in `pkg/services/supportbundles/supportbundlesimpl/recipe_logger_sync.go`
- [ ] T050 [US4] Implement publisher management, recipe verification/apply, run status, and Stop now views in `public/app/features/support-bundles/Recipes.tsx`
- [ ] T051 [US4] Add recipe publisher and run API models and calls in `public/app/types/supportBundles.ts` and `public/app/features/support-bundles/recipesApi.ts`

**Checkpoint**: Valid recipes run only in their authorized scope, status is shared across replicas, and temporary logging always restores.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete operational records, usage reporting, and end-to-end validation guidance across stories.

- [ ] T052 [P] Add structured support-center audit writes for bundle create/download/share/delete and recipe apply in `pkg/services/supportbundles/supportbundlesimpl/audit.go`, citing `data-model.md` Support Center audit event.event ID, Support Center audit event.event time, Support Center audit event.action, Support Center audit event.organization ID, Support Center audit event.actor identity, and Support Center audit event.context; exclude archive bytes, raw share credentials, and response bodies
- [ ] T053 Add aggregate usage reporting for bundle counts and duration by scope, selected collectors, share activity, and recipe publisher type in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [ ] T054 [P] Update the Support Center route and API types to match `specs/001-support-center/contracts/support-center-api.yaml` in `public/app/types/supportBundles.ts`
- [ ] T055 [P] Update manual validation steps for organization isolation, connectivity bounds, share lifecycle, recipe recovery, and instance compatibility in `specs/001-support-center/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) has no dependencies.
- Foundational (Phase 2) depends on Setup and blocks all user stories.
- Every user story depends on completion of the Foundational phase.
- User stories are independently testable after the foundation; deliver in priority order when working sequentially: US1 and US2 (P1), US3 and US5 (P2), then US4 (P3). US2 builds on bundle creation from US1 for the end-to-end UI, while its connectivity service and tests can be implemented independently after the foundation.
- Polish (Phase 8) depends on all desired stories.

### User Story Dependencies

- US1 (P1): Starts after Phase 2; no dependency on another story.
- US2 (P1): Starts after Phase 2; its create-form/view integration uses US1 bundle UI, but backend connectivity implementation is independently testable.
- US3 (P2): Starts after Phase 2; operates on completed bundle records produced by US1/US5, and can validate with fixture bundles.
- US5 (P2): Starts after Phase 2; preserves the existing bundle foundation and is independently testable.
- US4 (P3): Starts after Phase 2; recipe bundle/share actions integrate the bundle and share services from US1/US3, while verification and publisher management are independently testable.

### Parallel Opportunities

- T004 and T005 can proceed in parallel after T003; T006 follows persistence and access-control definitions.
- Within US1, T008/T009 are parallel; T012 and T015 are parallel after the domain/API contract is agreed.
- Within US2, T019/T020 are parallel; endpoint-check implementation and frontend form/view work can proceed separately after API shapes are defined.
- Within US3, T028/T029 are parallel; authenticated management and anonymous-page frontend tasks can proceed in parallel after API models are agreed.
- US5 can proceed in parallel with US2 and US3 after the foundation, with care around shared `service.go` and `api.go` edits.
- Within US4, T041/T042/T043 are parallel; publisher UI/API and durable logger work use distinct files after recipe types are defined.
- T052, T054, and T055 are parallel after the workflows they document or instrument are implemented.

### Parallel Example: User Story 1

```text
Task: T008 Add organization scope and isolation service/API tests in pkg/services/supportbundles/supportbundlesimpl/support_center_test.go
Task: T009 Add organization bundle UI tests in public/app/features/support-bundles/SupportCenter.test.tsx

After T010 defines the bundle domain types, parallelize collector registration and frontend API model/client work:
Task: T012 Classify collectors in pkg/services/supportbundles/bundleregistry/service.go
Task: T015 Add frontend bundle API models in public/app/types/supportBundles.ts and public/app/features/support-bundles/api.ts
```

### Parallel Example: User Story 2

```text
Task: T019 Add bounded connectivity backend tests in pkg/services/supportbundles/supportbundlesimpl/connectivity_test.go
Task: T020 Add connectivity viewer tests in public/app/features/support-bundles/ConnectivityViewer.test.tsx

After connectivity types are defined, parallelize backend request support and the create form:
Task: T025 Extend bundle create request support in pkg/services/supportbundles/supportbundlesimpl/api.go
Task: T026 Add endpoint selection controls in public/app/features/support-bundles/SupportBundlesCreate.tsx
```

### Parallel Example: User Story 3

```text
Task: T028 Add share lifecycle backend tests in pkg/services/supportbundles/supportbundlesimpl/shares_test.go
Task: T029 Add share workflow frontend tests in public/app/features/support-bundles/ShareBundle.test.tsx

After the tests are in place, parallelize backend persistence and frontend management:
Task: T030 Add transactional share persistence in pkg/services/supportbundles/supportbundlesimpl/share_store.go
Task: T034 Add authenticated share management in public/app/features/support-bundles/ShareBundle.tsx
```

### Parallel Example: User Story 5

```text
Task: T036 Add legacy API compatibility tests in pkg/services/supportbundles/supportbundlesimpl/api_test.go
Task: T037 Add instance Support UI tests in public/app/features/support-bundles/InstanceSupport.test.tsx
```

### Parallel Example: User Story 4

```text
Task: T041 Add recipe verification tests in pkg/services/supportbundles/supportbundlesimpl/recipes_test.go
Task: T042 Add logger restoration tests in pkg/infra/log/log_support_center_test.go
Task: T043 Add recipe workflow UI tests in public/app/features/support-bundles/Recipes.test.tsx

After the tests are in place, verification and publisher management can proceed in parallel:
Task: T044 Implement recipe verification in pkg/services/supportbundles/supportbundlesimpl/recipe_verifier.go
Task: T045 Implement scoped publisher management in pkg/services/supportbundles/supportbundlesimpl/publishers.go
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 to support isolated organization bundles and browser review.
3. Validate US1 independently against its two-organization criteria; this delivers the organization bundle MVP.
4. Add US2 for connectivity evidence, then US3 for anonymous sharing.

### Incremental Delivery

1. Complete shared persistence, authorization, configuration, and feature rollout.
2. Deliver US1 and US2 as the P1 diagnostic bundle experience.
3. Deliver US3 and US5 for anonymous sharing and continued instance support.
4. Deliver US4 for signed recipes and durable actions.
5. Complete cross-cutting audit, usage reporting, and quickstart updates.

### Parallel Team Strategy

After Phase 2, separate work by story where files do not overlap: US1 bundle UI, US2 connectivity capture, US3 sharing, and US5 instance compatibility. Coordinate changes to shared service/API files. US4 can start verification and publisher work early, then integrate bundle/share steps once those services are available.

## Notes

- `[P]` marks tasks that touch separate files and do not depend on unfinished work.
- Story labels map directly to the user stories in `spec.md`.
- Every constrained data-model field cited in implementing tasks points to `data-model.md` and the exact `Entity.field` definition.
- Use `quickstart.md` for manual end-to-end and HA validation; do not treat this planning step as running those scenarios.
