---
description: "Task list for Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`

**Tests**: No separate test tasks are included because the specification does not explicitly request test tasks. Each story has an independent verification criterion.

**Organization**: Tasks are grouped by user story so each increment can be implemented and verified independently after the shared foundation.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the OCI registry client dependency through the repository's required dependency workflow.

- [ ] T001 Review and pin a maintained OCI Distribution client, then update vendored dependencies using `hack/pin-dependency.sh` and `hack/update-vendor.sh` for `go.mod`, `go.sum`, and `vendor/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide the feature gate, shared API types, generated API machinery, and streaming archive path required by all user stories.

- [ ] T002 [P] Add the alpha, default-off `ContainerCheckpointRestore` feature gate and its dependency on `ContainerCheckpoint` in `pkg/features/kube_features.go`
- [ ] T003 [P] Define versioned `ContainerCheckpoint`, `CheckpointStore`, and `ClusterCheckpointStore` API types and registration in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/register.go`
- [ ] T004 [P] Add the optional container-level `restoreFrom` API field and its schema documentation in `staging/src/k8s.io/api/core/v1/types.go`
- [ ] T005 Define internal checkpoint API types, conversions, defaults, and validation in `pkg/apis/checkpoint/types.go`, `pkg/apis/checkpoint/validation/validation.go`, and `pkg/apis/checkpoint/v1alpha1/conversion.go`; enforce and cite `data-model.md` constraints for `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.import`, `ContainerCheckpoint.spec.ttlSecondsAfterFinished`, `ContainerCheckpoint.spec.retentionUntil`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.conditions`, `ContainerCheckpoint.status.archive`, `CheckpointStore.spec.secretRef`, `CheckpointStore.spec.probeIntervalSeconds`, `CheckpointStore.status.conditions`, `ClusterCheckpointStore.spec.default`, `ClusterCheckpointStore.spec.credentialRef`, `ClusterCheckpointStore.status.conditions`, `Pod container restore reference.restoreFrom`, `Checkpoint archive.digest`, and `Checkpoint archive.size`
- [ ] T006 [P] Run `make update` to generate API clients, deepcopy code, OpenAPI definitions, and related outputs under `staging/src/k8s.io/api/`, `staging/src/k8s.io/client-go/`, `pkg/generated/`, and `staging/src/k8s.io/kubectl/`
- [ ] T007 Register checkpoint API group discovery, resource storage, status subresources, and feature-gate installation in `pkg/apis/checkpoint/install/install.go`, `pkg/registry/checkpoint/rest/storage.go`, and `pkg/controlplane/apiserver/config.go`
- [ ] T008 Implement a bounded-memory OCI artifact streaming client with digest and size verification in `pkg/checkpoint/archive/oci.go`
- [ ] T009 Implement the authenticated streaming archive upload, verified download, and deletion subresource without persisting archive bodies in etcd in `pkg/registry/checkpoint/archive/rest.go`
- [ ] T010 Add checkpoint API audit coverage and shared lifecycle Event reasons in `pkg/registry/checkpoint/audit.go` and `pkg/controller/checkpoint/events.go`

**Checkpoint**: API registration and archive transport are available behind the required gates; user story work can proceed.

---

## Phase 3: User Story 1 - Capture and restore a warm workload (Priority: P1) 🎯 MVP

**Goal**: Capture supported live containers to verified archives and restore them into new Pods without cold-start fallback.

**Independent Test**: Capture a supported running container, wait for its checkpoint to become Ready, create a Pod referencing it, and verify the captured process resumes; a pending or incompatible checkpoint must wait or fail explicitly without starting the image entrypoint.

### Implementation for User Story 1

- [ ] T011 [P] [US1] Implement checkpoint request REST strategies, source validation, status writes, and immutable-field enforcement in `pkg/registry/checkpoint/containercheckpoint/strategy.go`
- [ ] T012 [US1] Implement asynchronous capture reconciliation, per-Pod-UID/container serialization, source-state checks, `Never` policy rejection, and visible progress/failure conditions in `pkg/controller/checkpoint/capture_controller.go`
- [ ] T013 [US1] Connect the capture controller to kubelet checkpoint execution and the archive upload subresource, marking Ready only after digest verification in `pkg/controller/checkpoint/capture_executor.go`
- [ ] T014 [US1] Stage checkpoint files in a restricted kubelet directory, recheck `Never` policy, invoke CRI `CheckpointPod` with deadlines, and report runtime outcomes in `pkg/kubelet/checkpoint.go`
- [ ] T015 [US1] Validate restore references at Pod admission and preserve the Pod-create authorization rule in `pkg/registry/core/pod/strategy.go`
- [ ] T016 [US1] Resolve Ready checkpoint references, stage and verify archives, invoke CRI `RestorePod`, and report pending/failure status without cold-start fallback in `pkg/kubelet/kuberuntime/kuberuntime_container.go`
- [ ] T017 [US1] Report captured security-setting differences and enforce CRI process-state compatibility in `pkg/kubelet/checkpoint_restore.go`

**Checkpoint**: A diagnostic capture and a compatible Pod restore work independently of store administration, forensic retention, import, and migration.

---

## Phase 4: User Story 2 - Use and troubleshoot a team registry (Priority: P1)

**Goal**: Let namespace administrators configure registry stores and let users diagnose unusable credentials or destinations from store status.

**Independent Test**: Configure usable and unusable namespace stores and a cluster default, then verify archive operations select the configured store and status reports sanitized destination, response code, and bounded response detail.

### Implementation for User Story 2

- [ ] T018 [P] [US2] Implement namespaced `CheckpointStore` REST storage, namespace-scoped Secret reference validation, and admin-only mutation in `pkg/registry/checkpoint/checkpointstore/storage.go` and `pkg/registry/checkpoint/checkpointstore/strategy.go`
- [ ] T019 [P] [US2] Implement cluster-scoped `ClusterCheckpointStore` REST storage, operator-only mutation, and uniqueness validation for the default store in `pkg/registry/checkpoint/clustercheckpointstore/storage.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`
- [ ] T020 [US2] Resolve namespace and operator-managed credentials inside privileged control-plane code without exposing Secret contents to users or kubelets in `pkg/checkpoint/store/credentials.go`
- [ ] T021 [US2] Reconcile initial and periodic registry probes, default the probe interval, and publish sanitized failures capped at 1 KiB in `pkg/controller/checkpoint/store_controller.go`
- [ ] T022 [US2] Resolve omitted checkpoint store references to the cluster default and persist the selected immutable store reference in `pkg/controller/checkpoint/store_resolver.go`
- [ ] T023 [US2] Add operator configuration for probe interval, default checkpoint lifetime, forensic retention, and maximum archive size with a 64 GiB default in `pkg/controller/checkpoint/config.go`

**Checkpoint**: Namespace teams can configure and troubleshoot stores, while omitted store selections use the operator's default without exposing its credentials.

---

## Phase 5: User Story 3 - Preserve a forensic capture (Priority: P1)

**Goal**: Allow responders to preserve and download forensic captures, enforce retention, and deny all capture purposes for protected workloads.

**Independent Test**: As a responder, create and download a forensic checkpoint, verify deletion is held before its retention deadline and allowed after it, and verify a `Never` workload gets no archive for diagnostic, migration, or forensic requests.

### Implementation for User Story 3

- [ ] T024 [P] [US3] Add checkpoint viewer, editor, namespace store administrator, responder, and cluster store operator bootstrap roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`
- [ ] T025 [US3] Implement responder authorization for cross-namespace forensic capture and retention extension without granting node permissions in `pkg/registry/checkpoint/containercheckpoint/strategy.go`
- [ ] T026 [US3] Implement seven-day ordinary TTL, 90-day forensic retention, retention-aware deletion, and archive cleanup finalization in `pkg/controller/checkpoint/retention_controller.go`
- [ ] T027 [US3] Implement authorized archive downloads that complete digest verification before returning content and emit audit records in `pkg/registry/checkpoint/archive/download.go`
- [ ] T028 [US3] Add `kubectl checkpoint create`, `status`, `download`, and `delete` forensic workflows using the API and archive subresource in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go`, `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/status.go`, `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go`, and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/delete.go`

