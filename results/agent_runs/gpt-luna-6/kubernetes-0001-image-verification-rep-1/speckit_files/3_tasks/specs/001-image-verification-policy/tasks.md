---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/image-verification-api.md](contracts/image-verification-api.md)

**Tests**: Included because the feature specification defines independent verification scenarios and the plan requires API and apiserver integration coverage.

**Organization**: Tasks are grouped by user story so enforcement, staged adoption, namespace parameters, and keyless trust can be implemented and validated as separate increments after shared API-server foundations.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the same phase because they touch different files and have no dependency on incomplete tasks.
- **[Story]**: User story from [spec.md](spec.md), numbered in priority order.
- Every task description names its target file or generated-file workflow.

## Path Conventions

This is a Kubernetes built-in API and kube-apiserver admission feature. Paths are repository-root relative and follow [plan.md](plan.md).

## Phase 1: Setup

**Purpose**: Prepare the verifier dependency using repository dependency workflows.

- [ ] T001 Pin the selected Cosign v3 and OCI transport modules with `hack/pin-dependency.sh`, then update vendored modules with `hack/update-vendor.sh` (targets: `go.mod`, `go.sum`, `vendor/`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the shared API-server API, storage, feature gate, and informer foundations required by all stories.

- [ ] T002 Define versioned `ImageVerificationPolicy` and `ImageVerificationPolicyBinding` API types and registration in `staging/src/k8s.io/api/imageverification/v1alpha1/types.go` and `staging/src/k8s.io/api/imageverification/v1alpha1/register.go`
- [ ] T003 Implement defaults in `pkg/apis/imageverification/v1alpha1/defaults.go` and field validation in `pkg/apis/imageverification/validation/validation.go`, resolving each constraint from [data-model.md](data-model.md): `ImageVerificationPolicy.spec.imageRules[]`, `ImageVerificationPolicy.spec.imageRules[].imagePatterns[]`, `ImageVerificationPolicy.spec.imageRules[].signatures`, `ImageVerificationPolicy.spec.imageRules[].signatures.keylessIdentities[]`, `ImageVerificationPolicy.spec.imageRules[].attestations[]`, `ImageVerificationPolicy.spec.trustService`, `ImageVerificationPolicy.spec.allowedParameters[]`, `ImageVerificationPolicy.spec.validationAction`, `ImageVerificationPolicy.spec.verificationFailurePolicy`, `ImageVerificationPolicy.spec.timeout`, `ImageVerificationPolicyBinding.metadata.namespace`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.workloadSelector`, and `ImageVerificationPolicyBinding.spec.parametersRef`
- [ ] T004 Add internal API types, conversions, and installation scheme in `pkg/apis/imageverification/types.go`, `pkg/apis/imageverification/v1alpha1/conversion.go`, and `pkg/apis/imageverification/install/install.go`
- [ ] T005 Register cluster-scoped policy and namespaced binding strategies/storage in `pkg/registry/imageverification/imageverificationpolicy/strategy.go`, `pkg/registry/imageverification/imageverificationpolicy/storage/storage.go`, `pkg/registry/imageverification/imageverificationpolicybinding/strategy.go`, and `pkg/registry/imageverification/imageverificationpolicybinding/storage/storage.go`; add the API group storage provider in `pkg/registry/imageverification/rest/storage_imageverification.go` and `pkg/controlplane/apiserver/apis.go`
- [ ] T006 Generate deep-copy, conversion, OpenAPI, client, informer, and lister artifacts with `make update` for `staging/src/k8s.io/api/imageverification/` and `staging/src/k8s.io/client-go/`; do not hand-edit generated files
- [ ] T007 Add the alpha-disabled-by-default feature gate in `pkg/features/kube_features.go`, register API versions in `pkg/controlplane/import_known_versions.go`, and gate API exposure in `pkg/controlplane/apiserver/apis.go`
- [ ] T008 Add the validating admission plugin factory, registration, and informer/lister injection in `plugin/pkg/admission/imageverification/admission.go`, `plugin/pkg/admission/imageverification/register.go`, and `pkg/kubeapiserver/options/plugins.go`

**Checkpoint**: The gated API is discoverable and stored, and kube-apiserver can construct the plugin with informer-backed inputs.

---

## Phase 3: User Story 1 - Enforce verified workload images (Priority: P1) 🎯 MVP

**Goal**: Admit in-scope images only when they satisfy enforcing signature and attestation requirements, with bounded failure behavior and no Pod mutation.

**Independent Test**: With the gate enabled, activate an enforcing policy and binding; submit Pods with valid, unsigned, and missing-attestation images. The valid Pod is admitted, failing Pods are denied with policy/image identified, and unmatched images remain unaffected.

### Tests for User Story 1

- [ ] T009 [P] [US1] Add policy defaulting and validation cases for malformed patterns, invalid trust rules, unsupported actions, timeout bounds, and CEL limits in `pkg/apis/imageverification/validation/validation_test.go`
- [ ] T010 [P] [US1] Add verifier tests for digest resolution, signature verification, attestation binding, predicate type checks, and CEL results using fake OCI and trust transports in `plugin/pkg/admission/imageverification/verifier_test.go`
- [ ] T011 [P] [US1] Add admission tests for workload selectors, regular/init/ephemeral image extraction, policy matching, multi-policy decisions, and Pod immutability in `plugin/pkg/admission/imageverification/admission_test.go`

### Implementation for User Story 1

- [ ] T012 [P] [US1] Implement image glob compilation, namespace binding selection, and extraction of regular, init, and ephemeral container images in `plugin/pkg/admission/imageverification/matching.go`
- [ ] T013 [P] [US1] Implement context-aware tag-to-digest resolution and registry-host-scoped credential selection in `plugin/pkg/admission/imageverification/registry.go`
- [ ] T014 [US1] Implement public-key signature verification, OCI attestation retrieval and digest/signature binding, and cost-limited CEL predicate evaluation in `plugin/pkg/admission/imageverification/verifier.go`
- [ ] T015 [US1] Evaluate every in-scope image against every matching policy, reject missing policy configuration with an actionable error, bypass skip-annotated namespaces while recording them out of scope, and deny completed mismatches for Enforce in `plugin/pkg/admission/imageverification/admission.go`
- [ ] T016 [US1] Apply the shortest applicable policy timeout and distinguish unavailable registry/trust results from completed mismatches for Fail and Ignore in `plugin/pkg/admission/imageverification/admission.go`
- [ ] T017 [US1] Add a bounded concurrency-safe decision cache keyed by resolved digest, policy UID/resourceVersion, and effective parameter UID/resourceVersions with plugin-configurable TTL defaulting to five minutes in `plugin/pkg/admission/imageverification/cache.go` and `plugin/pkg/admission/imageverification/config.go`
- [ ] T018 [US1] Record policy, image, digest, outcome, unavailable, fail-open, and namespace-skip results as compact request audit annotation data in `plugin/pkg/admission/imageverification/audit.go`
- [ ] T019 [US1] Add apiserver integration coverage for API-created policy/binding admission, unmatched and multi-image Pods, Fail/Ignore timeout behavior, and no Pod mutation in `test/integration/apiserver/image_verification_test.go`

**Checkpoint**: User Story 1 admits valid in-scope images, rejects enforced mismatches, follows configured unavailable-verification behavior, and leaves submitted Pods unchanged.

---

## Phase 4: User Story 2 - Adopt policies in stages (Priority: P2)

**Goal**: Allow Warn and Audit adoption before enforcement, with client warnings and recorded decisions for completed mismatches.

**Independent Test**: Submit a failing workload under Warn and Audit policies and confirm admission plus the configured feedback; switch to Enforce and confirm denial after the updated policy is observed.

### Tests for User Story 2

- [ ] T020 [P] [US2] Add tests for Warn admission and actionable policy/image warnings, Audit admission and audit records, and updated Enforce behavior in `plugin/pkg/admission/imageverification/admission_modes_test.go`
- [ ] T021 [P] [US2] Add API-server integration coverage for Warn, Audit, policy update observation, and subsequent Enforce denial in `test/integration/apiserver/image_verification_modes_test.go`

### Implementation for User Story 2

- [ ] T022 [P] [US2] Implement Warn and Audit mismatch outcomes while preserving Enforce denial behavior in `plugin/pkg/admission/imageverification/admission.go`
- [ ] T023 [P] [US2] Return actionable client warnings for Warn decisions and include equivalent mismatch details in the request audit annotation in `plugin/pkg/admission/imageverification/audit.go`

**Checkpoint**: Warn and Audit admit mismatching Pods with the required feedback; Enforce rejects them.

---

## Phase 5: User Story 3 - Supply namespace-specific trust inputs (Priority: P2)

**Goal**: Let namespace bindings provide only policy-authorized trust parameters, isolated to selected workloads in that namespace.

**Independent Test**: Bind a policy that allows a namespace key, verify that key-signed images pass only for the bound namespace/workloads, and confirm the binding cannot alter policy action or failure behavior.

### Tests for User Story 3

- [ ] T024 [P] [US3] Add tests for permitted and rejected parameter sources/keys, missing references, namespace isolation, and attempts to override policy-controlled fields in `pkg/apis/imageverification/validation/validation_test.go`
- [ ] T025 [P] [US3] Add admission tests showing namespace parameter changes create distinct cache identities and affect only the matching binding in `plugin/pkg/admission/imageverification/parameters_test.go`
- [ ] T026 [P] [US3] Add API-server integration coverage for namespace-local ConfigMap trust parameters, binding selection, and cross-namespace isolation in `test/integration/apiserver/image_verification_parameters_test.go`

### Implementation for User Story 3

- [ ] T027 [US3] Resolve binding parameter references and enforce the policy-declared source/key contract in `plugin/pkg/admission/imageverification/parameters.go`
- [ ] T028 [US3] Merge permitted namespace trust inputs into verification configuration without accepting binding overrides for action, failure behavior, timeout, patterns, or predicates in `plugin/pkg/admission/imageverification/parameters.go`
- [ ] T029 [US3] Include parameter object UID/resourceVersion in decision and compiled-program cache identities in `plugin/pkg/admission/imageverification/cache.go`

**Checkpoint**: Namespace-specific trust values affect only their authorized binding and cannot weaken policy-controlled behavior.

---

## Phase 6: User Story 4 - Verify keyless signatures (Priority: P3)

**Goal**: Verify keyless signatures against trusted certificate chains and configured OIDC issuer and signing identity alternatives, using public defaults or private trust services.

**Independent Test**: Configure issuer and subject identities and a trust root; matching signatures satisfy the policy, while untrusted chains and non-matching identities fail it. Repeat with a private trust service configuration.

### Tests for User Story 4

- [ ] T030 [P] [US4] Add tests for matching and non-matching issuer/subject pairs, multiple authorized identity alternatives, untrusted certificate chains, and invalid signatures in `plugin/pkg/admission/imageverification/verifier_keyless_test.go`
- [ ] T031 [P] [US4] Add integration coverage for public Sigstore defaults and a privately configured trust bundle/service in `test/integration/apiserver/image_verification_keyless_test.go`

### Implementation for User Story 4

- [ ] T032 [P] [US4] Implement keyless certificate-chain verification and independently verify each authorized issuer/subject alternative in `plugin/pkg/admission/imageverification/verifier.go`
- [ ] T033 [P] [US4] Configure public Sigstore defaults and policy-selected private trust roots and service endpoints in `plugin/pkg/admission/imageverification/trust.go`

**Checkpoint**: Keyless decisions require both cryptographic verification and a match against a configured authorized identity and trust chain.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete bounded-cardinality observability and validate the documented workflow across stories.

- [ ] T034 Add bounded-cardinality decision, fail-open, cache hit/miss counters and verification-duration histogram in `plugin/pkg/admission/imageverification/metrics.go`
- [ ] T035 Add the plugin metrics registration and lifecycle wiring in `plugin/pkg/admission/imageverification/metrics.go` and `pkg/kubeapiserver/options/plugins.go`
- [ ] T036 Run the focused API, admission, and apiserver integration commands from `specs/001-image-verification-policy/quickstart.md` and correct feature implementation issues before declaring completion in the referenced `pkg/apis/imageverification/`, `plugin/pkg/admission/imageverification/`, and `test/integration/apiserver/` files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 prepares verifier dependencies; it must precede verifier implementation.
- **Foundational (Phase 2)**: T002–T008 are sequential prerequisites for all stories: API declarations precede validation and registration; storage and generated clients depend on API types; plugin construction depends on the gate and informer plumbing.
- **User Stories (Phase 3+)**: All stories depend on Phase 2. US1 also depends on T001. US2 and US3 build on the US1 policy decision and admission path. US4 builds on the US1 verifier interface and trust configuration.
- **Polish (Phase 7)**: Depends on the stories whose decision outcomes and cache behavior it measures.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2 and T001. No dependency on another story; it is the MVP.
- **US2 (P2)**: Starts after US1's admission and audit path (T015, T018); extends mismatch behavior and client feedback.
- **US3 (P2)**: Starts after US1's verifier and cache (T014, T017); adds permitted binding inputs and parameter-version isolation. It can proceed independently of US2.
- **US4 (P3)**: Starts after US1's verifier interface (T014); adds keyless identity and trust-service support. It can proceed independently of US2 and US3 except that parameter-supplied trust sources use US3's parameter resolution.

### Within Each User Story

- Story tests are written before their implementation tasks.
- API and matching foundations precede verification and admission decisions.
- Parameter resolution precedes parameter-aware cache identity.
- Keyless trust configuration and identity checks both feed the verifier before integration validation.

### Parallel Opportunities

- In US1, T009, T010, and T011 can be developed in parallel; after those tests, T012 and T013 can proceed in parallel.
- In US2, T020 and T021 can proceed in parallel; after them, T022 and T023 touch separate files and can proceed in parallel.
- In US3, T024–T026 can proceed in parallel; T027 and T028 share `parameters.go` and should be done sequentially, followed by T029.
- In US4, T030 and T031 can proceed in parallel; T032 and T033 touch separate files and can proceed in parallel after the verifier interface is available.
- US2 and US3 can proceed in parallel after US1; US4 can also proceed in parallel if it does not depend on binding-supplied trust inputs.
- In the final phase, complete T034 and T035 sequentially before T036 runs the quickstart validation.

## Parallel Example: User Story 1

```bash
# Independent tests can be implemented together:
Task: "Add policy validation cases in pkg/apis/imageverification/validation/validation_test.go"
Task: "Add verifier cases with fake OCI and trust transports in plugin/pkg/admission/imageverification/verifier_test.go"
Task: "Add matching and immutability cases in plugin/pkg/admission/imageverification/admission_test.go"

# Once the shared API foundation is ready, matching and registry resolution use separate files:
Task: "Implement workload image and binding matching in plugin/pkg/admission/imageverification/matching.go"
Task: "Implement bounded digest resolution in plugin/pkg/admission/imageverification/registry.go"
```

## Parallel Example: User Story 2

```bash
Task: "Add Warn/Audit admission tests in plugin/pkg/admission/imageverification/admission_modes_test.go"
Task: "Add Warn/Audit API-server integration cases in test/integration/apiserver/image_verification_modes_test.go"
```

## Parallel Example: User Story 3

```bash
Task: "Add parameter validation tests in pkg/apis/imageverification/validation/validation_test.go"
Task: "Add parameter isolation admission tests in plugin/pkg/admission/imageverification/parameters_test.go"
Task: "Add ConfigMap binding integration tests in test/integration/apiserver/image_verification_parameters_test.go"
```

## Parallel Example: User Story 4

```bash
Task: "Add keyless identity and certificate tests in plugin/pkg/admission/imageverification/verifier_test.go"
Task: "Add public/private trust-service integration tests in test/integration/apiserver/image_verification_keyless_test.go"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 and its independent tests.
3. Validate trusted, unsigned, missing-attestation, unmatched, timeout, and fail-open scenarios.
4. Stop with an independently usable alpha enforcement path; defer staged adoption, namespace parameters, and keyless trust to their own increments.

### Incremental Delivery

1. Deliver the shared API-server foundation.
2. Deliver US1 as the MVP and validate it independently.
3. Add US2 Warn/Audit feedback and verify policy mode updates.
4. Add US3 namespace-specific parameters and isolation.
5. Add US4 keyless verification and private trust services.
6. Add cross-cutting metrics and run the quickstart validation.

### Parallel Team Strategy

Complete Phase 2 together, then assign US2 and US3 independently after US1 establishes the admission and verifier interfaces. US4 can proceed alongside them when it uses policy-level trust configuration; integrate binding-supplied trust after US3's parameter resolver is ready.

## Notes

- `[P]` tasks use different files and have no dependency on incomplete tasks.
- Story labels map to user stories in [spec.md](spec.md).
- Data-model constraints are cited in T003 at the field that owns each rule; validation behavior should use that document as canonical source.
- Generated API/client artifacts are created through `make update`; never hand-edit generated files.
- Dependency metadata and vendored code are maintained only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
