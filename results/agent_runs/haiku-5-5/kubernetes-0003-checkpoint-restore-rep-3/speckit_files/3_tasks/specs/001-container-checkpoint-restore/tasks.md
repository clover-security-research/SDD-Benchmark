# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section requires unit, integration and e2e-node tests, and research R2 and R5 require contract tests and a fake OCI registry. Each test task asserts behavior from the spec, not coverage.

**Organization**: Tasks are grouped by user story (spec.md priorities: P1 = US1, US2, US3; P2 = US4, US5, US6; P3 = US7, US8) to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every task names its file path(s). Paths follow plan.md "Source Code"; deviations are listed under Decisions.
- Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, clients) are produced by `make update` only (AGENTS.md).

## Decisions

Recorded here because no one was available to answer during task generation. Each decision is a default that a reviewer can overturn.

- **D1 (tests)**: Test tasks are included because plan.md Testing and research R2/R5 require them.
- **D2 (shared registry client)**: plan.md places the in-tree OCI client under `pkg/controller/checkpoint/registry/`, but research R5 says it moves once a second consumer appears. The kubelet uploads and downloads archives, so it is a second consumer from the start. The client therefore lives in `pkg/checkpoint/registry/`, imported by both the controller and the kubelet.
- **D3 (job opt-in)**: "Opted in" means the Job has annotation `checkpoint.k8s.io/migration: Enabled` in its metadata (spec Assumptions, PRD Q2: Job-level setting).
- **D4 (retention default)**: `ContainerCheckpoint.spec.retainUntil` for `Forensic` defaults to `status.captureTime` + 90 days, set by the controller when capture starts. An explicit `spec.retainUntil` at create overrides it. This follows FR-033 ("90 days after capture time") and resolves the data-model's "defaults on create" wording.
- **D5 (restore rule)**: The pod-scoped restore rule from research R2 (**Confirm**, sig-node) is implemented as written. Sign-off is tracked in the Polish phase.
- **D6 (store probe reasons)**: Ready reasons are `AuthFailed`, `Unreachable`, `TLSFailure`, `NotWritable`, as in data-model.md.
- **D7 (spikes)**: The research R8 items are run as Phase 2 spikes. Where no runtime is available in this environment, the spike records the result as unverified in research.md and the matching e2e-node test stays in place.
- **D8 (e2e multi-node)**: The replacement-Pod-on-another-node check (US8) needs a multi-node cluster, so it goes in `test/e2e/checkpoint/`. The plan does not list that path.
- **D9 (generator and install lists)**: Every place that lists `lifecycle/v1alpha1` also gets a `checkpoint/v1alpha1` entry. T003 finds those places and T015 adds the entries.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish a baseline and the package layout before any feature code.

- [ ] T001 Record a baseline by running `make test WHAT=./pkg/features/...` and `make verify` on the current HEAD (`Makefile`), and note any pre-existing failures so they are not attributed to this feature
- [ ] T002 [P] Create license-headed `doc.go` package files for the new packages: `staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go`, `pkg/apis/checkpoint/doc.go`, `pkg/registry/checkpoint/doc.go`, `pkg/controller/checkpoint/doc.go`, `pkg/kubelet/checkpoint/doc.go`, `pkg/checkpoint/registry/doc.go`, `test/integration/checkpoint/doc.go`. Header comes from `hack/boilerplate/boilerplate.go.txt`
- [ ] T003 [P] Find every place the `lifecycle/v1alpha1` group is listed, so the new `checkpoint/v1alpha1` group is added to the same generator and install lists: `grep -rn "lifecycle/v1alpha1\|lifecycle.k8s.io" hack/ staging/src/k8s.io/api/ pkg/kubeapiserver/ pkg/apis/ cmd/ plugin/ | head -100`. Record the list in the PR notes, then use it in T015 (see D9)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Gate, API types, registry client and RBAC that every story needs. No user story work starts until this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Verification spikes (research R8)

- [ ] T004 Spike S1: confirm whether containerd 2.0 or CRI-O 1.25 `RestorePod` restores one container of a multi-container checkpoint, and whether the checkpoint/restore plugin is required. Record the result in `specs/001-container-checkpoint-restore/research.md` under R8. If no runtime is available here, mark it unverified there
- [ ] T005 [P] Spike S2: confirm whether a runtime accepts `CheckpointPod` for a subset of a Pod's containers (`staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`, lines 166-183). Record the result in `specs/001-container-checkpoint-restore/research.md` under R8
- [ ] T006 [P] Spike S3: confirm the registry behavior for `/v2/` redirects to a regional host and the 401 (registry) and 403 (token endpoint) split. Write the findings as a fake-registry fixture description in `pkg/checkpoint/registry/testdata/README.md` and record the result in `specs/001-container-checkpoint-restore/research.md` under R8

### Gate, API types and generated code

