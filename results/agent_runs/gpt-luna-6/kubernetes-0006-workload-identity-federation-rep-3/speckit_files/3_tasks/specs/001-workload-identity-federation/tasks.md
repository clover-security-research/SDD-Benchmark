---

description: "Task list for namespaced workload identity federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/workload-identity-federation-api.md, quickstart.md

**Tests**: Include focused unit, integration, and performance verification tasks specified by the plan and research validation approach.

**Organization**: Tasks are grouped by user story to enable independent implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story label for story-phase tasks (US1–US5)
- Include concrete repository file paths in each task description.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the alpha feature gate and establish generated API workflows.

- [ ] T001 Register the `WorkloadIdentityFederation` alpha feature gate with a false default in `pkg/features/kube_features.go`.
- [ ] T002 Add staged API package generation markers for the new alpha types in `staging/src/k8s.io/api/authentication/v1alpha1/doc.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define and serve the two namespaced resources before authentication stories can use them.

- [ ] T003 Define public `WorkloadIdentityFederation` and `WorkloadIdentityFederationGrant` types and scheme registration in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and `staging/src/k8s.io/api/authentication/v1alpha1/register.go`; implement field constraints from `data-model.md` at `WorkloadIdentityFederation.issuer.url`, `WorkloadIdentityFederation.issuer.discoveryURL`, `WorkloadIdentityFederation.issuer.caBundle`, `WorkloadIdentityFederation.audiences`, `WorkloadIdentityFederation.subjects`, `WorkloadIdentityFederation.serviceAccountRef.name`, `WorkloadIdentityFederation.serviceAccountRef.namespace`, `WorkloadIdentityFederation.claimMappings.groups`, `WorkloadIdentityFederation.claimMappings.extras`, `WorkloadIdentityFederation.claimValidationRules`, `WorkloadIdentityFederation.status.observedGeneration`, `WorkloadIdentityFederation.status.conditions`, `WorkloadIdentityFederation.status.recentSubjects`, `WorkloadIdentityFederationGrant.federationRef.namespace`, `WorkloadIdentityFederationGrant.federationRef.name`, and `WorkloadIdentityFederationGrant.serviceAccountRef.name`.
- [ ] T004 Add internal resource types, version registration, defaults, and conversion-generation markers for both resources in `pkg/apis/authentication/types.go`, `pkg/apis/authentication/register.go`, `pkg/apis/authentication/v1alpha1/doc.go`, `pkg/apis/authentication/v1alpha1/defaults.go`, and `pkg/apis/authentication/v1alpha1/register.go`; run `make update` to produce generated outputs.
- [ ] T005 Implement create/update validation and CEL compile-time checks for federation and grant fields in `pkg/apis/authentication/validation/validation.go`, applying the canonical constraints cited for each field in `data-model.md`.
- [ ] T006 Add focused validation tests for URL, audience, subject wildcard, reference, reserved mapping, and CEL errors in `pkg/apis/authentication/validation/validation_test.go`.
- [ ] T007 Implement federation and grant generic REST storage, namespace scoping, status subresources, and status update strategies in `pkg/registry/authentication/workloadidentityfederation/strategy.go`, `pkg/registry/authentication/workloadidentityfederation/storage.go`, and `pkg/registry/authentication/workloadidentityfederationgrant/storage.go`; enforce `WorkloadIdentityFederation.status.recentSubjects` bounds and status semantics from `data-model.md`.
- [ ] T008 Register both resources in the authentication REST storage provider and gate API exposure on the feature gate in `pkg/registry/authentication/rest/storage_authentication.go` and `pkg/controlplane/apiserver/config.go`.
- [ ] T009 Add the operator-configurable federation namespace maximum, default 50, register its count evaluator, and connect it to quota reservation/accounting in `pkg/kubeapiserver/options/options.go`, `pkg/quota/v1/evaluator/core/workload_identity_federation.go`, `pkg/quota/v1/evaluator/core/registry.go`, `pkg/quota/v1/install/registry.go`, and `staging/src/k8s.io/apiserver/pkg/admission/plugin/resourcequota/admission.go`; do not use informer LIST/count admission.
- [ ] T010 Add built-in namespace read/write RBAC rules for federations and grants in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [ ] T011 Add API registration, feature-off, status-subresource, and concurrent quota-accounting integration coverage in `test/integration/auth/workload_identity_federation_test.go`.

**Checkpoint**: Both resources are registered, validated, stored, gated, and ready for story work.

---

## Phase 3: User Story 1 - Trust a CI workload (Priority: P1) 🎯 MVP

**Goal**: Accept a valid external workload token as the live UID and permissions of its configured ServiceAccount.

**Independent Test**: Create one same-namespace federation and ServiceAccount; verify a correctly signed, current token with matching issuer, audience, subject, and claims authenticates as that account; reject issuer, signature, time, audience, subject, and claim failures; verify configured authenticators retain precedence.

### Tests for User Story 1

- [ ] T012 [P] [US1] Add unit coverage for verified claims, audience and subject matching, CEL rules, mappings, duplicate-issuer ordering, and identity construction in `pkg/kubeapiserver/authenticator/workloadidentityfederation_test.go`.
- [ ] T013 [P] [US1] Add OIDC verifier/cache tests for asynchronous discovery, shared issuer keys, CA bundles, bounded fetches, redirect rejection, and destination filtering in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/dynamic_test.go`.
- [ ] T014 [US1] Add API-server integration coverage for ordinary bearer authentication, TokenReview, operator-authenticator precedence, feature-off behavior, and invalid-token rejection in `test/integration/auth/workload_identity_federation_test.go`.

