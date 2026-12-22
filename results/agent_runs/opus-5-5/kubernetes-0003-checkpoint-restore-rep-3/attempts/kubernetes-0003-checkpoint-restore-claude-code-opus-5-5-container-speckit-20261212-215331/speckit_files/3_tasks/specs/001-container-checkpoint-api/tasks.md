---

description: "Task list for Container Checkpoint & Restore API (checkpoint.k8s.io/v1alpha1)"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-api/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not demand TDD, but plan.md (gate G6, Testing) and research.md R20 name specific
security-invariant tests (RBAC matrix, forensic tamper, SSRF, privilege ceiling, `Never`), and `AGENTS.md` requires
relevant tests. Trivial coverage-only tests are deliberately omitted. *(Decision made without a reviewer: tests are
written alongside each story, not strictly test-first.)*

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Field citations**: `data-model.md Entity.field` (e.g. `data-model.md ContainerCheckpoint.spec.purpose`) points at
the canonical constraint in [data-model.md](./data-model.md). Constraints are not restated here unless a task narrows
them. Error texts come from [contracts/rest-and-admission.md](./contracts/rest-and-admission.md) (rule IDs A1–A19).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Kubernetes monorepo (plan.md "Project Structure"): external types and kubectl in `staging/src/k8s.io/`, everything
used only by k/k binaries in `pkg/`, `plugin/`, `cmd/`; tests in `test/integration/`, `test/e2e/`, `test/e2e_node/`.
Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`. Generated files
(`zz_generated.*`, `generated.pb.go`, clients, applyconfigs, OpenAPI) are produced only by `make update`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, dependency and group registration that every later task builds on

- [ ] T001 Add the `ContainerCheckpointAPI` feature gate (Alpha, default false, since 1.39) and its dependency on `ContainerCheckpoint` in the gate-dependency map in pkg/features/kube_features.go (research R2); regenerate test/compatibility_lifecycle/reference/versioned_feature_list.yaml with `make update`
- [ ] T002 Make `github.com/opencontainers/image-spec` a direct dependency using `hack/pin-dependency.sh` followed by `hack/update-vendor.sh` (go.mod, go.sum, vendor/; research R5) — never `go mod tidy`
- [ ] T003 [P] Add `checkpoint.k8s.io/v1alpha1` to the API group/version list in hack/lib/init.sh (research R1)
- [ ] T004 [P] Create package skeletons with `doc.go` (boilerplate header, package comment explaining why the package exists) in pkg/checkpoint/egress/doc.go, pkg/checkpoint/registry/doc.go, pkg/checkpoint/archive/doc.go, pkg/controller/checkpoint/capture/doc.go, pkg/controller/checkpoint/store/doc.go, pkg/kubelet/checkpoint/doc.go, pkg/kubelet/checkpoint/restorepolicy/doc.go, plugin/pkg/admission/checkpoint/doc.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API group (all four kinds), validation, storage, base RBAC, admission plugin skeleton, egress guard,
registry client, archive format, component config, capture-assignment authorization and the kubelet refactor
(plan.md delivery slice 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and generation

- [ ] T005 Define external types in staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go, register.go and types.go per contracts/checkpoint-v1alpha1-types.md, with `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, protobuf tags, `+enum` markers for data-model.md `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.archive.origin`, `ContainerCheckpoint.spec.storeRef` (kind), `+union` on data-model.md `ContainerCheckpoint.spec.source`, and `+listType=map`/`set` markers on data-model.md `ContainerCheckpoint.status.conditions`, `CheckpointStore.status.conditions`, `CheckpointShare.spec.checkpointNames`, `CheckpointShare.spec.consumerNamespaces`
- [ ] T006 Define internal types mirroring T005 in pkg/apis/checkpoint/doc.go, pkg/apis/checkpoint/register.go, pkg/apis/checkpoint/types.go and install the group in pkg/apis/checkpoint/install/install.go
- [ ] T007 Add v1alpha1 defaulting and registration in pkg/apis/checkpoint/v1alpha1/doc.go, register.go and defaults.go: default data-model.md `ContainerCheckpoint.spec.purpose` to `Diagnostic`; do not default data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` or `ContainerCheckpoint.spec.storeRef` (resolved by controller/admission because they depend on component config and cluster state)
- [ ] T008 Run `make update` to generate deepcopy, conversion, defaulters, protobuf, OpenAPI, clientsets, listers, informers and applyconfigurations (staging/src/k8s.io/client-go/kubernetes/typed/checkpoint/v1alpha1/ and siblings) and round-trip fixtures in staging/src/k8s.io/api/testdata/HEAD/; add the group to the round-trip test registry in pkg/api/testing/ if not picked up automatically

### Validation

- [ ] T009 Implement ContainerCheckpoint create/update/status validation in pkg/apis/checkpoint/validation/validation.go covering data-model.md `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.pod.name`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.import.reference` (digest-pinned format only; the store prefix check is admission, T102), `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.retainUntil` (presence rules by purpose here; extend-only is admission, T088), `ContainerCheckpoint.status.phase` (no regression, A19), `ContainerCheckpoint.status.reason`, `ContainerCheckpoint.status.message`; rule A7 (Forensic + import) and A8 (spec immutability except the two mutable fields)
- [ ] T010 Implement CheckpointStore and ClusterCheckpointStore validation in pkg/apis/checkpoint/validation/validation.go covering data-model.md `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef`, `CheckpointStore.spec.caBundle`, `CheckpointStore.spec.insecure`, and `ClusterCheckpointStore.spec.forensic` combined with `insecure` (rule A14); cross-object uniqueness of `default`/`forensic` is admission (T018)
- [ ] T011 Implement CheckpointShare validation in pkg/apis/checkpoint/validation/validation.go covering data-model.md `CheckpointShare.spec.checkpointNames`, `CheckpointShare.spec.checkpointSelector`, `CheckpointShare.spec.consumerNamespaces` (rule A15)
- [ ] T012 [P] Table-test T009–T011 in pkg/apis/checkpoint/validation/validation_test.go, one case per rule (A7, A8, A14, A15, A19) asserting the field path and message, plus valid-object cases for each kind

### Registry and API server wiring

