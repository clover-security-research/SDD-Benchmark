---

description: "Task list for image signature and attestation verification policy"
---

# Tasks: Image Signature and Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)

**Tests**: Include unit, integration, and end-to-end tasks because the plan specifies these validation layers and the spec defines independent test criteria and acceptance scenarios.

**Organization**: Tasks are grouped by user story to enable independent implementation and validation of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because the task touches different files and has no dependency on incomplete tasks.
- **[Story]**: User story label corresponding to `spec.md`.
- Every task description names the implementation or test file path.

## Path Conventions

- Kubernetes source paths are relative to the repository root.
- API types are authored under `staging/src/k8s.io/api/imageverification/v1alpha1/`; internal API, registry, and admission code are under the paths shown below.

## Phase 1: Setup

**Purpose**: Review and add the external verification dependencies using Kubernetes dependency workflows.

- [X] T001 Review and select maintained Sigstore verification and OCI registry modules, then pin them with `hack/pin-dependency.sh` and update vendored dependencies with `hack/update-vendor.sh`; do not edit `go.mod` or `vendor/` directly.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the feature gate and admission-plugin wiring that all user stories require.

- [X] T002 [P] Declare the disabled-by-default `ImageVerificationPolicy` alpha feature gate in `pkg/features/kube_features.go` and add the gated admission plugin registration and initializer wiring in `pkg/kubeapiserver/options/plugins.go` and `pkg/kubeapiserver/admission/initializer.go`.

**Checkpoint**: Feature-gate and plugin wiring are ready; story work can proceed after T001 and T002.

---

## Phase 3: User Story 1 - Enforce trusted images (Priority: P1) 🎯 MVP

**Goal**: Define and bind a policy, evaluate every matching image by its resolved digest, and reject workloads that fail an enforcing policy without modifying the Pod.

**Independent Test**: With an active enforcing policy, submit Pods containing passing and failing in-scope images, plus an out-of-scope image; confirm pass admission, actionable denial for failure, correct tag digest resolution, and unchanged Pod fields.

### Tests for User Story 1

- [X] T003 [P] [US1] Add API validation tests for policy and binding schemas, defaults, selectors, and image-pattern validation in `pkg/apis/imageverification/validation/validation_test.go`.
- [X] T004 [P] [US1] Add admission evaluator tests for policy/binding scope, regular/init/ephemeral images, namespace skip, multi-policy enforcement, warning-free enforcement denial, and Pod immutability in `plugin/pkg/admission/imageverification/admission_test.go`.
- [X] T005 [P] [US1] Add image resolver and public-key signature/attestation verification tests, including digest-pinned and tag-based references, in `plugin/pkg/admission/imageverification/verifier_test.go`.
- [X] T006 [P] [US1] Add API storage and feature-gate integration coverage for discovery, CRUD, and admission plugin availability in `test/integration/apiserver/imageverification/imageverification_test.go`.

### Implementation for User Story 1