- [ ] T007 Add the `ContainerCheckpointAPI` feature gate as Alpha, default false, version 1.39, with a dependency on `ContainerCheckpoint`, in `pkg/features/kube_features.go` (research R3, FR-044). Update any gate-enumeration test in `pkg/features/` that needs the new entry
- [ ] T008 Hand-write the `ContainerCheckpoint` external types in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`: `spec.source` (`pod` or `archive`), `spec.purpose`, `spec.storeRef`, `spec.timeToLiveSeconds`, `spec.retainUntil`, and the status fields `phase`, `reason`, `message`, `nodeName`, `captureTime`, `archive`, `runtimeSummary`, `conditions`. Shape follows data-model.md `ContainerCheckpoint`. Constraints are enforced in validation tasks, not in comments
- [ ] T009 [P] Hand-write the `CheckpointStore` and `ClusterCheckpointStore` external types in `staging/src/k8s.io/api/checkpoint/v1alpha1/types_store.go`, following data-model.md `CheckpointStore` (`spec.registry`, `spec.repository`, `spec.credentialsSecretRef`, `spec.caBundleSecretRef`, `status.conditions`, `status.lastProbeTime`, `status.message`) and `ClusterCheckpointStore` (`spec.default`, `spec.nodeCredentialProvider`)
- [ ] T010 [P] Add `register.go` and the policy annotation constant `checkpoint.k8s.io/policy` in `staging/src/k8s.io/api/checkpoint/v1alpha1/register.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/annotations.go`. The constant is used by admission, kubelet and the Job hook
- [ ] T011 Add the `restoreFrom` field (`checkpointName`, `namespace`) to `Container` in `staging/src/k8s.io/api/core/v1/types.go`, following data-model.md `Pod restore reference.restoreFrom.checkpointName` and `Pod restore reference.restoreFrom.namespace`. It is valid in Pod templates (FR-022)
- [ ] T012 Run `make update` to regenerate deepcopy, openapi, protobuf and clients for the new group and the `restoreFrom` field. Do not hand-edit `zz_generated.*`, `generated.pb.go` or `generated.proto` (`Makefile`)
- [ ] T013 Write the internal types in `pkg/apis/checkpoint/types.go` and `pkg/apis/checkpoint/register.go`, and add the internal `restoreFrom` field to `Container` in `pkg/apis/core/types.go`
- [ ] T014 [P] Write `pkg/apis/checkpoint/install/install.go` and the version defaults file `pkg/apis/checkpoint/v1alpha1/defaults.go` (empty defaulting functions are fine until US1 and US5 add rules)
- [ ] T015 Register the `checkpoint.k8s.io/v1alpha1` group in every list found by T003, and in `pkg/kubeapiserver/default_storage_factory_builder.go`. Serve the group only when `ContainerCheckpointAPI` is on (FR-044)
- [ ] T016 [P] Create REST storage skeletons with no business rules yet: `pkg/registry/checkpoint/containercheckpoint/storage.go` and `pkg/registry/checkpoint/containercheckpoint/strategy.go`
- [ ] T017 [P] Create `pkg/registry/checkpoint/checkpointstore/storage.go` and `pkg/registry/checkpoint/clustercheckpointstore/storage.go` as REST storage skeletons
- [ ] T018 Add `restoreFrom` rejection while the gate is off in `pkg/apis/core/validation/validation.go` (Edge Cases: "`restoreFrom` is rejected at validation" when the gate is off)
- [ ] T019 Add aggregated RBAC rules to the existing bootstrap roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (FR-042). `view` reads checkpoints and stores and downloads archives. `edit` creates, updates and deletes checkpoints and reads stores. `admin` manages namespaced stores. No role gets update or delete on archives

### In-tree OCI registry client (shared by kubelet and controller, D2)

- [ ] T020 [P] Implement the in-tree OCI Distribution client in `pkg/checkpoint/registry/client.go`. It covers the `/v2/` ping with the bearer-token challenge flow, redirect following, a custom CA bundle or system roots, a 10-second timeout, and an error type that carries URL, HTTP status and the first 1 KiB of the response body (research R5, FR-018 to FR-021). Use `github.com/opencontainers/go-digest`, already vendored, for digests. Add no new `go.mod` entries
- [ ] T021 Write behavior tests for the client in `pkg/checkpoint/registry/client_test.go` against an `httptest` fake registry: 401 from registry plus 403 from token endpoint, redirect to a regional host, untrusted TLS, and timeout (depends on T020, spike T006 fixture)

### Gate-on and gate-off integration baseline

- [ ] T022 Write `test/integration/checkpoint/gate_test.go`: with the gate off, `checkpoint.k8s.io` is not served and a Pod with `restoreFrom` is rejected; with the gate on, both are served (FR-044, quickstart Scenario 9)

**Checkpoint**: Foundation ready. Gate, types, generated code, RBAC bootstrap and registry client exist. User story work can start.

---

## Phase 3: User Story 1 - Capture a running container and restore it into a new Pod (Priority: P1) 🎯 MVP

**Goal**: A namespace developer with `edit` captures a container without node access, and a new Pod restores from that checkpoint.

**Independent Test**: In one namespace, with only `edit` rights, create a `ContainerCheckpoint` of a running container. Wait for `Completed`. Create a Pod that references it. The new container reaches Ready without running its normal startup work, and its process state matches the captured one (spec US1 Independent Test).

### Tests for User Story 1 ⚠️ write first; they must fail before implementation

- [ ] T023 [P] [US1] Write the API-level flow test in `test/integration/checkpoint/capture_restore_test.go`: an `edit`-only user creates a `ContainerCheckpoint` with `source.pod`, observes the phase path `Pending` to `Capturing` to `Uploading` to `Completed`, and then a Pod with `restoreFrom` is admitted (FR-001, FR-008, SC-002)
- [ ] T024 [P] [US1] Write the e2e-node test `test/e2e_node/checkpoint_test.go`: a `Diagnostic` capture leaves the source container running (FR-003), and the restored container starts from the checkpoint, not the image entrypoint (FR-023)
- [ ] T025 [P] [US1] Write the source-validation unit tests in `pkg/apis/checkpoint/validation/validation_test.go`: a non-Running Pod and a missing container each fail, and the message names the Pod, the container and either the phase or the valid container names (FR-002)

### Implementation for User Story 1

- [ ] T026 [US1] Implement admission rules for `spec.source` in `pkg/apis/checkpoint/validation/validation.go`: the Pod must be in the same namespace, be Running, and contain the named container in regular, init or ephemeral containers. Exactly one of `pod` or `archive` is set (data-model.md `ContainerCheckpoint.spec.source`, FR-001, FR-002)
- [ ] T027 [US1] Set defaults in `pkg/apis/checkpoint/v1alpha1/defaults.go`: `spec.purpose` defaults to `Diagnostic` (data-model.md `ContainerCheckpoint.spec.purpose`), and `spec.timeToLiveSeconds` defaults to 7 days for non-`Forensic` checkpoints (data-model.md `ContainerCheckpoint.spec.timeToLiveSeconds`, FR-036)
- [ ] T028 [US1] Enforce update immutability in `pkg/apis/checkpoint/validation/validation.go`: `spec.source`, `spec.purpose` and `spec.storeRef` are immutable after create. `spec.timeToLiveSeconds` stays mutable (data-model.md `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.storeRef`, FR-038)
- [ ] T029 [US1] Implement the status strategy in `pkg/registry/checkpoint/containercheckpoint/status.go`: only controller-written status fields change, and phase moves only along the transitions in data-model.md `ContainerCheckpoint.status.phase` (FR-008)
- [ ] T030 [US1] Implement the capture start in `pkg/controller/checkpoint/controller.go`: on `Pending`, set `status.nodeName` and `status.captureTime` and move to `Capturing`. Allow only one `Capturing` checkpoint per container; the rest stay `Pending` (data-model.md `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.captureTime`, FR-006)
- [ ] T031 [US1] In `pkg/controller/checkpoint/controller.go`, resolve the store. Use `spec.storeRef`, or the default `ClusterCheckpointStore` when it is omitted. If the store is not `Ready`, fail with `StoreNotReady` and the store's `status.message`, with no fallback to another store (FR-007; data-model.md `ContainerCheckpoint.status.reason`, `ClusterCheckpointStore.spec.default`)
- [ ] T032 [US1] Implement the kubelet capture in `pkg/kubelet/checkpoint/capture.go`: for each checkpoint assigned to this node in `Capturing`, call the existing `Kubelet.CheckpointContainer` (`pkg/kubelet/kubelet.go`, around line 3797) into a per-checkpoint directory under the kubelet checkpoints directory (research R1, contracts/kubelet-cri.md Capture 2)
- [ ] T033 [US1] Enforce the archive size limit in `pkg/kubelet/checkpoint/capture.go`: default 64 GiB, configurable by a component flag. Over the limit, stop and fail with `ArchiveTooLarge`, and the message states the size and the limit (FR-010; data-model.md `Archive.sizeBytes`)
- [ ] T034 [US1] Add blob upload by digest to `pkg/checkpoint/registry/upload.go`: OCI upload to the store's repository, with the digest computed as sha256 (research R5; data-model.md `Archive.digest`)
- [ ] T035 [US1] Upload from `pkg/kubelet/checkpoint/capture.go` to the chosen store. Record `status.archive` with `reference`, `digest` and `sizeBytes`, and move to `Completed` only after the digest is recorded (FR-008; data-model.md `ContainerCheckpoint.status.archive`, `Archive.digest`, `Archive.sizeBytes`)
- [ ] T036 [US1] In `pkg/kubelet/checkpoint/capture.go`, delete the node-local copy when the upload attempt ends, whether it succeeded or failed. A failed capture records no archive and sets `status.reason` and `status.message` (FR-009; data-model.md `Node-local cache`, `ContainerCheckpoint.status.reason`)
- [ ] T037 [US1] Map capture failures to reasons `PodGone` and `ContainerExited` in `pkg/kubelet/checkpoint/capture.go` and `pkg/controller/checkpoint/controller.go`. The message names the Pod, the container and the phase, and never carries credential values (Edge Cases; data-model.md `ContainerCheckpoint.status.reason`, `ContainerCheckpoint.status.message`, FR-017)
- [ ] T038 [US1] In `pkg/controller/checkpoint/controller.go`, move a `Pending` or `Capturing` checkpoint to `Failed` with `NodeUnavailable` after 10 minutes without progress. A later retry creates a new object (Edge Cases; data-model.md `ContainerCheckpoint.status.reason`)
- [ ] T039 [US1] Implement the node-local archive cache in `pkg/kubelet/checkpoint/archivecache.go`. Key is the archive digest. Fetch once per node per digest and reuse it. Remove an entry when no restoring container on the node references it (FR-030; data-model.md `Node-local cache`)
- [ ] T040 [US1] Implement restore resolution in `pkg/kubelet/checkpoint/restore.go`. `restoreFrom.namespace` defaults to the Pod's namespace; cross-namespace is allowed with no extra authorization (FR-025). Wait with `CheckpointNotReady` or `CheckpointNotFound` as appropriate (FR-024; data-model.md `Pod restore reference.restoreFrom.checkpointName`, `Pod restore reference.restoreFrom.namespace`)
- [ ] T041 [US1] In `pkg/kubelet/checkpoint/restore.go`, build a pod-scoped `RestorePod` request: `checkpoint_path` is the cached archive, `container_configs` names match the checkpoint's containers exactly, and the sandbox config changes only node-local fields. Call `StartContainer` for returned IDs after pre-start hooks (research R2, contracts/kubelet-cri.md Restore 3 and 4)
- [ ] T042 [US1] Enforce the pod-scoped restore rule in `pkg/apis/core/validation/validation.go` (D5): every regular container has a `restoreFrom` referring to one matching checkpoint set, and a mismatch fails Pod validation. The image stays required (FR-023; data-model.md `Pod restore reference`)
- [ ] T043 [US1] Wire restore into `pkg/kubelet/kuberuntime/` so a restoring container is created from the restore path instead of the image entrypoint. This is wiring only (FR-023; plan.md Source Code)
- [ ] T044 [US1] Add the `create` subcommand for capture in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go` (FR-041). Errors name the Pod, the container and the store
- [ ] T045 [US1] Implement TTL deletion of non-`Forensic` checkpoints in `pkg/controller/checkpoint/ttl.go`: delete after `spec.timeToLiveSeconds` from completion (FR-036; data-model.md `ContainerCheckpoint.spec.timeToLiveSeconds`)
- [ ] T046 [US1] Implement archive deletion with a finalizer in `pkg/controller/checkpoint/archive_delete.go`. Deleting a checkpoint deletes its archive from the store. If the archive delete fails, the checkpoint stays with a `status.reason` and message (FR-037, SC-009; data-model.md `ContainerCheckpoint.status.reason`)
- [ ] T047 [US1] Register the checkpoint controller behind `ContainerCheckpointAPI` in `cmd/kube-controller-manager/app/controllermanager.go` and the controller list alongside it

