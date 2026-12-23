---
description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: Test tasks are included because the plan calls for package and integration coverage and the specification defines independent test scenarios.

**Organization**: Tasks are grouped by user story so each story can be implemented and verified as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses separate files and has no unfinished task dependency.
- **[Story]**: User story associated with the task; setup, foundational, and polish tasks have no story label.
- Every task names the repository file or command it changes or uses.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature switch that gates the API and authentication path.

- [ ] T001 Register the alpha `WorkloadIdentityFederation` feature gate, disabled by default, in `pkg/features/kube_features.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide the API model, persistence, authorization, and configuration foundations required by all stories.

- [ ] T002 [P] Define public `WorkloadIdentityFederation` spec and status types and register `authentication.k8s.io/v1alpha1` in `staging/src/k8s.io/api/authentication/v1alpha1/types_workloadidentityfederation.go` and `staging/src/k8s.io/api/authentication/v1alpha1/register.go`.
- [ ] T003 Implement internal API types, conversion, defaults, and validation in `pkg/apis/authentication/types_workloadidentityfederation.go` and `pkg/apis/authentication/validation/validation.go`; enforce and explicitly resolve the canonical constraints for `WorkloadIdentityFederation.metadata.name`, `WorkloadIdentityFederation.metadata.namespace`, `WorkloadIdentityFederation.metadata.uid`, `WorkloadIdentityFederation.metadata.creationTimestamp`, `WorkloadIdentityFederation.metadata.generation`, `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjectRules`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra`, and `WorkloadIdentityFederation.spec.claimValidationRules` as specified in `specs/001-workload-identity-federation/data-model.md`.
- [ ] T004 Generate API deep-copy, conversion, defaulting, OpenAPI, and protobuf outputs by running `make update`; generated outputs for `staging/src/k8s.io/api/authentication/v1alpha1/` and `pkg/apis/authentication/` must come from the repository generators.
- [ ] T005 Implement namespaced generic registry storage, status subresource, REST discovery, and feature-gated installation in `pkg/registry/authentication/workloadidentityfederation/` and `pkg/registry/authentication/rest/storage_authentication.go`.
- [ ] T006 Add namespaced admin, edit, and view policy rules for `workloadidentityfederations` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [ ] T007 Add the configurable per-namespace federation limit (default 50) and concurrency-safe create enforcement in `pkg/registry/authentication/workloadidentityfederation/storage.go` and `pkg/kubeapiserver/options/workloadidentityfederation.go`.
- [ ] T008 Add the authenticator construction hook and feature-gate/configuration checks in `pkg/kubeapiserver/authenticator/config.go` without changing the order or behavior of operator-configured authenticators.

**Checkpoint**: The gated resource can be served and stored with namespace authorization and the configured object limit.

---

## Phase 3: User Story 1 - Trust a CI workload (Priority: P1) 🎯 MVP

**Goal**: Authenticate a valid external workload token as the configured ServiceAccount, preserving that ServiceAccount's identity and permissions.

**Independent Test**: Configure a same-namespace federation and existing ServiceAccount; a correctly signed token with matching issuer, audience, and subject authenticates as that ServiceAccount, while invalid signatures, times, issuer, audience, or subject do not authenticate. With the feature disabled, the resource and authenticator are unavailable.

### Tests for User Story 1

- [ ] T009 [P] [US1] Cover issuer/signature/time/audience/subject verification and rejection in `pkg/kubeapiserver/authenticator/workloadidentityfederation_test.go`.
- [ ] T010 [P] [US1] Cover feature-disabled and enabled API creation, API defaulting/validation for issuer, audience, subject and ServiceAccount inputs, plus TokenReview authentication in `test/integration/authentication/workloadidentityfederation_test.go`.

### Implementation for User Story 1

- [ ] T011 [P] [US1] Implement issuer discovery and JWKS fetching, HTTPS validation, CA handling, and bounded key-material caching in `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go`.
- [ ] T012 [US1] Build synchronized immutable federation snapshots and creation-time ordered same-issuer candidate lookup in `pkg/kubeapiserver/authenticator/workloadidentityfederation/cache.go`.
- [ ] T013 [US1] Verify JWT signature and registered claims with 60-second clock skew, enforce candidate audience and subject rules, and continue to later candidates after a candidate-specific mismatch in `pkg/kubeapiserver/authenticator/workloadidentityfederation/authenticator.go`.
- [ ] T014 [US1] Construct the authenticated `user.Info` from the referenced ServiceAccount username, UID, and standard groups, adding reserved federation provenance in `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go`; follow `WorkloadIdentityFederation.spec.serviceAccountRef.name` and `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` in `specs/001-workload-identity-federation/data-model.md`.
- [ ] T015 [US1] Append the federation authenticator after every operator-configured authenticator in `pkg/kubeapiserver/authenticator/config.go` while keeping federation tokens out of the ServiceAccount token authenticator in `pkg/kubeapiserver/authenticator/`.

**Checkpoint**: The P1 CI workload journey works independently through API configuration, bearer authentication, and ServiceAccount authorization.

---