- [X] T007 [P] [US1] Define external `ImageVerificationPolicy` and `ImageVerificationPolicyBinding` API types and registration in `staging/src/k8s.io/api/imageverification/v1alpha1/types.go` and `staging/src/k8s.io/api/imageverification/v1alpha1/register.go`; cover `data-model.md`: `ImageVerificationPolicy.spec.imagePatterns[]`, `ImageVerificationPolicy.spec.namespaceSelector`, `ImageVerificationPolicy.spec.workloadSelector`, `ImageVerificationPolicy.spec.signatureRequirements[]`, `ImageVerificationPolicy.spec.attestationRequirements[]`, `ImageVerificationPolicy.spec.allowNamespaceTrustParameters`, `ImageVerificationPolicy.spec.action`, `ImageVerificationPolicy.spec.failureBehavior`, `ImageVerificationPolicy.spec.timeout`, `ImageVerificationPolicy.spec.cacheTTL`, `ImageVerificationPolicy.spec.registryConfiguration`, `ImageVerificationPolicyBinding.metadata.namespace`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.workloadSelector`, and `ImageVerificationPolicyBinding.spec.trustParametersRef`.
- [X] T008 [US1] Add internal policy and binding types, conversions, defaults, and field-specific validation in `pkg/apis/imageverification/types.go`, `pkg/apis/imageverification/defaults.go`, `pkg/apis/imageverification/conversion.go`, and `pkg/apis/imageverification/validation/validation.go`; resolve constraints from `data-model.md`: `ImageVerificationPolicy.spec.imagePatterns[]`, `ImageVerificationPolicy.spec.namespaceSelector`, `ImageVerificationPolicy.spec.workloadSelector`, `ImageVerificationPolicy.spec.signatureRequirements[]`, `ImageVerificationPolicy.spec.attestationRequirements[]`, `ImageVerificationPolicy.spec.allowNamespaceTrustParameters`, `ImageVerificationPolicy.spec.action`, `ImageVerificationPolicy.spec.failureBehavior`, `ImageVerificationPolicy.spec.timeout`, `ImageVerificationPolicy.spec.cacheTTL`, `ImageVerificationPolicy.spec.registryConfiguration`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.workloadSelector`, and `ImageVerificationPolicyBinding.spec.trustParametersRef`.
- [X] T009 [US1] Add policy and binding REST storage strategies and generic-registry storage in `pkg/registry/imageverification/imageverificationpolicy/strategy.go`, `pkg/registry/imageverification/imageverificationpolicy/storage/storage.go`, `pkg/registry/imageverification/imageverificationpolicybinding/strategy.go`, and `pkg/registry/imageverification/imageverificationpolicybinding/storage/storage.go`.
- [X] T010 [US1] Install the API scheme and generated API artifacts, expose the gated resources through `pkg/apis/imageverification/install/install.go` and `pkg/controlplane/apiserver.go`, and run `make update` to generate the standard deepcopy, conversion, OpenAPI, client, informer, and lister outputs.
- [X] T011 [P] [US1] Implement image glob matching and policy/binding/namespace/workload selection, including `image-verification.k8s.io/skip: "true"`, in `plugin/pkg/admission/imageverification/scope.go` and `plugin/pkg/admission/imageverification/patterns.go`.
- [X] T012 [US1] Implement apiserver-side tag-to-digest resolution, bounded registry access, and credential selection in the required Pod pull-secret, ServiceAccount pull-secret, then cluster credential order in `plugin/pkg/admission/imageverification/registry.go` and `plugin/pkg/admission/imageverification/credentials.go`.
- [X] T013 [US1] Implement the maintained Sigstore adapter for digest-bound public-key signature and required-attestation discovery and verification in `plugin/pkg/admission/imageverification/sigstore.go` and `plugin/pkg/admission/imageverification/attestations.go`; use bounded CEL predicate evaluation and do not implement cryptography locally.
- [X] T014 [US1] Define the per-policy/image decision and bounded audit summary in `plugin/pkg/admission/imageverification/decision.go`; represent `data-model.md` fields `VerificationDecision.policyRef`, `VerificationDecision.bindingRef`, `VerificationDecision.imageReference`, `VerificationDecision.resolvedDigest`, `VerificationDecision.outcome`, `VerificationDecision.signatureResult`, `VerificationDecision.attestationResults[]`, `VerificationDecision.failureCategory`, `VerificationDecision.failOpen`, `VerificationDecision.evaluatedAt`, and `VerificationDecision.duration` without retaining secret material or full predicate payloads.
- [X] T015 [US1] Implement the validating admission handler and evaluator in `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/evaluator.go`; inspect create, update, and ephemeral-container updates, evaluate each applicable policy independently, reject on any failed `Enforce` result, and never mutate the submitted Pod.
- [X] T016 [US1] Record bounded policy decision summaries through admission audit annotations in `plugin/pkg/admission/imageverification/audit.go`, identifying matched images, resolved digests, outcomes, failures, and namespace exclusion without exposing credentials or trust material.

**Checkpoint**: User Story 1 admits verified in-scope workloads and rejects failed enforcing decisions independently of preview modes and namespace trust delegation.

---

## Phase 4: User Story 2 - Preview policy outcomes (Priority: P2)

**Goal**: Allow operators to preview failed policy decisions in warning and audit modes, then promote the policy to enforcement.

