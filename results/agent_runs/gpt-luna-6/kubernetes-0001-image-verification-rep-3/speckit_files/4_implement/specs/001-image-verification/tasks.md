---
description: "Task list for Image Signature and Attestation Verification"
---

# Tasks: Image Signature and Attestation Verification

**Input**: Design documents from `/specs/001-image-verification/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)

**Tests**: Test tasks are included because the specification defines independent acceptance scenarios and `quickstart.md` calls for package and apiserver integration validation. Add tests before implementation within each story.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Phase 1: Setup

**Purpose**: Resolve and pin the registry and signature verification dependencies identified as an implementation-time decision in `research.md`.

- [X] T001 Review maintained OCI retrieval and Sigstore verification libraries, then pin the selected dependencies with `hack/pin-dependency.sh` and update vendored sources with `hack/update-vendor.sh`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the API group, feature-gate boundary, shared decision/verifier contracts, and plugin wiring required by all stories.

- [X] T002 [P] Add the `ImageVerification` Alpha feature gate with default-off release metadata in `pkg/features/kube_features.go`.
- [X] T003 [P] Add the shared verification request, result, and verifier interfaces in `pkg/imageverification/types.go` and `pkg/imageverification/verifier.go`.
- [X] T004 [P] Register the `imageverification.k8s.io` API group and `v1alpha1` scheme in `pkg/apis/imageverification/register.go` and `pkg/apis/imageverification/v1alpha1/register.go`.
- [X] T005 Add API installation and control-plane storage discovery wiring for the new API group in `pkg/apis/imageverification/install/install.go` and `pkg/controlplane/apiserver/storage/storage.go`.
- [X] T006 [P] Register the validating admission plugin and gate its availability on the feature gate and explicit plugin enablement in `pkg/kubeapiserver/options/plugins.go` and `plugin/pkg/admission/imageverification/register.go`.

**Checkpoint**: API and plugin extension points are registered, and the feature remains unavailable by default.

---

## Phase 3: User Story 1 - Enforce trusted images (Priority: P1) 🎯 MVP

**Goal**: Activate a policy for selected workloads and reject any in-scope Pod image that fails signature or required-attestation checks.

**Independent Test**: Activate one enforcing policy, admit a matching signed and attested image, reject matching unsigned or noncompliant images with policy and image details, and admit an out-of-scope image. Cover multiple containers and Pod create/update including ephemeral-container updates.

### Tests for User Story 1

- [X] T007 [P] [US1] Add policy API validation and defaulting tests for selectors, image patterns, signature rules, attestation rules, action, and availability behavior in `pkg/apis/imageverification/validation/validation_test.go`.
- [X] T008 [P] [US1] Add matching, image enumeration, digest resolution, and enforcing admission tests for Pod creates, updates, and ephemeral-container updates in `plugin/pkg/admission/imageverification/admission_test.go`.
- [X] T009 [P] [US1] Add verifier tests for key-based signatures, required verified predicates, noncompliance classification, and successful-result cache identity in `pkg/imageverification/verifier_test.go`.

### Implementation for User Story 1

- [X] T010 [US1] Define external and internal `ImageVerificationPolicy` types and validation/defaulting for selector, image-pattern, signature, attestation, parameter-policy, action, failure-policy, and generation behavior in `staging/src/k8s.io/api/imageverification/v1alpha1/types.go`, `pkg/apis/imageverification/types.go`, and `pkg/apis/imageverification/validation/validation.go`; resolve the canonical constraints in `data-model.md` for `ImageVerificationPolicy.metadata.name`, `ImageVerificationPolicy.spec.workloadSelector`, `ImageVerificationPolicy.spec.imagePatterns`, `ImageVerificationPolicy.spec.validationAction`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.signature`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.parameterPolicy`, and `ImageVerificationPolicy.metadata.generation`.
- [X] T011 [US1] Define `ImageVerificationPolicyBinding` external and internal types and validate its policy reference and narrowing selector in `staging/src/k8s.io/api/imageverification/v1alpha1/types.go`, `pkg/apis/imageverification/types.go`, and `pkg/apis/imageverification/validation/validation.go`; resolve the canonical constraints in `data-model.md` for `ImageVerificationPolicyBinding.metadata.namespace`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.workloadSelector`, and `ImageVerificationPolicyBinding.spec.parameterRef`.
- [X] T012 [US1] Implement policy and binding REST strategies, storage, and API discovery in `pkg/registry/imageverification/policy/strategy.go`, `pkg/registry/imageverification/policy/storage/storage.go`, `pkg/registry/imageverification/binding/strategy.go`, and `pkg/registry/imageverification/binding/storage/storage.go`.
- [X] T013 [US1] Implement scope intersection, image glob matching, and extraction of regular, init, and ephemeral container references in `pkg/imageverification/matching.go`.
- [X] T014 [US1] Implement tag-to-digest resolution, registry credential selection in Pod pull-secret, service-account pull-secret, then instance-credential order, OCI referrer and signature/attestation tag-convention discovery, key-based cryptographic verification, and availability versus noncompliance result classification in `pkg/imageverification/registry.go` and `pkg/imageverification/verifier.go`.
- [X] T015 [US1] Implement verified attestation predicate decoding and bounded CEL rule evaluation in `pkg/imageverification/attestations.go`.
- [X] T016 [US1] Implement successful verification caching by resolved digest, policy revision, and trust-parameter revision with configurable expiry defaulting to five minutes in `pkg/imageverification/cache.go`; resolve the cache identity and revision constraints in `data-model.md` for `ImageVerificationPolicy.metadata.generation` and `Trust parameter ConfigMap.resourceVersion`.
- [X] T017 [US1] Implement Pod admission evaluation for every applicable policy, enforcing rejection with actionable policy/image details, the `image-verification.k8s.io/skip: "true"` namespace exemption, and bounded `image-verification.k8s.io/decision` audit annotations in `plugin/pkg/admission/imageverification/admission.go` and `pkg/imageverification/decision.go`; resolve the decision field constraints in `data-model.md` for `VerificationDecision.policyName`, `VerificationDecision.bindingName`, `VerificationDecision.imageReference`, `VerificationDecision.resolvedDigest`, `VerificationDecision.result`, `VerificationDecision.reason`, `VerificationDecision.attestationPredicates`, and `VerificationDecision.cacheStatus`.