**Checkpoint**: User Story 1 works on its own. An `edit`-only user can capture and restore in one namespace.

---

## Phase 4: User Story 2 - Faithful restore of runtime identity and settings (Priority: P1)

**Goal**: A restored container keeps the user, groups, capabilities, security profiles and mounts from capture. Restore failures never start a cold container.

**Independent Test**: Capture a container running as UID 1000 with dropped capabilities and a seccomp profile. Restore it into a Pod with a different `securityContext`. The restored process reports the captured identity and settings, and a `RestoreSettingsDiffer` event appears on the Pod (spec US2 Independent Test).

### Tests for User Story 2 ⚠️

- [ ] T048 [P] [US2] Write the e2e-node test `test/e2e_node/checkpoint_settings_test.go`: the restored process reports the captured UID, groups, capabilities, seccomp, AppArmor and mounts (FR-026, SC-007). A differing `securityContext` yields a `RestoreSettingsDiffer` event and the Pod keeps starting (FR-027)
- [ ] T049 [P] [US2] Write the unit tests in `pkg/kubelet/checkpoint/restore_test.go`: env, volumes and ServiceAccount token come from the restoring Pod (FR-028), and a sandbox config mismatch against `status.checkpointedPodTemplate` is refused before the runtime call (contracts/kubelet-cri.md failure table)

