---
description: "Implementation task list for Container Checkpoint and Restore"
---

# Tasks: Container Checkpoint and Restore

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/checkpoint-api.md](contracts/checkpoint-api.md)

**Tests**: No test-writing tasks are included; the feature specification gives independent verification criteria but does not request test-first or test tasks. Use the stated criteria and [quickstart.md](quickstart.md) when validating implementation.

**Organization**: Tasks are grouped by user story. Shared feature-gate, registry, and kubelet transfer prerequisites are in the foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it changes a separate file and has no unfinished dependency.
- **[Story]**: User story from `spec.md`.
- Each task names its implementation file or repository command.

## Phase 1: Setup

**Purpose**: Enable the feature's repository-level prerequisites.

- [x] T001 [P] Add the disabled-by-default `CheckpointRestore` alpha feature gate and its dependency on `ContainerCheckpoint` in `pkg/features/kube_features.go`.
- [x] T002 [P] Pin ORAS Go v3 and update vendored dependencies with `hack/pin-dependency.sh` and `hack/update-vendor.sh`, updating generated `go.mod` and `vendor/` only through those scripts.

---

## Phase 2: Foundational

**Purpose**: Shared registry, node-transfer, controller wiring, and authorization prerequisites for all stories.

- [x] T003 Implement the internal OCI registry push, pull, resolve, and delete adapter with streaming, digest calculation, archive size limits, safe unpacking, and sanitized errors in `pkg/checkpoint/store/oci.go`.
- [x] T004 Add the restricted controller-to-kubelet archive operation for staging and streaming checkpoint payloads, enforcing private temporary storage and cleanup in `pkg/kubelet/server/checkpoint_archive.go`.
- [ ] T005 Wire checkpoint reconciliation controllers and their narrowly scoped node-operation and Secret permissions in `cmd/kube-controller-manager/app/checkpoint.go`.
- [x] T006 Add bootstrap RBAC roles and bindings for checkpoint viewers, editors, namespace administrators, cluster operators, and cross-namespace responders in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.

**Checkpoint**: Shared registry and node-operation boundaries are ready; API and user-story work can begin.

---

## Phase 3: User Story 1 - Capture and store a running container (Priority: P1) 🎯 MVP

**Goal**: Let an authorized namespace user capture an eligible running container, inspect progress and artifact details, and leave diagnostic sources running while delaying migration stops until the archive is committed.

**Independent Test**: Request a diagnostic checkpoint for a running Pod/container, observe a terminal status with archive reference, digest, and workload summary, and verify the source remains running. For migration, verify the source stops only after upload and digest verification. A duplicate request stays queued; missing or non-running sources fail without an archive.

### Implementation for User Story 1

