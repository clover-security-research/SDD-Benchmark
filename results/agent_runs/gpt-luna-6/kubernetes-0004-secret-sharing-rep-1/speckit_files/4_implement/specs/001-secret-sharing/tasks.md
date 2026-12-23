---

description: "Task list for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-secret-sharing/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/sharing.k8s.io-v1alpha1.yaml`

**Tests**: Included because the specification defines independent test criteria and the plan calls for unit, integration, and end-to-end coverage.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch different files and have no incomplete dependencies.
- **[Story]**: User story represented by the task; setup and foundational tasks have no story label.
- Every task names its implementation or test file path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the built-in API and feature-gate package entry points used by the stories.

- [x] T001 Add the `sharing.k8s.io/v1alpha1` API package marker in `staging/src/k8s.io/api/sharing/v1alpha1/doc.go`.
- [x] T002 [P] Register the `SecretSharing` alpha feature gate with default-off behavior in `pkg/features/kube_features.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide API types, validation, scheme conversion, generated client access, and API-server storage for all stories.

**⚠️ CRITICAL**: Complete this phase before implementing user-story behavior.

- [x] T003 Define `SecretExport` and `SecretImport` external types, list types, and scheme registration in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and `staging/src/k8s.io/api/sharing/v1alpha1/register.go`; implement fields and constraints with canonical references to `data-model.md` `SecretExport.source.secretName`, `SecretExport.source.keys`, `SecretExport.consumers.namespaceNames`, `SecretExport.consumers.namespaceSelector`, `SecretExport.consumers.remoteNamespaces`, `SecretExport.distribution.mode`, `SecretExport.distribution.push.targetName`, `SecretExport.distribution.push.representation`, `SecretImport.source.exportNamespace`, `SecretImport.source.exportName`, `SecretImport.source.peerName`, `SecretImport.source.exportUID`, `SecretImport.target.name`, `SecretImport.target.representation`, and `SecretImport.keyMappings`.
- [x] T004 Define internal sharing API types, scheme installation, defaulting, conversion, and validation for the fields cited in `data-model.md` `SecretExport.source.secretName`, `SecretExport.source.keys`, `SecretExport.consumers.namespaceNames`, `SecretExport.consumers.namespaceSelector`, `SecretExport.consumers.remoteNamespaces`, `SecretExport.distribution.mode`, `SecretExport.distribution.push.targetName`, `SecretExport.distribution.push.representation`, `SecretImport.source.exportNamespace`, `SecretImport.source.exportName`, `SecretImport.source.peerName`, `SecretImport.source.exportUID`, `SecretImport.target.name`, `SecretImport.target.representation`, and `SecretImport.keyMappings` in `pkg/apis/sharing/types.go` and `pkg/apis/sharing/v1alpha1/conversion.go`.
- [x] T005 Generate API, client, informer, lister, deepcopy, and conversion artifacts from the staged API definitions by running `make update`; generated outputs under `staging/src/k8s.io/api/sharing/` and `staging/src/k8s.io/client-go/kubernetes/typed/sharing/` must not be hand-edited.
- [x] T006 [P] Add namespaced REST storage and status strategy for `SecretExport` in `pkg/registry/sharing/secretexport/storage/storage.go`, including canonical `data-model.md` references for `SecretExport.status.observedGeneration`, `SecretExport.status.sourceResourceVersion`, and `SecretExport.status.conditions`.
- [x] T007 [P] Add namespaced REST storage and status strategy for `SecretImport` in `pkg/registry/sharing/secretimport/storage/storage.go`, including canonical `data-model.md` references for `SecretImport.status.conditions`, `SecretImport.status.lastSuccessfulSynchronizationTime`, `SecretImport.status.observedSourceResourceVersion`, and `SecretImport.status.observedExportUID`.
- [x] T008 Install the sharing API group and both REST resources behind `SecretSharing` in `pkg/controlplane/apiserver/apis.go` and `pkg/controlplane/instance.go`.
- [x] T009 [P] Add API validation and defaulting unit tests for names, key selectors, representation defaults, enum values, and immutable fields in `pkg/apis/sharing/validation/validation_test.go`; assert the canonical definitions in `data-model.md` for every cited export and import spec field from T003.

**Checkpoint**: API discovery, storage, defaulting, and generated client access are available only when the feature gate is enabled.

---

## Phase 3: User Story 1 - Share a Secret with approved namespaces (Priority: P1) 🎯 MVP

**Goal**: Let an export owner authorize local pull imports, bind each import to one export identity, and keep selected Secret data synchronized under the consumer's target name.

**Independent Test**: Create an export and an allowed import; verify selected and renamed data appears and follows source updates within 60 seconds. Confirm an unlisted namespace is rejected, bootstrap eligibility expires for new imports after 15 minutes, export deletion preserves the target, and same-name export recreation does not rebind the import.

### Tests for User Story 1

- [x] T010 [P] [US1] Add admission tests for allowed, denied, bootstrap-window, and immutable export-UID binding cases in `pkg/admission/plugin/secretsharing/admission_test.go`; cover `SecretImport.source.exportNamespace`, `SecretImport.source.exportName`, `SecretImport.source.exportUID`, and export consumer rules as defined in `data-model.md`.
- [x] T011 [P] [US1] Add local pull reconciliation integration tests for key filtering/renaming, rotation, same-kind adoption, wrong-kind conflict, import deletion, and export deletion retention in `test/integration/secretsharing/pull_test.go`; verify `SecretExport.source.keys`, `SecretImport.keyMappings`, `SecretImport.target.name`, and `SecretImport.target.representation` against `data-model.md`.

### Implementation for User Story 1

- [x] T012 [US1] Implement create-time local import authorization, 15-minute namespace bootstrap validation, server binding of export UID, and immutable source checks in `pkg/admission/plugin/secretsharing/admission.go`; follow `data-model.md` `SecretExport.consumers.namespaceNames`, `SecretExport.consumers.namespaceSelector`, `SecretImport.source.exportNamespace`, `SecretImport.source.exportName`, `SecretImport.source.exportUID`, and the bootstrap-label rule.
- [x] T013 [US1] Implement local export/import reconciliation using informers and rate-limited workqueues in `pkg/controller/secretsharing/secretsharing_controller.go`; watch exports, imports, source Secrets, and Namespaces.
- [x] T014 [US1] Implement selected-key copying, one-to-one key renaming, Secret type preservation, same-kind in-place target adoption, and conflict handling in `pkg/controller/secretsharing/targets.go`; follow `data-model.md` `SecretExport.source.keys`, `SecretImport.keyMappings`, `SecretImport.target.name`, `SecretImport.target.representation`, `Materialized target.data`, `Materialized target.secretType`, `Materialized target.metadata`, and `Materialized target.ownership`.
- [x] T015 [US1] Implement import target owner references and source UID checks, retaining the last target on export deletion and preventing same-name export rebinding in `pkg/controller/secretsharing/import_lifecycle.go`; follow `data-model.md` `SecretImport.source.exportUID` and the `SecretImport` lifecycle rules.
- [x] T016 [US1] Wire the local controller behind the required `SecretSharing` gate in `cmd/kube-controller-manager/app/secretsharing.go` and register its descriptor in `cmd/kube-controller-manager/app/controller_descriptor.go`.
- [x] T017 [US1] Add local-pull API/admission/controller integration coverage to `test/integration/secretsharing/secretsharing_test.go`, verifying authorized synchronization, value-free failure status, namespace isolation, 60-second convergence behavior, and bootstrap eligibility.

**Checkpoint**: Local pull works independently, with owner-controlled admission and safe target lifecycle.

---

## Phase 4: User Story 2 - Distribute standard credentials and migrate existing copies (Priority: P2)

**Goal**: Automatically distribute exports to opted-in eligible namespaces, adopting existing same-kind targets and honoring operator exclusions.

**Independent Test**: Reconcile a Push export to an opted-in namespace, verify in-place update of a pre-existing target, automatic delivery to newly eligible namespaces, and no delivery to an operator-excluded namespace.

### Tests for User Story 2

- [x] T018 [P] [US2] Add push selection and lifecycle unit tests for explicit names, nil versus empty selectors, accept-push opt-in, exclusions, target ownership, and eligibility removal in `pkg/controller/secretsharing/push_test.go`; cite `data-model.md` `SecretExport.consumers.namespaceNames`, `SecretExport.consumers.namespaceSelector`, `SecretExport.distribution.mode`, `SecretExport.distribution.push.targetName`, and `SecretExport.distribution.push.representation`.
- [x] T019 [P] [US2] Add push API/controller integration tests for in-place adoption, new namespace delivery, and exclusion precedence in `test/integration/secretsharing/push_test.go`.

### Implementation for User Story 2

- [x] T020 [US2] Implement push eligibility evaluation from export rules, the namespace accept-push label, and operator exclusions in `pkg/controller/secretsharing/push_selection.go`; follow `data-model.md` `SecretExport.consumers.namespaceNames`, `SecretExport.consumers.namespaceSelector`, and `SecretExport.distribution.mode`.
- [x] T021 [US2] Implement push target creation and in-place updates for Secret or ConfigMap targets in `pkg/controller/secretsharing/push.go`; use `SecretExport.distribution.push.targetName` and `SecretExport.distribution.push.representation` from `data-model.md`, preserving existing target UIDs during adoption and following `MaterializedTarget.data`, `MaterializedTarget.metadata`, and `MaterializedTarget.ownership`.
- [x] T022 [US2] Add excluded-namespace selector configuration and validation in `staging/src/k8s.io/controller-manager/config/v1alpha1/types.go` and `staging/src/k8s.io/controller-manager/config/v1alpha1/validation/validation.go`; enforce that operator exclusions override `SecretExport.consumers.namespaceNames` and `SecretExport.consumers.namespaceSelector` as specified in `data-model.md`. Generate configuration artifacts with `make update`.
- [x] T023 [US2] Remove only push targets whose export UID marker matches when an export is deleted or a namespace ceases to qualify in `pkg/controller/secretsharing/push_lifecycle.go`.
- [x] T024 [US2] Add controller-manager configuration tests for push exclusion selectors and push target representation in `staging/src/k8s.io/controller-manager/config/v1alpha1/validation/validation_test.go`.

**Checkpoint**: Push delivery is opt-in at the namespace and export level and respects operator exclusions.

---

## Phase 5: User Story 4 - Check health and consume shared data in supported forms (Priority: P2)

**Goal**: Let view-authorized users inspect synchronization health without seeing values, support ConfigMap materialization, and provide value-free operational signals and attributable writes.

**Independent Test**: Inspect healthy and failing imports without Secret/ConfigMap read access, confirm status exposes conditions and timestamps only, import selected keys as ConfigMap data/binaryData, and inspect aggregate metrics and audit identity.

### Tests for User Story 4

- [x] T025 [P] [US4] Add status tests for synchronized, stale, missing-source, target-conflict, and value-free conditions in `pkg/registry/sharing/secretimport/status_test.go` and `pkg/registry/sharing/secretexport/status_test.go`; assert `SecretImport.status.conditions`, `SecretImport.status.lastSuccessfulSynchronizationTime`, `SecretExport.status.conditions`, and `SecretExport.status.perConsumerSummaries` as defined in `data-model.md`.
- [x] T026 [P] [US4] Add ConfigMap target tests for UTF-8 `data`, opaque-byte `binaryData`, key mapping, and conflict handling in `pkg/controller/secretsharing/configmap_test.go`; follow `data-model.md` `SecretImport.target.representation`, `SecretImport.keyMappings`, `Materialized target.data`, and `Materialized target.binaryData`.
- [x] T027 [P] [US4] Add status RBAC, metrics-label, and audit-attribution integration checks in `test/integration/secretsharing/observability_test.go`; ensure no signal includes shared values, namespace names, or object names.

### Implementation for User Story 4

- [x] T028 [US4] Implement SecretImport and SecretExport status conditions, last-sync timestamps, consumer eligibility summaries, and aggregate counts in `pkg/controller/secretsharing/status.go`; follow `data-model.md` `SecretImport.status.conditions`, `SecretImport.status.lastSuccessfulSynchronizationTime`, `SecretImport.status.observedSourceResourceVersion`, `SecretImport.status.observedExportUID`, `SecretExport.status.observedGeneration`, `SecretExport.status.sourceResourceVersion`, `SecretExport.status.conditions`, and `SecretExport.status.perConsumerSummaries.namespace`, `SecretExport.status.perConsumerSummaries.targetName`, `SecretExport.status.perConsumerSummaries.targetKind`, `SecretExport.status.perConsumerSummaries.lastSuccessfulSynchronizationTime`, `SecretExport.status.perConsumerSummaries.currentEligibility`, `SecretExport.status.perConsumerSummaries.synchronizationCondition`, `SecretExport.status.aggregateConsumerCount`, and `SecretExport.status.syncOutcomeSummaries`.
- [x] T029 [US4] Implement ConfigMap target writes with UTF-8 values in `data`, non-UTF-8 bytes in `binaryData`, and safe in-place updates in `pkg/controller/secretsharing/configmap.go`; follow `data-model.md` `SecretImport.target.representation`, `SecretImport.keyMappings`, `Materialized target.data`, and `Materialized target.binaryData`.
- [x] T030 [US4] Add aggregate outcome, latency, remote-fetch, and consumer-count metrics with bounded labels in `pkg/controller/secretsharing/metrics.go`; never label or log shared values or object/namespace names.
- [x] T031 [US4] Configure controller writes to use the stable kube-controller-manager API identity and field manager in `cmd/kube-controller-manager/app/secretsharing.go`, preserving standard API audit attribution.
- [x] T032 [US4] Verify view-only status access and feature-gate disable behavior in `test/integration/secretsharing/status_and_gate_test.go`; disabling reconciliation must preserve materialized targets.

**Checkpoint**: Status and operational signals are useful without exposing shared data; both Secret and ConfigMap targets are supported.

---

## Phase 6: User Story 3 - Import from a connected peer cluster (Priority: P3)

**Goal**: Synchronize imports from named, operator-configured peers through an authenticated filtered content endpoint, with bounded and diagnosable failures.

**Independent Test**: Configure two clusters, authorize a peer namespace, and verify its import synchronizes and follows source changes within two minutes. Confirm unlisted peer namespaces, stale UIDs, unavailable peers, invalid trust, and excessive redirects fail with value-free reasons.

### Tests for User Story 3

- [x] T033 [P] [US3] Add export content endpoint authorization and filtered-response tests for peer identity, remote namespace allowlist, selected keys, stale UID, and response status codes in `pkg/registry/sharing/secretexport/content_test.go`; follow `data-model.md` `SecretExport.consumers.remoteNamespaces` and `SecretExport.source.keys`.
- [x] T034 [P] [US3] Add peer client tests for TLS roots, endpoint policy, timeouts, response-size limits, HTTPS downgrade refusal, and the three-redirect bound in `pkg/controller/secretsharing/peer_client_test.go`.
- [x] T035 [P] [US3] Add cross-cluster import integration tests for authorization, source rotation, and value-free unavailable-peer status in `test/integration/secretsharing/peer_test.go`; follow `data-model.md` `SecretImport.source.peerName`, `SecretImport.source.exportUID`, and `SecretImport.status.conditions`.

### Implementation for User Story 3

- [x] T036 [US3] Implement the read-only `SecretExport/content` REST subresource with peer authentication, remote namespace authorization, export UID validation, and selected-content filtering in `pkg/registry/sharing/secretexport/content/storage.go`; follow `data-model.md` `SecretExport.consumers.remoteNamespaces`, `SecretExport.source.keys`, and `SecretExport.source.secretName`.
- [x] T037 [US3] Implement operator-configured peer clients using HTTPS, configured trust roots and client identity, request timeouts, response bounds, no downgrade, and at most three policy-constrained redirects in `pkg/controller/secretsharing/peer_client.go`.
- [x] T038 [US3] Implement remote import refresh scheduling at least every 60 seconds and validate the returned export UID before writing the target in `pkg/controller/secretsharing/remote.go`; follow `data-model.md` `SecretImport.source.peerName`, `SecretImport.source.exportUID`, and `SecretImport.status.observedSourceResourceVersion`.
- [x] T039 [US3] Add peer name, HTTPS endpoint, optional trust roots, and protected client-identity references to `staging/src/k8s.io/controller-manager/config/v1alpha1/types.go` and validate them in `staging/src/k8s.io/controller-manager/config/v1alpha1/validation/validation.go` per `data-model.md` `Peer cluster configuration.name`, `Peer cluster configuration.HTTPS API endpoint`, `Peer cluster configuration.CA roots`, and `Peer cluster configuration.client authentication material`; wire peer configuration into kube-controller-manager options and controller construction in `cmd/kube-controller-manager/app/options/secretsharing.go` and `cmd/kube-controller-manager/app/secretsharing.go`, generating config artifacts with `make update`.
- [x] T040 [US3] Add peer endpoint and remote content route installation to `pkg/controlplane/apiserver/apis.go`, ensuring the route is unavailable when `SecretSharing` is disabled.
- [x] T041 [US3] Add cross-cluster synchronization and failure-status integration coverage to `test/integration/secretsharing/peer_test.go`, checking the two-minute p99 objective and that no failure status contains shared data.

**Checkpoint**: Remote imports are restricted to configured peers and export-authorized namespaces, with useful value-free status on failures.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validate the integrated API/controller behavior and document operator and user workflows.

- [x] T042 [P] Update the end-to-end and migration workflow in `specs/001-secret-sharing/quickstart.md` to match the implemented API, peer configuration, lifecycle, feature-gate, and status behavior.
- [x] T043 Run the focused unit and integration commands listed in `specs/001-secret-sharing/quickstart.md` and resolve failures in the affected implementation or test files.
- [x] T044 Measure consumer status size, queue throughput, and local/remote convergence against pilot-cluster scale; record findings and any follow-up limits in `specs/001-secret-sharing/research.md`.
- [x] T045 Run `make update` for all generated API/config/client artifacts; verify generated `zz_generated.*` and `generated.pb.go` files were not hand-edited, and every new handwritten Go file has the required header from `hack/boilerplate/boilerplate.go.txt`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; package marker and gate registration can proceed in parallel.
- **Foundational (Phase 2)**: Depends on setup; generated clients depend on the public API types, and storage installation depends on API registration and feature-gate availability. This phase blocks all stories.
- **User Stories (Phases 3–6)**: Depend on the foundation. Story 1 starts first; Stories 2 and 4 can proceed in parallel after T014 provides shared local target-writing behavior. Story 3 uses target-writing behavior from Story 1 and status/ConfigMap support from Story 4.
- **Polish (Phase 7)**: Depends on all selected stories being integrated.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story. This is the MVP.
- **User Story 2 (P2)**: Starts after Phase 2 tests and the shared target-writing task T014; complete T014 before T021.
- **User Story 4 (P2)**: Status and observability tests/implementation can proceed after Phase 2; ConfigMap target support follows T014, and can proceed alongside US2 after T014.
- **User Story 3 (P3)**: Starts after Phase 2; depends on Story 4 status/ConfigMap support for full remote import visibility and representation handling, and reuses Story 1 target-writing behavior.

### Within Each User Story

- Tests are scheduled before implementation and should fail until their behavior is implemented.
- API authorization and identity binding precede local import reconciliation.
- Local selection/copy behavior precedes target lifecycle and API integration validation.
- Push selection precedes push target writing and cleanup.
- Status and target representation implementation precede their integrated access/observability checks.
- Peer content authorization and client behavior precede remote reconciliation and cross-cluster validation.

### Parallel Opportunities

- T001 and T002 can proceed in parallel.
- T006, T007, and T009 can proceed in parallel after API type definitions; independent generated-client work follows T003.
- After Phase 2, US1 admission tests and pull tests (T010–T011), US2 push tests (T018–T019), and US4 status/ConfigMap tests (T025–T027) touch separate files and can be authored in parallel.
- Within US2, push selection/config validation tests can proceed separately from US1 once foundation is complete; target implementation T021 follows T014.
- Within US3, content endpoint tests and peer-client tests (T033–T034) target different packages and can proceed in parallel; remote reconciliation follows the client.
- US1 is the earliest independently deliverable increment; after T014, US2 and US4 can be implemented concurrently, followed by US3.

---

## Parallel Example: User Story 1

```text
Task: T010 admission tests in pkg/admission/plugin/secretsharing/admission_test.go
Task: T011 local pull integration tests in test/integration/secretsharing/pull_test.go