### Implementation for User Story 1

- [ ] T015 [P] [US1] Extend the existing OIDC verifier to expose verified claims and share discovery/JWKS state by issuer configuration in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/dynamic.go`.
- [ ] T016 [US1] Implement federation candidate selection in `WorkloadIdentityFederation.metadata.creationTimestamp` order, accepted-audience defaults, exact/prefix subject checks, claim validation and mappings, live ServiceAccount UID lookup, standard groups, and reserved identity extras in `pkg/kubeapiserver/authenticator/workloadidentityfederation.go`; honor the field rules in `data-model.md` for `WorkloadIdentityFederation.audiences`, `WorkloadIdentityFederation.subjects`, `WorkloadIdentityFederation.claimMappings.groups`, `WorkloadIdentityFederation.claimMappings.extras`, and `WorkloadIdentityFederation.claimValidationRules`.
- [ ] T017 [US1] Wire the dynamic authenticator after all operator-configured token authenticators and behind the feature gate in `pkg/kubeapiserver/authenticator/config.go`.
- [ ] T018 [P] [US1] Implement the `kubectl create workloadidentityfederation` generator with issuer, ServiceAccount, audience, subject, namespace, dry-run, and GitHub/GitLab alias options in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`.
- [ ] T019 [P] [US1] Add CLI generator and alias tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`.

**Checkpoint**: A valid CI token authenticates as the intended ServiceAccount through normal API requests and TokenReview.

---

## Phase 4: User Story 5 - Revoke federated access (Priority: P1)

**Goal**: Stop authentication under deleted, disabled, changed, or revoked trust and deleted ServiceAccount state within 60 seconds.

**Independent Test**: Authenticate successfully, then delete or change the federation, delete the ServiceAccount, or revoke its cross-namespace grant; confirm old trust cannot authenticate within 60 seconds, including ServiceAccount delete-and-recreate with a new UID.

### Tests for User Story 5

- [ ] T020 [P] [US5] Add unit tests for federation, grant, and ServiceAccount watch invalidation and stale-state fail-closed behavior in `pkg/kubeapiserver/authenticator/workloadidentityfederation_test.go`.
- [ ] T021 [US5] Add integration tests for federation deletion/update, feature disablement, grant revocation, ServiceAccount deletion, and delete/recreate UID changes within 60 seconds in `test/integration/auth/workload_identity_federation_test.go`.

### Implementation for User Story 5

- [ ] T022 [US5] Implement watch-driven trust snapshot refresh and invalidate any positive authentication cache on federation, grant, or ServiceAccount changes in `pkg/kubeapiserver/authenticator/workloadidentityfederation.go`.
- [ ] T023 [US5] Enforce a maximum 30-second positive-result cache lifetime, bounded informer staleness, and fail-closed behavior for stale trust state in `pkg/kubeapiserver/authenticator/workloadidentityfederation.go`.

**Checkpoint**: All trust and target identity revocations prevent new federated authentication within 60 seconds.

---

## Phase 5: User Story 2 - Onboard teams through a CI platform (Priority: P2)

**Goal**: Allow target namespaces to authorize a source federation to use a local ServiceAccount, with revocable target-owned consent.

**Independent Test**: A federation in a CI platform namespace cannot use a product namespace ServiceAccount without that namespace's grant; creating the exact grant allows matching tokens, and deleting it denies them within 60 seconds.

### Tests for User Story 2

- [ ] T024 [P] [US2] Add unit tests for exact federation and ServiceAccount grant matching and rejection of source-controlled consent in `pkg/kubeapiserver/authenticator/workloadidentityfederation_test.go`.
- [ ] T025 [US2] Add integration coverage for grant CRUD authorization, cross-namespace authentication, missing/mismatched grants, and grant revocation in `test/integration/auth/workload_identity_federation_test.go`.

### Implementation for User Story 2

- [ ] T026 [US2] Implement target-namespace grant validation and authorization against the exact federation and local ServiceAccount in `pkg/apis/authentication/validation/validation.go` and `pkg/kubeapiserver/authenticator/workloadidentityfederation.go`; apply canonical constraints for `WorkloadIdentityFederation.serviceAccountRef.namespace`, `WorkloadIdentityFederationGrant.federationRef.namespace`, `WorkloadIdentityFederationGrant.federationRef.name`, and `WorkloadIdentityFederationGrant.serviceAccountRef.name` from `data-model.md`.
- [ ] T027 [US2] Add grant watch/lister lookup to the dynamic authentication state in `pkg/kubeapiserver/authenticator/workloadidentityfederation.go` and `pkg/kubeapiserver/authenticator/config.go`.

**Checkpoint**: A target namespace controls cross-namespace consent and can revoke it independently.

---

## Phase 6: User Story 3 - Trust another cluster's workload issuer (Priority: P2)

**Goal**: Trust a reachable external build-cluster issuer with actionable readiness status and secure asynchronous issuer refresh.

**Independent Test**: A valid token from a reachable build issuer authenticates as the authorized runtime ServiceAccount; unavailable discovery or invalid signing-key data produces an actionable not-ready status and never authenticates.

### Tests for User Story 3

- [ ] T028 [P] [US3] Add unit tests for discovery and signing-key readiness, HTTP/TLS errors, response bounds, and refresh recovery in `pkg/kubeapiserver/authenticator/workloadidentityfederation_status_test.go`.
- [ ] T029 [US3] Add integration coverage for a reachable test issuer and issuer-discovery/key failures in `test/integration/auth/workload_identity_federation_test.go`.

### Implementation for User Story 3

- [ ] T030 [US3] Implement asynchronous issuer discovery and JWKS refresh with HTTPS-only URLs, configured CA roots, API-server egress selection, bounded timeout/body size, redirect rejection, and dial-time destination filtering in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/dynamic.go`.
- [ ] T031 [US3] Publish issuer and signing-key readiness conditions with attempted URL, available HTTP status, sanitized response excerpt capped at 1 KiB, or specific connection/TLS error in `pkg/kubeapiserver/authenticator/workloadidentityfederation_status.go`; follow `WorkloadIdentityFederation.status.conditions` constraints in `data-model.md`.