**Checkpoint**: The MVP enforcing path is independently usable with key-based trust, required attestations, and no-op behavior for unmatched workloads and images.

---

## Phase 4: User Story 2 - Adopt policies gradually (Priority: P2)

**Goal**: Let operators observe policy failures in warning or audit mode before enforcing the policy.

**Independent Test**: Under warning mode, a noncompliant matching image is admitted with a client warning and audit decision; under audit mode it is admitted without a warning and still audited; after switching to enforcement it is rejected.

### Tests for User Story 2

- [X] T018 [P] [US2] Add admission tests for warning response details, audit-only admission, and action changes taking effect on subsequent requests in `plugin/pkg/admission/imageverification/admission_test.go`.

### Implementation for User Story 2

- [X] T019 [US2] Apply `Enforce`, `Warn`, and `Audit` consistently to noncompliance decisions, returning warning-mode details through admission warnings while preserving audit records in `plugin/pkg/admission/imageverification/admission.go` and `pkg/imageverification/decision.go`.
- [X] T020 [US2] De-duplicate warning output for controller-created Pods by owning workload without suppressing per-request audit decisions in `plugin/pkg/admission/imageverification/warnings.go`.

**Checkpoint**: Operators can move a policy from observation to enforcement and verify each action's client-visible behavior.

---

## Phase 5: User Story 3 - Let teams supply namespace trust (Priority: P2)

**Goal**: Allow a namespace binding to select policy-authorized trust material from its own namespace while keeping policy actions and failure behavior cluster-controlled.