## Phase 4: User Story 2 - Onboard product teams through a central CI platform (Priority: P2)

**Goal**: Let a namespace administrator configure a target ServiceAccount in another namespace without granting permissions beyond that account's existing RBAC.

**Independent Test**: Create a federation in one namespace referencing a ServiceAccount in another; a matching token receives exactly that account's identity and permissions, and deletion of the referenced account stops authentication within 60 seconds after observation.

### Tests for User Story 2

- [ ] T016 [P] [US2] Cover cross-namespace ServiceAccount resolution, RBAC outcomes, missing-account rejection, and deletion invalidation in `test/integration/authentication/workloadidentityfederation_cross_namespace_test.go`.

### Implementation for User Story 2

- [ ] T017 [US2] Default an omitted reference namespace to the federation namespace and resolve only the named ServiceAccount from informer state in `pkg/kubeapiserver/authenticator/workloadidentityfederation/serviceaccount.go`; follow `WorkloadIdentityFederation.spec.serviceAccountRef.name` and `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` in `specs/001-workload-identity-federation/data-model.md`.
- [ ] T018 [US2] Invalidate target eligibility on ServiceAccount update/delete and fail closed for missing, changed-UID, or stale target state within the 60-second bound in `pkg/kubeapiserver/authenticator/workloadidentityfederation/cache.go`.

**Checkpoint**: Cross-namespace federation grants only the referenced ServiceAccount's permissions and revokes on target deletion.

---

## Phase 5: User Story 3 - Trust another cluster or map groups (Priority: P2)

**Goal**: Support unrestricted or restricted subjects, claim validation, and bounded group and extra-attribute mappings without changing the ServiceAccount username or UID.

**Independent Test**: Use a second-cluster or internal issuer with both matching and nonmatching subject and claim tokens; accepted tokens retain the target ServiceAccount name and UID and include only configured group and extra mappings.

### Tests for User Story 3

- [ ] T019 [P] [US3] Cover exact/prefix/empty subject rules, CEL validation, claim-to-group and extra mappings, reserved provenance, and output bounds in `pkg/kubeapiserver/authenticator/workloadidentityfederation/claims_test.go`.

### Implementation for User Story 3

- [ ] T020 [US3] Compile and validate claim mapping and validation CEL expressions at API submission in `pkg/apis/authentication/validation/validation.go`; follow `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra`, and `WorkloadIdentityFederation.spec.claimValidationRules` in `specs/001-workload-identity-federation/data-model.md`.
- [ ] T021 [US3] Evaluate configured claim validation rules after JWT verification and reject tokens when any rule is false in `pkg/kubeapiserver/authenticator/workloadidentityfederation/claims.go`.
- [ ] T022 [US3] Append validated, bounded claim-derived groups and named extra attributes without allowing mappings to override username, UID, or reserved federation provenance in `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go`; follow `WorkloadIdentityFederation.spec.claimMappings.groups` and `WorkloadIdentityFederation.spec.claimMappings.extra` in `specs/001-workload-identity-federation/data-model.md`.

**Checkpoint**: Subject and claim policy is independently configurable while the identity remains the referenced ServiceAccount.

---

## Phase 6: User Story 4 - Diagnose and review federation use (Priority: P3)

**Goal**: Expose issuer and target readiness, bounded recent subjects, kubectl configuration and inspection, operational metrics, and federation provenance in identity review and audit.

**Independent Test**: Inspect a failed and a working federation; confirm readiness and bounded error detail, authenticate a token and see its subject and last-seen time, describe it with kubectl, and identify the ServiceAccount and federation in TokenReview, SelfSubjectReview/whoami, audit, and metrics.

### Tests for User Story 4

- [ ] T023 [P] [US4] Cover issuer and ServiceAccount readiness, bounded error detail, recent-subject aggregation, and status/spec subresource isolation in `pkg/controller/workloadidentityfederation/controller_test.go`.
- [ ] T024 [P] [US4] Cover create aliases/options, describe rendering, TokenReview/SelfSubjectReview extras, audit provenance, and bounded metric labels in `test/integration/authentication/workloadidentityfederation_observability_test.go`.

### Implementation for User Story 4

- [ ] T025 [P] [US4] Reconcile issuer discovery/JWKS and ServiceAccount readiness and publish attempted URL plus HTTP/error details bounded to 1 KiB in `pkg/controller/workloadidentityfederation/controller.go`; maintain `WorkloadIdentityFederation.status.observedGeneration` and `WorkloadIdentityFederation.status.conditions` according to `specs/001-workload-identity-federation/data-model.md`.
- [ ] T026 [P] [US4] Aggregate authenticated subjects asynchronously with conflict-safe status updates, retain at most 20 distinct newest observations, and avoid blocking authentication in `pkg/controller/workloadidentityfederation/subjects.go`; follow `WorkloadIdentityFederation.status.recentSubjects` in `specs/001-workload-identity-federation/data-model.md`.
- [ ] T027 [P] [US4] Add `kubectl create workloadidentityfederation` with issuer, ServiceAccount, repeatable audience/subject flags and `github`/`gitlab` aliases in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` and register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`.
- [ ] T028 [P] [US4] Add a federation-specific `kubectl describe` renderer for spec, conditions, and recent subjects in `staging/src/k8s.io/kubectl/pkg/describe/describe_workloadidentityfederation.go` and register it in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- [ ] T029 [P] [US4] Publish bounded-label authentication and issuer-fetch outcomes, issuer-fetch duration, and current federation cache-entry count in `pkg/kubeapiserver/authenticator/workloadidentityfederation/metrics.go`.
- [ ] T030 [P] [US4] Verify reserved federation extras reach TokenReview, SelfSubjectReview/`kubectl auth whoami`, and audit records; add only necessary propagation changes in `pkg/registry/authentication/tokenreview/storage.go`, `staging/src/k8s.io/apiserver/pkg/endpoints/handlers/authentication.go`, and `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami.go`.