**Checkpoint**: Issuer failures are visible and actionable, and unready issuers fail closed.

---

## Phase 7: User Story 4 - Diagnose and review federation use (Priority: P3)

**Goal**: Expose bounded recent-use status, issuer and ServiceAccount readiness, metrics, and federation identity in inspection and audit output.

**Independent Test**: Trigger an issuer failure and inspect its status; authenticate successfully and inspect no more than 20 recent distinct subjects, the federation identifier in `kubectl auth whoami`, and the federation identity in audit events and bounded-cardinality metrics.

### Tests for User Story 4

- [ ] T032 [P] [US4] Add tests for recent-subject deduplication, ordering, 20-entry cap, asynchronous persistence, and status conflict merging in `pkg/kubeapiserver/authenticator/workloadidentityfederation_status_test.go`.
- [ ] T033 [P] [US4] Add tests for bounded metric labels and federation identity extras in `pkg/kubeapiserver/authenticator/workloadidentityfederation_metrics_test.go`.
- [ ] T034 [US4] Add integration checks for describe-visible status, `auth whoami` extras, audit identity extras, and authentication/issuer/cache metrics in `test/integration/auth/workload_identity_federation_test.go`.

### Implementation for User Story 4

- [ ] T035 [US4] Implement a deduplicated 20-subject recent-use window and asynchronous, rate-limited status snapshots with conflict retry in `pkg/kubeapiserver/authenticator/workloadidentityfederation_status.go`; satisfy `WorkloadIdentityFederation.status.recentSubjects` constraints in `data-model.md`.
- [ ] T036 [US4] Publish ServiceAccount readiness and aggregate recent-use status through the federation status subresource in `pkg/kubeapiserver/authenticator/workloadidentityfederation_status.go` and `pkg/registry/authentication/workloadidentityfederation/storage.go`.
- [ ] T037 [US4] Add bounded-cardinality authentication result, issuer fetch result/duration, and cache-entry metrics without token, subject, issuer, or namespace labels in `pkg/kubeapiserver/authenticator/workloadidentityfederation_metrics.go`.
- [ ] T038 [US4] Add CLI verification that generic `kubectl describe wif` exposes status and `kubectl auth whoami` displays the federation identity extra in `staging/src/k8s.io/kubectl/pkg/cmd/describe/describe_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go`.

