---

description: "Task list for Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing) and research.md R15 call for unit, integration and node e2e tests. Only non-trivial tests are listed; no coverage-only tests.

**Organization**: Grouped by user story (spec.md priorities). Phasing in plan.md maps to the story phases below.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US8 from spec.md
- All paths are relative to the repository root

## Repository rules (apply to every task)

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, or `api/` outputs. Run `make update` after type/config changes (tasks say "regenerate").
- Do not touch `go.mod`/`go.work`; do not run `go mod tidy`. No new dependency is planned (research R5).
- `staging/src/k8s.io/*` must never import `k8s.io/kubernetes`.
- Data-model citations use the form `data-model.md` `Entity.field`. Constraints are defined there and not restated here.

## Path Conventions

Kubernetes monorepo layout per plan.md "Source Code": wire types in `staging/src/k8s.io/api/checkpoint/v1alpha1`, internals in `pkg/apis/checkpoint`, REST in `pkg/registry/checkpoint`, controller in `pkg/controller/checkpoint`, node logic in `pkg/kubelet/checkpoint`, CLI in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, API group skeleton, shared libraries

- [X] T001 Add feature gate `ContainerCheckpointRestore` (Alpha, 1.39, default false, dependent on `ContainerCheckpoint`) in `pkg/features/kube_features.go` and its versioned entry in `test/featuregates_linter/test_data/versioned_feature_list.yaml` (research R1)
- [X] T002 [P] Create wire API package skeleton `staging/src/k8s.io/api/checkpoint/v1alpha1/` (`doc.go`, `register.go`) and internal package skeleton `pkg/apis/checkpoint/` (`doc.go`, `register.go`, `install/install.go`) mirroring `pkg/apis/lifecycle`
- [X] T003 [P] Create package skeletons with `doc.go` for `pkg/util/registryclient/`, `pkg/controller/checkpoint/`, `pkg/kubelet/checkpoint/`, `plugin/pkg/admission/checkpointpolicy/`, `plugin/pkg/admission/checkpointhold/`, `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`, `test/integration/checkpoint/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, validation, storage, RBAC and node authorization that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Define wire types `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` (+ lists) in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` per `data-model.md` `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompleted`, `ContainerCheckpoint.spec.retainUntil`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.archive`, `ContainerCheckpoint.status.summary`, `ContainerCheckpoint.status.conditions`, `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef`, `CheckpointStore.spec.caBundle`, `CheckpointStore.spec.default`; include enum constants and `+enum`/`+listType` markers
- [X] T005 [P] Define matching internal types in `pkg/apis/checkpoint/types.go` (same fields as T004)
- [X] T006 Add `Container.restoreFrom` (`name`, optional `namespace`) to `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go` per `data-model.md` `Container.restoreFrom`, with alpha feature-gate markers
- [X] T007 Defaults in `pkg/apis/checkpoint/v1alpha1/defaults.go` for `data-model.md` `ContainerCheckpoint.spec.purpose`, and install registration in `pkg/apis/checkpoint/install/install.go`; register the group in `pkg/api/legacyscheme` consumers (`pkg/controlplane/apiserver` scheme install list, `cmd/kube-apiserver` test scheme where other groups appear)
- [X] T008 Regenerate (`make update`) deepcopy, conversion, defaults, protobuf, openapi, applyconfigurations, clientset, informers, listers, `api/api-rules`, and discovery/openapi spec outputs; commit generated diffs unmodified
- [X] T009 Validation for `ContainerCheckpoint` in `pkg/apis/checkpoint/validation/validation.go` implementing the rules and immutability in `data-model.md` `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.import.reference`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompleted`, `ContainerCheckpoint.spec.retainUntil` (create and update; status via `/status` only)
- [X] T010 [P] Validation for stores in `pkg/apis/checkpoint/validation/store_validation.go` per `data-model.md` `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.credentialsSecretRef`, `CheckpointStore.spec.caBundle`, `ClusterCheckpointStore`'s `spec.default` (`CheckpointStore.spec.default`: cluster only, at most one)
- [X] T011 [P] Validation tests (table-driven, incl. immutability and Forensic/TTL exclusivity) in `pkg/apis/checkpoint/validation/validation_test.go`
- [X] T012 Core Pod validation and gate-drop for `restoreFrom` per `data-model.md` `Container.restoreFrom` (reject on ephemeral containers; `dropDisabledFields` pattern) in `pkg/apis/core/validation/validation.go`, `pkg/api/pod/util.go`, plus v1 conversion hooks; tests in `pkg/api/pod/util_test.go` and `pkg/apis/core/validation/validation_test.go`
- [X] T013 Strategies and field selectors (`status.nodeName`, `spec.source.pod.podName` in `GetAttrs`) for `ContainerCheckpoint` in `pkg/registry/checkpoint/containercheckpoint/strategy.go`; stores strategies in `pkg/registry/checkpoint/checkpointstore/strategy.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`; status strategy blocks spec writes
- [X] T014 Storage (REST + status subresource) in `pkg/registry/checkpoint/{containercheckpoint,checkpointstore,clustercheckpointstore}/storage/storage.go`; `ClusterCheckpointStore` default-uniqueness check on create/update (`data-model.md` `CheckpointStore.spec.default`)
- [X] T015 REST storage provider `pkg/registry/checkpoint/rest/storage_checkpoint.go`, wire into `pkg/controlplane/instance.go` behind the gate, and map resources in `pkg/kubeapiserver/default_storage_factory_builder.go`; gate-off ⇒ group absent from discovery (FR-033)
- [X] T016 [P] API roundtrip/fuzz tests for the new group and `Container.restoreFrom` in `pkg/apis/checkpoint/fuzzer/fuzzer.go` and `pkg/api/testing/` (extend existing helpers)
- [X] T017 [P] Shared OCI client in `pkg/util/registryclient/client.go`: `/v2/` ping, Bearer token flow, streamed blob upload, manifest GET/PUT/HEAD, blob GET/DELETE, manifest DELETE, artifact manifest with media type `application/vnd.kubernetes.checkpoint.archive.v1.tar` (research R5); digest = sha256 of blob
- [X] T018 [P] SSRF-safe dialer in `pkg/util/registryclient/dialer.go`: `net.Dialer.Control` rejecting loopback, link-local, cloud-metadata, unspecified, multicast and operator CIDRs at connect time; `CheckRedirect` and token-realm validator reuse it; refusal message "address X is not permitted" with no body (FR-012, research R6)
- [X] T019 [P] Redaction helper in `pkg/util/registryclient/redact.go`: strip tokens, passwords, `Authorization`, `Set-Cookie`, truncate to 1 KiB after redaction (FR-014)
- [X] T020 Registry client tests against `httptest` servers (redirect to blocked IP, DNS rebinding via resolver stub, hostile token realm, over-cap upload abort, redaction) in `pkg/util/registryclient/client_test.go`, `dialer_test.go`, `redact_test.go`
- [X] T021 Node authorizer graph edges node→checkpoint (`status.nodeName`), pod→checkpoint (`restoreFrom`), checkpoint→store→secret in `plugin/pkg/auth/authorizer/node/graph_populator.go`, `graph.go`, `node_authorizer.go`; NodeRestriction rule limiting checkpoint status updates to own-node objects in `plugin/pkg/admission/noderestriction/admission.go` (FR-023, research R3); tests in the sibling `_test.go` files
- [X] T022 Bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: aggregate-to-view (read, no `archive`), aggregate-to-edit (all verbs, `containercheckpoints/archive` get, read stores), aggregate-to-admin (write namespaced stores), `checkpoint-responder` ClusterRole, `system:controller:checkpoint-controller` role, node role additions (FR-021/022); update `testdata/` fixtures via the repo's test update flag
- [X] T023 Skeleton of `checkpoint` controller registered in `cmd/kube-controller-manager/app/` (descriptor, `controllermanager.go` list, options in `cmd/kube-controller-manager/app/options/` and config `pkg/controller/checkpoint/config/` for `--checkpoint-store-probe-interval`, `--checkpoint-default-ttl`, `--checkpoint-default-forensic-retention`, `--checkpoint-max-archive-size`, `--checkpoint-store-allowed-cidrs`; research R13); regenerate config conversions
- [X] T024 [P] KubeletConfiguration additions `maxCheckpointArchiveSize`, `checkpointCacheSizeBytes`, `disableContainerRestore` in `pkg/kubelet/apis/config/types.go`, `staging/src/k8s.io/kubelet/config/v1beta1/types.go`, defaults and validation (`pkg/kubelet/apis/config/validation/`), then regenerate
- [X] T025 [P] Metrics definitions (alpha stability, `k8s.io/component-base/metrics`) in `pkg/kubelet/checkpoint/metrics/metrics.go` and `pkg/controller/checkpoint/metrics/metrics.go` for the names in contracts/kubelet-cri-restore.md (FR-035)