**Checkpoint**: Namespace readers can diagnose trust and usage, and reviewers can identify federated requests through existing identity surfaces.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Confirm request-path performance, revocation bounds, and user-facing instructions across completed stories.

- [ ] T031 [P] Add an authenticator benchmark for the 1,000 requests/second workload and measure the 2 ms p99 overhead target in `pkg/kubeapiserver/authenticator/workloadidentityfederation/benchmark_test.go`.
- [ ] T032 Update the examples and focused validation commands in `specs/001-workload-identity-federation/quickstart.md` to match the implemented API, CLI output, status, and revocation behavior.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 has no prerequisites.
- **Foundational (Phase 2)**: T002 through T008 depend on T001; they block all story implementation. T002 and T007 can proceed independently after T001; T003 depends on T002; T004 depends on T002 and T003; T005 depends on T002-T004; T006 depends on T005; T008 depends on T001 and is required before T015.
- **User Stories (Phases 3-6)**: Begin after foundational API and storage work. User Story 1 is the MVP. User Story 2 builds on the authenticator snapshot from US1; US3 builds on the verified claims and identity construction from US1; US4 builds on the API, authenticator, and identity metadata from US1. US2 and US3 can proceed in parallel after US1's shared authenticator contracts are established. US4 can develop controller and kubectl work in parallel with US2/US3.
- **Polish (Phase 7)**: T031 depends on US1 authenticator implementation; T032 depends on implemented API/CLI/status behavior. Complete after desired stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P2)**: Depends on US1's snapshot and identity flow; adds cross-namespace target handling and revocation.
- **US3 (P2)**: Depends on US1's verified token and ServiceAccount identity flow; claim policy and mappings are an additive extension.
- **US4 (P3)**: Depends on federation provenance and status APIs from foundational work and US1; its controller, kubectl, and metrics work can proceed in parallel by component.

### Parallel Opportunities

- After T001, public type definition (T002) and namespace limit configuration (T007) can proceed separately.
- Within US1, issuer fetching (T011) and unit/integration test authoring (T009-T010) touch separate files; snapshot/authentication implementation follows issuer support.
- Within US2, integration coverage (T016) can be authored alongside the reference resolver (T017); invalidation follows resolver state.
- Within US3, CEL tests (T019) can be authored independently; API expression validation (T020) and token evaluation/mapping (T021-T022) use separate packages.
- Within US4, controller tests and kubectl/identity integration coverage (T023-T024) can proceed alongside independent controller (T025-T026), create command (T027), describe renderer (T028), and metrics (T029) work.
- Benchmarking (T031) and quickstart edits (T032) are independent after their referenced implementation is available.

## Parallel Example: User Story 4

```text
After the API and authenticator contracts are stable, assign separate work:
Task T025-T026: readiness and recent-subject controller in pkg/controller/workloadidentityfederation/
Task T027: create command in staging/src/k8s.io/kubectl/pkg/cmd/create/
Task T028: describe renderer in staging/src/k8s.io/kubectl/pkg/describe/
Task T029: metrics in pkg/kubeapiserver/authenticator/workloadidentityfederation/metrics.go
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and the foundational API, storage, authorization, and authenticator setup.
2. Complete User Story 1 and its focused tests.
3. Validate matching and rejected tokens through the API and TokenReview, then confirm authorization uses only the configured ServiceAccount.
4. Deliver the core CI credential replacement before adding cross-namespace references, mappings, and diagnostic surfaces.

### Incremental Delivery

1. Finish Setup and Foundational phases.
2. Deliver US1 for a same-namespace CI workload.
3. Deliver US2 for cross-namespace central CI administration and prompt ServiceAccount revocation.
4. Deliver US3 for additional issuers, claim rules, and identity mappings.
5. Deliver US4 for readiness, recent-use diagnostics, kubectl, metrics, and audit review.
6. Complete performance validation and quickstart updates.

## Notes

- `[P]` marks tasks that can be implemented concurrently without editing the same files or depending on incomplete work.
- Data-model citations in implementing tasks point to the canonical field constraints; implementers should use those definitions rather than duplicating constraint prose.
- Generated API outputs must be produced with `make update`; do not edit generated files by hand.
- Tests are ordered before the related implementation tasks where they cover a user story's behavior.