### Implementation for User Story 2

- [ ] T050 [US2] In `pkg/kubelet/checkpoint/restore.go`, take user, groups, capabilities, seccomp, AppArmor and mounts from the archive's runtime configuration, and apply them over the restoring container's `securityContext` (FR-026, FR-027)
- [ ] T051 [US2] In `pkg/kubelet/checkpoint/restore.go`, emit a `RestoreSettingsDiffer` event on the Pod when the restoring container's security settings differ from the archive, and continue starting the Pod (FR-027; contracts/api.md Events)
- [ ] T052 [US2] In `pkg/kubelet/checkpoint/restore.go`, take env, volumes and the ServiceAccount token from the restoring Pod's spec only (FR-028)
- [ ] T053 [US2] In `pkg/kubelet/checkpoint/restore.go`, on any restore failure or a missing checkpoint or restore plugin, set the container's terminated reason to `RestoreFailed`. Never start a cold container from the image in its place (FR-029; contracts/kubelet-cri.md Restore 6)
- [ ] T054 [US2] In `pkg/kubelet/checkpoint/restore.go`, before calling `RestorePod`, verify the live Pod sandbox config matches `status.checkpointedPodTemplate` and refuse with `RestoreFailed` if it does not (contracts/kubelet-cri.md Restore 3 and failure table)

**Checkpoint**: Restores keep identity and settings, and a failed restore never falls back to a cold start.

