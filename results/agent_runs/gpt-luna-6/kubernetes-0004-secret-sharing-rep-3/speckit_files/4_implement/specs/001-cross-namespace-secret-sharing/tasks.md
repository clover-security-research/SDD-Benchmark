---
description: "Implementation tasks for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `specs/001-cross-namespace-secret-sharing/data-model.md`, `contracts/api-contract.md`, `quickstart.md`

**Tests**: Include focused unit and API integration test tasks because the plan specifies validation, admission, transport, reconciliation, storage, status, and feature-gate coverage.

**Organization**: Tasks are grouped by prioritized user story to support incremental delivery.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the public API package required by the feature.

- [x] T001 Add the `secretsharing.k8s.io/v1alpha1` public API package, resource types, list types, and scheme registration in `staging/src/k8s.io/api/secretsharing/v1alpha1/types.go` and `staging/src/k8s.io/api/secretsharing/v1alpha1/register.go`; include Kubernetes Go boilerplate and generator markers.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add API machinery, feature-gate, storage, and controller wiring that all stories require.

- [x] T002 Define internal `SecretExport` and `SecretImport` types, conversions, defaulting, and validation in `pkg/apis/secretsharing/types.go`, `pkg/apis/secretsharing/validation/validation.go`, and `pkg/apis/secretsharing/install/install.go`. Validate canonical fields from `specs/001-cross-namespace-secret-sharing/data-model.md`: `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.selector`, `SecretExport.spec.remoteConsumers`, `SecretExport.spec.distribution.mode`, `SecretExport.spec.distribution.targetName`, `SecretExport.spec.distribution.targetKind`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.peerCluster`, `SecretImport.spec.target.name`, `SecretImport.spec.target.kind`, and `SecretImport.spec.keyMappings`, `SecretImport.spec.keyMappings[].source`, and `SecretImport.spec.keyMappings[].target`.
- [x] T003 Add REST storage for `SecretExport` and `SecretImport`, including their `/status` subresources, in `pkg/registry/secretsharing/secretexport/storage/storage.go`, `pkg/registry/secretsharing/secretimport/storage/storage.go`, and `pkg/registry/secretsharing/rest/storage_secretsharing.go`; install the group in `pkg/controlplane/apiserver/apis.go`.
- [x] T004 Generate deepcopy, conversion, OpenAPI, client, informer, and lister artifacts for the new API by running the repository generators through `make update`; verify outputs such as `staging/src/k8s.io/api/secretsharing/v1alpha1/zz_generated.deepcopy.go`, `staging/src/k8s.io/client-go/kubernetes/typed/secretsharing/v1alpha1/secretsharing_client.go`, `staging/src/k8s.io/client-go/informers/secretsharing/v1alpha1/interface.go`, and `staging/src/k8s.io/client-go/listers/secretsharing/v1alpha1/secretexport.go`.
- [x] T005 Register `SecretSharing` as a disabled-by-default alpha feature gate in `pkg/features/kube_features.go` and update versioned feature-gate reference outputs with `hack/update-featuregates.sh`.
- [x] T006 Wire the controller manager descriptor, informer/client dependencies, and feature-gate requirement in `cmd/kube-controller-manager/app/`; create the shared controller package and constructor in `pkg/controller/secretsharing/secretsharing_controller.go`.
- [x] T007 Register the admission plugin and API-server admission initializer in `pkg/kubeapiserver/options/plugins.go` and `pkg/kubeapiserver/admission/`; add shared authorization-policy helpers in `pkg/admission/plugin/secretsharing/policy.go`.

**Checkpoint**: The API can be discovered and stored with feature-gated controller and admission wiring; user-story behavior can now be implemented.

---

## Phase 3: User Story 1 - Owner shares a Secret with approved namespaces (Priority: P1) 🎯 MVP

**Goal**: Allow an owner-authorized local consumer to pull selected source keys into a local Secret or ConfigMap, with owner policy and safe lifecycle behavior enforced.

**Independent Test**: Create an export for an approved namespace, import it with a key rename, and confirm the target has only the selected data. Confirm an unapproved import is rejected and source rotation updates an authorized target.

### Tests for User Story 1

- [x] T008 [P] [US1] Add validation and admission tests for approved, denied, excluded, and bootstrap imports in `pkg/admission/plugin/secretsharing/admission_test.go`; cover the namespace age limit and source-namespace annotation.
- [x] T009 [P] [US1] Add local pull reconciliation tests for selected keys, renames, missing keys, ConfigMap UTF-8 failures, source rotation, and last-known-good retention in `pkg/controller/secretsharing/pull_controller_test.go`.
- [x] T010 [P] [US1] Add API integration coverage for export/import create, status update, and synchronous `Forbidden` admission in `test/integration/apiserver/secretsharing_test.go`.

### Implementation for User Story 1

- [x] T011 [US1] Implement export source-secret authorization and import namespace authorization in `pkg/admission/plugin/secretsharing/admission.go`; enforce the bootstrap annotation and 15-minute namespace-age rule from `specs/001-cross-namespace-secret-sharing/data-model.md` for `SecretImport.spec.exportRef.namespace`.
- [x] T012 [US1] Implement local pull reconciliation in `pkg/controller/secretsharing/pull_controller.go`, rechecking authorization and resolving `SecretExport.spec.keys` before reading source Secret data.
- [x] T013 [US1] Materialize Secret and ConfigMap targets atomically in `pkg/controller/secretsharing/target.go`; implement direct renames and target-kind validation from `specs/001-cross-namespace-secret-sharing/data-model.md` fields `SecretImport.spec.keyMappings` and `SecretImport.spec.target.kind`, preserving target UID and unrelated metadata during adoption.
- [x] T014 [US1] Bind imports to export and source Secret UIDs, update `SecretImport.status` on success or failure, and retain last-known-good targets on source/export loss in `pkg/controller/secretsharing/pull_controller.go` and `pkg/controller/secretsharing/status.go`.
- [x] T015 [US1] Remove a local target on import deletion only when its ownership marker matches that import UID in `pkg/controller/secretsharing/pull_controller.go`.

**Checkpoint**: Local pull sharing, authorization, data filtering, rotation, adoption, and cleanup work independently.

---

## Phase 4: User Story 2 - Platform team distributes standard material automatically (Priority: P2)

**Goal**: Push selected material to eligible, opted-in namespaces and keep owner-visible distribution status current.

**Independent Test**: Publish a push export, verify a matching opted-in namespace receives the configured target, add another eligible namespace after publication, and verify an existing target is updated in place.

### Tests for User Story 2

- [x] T016 [P] [US2] Add push policy and reconciliation tests for selector matches, explicit namespaces, opt-in, excluded namespaces, newly eligible namespaces, target adoption, and 4,100-target batching in `pkg/controller/secretsharing/push_controller_test.go`.
- [x] T017 [P] [US2] Add export status tests for consumer last-sync time and current-policy membership in `pkg/controller/secretsharing/export_status_test.go`.

### Implementation for User Story 2

- [x] T018 [US2] Implement namespace eligibility evaluation and push opt-in/exclusion precedence in `pkg/controller/secretsharing/push_controller.go`; use `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.selector`, and the `secretsharing.k8s.io/accept-push` namespace label.
- [x] T019 [US2] Reconcile push targets on export, source Secret, and namespace changes in `pkg/controller/secretsharing/push_controller.go`; honor `SecretExport.spec.distribution.targetName` and `SecretExport.spec.distribution.targetKind` from `specs/001-cross-namespace-secret-sharing/data-model.md`, reuse the atomic adoption behavior from `pkg/controller/secretsharing/target.go`, and retain existing targets when eligibility is removed.
- [x] T020 [US2] Record bounded, batched per-consumer sync time and current-policy membership in `pkg/controller/secretsharing/export_status.go`; keep status writes bounded for the documented 4,100-namespace target.

**Checkpoint**: Push distribution reaches existing and newly eligible opted-in namespaces without disrupting workload target references.

---

## Phase 5: User Story 3 - Teams share material across connected clusters (Priority: P3)

**Goal**: Allow imports from configured peer clusters using authenticated, bounded content requests while preserving local data through remote failures.

**Independent Test**: Import from an authorized configured peer and confirm filtered data arrives. Verify an unlisted peer/namespace is denied, and an unavailable peer or excessive redirect preserves the last successful target with a useful status reason.

### Tests for User Story 3

- [x] T021 [P] [US3] Add peer configuration validation and conversion tests in `pkg/controller/apis/config/secretsharing_test.go` for peer names, HTTPS endpoint, CA bundle, credential reference, and excluded namespaces.
- [x] T022 [P] [US3] Add content-subresource authorization and response-filtering tests in `pkg/registry/secretsharing/secretexport/content/rest_test.go`; ensure only the configured peer and authorized consumer namespace receive selected data.
- [x] T023 [P] [US3] Add remote transport tests in `pkg/controller/secretsharing/peer_client_test.go` for TLS validation, response bounds, request timeout, three-redirect maximum, destination validation, and no cross-origin credential forwarding.
- [x] T024 [P] [US3] Add remote reconciliation tests for authorized sync, denial, unavailable peer, redirect failures, revision refresh, and last-known-good retention in `pkg/controller/secretsharing/remote_controller_test.go`.

### Implementation for User Story 3

- [x] T025 [US3] Add operator peer and excluded-namespace configuration types, defaults, validation, and conversion in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, `pkg/controller/apis/config/types.go`, and `pkg/controller/apis/config/secretsharing.go`; resolve `SecretExport.spec.remoteConsumers` and `SecretImport.spec.peerCluster` against configured peer names per `specs/001-cross-namespace-secret-sharing/data-model.md`.
- [x] T026 [US3] Implement the policy-filtered `SecretExport` `/content` REST subresource in `pkg/registry/secretsharing/secretexport/content/rest.go`; authorize peer identity and consumer namespace before reading source data and return only the export-selected keys.
- [x] T027 [US3] Implement the bounded HTTPS peer client in `pkg/controller/secretsharing/peer_client.go`, using configured CA and credentials, request/response limits, destination checks on every redirect, a maximum of three redirects, and no credential forwarding across origins.
- [x] T028 [US3] Implement remote import refresh and last-known-good handling in `pkg/controller/secretsharing/remote_controller.go`; refresh at least every 60 seconds when available and map denied, missing, transport, and redirect failures to stable value-free status reasons.

**Checkpoint**: Remote pulls use only operator-configured peers and fail closed without losing last successful local data.

---

## Phase 6: User Story 4 - On-call checks import health without reading values (Priority: P4)

**Goal**: Expose useful, value-free synchronization status through standard Kubernetes inspection.

**Independent Test**: Read import status with an identity that lacks Secret access and inspect healthy, missing-source, unauthorized, and peer-unavailable states; confirm status, events, metrics, and printed columns do not reveal shared values.

### Tests for User Story 4

- [x] T029 [P] [US4] Add printer tests for safe `SecretImport` Ready, source, and last-sync columns in `pkg/printers/internalversion/secretsharing_test.go`.
- [x] T030 [P] [US4] Add status and diagnostic redaction tests covering failure reasons, bounded messages, Events, logs, and metric labels in `pkg/controller/secretsharing/status_test.go`.

### Implementation for User Story 4

- [x] T031 [US4] Add safe `kubectl get` printer columns for SecretImports and SecretExports in `pkg/printers/internalversion/secretsharing.go`; display readiness, source reference, and last-sync time only.
- [x] T032 [US4] Standardize actionable, bounded, value-free condition reasons and messages in `pkg/controller/secretsharing/status.go` and `pkg/registry/secretsharing/secretexport/content/rest.go`; ensure remote response bodies and shared values are excluded from status, Events, logs, and metrics.

**Checkpoint**: Read-only status inspection diagnoses supported failures without requiring Secret read access.

---

## Phase 7: User Story 5 - Operator enables the alpha feature (Priority: P5)

**Goal**: Keep the API unavailable by default and make resource creation and status inspection available when operators enable `SecretSharing`.

**Independent Test**: With the gate disabled, confirm API resources and controller behavior are unavailable. Enable the gate in both API server and controller manager, then create and inspect exports/imports using ordinary `kubectl` operations.

### Tests for User Story 5

- [x] T033 [P] [US5] Add API-server integration coverage for resource discovery and storage with `SecretSharing` disabled and enabled in `test/integration/apiserver/secretsharing_featuregate_test.go`.
- [x] T034 [P] [US5] Add controller-manager registration coverage proving the controller starts only when `SecretSharing` is enabled in `cmd/kube-controller-manager/app/secretsharing_test.go`.

### Implementation for User Story 5

- [x] T035 [US5] Gate SecretSharing API resource and content-subresource registration on `features.SecretSharing` in `pkg/controlplane/apiserver/apis.go` and `pkg/registry/secretsharing/rest/storage_secretsharing.go`.
- [x] T036 [US5] Require `features.SecretSharing` for the controller descriptor and prevent reconciliation while disabled in `cmd/kube-controller-manager/app/` and `pkg/controller/secretsharing/secretsharing_controller.go`.
- [x] T037 [US5] Verify generic `kubectl create`, `apply`, `get`, and `describe` workflows against the registered resources and safe printer columns in `test/integration/apiserver/secretsharing_featuregate_test.go`; do not add a standalone kubectl command.

**Checkpoint**: The alpha sharing API is opt-in, and enabled clusters support ordinary declarative CLI workflows.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify the integrated feature against the documented acceptance flow and repository generation conventions.

- [x] T038 [P] Run generated API and feature-gate reference updates with `make update` and `hack/update-featuregates.sh`; confirm generated API registration in `staging/src/k8s.io/client-go/kubernetes/typed/secretsharing/v1alpha1/secretsharing_client.go` and feature-gate references generated by `hack/update-featuregates.sh`.
- [x] T039 Run the focused API, admission, registry, controller, and API-server integration validation commands documented in `specs/001-cross-namespace-secret-sharing/quickstart.md`; fix failures in the corresponding package files.
- [x] T040 Validate the local pull, push, remote pull, and health-inspection flows in `specs/001-cross-namespace-secret-sharing/quickstart.md` against the implemented API and controller behavior; update that quickstart only if implementation details require a correction.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 creates the public API definitions and blocks internal API work.
- **Foundational (Phase 2)**: T002–T007 depend on T001 and block all user stories.
- **User Stories (Phase 3+)**: All depend on Phase 2. Implement in priority order for MVP delivery; after the shared foundation, US1, US2, US3, US4, and US5 implementation work can be assigned in parallel where task dependencies permit.
- **Polish (Phase 8)**: Depends on all selected story phases; T039 and T040 are final integrated validation tasks.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2. Independently delivers local pull authorization, materialization, and lifecycle behavior.
- **US2 (P2)**: Depends on Phase 2 and reuses US1 target materialization/adoption from T013; its eligibility and push reconciliation are independent after that shared helper exists.
- **US3 (P3)**: Depends on Phase 2. Remote controller materialization reuses T013; peer configuration, content endpoint, and transport are otherwise separable from local pull.
- **US4 (P4)**: Depends on Phase 2 and status producers from US1/US2/US3; printer and redaction work can proceed alongside story controller work.
- **US5 (P5)**: Depends on Phase 2 feature-gate registration; the API/controller gate checks finish the operator enablement behavior.

### Within Each User Story

- Story tests (where listed) are written first and should fail before their implementation tasks.
- API policy and configuration precede reconciliation that relies on them.
- Shared target materialization (T013) precedes US2 push and US3 remote target updates.
- Status producers precede final status inspection validation.

### Parallel Opportunities

- Phase 2: T004 can run alongside T005 after T001/T002; T006 and T007 can proceed independently once their referenced API and feature-gate definitions exist.
- US1: T008, T009, and T010 use separate test files and can be prepared in parallel; T011 and T012 touch distinct admission/controller files.
- US2: T016 and T017 are independent test files; T018 and T020 can proceed in parallel, while T019 depends on T013 and T018.
- US3: T021–T024 use separate test/config/registry/controller files; T026 and T027 can be implemented in parallel, while T028 depends on the peer client and target materialization.
- US4: T029 and T030 are independent; T031 can proceed alongside T032.
- US5: T033 and T034 are independent integration and controller-manager tests.

## Parallel Example: User Story 1

```text
Task: T008 admission tests in pkg/admission/plugin/secretsharing/admission_test.go
Task: T009 pull reconciliation tests in pkg/controller/secretsharing/pull_controller_test.go
Task: T010 API integration tests in test/integration/apiserver/secretsharing_test.go
```

## Parallel Example: User Story 2

```text
Task: T016 push policy and reconciliation tests in pkg/controller/secretsharing/push_controller_test.go
Task: T017 export status tests in pkg/controller/secretsharing/export_status_test.go
```

## Parallel Example: User Story 3

```text
Task: T021 peer configuration tests in pkg/controller/apis/config/secretsharing_test.go
Task: T022 content endpoint tests in pkg/registry/secretsharing/secretexport/content/rest_test.go
Task: T023 peer transport tests in pkg/controller/secretsharing/peer_client_test.go
Task: T024 remote reconciliation tests in pkg/controller/secretsharing/remote_controller_test.go
```

## Parallel Example: User Story 4

```text
Task: T029 safe printer tests in pkg/printers/internalversion/secretsharing_test.go
Task: T030 status and diagnostic redaction tests in pkg/controller/secretsharing/status_test.go
```

## Parallel Example: User Story 5

```text
Task: T033 API-server feature-gate tests in test/integration/apiserver/secretsharing_featuregate_test.go
Task: T034 controller-manager gate tests in cmd/kube-controller-manager/app/secretsharing_test.go
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1): owner authorization, approved local imports, selected-key materialization, rotation, adoption, and safe cleanup.
3. Validate US1 independently using its admission, controller, and API integration coverage.
4. Deliver the alpha's core local-sharing value before adding push distribution or peer-cluster transport.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver US1 local pull as the MVP.
3. Add US2 push distribution for opted-in namespaces.
4. Add US3 remote pull through configured peers.
5. Add US4 safe health inspection and US5 operator enablement checks.
6. Finish integrated generation and quickstart validation.

### Parallel Team Strategy

After Phase 2, separate contributors can work on US1 admission/reconciliation, US2 push policy, US3 peer transport/content, US4 safe inspection, and US5 feature-gate integration. US2 and US3 target writes depend on the shared target helper in T013; coordinate those integrations through that helper.

## Notes

- Every task includes a checkbox, sequential task ID, required story label for story phases, and concrete repository file paths.
- `[P]` marks tasks that touch separate files and have no dependency on unfinished work in the same phase.
- Generated outputs must be produced by repository generators; never hand-edit generated files.
- The current constitution file contains placeholders only; repository `AGENTS.md` and Kubernetes API conventions govern implementation.