After shared API types and storage are ready:
Task: T013 local reconciler in pkg/controller/secretsharing/secretsharing_controller.go
Task: T012 local authorization in pkg/admission/plugin/secretsharing/admission.go
```

## Parallel Example: User Story 2

```text
Task: T018 push selection/lifecycle tests in pkg/controller/secretsharing/push_test.go
Task: T019 push integration tests in test/integration/secretsharing/push_test.go
Task: T022 controller-manager configuration in staging/src/k8s.io/controller-manager/config/v1alpha1/types.go
```

## Parallel Example: User Story 4

```text
Task: T025 status tests in pkg/registry/sharing/secretimport/status_test.go and pkg/registry/sharing/secretexport/status_test.go
Task: T026 ConfigMap tests in pkg/controller/secretsharing/configmap_test.go
Task: T027 observability integration checks in test/integration/secretsharing/observability_test.go
```

## Parallel Example: User Story 3

```text
Task: T033 content endpoint tests in pkg/registry/sharing/secretexport/content_test.go
Task: T034 peer client tests in pkg/controller/secretsharing/peer_client_test.go
Task: T036 content endpoint implementation in pkg/registry/sharing/secretexport/content/storage.go
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 for local authorized pull imports, identity binding, rotation, and target lifecycle.
3. Run the US1 admission/controller and focused integration checks independently.
4. Deliver the local pull MVP before adding push distribution, expanded observability/representation, or peer transport.

### Incremental Delivery

1. Complete shared API and storage foundation.
2. Add US1 local pull behavior and validate it independently.
3. Add US2 push delivery for opted-in namespaces.
4. Add US4 value-free status, ConfigMap targets, metrics, and audit attribution.
5. Add US3 connected-peer imports and validate remote failures and refresh behavior.
6. Complete the quickstart and pilot-scale validation.

### Parallel Team Strategy

1. Complete setup and shared API/storage foundation together.
2. After Phase 2, assign US1 admission/reconciliation, US2 push/configuration, and US4 status/ConfigMap work to separate contributors.
3. Start US3 endpoint and peer-client work after the shared API foundation; complete remote reconciliation after target/status helpers are ready.

---

## Notes

- `[P]` marks tasks with independent file ownership and no dependency on incomplete work.
- `[US#]` maps each task to the corresponding priority story in `spec.md`.
- Data-model citations in implementing tasks identify the canonical definition for constrained API fields; add constraint prose only when implementation intentionally narrows a canonical rule.
- Generated API and configuration artifacts must be produced through `make update`.
- Keep synchronization status, Events, logs, and metrics free of Secret and ConfigMap values.