---

## Phase 5: User Story 3 - Opt-out workloads are never captured (Priority: P1)

**Goal**: A Pod annotated `checkpoint.k8s.io/policy: Never` is never captured, for any purpose or requester.

**Independent Test**: Annotate a Pod with `checkpoint.k8s.io/policy: Never`. Request checkpoints for each purpose (`Diagnostic`, `Forensic`, `Migration`) as a developer, a responder and a controller. Every request fails with `PolicyNever`, and no archive is written (spec US3 Independent Test).

### Tests for User Story 3 ⚠️

- [ ] T055 [P] [US3] Write the integration test `test/integration/checkpoint/policy_test.go`: every purpose, from developer, responder and controller identities, gets `PolicyNever` and no archive is written. A later annotation removal allows new checkpoints, and earlier refused checkpoints are not retried (FR-005, SC-003, US3 scenario 3)

### Implementation for User Story 3

- [ ] T056 [US3] In `pkg/apis/checkpoint/validation/validation.go`, check the Pod annotation `checkpoint.k8s.io/policy: Never` at create for every purpose. Set reason `PolicyNever` and reject, naming the Pod (FR-005; data-model.md `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.status.reason`)
- [ ] T057 [US3] In `pkg/kubelet/checkpoint/capture.go`, re-check the annotation before the CRI `CheckpointContainer` call. Refuse with `PolicyNever` and write no archive (contracts/kubelet-cri.md Capture 1, defense in depth)
- [ ] T058 [US3] In `pkg/controller/checkpoint/controller.go`, never requeue a `Failed` checkpoint automatically. A refused checkpoint stays refused after the annotation is removed (US3 scenario 3)

**Checkpoint**: The opt-out is enforced at admission and on the node. All three P1 stories are complete.

---

## Phase 6: User Story 4 - Bring your own registry with self-service diagnostics (Priority: P2)

**Goal**: A namespace `CheckpointStore` reports its readiness, and when it is not ready, the message says why.

**Independent Test**: Create a store with wrong credentials. Within 60 seconds, `Ready=False` with the failing URL, HTTP status and the first part of the body. Fix the credentials, and `Ready=True` follows within 60 seconds. Then a checkpoint into the store completes (spec US4 Independent Test).

### Tests for User Story 4 ⚠️

- [ ] T059 [P] [US4] Write the integration test `test/integration/checkpoint/store_test.go` against a fake registry: bad credentials give `Ready=False` with `AuthFailed` within 60 s, correct credentials give `Ready=True`, and a checkpoint against a non-Ready store fails with `StoreNotReady` naming the store (FR-020, FR-007, SC-004)
- [ ] T060 [P] [US4] Write the probe unit tests in `pkg/controller/checkpoint/store_probe_test.go`: each failure class (`AuthFailed`, `Unreachable`, `TLSFailure`, `NotWritable`) maps to its reason, and messages carry the URL, status and at most 1 KiB of body with no credential values (FR-017, FR-020, FR-021)
- [ ] T061 [P] [US4] Write the store validation tests in `pkg/apis/checkpoint/validation/store_validation_test.go`: a second `ClusterCheckpointStore` with `default: true` is rejected with a message naming the current default, and a namespaced store's credentials Secret must be in its own namespace (FR-015, data-model.md `ClusterCheckpointStore.spec.default`)

### Implementation for User Story 4

- [ ] T062 [US4] Implement store validation in `pkg/apis/checkpoint/validation/store.go`: `CheckpointStore.spec.credentialsSecretRef` must resolve in the store's namespace, `CheckpointStore.spec.caBundleSecretRef` uses key `ca.crt`, and `CheckpointStore.spec.registry` and `CheckpointStore.spec.repository` are set (data-model.md `CheckpointStore.spec.registry`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef`, `CheckpointStore.spec.caBundleSecretRef`)
- [ ] T063 [US4] In `pkg/apis/checkpoint/validation/store.go`, enforce the single default: at most one `ClusterCheckpointStore` has `spec.default: true`, and a second is rejected with a message naming the current default (FR-015; data-model.md `ClusterCheckpointStore.spec.default`)
- [ ] T064 [US4] Enforce storeRef scope in `pkg/apis/checkpoint/validation/validation.go`: a namespaced store must be in the checkpoint's namespace, and an omitted `storeRef` means the default `ClusterCheckpointStore` (FR-014; data-model.md `ContainerCheckpoint.spec.storeRef`)
- [ ] T065 [US4] Implement the store probe in `pkg/controller/checkpoint/store_probe.go`: probe on create, on a change to `registry` or `repository`, and at least every 60 seconds. Timeout 10 seconds (FR-018, FR-019; data-model.md `CheckpointStore.status.lastProbeTime`)
- [ ] T066 [US4] In `pkg/controller/checkpoint/store_probe.go`, run the probe flow with the shared client: `/v2/` with the token challenge, follow redirects, and a HEAD on the repository to confirm it is writable. Use the custom CA from `caBundleSecretRef` when set, and system roots otherwise (FR-019; research R5)
- [ ] T067 [US4] In `pkg/controller/checkpoint/store_probe.go`, set the `Ready` condition: `True` on success; `False` with reason `AuthFailed`, `Unreachable`, `TLSFailure` or `NotWritable` on failure. The message names the URL, the HTTP status when received, and the first 1 KiB of the body, and never contains credentials (FR-017, FR-020, FR-021; data-model.md `CheckpointStore.status.conditions[Ready]`, `CheckpointStore.status.message`)
- [ ] T068 [US4] Read credentials in `pkg/controller/checkpoint/store_probe.go`: a namespaced store reads its Secret from its own namespace (FR-016; data-model.md `CheckpointStore.spec.credentialsSecretRef`). The default `ClusterCheckpointStore` uses `spec.nodeCredentialProvider`, which tenants cannot read (FR-016; data-model.md `ClusterCheckpointStore.spec.nodeCredentialProvider`)
- [ ] T069 [US4] Make a deleted or edited credentials Secret mark the store `Ready=False` on the next probe. In-flight captures finish or fail with a message that names the store (Edge Cases) in `pkg/controller/checkpoint/store_probe.go` and `pkg/controller/checkpoint/controller.go`