**Checkpoint**: Responders can preserve evidence without node access; protected workloads remain uncapturable and retained archives follow their hold dates.

---

## Phase 6: User Story 4 - Import a checkpoint produced elsewhere (Priority: P2)

**Goal**: Register an existing compatible archive from a configured store and restore it without capturing a live container.

**Independent Test**: Import a readable compatible archive, verify its metadata and digest are recorded without a CRI capture, then restore it; unreadable or incompatible archives must fail visibly with no cold-start fallback.

### Implementation for User Story 4

- [ ] T029 [US4] Add import request handling for immutable store, archive locator, and digest metadata in `pkg/registry/checkpoint/containercheckpoint/strategy.go`
- [ ] T030 [US4] Reconcile imported archives by reading through the selected store, verifying digest and compatibility metadata, and publishing Ready or a stable failure condition in `pkg/controller/checkpoint/import_controller.go`
- [ ] T031 [US4] Add `kubectl checkpoint import` with wait/status output backed by typed clients and the archive API in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import.go`

**Checkpoint**: A compatible archive produced outside the cluster can be registered and used by the same restore path as a live capture.

---

## Phase 7: User Story 5 - Move a workload during capacity loss (Priority: P2)

**Goal**: Support migration checkpoints for preemption and stop the source only after the archive is durably uploaded and verified.

**Independent Test**: Request migration for an allowed workload, make upload fail and verify the source keeps running, then allow upload and verify the source stops only after Ready and a replacement Pod restores elsewhere.

### Implementation for User Story 5

- [ ] T032 [US5] Add migration-purpose capture requests to the preemption handling integration in `pkg/controller/checkpoint/migration.go`
- [ ] T033 [US5] Stop the source container only after the verified Ready transition and preserve source state on every failed capture or upload in `pkg/controller/checkpoint/migration_executor.go`
- [ ] T034 [US5] Add `kubectl checkpoint create --purpose=migration` behavior and report whether the source was stopped in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go`

