---

description: "Task list for Container Checkpoint API"
---

# Tasks: Container Checkpoint API

**Input**: Design documents from `/specs/001-container-checkpoint-api/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api-contract.md, quickstart.md

**Tests**: Tests are included because the specification requires independently testable user stories and the plan names unit, integration, and node e2e coverage.

**Organization**: Tasks are grouped by user story in priority order so each story can be implemented and verified independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it uses different files and has no dependency on incomplete tasks
- **[Story]**: User story label for traceability
- Include exact file paths in descriptions

## Path Conventions

Kubernetes monorepo paths are relative to repository root. The feature extends staged APIs, apiserver, controller-manager, kubelet, kubectl, and existing integration/e2e test trees.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the new API package and feature-gate entry point.

- [X] T001 [P] Create the `checkpoint.k8s.io/v1alpha1` API package registration and package documentation in `staging/src/k8s.io/api/checkpoint/v1alpha1/register.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go`.
- [ ] T002 [P] Add the alpha `ContainerCheckpoint` feature-gate definition and default-off lifecycle metadata in `pkg/features/kube_features.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define, validate, generate, install, and persist the shared API resources required by all stories.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [X] T003 [P] Define versioned `ContainerCheckpoint`, source, purpose, archive, status, and condition API types in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Apply the canonical fields and constraints from `data-model.md`: `ContainerCheckpoint.metadata.namespace/name`, `ContainerCheckpoint.spec.source.podRef`, `ContainerCheckpoint.spec.source.containerName`, `ContainerCheckpoint.spec.source.archiveRef`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.lifetime`, `ContainerCheckpoint.spec.retentionUntil`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.sourceNode`, `ContainerCheckpoint.status.capturedAt`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.archive.summary`, and `ContainerCheckpoint.status.conditions`.
- [X] T004 Define versioned `CheckpointStore` and `ClusterCheckpointStore` API types in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Apply the canonical fields and constraints from `data-model.md`: `CheckpointStore.metadata.namespace/name`, `CheckpointStore.spec.registry`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialSecretRef.name`, `CheckpointStore.status.conditions[Ready]`, `CheckpointStore.status.observedGeneration`, `CheckpointStore.status.lastProbeTime`, `ClusterCheckpointStore.spec.registry`, `ClusterCheckpointStore.spec.repository`, `ClusterCheckpointStore.spec.credentialSecretRef.name`, `ClusterCheckpointStore.spec.default`, `ClusterCheckpointStore.status.conditions[Ready]`, `ClusterCheckpointStore.status.observedGeneration`, and `ClusterCheckpointStore.status.lastProbeTime`.
- [X] T005 [P] Add `restoreFrom` to the staged core/v1 container type in `staging/src/k8s.io/api/core/v1/types.go`, including canonical `Pod restore reference.name` and `Pod restore reference.namespace` behavior from `data-model.md`.
- [X] T006 Add internal checkpoint API types, scheme registration, and conversion support in `pkg/apis/checkpoint/types.go`, `pkg/apis/checkpoint/register.go`, and `pkg/apis/checkpoint/v1alpha1/conversion.go`, preserving the versioned definitions in `data-model.md`.
- [X] T007 Implement API validation for checkpoint purpose/source/store/lifetime/retention and store credential/default constraints in `pkg/apis/checkpoint/validation/validation.go`, using `data-model.md` as the canonical field-constraint source.
- [X] T008 Install and feature-gate the checkpoint API group in `pkg/apis/checkpoint/install/install.go` and `pkg/kubeapiserver/kubeapiserver.go`.
- [X] T009 Add REST storage for checkpoint and store resources, including status subresources and the archive subresource route, in `pkg/registry/checkpoint/registry.go` and `pkg/registry/checkpoint/rest/storage_checkpoint.go`.
- [X] T010 Run the Kubernetes API generators for the new staged and internal types with `make update`, producing outputs such as `staging/src/k8s.io/api/checkpoint/v1alpha1/zz_generated.deepcopy.go`; generated outputs must not be hand-edited.
- [X] T011 [P] Add API discovery, create/update validation, status-subresource, and feature-gate integration coverage in `test/integration/apiserver/checkpoint/checkpoint_test.go`.