**Checkpoint**: API group served behind the gate, validated and RBAC-protected; shared registry client ready

---

## Phase 3: User Story 1 - Capture a container without node access (Priority: P1) 🎯 MVP

**Goal**: A namespace `edit` user creates a checkpoint; the assigned node captures, uploads to the default store and reports Completed; container keeps running.

**Independent Test**: As `edit`-only user create a checkpoint of a running container; reaches `Completed`, archive in default store, container still running, no node permission used (quickstart scenario 1).

### Tests for User Story 1

- [X] T026 [P] [US1] Controller unit tests (node assignment, per-container serialization order by creationTimestamp then name, Pod-missing/not-running/container-not-found failure reasons, no default store, over-cap) in `pkg/controller/checkpoint/checkpoint_controller_test.go`
- [X] T027 [P] [US1] Kubelet manager unit tests (phase transitions, local file removed on success and failure, size cap aborts upload and deletes partial blob, restart marks in-flight `KubeletRestarted`) in `pkg/kubelet/checkpoint/manager_test.go`
- [X] T028 [P] [US1] Integration test: apiserver + controller + in-process fake OCI registry, create/assign/complete flow with an edit-only user in `test/integration/checkpoint/capture_test.go` (fake registry helper in `test/integration/checkpoint/fakeregistry.go`)