**Checkpoint**: An uploaded migration archive can resume on a replacement Pod; policy denial and upload failure leave the source unaffected.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete user-facing documentation and ensure the feature's component wiring and operational limits match the design.

- [ ] T035 [P] Update `specs/001-container-checkpoint-restore/quickstart.md` with implemented command flags, readiness conditions, and verified archive/download behavior
- [ ] T036 Wire checkpoint controllers, workers, and configuration into controller-manager startup in `cmd/kube-controller-manager/app/controllermanager.go`
- [ ] T037 Wire the archive client, restore settings, and feature gate into API server and kubelet component configuration in `cmd/kube-apiserver/app/server.go` and `cmd/kubelet/app/server.go`
- [ ] T038 Document the `ContainerCheckpointRestore` feature gate, runtime compatibility limits, archive-size limit, and credential boundaries in `docs/reference/command-line-tools-reference/feature-gates.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No code dependency; pin and vendor the registry client before archive implementation.
- **Foundational (Phase 2)**: Depends on Setup; blocks all stories because they use the gated API and streaming archive path.
- **User Stories (Phases 3–7)**: Depend on the foundation. The P1 stories can proceed in parallel after Phase 2, subject to shared API files; P2 stories can also proceed after the foundation, with their archive workflows relying on the common capture/restore implementation for end-to-end verification.
- **Polish (Phase 8)**: Depends on integrated story behavior and component wiring.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on other stories. This is the MVP.
- **US2 (P1)**: Starts after Phase 2; can implement independently, using the shared OCI archive client. End-to-end store-backed capture verification composes with US1.
- **US3 (P1)**: Starts after Phase 2; forensic capture uses US1 capture and US2 store/registry interfaces. RBAC and retention work can proceed independently.
- **US4 (P2)**: Starts after Phase 2; import and restore are independently implementable, while end-to-end restore verification uses US1's kubelet restore path and US2's store interface.
- **US5 (P2)**: Starts after Phase 2; migration execution builds on US1 capture completion and US2 archive upload readiness.

### Parallel Opportunities

- T002–T004 and T008 can proceed in parallel after dependency pinning; T005 depends on API shapes from T003–T004.
- T018 and T019 can proceed in parallel; T024 and T028 can proceed in parallel once the shared API/archive contracts exist.
- After Phase 2, US1, US2, and independent portions of US3 can proceed concurrently. US4 and US5 can be developed alongside them, with integration depending on the referenced story interfaces.

## Parallel Example: User Story 1

```text
Task: T011 checkpoint REST strategies in pkg/registry/checkpoint/containercheckpoint/strategy.go
Task: T014 kubelet capture execution in pkg/kubelet/checkpoint.go
```

## Parallel Example: User Story 2

```text
Task: T018 namespaced store storage in pkg/registry/checkpoint/checkpointstore/storage.go
Task: T019 cluster store storage in pkg/registry/checkpoint/clustercheckpointstore/storage.go
```

## Parallel Example: User Story 3

```text
Task: T024 bootstrap RBAC roles in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go
Task: T026 retention and archive cleanup in pkg/controller/checkpoint/retention_controller.go
```

## Parallel Example: User Story 4

```text
Task: T030 import reconciliation in pkg/controller/checkpoint/import_controller.go
Task: T031 kubectl import command in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import.go
```

## Parallel Example: User Story 5

```text
Task: T032 preemption integration in pkg/controller/checkpoint/migration.go
Task: T034 kubectl migration command in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1 capture and restore.
3. Validate the independent US1 scenario with a CRI runtime that supports checkpoint and restore.
4. Deliver the warm capture/restore workflow as the first usable increment.

### Incremental Delivery

1. Add US2 to configure namespace and cluster default registries.
2. Add US3 for responder access, forensic retention, archive download, and policy enforcement.
3. Add US4 for externally produced archives.
4. Add US5 for preemption migration.