**Independent Test**: Bind a policy to a namespace trust ConfigMap, admit an image trusted by its current key, rotate the ConfigMap and observe the new trust take effect, and verify cross-namespace references and attempts to weaken policy behavior fail closed.

### Tests for User Story 3

- [X] T021 [P] [US3] Add tests for permitted and forbidden parameter references, trust ConfigMap parsing, key rotation, cache invalidation, and missing-parameter behavior in `pkg/imageverification/parameters_test.go` and `pkg/apis/imageverification/validation/validation_test.go`.

### Implementation for User Story 3

- [X] T022 [US3] Validate namespace-scoped trust ConfigMap keys, public-key material, identity entries, and trust-root data in `pkg/imageverification/parameters.go`; resolve the canonical constraints in `data-model.md` for `Trust parameter ConfigMap.keys`, `Trust parameter ConfigMap.identities`, and `Trust parameter ConfigMap.trust-root`.
- [X] T023 [US3] Resolve only policy-permitted parameters from the binding's namespace, apply the configured missing-parameter behavior, and reject unauthorized or malformed references in `pkg/imageverification/parameters.go` and `pkg/imageverification/matching.go`; resolve the canonical constraints in `data-model.md` for `ImageVerificationPolicyBinding.metadata.namespace` and `ImageVerificationPolicyBinding.spec.parameterRef`.
- [X] T024 [US3] Enforce that namespace bindings can narrow workload selection and supply permitted trust inputs but cannot override policy action or failure behavior in `pkg/apis/imageverification/validation/validation.go` and `pkg/registry/imageverification/binding/strategy.go`; resolve the canonical constraints in `data-model.md` for `ImageVerificationPolicy.spec.validationAction`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicyBinding.spec.policyName`, and `ImageVerificationPolicyBinding.spec.workloadSelector`.
- [X] T025 [US3] Include missing-parameter and fail-open outcomes in decision audit annotations and invalidate cached results when the referenced ConfigMap resource version changes in `pkg/imageverification/decision.go` and `pkg/imageverification/cache.go`; resolve the canonical constraints in `data-model.md` for `Trust parameter ConfigMap.resourceVersion`, `VerificationDecision.result`, and `VerificationDecision.reason`.

**Checkpoint**: Namespace trust can rotate independently while cluster policy authority remains intact.

---

## Phase 6: User Story 4 - Verify keyless identities and private trust (Priority: P3)

**Goal**: Verify keyless signatures against configured issuer, subject, trust root, and public or private trust services.

**Independent Test**: Accept signatures matching both configured issuer and subject and chaining to the selected trust root; reject a mismatch in either identity or chain; repeat with private trust endpoints and confirm unavailable services follow the configured failure behavior.

### Tests for User Story 4

- [X] T026 [P] [US4] Add tests for keyless issuer/subject matching, trust-root selection, transparency proofs, private endpoints, and service-unavailable classification in `pkg/imageverification/keyless_test.go` and `plugin/pkg/admission/imageverification/config_test.go`.

### Implementation for User Story 4

- [X] T027 [US4] Implement keyless certificate-chain, issuer, subject, transparency-log proof, and trust-root verification using the selected Sigstore library in `pkg/imageverification/keyless.go`.
- [X] T028 [US4] Add apiserver plugin configuration for the 10-second default timeout, five-minute default cache lifetime, default `sigstore-public` root, and configurable transparency-log, certificate-authority, and metadata-mirror endpoints in `plugin/pkg/admission/imageverification/config.go`.
- [X] T029 [US4] Route configured public or private trust-service requests through request contexts and the configured timeout, classifying external unavailability separately from invalid signatures in `pkg/imageverification/keyless.go` and `pkg/imageverification/registry.go`.

**Checkpoint**: Keyless trust works with public defaults and operator-supplied private trust services.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete observability, generated API artifacts, and operator-facing validation guidance.

- [X] T030 [P] Add decision, fail-open, cache hit/miss, and duration metrics with bounded labels following the admission contract in `pkg/imageverification/metrics.go` and register them in `plugin/pkg/admission/imageverification/register.go`.
- [X] T031 Generate API deep-copy, conversion, defaulting, validation, OpenAPI, and protobuf outputs with `make update`; review generated outputs under `staging/src/k8s.io/api/imageverification/` and `pkg/apis/imageverification/` without hand-editing generated files.
- [X] T032 Update `specs/001-image-verification/quickstart.md` with the implemented API examples, dependency/configuration requirements, package validation commands, and apiserver integration procedure.
- [X] T033 Validate the enforcing, warning, audit, namespace trust rotation, keyless/private trust, failure, cache, and feature-gate-off scenarios documented in `specs/001-image-verification/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 selects and vendors the OCI/Sigstore libraries needed by the verifier.
- **Foundational (Phase 2)**: T002–T006 depend on T001 where the verifier wiring uses the chosen dependencies; all must finish before story work.
- **User stories (Phases 3–6)**: US1 begins after the foundation. US2, US3, and US4 build on the policy, binding, decision, and verifier contracts delivered by US1, so complete US1 before starting them.
- **Polish (Phase 7)**: T030–T033 follow the stories; generated artifacts are produced after API types and generators are complete.