**Checkpoint**: Shared API types, validation, storage, and feature-gate behavior are ready for story work.

---

## Phase 3: User Story 1 - Capture and retrieve a container state (Priority: P1) 🎯 MVP

**Goal**: Capture a running container without stopping it, persist archive metadata, and allow authorized users to download a digest-verified archive.

**Independent Test**: Capture a running container, confirm it remains running and the checkpoint reaches `Completed` with archive details, download it, and verify the SHA-256 digest matches status. Also verify invalid Pod/container references fail without creating an archive.

### Tests for User Story 1

- [ ] T012 [P] [US1] Add controller tests for running-Pod/container resolution, pending duplicate requests, normal-capture source continuity, and capture failure status in `pkg/controller/checkpoint/capture_controller_test.go`.
- [X] T013 [P] [US1] Add registry client tests for streamed upload/download, archive size limits, digest verification, and cleanup after a failed transfer in `pkg/checkpoint/registry/client_test.go`.
- [X] T014 [P] [US1] Add archive-subresource and kubectl download tests for authorization, completed-state checks, digest mismatch, and partial-file removal in `test/integration/apiserver/checkpoint/archive_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go`.

### Implementation for User Story 1

- [X] T015 [US1] Implement the OCI artifact registry client behind the internal registry interface, streaming bytes and enforcing the configured size limit while calculating/verifying SHA-256, in `pkg/checkpoint/registry/client.go`.
- [ ] T016 [US1] Implement kubelet-side checkpoint staging and selected-container CRI handoff, uploading the archive before reporting success and leaving the source running for ordinary capture, in `pkg/kubelet/checkpoint/capture.go`.
- [ ] T017 [US1] Implement controller reconciliation for capture requests, source Pod/container validation, one-active-capture coordination, status transitions, and actionable failures in `pkg/controller/checkpoint/capture_controller.go`.
- [X] T018 [US1] Implement the completed-checkpoint archive REST handler to stream registry content and verify its digest without exposing credentials in `pkg/registry/checkpoint/archive.go`.
- [X] T019 [US1] Implement non-forensic default lifetime, expiry reconciliation, and archive-removal finalizer behavior in `pkg/controller/checkpoint/lifecycle_controller.go`.
- [X] T020 [US1] Add `kubectl checkpoint create`, `get`, and digest-verified `download` commands in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go`, `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/get.go`, and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go`.
- [X] T021 [US1] Add checkpoint viewer and editor bootstrap permissions for listing/inspecting checkpoints, archive download, ordinary capture, lifetime updates, and deletion in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [ ] T022 [US1] Add an apiserver/controller integration scenario that captures a container, checks status and source continuity, downloads the archive, and compares its digest in `test/integration/checkpoint/capture_test.go`.

**Checkpoint**: User Story 1 works through API and kubectl with an independently verified archive.

---

## Phase 4: User Story 2 - Restore a workload from a checkpoint (Priority: P1)

**Goal**: Create a new Pod from a completed checkpoint, including cross-namespace references and controller Pod templates, while preserving destination Pod configuration.

**Independent Test**: Restore a Pod from a completed checkpoint and verify the process resumes with destination environment and volumes; verify pending checkpoints wait with `CheckpointNotReady`, failed restores report `RestoreFailed` without cold start, and cross-namespace/template references work.

### Tests for User Story 2

- [ ] T023 [P] [US2] Add kubelet restore tests for completed, pending, incompatible, and security-setting-difference checkpoints, asserting no cold-start fallback in `pkg/kubelet/checkpoint/restore_test.go`.
- [ ] T024 [P] [US2] Add integration tests for direct Pod restore, cross-namespace restore, and restore references in a workload Pod template in `test/integration/checkpoint/restore_test.go`.
- [ ] T025 [P] [US2] Add Job preemption migration tests that verify source stop occurs only after archive upload and the replacement Pod uses the checkpoint in `pkg/controller/checkpoint/job_migration_controller_test.go`.

### Implementation for User Story 2

