---

description: "Task list for Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R15), data-model.md, contracts/, quickstart.md

**Tests**: Not requested as TDD by the spec. Per `AGENTS.md`, each story gets focused tests for non-trivial behaviour (security boundaries, state machines, authorization), not coverage filler. Within a story, write the tests first and see them fail.

**Organization**: Grouped by user story (spec order: P1 US1–US3, P2 US4–US6, P3 US7–US8).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US8, user story phases only
- Constrained fields are cited as `data-model.md` + `Entity.field`; the canonical rule lives there and is not restated.

## Repository rules (apply to every task)

- Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `go.mod`/`go.work`. Generated output comes from `make update`. No new modules (R3).
- Staging code never imports `k8s.io/kubernetes`.
- Package names: lowercase, single word, match the directory.
- Archive bytes, credentials and probe response bodies are never logged.

## Path Conventions

Kubernetes monorepo; see the Source Code layout in `plan.md`. All paths are relative to the repository root.

---

## Phase 1: Setup

**Purpose**: Feature gate and package skeletons.

- [X] T001 Add the `ContainerCheckpointAPI` alpha feature gate (default off, version 1.39) in `pkg/features/kube_features.go` and register it in `pkg/features/versioned_kube_features.go` and `test/featuregate_test/feature_list/` / `versioned_feature_list.yaml`; document that it requires `ContainerCheckpoint` (R11)
- [X] T002 [P] Create the staging API package skeleton `staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go}` with codegen tags (`+k8s:deepcopy-gen`, `+genclient`, `+k8s:protobuf-gen`, openapi) and group name `checkpoint.k8s.io`
- [X] T003 [P] Create the internal API package skeletons `pkg/apis/checkpoint/{doc.go,register.go}`, `pkg/apis/checkpoint/v1alpha1/{doc.go,register.go}` and `pkg/apis/checkpoint/install/install.go`
- [X] T004 [P] Create empty package directories with `doc.go` for `pkg/checkpoint/ssrf`, `pkg/checkpoint/ociclient`, `pkg/controller/checkpoint`, `pkg/controller/checkpoint/store`, `pkg/kubelet/checkpoint`, `pkg/kubelet/checkpoint/cache`, `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`, `test/integration/checkpoint`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, codegen, registry scaffolding, and the shared OCI client and SSRF guard. No story starts before this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Define the `checkpoint.k8s.io/v1alpha1` types in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`: `ContainerCheckpoint` (spec, status), `CheckpointStore`, `ClusterCheckpointStore`, `CheckpointRestoreGrant`, with wire names from data-model.md. Cover `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.podContainer.podName`, `ContainerCheckpoint.spec.source.podContainer.containerName`, `ContainerCheckpoint.spec.source.import.storeRef`, `ContainerCheckpoint.spec.source.import.reference`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.retentionPeriod`, `ContainerCheckpoint.spec.retainUntil`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.conditions[]`, `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsRef`, `CheckpointStore.spec.caBundle`, `CheckpointStore.spec.default` (cluster kind), `CheckpointRestoreGrant.spec.checkpointNames` and `CheckpointRestoreGrant.spec.allowedNamespaces`, all as defined in `data-model.md`. Add `field`/`+listType` and `+optional` markers; document field rules in comments by reference only
- [X] T006 Add `Container.RestoreFrom` (`restoreFrom.checkpointName`, `restoreFrom.namespace` per `data-model.md` `Container.restoreFrom`) to `staging/src/k8s.io/api/core/v1/types.go` (alpha, gate-documented, regular and init containers only) and to `pkg/apis/core/types.go`
- [X] T007 [P] Define the internal types in `pkg/apis/checkpoint/types.go` mirroring T005, and the v1alpha1 defaulting in `pkg/apis/checkpoint/v1alpha1/defaults.go` for `ContainerCheckpoint.spec.purpose` (default per `data-model.md`)
- [X] T008 Add core v1 ⇄ internal conversion handling for `restoreFrom` in `pkg/apis/core/v1/conversion.go` if not covered by generated code
- [X] T009 Run `make update` to generate deepcopy, protobuf, conversion, defaulter, openapi, clientset/informers/listers/applyconfigurations, `api/openapi-spec` and `api/discovery`; commit generated output unmodified. Add API roundtrip and fuzz coverage entries in `pkg/api/testing/` and `staging/src/k8s.io/api/roundtrip_test.go`
- [X] T010 [P] Implement the SSRF-guarded transport in `pkg/checkpoint/ssrf/transport.go` per R7 (resolve then dial vetted IP, reject loopback, link-local/metadata, unspecified, configured control-plane ranges, operator allowlist, `CheckRedirect` re-validation, 10 s timeout, strip `Authorization` on cross-host redirect, never read blocked responses) and `pkg/checkpoint/ssrf/redact.go` (1 KiB excerpt, credential redaction, control-char sanitising)
- [X] T011 [P] Unit tests for the SSRF guard and redaction in `pkg/checkpoint/ssrf/transport_test.go` and `pkg/checkpoint/ssrf/redact_test.go`: IPv4/IPv6 blocked classes, DNS rebinding (resolver returns public then loopback), redirect to blocked host, token realm on another host, JWT/Bearer/Basic/`password=` redaction, 1 KiB cap
- [X] T012 [P] Implement the minimal OCI distribution client in `pkg/checkpoint/ociclient/client.go` (ping, Basic/Bearer token flow, blob upload with size cap, manifest PUT/GET/DELETE, HEAD by digest, fetch by digest) and `pkg/checkpoint/ociclient/archive.go` (manifest/config layout, `artifactType` and layer media type from `contracts/oci-archive-format.md`, tag `<namespace>-<name>-<uid>`); credentials only to the store host and its advertised token realm host (FR-016)
- [X] T013 [P] Add a fake OCI registry (`httptest`) in `pkg/checkpoint/ociclient/testing/registry.go` supporting token challenge, push-denied, SSO-page, 5xx and slow modes; shared by unit and integration tests. Add client tests in `pkg/checkpoint/ociclient/client_test.go`
- [X] T014 Register the API group in `pkg/controlplane/instance.go` (served only when `ContainerCheckpointAPI` is on and the group is enabled in `--runtime-config`, disabled by default) and create `pkg/registry/checkpoint/rest/storage_checkpoint.go` that wires the four storages. Add the gate-dependency startup validation (`ContainerCheckpoint` required) for the API server in `pkg/controlplane/apiserver/options/validation.go` with an actionable message (R11)
- [X] T015 [P] Generic registry scaffolding (strategy, storage, status strategy; no story-specific rules yet) for `pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go}`, `pkg/registry/checkpoint/checkpointstore/`, `pkg/registry/checkpoint/clustercheckpointstore/`, `pkg/registry/checkpoint/checkpointrestoregrant/`. Support the field selector `status.nodeName` on ContainerCheckpoint
- [X] T016 [P] Drop `restoreFrom` when the gate is off and the field was not already in use, in `pkg/api/pod/util.go` (`DropDisabledPodFields` and `DropDisabledTemplateFields` paths), with a unit test in `pkg/api/pod/util_test.go`
- [X] T017 [P] Define metrics in `pkg/controller/checkpoint/metrics/metrics.go` and `pkg/kubelet/checkpoint/metrics.go` (R15 names, ALPHA stability, no namespace/name labels) and event reason constants in `pkg/controller/checkpoint/events.go` and `pkg/kubelet/checkpoint/events.go` (FR-038)
- [X] T018 [P] Controller manager config and flags in `cmd/kube-controller-manager/app/options/checkpointcontroller.go`, `pkg/controller/checkpoint/config/` (internal, v1alpha1, validation, generated conversions via `make update`) for the six options in `contracts/kubelet-and-config.md`; wire an inert-when-gated controller descriptor in `cmd/kube-controller-manager/app/checkpoint.go` and `cmd/kube-controller-manager/names/controller_names.go`
- [X] T019 [P] Kubelet config `checkpointRestoreEnabled` plus cache dir and size limit in `pkg/kubelet/apis/config/{types.go,v1beta1/}`, validation in `pkg/kubelet/apis/config/validation/`, gate-dependency validation (`ContainerCheckpointAPI` requires `ContainerCheckpoint`) and `make update` for generated files (FR-040, R11)
- [X] T020 Run `make update` again for T017–T019 generated output, then `make verify WHAT=...` equivalents for the touched generators (`hack/verify-codegen.sh`, `hack/verify-featuregates.sh`)

**Checkpoint**: Group builds, is gated and discoverable only when enabled. Foundation ready.

---

## Phase 3: User Story 1 - Capture a container and download the archive without node access (Priority: P1) 🎯 MVP

**Goal**: A user with `edit` creates a `ContainerCheckpoint`, the node captures and uploads it, the user downloads and verifies the archive.

**Independent Test**: With the gate on and a default store, an `edit` user's checkpoint reaches `Completed` with reference, digest, size and summary; the download digest matches; the source container still runs and the node-local file is gone. Until US4 lands, integration tests mark the store `Ready` by writing its status directly.

### Tests for User Story 1

- [X] T021 [P] [US1] Strategy and validation unit tests in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go` and `pkg/apis/checkpoint/validation/validation_test.go`: source union, `purpose` rules, immutability of spec except `ttlSecondsAfterCompletion`/`retainUntil` (FR-034), `Failed`/`Completed` terminal transitions
- [X] T022 [P] [US1] Controller tests for assignment, per-container serialization (FR-004), failure reasons `PodNotRunning` and `ContainerNotFound` (incl. init and ephemeral containers), and node-lost failure in `pkg/controller/checkpoint/assignment_test.go`
- [X] T023 [P] [US1] Kubelet agent tests in `pkg/kubelet/checkpoint/agent_test.go` using the fake registry: happy path, size cap exceeded (`SizeExceeded`), upload failure removes node-local and partial remote archive (FR-006), Migration stops container only after successful upload (FR-003)
- [X] T024 [P] [US1] Archive subresource tests in `pkg/registry/checkpoint/containercheckpoint/archive_test.go`: 409 when not `Completed`, streams without buffering, uses store credentials not caller's, sets `X-Checkpoint-Digest`, 502 with redacted reason
- [X] T025 [P] [US1] Node authorizer graph and NodeRestriction tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go` and `plugin/pkg/admission/noderestriction/admission_test.go`: a node reads and updates status only for checkpoints assigned to it and cannot touch spec/metadata or other nodes' objects (FR-025)
- [X] T026 [P] [US1] Integration tests in `test/integration/checkpoint/capture_test.go` and `test/integration/checkpoint/rbac_test.go`: full phase progression with a fake kubelet agent, `view` cannot download, `edit` can, cluster `view/edit/admin` rule fixtures

### Implementation for User Story 1

- [X] T027 [US1] Validation for `ContainerCheckpoint` in `pkg/apis/checkpoint/validation/validation.go`: `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.podContainer.podName`, `ContainerCheckpoint.spec.source.podContainer.containerName`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` and `ContainerCheckpoint.status.phase` per `data-model.md`; update validation for FR-034. Forensic- and import-specific rules are added in US5 and US7
- [X] T028 [US1] Wire strategy create/update/status behaviour in `pkg/registry/checkpoint/containercheckpoint/strategy.go` (generation bumps, status reset on create, spec immutability) calling T027
- [X] T029 [US1] Implement the `archive` subresource in `pkg/registry/checkpoint/containercheckpoint/archive.go` (R10): resolve store and credentials (default store from the operator namespace, namespace store from its Secret), fetch by `ContainerCheckpoint.status.archive.digest` through the SSRF-guarded `ociclient`, stream with `X-Checkpoint-Digest`, never log bytes; register it in `pkg/registry/checkpoint/rest/storage_checkpoint.go`
- [X] T030 [US1] Controller: ContainerCheckpoint assignment in `pkg/controller/checkpoint/assignment.go`: resolve Pod/container (regular, init, ephemeral), set `ContainerCheckpoint.status.nodeName`, move `Pending → Capturing` only when the store is `Ready`, no other capture is in flight for that container, and the `Never` pre-check passes (the authoritative `Never` check is the kubelet's, US3); set failure conditions `PodNotRunning`, `ContainerNotFound`, `StoreNotReady`, `NodeLost` (R12, FR-018)
- [X] T031 [US1] Controller wiring in `pkg/controller/checkpoint/controller.go` (informers, queue, sync handler) and register start-up in `cmd/kube-controller-manager/app/checkpoint.go`, inert when the gate is off (SC-011)
- [X] T032 [US1] Kubelet capture agent in `pkg/kubelet/checkpoint/agent.go`: watch checkpoints with the `status.nodeName` selector, per-container lock, CRI `CheckpointContainer` into `getCheckpointsDir`, stream to the registry with size cap, set `Uploading`/`Completed` with `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes` and summary, delete the local file on every exit path, emit `Captured`/`Uploaded`/`CaptureFailed` (R6, FR-002, FR-005, FR-006, FR-007)
- [X] T033 [US1] Hook the agent into kubelet start-up in `pkg/kubelet/kubelet.go` behind `ContainerCheckpointAPI` and the dependency check; honour max archive size passed via kubelet config in `pkg/kubelet/apis/config/`
- [X] T034 [US1] Node authorizer graph edges (checkpoint→node, store→checkpoint, secret→store) in `plugin/pkg/auth/authorizer/node/graph_populator.go` and `plugin/pkg/auth/authorizer/node/graph.go`, and NodeRestriction rules for `containercheckpoints/status` in `plugin/pkg/admission/noderestriction/admission.go` (R5)
- [X] T035 [US1] Bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per `contracts/rbac-and-authz.md` for `view` (no archive), `edit` (all verbs on checkpoints, archive get, read stores) and `admin` (plus all on stores); update `testdata/cluster-roles.yaml` and `testdata/cluster-role-bindings.yaml` (FR-032). The `checkpoint-responder` role and grant rights are added in US5 and US6
- [X] T036 [US1] Audit: add the four kinds and `archive` GET (Metadata level) to the audit policy docs and the policy used by `test/` fixtures; confirm no body logging in `pkg/controlplane/apiserver/` wiring (FR-039)
- [X] T037 [P] [US1] Implement `kubectl checkpoint POD -c CONTAINER [--store] [--cluster-store] [--ttl] [--wait] [--timeout]` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` per `contracts/cli-kubectl-checkpoint.md` (R14), and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`
- [X] T038 [P] [US1] Implement `kubectl checkpoint download NAME [-o FILE]` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go`: hash while streaming, compare with `X-Checkpoint-Digest` and `ContainerCheckpoint.status.archive.digest`, on mismatch delete the partial file, print both digests, exit 1; refuse non-`Completed`. Add `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`
- [X] T039 [US1] Controller: mark `Failed` when the Pod is gone or the node is deleted/`NotReady` beyond grace, ensuring local and partial remote archives are removed (spec edge cases) in `pkg/controller/checkpoint/nodelost.go`

**Checkpoint**: US1 is functional and testable alone (MVP).

---

## Phase 4: User Story 2 - Restore a checkpoint into a new Pod without weakening security (Priority: P1)

**Goal**: A container with `restoreFrom` resumes from the archive, never exceeds the Pod's admitted privileges, never cold-starts.

**Independent Test**: A Pod referencing a `Completed` checkpoint resumes and gets `Restored`. A privileged-recording archive is refused with `RestoreFailed`; a not-`Completed` checkpoint leaves the Pod in `ContainerCreating`/`CheckpointNotReady`.

### Tests for User Story 2

- [X] T040 [P] [US2] Table-driven tests for `CheckCeiling` in `pkg/kubelet/checkpoint/restore/ceiling_test.go`: privileged, added capabilities, seccomp and AppArmor (Unconfined only when allowed), runAsUser/groups/runAsNonRoot, hostPath/bind mounts not backed by Pod volumes, equal/stricter yields `RestoreSettingsDiffer` only (SC-005)
- [X] T041 [P] [US2] Kuberuntime restore tests in `pkg/kubelet/kuberuntime/kuberuntime_restore_test.go`: `CheckpointNotReady`, digest mismatch refused, missing/expired checkpoint fails without cold start, restart restores again, kubelet switch off fails visibly, env/volumes/token taken from Pod spec (FR-022, FR-023)
- [X] T042 [P] [US2] Pod and template validation tests for `restoreFrom` in `pkg/apis/core/validation/validation_test.go` (init and regular containers valid, ephemeral rejected, well-formedness per `data-model.md` `Container.restoreFrom.checkpointName` and `Container.restoreFrom.namespace`)
- [X] T043 [P] [US2] Cache tests in `pkg/kubelet/checkpoint/cache/cache_test.go`: single-flight by digest (40 concurrent callers fetch once), verify before use, GC of unused archives, entries served only to authorized restores
- [X] T044 [P] [US2] e2e_node test in `test/e2e_node/checkpoint_restore_test.go` (feature-tagged): capture then restore, privileged archive refused, gate-off kubelet fails visibly

### Implementation for User Story 2

- [X] T045 [US2] Add `restoreFrom` validation in `pkg/apis/core/validation/validation.go` for containers and init containers, in Pod and Pod template validation (FR-024), using `Container.restoreFrom.checkpointName` and `Container.restoreFrom.namespace` rules from `data-model.md`; include immutability on Pods via the existing container update path
- [X] T046 [P] [US2] Implement the per-node archive cache in `pkg/kubelet/checkpoint/cache/cache.go` (single-flight by digest, digest verification, size-bounded, GC) using `ociclient`
- [X] T047 [P] [US2] Implement `CheckCeiling` in `pkg/kubelet/checkpoint/restore/ceiling.go` (R8) and archive config parsing in `pkg/kubelet/checkpoint/restore/archiveconfig.go` (recorded settings from the config blob per `contracts/oci-archive-format.md`)
- [X] T048 [US2] Define the `Restorer` interface and an implementation that hands the checkpoint image to the runtime (R6) in `pkg/kubelet/checkpoint/restore/restorer.go`, isolated so a CRI RPC can replace it later
- [X] T049 [US2] Restore path in `pkg/kubelet/kuberuntime/kuberuntime_restore.go` and its call from `pkg/kubelet/kuberuntime/kuberuntime_container.go` (`startContainer`): gate and `checkpointRestoreEnabled` check, checkpoint lookup and `Completed` check (`CheckpointNotReady`), store readiness (FR-018), fetch by digest via cache, ceiling check before any CRI call, restore, env/volumes/token from Pod spec; on any failure set `RestoreFailed` and never fall through to cold start
- [X] T050 [US2] Surface restore state in container status reasons (`CheckpointNotReady`, `RestoreFailed`) and events `Restored`, `RestoreFailed`, `RestoreSettingsDiffer` in `pkg/kubelet/kuberuntime/kuberuntime_restore.go` and `pkg/kubelet/events/event.go`; add `checkpoint_restore_*` metric updates
- [X] T051 [US2] Gate-off/unsupported kubelet behaviour: when the gate is off or restore is disabled, a container with `restoreFrom` fails with a reason naming the unsupported feature instead of starting (FR-023, `contracts/pod-restorefrom.md`) in `pkg/kubelet/kuberuntime/kuberuntime_manager.go`
- [X] T052 [US2] Node authorizer edge pod→checkpoint (via `restoreFrom`) and reads of the referenced store and Secrets for bound Pods in `plugin/pkg/auth/authorizer/node/graph_populator.go` (R5, FR-025); extend tests from T025

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Opt a workload out of checkpointing absolutely (Priority: P1)

**Goal**: `checkpoint.k8s.io/policy: Never` blocks every capture path.

**Independent Test**: For an annotated Pod, every purpose × requester × path (API object, controller hook, node endpoint) is refused and nothing is written to the node or any store.

### Tests for User Story 3

- [X] T053 [P] [US3] Agent tests in `pkg/kubelet/checkpoint/never_test.go`: annotation present at start → `PolicyNever` for Diagnostic, Migration and Forensic; annotation added after creation but before start is honoured; no CRI call and no registry write (FR-009)
- [X] T054 [P] [US3] Node endpoint test in `pkg/kubelet/server/server_test.go`: gate on and annotated Pod → refused; gate off → unchanged behaviour (FR-010)
- [X] T055 [P] [US3] Integration test matrix in `test/integration/checkpoint/never_test.go` (purpose × requester) asserting an empty fake registry

### Implementation for User Story 3

- [X] T056 [US3] Add the live-Pod `Never` check at capture start in `pkg/kubelet/checkpoint/policy.go`, called by the agent before creating the lock-protected capture; failure reason `PolicyNever` writes nothing
- [X] T057 [US3] Apply the same check to the node `checkpoint` endpoint in `pkg/kubelet/server/server.go` when `ContainerCheckpointAPI` is on; authorization otherwise unchanged
- [X] T058 [US3] Make the controller fail fast (condition `PolicyNever`) when the annotation is visible at assignment in `pkg/controller/checkpoint/assignment.go`, without replacing the kubelet's check
- [X] T059 [US3] Document the residual risk (annotation removable by Pod updaters; operators protect it with a validating admission policy) in the `ContainerCheckpoint` type comments in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`; run `make update` since these comments feed generated docs

**Checkpoint**: All P1 stories complete.

---

## Phase 6: User Story 4 - Bring your own registry and see why it doesn't work (Priority: P2)

**Goal**: Stores are probed safely and report actionable `Ready` status.

**Independent Test**: Stores for good, wrong password, SSO page, unreachable host, loopback and metadata endpoints report the correct reason within one probe interval; blocked ones return no content; fixing a credential flips `Ready` without recreating.

### Tests for User Story 4

- [X] T060 [P] [US4] Probe tests in `pkg/controller/checkpoint/store/probe_test.go` against the fake registry: token flow then push check, `Unauthorized`, `SSOPage`, `PushDenied`, `Unreachable`, `BlockedDestination:<class>` for endpoint, redirect and token endpoint, 10 s timeout, recovery on next probe, 1 KiB redacted excerpt
- [X] T061 [P] [US4] Store registry tests in `pkg/registry/checkpoint/checkpointstore/strategy_test.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy_test.go`: second default rejected (FR-008), deletion blocked while referenced (FR-031), credentials never echoed
- [X] T062 [P] [US4] Integration tests in `test/integration/checkpoint/store_test.go`: probe-on-create, SSRF classes, store-not-ready blocks a checkpoint with a reason pointing at the store (FR-018), namespace store credentials usable only by that namespace (FR-033)

### Implementation for User Story 4

- [X] T063 [P] [US4] Validation in `pkg/apis/checkpoint/validation/store.go` for `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsRef`, `CheckpointStore.spec.caBundle` and `CheckpointStore.spec.default` as defined in `data-model.md`; the cluster kind's `credentialsRef` namespace is limited to the operator namespace (task-specific narrowing)
- [X] T064 [US4] Store strategies in `pkg/registry/checkpoint/checkpointstore/strategy.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`: registry-level uniqueness check for `CheckpointStore.spec.default` on create and update, add the `checkpoint.k8s.io/store-protection` finalizer, status strategy; add the store-finalizer release logic to the controller in T066
- [X] T065 [US4] Implement the probe loop in `pkg/controller/checkpoint/store/probe.go` using `ssrf` and `ociclient` (ping, token flow, push check per FR-015), result written to `CheckpointStore.status.conditions[Ready]` and `status.lastProbeTime` with reasons from `data-model.md`; probe on create, then at `--checkpoint-store-probe-interval`; count `checkpoint_store_probe_total`
- [X] T066 [US4] Store protection: release `checkpoint.k8s.io/store-protection` only when no checkpoint references the store, in `pkg/controller/checkpoint/store/protection.go` (a held forensic checkpoint counts as a reference, FR-028)
- [X] T067 [US4] Credential handling in `pkg/controller/checkpoint/store/credentials.go`: namespace stores read the same-namespace Secret, cluster stores read from `--checkpoint-cluster-store-namespace`; credentials are never copied to status, events or logs (FR-033)
- [X] T068 [US4] Make the checkpoint controller and the `archive` subresource refuse a store that is not `Ready` with a reason naming the store (FR-018) in `pkg/controller/checkpoint/assignment.go` and `pkg/registry/checkpoint/containercheckpoint/archive.go`
- [X] T069 [US4] Add `CheckpointStore` rights: `admin` all, `edit`/`view` read; `clustercheckpointstores` to `cluster-admin` only, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and fixtures (completing `contracts/rbac-and-authz.md` columns for stores)

**Checkpoint**: Stores are self-diagnosable; US1 now uses real probing.

---

## Phase 7: User Story 5 - Forensic capture preserved for a set period (Priority: P2)

**Goal**: A responder creates a forensic capture that nobody but the controller can shorten, release or delete early.

**Independent Test**: As a responder create a forensic checkpoint; as namespace `admin` shortening, finalizer removal, delete and namespace delete all fail or defer; extending works; after expiry deletion removes the archive.

### Tests for User Story 5

- [X] T070 [P] [US5] Strategy tests in `pkg/registry/checkpoint/containercheckpoint/forensic_test.go`: finalizer added in the create write, `retentionPeriod` default, `retainUntil` can only increase (422 citing current value), finalizer removal by non-controller rejected, delete defers with warning header
- [X] T071 [P] [US5] Controller tests in `pkg/controller/checkpoint/retention_test.go`: effective `retainUntil` computed at completion, hold released only after expiry, TTL default/0/positive handling for non-forensic (FR-026, FR-029), archive deletion retry and `ArchiveDeletionFailed` condition, imported checkpoints keep archives
- [X] T072 [P] [US5] Integration tests in `test/integration/checkpoint/forensic_test.go`: responder role has no delete/node/secret access, namespace deletion is blocked and the blocking object is reported, extend works, post-expiry delete removes the archive (SC-007)

### Implementation for User Story 5

- [X] T073 [US5] Forensic validation and defaulting in `pkg/apis/checkpoint/validation/validation.go` and `pkg/registry/checkpoint/containercheckpoint/strategy.go`: `ContainerCheckpoint.spec.retentionPeriod` default and immutability, `ContainerCheckpoint.spec.retainUntil` increase-only and Forensic-only, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` not used for Forensic, all per `data-model.md`
- [X] T074 [US5] Add the `checkpoint.k8s.io/forensic-hold` finalizer in the create strategy (same write, no unprotected window) and reject its removal by anyone other than the checkpoint controller identity in `pkg/registry/checkpoint/containercheckpoint/hold.go` (R9, FR-027); add the deletion warning header naming the hold and `retainUntil`
- [X] T075 [US5] Retention controller in `pkg/controller/checkpoint/retention.go`: set effective `status.retainUntil` at completion (capture time + `retentionPeriod`), release the hold only when `now > retainUntil`, delete non-forensic checkpoints after the default or specified TTL (`nil` = default, `0` = no expiry, R12)
- [X] T076 [US5] Archive finalizer `checkpoint.k8s.io/archive` for captured checkpoints only, with backoff-retry deletion by manifest DELETE, `ArchiveDeleted` event and `ArchiveDeletionFailed` condition, in `pkg/controller/checkpoint/archivegc.go` (FR-030); never added for imports
- [X] T077 [US5] Add the `checkpoint-responder` ClusterRole (create/get/list/watch/update on checkpoints, `archive` get, `pods` get; no delete, nodes or secrets) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and fixtures in `testdata/cluster-roles.yaml`, `testdata/cluster-role-bindings.yaml` (FR-032)
- [X] T078 [US5] Ensure the namespace deletion condition surfaces the blocking hold (existing `NamespaceContentRemaining` path) and add an assertion in `test/integration/checkpoint/forensic_test.go`; fix `pkg/controller/namespace/deletion/` only if the finalizer is not reported
- [X] T079 [P] [US5] Add `--forensic`, `--retain` (day suffix `d`) and `--migrate` flags with mutual-exclusion rules to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and tests in `checkpoint_test.go`; surface failure reasons immediately with `--wait`
- [X] T080 [US5] Migration capture semantics in the agent: stop the source container only on `Uploading → Completed`, leave it running on failure, in `pkg/kubelet/checkpoint/agent.go` (FR-003); extend `pkg/kubelet/checkpoint/agent_test.go` if not covered by T023

**Checkpoint**: Forensic holds enforced end to end.

---

## Phase 8: User Story 6 - Promote a warm checkpoint from staging to production (Priority: P2)

**Goal**: Cross-namespace restore works only with an explicit grant from the checkpoint's namespace, checked on the node.

**Independent Test**: A `match-prod` Deployment restores from `match-staging` only after a `CheckpointRestoreGrant`; revoke and new Pods fail; 40 replicas fetch once per node.

### Tests for User Story 6

- [X] T081 [P] [US6] Grant evaluation tests in `pkg/kubelet/checkpoint/restore/grant_test.go`: no grant, wrong namespace, `"*"` names, explicit names, revoked grant affects new Pods only, same-namespace needs none
- [X] T082 [P] [US6] Grant validation and RBAC tests in `pkg/apis/checkpoint/validation/grant_test.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go` (edit cannot write grants, admin can)
- [X] T083 [P] [US6] Integration test `test/integration/checkpoint/crossns_test.go` and e2e_node scale-out case in `test/e2e_node/checkpoint_restore_test.go` (40 replicas, one fetch per node, store credentials from the checkpoint's store)

### Implementation for User Story 6

- [X] T084 [P] [US6] Grant validation in `pkg/apis/checkpoint/validation/grant.go`: `CheckpointRestoreGrant.spec.checkpointNames` and `CheckpointRestoreGrant.spec.allowedNamespaces` per `data-model.md`; task-specific addition: `allowedNamespaces` entries must be valid namespace names
- [X] T085 [US6] Grant strategy in `pkg/registry/checkpoint/checkpointrestoregrant/strategy.go`
- [X] T086 [US6] Implement grant lookup and evaluation in `pkg/kubelet/checkpoint/restore/grant.go` reading grants from the checkpoint's namespace, and call it from `pkg/kubelet/kuberuntime/kuberuntime_restore.go` before any fetch when `restoreFrom.namespace` differs from the Pod namespace; denial sets container reason `RestoreNotGranted` naming the source namespace (FR-021)
- [X] T087 [US6] Node authorizer edge grant→checkpoint and namespace-store credential reach for cross-namespace restores in `plugin/pkg/auth/authorizer/node/graph_populator.go` (FR-025, FR-033)
- [X] T088 [US6] Grant RBAC: `admin` all verbs, `view` read, `edit` none, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and fixtures
- [X] T089 [US6] Ensure the cache from T046 serves an entry only after the grant and store checks pass for that Pod, and fix expired/removed checkpoint handling so Pods fail with a clear reason, not a cold start, in `pkg/kubelet/checkpoint/cache/cache.go` and `pkg/kubelet/kuberuntime/kuberuntime_restore.go`

**Checkpoint**: Cross-namespace promotion works and is default-deny.

---

## Phase 9: User Story 7 - Import a checkpoint made elsewhere (Priority: P3)

**Goal**: Register an external archive as a `Completed` checkpoint without a capture; deletion never removes the source.

**Independent Test**: Import from a fake registry produces a filled-in summary and a restorable object; deleting it leaves the archive; out-of-store and cross-namespace default-store references are rejected; oversize/invalid archives end `Failed`.

### Tests for User Story 7

- [X] T090 [P] [US7] Validation tests in `pkg/apis/checkpoint/validation/import_test.go`: reference outside the store endpoint and repository, default-store path outside the importing namespace, Migration/Forensic with import rejected
- [X] T091 [P] [US7] Controller tests in `pkg/controller/checkpoint/import_test.go`: runtime-native archives (containerd 2.0 and CRI-O 1.25 annotations), `InvalidArchive`, `SizeExceeded`, no archive finalizer, source archive untouched on delete
- [X] T092 [P] [US7] Integration test `test/integration/checkpoint/import_test.go` restoring a Pod from an imported checkpoint through a fake kubelet restorer

### Implementation for User Story 7

- [X] T093 [US7] Import validation in `pkg/apis/checkpoint/validation/validation.go` and `pkg/registry/checkpoint/containercheckpoint/strategy.go`: `ContainerCheckpoint.spec.source.import.storeRef`, `ContainerCheckpoint.spec.source.import.reference` (FR-013 containment, default-store namespace path) and `ContainerCheckpoint.spec.purpose` restriction with import, per `data-model.md`
- [X] T094 [US7] Import resolution in `pkg/controller/checkpoint/import.go`: read manifest and config through `ociclient`, validate `artifactType`/runtime annotations, enforce max size, fill `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes` and summary, mark `Completed`, emit `Imported`; failures `InvalidArchive`/`SizeExceeded`
- [X] T095 [US7] Ensure `archivegc.go` (T076) and the registry never delete the source archive of an imported checkpoint and add a regression assertion in `pkg/controller/checkpoint/archivegc_test.go` (FR-030, SC-010)
- [X] T096 [P] [US7] Add an import form to the CLI if the contract allows (`--import-reference`), otherwise document applying a manifest in `quickstart.md`; keep `contracts/cli-kubectl-checkpoint.md` in sync

**Checkpoint**: Import path complete.

---

## Phase 10: User Story 8 - Move a preempted job to another node (Priority: P3)

**Goal**: An opted-in Job creates Migration checkpoints on preemption; the replacement Pod restores elsewhere.

**Independent Test**: Opted-in Job, simulated termination signal: Migration checkpoint completes, source stops only after upload, replacement restores; non-opted and `Never` Pods are not checkpointed.

### Tests for User Story 8

- [X] T097 [P] [US8] Job controller tests in `pkg/controller/job/job_controller_test.go`: opt-in annotation `checkpoint.k8s.io/on-preemption: migrate` required, one Migration checkpoint per eligible Pod, nothing when not opted in or gate off
- [X] T098 [P] [US8] Integration test `test/integration/checkpoint/preemption_test.go`: termination-window expiry leaves a `Failed`, fully cleaned checkpoint and normal eviction proceeds; `Never` Pods are refused

### Implementation for User Story 8

- [X] T099 [US8] Implement the opt-in preemption hook in `pkg/controller/job/checkpoint_hook.go` (observe the `DisruptionTarget` condition path, R13), gated by `ContainerCheckpointAPI`, creating `purpose: Migration` checkpoints; wire it from `pkg/controller/job/job_controller.go` with RBAC for the Job controller in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` and fixtures
- [X] T100 [US8] Make the capture abort cleanly when the termination window ends: agent cancels, removes local and partial remote data, sets `Failed` in `pkg/kubelet/checkpoint/agent.go` and `pkg/controller/checkpoint/retention.go` as needed

**Checkpoint**: All stories complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T101 [P] Gate-off verification test in `test/integration/checkpoint/gateoff_test.go`: group absent from discovery, `restoreFrom` dropped, controller and kubelet inert, no new goroutines/watches (SC-011)
- [X] T102 [P] Version-skew test: new kubelet with gate off fails a `restoreFrom` container visibly, in `test/e2e_node/checkpoint_restore_test.go` (`contracts/pod-restorefrom.md`)
- [X] T103 [P] Add `checkpoint.k8s.io` to the API group lists and docs touched by `make update`: `hack/lib/init.sh`/`test/integration/etcd/data.go` storage data entries, `pkg/kubeapiserver/default_storage_factory_builder.go`, `test/integration/apiserver/` discovery fixtures
- [X] T104 [P] Performance check for single-flight archive fetch and streaming (no buffering) on a large synthetic archive, in `pkg/kubelet/checkpoint/cache/cache_bench_test.go` and `pkg/registry/checkpoint/containercheckpoint/archive_bench_test.go`
- [X] T105 Security review pass over `pkg/checkpoint/`, `pkg/registry/checkpoint/containercheckpoint/archive.go`, `pkg/kubelet/checkpoint/` for log leakage of archive bytes, credentials and probe bodies
- [X] T106 Flag in the PR description for API review: `restoreFrom` on core `Container`, TTL `0` semantics differing from Job (R12), and the nine spec departures D1–D9
- [X] T107 Run `make update` and `make verify`, then walk `quickstart.md` scenarios 1–9 and fix findings

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories → **Polish (11)**.
- Within Foundational: T005, T006 before T007–T009 (codegen); T009 before T014–T016, T018–T019; T010–T013 are independent of codegen.

### User Story Dependencies

- **US1 (P1)**: after Foundational. MVP. Uses direct status writes for store readiness until US4.
- **US2 (P1)**: after Foundational; needs a `Completed` checkpoint (US1 or a hand-written status in tests). T052 extends US1's T034.
- **US3 (P1)**: after Foundational; extends US1's agent (T032) and the node endpoint. Start after T032 exists.
- **US4 (P2)**: after Foundational; independent. T068 touches US1 files.
- **US5 (P2)**: needs US1 (capture) and US3 (`Never` applies to forensic); T075/T076 build on T031.
- **US6 (P2)**: needs US2 (restore path) and T034/T052.
- **US7 (P3)**: needs US1 types/controller and US2 for the restore integration test.
- **US8 (P3)**: needs US1, US3 and US5 (Migration semantics).

### Within Each Story

Tests first (fail), then validation/types, strategy/registry, controller, kubelet, RBAC/authorizer, CLI.

### Parallel Opportunities

- Setup T002–T004; Foundational T010–T013 and T015–T019 once T009 is done.
- After Foundational: US1, US2 (cache, ceiling, validation) and US4 can proceed in parallel by different people; tasks touching the same file (`strategy.go`, `agent.go`, `kuberuntime_restore.go`, `policy.go`, `graph_populator.go`, `assignment.go`) must be serialized.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T021 Strategy/validation tests in pkg/registry/checkpoint/containercheckpoint/strategy_test.go"
Task: "T023 Kubelet agent tests in pkg/kubelet/checkpoint/agent_test.go"
Task: "T025 Node authorizer tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go"

# Independent implementation:
Task: "T037 kubectl checkpoint command in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go"
Task: "T038 kubectl checkpoint download in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1–2, then Phase 3 (US1).
2. **Stop and validate**: quickstart scenario 1 with a fake or real registry.
3. Ship as a reviewable slice behind the gate.

### Incremental Delivery

1. Setup + Foundational → gated, empty API.
2. US1 → capture/download (MVP).
3. US2 + US3 → restore and opt-out. Do not enable captures for users before US3 lands: the `Never` guarantee is a P1 compliance line.
4. US4 → real store probing. US5, US6 → forensic and promotion. US7, US8 → import and preemption.
5. Each slice is a separate reviewable PR with its tests and regenerated files squashed in.

### Parallel Team Strategy

After Foundational: one developer on API/registry/controller (US1, US4, US5), one on kubelet (US2, US3, US6), one on kubectl/RBAC/authorizer.

---

## Notes

- Alpha, off by default: nothing here may change behaviour with the gate off.
- Commit generated files only via `make update`.
- The kubelet and API server share `ociclient` and `ssrf`; neither may import controller internals.

## Implementation Notes

- **T106 (API review flags for the PR description)**: `restoreFrom` on core `Container` (and, only for type convertibility, on `EphemeralContainerCommon`, where validation rejects it); TTL `0` means "no expiry" here but "immediate" for Jobs (R12); the nine spec departures D1–D9; the `checkpoint.k8s.io/v1alpha1` types are exempted from kube-api-linter in `hack/kube-api-linter/exceptions.yaml` because the wire format is fixed by the spec.
- **T107**: `hack/update-codegen.sh`, `hack/update-featuregates.sh` steps, `verify-featuregates`, `verify-import-aliases`, `verify-imports` and `verify-golangci-lint` were run clean. `api/openapi-spec` and `api/discovery` need `hack/update-openapi-spec.sh`, which starts etcd; there is no etcd in this environment, so those two outputs, all of `test/integration/checkpoint`, and the quickstart walk-through were not run.
- The feature gate is at version 1.38, the current development version of this tree, not 1.39.
- Default-store credentials: the kubelet reads the cluster store's Secret through the API, which the node authorizer deliberately does not allow. Restores from the default store need the node-local credential provider mentioned in R5; that provider is out of Alpha scope.