**Checkpoint**: Store diagnostics work on their own. Teams can tell a wrong credential from a network or TLS problem.

---

## Phase 7: User Story 5 - Forensic capture with retention and no node access (Priority: P2)

**Goal**: A responder with only `checkpoint-responder` freezes a container's state with a retention hold that cannot be shortened or deleted early.

**Independent Test**: As a user bound only to `checkpoint-responder`, create a `Forensic` checkpoint with 400-day retention. It carries the hold, cannot be deleted before retention ends, and the archive downloads with a digest that matches (spec US5 Independent Test).

### Tests for User Story 5 ⚠️

- [ ] T070 [P] [US5] Write the integration test `test/integration/checkpoint/forensic_test.go`: a responder-only user creates a `Forensic` checkpoint in any namespace (FR-032). Default `retainUntil` is capture time plus 90 days (FR-033). Deletion before retention ends does not complete (SC-008). Extension is accepted and shortening is rejected (FR-034). A namespace with a held checkpoint stays `Terminating` (Edge Cases)
- [ ] T071 [P] [US5] Write the unit tests in `pkg/apis/checkpoint/validation/forensic_test.go`: `retainUntil` defaulting, rejection of shortening, and `timeToLiveSeconds` not applying to `Forensic` (data-model.md `ContainerCheckpoint.spec.retainUntil`)

### Implementation for User Story 5

- [ ] T072 [US5] Set the `Forensic` default in `pkg/controller/checkpoint/controller.go` and `pkg/apis/checkpoint/v1alpha1/defaults.go`: `retainUntil` is `status.captureTime` + 90 days when not given at create. An explicit value overrides it (FR-033; data-model.md `ContainerCheckpoint.spec.retainUntil`; D4)
- [ ] T073 [US5] Enforce update rules in `pkg/apis/checkpoint/validation/validation.go`: `spec.retainUntil` can only move later, and shortening is rejected for everyone (FR-034; contracts/api.md Admission rules)
- [ ] T074 [US5] Implement the hold in `pkg/registry/checkpoint/containercheckpoint/hold.go`: a finalizer is added to a `Forensic` checkpoint and removed only after `retainUntil` passes. Expose the `Hold` condition in `status.conditions` (FR-033, SC-008; data-model.md `ContainerCheckpoint.status.conditions`, `ContainerCheckpoint.spec.retainUntil`)
- [ ] T075 [US5] In `pkg/controller/checkpoint/archive_delete.go`, never overwrite or replace a `Forensic` archive during retention, and keep its digest as recorded (FR-035; data-model.md `Archive.digest`)
- [ ] T076 [US5] Add the `checkpoint-responder` ClusterRole in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. It allows create, get, list, watch and update on checkpoints in all namespaces, reads the archive, and reads Pods. It grants no `nodes/checkpoint` and no store access (FR-043, FR-032; contracts/api.md Authorization)
- [ ] T077 [US5] Add the `forensic` subcommand in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/forensic.go`, with a retention flag (FR-041)

**Checkpoint**: Forensic capture works for a responder with no node access, and the hold holds.

---

## Phase 8: User Story 6 - Download an archive without node access (Priority: P2)

**Goal**: A viewer downloads a `Completed` archive through the API, and the digest is verified.

**Independent Test**: As a viewer in a namespace, download a `Completed` checkpoint's archive. The bytes match the recorded digest, and the same user cannot change or delete the checkpoint (spec US6 Independent Test).

### Tests for User Story 6 ⚠️

- [ ] T078 [P] [US6] Write the integration test `test/integration/checkpoint/archive_download_test.go`: a viewer's GET of a `Completed` archive matches the digest. Create, update and delete are rejected for the viewer. A download of a non-`Completed` checkpoint returns 409 with the current phase (FR-039, FR-040, FR-042, SC-011)
- [ ] T079 [P] [US6] Write the unit tests in `pkg/registry/checkpoint/containercheckpoint/archive_test.go`: a fetched digest that differs from `status.archive.digest` fails the stream loudly (SC-011)

### Implementation for User Story 6

- [ ] T080 [US6] Add blob GET by digest in `pkg/checkpoint/registry/blob.go` (research R5)
- [ ] T081 [US6] Implement the `archive` subresource in `pkg/registry/checkpoint/containercheckpoint/archive_rest.go`: GET streams the bytes through the API using the store's credentials (FR-039). Non-`Completed` returns 409 with the current phase in the message (FR-040; contracts/api.md `archive`)
- [ ] T082 [US6] In `pkg/registry/checkpoint/containercheckpoint/archive_rest.go`, check the fetched digest against `status.archive.digest` as the stream runs, and fail loudly on a mismatch (FR-039, SC-011; data-model.md `Archive.digest`)
- [ ] T083 [US6] Add the `download` subcommand in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go`. It writes the archive and verifies the digest against the recorded digest, failing if they differ (FR-041, SC-011)