- [ ] T013 [P] Implement ContainerCheckpoint strategy (spec/status split: status reset on create, spec preserved on status update; field selectors `metadata.name`, `metadata.namespace`, `spec.purpose`, `status.phase`, `status.nodeName` from data-model.md `ContainerCheckpoint.status.nodeName`; table convertor) in pkg/registry/checkpoint/containercheckpoint/strategy.go and REST + status storage in pkg/registry/checkpoint/containercheckpoint/storage/storage.go (short name `ckpt`)
- [ ] T014 [P] Implement CheckpointStore strategy and storage (with `status`, short name `ckptstore`) in pkg/registry/checkpoint/checkpointstore/strategy.go and pkg/registry/checkpoint/checkpointstore/storage/storage.go
- [ ] T015 [P] Implement ClusterCheckpointStore strategy and storage (cluster-scoped, `status`, short name `cckptstore`) in pkg/registry/checkpoint/clustercheckpointstore/strategy.go and pkg/registry/checkpoint/clustercheckpointstore/storage/storage.go
- [ ] T016 [P] Implement CheckpointShare strategy and storage (no status, short name `ckptshare`) in pkg/registry/checkpoint/checkpointshare/strategy.go and pkg/registry/checkpoint/checkpointshare/storage/storage.go
- [ ] T017 Add the REST storage provider in pkg/registry/checkpoint/rest/storage_checkpoint.go, served only when `ContainerCheckpointAPI` is enabled, and wire it in pkg/controlplane/instance.go and pkg/controlplane/apiserver/aggregator.go (group priority; alpha, disabled in default `--runtime-config`)
- [ ] T018 Create the `ContainerCheckpoint` admission plugin in plugin/pkg/admission/checkpoint/admission.go and register it (enabled by default, no-op when the gate is off) in pkg/kubeapiserver/options/plugins.go: rule A1/A2 (authorizer check for verb `capture` on `containercheckpointpurposes/<purpose>` per data-model.md §6 for create/update/delete), rule A3 and the non-forensic half of A5 for data-model.md `ContainerCheckpoint.spec.storeRef` (default store lookup via ClusterCheckpointStore lister), rule A12 for data-model.md `ClusterCheckpointStore.spec.default` and `ClusterCheckpointStore.spec.forensic`
- [ ] T019 [P] Add printer columns per contracts/checkpoint-v1alpha1-types.md "Resources served" in pkg/printers/internalversion/printers.go and their tests in pkg/printers/internalversion/printers_test.go
- [ ] T020 [P] Test strategies in pkg/registry/checkpoint/containercheckpoint/strategy_test.go: field selectors, spec untouched by status updates, status untouched by spec updates, phase-regression rejection
- [ ] T021 [P] Test the admission plugin in plugin/pkg/admission/checkpoint/admission_test.go for A1, A2, A3, A5 (non-forensic), A12, asserting exact messages from contracts/rest-and-admission.md

### Base RBAC

- [ ] T022 Add aggregated `view`/`edit`/`admin` rules and the `system:controller:checkpoint-controller` role exactly as in contracts/rbac.md, only when `ContainerCheckpointAPI` is enabled, in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and controller_policy.go; regenerate plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*.yaml via the policy tests (`view` must not get `containercheckpoints/archive`, spec decision 2)

### Shared libraries (egress, registry, archive)

- [ ] T023 [P] Implement the dial-time egress guard in pkg/checkpoint/egress/transport.go: `net.Dialer.Control` on resolved IPs, always-deny loopback/link-local/unspecified/multicast, operator denied/allowed CIDRs that can never re-allow loopback or link-local, `CheckRedirect` cap and https→http downgrade refusal, `Proxy: nil`, typed `DestinationNotAllowedError{Host}` (research R6; settings data-model.md §8 `--checkpoint-store-denied-cidrs`, `--checkpoint-store-allowed-cidrs`, `--checkpoint-store-max-redirects`)
- [ ] T024 [P] Implement the response-excerpt sanitizer in pkg/checkpoint/egress/excerpt.go: read ≤ 1 KiB, strip control characters, redact `Authorization`/bearer/token values, URL without query string (data-model.md `CheckpointStore.status.conditions`)
- [ ] T025 [P] Test the egress guard in pkg/checkpoint/egress/transport_test.go and excerpt_test.go: DNS-rebinding fake resolver, redirect to 169.254.169.254, IPv6 link-local and `fd00:ec2::254`, allowed CIDR cannot re-allow 127.0.0.1, redirect cap, downgrade refusal, excerpt never contains a token
- [ ] T026 Implement the minimal OCI distribution client in pkg/checkpoint/registry/client.go (ping, manifest GET/PUT/DELETE, streamed blob GET, blob HEAD), pkg/checkpoint/registry/auth.go (`WWW-Authenticate` Bearer/Basic exchange; realm URL goes through the egress guard; Basic only over TLS or insecure stores; credentials from `kubernetes.io/dockerconfigjson` or `kubernetes.io/basic-auth` Secrets via pkg/credentialprovider helpers) and pkg/checkpoint/registry/push.go (monolithic ≤ 512 MiB, chunked `PATCH` beyond, streaming SHA-256), always using the T023 transport and optional CA bundle (contracts/node-and-registry.md "Registry protocol")
- [ ] T027 [P] Test the registry client against an `httptest` fake registry in pkg/checkpoint/registry/client_test.go: token exchange, chunked upload, streamed download, 405 on delete, realm pointing at a blocked address returns `DestinationNotAllowedError`
- [ ] T028 [P] Implement the checkpoint-image format in pkg/checkpoint/archive/image.go (single-layer manifest with the annotations in data-model.md §5, config with `architecture`/`os`, repository/tag layout for default and namespace stores per research R4, reference formatting for data-model.md `ContainerCheckpoint.status.archive.reference`) and the streaming reader in pkg/checkpoint/archive/reader.go (extract only `config.dump` and `spec.dump`, stop once found; verify `checkpoint/` presence; verify layer digest)
- [ ] T029 [P] Test the archive package in pkg/checkpoint/archive/image_test.go and reader_test.go with small synthetic tars (missing `spec.dump`, digest mismatch, early stop)

### Component configuration