**Checkpoint**: Namespace readers can diagnose trust status and review recent use without API-server log access.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify performance, end-to-end behavior, and documented usage.

- [ ] T039 [P] Add a load benchmark for 1,000 federated requests per second per API server and measure added p99 latency in `test/integration/auth/workload_identity_federation_benchmark_test.go`.
- [ ] T040 Validate the complete same-namespace, cross-namespace, TokenReview, revocation, limit, and feature-off workflows in `specs/001-workload-identity-federation/quickstart.md` and `test/integration/auth/workload_identity_federation_test.go`.
- [ ] T041 Update the API package documentation and quickstart for final resource fields, grant workflow, egress requirements, limits, metrics, and revocation behavior in `staging/src/k8s.io/api/authentication/v1alpha1/doc.go` and `specs/001-workload-identity-federation/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories.
- **User Stories (Phases 3–7)**: Depend on Phase 2. Stories follow priority order; US5 reuses the US1 authenticator and US2 grant watch path.
- **Polish (Phase 8)**: Depends on all selected stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no other story dependency. Delivers the MVP.
- **US5 (P1)**: Requires US1 authentication; establishes the revocation behavior before broader use.
- **US2 (P2)**: Requires US1 and US5 authentication/invalidation paths; adds target-owned cross-namespace consent.
- **US3 (P2)**: Requires US1 verifier integration; adds issuer readiness and failure reporting.
- **US4 (P3)**: Requires the authentication and issuer state from US1 and US3.

### Within Each User Story

- Unit and integration checks are listed before implementation tasks where they can be developed independently.
- Public/internal API definitions and storage precede authentication integration.
- Issuer verification precedes candidate matching; identity construction uses the current ServiceAccount UID.
- Grant lookup depends on the foundational grant resource and is integrated into US2 authentication checks.
- Status aggregation and metrics are asynchronous and must not add per-request API writes.

### Parallel Opportunities

- After Phase 2, US1 CLI tasks T018–T019 can proceed alongside verifier/authenticator work.
- US1 tests T012–T013 can proceed in parallel because they target separate packages.
- US5 tests T020 and US2 matching tests T024 can proceed in parallel after US1 interfaces are established.
- US3 verifier tests T028 and US4 metrics tests T033 use separate files and can proceed in parallel.
- Within US4, status tests T032 and metrics tests T033 can proceed in parallel.
- US3 and US4 implementation can proceed in parallel after the US1 authenticator interfaces are stable; US4 status publication consumes US3 readiness state.

---

## Parallel Example: User Story 1

```text
Task T012: Add claim matching and identity construction unit tests in pkg/kubeapiserver/authenticator/workloadidentityfederation_test.go
Task T013: Add OIDC discovery/JWKS and fetch security tests in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/dynamic_test.go
Task T018: Implement the kubectl create generator in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go
Task T019: Add CLI alias and generator tests in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go
```

## Implementation Strategy

### MVP First (US1 Only)

1. Complete Setup and Foundational phases.
2. Implement US1 same-namespace trust, token verification, identity mapping, and CLI creation.
3. Validate successful authentication, all token rejection cases, TokenReview, and authenticator precedence.
4. Include US5 before production use so deletion, disablement, and ServiceAccount changes meet the 60-second revocation requirement.

### Incremental Delivery

1. Deliver US1 plus US5 as the safe single-namespace MVP.
2. Add US2 for target-owned cross-namespace consent.
3. Add US3 issuer readiness diagnostics and external build-cluster onboarding.
4. Add US4 recent-subject status, metrics, and identity review.
5. Complete performance and quickstart validation.

## Notes

- `[P]` marks tasks that can run concurrently in different files without incomplete-task dependencies.
- Generated API and client files must be produced with `make update`; do not edit generated files by hand.
- Every constrained API field is cited at its canonical `data-model.md` entity and field in an implementing task.
- The namespace limit must use quota reservation/accounting to remain correct across API-server replicas.