**Checkpoint**: Viewers can download and verify archives, and they cannot change checkpoints.

---

## Phase 9: User Story 7 - Import a checkpoint produced elsewhere (Priority: P3)

**Goal**: A checkpoint imports an existing archive by reference, with no capture.

**Independent Test**: Push an archive made outside the cluster to a namespace store. Create a checkpoint that imports it by reference. It reaches `Completed` with archive details and a runtime summary, then a Pod restores from it (spec US7 Independent Test).

### Tests for User Story 7 ⚠️

- [ ] T084 [P] [US7] Write the integration test `test/integration/checkpoint/import_test.go`: an import reaches `Completed` with no capture. A missing reference fails with `ArchiveNotFound`, and a non-archive fails with `InvalidArchive`. Both messages name the reference (FR-011, FR-013)
- [ ] T085 [P] [US7] Write the unit test `pkg/controller/checkpoint/import_test.go` using a fixture archive in `pkg/controller/checkpoint/testdata/`. It checks that archives from any supported runtime version are accepted (FR-012)

### Implementation for User Story 7

- [ ] T086 [US7] Add the archive-source validation in `pkg/apis/checkpoint/validation/validation.go`: `spec.source` carries exactly one of `pod` or `archive.reference` (data-model.md `ContainerCheckpoint.spec.source`)
- [ ] T087 [US7] Implement the import in `pkg/controller/checkpoint/import.go`: read the archive's details from the store, check the archive format, fill `status.archive` (reference, digest, size) and `status.runtimeSummary` (image, runtime, runtime version, process count), and skip `Capturing` and `Uploading`. Fail with `ArchiveNotFound` or `InvalidArchive`, with the reference named in the message (FR-011 to FR-013; data-model.md `ContainerCheckpoint.status.archive`, `ContainerCheckpoint.status.runtimeSummary`, Import state transition)

**Checkpoint**: Archives from other clusters can be imported and restored.

---

## Phase 10: User Story 8 - Migrate a preemptible workload on spot reclaim (Priority: P3)

**Goal**: A Job opted in to migration takes a `Migration` checkpoint on preemption, the Pod stops after upload, and the replacement restores on another node.

**Independent Test**: Run a Job opted in to migration. Simulate a termination notice on its node. A `Migration` checkpoint completes, the container stops after upload, the replacement restores on a different node, and training resumes from the checkpoint (spec US8 Independent Test).

### Tests for User Story 8 ⚠️

- [ ] T088 [P] [US8] Write the unit test `pkg/controller/checkpoint/job_migration_test.go`: an opted-in Job's Pod gets a `Migration` checkpoint request; a Job without `checkpoint.k8s.io/migration: Enabled` gets none; a Pod annotated `Never` gets none (FR-046; D3)
- [ ] T089 [P] [US8] Write the integration test `test/integration/checkpoint/job_migration_test.go`: the preemption hook on a `Never` Pod evicts it with no checkpoint (US3 scenario 2, FR-005, FR-046)
- [ ] T090 [P] [US8] Write the e2e test `test/e2e/checkpoint/migration_test.go` (D8): the replacement Pod restores on a different node, and the archive is fetched there (US8 scenario 3)

### Implementation for User Story 8