### User Story Dependencies

- **US1 (P1)**: Depends on the foundational API, feature-gate, and plugin wiring; no other story dependency.
- **US2 (P2)**: Depends on US1's policy and decision path so it can add warning and audit actions.
- **US3 (P2)**: Depends on US1's binding, verifier, cache, and decision contracts.
- **US4 (P3)**: Depends on US1's verifier and availability result contract.

### Parallel Opportunities

- T002 and T003 touch distinct feature-gate and shared-verifier files after T001 and can proceed in parallel. T004 and T006 can proceed in parallel after T002; T005 follows API registration T004.
- US1 tests T007–T009 can be authored in parallel. After the API and verifier contracts land, T013, T014, and T015 can proceed in parallel in separate files; T016 and T017 depend on those implementations.
- US2 test T018 can be authored independently of US3 test T021 and US4 test T026 once US1 is complete. US3 parameter parsing (T022) and its API validation updates (T024) use separate files and can proceed in parallel.
- US4 tests T026, keyless verification T027, and configuration T028 can proceed in parallel after US1; T029 integrates the verifier and configuration.
- T030 and T032 touch separate files and can proceed in parallel after story behavior is stable.

## Parallel Example: User Story 1

```text
Task: T007 policy API validation tests in pkg/apis/imageverification/validation/validation_test.go
Task: T008 admission scope and enforcement tests in plugin/pkg/admission/imageverification/admission_test.go
Task: T009 verifier and cache tests in pkg/imageverification/verifier_test.go
```

## Parallel Example: User Stories 2–4

```text
Task: T018 warning and audit behavior tests in plugin/pkg/admission/imageverification/admission_test.go
Task: T021 namespace parameter tests in pkg/imageverification/parameters_test.go
Task: T026 keyless and private trust tests in pkg/imageverification/keyless_test.go
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete dependency setup and foundational registration (T001–T006).
2. Complete US1 tests and enforcement implementation (T007–T017).
3. Validate US1 independently using its acceptance criteria and the enforcing scenario in `quickstart.md`.
4. Deliver the opt-in enforcing path as the MVP; default-off behavior remains a prerequisite.

### Incremental Delivery

1. Add US2 warning and audit behavior after the enforcing path.
2. Add US3 namespace trust resolution and rotation.
3. Add US4 keyless and private trust support.
4. Complete metrics, generated outputs, and full quickstart validation.

## Notes

- `[P]` marks tasks that can proceed in parallel without editing the same files or depending on unfinished tasks.
- Every story has an independent test criterion above; test tasks precede their corresponding implementation tasks.
- `data-model.md` is canonical for field constraints; implementing tasks cite each constrained field they resolve.
- Use `hack/pin-dependency.sh` and `hack/update-vendor.sh` for dependency changes, and `make update` for generated artifacts.