- [x] T007 [P] [US1] Define public `ContainerCheckpoint`, `CheckpointStore`, and `ClusterCheckpointStore` API types and deepcopy markers in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`; use `data-model.md` definitions for `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.retention`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.conditions`, `ContainerCheckpoint.status.archive.manifestDigest`, `ContainerCheckpoint.status.archive.payloadDigest`, `ContainerCheckpoint.status.archive.mediaType`, `ContainerCheckpoint.status.archive.byteSize`, and `ContainerCheckpoint.status.workloadSummary`.
- [x] T008 [US1] Add internal checkpoint API types and version conversion in `pkg/apis/checkpoint/types.go` and `pkg/apis/checkpoint/v1alpha1/conversion.go`.
- [x] T009 [US1] Validate checkpoint source union, source namespace, purpose enum, immutable source/purpose/store selection, and retention update shape in `pkg/apis/checkpoint/validation/validation.go`, citing `data-model.md` `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.pod.podName`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.archive`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.retention.retainUntil`, and `ContainerCheckpoint.spec.retention.ttlAfterCompletion`.
- [x] T010 [US1] Register `checkpoint.k8s.io/v1alpha1` scheme, API installation, REST storage, and API-server group wiring in `pkg/apis/checkpoint/register.go`, `pkg/apis/checkpoint/install/install.go`, and `pkg/controlplane/instance.go`.
- [x] T011 [US1] Implement namespaced checkpoint REST create/get/list/watch/update/delete and status subresource storage in `pkg/registry/checkpoint/registry.go`, enforcing `data-model.md` `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.conditions`, completed `ContainerCheckpoint.status.archive.payloadDigest`, `ContainerCheckpoint.status.archive.byteSize`, and `ContainerCheckpoint.status.workloadSummary` requirements.
- [x] T012 [US1] Implement capture reconciliation for running regular, init, and ephemeral containers, including source resolution, same-container serialization, queued requests, lifecycle status, and actionable missing-source failures in `pkg/controller/checkpoint/capture_controller.go`; populate `ContainerCheckpoint.status.captureNode` and `ContainerCheckpoint.status.capturedAt` as defined in `data-model.md` when available.
- [x] T013 [US1] Stream CRI checkpoint output through the restricted kubelet operation, select the team store or cluster default, commit the OCI artifact, verify its digests, and publish archive summary/status only after commit in `pkg/controller/checkpoint/archive_transfer.go`.
- [x] T014 [US1] Stop or delete a migration source only after archive commit and digest verification, while keeping diagnostic sources running, in `pkg/controller/checkpoint/migration.go`.
- [x] T015 [P] [US1] Implement `kubectl checkpoint create` flags for Pod, container, name, purpose, store, and namespace in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go`.
- [ ] T016 [US1] Add explicit Job-template preemption opt-in, create a migration checkpoint on eligible preemption, and inject the completed checkpoint reference into the replacement Pod before source termination in `pkg/controller/job/checkpoint.go`.
- [x] T017 [US1] Run `make update` to generate checkpoint API deep-copy, conversion, client, informer, lister, schema, and protobuf outputs from their source definitions under `staging/src/k8s.io/api/checkpoint/v1alpha1/` and `staging/src/k8s.io/client-go/`.

**Checkpoint**: A diagnostic checkpoint can complete through the Kubernetes API and CLI; migration preserves the source until the verified archive is stored.

---

## Phase 4: User Story 2 - Restore a checkpoint into a new workload (Priority: P1)

**Goal**: Restore a completed checkpoint into a new Pod using the destination Pod's environment, volumes, and service identity, including cross-namespace references.

**Independent Test**: Create a Pod from a completed checkpoint and verify it becomes ready with the captured process state. Repeat with a checkpoint in another namespace. Confirm incomplete references wait with `CheckpointNotReady`, security mismatches emit `RestoreSettingsDiffer`, and runtime failures report `RestoreFailed` without a cold start.

### Implementation for User Story 2

- [x] T018 [P] [US2] Add optional immutable `checkpointRef` to the public and internal core/v1 Container types, with namespace defaulting to the Pod namespace, in `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`; follow `data-model.md` `Pod.container.checkpointRef.name`, `Pod.container.checkpointRef.namespace`, and the immutable-after-Pod-creation rule.
- [x] T019 [US2] Add Pod admission resolution for same- and cross-namespace checkpoint references, requiring a completed checkpoint while using Pod creation authorization without a separate checkpoint `get` grant in `plugin/pkg/admission/checkpointrestore/admission.go`.
- [ ] T020 [US2] Integrate archive fetch, digest verification, CRI `RestorePod`, returned-container validation, pre-start hooks, and `StartContainer` ordering into `pkg/kubelet/kuberuntime/kuberuntime_container.go`.
- [ ] T021 [US2] Integrate checkpoint wait and restore outcomes into Pod sync, keeping the image entrypoint stopped until restore succeeds and reporting `CheckpointNotReady`, `RestoreFailed`, and `RestoreSettingsDiffer` status/events in `pkg/kubelet/kubelet_pods.go`.
- [x] T022 [US2] Run `make update` to regenerate core/v1 deepcopy, protobuf, OpenAPI, and client artifacts for `Container.checkpointRef` from `staging/src/k8s.io/api/core/v1/types.go`.

**Checkpoint**: A new Pod can restore from a completed checkpoint and never silently falls back to a cold start.

---

## Phase 5: User Story 3 - Protect workloads that opt out (Priority: P1)

**Goal**: Enforce `checkpoint.k8s.io/policy: Never` for all requesters and purposes, including controller-initiated migration and forensic capture.

**Independent Test**: Mark a Pod opted out, request diagnostic, migration, and forensic checkpoints from user and controller paths, and confirm each fails with `PolicyNever` before any archive is written. Confirm an absent annotation follows ordinary capture rules.

### Implementation for User Story 3

- [x] T023 [P] [US3] Implement a shared source-policy evaluator for `checkpoint.k8s.io/policy: Never` and stable `PolicyNever` failure conditions in `pkg/controller/checkpoint/policy.go`.
- [ ] T024 [US3] Apply the policy evaluator at checkpoint request admission and again immediately before node capture, including Job preemption paths, in `plugin/pkg/admission/checkpointrestore/admission.go` and `pkg/controller/checkpoint/capture_controller.go`.

**Checkpoint**: Every capture entry point rejects opted-out Pods before node work or registry writes.

---

## Phase 6: User Story 4 - Use and diagnose a team registry (Priority: P2)

**Goal**: Let teams configure namespace-local registries and credentials, inspect readiness, and correct failures without operator intervention; support the cluster default store.

**Independent Test**: Configure a valid store and an invalid-credential store. Verify the valid store becomes ready, the invalid store reports sanitized URL/status/response details, and a corrected store is reflected within 60 seconds. Omitted store selection resolves to `ClusterCheckpointStore/default`.

### Implementation for User Story 4

- [x] T025 [US4] Validate HTTPS registry endpoints, repository paths, namespace-local credential references, optional trusted CA data, cluster-store singleton name, and `kube-system` Secret scope in `pkg/apis/checkpoint/validation/validation.go`, citing `data-model.md` `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.secretRef`, `CheckpointStore.spec.trustedCA`, `ClusterCheckpointStore.metadata.name`, and `ClusterCheckpointStore.spec.secretRef`.
- [x] T026 [US4] Implement REST storage and status updates for namespaced `CheckpointStore` and singleton `ClusterCheckpointStore/default` in `pkg/registry/checkpoint/store.go`.
- [x] T027 [US4] Implement store creation and recurring readiness probes for connectivity, authentication, and push authorization at intervals no greater than 60 seconds in `pkg/controller/checkpoint/store_controller.go`, updating `data-model.md` `CheckpointStore.status.conditions`, `CheckpointStore.status.lastChecked`, and `CheckpointStore.status.observedGeneration`.
- [x] T028 [US4] Sanitize store-probe failure status to the failed URL without userinfo/query/fragment, HTTP status, and at most 1 KiB of response text in `pkg/controller/checkpoint/store_controller.go`, following `data-model.md` `CheckpointStore.status.failure`.
- [ ] T029 [US4] Resolve team-store and default-store credentials in controller scope, restrict Secret reads to the correct namespace, and make the configured cluster default available to capture, import, and restore reconciliation in `pkg/controller/checkpoint/store_resolver.go`.

**Checkpoint**: Teams can select a ready namespace store or use the cluster default and diagnose registry configuration failures from status.

---

## Phase 7: User Story 5 - Preserve and retrieve forensic evidence (Priority: P2)

**Goal**: Preserve forensic archives through their retention date, permit authorized extensions, provide digest-verified downloads, and remove expired ordinary artifacts with their API records.

**Independent Test**: Create a forensic checkpoint and verify the 90-day default, reject ordinary deletion before retention, extend retention and verify protection, then download and verify its digest. Expire an ordinary checkpoint and confirm both its API record and registry artifact are removed.

### Implementation for User Story 5

- [x] T030 [US5] Apply 90-day forensic retention and seven-day ordinary TTL defaults, validate authorized retention-only updates, and reject deletion before forensic retention expires in `pkg/apis/checkpoint/validation/validation.go`, citing `data-model.md` `ContainerCheckpoint.spec.retention.retainUntil` and `ContainerCheckpoint.spec.retention.ttlAfterCompletion`.
- [x] T031 [US5] Implement expiry scheduling, deletion finalizers, retryable OCI artifact cleanup, and checkpoint record deletion in `pkg/controller/checkpoint/retention_controller.go`.
- [ ] T032 [US5] Implement the streaming `containercheckpoints/archive` REST subresource with recorded digest metadata and no registry credentials in `pkg/registry/checkpoint/archive.go`.
- [x] T033 [P] [US5] Implement `kubectl checkpoint download` with temporary output, SHA-256 verification, and atomic rename in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go`.