- [ ] T030 [P] Add kube-controller-manager config for the checkpoint controllers (data-model.md §8: `--checkpoint-store-probe-interval`, `--checkpoint-default-completion-ttl`, `--checkpoint-forensic-retention`, `--checkpoint-node-lost-timeout`, `--checkpoint-preemption-taint-keys`, egress CIDRs, max redirects) in pkg/controller/checkpoint/config/types.go, pkg/controller/checkpoint/config/v1alpha1/, staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go and flags in cmd/kube-controller-manager/app/options/checkpointcontroller.go; run `make update`
- [ ] T031 [P] Add kube-apiserver flags `--checkpoint-store-denied-cidrs`, `--checkpoint-store-allowed-cidrs`, `--checkpoint-store-max-redirects` (data-model.md §8) in pkg/controlplane/apiserver/options/options.go and pass them to the checkpoint REST storage provider
- [ ] T032 [P] Add kubelet config fields `containerCheckpointMaxArchiveSize`, `containerCheckpointStoreDeniedCIDRs`, `containerCheckpointStoreAllowedCIDRs`, max redirects (data-model.md §8) in pkg/kubelet/apis/config/types.go and staging/src/k8s.io/kubelet/config/v1beta1/types.go, with defaults in pkg/kubelet/apis/config/v1beta1/defaults.go and validation in pkg/kubelet/apis/config/validation/validation.go; run `make update`

### Capture-assignment authorization and kubelet refactor

- [ ] T033 Add the `containerCheckpoint` vertex and the `checkpoint → node` edge driven by data-model.md `ContainerCheckpoint.status.nodeName` in plugin/pkg/auth/authorizer/node/graph.go and graph_populator.go (ContainerCheckpoint informer, gated)
- [ ] T034 Authorize kubelets in plugin/pkg/auth/authorizer/node/node_authorizer.go: get `containercheckpoints` via graph; list/watch only with field selector `status.nodeName=<node>`; update/patch `containercheckpoints/status` only through the assignment edge (contracts/rbac.md "Node authorizer")
- [ ] T035 Reject kubelet writes that change data-model.md `ContainerCheckpoint.status.nodeName`, spec or metadata, or that target checkpoints not assigned to the node (rule A18) in plugin/pkg/admission/noderestriction/admission.go
- [ ] T036 [P] Test T033–T035 in plugin/pkg/auth/authorizer/node/node_authorizer_test.go and plugin/pkg/admission/noderestriction/admission_test.go (other node denied, list without field selector denied, nodeName change denied)
- [ ] T037 Refactor `Kubelet.CheckpointContainer` in pkg/kubelet/kubelet.go to take the output location as a parameter, and adapt the call site in pkg/kubelet/server/server.go to pass today's `checkpoints` directory and file name so the `nodes/checkpoint` endpoint stays byte-for-byte unchanged (FR-039, research R3)

**Checkpoint**: API group served behind the gate, objects can be created and validated, base RBAC and admission work,
shared libraries tested — user story implementation can now begin

---

## Phase 3: User Story 1 - Capture a container and download the archive without node access (Priority: P1) 🎯 MVP

**Goal**: An `edit` user creates a checkpoint; the controller assigns it, the kubelet captures, uploads to the
default ClusterCheckpointStore and reports status; the user downloads and digest-verifies the archive via the API.

**Independent Test**: With only a default ClusterCheckpointStore, create a checkpoint as `edit`, wait for
`Completed`, `kubectl checkpoint download` it, confirm the digest matches and the container still runs; a `view` user
gets 403 on download but can read the object (quickstart S1).

### Tests for User Story 1

- [ ] T038 [P] [US1] Integration test in test/integration/checkpoint/capture_test.go: controller assigns `status.nodeName` only to the oldest Pending checkpoint per (pod UID, container); `PodNotRunning`, `ContainerNotFound`, `PodGone` (UID mismatch); A3 rejection without a default store; `view` gets 403 on `containercheckpoints/archive` but can get/list the object; `edit` gets 409 on download before `Completed`
- [ ] T039 [P] [US1] e2e_node test in test/e2e_node/checkpoint_api_test.go (`[Feature:ContainerCheckpointAPI]`, next to existing checkpoint_container.go): capture against an in-cluster registry reaches `Completed` with archive/summary set, container restart count unchanged, `<root>/checkpoint-api/` empty afterwards; non-CRIU runtime yields `RuntimeUnsupported` naming runtime and version

### Implementation for User Story 1