- [ ] T026 [US2] Implement kubelet restore resolution and CRI handoff for `restoreFrom`, including `CheckpointNotReady`, `RestoreFailed`, `RestoreSettingsDiffer`, and no cold-start fallback, in `pkg/kubelet/checkpoint/restore.go`.
- [ ] T027 [US2] Wire restore references through Pod admission/defaulting and workload Pod-template paths while preserving destination environment, volumes, and credentials in `pkg/apis/core/validation/validation.go` and `pkg/kubelet/kubelet.go`.
- [ ] T028 [US2] Implement checkpoint lookup and restore result reporting for same- and cross-namespace references without requiring a separate checkpoint read permission from the Pod creator in `pkg/kubelet/checkpoint/restore.go`.
- [ ] T029 [US2] Implement opt-in Job preemption checkpoint orchestration and replacement Pod restore reference propagation in `pkg/controller/checkpoint/job_migration_controller.go`.
- [ ] T030 [US2] Add restore and Job migration integration coverage for supported CRI runtimes in `test/e2e_node/container_checkpoint_test.go`.

**Checkpoint**: Direct Pods and controller-created Pods can independently resume from completed checkpoints; opt-in migration can create a replacement Pod.

---

## Phase 5: User Story 6 - Protect workloads that opt out (Priority: P1)

**Goal**: Reject ordinary, forensic, and migration capture requests for Pods marked `checkpoint.k8s.io/policy: Never`, before any archive is produced.

**Independent Test**: Attempt each capture purpose for an opted-out Pod and verify `PolicyNever`, no archive reference/artifact, and no source stop; confirm an unmarked Pod can complete migration with source stop after upload.

### Tests for User Story 6

- [ ] T031 [P] [US6] Add controller and kubelet tests proving the opt-out guard rejects capture, forensic, and migration requests before registry or CRI work in `pkg/controller/checkpoint/policy_test.go` and `pkg/kubelet/checkpoint/policy_test.go`.
- [ ] T032 [P] [US6] Add integration coverage for `policy: Never` rejection and absence of a registry artifact for all capture purposes in `test/integration/checkpoint/policy_test.go`.

### Implementation for User Story 6

- [ ] T033 [US6] Enforce the opt-out policy before queueing node or registry operations and return the `PolicyNever` condition without archive details in `pkg/controller/checkpoint/capture_controller.go`.
- [ ] T034 [US6] Enforce the opt-out policy at the kubelet operation boundary as defense in depth, including migration requests, in `pkg/kubelet/checkpoint/capture.go`.

**Checkpoint**: Every capture path honors the hard opt-out before producing archive data.

---

## Phase 6: User Story 3 - Use a team registry and diagnose access (Priority: P2)

**Goal**: Let namespace admins configure a team-owned store, inspect actionable readiness diagnostics, and use the cluster default when no store is selected.

**Independent Test**: Configure working and failing stores; verify Ready transitions within 60 seconds and failure conditions identify the failed address, response status, and at most 1 KiB of useful response detail. Capture without a selected namespace store and verify default-store resolution.

### Tests for User Story 3

- [X] T035 [P] [US3] Add store-health tests for successful probes, authentication/connectivity failures, response-detail sanitization and truncation, and the 60-second refresh interval in `pkg/controller/checkpoint/store_controller_test.go`.
- [X] T036 [P] [US3] Add API validation tests for same-namespace Secret references and the single-default-store invariant in `pkg/apis/checkpoint/validation/validation_test.go`.

### Implementation for User Story 3

- [X] T037 [US3] Implement periodic registry probes and bounded, sanitized Ready conditions for namespace and cluster stores in `pkg/controller/checkpoint/store_controller.go`.
- [X] T038 [US3] Implement store selection, same-namespace Secret resolution, operator-managed cluster credentials, and default-store lookup for capture/import operations in `pkg/controller/checkpoint/store.go`.
- [X] T039 [US3] Enforce at most one cluster default store and report an actionable failure when no usable default exists in `pkg/apis/checkpoint/validation/validation.go` and `pkg/controller/checkpoint/store.go`.
- [X] T040 [US3] Add namespace store admin and cluster store operator bootstrap permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [X] T041 [US3] Add store readiness and default-store integration coverage in `test/integration/apiserver/checkpoint/checkpoint_test.go`.