**Checkpoint**: Forensic records and bytes remain protected through retention; eligible expiry removes both registry and Kubernetes data; authorized downloads verify the payload digest.

---

## Phase 8: User Story 6 - Import a checkpoint made elsewhere (Priority: P3)

**Goal**: Register a compatible OCI checkpoint archive without capturing a live container and make its verified summary available for restore.

**Independent Test**: Import a compatible archive and verify its digest, summary, and completed state, then restore it into a Pod. Attempt missing, unreadable, or incompatible archives and verify a specific failure with no usable checkpoint.

### Implementation for User Story 6

- [x] T034 [US6] Implement import reconciliation to resolve and pull the selected artifact, validate archive compatibility and payload digest, extract the workload summary, and publish `Importing`/`Completed` or actionable `Failed` status in `pkg/controller/checkpoint/import_controller.go`.
- [x] T035 [P] [US6] Implement `kubectl checkpoint import` with archive reference, store, name, and namespace options in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import.go`.

**Checkpoint**: A compatible stored archive can be registered and restored without a live source capture; invalid archives cannot be restored.

---

## Phase 9: Polish and Cross-Cutting Concerns

**Purpose**: Document the integrated workflow and make the implementation reproducible from the feature guide.

- [x] T036 [P] Update `specs/001-container-checkpoint-restore/quickstart.md` with the final API and CLI field names, expected lifecycle reasons, and implemented validation commands.
- [x] T037 Re-run `make update` after all API additions to refresh generated client, conversion, schema, protobuf, and deepcopy outputs in `staging/src/k8s.io/api/` and `staging/src/k8s.io/client-go/`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Depends on Setup; T003 needs the pinned ORAS dependency from T002. T004-T006 establish shared execution and authorization boundaries before stories.
- **User Stories (Phase 3+)**: Depend on the foundational phase. Complete in the listed priority order for a single implementer.
- **Polish (Phase 9)**: Depends on all stories selected for delivery and their API generation tasks.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. Delivers the MVP capture workflow using a configured default store; team-store diagnostics are completed in US4.
- **US2 (P1)**: Starts after Phase 2 and the checkpoint API types from US1; restore can be exercised with any completed checkpoint, including an imported one.
- **US3 (P1)**: Depends on US1 capture reconciliation because policy must be checked before the existing capture path and immediately before node execution.
- **US4 (P2)**: Depends on foundational registry support and US1 API type registration; completes team-store and cluster-default configuration and readiness behavior.
- **US5 (P2)**: Depends on US1 checkpoint storage and US4 registry support for cleanup and artifact retrieval.
- **US6 (P3)**: Depends on US1 checkpoint storage and US4 registry support; US2 restore can consume its completed imported checkpoints.

### Within Each User Story

- API types and validation precede storage and controller behavior.
- Capture status and artifact commit precede migration source termination.
- Restore admission and kubelet lifecycle handling depend on the public `checkpointRef` API field.
- Store credential resolution precedes successful capture, restore, and import against team stores.
- Retention cleanup depends on registry deletion support; import completion depends on registry pull/resolve support.

### Parallel Opportunities

- **Setup**: T001 and T002 affect independent files/workflows and can run together.
- **US1**: T007 can be done alongside independent foundational or CLI work; T015 can proceed separately from controller implementation after the API contract is stable.
- **US2**: T018 can be developed independently from kubelet changes; T020 and T021 touch separate runtime and Pod-sync files after the API field is available.
- **US3**: T023 can proceed alongside US1 API/storage work, then T024 integrates it after capture exists.
- **US4**: T026 and T027 can proceed in parallel after API types and validation are stable; T028 follows the probe implementation.
- **US5**: T032 and T033 can proceed in parallel after archive contract/storage is available; retention reconciliation is independent of CLI download work.
- **US6**: T034 and T035 can proceed in parallel after checkpoint API and registry support are available.

## Parallel Example: User Story 1

```text
After the checkpoint API contract is stable:
Task: T015 Implement kubectl checkpoint create in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go
Task: T012 Implement capture reconciliation in pkg/controller/checkpoint/capture_controller.go
```

## Parallel Example: User Story 2

```text
After T018 adds the API field:
Task: T020 Integrate CRI restore in pkg/kubelet/kuberuntime/kuberuntime_container.go
Task: T021 Integrate Pod restore status and events in pkg/kubelet/kubelet_pods.go
```

## Parallel Example: User Story 4

```text
After API types and validation are available:
Task: T026 Implement store REST storage in pkg/registry/checkpoint/store.go
Task: T027 Implement readiness probes in pkg/controller/checkpoint/store_controller.go
```

## Parallel Example: User Story 5

```text
After the archive endpoint contract is stable:
Task: T032 Implement archive streaming in pkg/registry/checkpoint/archive.go
Task: T033 Implement digest-verified CLI download in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 API, capture, artifact upload, status, and create command tasks.
3. Validate the US1 independent test criterion using the configured cluster store.
4. Add US2 restore and US3 opt-out enforcement before broader rollout.

### Incremental Delivery

1. Deliver US1 for diagnostic capture and durable migration capture.
2. Add US2 restore and US3 mandatory opt-out protection.
3. Add US4 team registry configuration and readiness diagnostics.
4. Add US5 archive download and retention lifecycle.
5. Add US6 import for external compatible artifacts.

### Parallel Team Strategy

1. Complete Setup and Foundational phases together.
2. After API definitions are stable, split independent CLI, controller, and kubelet tasks marked by separate paths.
3. Integrate each user story at its checkpoint and run its independent verification criterion.

## Notes

- `[P]` marks tasks that can run concurrently without editing the same file or depending on unfinished tasks.
- `data-model.md` field references are included in implementing tasks for constrained API fields.
- Generated files are updated with `make update`; dependency changes use the pin and vendor scripts.
- The task list omits test-writing work because the feature specification does not request test tasks.
