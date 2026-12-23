---
description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/workloadidentityfederation-api.md

**Tests**: No separate test tasks are listed because the feature specification does not explicitly request test implementation. Each story has an independent acceptance criterion below.

**Organization**: Tasks are grouped by user story. Shared API and control-plane prerequisites are foundational.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks at the same phase because it uses different files and has no incomplete task dependency.
- **[Story]**: User story label for story-phase tasks.
- Every task names the source path it changes; generated outputs must be produced through repository generation workflows.

## Path Conventions

This feature extends the Kubernetes monorepo. Public API files live under `staging/src/k8s.io/api/`; built-in API server and plugin code lives under the repository root `pkg/` and `plugin/`; kubectl files live under `staging/src/k8s.io/kubectl/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure.

No separate project scaffolding is needed; this feature extends existing Kubernetes API, API-server, admission, and kubectl packages.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Install the gated API resource and shared control-plane plumbing required by the user stories.

- [ ] T001 [P] Register the `WorkloadIdentityFederation` feature gate as alpha and off by default in `pkg/features/kube_features.go`.
- [ ] T002 [P] Define the versioned `WorkloadIdentityFederation` spec, status, list, and scheme types in `staging/src/k8s.io/api/authentication/v1alpha1/types_workloadidentityfederation.go` and `staging/src/k8s.io/api/authentication/v1alpha1/register.go`; preserve the canonical definitions from `data-model.md` for `WorkloadIdentityFederation.metadata.name`, `WorkloadIdentityFederation.metadata.namespace`, `WorkloadIdentityFederation.metadata.uid`, `WorkloadIdentityFederation.metadata.creationTimestamp`, `WorkloadIdentityFederation.metadata.generation`, `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra`, `WorkloadIdentityFederation.spec.claimValidationRules`, `WorkloadIdentityFederation.status.conditions[IssuerReady]`, `WorkloadIdentityFederation.status.conditions[ServiceAccountFound]`, `WorkloadIdentityFederation.status.conditions[CrossNamespaceAuthorized]`, `WorkloadIdentityFederation.status.conditions[IssuerReady].message`, `WorkloadIdentityFederation.status.recentSubjects`, `WorkloadIdentityFederation.status.recentSubjects[].subject`, and `WorkloadIdentityFederation.status.recentSubjects[].lastSeen`.
- [ ] T003 Add internal API types, version conversions, defaults, and field validation for the resource in `pkg/apis/authentication/types.go`, `pkg/apis/authentication/v1alpha1/conversion.go`, `pkg/apis/authentication/v1alpha1/defaults.go`, and `pkg/apis/authentication/validation/validation.go`; use `data-model.md` as the canonical constraint source for `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra`, and `WorkloadIdentityFederation.spec.claimValidationRules`.
- [ ] T004 Generate the API deep-copy, conversion, OpenAPI, protobuf, client, and related artifacts from `staging/src/k8s.io/api/authentication/v1alpha1/types_workloadidentityfederation.go` by running `make update`; do not hand-edit generated files.
- [ ] T005 Implement namespaced generic registry storage, strategy validation, and the status strategy in `pkg/registry/authentication/workloadidentityfederation/rest.go`, `pkg/registry/authentication/workloadidentityfederation/strategy.go`, and `pkg/registry/authentication/workloadidentityfederation/status_strategy.go`.
- [ ] T006 Register the namespaced resource and its `/status` subresource behind the feature gate in `pkg/registry/authentication/rest/storage_authentication.go` and install the internal API types through `pkg/apis/authentication/install/install.go`.
- [ ] T007 Add create, update, patch, delete, get, list, and watch bootstrap RBAC rules for the federation resource in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; regenerate associated policy artifacts using the repository generation workflow.
- [ ] T008 Add federation informer/lister access and API-server authenticator startup plumbing in `pkg/kubeapiserver/authenticator/config.go` and `pkg/kubeapiserver/authenticator/workloadidentityfederation/informer.go`; keep watch freshness and resource identity available to authentication and status reconciliation.

**Checkpoint**: The gated API is served and stored, generated API artifacts are current, and control-plane consumers can observe federation objects.

---

## Phase 3: User Story 1 - Configure CI trust for a ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: Let a namespace administrator bind a trusted external JWT to an existing same-namespace ServiceAccount and use the resulting identity for ordinary Kubernetes requests.

**Independent Test**: With the feature gate enabled, create a federation for a reachable test issuer and ServiceAccount; a correctly signed, time-valid token with the configured/default audience and accepted subject authenticates as that ServiceAccount, while invalid signature, issuer, audience, subject, time, `iat`, or `jti` inputs do not. With the gate disabled, federation authentication is unavailable and existing authenticators retain their behavior.

### Implementation for User Story 1

- [ ] T009 [P] [US1] Implement `kubectl create workloadidentityfederation <name>` with issuer, ServiceAccount, repeatable subject/audience, namespace, dry-run, validation, and output flags plus `github` and `gitlab` aliases in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` and register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`.
- [ ] T010 Implement the federation authenticator's issuer candidate matching, standard OIDC discovery/JWKS verification, signature and issuer/audience checks, 60-second `exp`/`nbf`/`iat` skew, required `iat` and `jti`, subject exact/prefix matching, deterministic creation-time ordering, and continue-on-candidate-failure behavior in `pkg/kubeapiserver/authenticator/workloadidentityfederation/authenticator.go`.
- [ ] T011 Build the authenticated `user.Info` from the current referenced ServiceAccount username, UID, standard groups, federation identity, and `JTI=<jti>` credential ID in `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go`; ensure it is not marked as a Kubernetes-issued ServiceAccount token.
- [ ] T012 Add a bounded successful verification/mapping cache keyed by token digest, capped by token expiry and configured reuse duration, and recheck current federation UID/generation and ServiceAccount existence/UID on every use in `pkg/kubeapiserver/authenticator/workloadidentityfederation/cache.go` and `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go`.
- [ ] T013 Append the federation authenticator after all operator-configured authenticators in `pkg/kubeapiserver/authenticator/config.go`, preserving existing authenticator precedence and making ordinary bearer authentication and TokenReview use the same chain.

**Checkpoint**: A valid CI token produces the referenced ServiceAccount identity through normal API authentication; invalid tokens do not authenticate through federation.

---

## Phase 4: User Story 2 - Let a central CI team deploy for product teams (Priority: P2)

**Goal**: Allow a federation in one namespace to target another namespace's ServiceAccount only with the target team's exact consent, while enforcing the namespace federation limit.

**Independent Test**: A target namespace administrator adds the exact federation reference to the ServiceAccount consent annotation; that federation can authenticate as the target account. Removing consent or using a different federation reference prevents use within the revocation bound. Concurrent creation cannot exceed the configured namespace limit.

### Implementation for User Story 2

- [ ] T014 [P] [US2] Implement parsing and exact matching for `ServiceAccount.metadata.annotations["authentication.k8s.io/workload-identity-federation-allow"]` as defined in `data-model.md` in `plugin/pkg/admission/workloadidentityfederation/consent.go`.
- [ ] T015 [US2] Add federation create/update admission checks for present cross-namespace ServiceAccount references and register the admission plugin in `plugin/pkg/admission/workloadidentityfederation/admission.go` and `plugin/pkg/admission/plugins.go`; leave missing target accounts non-ready and unusable until created with consent.
- [ ] T016 [US2] Recheck `ServiceAccount.metadata.annotations["authentication.k8s.io/workload-identity-federation-allow"]` from `data-model.md` against current informer state on every authentication and invalidate use after annotation removal in `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go`.
- [ ] T017 [US2] Add an operator-configurable per-namespace federation maximum with default 50 and enforce it using atomic namespace-scoped reservations, deletion release, and restart reconciliation in `pkg/kubeapiserver/options/options.go` and `plugin/pkg/admission/workloadidentityfederation/limit.go`.

**Checkpoint**: Remote identities require target-namespace consent, retain current ServiceAccount authorization behavior, and federation creation observes the configured cap.

---

## Phase 5: User Story 3 - Trust a build cluster or internal issuer (Priority: P2)

**Goal**: Support internal OIDC issuers, custom discovery endpoints, and configured certificate authorities while making issuer failures diagnosable.

**Independent Test**: Configure a reachable internal HTTPS issuer with a custom discovery URL and CA and verify a matching token authenticates. Break discovery, JWKS, TLS, or connectivity and verify the federation reports the attempted URL plus the available bounded HTTP or connection diagnostic and becomes unusable when verification cannot proceed.

### Implementation for User Story 3

- [ ] T018 [US3] Route discovery and JWKS requests through the API server egress selector, honor `spec.issuer.discoveryURL` and `spec.issuer.certificateAuthority`, and enforce HTTPS, timeouts, and response-size bounds in `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go`.
- [ ] T019 [US3] Share issuer provider and signing-key refresh state for identical issuer/discovery/CA configurations and expose the bounded diagnostic defined for `WorkloadIdentityFederation.status.conditions[IssuerReady].message` in `data-model.md`, including the attempted URL, HTTP status and at most 1 KiB of response body, or connection/TLS error, in `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go` and `pkg/kubeapiserver/authenticator/workloadidentityfederation/status.go`.
- [ ] T020 [US3] Reconcile `WorkloadIdentityFederation.status.conditions[IssuerReady]` from provider readiness and diagnostic changes through the federation status subresource in `pkg/kubeapiserver/authenticator/workloadidentityfederation/status.go`.

**Checkpoint**: Internal issuer connectivity is supported under API-server egress policy, and issuer readiness exposes bounded actionable diagnostics.

---

## Phase 6: User Story 4 - Reuse issuer claims for group-based permissions (Priority: P3)

**Goal**: Reuse existing operator JWT claim mapping and CEL validation semantics to add groups and extra identity information from verified federation claims.

**Independent Test**: Configure claim validation, group mapping, and extra mapping; matching claims appear in the authenticated identity and can use existing group permissions, while malformed, missing, or unsatisfied claim rules reject the token. With no subject restrictions, any subject from the trusted issuer passes the subject restriction check.

### Implementation for User Story 4

- [ ] T021 [US4] Compile federation `claimValidationRules` and reject missing, malformed, or false validation results using the operator JWT authenticator's existing CEL behavior in `pkg/kubeapiserver/authenticator/workloadidentityfederation/claims.go`.
- [ ] T022 [P] [US4] Implement claim-based and expression-based group/extra mappings with supported prefixes, append mapped groups to ServiceAccount groups, and prevent mappings from overriding federation or credential-ID extras in `pkg/kubeapiserver/authenticator/workloadidentityfederation/mappings.go`.

**Checkpoint**: Claim validation controls acceptance and configured claims contribute only permitted groups and extra values.

---

## Phase 7: User Story 5 - Diagnose and audit federated access (Priority: P3)

**Goal**: Let teams inspect federation readiness and recent subjects, and let identity review and audit consumers identify the federation used.

**Independent Test**: Describe a federation with readiness failures and successful authentications; output includes its spec, conditions, issuer diagnostic, and no more than the 20 most recent distinct subjects with last-seen times. TokenReview, SelfSubjectReview/`kubectl auth whoami`, and audit identity show the ServiceAccount identity and federation extra.

### Implementation for User Story 5

- [ ] T023 [US5] Reconcile `ServiceAccountFound` and `CrossNamespaceAuthorized`, coalesce successful subject observations asynchronously, and retain only the 20 most recently seen distinct subjects in `pkg/kubeapiserver/authenticator/workloadidentityfederation/status.go`; use `data-model.md` as the canonical constraint source for `WorkloadIdentityFederation.status.conditions[ServiceAccountFound]`, `WorkloadIdentityFederation.status.conditions[CrossNamespaceAuthorized]`, `WorkloadIdentityFederation.status.recentSubjects`, `WorkloadIdentityFederation.status.recentSubjects[].subject`, and `WorkloadIdentityFederation.status.recentSubjects[].lastSeen`.
- [ ] T024 [P] [US5] Implement `kubectl describe wif` output for the full spec, readiness conditions, bounded issuer diagnostics, and recent subjects in `staging/src/k8s.io/kubectl/pkg/describe/describe_workloadidentityfederation.go` and register it in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- [ ] T025 [US5] Ensure TokenReview, SelfSubjectReview, `kubectl auth whoami`, and audit identity propagation retain the ServiceAccount identity and federation namespace/name in `pkg/registry/authentication/tokenreview/storage.go`, `pkg/registry/authentication/selfsubjectreview/rest.go`, and `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami.go`.
- [ ] T026 [US5] Add low-cardinality component-base metrics for federation authentication outcomes, issuer fetch outcomes and durations, and cached federated identity count in `pkg/kubeapiserver/authenticator/workloadidentityfederation/metrics.go` and register them with the API-server metrics registry.

**Checkpoint**: Namespace users can diagnose readiness and subject history, and standard identity review/audit surfaces distinguish federated requests.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Finish operator configuration and check the integrated feature against its design scenarios.

- [ ] T027 Configure the successful identity decision reuse duration with a 15-minute default and operator override, independent of the 60-second revocation checks, in `pkg/kubeapiserver/options/options.go` and `pkg/kubeapiserver/authenticator/config.go`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No setup tasks are needed; the feature extends existing project infrastructure.
- **Foundational (Phase 2)**: Required before user stories. T002 precedes T003 and T004; T003 precedes T005; T005 and T001 precede T006; T006 precedes T007; T008 depends on the API being registered.
- **User Stories (Phase 3+)**: Depend on Foundational completion. User Story 2's live consent check builds on the cache/state checks in T012. User Story 3 extends the basic issuer path in T010. User Story 4 extends verified claims and identity construction in T010–T011. User Story 5 consumes readiness and user identity data from earlier stories.
- **Polish (Phase 8)**: Depends on the relevant user stories being implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational; delivers the MVP.
- **User Story 2 (P2)**: Can start after Foundational; consent enforcement extends the live federation and ServiceAccount checks from User Story 1.
- **User Story 3 (P2)**: Can start after Foundational; extends User Story 1's default issuer provider with internal networking, custom discovery, and CA support.
- **User Story 4 (P3)**: Builds on User Story 1's verified token claims and ServiceAccount identity construction.
- **User Story 5 (P3)**: Builds on status, identity, and issuer data produced by User Stories 1–3.

### Within Each User Story

- Implement the core acceptance path before optional refinements.
- Keep user identity creation independent of token username/UID claims.
- Status writes and subject-history updates must remain asynchronous and bounded.

### Parallel Opportunities

- T001 and T002 can run in parallel; T009 can be developed alongside the authenticator core after the API contract is established.
- T014 can run in parallel with the API-server-side work in User Story 2; T017 uses separate options and admission files from the consent helper.
- In User Story 5, T024 can run in parallel with status and metrics work because it is in kubectl describe files.
- User Stories 2 and 3 can proceed in parallel after Foundational; User Story 4 and 5 can proceed when their stated inputs are available.

---

## Parallel Example: User Story 1

```text
Task: T009 Implement the workloadidentityfederation create command in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go
Task: T010 Implement the baseline dynamic JWT verifier in pkg/kubeapiserver/authenticator/workloadidentityfederation/authenticator.go
```

## Parallel Example: User Story 5

```text
Task: T023 Implement status reconciliation and bounded recent-subject history in pkg/kubeapiserver/authenticator/workloadidentityfederation/status.go
Task: T024 Implement kubectl describe output in staging/src/k8s.io/kubectl/pkg/describe/describe_workloadidentityfederation.go
Task: T026 Add bounded-cardinality federation metrics in pkg/kubeapiserver/authenticator/workloadidentityfederation/metrics.go
```

## Parallel Example: User Story 2

```text
Task: T014 Implement consent annotation parsing in plugin/pkg/admission/workloadidentityfederation/consent.go
Task: T017 Implement namespace federation reservations in plugin/pkg/admission/workloadidentityfederation/limit.go
```

## Parallel Example: User Story 3

No safe file-level parallel tasks are defined: T019 extends the issuer provider from T018, and T020 consumes its readiness diagnostics.

## Parallel Example: User Story 4

```text
Task: T021 Compile and evaluate claim validation rules in pkg/kubeapiserver/authenticator/workloadidentityfederation/claims.go
Task: T022 Implement independent group and extra mapping logic in pkg/kubeapiserver/authenticator/workloadidentityfederation/mappings.go
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Foundational API, storage, feature gate, and shared informer work.
2. Complete User Story 1 authentication and create-command work.
3. Validate User Story 1 independently using its acceptance criterion and the token scenarios in `quickstart.md`.
4. Deliver the same-namespace CI federation path as the MVP.

### Incremental Delivery

1. Add User Story 2 for explicit cross-namespace consent and namespace limits.
2. Add User Story 3 for internal issuer connectivity and actionable diagnostics.
3. Add User Story 4 for claim validation and mappings.
4. Add User Story 5 for readiness/subject inspection, identity review, audit, and metrics.
5. Finish operator cache configuration and align quickstart scenarios.