**Independent Test**: Submit passing and failing matching Pods under `Warn` and `Audit`; confirm admission and audit records in both modes, a client warning only for `Warn`, then switch to `Enforce` and confirm rejection.

### Tests for User Story 2

- [X] T017 [P] [US2] Add warning, audit, and action-promotion admission tests in `plugin/pkg/admission/imageverification/actions_test.go`.

### Implementation for User Story 2

- [X] T018 [US2] Implement `Warn` and `Audit` admission outcomes, standard Kubernetes warning headers for `Warn`, and no warning for `Audit` in `plugin/pkg/admission/imageverification/actions.go`; preserve audit summaries for both and apply only the policy-controlled action.

**Checkpoint**: Preview decisions admit failed workloads and remain visible through the response warning and audit record as specified.

---

## Phase 5: User Story 3 - Supply namespace trust parameters (Priority: P2)

**Goal**: Let namespace owners provide and rotate delegated trust inputs while cluster policy retains control of enforcement and failure behavior.

**Independent Test**: Create namespace trust parameters and a same-namespace binding for a policy that permits delegation; verify a matching key passes, a different key fails, rotation takes effect, and a policy without delegation rejects or ignores the reference without weakening cluster requirements.

### Tests for User Story 3

- [X] T019 [P] [US3] Add trust-parameter validation, same-namespace reference, delegation, unauthorized override, and rotation/cache-invalidation tests in `pkg/apis/imageverification/validation/trustparameters_test.go` and `plugin/pkg/admission/imageverification/trustparameters_test.go`.

### Implementation for User Story 3

- [X] T020 [P] [US3] Define external and internal `ImageVerificationTrustParameters` types and registration in `staging/src/k8s.io/api/imageverification/v1alpha1/types.go`, `pkg/apis/imageverification/types.go`, and `pkg/apis/imageverification/install/install.go`; resolve constraints from `data-model.md`: `ImageVerificationTrustParameters.metadata.namespace`, `ImageVerificationTrustParameters.spec.publicKeys[]`, `ImageVerificationTrustParameters.spec.trustRoots[]`, `ImageVerificationTrustParameters.spec.keylessIdentities[]`, and `ImageVerificationTrustParameters.spec.endpointConfiguration`.
- [X] T021 [US3] Validate public key and root encodings, delegated identity and endpoint fields, namespace ownership boundaries, and policy-permitted same-namespace references in `pkg/apis/imageverification/validation/trustparameters.go` and `pkg/registry/imageverification/imageverificationtrustparameters/strategy.go`; use `data-model.md` definitions for `ImageVerificationTrustParameters.spec.publicKeys[]`, `ImageVerificationTrustParameters.spec.trustRoots[]`, `ImageVerificationTrustParameters.spec.keylessIdentities[]`, `ImageVerificationTrustParameters.spec.endpointConfiguration`, and `ImageVerificationPolicyBinding.spec.trustParametersRef`.
- [X] T022 [US3] Add namespaced trust-parameter REST storage in `pkg/registry/imageverification/imageverificationtrustparameters/storage/storage.go` and expose the resource in `pkg/controlplane/apiserver.go`.
- [X] T023 [US3] Apply delegated namespace trust inputs during evaluation without allowing them to change cluster-controlled action, failure behavior, required attestations, or non-delegated trust constraints in `plugin/pkg/admission/imageverification/trustparameters.go`.
- [X] T024 [US3] Run `make update` to regenerate API deepcopy, conversion, OpenAPI, client, informer, and lister artifacts for the trust-parameter resource.

**Checkpoint**: Authorized namespace trust updates affect subsequent evaluations while policy-controlled requirements remain authoritative.

---

## Phase 6: User Story 4 - Verify keyless identities and handle unavailable services (Priority: P3)

**Goal**: Verify keyless signatures against allowed issuer, identity, and trust root, and apply configured failure behavior when registry or trust services fail.

**Independent Test**: Evaluate matching and mismatching keyless identities and trust chains; simulate timeout and unavailable services under `Fail` and `Ignore`; confirm denial versus recorded fail-open admission.

### Tests for User Story 4