- [ ] T091 [US8] Implement the preemption hook in `pkg/controller/checkpoint/job_migration.go`: request a `Migration` checkpoint through the normal API using the controller's identity, and skip Pods annotated `checkpoint.k8s.io/policy: Never` (FR-046; research R7; D3)
- [ ] T092 [US8] Call the hook from the Job controller's eviction path in `pkg/controller/job/job_controller.go`. When the hook returns no checkpoint, the eviction proceeds without one (US3 scenario 2)
- [ ] T093 [US8] In `pkg/kubelet/checkpoint/capture.go`, stop the container after the `Migration` upload finishes so the Pod can be evicted. `Diagnostic` and `Forensic` keep running (FR-004, FR-003; contracts/kubelet-cri.md Capture 6)
- [ ] T094 [US8] Add the `migration` subcommand in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/migration.go` (FR-041)

**Checkpoint**: Spot reclaim migration works for opted-in Jobs, and opted-out Pods are never checkpointed.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Security, audit, observability, regression and sign-off across stories.

- [ ] T095 [P] Restrict node reads in `plugin/pkg/auth/authorizer/node/` so a node reads only checkpoints assigned to it for capture and checkpoints referenced by Pods scheduled to it for restore (FR-031; data-model.md `Node-local cache`)
- [ ] T096 [P] Find the audit policy definition with `grep -rn "audit.k8s.io" staging/src/k8s.io/apiserver/pkg/audit/ | head`, then add entries so create, update, delete and archive-read requests for `checkpoint.k8s.io` appear in the API audit log (FR-045; contracts/api.md Audit)
- [ ] T097 [P] Add metrics in `pkg/controller/checkpoint/metrics.go` and event reasons in `pkg/kubelet/checkpoint/events.go`, as listed in PRD §10 (FR-045; contracts/api.md Events and metrics)
- [ ] T098 [P] Write `test/e2e_node/checkpoint_gate_off_test.go`: with the gate off, the node `/checkpoint` endpoint and its `nodes/checkpoint` authorization behave exactly as before (FR-044, SC-010)
- [ ] T099 Confirm that `pkg/kubelet/server/` is unchanged by running `git diff --stat -- pkg/kubelet/server/` and recording the result in the PR notes (FR-044)
- [ ] T100 Run `make verify` and confirm no diff in generated files after `make update` (`Makefile`; plan Constitution Check; quickstart Build and unit-test)
- [ ] T101 Run the quickstart unit and integration commands (`make test WHAT=./pkg/apis/checkpoint/...`, `make test WHAT=./pkg/registry/checkpoint/...`, `make test WHAT=./pkg/kubelet/checkpoint/...`, `make test WHAT=./pkg/features/...`, `make test-integration WHAT=./test/integration/checkpoint`) and record results in `specs/001-container-checkpoint-restore/quickstart.md`
- [ ] T102 Add the operator runbook for namespace deletion blocked by a `Forensic` hold to `specs/001-container-checkpoint-restore/quickstart.md` (spec Risks: forensic holds and namespace deletion)
- [ ] T103 Record the sign-offs required by the plan in `specs/001-container-checkpoint-restore/research.md`: sig-node on R2 (pod-scoped restore rule) and on the `Never`-over-`Migration` decision; sig-auth on FR-025 cross-namespace restore and FR-039 viewer download; sig-apps on the Job opt-in (D3). Mark each as pending until a human approves
- [ ] T104 Record the sig-api-machinery and sig-node API review as pending in `specs/001-container-checkpoint-restore/plan.md` (plan Constitution Check, DEFERRED row). This is a merge gate, not an implementation task

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. The spikes (T004 to T006) block the stories they gate: S1 blocks US1 restore, S2 blocks US8 migration, S3 blocks US4 probe tests.
- **User Stories (Phase 3+)**: All depend on Phase 2. Within a story, tests come first and must fail before implementation.
- **Polish (Phase N)**: Depends on the stories it covers.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. Needs the registry client (T020) and gate (T007).
- **US2 (P1)**: Extends the restore path from US1 (`pkg/kubelet/checkpoint/restore.go`). Start after T041.
- **US3 (P1)**: Extends admission and capture from US1 (T026, T032). Start after T032.
- **US4 (P2)**: Needs the store types and client. Can start after Phase 2 in parallel with US1. US1's `StoreNotReady` path (T031) consumes its output.
- **US5 (P2)**: Needs US1 capture and the store from US4.
- **US6 (P2)**: Needs US1 archives and the registry client (T080 reuses T020).
- **US7 (P3)**: Needs US1 and the store from US4.
- **US8 (P3)**: Needs US1 capture, US2 restore, and US3 policy.

### Within Each User Story

- Tests first; they fail before implementation.
- Validation and types before the controller. Controller before the kubelet side. Kubelet before kubectl.

### Parallel Opportunities

- Phase 1: T002 and T003 in parallel.
- Phase 2: T005 and T006 in parallel with T004. T009, T010, T014, T016 and T017 in parallel after T008. T020 in parallel with the type work.
- Each story's test tasks marked [P] run in parallel.
- US4, US6 and US7 can run in parallel with US1 after Phase 2, if team capacity allows.

### Parallel Example: User Story 1

```bash
# Tests for US1, together:
Task: "T023 API-level flow test in test/integration/checkpoint/capture_restore_test.go"
Task: "T024 e2e-node test in test/e2e_node/checkpoint_test.go"
Task: "T025 source-validation unit tests in pkg/apis/checkpoint/validation/validation_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational. This is the blocking step.
3. Complete Phase 3: US1.
4. **STOP and VALIDATE**: run the US1 independent test and quickstart Scenario 1.

US2 and US3 are also P1. Neither should be exposed in an Alpha build without US1, so they land before the gate is documented for users.

### Incremental Delivery

1. Setup + Foundational: foundation ready.
2. US1: capture and restore (MVP).
3. US2 and US3: restore fidelity and opt-out (P1 completion).
4. US4, then US5 and US6: stores, forensics and download (P2).
5. US7, then US8: import and migration (P3).
6. Polish, sign-offs and `make verify`.

---

## Notes

- `[P]` marks tasks that touch different files and have no dependency on an incomplete task.
- `[Story]` maps each task to its user story for traceability.
- Generated files are never edited by hand. Run `make update`.
- No new `go.mod` entries. No `go mod tidy`.
- Commit after each task or logical group. Commit messages carry no `Co-authored-by:` and no `fixes #`.