**Checkpoint**: Teams can configure stores and diagnose readiness without operator intervention.

---

## Phase 7: User Story 4 - Preserve a forensic checkpoint (Priority: P2)

**Goal**: Allow authorized responders to create cross-namespace forensic checkpoints, enforce retention holds, and clean up archives after retention expires.

**Independent Test**: Create a forensic checkpoint with the default or requested retention date, confirm deletion is rejected before expiry, update the date as a responder, then delete after expiry and verify archive cleanup.

### Tests for User Story 4

- [X] T042 [P] [US4] Add tests for forensic defaults, cross-namespace creation authorization, retention updates, held deletion rejection, and expired archive cleanup in `pkg/controller/checkpoint/lifecycle_controller_test.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`.
- [X] T043 [P] [US4] Add RBAC tests for responder cross-namespace checkpoint management and source Pod inspection in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`.

### Implementation for User Story 4

- [ ] T044 [US4] Implement forensic checkpoint creation in the source Pod namespace, default 90-day retention, and responder-only retention updates in `pkg/controller/checkpoint/forensic_controller.go`.
- [X] T045 [US4] Enforce deletion holds until `retentionUntil` and reuse archive finalizer cleanup after expiry in `pkg/registry/checkpoint/registry.go` and `pkg/controller/checkpoint/lifecycle_controller.go`.
- [X] T046 [US4] Add the security responder bootstrap role for cross-namespace forensic checkpoint management and source Pod inspection in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [X] T047 [US4] Add forensic retention and deletion integration coverage in `test/integration/apiserver/checkpoint/checkpoint_test.go`.

**Checkpoint**: Responders can preserve evidence and retention rules protect its archive until deletion is allowed.

---

## Phase 8: User Story 5 - Import and reuse an existing checkpoint (Priority: P3)

**Goal**: Register a compatible digest-pinned archive from a configured store and restore workloads from it.

**Independent Test**: Import a supported archive and verify `Completed`, digest, size, and summary, then restore from it. Import invalid or unsupported content and verify a specific failure with no usable restore reference.

### Tests for User Story 5

- [X] T048 [P] [US5] Add import tests for valid metadata, digest/size verification, unsupported formats, unavailable stores, and failed status without archive completion in `pkg/controller/checkpoint/import_controller_test.go`.
- [X] T049 [P] [US5] Add kubectl import command tests for digest-pinned references, namespace handling, and API error reporting in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import_test.go`.

### Implementation for User Story 5

- [X] T050 [US5] Implement archive fetch, format/compatibility validation, digest and size verification, and `Importing` to `Completed`/`Failed` reconciliation in `pkg/controller/checkpoint/import_controller.go`.
- [X] T051 [US5] Add `kubectl checkpoint import` for submitting a checkpoint object that references an existing digest-pinned archive in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import.go`.
- [ ] T052 [US5] Add import integration coverage and verify a successful imported checkpoint is usable by the restore path in `test/integration/checkpoint/import_test.go`.

**Checkpoint**: A supported external archive can be imported and restored; invalid archives fail with actionable status.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete feature wiring, user documentation, and end-to-end validation across stories.

- [ ] T053 [P] Wire checkpoint lifecycle, store health, import, and Job migration controllers into controller-manager startup in `cmd/kube-controller-manager/app/checkpoint.go`.
- [X] T054 [P] Wire `kubectl checkpoint` subcommands into kubectl command discovery in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`.
- [ ] T055 Add feature-gate propagation and startup validation for apiserver, controller-manager, and kubelet in `pkg/kubeapiserver/kubeapiserver.go`, `cmd/kube-controller-manager/app/controllermanager.go`, and `pkg/kubelet/kubelet.go`.
- [X] T056 Update the checkpoint quickstart with the implemented commands, expected conditions, registry setup, restore, retention, and import behavior in `specs/001-container-checkpoint-api/quickstart.md`.
- [ ] T057 Run the full quickstart flow against a Linux cluster with a supported CRI runtime and record any implementation gaps in `specs/001-container-checkpoint-api/quickstart.md`.
- [ ] T058 Add a node e2e performance scenario measuring the warm-start target and checking streaming behavior at the configured archive limit in `test/e2e_node/container_checkpoint_performance_test.go`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Establishes the package and gate entry point; no other phase can begin before it.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories. API types and core Pod field precede validation, generated artifacts, installation, and story handlers.
- **User Stories (Phase 3+)**: Depend on the Foundational phase. Complete each story's tests and implementation before its checkpoint.
- **Polish (Phase 9)**: Depends on the stories selected for release; quickstart and performance checks require their corresponding implementations.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story. This is the MVP.
- **User Story 2 (P1)**: Starts after Phase 2 and depends on the completed capture and registry path from US1.
- **User Story 6 (P1)**: Starts after Phase 2 and depends on the US1 capture path; its migration assertion also uses US2's migration flow.
- **User Story 3 (P2)**: Starts after Phase 2; its configured stores are consumed by US1/US5. It can be developed in parallel after the shared API is ready, but integrated store selection must precede those stories' end-to-end runs.
- **User Story 4 (P2)**: Starts after Phase 2 and reuses US1 archive storage and deletion cleanup.
- **User Story 5 (P3)**: Starts after Phase 2 and depends on US3 store selection and the US2 restore path for its full end-to-end scenario.