- [X] T025 [P] [US4] Add keyless identity, trust-chain, timeout, unavailable-service, and `Fail`/`Ignore` admission tests in `plugin/pkg/admission/imageverification/keyless_test.go` and `plugin/pkg/admission/imageverification/failures_test.go`.

### Implementation for User Story 4

- [X] T026 [US4] Implement keyless certificate issuer and identity matching against selected public or private trust roots in `plugin/pkg/admission/imageverification/keyless.go`; read `data-model.md` constraints for `ImageVerificationPolicy.spec.signatureRequirements[]`, `ImageVerificationPolicy.spec.registryConfiguration`, and `ImageVerificationTrustParameters.spec.keylessIdentities[]` and `ImageVerificationTrustParameters.spec.trustRoots[]`.
- [X] T027 [US4] Apply the effective policy timeout to registry and trust calls and implement `Fail` rejection versus `Ignore` recorded fail-open behavior in `plugin/pkg/admission/imageverification/failures.go`; use `data-model.md` definitions for `ImageVerificationPolicy.spec.failureBehavior` and `ImageVerificationPolicy.spec.timeout`.
- [X] T028 [US4] Validate configured registry and trust endpoints, bound outbound concurrency and response sizes, and prevent unsafe redirects or cross-host credential forwarding in `plugin/pkg/admission/imageverification/transport.go`.
- [X] T029 [US4] Add fail-open audit summaries without credentials or trust data in `plugin/pkg/admission/imageverification/audit.go` and expose failure outcomes to the admission evaluator in `plugin/pkg/admission/imageverification/evaluator.go`.

**Checkpoint**: Keyless identity mismatches fail cryptographic verification; service outages follow policy failure behavior and fail-open admissions remain separately observable.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete cache behavior, metrics, broad scenarios, and operator validation guidance.

- [X] T030 [P] [US1] Add deterministic decision caching keyed by canonical digest and policy, binding, and trust-parameter revisions, with bounded capacity, expiry, and no successful caching of transient service errors in `plugin/pkg/admission/imageverification/cache.go`; resolve `data-model.md` definitions for `VerificationCacheEntry.decision`, `VerificationCacheEntry.expiryTime`, `VerificationCacheEntry.evaluationKey`, `ImageVerificationPolicy.metadata.name`, `ImageVerificationPolicy.metadata.uid`, `ImageVerificationPolicy.metadata.resourceVersion`, `ImageVerificationPolicy.metadata.generation`, `ImageVerificationPolicyBinding.metadata.namespace`, `ImageVerificationPolicyBinding.metadata.resourceVersion`, `ImageVerificationPolicyBinding.metadata.generation`, `ImageVerificationTrustParameters.metadata.namespace`, `ImageVerificationTrustParameters.metadata.resourceVersion`, and `ImageVerificationTrustParameters.metadata.generation`.
- [X] T031 [P] [US1] Expose bounded-label decision, fail-open, cache-use, and verification-duration metrics in `plugin/pkg/admission/imageverification/metrics.go`; do not label by image, namespace, or policy name.
- [X] T032 [P] [US1] Add end-to-end coverage for signed/unsigned images, attestations, image scope, namespace skip, tag and digest references, and unchanged Pod objects in `test/e2e/imageverification/imageverification.go` and fixtures under `test/e2e/testing-manifests/imageverification/`.
- [X] T033 [P] [US2] Add end-to-end warning and audit mode scenarios, including promotion to enforcement, in `test/e2e/imageverification/actions.go`.
- [X] T034 [P] [US3] Add end-to-end namespace trust delegation and rotation scenarios in `test/e2e/imageverification/trustparameters.go`.
- [X] T035 [P] [US4] Add end-to-end keyless identity and registry/trust outage scenarios for both failure behaviors in `test/e2e/imageverification/keyless-failures.go`.
- [X] T036 Update `specs/001-image-verification-policy/quickstart.md` with the final API fields, feature-gate invocation, test commands, fixtures, expected warnings/audit records, and observable metric names.
- [X] T037 Run the quickstart validation commands from `specs/001-image-verification-policy/quickstart.md` and correct any implementation or documentation mismatch.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 reviews and installs the required verifier and registry dependencies using the repository scripts.
- **Foundational (Phase 2)**: T002 depends on T001 and blocks API exposure and admission implementation.
- **User Stories (Phases 3–6)**: Each story depends on T001–T002. User Story 1 is the foundation for the preview, delegated trust, and keyless/outage behavior described by later stories.
- **Polish (Phase 7)**: Cache and metrics depend on the decision/evaluator code from User Story 1; end-to-end scenarios depend on their respective story implementations. Quickstart validation depends on all implemented scenarios it documents.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T001–T002 and delivers policy/binding APIs and enforcing admission.
- **User Story 2 (P2)**: Depends on User Story 1's decision and audit path; adds preview actions and warnings.
- **User Story 3 (P2)**: Depends on User Story 1's policy/binding APIs and verifier; adds delegated namespace parameters. It can proceed independently of User Story 2 once User Story 1 is complete.
- **User Story 4 (P3)**: Depends on User Story 1's resolver, verifier, and evaluator; keyless and failure behavior can proceed independently of User Stories 2 and 3 once User Story 1 is complete.