- [ ] T040 [US1] Implement checkpoint-controller capture orchestration in pkg/controller/checkpoint/capture/controller.go: informers on ContainerCheckpoints, Pods, Nodes, ClusterCheckpointStores; index by (pod UID, container) for one in-flight capture; validate Pod Running/container exists (regular, init or ephemeral)/data-model.md `ContainerCheckpoint.spec.source.pod.uid` match; resolve the default store (`StoreNotFound`, `NoDefaultStore`); set data-model.md `ContainerCheckpoint.status.nodeName` once, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.reason`, `ContainerCheckpoint.status.message` and the `Assigned` entry of `ContainerCheckpoint.status.conditions`; emit `CaptureFailed` Events on controller-side failures
- [ ] T041 [US1] Implement `PodGone` and `NodeLost` detection (node NotReady or lease stale beyond data-model.md §8 `--checkpoint-node-lost-timeout`) for checkpoints in `Capturing`/`Uploading` in pkg/controller/checkpoint/capture/nodelost.go
- [ ] T042 [US1] Register `checkpoint-controller` (gated on `ContainerCheckpointAPI`) in cmd/kube-controller-manager/app/checkpoint.go, cmd/kube-controller-manager/app/controller_descriptor.go and cmd/kube-controller-manager/names/controller_names.go
- [ ] T043 [P] [US1] Unit-test the controller with fake clients in pkg/controller/checkpoint/capture/controller_test.go: serialization, assignment once, each controller-side failure reason, NodeLost after timeout
- [ ] T044 [US1] Implement the kubelet capture worker in pkg/kubelet/checkpoint/capture.go following contracts/node-and-registry.md "Capture sequence" steps 1–2 and 4–9: watch with `status.nodeName=<node>`; storage estimate → `InsufficientNodeStorage`; CRI `CheckpointContainer` into `<root>/checkpoint-api/<uid>.tar` (dir mode 0700); size vs `containerCheckpointMaxArchiveSize` → `ArchiveTooLarge`; build image via pkg/checkpoint/archive and push via pkg/checkpoint/registry (3 retries, exponential backoff) → `UploadFailed`/`DestinationNotAllowed`; remove the local file on every path; set data-model.md `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.completionTime`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest` (layer digest), `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.archive.origin` (`Captured`), `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.runtimeVersion`, `ContainerCheckpoint.status.summary.architecture`, `ContainerCheckpoint.status.summary.processCount`; map gRPC `Unimplemented`/unsupported to `RuntimeUnsupported`; emit `Captured`, `Uploaded`, `CaptureFailed` Events
- [ ] T045 [US1] Obtain default-store credentials from the kubelet image credential provider for the store endpoint in pkg/kubelet/checkpoint/credentials.go
- [ ] T046 [US1] Wire the capture worker (gated) into pkg/kubelet/kubelet.go and empty `<root>/checkpoint-api/` on kubelet startup (orphan cleanup)
- [ ] T047 [P] [US1] Unit-test the capture worker with the fake runtime from pkg/kubelet/container/testing and a fake registry in pkg/kubelet/checkpoint/capture_test.go: local file removed on success and on each failure, `ArchiveTooLarge` message names size and limit, `RuntimeUnsupported` message names runtime and version
- [ ] T048 [US1] Implement the `archive` streaming subresource in pkg/registry/checkpoint/containercheckpoint/archive.go (pods/log `ResourceStreamer` pattern, research R17): 409 unless `Completed`; authorizer check for `download` on `containercheckpointpurposes/<purpose>`; store credentials via the loopback client; stream through the egress transport with constant memory; `Content-Type`, `Content-Length`, `X-Checkpoint-Digest`; 502 messages per contracts/rest-and-admission.md; audit annotations `checkpoint.k8s.io/purpose`, `checkpoint.k8s.io/archive-digest`; register it in pkg/registry/checkpoint/containercheckpoint/storage/storage.go
- [ ] T049 [P] [US1] Test the subresource in pkg/registry/checkpoint/containercheckpoint/archive_test.go: 409 before `Completed`, 403 without `download`, 502 on blocked destination without response content, body streamed unchanged
- [ ] T050 [P] [US1] Implement `kubectl checkpoint POD` (flags `-c`, `-n`, `--name`, `--store`, `--ttl`, `--wait`, `--timeout`, `-o`; reads Pod UID into data-model.md `ContainerCheckpoint.spec.source.pod.uid`; sets label `checkpoint.k8s.io/source-pod` per data-model.md §7; exit codes per contract) in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go
- [ ] T051 [US1] Implement `kubectl checkpoint download NAME -o FILE` (write to `FILE.partial`, hash while streaming, rename on match, remove and exit 1 on mismatch, `-o -`, `--overwrite`) in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go
- [ ] T052 [US1] Register `kubectl alpha checkpoint` always and top-level `kubectl checkpoint` behind `KUBECTL_CONTAINER_CHECKPOINT` in staging/src/k8s.io/kubectl/pkg/cmd/alpha.go, staging/src/k8s.io/kubectl/pkg/cmd/cmd.go and staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go
- [ ] T053 [P] [US1] Test kubectl in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go and download_test.go: generated name truncation, UID populated, digest mismatch removes partial file with the contract error text, refuses to overwrite

**Checkpoint**: User Story 1 is fully functional — capture to the default store and verified download, no node access

---

## Phase 4: User Story 2 - Opt a workload out of checkpointing entirely (Priority: P1)

**Goal**: Pods annotated `checkpoint.k8s.io/policy: Never` are never captured through this API, for any purpose or
principal, with a node-side re-check immediately before the CRI call.

**Independent Test**: Annotate a Pod `Never`; Diagnostic (dev), Forensic (responder, once US6 lands) and Migration
(`--migrate`/Job controller, once US7 lands) captures all end `Failed`/`PolicyNever`, nothing in the registry and
`<root>/checkpoint-api/` empty (quickstart S2). With only US1 in place, verify with Diagnostic and a raw
`purpose: Migration` object.

### Tests for User Story 2

- [ ] T054 [P] [US2] Integration test in test/integration/checkpoint/policy_never_test.go: for every purpose the caller is allowed to create, a checkpoint of a `Never` Pod ends `Failed`/`PolicyNever` and never gets `status.nodeName`
- [ ] T055 [P] [US2] e2e_node case in test/e2e_node/checkpoint_api_test.go: annotation added after assignment but before the CRI call yields `PolicyNever`, no registry push, empty `<root>/checkpoint-api/`
- [ ] T056 [P] [US2] Regression test in pkg/kubelet/server/server_test.go: the `nodes/checkpoint` endpoint behaviour is unchanged for a Pod annotated `Never` (FR-039, spec US2 scenario 3)

### Implementation for User Story 2

- [ ] T057 [US2] Fail checkpoints whose source Pod carries data-model.md §7 `checkpoint.k8s.io/policy: Never` with `PolicyNever` before assignment, regardless of data-model.md `ContainerCheckpoint.spec.purpose`, in pkg/controller/checkpoint/capture/controller.go (other annotation values ignored)
- [ ] T058 [US2] Re-read data-model.md §7 `checkpoint.k8s.io/policy` from the kubelet pod manager immediately before the CRI call (contracts/node-and-registry.md step 3) and fail with `PolicyNever` without writing anything in pkg/kubelet/checkpoint/capture.go
- [ ] T059 [US2] Add controller and worker cases for `Never` (all purposes; annotation added mid-flight ⇒ CRI never called) in pkg/controller/checkpoint/capture/controller_test.go and pkg/kubelet/checkpoint/capture_test.go

**Checkpoint**: User Stories 1 and 2 work — the P1 scope required before enabling the feature anywhere

---

## Phase 5: User Story 3 - Bring your own registry with self-service diagnostics (Priority: P2)

**Goal**: Namespace admins register a CheckpointStore; within 60 s it reports `Ready` with a fixed reason and an
actionable message; SSRF destinations are blocked; checkpoints can target the namespace store.

**Independent Test**: Create a store with wrong credentials → `Ready=False/AuthFailed` with URL, HTTP status and
≤ 1 KiB excerpt within 60 s; fix the Secret → `Ready=True` next probe; capture into it (quickstart S3).

### Tests for User Story 3

- [ ] T060 [P] [US3] Integration test in test/integration/checkpoint/store_probe_test.go against an in-process fake registry: `AuthFailed`, `PushDenied`, `TLSError`, `Unreachable`, `InvalidResponse` with message contents; Secret fix flips to `Ready=True` without touching the store; loopback endpoint, redirect and token realm to a blocked address ⇒ `DestinationNotAllowed` with no response content and no connection on the listener; `edit` cannot create a CheckpointStore; checkpoint naming a not-Ready store ⇒ `StoreNotReady` with the store's message
- [ ] T061 [P] [US3] Unit-test probe mapping and scheduling in pkg/controller/checkpoint/store/probe_test.go and controller_test.go (10 s timeout, requeue at probe interval, `observedGeneration`)