### Within Each User Story

- Write the listed tests before implementing the corresponding behavior.
- Implement shared API prerequisites in Phase 2 before story-specific handlers.
- Implement registry transfer before capture and restore callers; complete archive upload before migration stops the source.
- Implement archive cleanup before validating expiry and retention deletion.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- T003 and T004 both edit `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` and should be sequenced; T005 edits the core API file and can proceed alongside either task.
- US1 test tasks T012–T014 can run in parallel; implementation T015 can proceed alongside unrelated test files, while T016–T020 follow their listed dependencies.
- US2 test tasks T023–T025 can run in parallel; restore and Job migration work can proceed in separate files once US1 is available.
- US3 store health, validation, and integration test tasks T035–T036 can run in parallel.
- US4 test tasks T042–T043 can run in parallel; retention controller and RBAC role work touch separate areas.
- US5 test tasks T048–T049 can run in parallel; CLI work and controller work use separate files after the API is ready.
- US3 and US4 can be developed in parallel after Phase 2. US6 can proceed alongside them once US1 is complete.

---

## Parallel Example: User Story 1

```bash
# Create independent test coverage first:
Task: "Add capture controller tests in pkg/controller/checkpoint/capture_controller_test.go"
Task: "Add registry streaming and digest tests in pkg/checkpoint/registry/client_test.go"
Task: "Add archive and kubectl download tests in test/integration/apiserver/checkpoint/archive_test.go"

# Then divide implementation by subsystem after the tests are in place:
Task: "Implement the OCI artifact client in pkg/checkpoint/registry/client.go"
Task: "Implement kubelet capture staging in pkg/kubelet/checkpoint/capture.go"
Task: "Implement capture reconciliation in pkg/controller/checkpoint/capture_controller.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. Validate capture, status, archive retrieval, digest verification, and normal expiry independently.
5. Deliver the capture-and-download MVP before adding restore or store administration workflows.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Add US1 for capture and verified download.
3. Add US2 for restore and opt-in Job migration.
4. Add US6 to enforce the hard workload opt-out across capture purposes.
5. Add US3 and US4 for team stores and forensic retention.
6. Add US5 for external archive import and reuse.
7. Complete cross-cutting quickstart and supported-runtime e2e validation.

### Parallel Team Strategy

After Phase 2, a team can work on US3 and US4 independently while US1 is underway. Once US1 is complete, US2 and US6 can be split across restore and policy boundaries, with migration integration coordinated between them. US5 follows the store and restore paths.

---

## Notes

- `[P]` tasks are limited to work in separate files with no incomplete-task dependency.
- Every story task includes its `[US#]` label and a concrete repository path.
- `data-model.md` is the canonical source for constrained API fields; citations are attached to the foundational type tasks.
- Generated API files must be updated through `make update`; do not edit generated outputs directly.
- Dependency updates, if needed for the ORAS v3 client, must use `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