### Within Each User Story

- Add the story's tests before implementing its behavior.
- Define API types and validation before storage and admission integration.
- Implement resolution and verification before policy evaluation.
- Complete audit and admission behavior before the story checkpoint.

### Parallel Opportunities

- After T001–T002, User Story 1 test files T003–T006 can be authored independently.
- Within User Story 1, T011's scope/pattern files can proceed alongside T007–T010 API and storage work; T012 resolver and T013 verifier can proceed in parallel after dependency setup.
- User Stories 2, 3, and 4 can be assigned to separate implementers after User Story 1 is complete.
- In User Story 3, API type work (T020) and the validation test work (T019) are separate files; storage and evaluator integration follow the type/validation tasks.
- In Polish, T030 and T031 touch separate cache and metrics files; e2e story scenarios T032–T035 also use separate files after their story behavior is available.

---

## Parallel Example: User Story 1

```bash
# After T001–T002, author independent API, admission, resolver, and storage tests:
Task: "API validation tests in pkg/apis/imageverification/validation/validation_test.go"
Task: "Admission scope and enforcement tests in plugin/pkg/admission/imageverification/admission_test.go"
Task: "Resolver and verifier tests in plugin/pkg/admission/imageverification/verifier_test.go"
Task: "Storage and feature-gate integration tests in test/integration/apiserver/imageverification/imageverification_test.go"

# After dependencies are available, scope matching and registry/verifier adapters use separate files:
Task: "Implement selection in plugin/pkg/admission/imageverification/scope.go and patterns.go"
Task: "Implement digest resolution in plugin/pkg/admission/imageverification/registry.go"
Task: "Implement Sigstore verification in plugin/pkg/admission/imageverification/sigstore.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001–T002.
2. Complete User Story 1, including policy/binding storage, digest resolution, signature and attestation verification, enforcing admission, and audit summaries.
3. Validate User Story 1 independently against its passing, failing, out-of-scope, and tag-resolution criteria.
4. Deliver the alpha enforcement path; add preview, namespace trust delegation, and keyless/outage behavior incrementally.

### Incremental Delivery

1. Complete setup and foundational wiring.
2. Deliver User Story 1 as the enforcing MVP.
3. Add User Story 2 preview behavior and verify warnings/audit output independently.
4. Add User Story 3 delegated namespace trust and verify rotation independently.
5. Add User Story 4 keyless verification and outage handling independently.
6. Complete cache, metrics, end-to-end coverage, and quickstart validation.

---

## Notes

- Every new Go source file must include the Kubernetes boilerplate header from `hack/boilerplate/boilerplate.go.txt`.
- Generated files are read-only; run `make update` to create or refresh generated API/client artifacts.
- Keep `k8s.io/*` API source in `staging/src/k8s.io/`; use `hack/pin-dependency.sh` and `hack/update-vendor.sh` for dependencies.
- Do not edit the submitted Pod, expose credentials or trust material in logs/audit/warnings, or add node-side enforcement.
- `[P]` marks independent file work; story labels map to the prioritized scenarios in `spec.md`.