### Implementation for User Story 3

- [ ] T062 [US3] Implement the probe in pkg/controller/checkpoint/store/probe.go per data-model.md "Probe state transitions" (`GET /v2/` → token exchange → `POST` upload → `DELETE` session; 10 s timeout) producing data-model.md `CheckpointStore.status.conditions` (Ready reason and message, via the T024 sanitizer, no excerpt for `DestinationNotAllowed`) and `CheckpointStore.status.lastProbeTime`
- [ ] T063 [US3] Implement checkpoint-store-controller in pkg/controller/checkpoint/store/controller.go: informers on CheckpointStores, ClusterCheckpointStores and Secrets (index of referenced Secrets from data-model.md `CheckpointStore.spec.credentialsSecretRef`), probe on create/change/Secret change and every data-model.md §8 `--checkpoint-store-probe-interval`, status updates for both kinds
- [ ] T064 [US3] Register `checkpoint-store-controller` (gated) in cmd/kube-controller-manager/app/checkpoint.go, controller_descriptor.go and cmd/kube-controller-manager/names/controller_names.go, and add `system:controller:checkpoint-store-controller` per contracts/rbac.md in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go (regenerate testdata)
- [ ] T065 [US3] Resolve namespace stores in the checkpoint-controller (`StoreNotFound`, `StoreNotReady` copying the store's Ready message) for data-model.md `ContainerCheckpoint.spec.storeRef` of kind `CheckpointStore` in pkg/controller/checkpoint/capture/controller.go
- [ ] T066 [US3] Add `checkpointStore` vertex and `secret → checkpointStore → checkpoint → node` edges in plugin/pkg/auth/authorizer/node/graph.go and graph_populator.go; authorize get `checkpointstores` via graph and get `clustercheckpointstores` always in plugin/pkg/auth/authorizer/node/node_authorizer.go (FR-016)
- [ ] T067 [US3] Fetch namespace-store Secrets through the kubelet secret manager (pkg/kubelet/secret) for assigned captures in pkg/kubelet/checkpoint/credentials.go
- [ ] T068 [P] [US3] Test credential scoping in plugin/pkg/auth/authorizer/node/node_authorizer_test.go: a node without an assigned capture cannot read the store Secret; access disappears when the checkpoint completes or is deleted

**Checkpoint**: Teams can self-serve storage and diagnose misconfiguration from status alone

---

## Phase 6: User Story 4 - Warm start: restore a checkpoint into new Pods, including in another namespace (Priority: P2)

**Goal**: `restoreFrom` on regular containers restores from a `Completed` checkpoint; cross-namespace requires a
CheckpointShare enforced at the node authorizer; no cold-start fallback.

**Independent Test**: Same-namespace Pod with `restoreFrom` resumes captured state with a `Restored` Event; a
cross-namespace Deployment waits `CheckpointNotShared` until a share is created, then all replicas restore
(quickstart S4). **Ship together with US5** (plan.md slice 4) — do not enable restore in a release without US5.

### Tests for User Story 4

- [ ] T069 [P] [US4] Test `restoreFrom` validation (A16) in pkg/apis/core/validation/validation_test.go and drop-when-disabled / keep-on-update behaviour in pkg/api/pod/util_test.go
- [ ] T070 [P] [US4] Integration test in test/integration/checkpoint/share_test.go: node can get a same-namespace referenced checkpoint; cross-namespace get denied without a share, allowed with a matching name or selector share, denied again after revocation; Forensic checkpoints never matched by a share; nodes are denied all access to `checkpointshares`
- [ ] T071 [P] [US4] e2e test in test/e2e/node/checkpoint_api.go (`[Feature:ContainerCheckpointAPI]`, `[Alpha]`): same-namespace restore resumes state; env and a fresh projected SA token come from the new Pod; cross-namespace waits `CheckpointNotShared` then restores after the share; `CheckpointNotReady` then starts on completion; deleted layer blob ⇒ `RestoreFailed`, never a cold start

### Implementation for User Story 4

- [ ] T072 [US4] Add `RestoreFrom *ContainerRestoreSource` (data-model.md `ContainerRestoreSource.checkpointName`, `ContainerRestoreSource.namespace`; `+featureGate=ContainerCheckpointAPI`) to `Container` only (not `EphemeralContainerCommon`) in staging/src/k8s.io/api/core/v1/types.go and pkg/apis/core/types.go; run `make update`
- [ ] T073 [US4] Validate data-model.md `ContainerRestoreSource.checkpointName` and `ContainerRestoreSource.namespace` and reject `restoreFrom` on init containers with the A16 message in pkg/apis/core/validation/validation.go
- [ ] T074 [US4] Drop `restoreFrom` on create when the gate is disabled and preserve it on update if already set (rule A17) in pkg/api/pod/util.go
- [ ] T075 [US4] Add `checkpointShare` vertex and `checkpoint → pod` edges for `restoreFrom` references (same namespace unconditionally; cross-namespace only if a share in the source namespace matches by data-model.md `CheckpointShare.spec.checkpointNames` or `CheckpointShare.spec.checkpointSelector` and lists the consumer in `CheckpointShare.spec.consumerNamespaces`; never for Forensic), recompute on share change, plus `secret → store → checkpoint → pod → node` for restore credentials, in plugin/pkg/auth/authorizer/node/graph.go and graph_populator.go; deny kubelets on `checkpointshares` and allow restore-edge reads (not status writes) in node_authorizer.go
- [ ] T076 [US4] Implement restore resolution in pkg/kubelet/checkpoint/restore.go per contracts/node-and-registry.md "Restore sequence" steps 1–3 and 6: gate off ⇒ `RestoreDisabled`; GET checkpoint ⇒ `CheckpointNotFound`, Forbidden cross-namespace ⇒ `CheckpointNotShared` (archive never fetched), not `Completed` ⇒ `CheckpointNotReady`; store/Secret missing ⇒ `StoreNotFound`; runtime/architecture vs. data-model.md `ContainerCheckpoint.status.summary.runtime`/`ContainerCheckpoint.status.summary.architecture` mismatch ⇒ `RestoreFailed` naming both; all as waiting reasons with normal backoff
- [ ] T077 [US4] Hook restore into `startContainer` in pkg/kubelet/kuberuntime/kuberuntime_container.go when `container.RestoreFrom != nil`: CRI `PullImage(<archive reference>)` with store auth, `CreateContainer` with `Image` = checkpoint image and the normal generated config (env, mounts, SA token from this Pod), runtime errors ⇒ `RestoreFailed` with cause, `Restored`/`RestoreFailed` Pod Events, never fall back to the image entrypoint
- [ ] T078 [US4] Implement per-node archive cache GC in pkg/kubelet/checkpoint/cache.go (`RemoveImage` when the last Pod on the node referencing a digest is removed) and wire it into Pod removal in pkg/kubelet/kubelet.go
- [ ] T079 [P] [US4] Unit-test restore resolution and cache GC with the fake runtime in pkg/kubelet/checkpoint/restore_test.go and cache_test.go: each waiting reason, no `PullImage` call when not shared, GC only after the last reference

**Checkpoint**: Warm start works same-namespace and cross-namespace with explicit grants (do not release without US5)

---

## Phase 7: User Story 5 - Restore cannot escalate privileges (Priority: P2)

**Goal**: Before restore, the kubelet compares settings recorded in the archive's `spec.dump` with the security
configuration it generates for the container; anything broader ⇒ `RestoreSettingsExceedPod`, never started.

**Independent Test**: Import/restore a crafted archive recording `privileged`, extra caps, UID 0 and a host mount into
a `restricted` namespace with a compliant Pod ⇒ container never created, waiting `RestoreSettingsExceedPod` listing
every violation (quickstart S5).

### Tests for User Story 5

- [ ] T080 [P] [US5] Table-test every dimension in contracts/node-and-registry.md "Restore privilege comparison" in pkg/kubelet/checkpoint/restorepolicy/compare_test.go: exceed, equal, narrower-but-different (diff reported), multiple violations all listed, unknown/malformed `spec.dump` treated as failure not pass
- [ ] T081 [P] [US5] e2e_node test with a crafted archive in a `pod-security.kubernetes.io/enforce=restricted` namespace in test/e2e_node/checkpoint_api_test.go: `RestoreSettingsExceedPod` Event and waiting reason, runtime shows no created container; a broader-but-allowed Pod declaration restores with a `RestoreSettingsDiffer` Event

### Implementation for User Story 5

- [ ] T082 [US5] Implement the pure comparison in pkg/kubelet/checkpoint/restorepolicy/compare.go: input = recorded OCI runtime spec from `spec.dump`/`config.dump` and the kubelet-generated `runtimeapi.ContainerConfig` (security context, mounts, devices, namespaces); output = ordered violations and differences per research R11 (privileged, capabilities, user/groups incl. `runAsNonRoot`, no-new-privs, seccomp/AppArmor/SELinux, host namespaces, mounts and host-path sources, devices, masked/readonly paths)
- [ ] T083 [US5] Integrate the check in pkg/kubelet/checkpoint/restore.go and pkg/kubelet/kuberuntime/kuberuntime_container.go: stream the layer via pkg/checkpoint/archive reader (contract step 4, digest-verified ⇒ else `RestoreFailed`), compare against the generated config before `PullImage` (step 5); violations ⇒ waiting `RestoreSettingsExceedPod` with backoff and a Pod Event listing each; differences ⇒ `RestoreSettingsDiffer` Event and continue

**Checkpoint**: Restore is safe to release — admission decisions on the submitted Pod bound what actually runs

---

## Phase 8: User Story 6 - Forensic capture with tamper-resistant retention (Priority: P2)

**Goal**: A `checkpoint-responder` captures into the designated forensic store; the object and archive are held until
the retention deadline, extend-only, untouchable by the namespace team; plus checkpoint lifecycle (TTL, refcounted
archive deletion) that the hold depends on.

**Independent Test**: As a responder, `--forensic --retain 400d` capture in a namespace where the suspect team has
`admin`; the team cannot delete, shorten, unhold or relabel; the responder can extend and download; after a short test
retention the hold is released and deletion removes the archive (quickstart S6).

### Tests for User Story 6

- [ ] T084 [P] [US6] Integration test in test/integration/checkpoint/forensic_test.go: RBAC matrix view/edit/admin/responder (FR-036/FR-037); A4, A5 (forensic), A9, A10, A11, A13; responder cannot create `Diagnostic`/`Migration` or Pods; `edit`/`admin` cannot create `Forensic`; namespace deletion blocked while held; hold released and deletion allowed after deadline
- [ ] T085 [P] [US6] Extend plugin/pkg/admission/checkpoint/admission_test.go with forensic rules (finalizer added on create, extend-only, label/annotation/finalizer tamper, delete while held, store delete while referenced), asserting contract messages
- [ ] T086 [P] [US6] Unit-test lifecycle in pkg/controller/checkpoint/capture/lifecycle_test.go: TTL from completion and from failure, refcounted delete keeps an archive referenced by another checkpoint or a held forensic checkpoint, Imported never deleted, 405 on delete ⇒ warning Event and object deletion proceeds, hold removed only after the deadline

### Implementation for User Story 6

- [ ] T087 [US6] Add the `checkpoint-responder` ClusterRole exactly as in contracts/rbac.md in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and regenerate testdata
- [ ] T088 [US6] Extend the admission plugin in plugin/pkg/admission/checkpoint/forensic.go (called from admission.go): A4 and forensic A5 defaulting/validating data-model.md `ContainerCheckpoint.spec.storeRef` to the store with data-model.md `ClusterCheckpointStore.spec.forensic`; add finalizer `checkpoint.k8s.io/forensic-hold` on create; A9 extend-only data-model.md `ContainerCheckpoint.spec.retainUntil`; A10 labels/annotations/finalizer immutable while held (finalizer removable only by the checkpoint-controller service account after the deadline); A11 deny delete while data-model.md `ContainerCheckpoint.status.hold.active`, including namespace-controller deletes; A13 deny ClusterCheckpointStore delete while referenced by a held checkpoint
- [ ] T089 [US6] Implement hold management in pkg/controller/checkpoint/capture/forensic.go: set data-model.md `ContainerCheckpoint.status.retainUntil` (capture time + data-model.md §8 `--checkpoint-forensic-retention`) when `spec.retainUntil` is unset, mirror the finalizer into `ContainerCheckpoint.status.hold.active`, remove the finalizer once `max(spec.retainUntil, status.retainUntil)` has passed
- [ ] T090 [US6] Implement completion TTL for non-forensic checkpoints in pkg/controller/checkpoint/capture/ttl.go using data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` with default data-model.md §8 `--checkpoint-default-completion-ttl`
- [ ] T091 [US6] Implement archive cleanup in pkg/controller/checkpoint/capture/cleanup.go: add finalizer `checkpoint.k8s.io/archive-cleanup` before assignment for data-model.md `ContainerCheckpoint.status.archive.origin` `Captured` (never for `Imported`); on deletion delete the manifest unless another checkpoint (index by manifest digest in data-model.md `ContainerCheckpoint.status.archive.reference`) or a held forensic checkpoint references it; emit `ArchiveDeleted` (warning on 405); register store-reference index for A13
- [ ] T092 [US6] Route Forensic captures to the forensic store in the checkpoint-controller and kubelet upload path (no namespace store ever) in pkg/controller/checkpoint/capture/controller.go
- [ ] T093 [US6] Add `--forensic` and `--retain` (Go duration plus `d` suffix; sets data-model.md `ContainerCheckpoint.spec.retainUntil` = now + retain; mutually exclusive with `--migrate`, `--store`, `--ttl`) in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go, with cases in checkpoint_test.go

**Checkpoint**: Responders preserve evidence without node access; the investigated team cannot alter it

---

## Phase 9: User Story 7 - Migrate a Job off a node being reclaimed (Priority: P3)

**Goal**: For Jobs opted in with `checkpoint.k8s.io/on-preemption: Migrate`, the Job controller captures a `Migration`
checkpoint on a termination signal, the kubelet stops the container after upload, and the replacement Pod restores.

**Independent Test**: Opted-in Job; taint the node with a configured preemption taint key; replacement Pod on
another node has `restoreFrom` and continues from the captured step; non-opted Job unchanged; node killed mid-upload
⇒ `NodeLost`, cold replacement (quickstart S7). Depends on US1, US4, US5.

### Tests for User Story 7

- [ ] T094 [P] [US7] Unit-test the Job controller path in pkg/controller/job/checkpoint_migration_test.go: taint and EvictionRequest triggers, `Never` Pods not captured and handled as ordinary disruption (spec US2 scenario 2), `restoreFrom` set on the replacement only when the checkpoint is `Completed`, same completion index for Indexed Jobs, `consumed-by` label, non-opted Jobs unchanged
- [ ] T095 [P] [US7] e2e test with a taint-based trigger in test/e2e/node/checkpoint_api.go: replacement restores and progress continues; `NodeLost` ⇒ cold replacement

### Implementation for User Story 7

- [ ] T096 [US7] Stop the container after a successful upload for data-model.md `ContainerCheckpoint.spec.purpose` `Migration` (reason `CheckpointMigrated`, normal kill path; contract step 10) in pkg/kubelet/checkpoint/capture.go
- [ ] T097 [US7] Implement migration-on-preemption in pkg/controller/job/checkpoint_migration.go and wire it into pkg/controller/job/job_controller.go (gated): opt-in via data-model.md §7 `checkpoint.k8s.io/on-preemption: Migrate`; triggers from EvictionRequest (responder `checkpoint.k8s.io/migrate`, when `EvictionRequestAPI` is on) or taints in data-model.md §8 `--checkpoint-preemption-taint-keys`; skip Pods with data-model.md §7 `checkpoint.k8s.io/policy: Never`; create the `Migration` checkpoint with labels `batch.kubernetes.io/job-name` and `checkpoint.k8s.io/source-pod`; evict after completion/failure; set data-model.md `ContainerRestoreSource.checkpointName` on the replacement only when `Completed`; label `checkpoint.k8s.io/consumed-by=<pod-uid>`
- [ ] T098 [US7] Grant `system:controller:job-controller` the additions in contracts/rbac.md in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go (regenerate testdata) and pass the preemption taint keys to the Job controller in cmd/kube-controller-manager/app/batch.go
- [ ] T099 [US7] Add `--migrate` (sets `purpose: Migration`) in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go with cases in checkpoint_test.go

**Checkpoint**: Opted-in Jobs survive spot reclamation with warm restarts

---

## Phase 10: User Story 8 - Import an externally produced checkpoint (Priority: P3)

**Goal**: Register an existing checkpoint image in an allowed store location as a `Completed` checkpoint after
verification; deleting the import never deletes the artifact; restore applies US5 checks unchanged.

**Independent Test**: Push a wrapped `crictl checkpoint` tar to the team store, `kubectl checkpoint import`, see
`Completed`/`origin: Imported`; outside-prefix reference ⇒ 422 naming the prefix; non-checkpoint image ⇒
`InvalidArchive`; delete ⇒ artifact remains; restore passes US5 checks (quickstart S8). Depends on US1; restoring
needs US4/US5; team-store imports need US3.

### Tests for User Story 8

- [ ] T100 [P] [US8] Unit-test import verification in pkg/controller/checkpoint/capture/import_test.go (missing `spec.dump`/`checkpoint/`, digest mismatch ⇒ `InvalidArchive`; summary filled from manifest annotations) and add A6 cases to plugin/pkg/admission/checkpoint/admission_test.go (namespace-store prefix, default-store `<repo>/<namespace>/` prefix, another namespace's path including a forensic archive rejected)
- [ ] T101 [P] [US8] e2e import test in test/e2e/node/checkpoint_api.go: import, restore, delete leaves the artifact

### Implementation for User Story 8

- [ ] T102 [US8] Enforce rule A6 on data-model.md `ContainerCheckpoint.spec.source.import.reference` in plugin/pkg/admission/checkpoint/admission.go: must be under the referenced CheckpointStore's `<endpoint>/<repository>` or, for the default store, `<endpoint>/<repository>/<namespace>/`; message names the allowed prefix
- [ ] T103 [US8] Implement import verification in pkg/controller/checkpoint/capture/import.go: fetch manifest and stream the layer through the egress transport, verify digest and required entries via pkg/checkpoint/archive, set data-model.md `ContainerCheckpoint.status.archive.origin` `Imported` with `ContainerCheckpoint.status.archive.reference`/`digest`/`sizeBytes` and `ContainerCheckpoint.status.summary.*` from annotations, phase `Completed` + `Imported` Event, or `Failed`/`InvalidArchive`; never assign a node or add the archive-cleanup finalizer
- [ ] T104 [US8] Implement `kubectl checkpoint import NAME --reference REF [--store NAME] [--wait]` in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import.go with cases in import_test.go

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Observability, gate-off behaviour, audit, verification

- [ ] T105 [P] Add kube-controller-manager metrics `checkpoint_store_probe_total{scope,reason}`, `checkpoint_store_probe_duration_seconds`, `container_checkpoint_total{purpose,result,reason}` (ALPHA, bounded labels) in pkg/controller/checkpoint/metrics/metrics.go and record them from the store and capture controllers
- [ ] T106 [P] Add kubelet metrics `kubelet_container_checkpoint_capture_duration_seconds{purpose,result}`, `kubelet_container_checkpoint_upload_duration_seconds`, `kubelet_container_checkpoint_archive_size_bytes`, `kubelet_container_restore_total{result,reason}`, `kubelet_container_restore_duration_seconds` in pkg/kubelet/metrics/metrics.go and record them from pkg/kubelet/checkpoint/
- [ ] T107 [P] Integration test for gate-off behaviour in test/integration/checkpoint/gate_test.go: objects written with the gate on stay readable from etcd after re-enable, `restoreFrom` dropped on new Pods, no captures start; kubelet `RestoreDisabled` covered in pkg/kubelet/checkpoint/restore_test.go
- [ ] T108 [P] Integration test for audit in test/integration/checkpoint/audit_test.go: create/update/delete of all four kinds and every archive download appear in the audit log with `checkpoint.k8s.io/purpose` and `checkpoint.k8s.io/archive-digest` annotations (FR-043)
- [ ] T109 Review all new error and status messages against contracts/rest-and-admission.md and contracts/node-and-registry.md (name field, value and remedy; no credentials or response bodies where forbidden) across plugin/pkg/admission/checkpoint/, pkg/controller/checkpoint/ and pkg/kubelet/checkpoint/
- [ ] T110 Run `make update` then `make verify` from the repository root and fix any generated-file diff, API rule violation, lint or boilerplate failure (go.mod/vendor only via hack/pin-dependency.sh and hack/update-vendor.sh)
- [ ] T111 Run the fast checks and scenarios S1–S9 in specs/001-container-checkpoint-api/quickstart.md against a local-up-cluster with a CRIU-capable runtime and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories. T008 (`make update`) gates everything that
  uses generated clients/informers.
- **User Stories (Phase 3–10)**: All depend on Foundational
- **Polish (Phase 11)**: After the desired stories

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies. MVP.
- **US2 (P1)**: Extends US1's controller and capture worker (T040, T044). Must ship with US1 before the feature is
  enabled anywhere (spec: QSA precondition).
- **US3 (P2)**: After Foundational; uses US1's checkpoint-controller (T040) for `StoreNotReady`. Probe/diagnostics
  testable without US1.
- **US4 (P2)**: Needs US1 (a `Completed` checkpoint). **Must be released together with US5.**
- **US5 (P2)**: Needs US4's restore path (T076, T077).
- **US6 (P2)**: Needs US1. Lifecycle tasks (T090, T091) also benefit US1 but are scheduled here because refcounted
  deletion must respect forensic holds.
- **US7 (P3)**: Needs US1, US4, US5 (replacement restores).
- **US8 (P3)**: Needs US1 for objects; US3 for team-store imports; US4+US5 to restore imports.

### Within Each User Story

- Tests and implementation in the same story may be developed together; tests must pass before the checkpoint
- Types/validation → controllers/admission → kubelet → kubectl
- Tasks touching the same file (e.g. pkg/controller/checkpoint/capture/controller.go, pkg/kubelet/checkpoint/capture.go,
  plugin/pkg/admission/checkpoint/admission.go, node authorizer graph files) are sequential across stories

### Parallel Opportunities

- Setup: T003, T004
- Foundational: T013–T016 (separate registry packages); T023–T029 (egress, registry, archive libraries); T030–T032
  (three components' config); tests T012, T020, T021, T025, T027, T029, T036
- After Foundational: US1 and US3's store controller (T060–T064) can proceed in parallel; US6's admission/RBAC work
  (T087, T088) can proceed in parallel with US4
- [P] tests within each story

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Integration test in test/integration/checkpoint/capture_test.go"
Task: "e2e_node test in test/e2e_node/checkpoint_api_test.go"

# Independent components once T040 is in progress:
Task: "Implement the archive streaming subresource in pkg/registry/checkpoint/containercheckpoint/archive.go"
Task: "Implement kubectl checkpoint POD in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go"
Task: "Unit-test the controller in pkg/controller/checkpoint/capture/controller_test.go"
```

## Parallel Example: Foundational shared libraries

```bash
Task: "Egress guard in pkg/checkpoint/egress/transport.go"
Task: "Excerpt sanitizer in pkg/checkpoint/egress/excerpt.go"
Task: "Checkpoint-image format in pkg/checkpoint/archive/image.go and reader.go"
Task: "kubelet config fields in pkg/kubelet/apis/config/types.go"
```

## Parallel Example: User Story 4 + 5

```bash
Task: "restoreFrom validation tests in pkg/apis/core/validation/validation_test.go"
Task: "Share integration test in test/integration/checkpoint/share_test.go"
Task: "Privilege comparison table tests in pkg/kubelet/checkpoint/restorepolicy/compare_test.go"
Task: "Pure comparison in pkg/kubelet/checkpoint/restorepolicy/compare.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: US1 — capture, default store, download
4. Phase 4: US2 — `Never` policy (required before any enablement)
5. **STOP and VALIDATE**: quickstart S1, S2

### Incremental Delivery (matches plan.md delivery slices and PRD dates)

1. Setup + Foundational → slice 1
2. US1 + US2 → slice 2 (capture + default store + download, 2027-01-26)
3. US3 → slice 3; US4 + US5 together → slice 4 (2027-02-23)
4. US6 → slice 5 (forensics + lifecycle, 2027-03-09)
5. US8 → slice 6; US7 → slice 7
6. Polish → slice 8, before code freeze (2027-03-25)

### Parallel Team Strategy

1. Team completes Setup + Foundational together (types/registry, libraries, authz split three ways)
2. Then: Developer A US1→US2; Developer B US3; Developer C US6 admission/RBAC
3. After US1: Developer A US4, Developer D US5 comparison logic (pure, testable early)
4. US7 and US8 last

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Never hand-edit generated files; rerun `make update` after any type change (T008, T072, T030, T032)
- The KEP-2008 follow-up/PRR update lives in kubernetes/enhancements and is outside this repository's task list
- Keep each slice a focused PR series; squash review fixes into the commits they fix (AGENTS.md)
- Avoid: vague tasks, same-file conflicts across parallel tasks, releasing US4 without US5