### Implementation for User Story 1

- [X] T029 [US1] Checkpoint controller sync in `pkg/controller/checkpoint/checkpoint_controller.go`: resolve Pod, set `status.nodeName` and `status.phase=Pending` (`data-model.md` `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.phase`), enforce FR-006 queueing, fail with reasons in `data-model.md` `ContainerCheckpoint.status.conditions`
- [X] T030 [US1] Default-store resolution and per-namespace archive area (`<repository>/<namespace>/`) helper in `pkg/controller/checkpoint/store_resolver.go`, shared with kubelet via `pkg/util/registryclient` types; failure message when default missing (edge case)
- [X] T031 [US1] Kubelet checkpoint manager in `pkg/kubelet/checkpoint/manager.go`: field-selected informer on `status.nodeName`, one worker per container key, call existing `Kubelet.CheckpointContainer` path, stream upload with `maxCheckpointArchiveSize` cap, write `status.archive`, `status.summary`, `status.captureTime` (`data-model.md` `ContainerCheckpoint.status.archive`, `ContainerCheckpoint.status.summary`), `defer` remove local file, events `Captured`/`Uploaded`/`CaptureFailed`
- [X] T032 [US1] Scratch purge at startup and kubelet wiring in `pkg/kubelet/kubelet.go` (construct manager behind gate and `ContainerCheckpoint` gate; leave `/checkpoint` endpoint handler in `pkg/kubelet/server/server.go` untouched, FR-024)
- [X] T033 [P] [US1] Kubelet reads `maxCheckpointArchiveSize` (T024) and emits capture metrics (`checkpoint_captures_total`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_size_bytes`) in `pkg/kubelet/checkpoint/metrics_hooks.go`
- [X] T034 [US1] Add `kubectl checkpoint POD [-c] [--store|--cluster-store] [--ttl] [--wait]` command in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`; register in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`; name `<pod>-<container>-<suffix>`; command tests in `checkpoint_test.go` (contracts/kubectl-checkpoint.md)
- [X] T035 [US1] Retention via TTL in `pkg/controller/checkpoint/ttl.go`: delete non-Forensic checkpoints after `ttlSecondsAfterCompleted` (default from KCM config; FR-025) with tests in `pkg/controller/checkpoint/ttl_test.go`
- [X] T036 [US1] Archive deletion finalizer `checkpoint.k8s.io/archive` (added when `data-model.md` `ContainerCheckpoint.status.archive` `createdByCluster` is true), delete blob+manifest, `ArchiveDeleted` event, retry and visible reason on failure, never delete when `createdByCluster=false` (FR-027, SC-009) in `pkg/controller/checkpoint/archive_gc.go` with `archive_gc_test.go`

**Checkpoint**: US1 independently functional (MVP)

---

## Phase 4: User Story 3 - Opt-out workloads are never captured (Priority: P1)

**Goal**: `checkpoint.k8s.io/policy: Never` blocks every purpose and requester with `PolicyNever`; nothing written.

**Independent Test**: Request Diagnostic, Forensic and Migration checkpoints of an opted-out Pod; all fail `PolicyNever`; no store or node directory writes (quickstart scenario 2).

*(Ordered before US2 per plan.md Phasing; both are P1 and independent.)*

### Tests for User Story 3

- [X] T037 [P] [US3] Controller pre-check unit tests (all purposes, annotation values other than `Never` are no restriction, annotation added after create but before capture) in `pkg/controller/checkpoint/policy_test.go`
- [X] T038 [P] [US3] Kubelet capture-start test: live Pod re-read, `Failed/PolicyNever`, zero bytes written, no file in checkpoints dir in `pkg/kubelet/checkpoint/policy_test.go`

### Implementation for User Story 3

- [X] T039 [US3] Controller pre-check of the annotation before node assignment in `pkg/controller/checkpoint/policy.go` (reason `PolicyNever`, `data-model.md` `ContainerCheckpoint.status.conditions`)
- [X] T040 [US3] Kubelet check against live Pod from the Pod manager at capture start, before `CheckpointContainer` and any upload, in `pkg/kubelet/checkpoint/policy.go` (FR-004); wire into `manager.go` ahead of step 3 of contracts/kubelet-cri-restore.md
- [X] T041 [US3] Integration test covering Diagnostic/Forensic/Migration × responder/owner/controller identities in `test/integration/checkpoint/policy_test.go`

**Checkpoint**: US1 + US3 hold; SC-004 verifiable

---

## Phase 5: User Story 2 - Restore a checkpoint into a new Pod, including across namespaces (Priority: P1)

**Goal**: Containers with `restoreFrom` start from a Completed checkpoint; cross-namespace needs `restore` authorization; settings must match admitted spec.

**Independent Test**: Deployment template referencing a Completed checkpoint; all replicas start from it; missing/not-ready shows `CheckpointNotReady` (quickstart scenario 3).

### Tests for User Story 2

- [X] T042 [P] [US2] Admission unit tests for `CheckpointRestore` (SAR for request user, Pod and every Pod-template workload kind, create and update when `restoreFrom` added/changed, controller-identity check, same-namespace no check, Forensic reference rejected, gate off no-op) in `plugin/pkg/admission/checkpointpolicy/admission_test.go`
- [X] T043 [P] [US2] `ArchiveSettings` comparison tests with crafted archives (extra capability, privileged, extra mount, different user/groups, seccomp/AppArmor, unreadable metadata fails closed) in `pkg/kubelet/checkpoint/settings_test.go` (SC-007)
- [X] T044 [P] [US2] Kubelet restore tests (not found/not Completed ⇒ `CheckpointNotReady`, Forensic ⇒ `RestoreFailed`, `disableContainerRestore`, digest mismatch, cache LRU and pinning, runtime error surfaces as `RestoreFailed`, no cold-start fallback, env/token from Pod spec only) in `pkg/kubelet/checkpoint/restore_test.go` and `pkg/kubelet/kuberuntime/kuberuntime_container_test.go`

### Implementation for User Story 2

- [X] T045 [US2] Admission plugin `CheckpointRestore` in `plugin/pkg/admission/checkpointpolicy/admission.go` (research R7); register in `pkg/kubeapiserver/options/plugins.go`, `cmd/kube-apiserver/app/options/` ordering lists; no-op with gate off
- [X] T046 [US2] Virtual verb `restore` on `containercheckpoints`: ensure it is in no default role, and covered by authorizer tests in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`
- [X] T047 [P] [US2] Node-local archive cache in `pkg/kubelet/checkpoint/cache.go`: `<root>/checkpoint-cache/<sha256>`, verify digest, LRU bounded by `checkpointCacheSizeBytes`, pin entries in use
- [X] T048 [P] [US2] `ArchiveSettings` reader (per-runtime parsing behind a small interface; `config.dump`/`spec.dump`) and comparer producing one message line per differing setting in `pkg/kubelet/checkpoint/settings.go` (FR-017, research R4)
- [X] T049 [US2] Restore preparation in `pkg/kubelet/checkpoint/restore.go`: resolve checkpoint through informer, validate phase/purpose, pull into cache, build `ContainerConfig` solely from the admitted Pod spec (FR-018), compare settings, return image-as-local-path (contracts/kubelet-cri-restore.md steps 1–3)
- [X] T050 [US2] Container start path in `pkg/kubelet/kuberuntime/kuberuntime_container.go` and `pkg/kubelet/kuberuntime/kuberuntime_manager.go`: when `restoreFrom` set, call restore preparation, `CreateContainer` with local archive reference, waiting reason `CheckpointNotReady`, failure reason `RestoreFailed`, events `Restored`/`RestoreFailed`; `pkg/kubelet/kubelet.go` wiring and `restores_total`/`restore_duration` metrics
- [X] T051 [US2] Pod-level gate-drop and workload-template acceptance of `restoreFrom` for Deployment/StatefulSet/Job in their strategies' gate-drop helpers (`pkg/registry/apps/*/strategy.go`, `pkg/registry/batch/job/strategy.go`) using the shared helper from T012
- [X] T052 [US2] Integration test (cross-namespace deny/allow, Deployment template, missing checkpoint Pod status) in `test/integration/checkpoint/restore_test.go`

**Checkpoint**: P1 stories complete

---

## Phase 6: User Story 4 - Forensic capture and retention for security responders (Priority: P2)

**Goal**: Responders capture forensically with a hold that cannot be bypassed; released after retain-until.

**Independent Test**: As responder-only user create Forensic checkpoint; deletion, finalizer removal, retention shortening all denied; extension accepted; download works (quickstart scenario 4).

### Tests for User Story 4

- [X] T053 [P] [US4] Strategy/storage tests (DELETE returns 403 `ForensicHoldActive`, including namespace-controller deletes, shorten/remove denied, extend allowed, TTL change allowed, spec edit denied) in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go` and `storage/storage_test.go`
- [X] T054 [P] [US4] Admission unit tests for `CheckpointHold` and `CheckpointMigration` (controller-identity-only finalizer removal; Migration SAR `delete` on Pod; Migration by workload controller allowed) in `plugin/pkg/admission/checkpointhold/admission_test.go`
- [X] T055 [P] [US4] Controller tests (hold released within one reconcile after `retainUntil`; TTL never applies to Forensic; namespace deletion waits) in `pkg/controller/checkpoint/hold_test.go`
- [X] T056 [P] [US4] Integration test as `checkpoint-responder` in `test/integration/checkpoint/forensic_test.go`, including no node-level permission and Forensic restore refused at Pod admission

### Implementation for User Story 4

- [X] T057 [US4] Defaulting at create for Forensic: `retainUntil` = start + configured retention, finalizer `checkpoint.k8s.io/forensic-hold` (`data-model.md` `ContainerCheckpoint.spec.retainUntil`, `ContainerCheckpoint.spec.purpose`) in `pkg/registry/checkpoint/containercheckpoint/strategy.go`
- [X] T058 [US4] `BeforeDelete` hold check against server time and `ForensicHoldActive` surfaced for namespace deletion in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go` (FR-026, research R8)
- [X] T059 [US4] Admission plugins `CheckpointHold` (`plugin/pkg/admission/checkpointhold/admission.go`) and `CheckpointMigration` (`plugin/pkg/admission/checkpointhold/migration.go`); register in `pkg/kubeapiserver/options/plugins.go`
- [X] T060 [US4] Controller hold release and `ForensicHold` condition in `pkg/controller/checkpoint/hold.go`; mirror to `status.retentionHeldUntil` once capture time is known (`data-model.md` `ContainerCheckpoint.status.retentionHeldUntil`)
- [X] T061 [US4] Migration capture behavior in kubelet: stop container via existing kill path only after upload success, in `pkg/kubelet/checkpoint/migrate.go` with tests in `migrate_test.go` (FR-003)
- [X] T062 [US4] `kubectl checkpoint POD --forensic [--retain 400d]` and `--migrate` flags (mutually exclusive; `d` suffix parsing; `--wait` default for forensic, non-zero exit on Failed with condition message) in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, tests in `checkpoint_test.go`

**Checkpoint**: SC-005 verifiable

---

## Phase 7: User Story 5 - Bring your own registry with self-service diagnosis (Priority: P2)

**Goal**: Namespaced and cluster stores with a `Ready` condition whose message names the cause.

**Independent Test**: Stores with wrong password, SSO login page, proxy error, correct config show distinguishable `Ready` messages (quickstart scenario 5).

### Tests for User Story 5

- [X] T063 [P] [US5] Prober unit tests (401 bad creds, HTML SSO body, 502 proxy, token realm to blocked IP, redirect to metadata IP, 10s timeout, body excerpt ≤1 KiB and redacted, no body for refused address) in `pkg/controller/checkpoint/store_controller_test.go`
- [X] T064 [P] [US5] Integration test: store creation, probe within 2 minutes, second default rejected, store deleted with pending operations in `test/integration/checkpoint/store_test.go`

### Implementation for User Story 5

- [X] T065 [US5] Store controller in `pkg/controller/checkpoint/store_controller.go`: probe on create and every interval, ping + token flow + push check (start/cancel upload session), read Secret of type `kubernetes.io/dockerconfigjson` or `basic-auth` per `data-model.md` `CheckpointStore.spec.credentialsSecretRef` (namespaced: same namespace; cluster: namespace required), apply `data-model.md` `CheckpointStore.spec.caBundle`; write `Ready` and `status.lastProbeTime`; `checkpoint_store_probes_total`
- [X] T066 [US5] Message composition (failing URL, HTTP status, redacted ≤1 KiB excerpt) in `pkg/controller/checkpoint/store_messages.go` (FR-014)
- [X] T067 [US5] Pending checkpoints fail with `StoreNotFound`/`StoreNotReady` when store deleted or not Ready, archive-deletion retried and surfaced until store is back, in `pkg/controller/checkpoint/checkpoint_controller.go` and `archive_gc.go`
- [X] T068 [P] [US5] `kubectl` store output: printer columns for `Ready` on stores and checkpoints via `+printer` columns in `pkg/printers/internalversion/printers.go` with tests

**Checkpoint**: SC-006 verifiable

---

## Phase 8: User Story 6 - Import a checkpoint produced elsewhere (Priority: P2)

**Goal**: Register an existing archive from a store as a Completed checkpoint without capture.

**Independent Test**: Push a runtime-produced checkpoint image, create an import checkpoint, Completed with archive+summary, restorable; delete leaves artifact (quickstart scenario 6).

### Tests for User Story 6

- [X] T069 [P] [US6] Import tests (runtime-produced `org.criu.checkpoint.*` manifests accepted, non-checkpoint artifacts rejected `NotACheckpointArtifact`, over-cap `ArchiveTooLarge`, reference outside repository scope refused, default-store cross-namespace path refused, `Forensic` import rejected, deleting never removes artifact, two imports independent) in `pkg/controller/checkpoint/import_test.go`
- [X] T070 [P] [US6] Integration test including restore from an imported checkpoint in `test/integration/checkpoint/import_test.go`

### Implementation for User Story 6

- [X] T071 [US6] Import path in `pkg/controller/checkpoint/import.go`: resolve `data-model.md` `ContainerCheckpoint.spec.source.import.reference` inside the store repository scope (FR-010/011), read manifest, recognise artifact type or checkpoint annotation, enforce max size, fill `status.archive` with `createdByCluster=false` (`data-model.md` `ContainerCheckpoint.status.archive`) and `status.summary`, set `Completed`, event `Imported`
- [X] T072 [US6] Validation extension: Forensic import rejected, `purpose` allowed values for import (`data-model.md` `ContainerCheckpoint.spec.purpose`) in `pkg/apis/checkpoint/validation/validation.go` with tests in `validation_test.go`
- [X] T073 [US6] Verify finalizer `checkpoint.k8s.io/archive` is not added for imports (`createdByCluster=false`) in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `archive_gc.go`

**Checkpoint**: SC-008 (import side) and SC-009 (import deletion) verifiable

---

## Phase 9: User Story 7 - Download an archive through the API (Priority: P3)

**Goal**: Stream a Completed checkpoint's archive via `archive` subresource; CLI verifies digest.

**Independent Test**: `kubectl checkpoint download` as `edit` verifies digest; `view` forbidden; truncated stream fails with no output file (quickstart scenario 7).

### Tests for User Story 7

- [X] T074 [P] [US7] Subresource tests (200 with `Docker-Content-Digest`, 409 not Completed, 403 view, 404, streaming without buffering, SSRF dialer used, default-store pull credential never returned to the client) in `pkg/registry/checkpoint/containercheckpoint/storage/archive_test.go`
- [X] T075 [P] [US7] CLI download tests (digest match, mismatch, interrupted stream deletes temp file and names expected/actual digest, rename only on success) in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go`

### Implementation for User Story 7

- [X] T076 [US7] `archive` subresource REST in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` (GET, `application/x-tar`, streamed, `Content-Length` when known); register in T015's provider; audit at Metadata level (research R10)
- [X] T077 [US7] Apiserver credential sources: operator pull credential file flag for the default store in `cmd/kube-apiserver/app/options/` and a restricted Secret reader for namespaced stores in `pkg/registry/checkpoint/containercheckpoint/storage/credentials.go`; SSRF dialer from T018 and `--checkpoint-store-allowed-cidrs`
- [X] T078 [US7] `kubectl checkpoint download NAME [-o FILE]` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go` (temp file in target dir, on-the-fly sha256, compare to header and `status.archive.digest`; FR-030)
- [X] T079 [US7] Integration test for RBAC (`view` forbidden, `edit` and responder allowed) and digest header in `test/integration/checkpoint/download_test.go` (SC-010)

**Checkpoint**: SC-010 verifiable

---

## Phase 10: User Story 8 - Migrate a preempted Job (Priority: P3)

**Goal**: Opt-in Job preemption creates a Migration checkpoint; replacement Pod restores elsewhere.

**Independent Test**: Opted-in Job, simulated node termination ⇒ Migration checkpoint Completed, container stopped after upload, replacement restores (quickstart scenario 8).

### Tests for User Story 8

- [X] T080 [P] [US8] Job controller tests (off unless `checkpoint.k8s.io/on-preemption: Migrate`; honors `checkpoint.k8s.io/policy: Never` first; created checkpoint owned by the Job; only on `DisruptionTarget` node termination; no duplicate checkpoints) in `pkg/controller/job/job_controller_test.go`

### Implementation for User Story 8

- [X] T081 [US8] Preemption hook in `pkg/controller/job/checkpoint_preemption.go`, called from `pkg/controller/job/job_controller.go`, behind the gate (research R12, FR-032); Job controller RBAC create on `containercheckpoints` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`
- [X] T082 [US8] Migration restore hand-off: replacement Pod template carries `restoreFrom` of the Migration checkpoint (documented annotation flow; no new API) and integration test in `test/integration/checkpoint/migration_test.go` **Note:** No Job-controller code sets `restoreFrom`; the hand-off is the documented manual flow (the Migration checkpoint is named `<pod>-<container>-preempt`, and the replacement template references it). The integration test checks that a Pod can restore from the Completed Migration checkpoint.

**Checkpoint**: all stories complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T083 [P] Node e2e tests tagged `[Feature:ContainerCheckpointRestore] [NodeAlphaFeature]` (capture, restore, forensic, import, `PolicyNever`, crafted-archive refusal) in `test/e2e_node/checkpoint_restore_test.go`
- [X] T084 [P] Gate-off conformance test (SC-011, FR-033): group absent from discovery, `restoreFrom` dropped/rejected, `/checkpoint` kubelet endpoint unchanged, plugins no-op in `test/integration/checkpoint/gate_off_test.go`
- [X] T085 [P] Audit policy and docs: add new resources and `archive` subresource to the example audit policy under `cluster/gce/gci/configure-helper.sh` audit section and `staging/src/k8s.io/apiserver/pkg/audit/` docs where examples live (FR-035)
- [X] T086 [P] Kubelet `/metrics` and KCM metrics stability list update in `test/instrumentation/testdata/` (via the repo's stability update target) 
- [X] T087 Run `make update` and confirm a second run produces no diff; run `make verify` (generated files, boilerplate, API rules, feature-gate lint)
- [X] T088 Run unit and integration commands from `quickstart.md` (`make test WHAT=...`, `make test-integration WHAT=./test/integration/checkpoint`) and walk quickstart scenarios 1–9 on a local cluster; record any gaps **Note:** Unit and integration suites ran (etcd from `hack/install-etcd.sh`). Quickstart scenarios 1–9 were not walked on a local cluster: this environment has no CRIU-capable container runtime. Capture, restore and migration against a real runtime are covered only by the node e2e test, which was compiled but not run.
- [X] T089 Security review pass over SSRF dialer, redaction, credential handling in apiserver download and node authorizer edges (FR-012, FR-023, FR-029); fix findings in the files touched above **Note:** Reviewed the dialer (added Alibaba/Oracle metadata IPs to the deny list), redaction, the archive subresource (registry bodies and pull credentials never reach the client) and the node authorizer edges.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)** → **Foundational (Phase 2)** → user stories → **Polish (Phase 11)**.
- Within Phase 2: T004→T005→T006→T007→T008 (generation) → T009–T015; T017–T019 are independent of the API types and may run any time after T003; T021/T022 need T008; T023 needs T008; T024/T025 need only T003.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. MVP.
- **US3 (P1)**: after Phase 2; hooks into US1's controller/manager files (T029, T031), so land after US1 or coordinate on those files.
- **US2 (P1)**: after Phase 2; needs a Completed checkpoint, so test against US1 or a seeded object. Independent code paths otherwise.
- **US4 (P2)**: after Phase 2; T061 depends on T031.
- **US5 (P2)**: after Phase 2; T067 touches US1 files (T029, T036).
- **US6 (P2)**: after Phase 2; needs T065 for store credential handling and US2 for the restore half of T070.
- **US7 (P3)**: after Phase 2 and T017/T018; kubectl download after T034 only for shared package setup.
- **US8 (P3)**: needs US1, US4 (T061) and US2.

### Within Each Story

Tests first (expected to fail), then controller/registry, kubelet, CLI, integration.

### Parallel Opportunities

- T002/T003; T005 with T004 once the shape is agreed; T010/T011; T016–T020; T024/T025.
- Per story, all `[P]` test tasks together; T047/T048 together in US2.
- After Phase 2, US1, US2, US4–US7 can be staffed in parallel (note shared-file coordination above).

## Parallel Example: User Story 2

```bash
Task: "Admission unit tests for CheckpointRestore in plugin/pkg/admission/checkpointpolicy/admission_test.go"
Task: "ArchiveSettings comparison tests in pkg/kubelet/checkpoint/settings_test.go"
Task: "Kubelet restore tests in pkg/kubelet/checkpoint/restore_test.go"
Task: "Node-local archive cache in pkg/kubelet/checkpoint/cache.go"
Task: "ArchiveSettings reader and comparer in pkg/kubelet/checkpoint/settings.go"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2.
2. Phase 3 (US1); stop and validate with quickstart scenario 1.
3. Add US3 immediately (hard compliance line) before exposing the feature to anyone.

### Incremental Delivery

US1 → US3 → US2 (P1 complete) → US4 → US5 → US6 (P2) → US7 → US8 (P3) → Polish. Each slice is a separately reviewable change per plan.md Phasing; run `make update` and `make verify` per slice.

## Notes

- Alpha gate `ContainerCheckpointRestore` guards every code path; verify gate-off behavior in each slice.
- The kubelet `/checkpoint` endpoint stays unchanged (FR-024).
- Commit per task or logical group; no `@mentions` or issue-closing keywords in commit messages.
