---

description: "Task list for Container Checkpoint & Restore API (checkpoint.k8s.io/v1alpha1)"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-api/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but test work is requested in several places:

- plan.md (Testing, gate G6);
- research.md R22, which ties every security invariant SC-006–SC-011 to an automated test;
- quickstart.md ("Automated validation", "Security regression checks");
- AGENTS.md ("Add or update relevant tests").

Test tasks come first in each story and should fail before the implementation tasks land. No getter or setter tests
(AGENTS.md).

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own. The
plan's PR slices map onto the stories as follows:

| Slice | Stories |
|---|---|
| 1 | US1, US6 |
| 2 | US2, US3, US4, US8 |
| 3 | US5 |
| 4 | US7 |

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

This is the Kubernetes monorepo. Paths are relative to the repository root:

- Staging is the source of truth for `k8s.io/*`.
- Generated files (`zz_generated.*`, `generated.pb.go`, `api.pb.go`, openapi, applyconfigurations, clientsets) are
  **only** produced by `make update` and never hand-edited.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.

## Citation convention

Field constraints are canonical in `data-model.md`. Tasks cite them as `data-model.md` → `Entity.field`, using the
field names exactly as they appear in the data-model tables, for example
`data-model.md → ContainerCheckpoint.source.pod.name`. Tasks do not restate a constraint unless they narrow or add to
it, and in that case they say so explicitly.

## Decisions made during task generation (no reviewer available)

- **TG1 — `restoreFrom` is also present on `EphemeralContainerCommon`, but validation forbids it there.** The
  repository needs the two structs to stay layout-identical:
  - `pkg/apis/core/validation/validation.go` casts `EphemeralContainerCommon` to `Container`;
  - `staging/src/k8s.io/api/core/v1/types_test.go` (`TestEphemeralContainer`) enforces tag parity between them.

  data-model.md §5 says the field is not added to `EphemeralContainer`. Its user-visible rule ("ephemeral containers
  are not restorable; validation rejects it") is kept unchanged: setting the field on an ephemeral container is
  rejected with `restoreFrom is not supported for ephemeral containers` (contracts/pod-restorefrom.md). This should
  be confirmed in API review.
- **TG2 — The `ttlSecondsAfterCompletion` default is applied by the controller, not by API defaulting.** data-model.md
  defines a default of 604800 that operators can change in KCM config. If the default were stamped by API defaulting,
  that KCM setting would have no effect. So:
  - nil means "use the KCM-configured default (604800 unless changed)";
  - the default is not written into the object.

  This narrows *where* the default is applied, not its value. `retentionSeconds` keeps API defaulting (research R4).
- **TG3 — `kubectl checkpoint` capture and download are delivered with US1, not slice 3.** US1 acceptance scenario 2
  requires `kubectl checkpoint download`. The other flags arrive with the stories they serve:
  - `--store` with US4;
  - `--forensic` and `--retain` with US5;
  - `--migrate` with US7.
- **TG4 — Policy `Never` enforcement belongs to US6, even though the plan ships it in slice 1 with US1.** Slice 1 must
  include US6 (see Dependencies). US1 alone is a testable increment but is not mergeable without US6.
- **TG5 — US2 and US3 must land together.** US2 restore can be built and tested on its own, but per plan.md slice 2
  it **must not merge without US3**, the privilege pre-check (release blocker, spec US3).
- **TG6 — `status.summary` is read from the archive.**
  - The capture path (US1) and the import path (US8) both use `pkg/checkpoint/archive` to read it.
  - US1 adds the minimal summary reader. US3 extends the same package with the privilege reader and comparison.

## Decisions made during implementation (no reviewer available)

- **IM1 — The feature gate and API lifecycle use 1.38, not 1.39.** `DefaultKubeBinaryVersion` in this checkout is
  1.38, so a gate whose first versioned spec is 1.39 is PreAlpha at the default emulation version and cannot be
  enabled (`featuregate` rejects it). The gate is `{Version: 1.38, Default: false, PreRelease: Alpha}` and
  `+k8s:prerelease-lifecycle-gen:introduced=1.38`. Bump both if the release branch cuts before this merges.
- **IM2 — Handwritten validation for checkpoint.k8s.io.** pkg/apis/checkpoint/validation is handwritten, and
  pkg/apis/checkpoint/v1alpha1 sets `+k8s:validation-gen=false`. The cross-field rules (purpose vs. retention,
  forensic hold, phase ordering, caBundle PEM checks) do not fit declarative tags yet.
- **IM3 — The status strategy resets all metadata, finalizers included.** T010 allowed finalizer changes through
  `/status`. Admission exempts status writes, though, so that would let any status writer (a node) drop
  `checkpoint.k8s.io/forensic-hold`. Finalizers change only through the main resource, where the ContainerCheckpoint
  admission plugin checks `release`. TestForensicHold covers this.
- **IM4 — The group is not served by the generic control plane.** It is registered only in kube-apiserver
  (pkg/controlplane/instance.go): checkpoints have no meaning without Pods and nodes.
- **IM5 — With the gate off, the group is served read-only.** The spec edge case requires existing objects to stay
  readable after the gate is turned off. While the admission plugin and the RBAC rules guarding writes are inactive,
  writes would be unguarded, so with the gate off (and the group enabled in `--runtime-config`) only get/list/watch
  are served. Subresources are not served. TestGateOff covers this.
- **IM6 — Migration checkpoints are owned by the Pod's controller, not the Pod.** R17 says owner = Pod, but the
  Pod is evicted right after capture. Garbage collection would then delete the checkpoint, and with it the archive,
  before the replacement Pod restores. The checkpoint therefore gets a non-controller owner reference to the Pod's
  controller (e.g. the Job). Pods without a controller rely on the TTL.
- **IM7 — Archive downloads are a `rest.Connecter`.** This lets the handler set `Docker-Content-Digest` and
  `Content-Length`. It aborts the connection (`http.ErrAbortHandler`) on a mid-stream failure, so a client never
  sees a truncated archive as a clean EOF.
- **IM8 — Known follow-ups, out of scope for alpha:**
  - Kubelet restore failures retry on the normal pod sync, with no image-pull-style back-off.
  - Cluster-store credentials on the node come from the node keyring and credential-provider plugins, without
    service-account context.
  - The Job replacement anti-affinity uses the `kubernetes.io/hostname` label.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, generator registration and package skeletons

- [X] T001 Add the `ContainerCheckpointAPI` feature gate in pkg/features/kube_features.go (research R20):
  - a const with a KEP-referencing comment;
  - a versioned spec `{Version: 1.39, Default: false, PreRelease: Alpha}`;
  - the dependency map entry `ContainerCheckpointAPI: {ContainerCheckpoint}`.
- [X] T002 [P] Add `checkpoint.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in hack/lib/init.sh so that
  `make update` generators process the new group.
- [X] T003 [P] Create the package skeletons:
  - a `doc.go`, with the boilerplate header and a package comment stating why the package exists, in each of
    pkg/checkpoint/registry, pkg/checkpoint/egress, pkg/checkpoint/policy, pkg/checkpoint/archive,
    pkg/kubelet/checkpointapi, pkg/controller/checkpoint and plugin/pkg/admission/checkpoint;
  - test/integration/checkpoint/main_test.go, which calls `framework.EtcdMain`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API group with the two kinds every story needs (`ContainerCheckpoint` and `ClusterCheckpointStore`),
plus the following shared pieces:

- the egress transport;
- the OCI client and its test registry;
- the admission, controller and kubelet scaffolding;
- component configuration;
- metrics and event reasons.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Define the external types in staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go, register.go and types.go,
  following contracts/checkpoint.k8s.io-v1alpha1.md:
  - Kinds: `ContainerCheckpoint`, `ClusterCheckpointStore`, the shared `CheckpointStoreStatus`, and the List types.
  - Tags: `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, `+k8s:supportsSubresource="/status"`, and
    `+k8s:union`/`+k8s:unionMember` on `CheckpointSource`.
  - Constants: the enum values, the condition types, the failure reasons, the finalizer names (data-model.md §1
    Finalizers) and the policy and migration marker keys (data-model.md §7).
  - Field constraints (`+k8s:`, `+optional` and `listType` tags) cite these data-model.md fields:
    - `ContainerCheckpoint.source.pod.name`, `ContainerCheckpoint.source.pod.container`,
      `ContainerCheckpoint.source.import.reference`;
    - `ContainerCheckpoint.storeRef.kind`, `ContainerCheckpoint.storeRef.name`, `ContainerCheckpoint.purpose`,
      `ContainerCheckpoint.ttlSecondsAfterCompletion`, `ContainerCheckpoint.retentionSeconds`;
    - `ContainerCheckpoint.phase`, `ContainerCheckpoint.archive.origin`, `ContainerCheckpoint.archive.mediaType`,
      `ContainerCheckpoint.conditions`;
    - `ClusterCheckpointStore.spec.repositoryPrefix`, `ClusterCheckpointStore.spec.default`,
      `ClusterCheckpointStore.spec.forensic`, `ClusterCheckpointStore.spec.credentialsSecretRef` (absent: do not
      declare the field);
    - `CheckpointStore.spec.endpoint` and `CheckpointStore.spec.caBundle`, which are shared by
      `ClusterCheckpointStore` per data-model.md §3;
    - `CheckpointStore.status.conditions` and `CheckpointStore.status.lastProbeTime`, which form the shared
      `CheckpointStoreStatus`.
- [X] T005 Define the internal types in pkg/apis/checkpoint/doc.go, register.go and types.go, mirroring T004.
  - Add pkg/apis/checkpoint/install/install.go.
  - Import the install package in pkg/controlplane/import_known_versions.go and pkg/api/testing/install.go.
- [X] T006 Add defaulting in pkg/apis/checkpoint/v1alpha1/doc.go, register.go and defaults.go:
  - `data-model.md → ContainerCheckpoint.purpose` defaults to `Diagnostic`.
  - `data-model.md → ContainerCheckpoint.retentionSeconds` is defaulted only when the purpose is `Forensic`.
  - `data-model.md → ContainerCheckpoint.ttlSecondsAfterCompletion` is **not** defaulted in the API (TG2).
- [X] T007 Implement handwritten validation in pkg/apis/checkpoint/validation/validation.go.
  - ContainerCheckpoint create, update and status rules 1–4 from data-model.md §1, which govern these fields:
    - `data-model.md → ContainerCheckpoint.source.pod.name`, `ContainerCheckpoint.source.pod.container`,
      `ContainerCheckpoint.source.import.reference`;
    - `ContainerCheckpoint.storeRef.kind`, `ContainerCheckpoint.purpose`,
      `ContainerCheckpoint.ttlSecondsAfterCompletion`, `ContainerCheckpoint.retentionSeconds` (increase-only on
      update);
    - status immutability for `ContainerCheckpoint.nodeName`, `ContainerCheckpoint.store` and
      `ContainerCheckpoint.archiveSizeLimitBytes` once set;
    - the terminal `ContainerCheckpoint.phase` values.
  - ClusterCheckpointStore validation for `data-model.md → CheckpointStore.spec.endpoint` (the rejection message is
    exactly "only HTTPS endpoints are accepted"), `CheckpointStore.spec.caBundle` and
    `ClusterCheckpointStore.spec.repositoryPrefix`.
  - Use declarative `+k8s:` tags wherever the rule can be expressed that way; keep only cross-field rules here.
- [X] T008 [P] Write table-driven tests in pkg/apis/checkpoint/validation/validation_test.go for every rule in T007.
  Cover at least:
  - union violations;
  - import combined with `Migration`/`Forensic`;
  - `Forensic` combined with `storeRef.kind=CheckpointStore`;
  - spec immutability, apart from TTL changes and retention increases;
  - a retention decrease rejected by validation;
  - `http://`, userinfo, path or query in an endpoint;
  - a `caBundle` that is over 64 KiB or does not parse.
- [X] T009 Run `make update` to generate the following for the new group, then commit the generated output without
  hand edits:
  - deepcopy, conversion, defaulters, declarative validations, protobuf, swagger docs, prerelease-lifecycle and
    openapi;
  - client-go clientsets, informers, listers and applyconfigurations under staging/src/k8s.io/client-go.
- [X] T010 Implement the ContainerCheckpoint registry in pkg/registry/checkpoint/containercheckpoint/strategy.go and
  storage/storage.go:
  - main and status strategies (spec writes drop status, and status writes drop spec and metadata other than
    finalizers);
  - the field selectors `status.nodeName`, `status.phase` and `spec.source.pod.name` (GetAttrs and field label
    conversion);
  - the short name `ckpt`.
- [X] T011 [P] Implement the ClusterCheckpointStore registry, cluster-scoped and with a status strategy, in
  pkg/registry/checkpoint/clustercheckpointstore/strategy.go and storage/storage.go, with the short name
  `cckptstore`.
- [X] T012 Add a RESTStorageProvider in pkg/registry/checkpoint/rest/storage_checkpoint.go, enabled only when
  `ContainerCheckpointAPI` is on and the v1alpha1 runtime-config is set.
  - Register it wherever the storagemigration provider is registered (pkg/controlplane/apiserver/apis.go and
    pkg/controlplane/instance.go).
  - Add the version priority in pkg/controlplane/apiserver/aggregator.go.
  - Add the alpha resource to the default-disabled resource config.
- [X] T013 [P] Add printer columns in pkg/printers/internalversion/printers.go, with cases in printers_test.go:
  - containercheckpoints: `Purpose`, `Pod`, `Container`, `Phase`, `Node`, `Size`, `Age` (per
    contracts/checkpoint.k8s.io-v1alpha1.md);
  - clustercheckpointstores: `Default`, `Forensic`, `Ready`, `Age`.
- [X] T014 [P] Add storage fixtures and expected etcd paths in test/integration/etcd/data.go for both resources. Then
  regenerate the API roundtrip fixtures under staging/src/k8s.io/api/testdata/HEAD by running the roundtrip test
  with `UPDATE_COMPATIBILITY_FIXTURE_DATA=true`.
- [X] T015 [P] Implement the egress transport in pkg/checkpoint/egress/filter.go, transport.go, redact.go and
  errors.go (research R9):
  - Address filtering:
    - a `net.Dialer.Control` filter on the resolved IP;
    - addresses that are always blocked: loopback, link-local (including `169.254.169.254` and `fd00:ec2::254`),
      unspecified, multicast, and the IPv4-mapped forms of all of these;
    - operator-blocked CIDRs, which override the operator-allowed CIDRs.
  - Transport behaviour:
    - `Proxy: nil`;
    - a `CheckRedirect` that allows at most 5 hops and rejects https→http;
    - a credential-scoping RoundTripper that sends credentials only to the store host and to the token `realm` host
      from that host's challenge.
  - Reporting:
    - URL redaction of userinfo and query values;
    - 1 KiB body excerpts with non-printable runes removed;
    - the error format `DestinationNotAllowed: <redacted-url> resolved to <ip>, blocked by <rule>`.
- [X] T016 [P] Write egress tests (SC-010) in pkg/checkpoint/egress/transport_test.go. Cover these destinations and
  hops:
  - loopback, `169.254.169.254` and an IPv4-mapped IPv6 address;
  - a DNS name that resolves to a blocked IP;
  - a redirect to a blocked IP;
  - a token `realm` on a blocked IP;
  - 6 redirects;
  - https→http;
  - credentials not sent to a third host.

  Also cover: allowed-CIDR exceptions, blocked CIDRs overriding allowed ones, and the redaction and excerpt bounds.
- [X] T017 [P] Implement the minimal OCI Distribution v1.1 client (research R8) in pkg/checkpoint/registry/client.go,
  auth.go, blob.go, manifest.go, probe.go and artifact.go:
  - Operations:
    - a `/v2/` ping and the Bearer token flow;
    - streaming blob upload (POST, then PUT);
    - HEAD and GET for blobs, with sha256 verification while streaming;
    - manifest PUT, GET and DELETE;
    - a push probe (open an upload session, then DELETE it).
  - The client accepts an injected `http.RoundTripper`. Control-plane callers pass the T015 transport.
  - The artifact layout follows data-model.md §6. `data-model.md → ContainerCheckpoint.archive.mediaType` is the
    layer media type.
  - Errors carry the redacted URL, the HTTP status and a sanitized excerpt; reuse pkg/checkpoint/egress/redact.go.
- [X] T018 [P] Build an in-process OCI registry test fixture in pkg/checkpoint/registry/registrytest/server.go, based
  on `httptest` TLS. It supports:
  - the token-auth challenge, blob upload, and manifest create, read and delete;
  - injectable failures: 401 on ping or token, 403 on upload, an HTML 200 page, redirect chains, and a slow response
    for timeout tests;
  - a per-client access log, so tests can assert that each node fetches a blob only once.
- [X] T019 Write client tests in pkg/checkpoint/registry/client_test.go against the T018 fixture:
  - a push/pull roundtrip;
  - a digest mismatch aborting the read;
  - the token flow;
  - DELETE of a missing manifest returning a typed NotFound error;
  - bounded error excerpts.
- [X] T020 Add the admission plugin skeleton in plugin/pkg/admission/checkpoint/admission.go:
  - the plugin name `ContainerCheckpoint`;
  - `WantsExternalKubeInformerFactory` and `WantsAuthorizer`;
  - `ValidateInitialization`;
  - a no-op when `ContainerCheckpointAPI` is off.

  Register it in pkg/kubeapiserver/options/plugins.go (`AllOrderedPlugins`, after `NodeRestriction`) and keep it out
  of `DefaultOffAdmissionPlugins`, so that it is on by default.
- [X] T021 Add the KCM component config:
  - Types:
    - pkg/controller/checkpoint/config/types.go and doc.go;
    - pkg/controller/checkpoint/config/v1alpha1/defaults.go, conversion.go and register.go;
    - `CheckpointControllerConfiguration` in staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go;
    - embed it in pkg/controller/apis/config/types.go.
  - Fields and defaults:
    - `StoreProbeInterval` 60s;
    - `DefaultTTLSecondsAfterCompletion` 604800 (TG2);
    - `MaxArchiveSizeBytes` 64Gi;
    - `TerminationNoticeTaints` `[checkpoint.k8s.io/termination-notice]`;
    - `DefaultStoreCredentialsFile`;
    - `EgressBlockedCIDRs` and `EgressAllowedCIDRs`.
  - Flags: in cmd/kube-controller-manager/app/options/checkpointcontroller.go, registered in options.go:
    `--checkpoint-store-probe-interval`, `--checkpoint-termination-notice-taints`,
    `--checkpoint-default-store-credentials-file`, `--checkpoint-egress-blocked-cidrs` and
    `--checkpoint-egress-allowed-cidrs`.
  - Run `make update`.
- [X] T022 Add the checkpoint controller skeleton in pkg/controller/checkpoint/controller.go.
  - Informers for containercheckpoints, clustercheckpointstores, pods, nodes and namespaces.
  - A rate-limited workqueue.
  - Dispatch to sub-reconcilers (capture, cleanup, retention, probe, import, preemption), each created as an empty
    stub file.
  - The egress transport is built from the config.
  - The descriptor goes in cmd/kube-controller-manager/app/checkpoint.go, with the name in
    cmd/kube-controller-manager/names/controller_names.go. It is registered in
    cmd/kube-controller-manager/app/controller_descriptor.go and requires both feature gates.
  - Add the `system:controller:checkpoint-controller` role from contracts/checkpoint.k8s.io-v1alpha1.md (base rules
    without `release`, which is added in US5) to plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go.
    Refresh testdata/controller-roles.yaml with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`.
- [X] T023 [P] Add kube-apiserver options in pkg/controlplane/apiserver/options/checkpoint.go:
  - flags `--checkpoint-default-store-credentials-file`, `--checkpoint-egress-blocked-cidrs` and
    `--checkpoint-egress-allowed-cidrs`;
  - validation that the file parses as dockerconfigjson and the CIDRs parse;
  - plumbing into the T012 storage provider config.
- [X] T024 Add the kubelet manager skeleton in pkg/kubelet/checkpointapi/manager.go:
  - Construct it in pkg/kubelet/kubelet.go only when both gates are on, and start it from `Kubelet.Run`.
  - It holds a containercheckpoints informer filtered by `status.nodeName=<nodeName>`, the CRI `RuntimeService`, the
    kube client, the event recorder and the kubelet checkpoints dir.
- [X] T025 [P] Register metrics (research R21; ALPHA stability; bounded `result` enum; no namespace or name labels):
  - on the kubelet, in pkg/kubelet/metrics/metrics.go: `checkpoint_capture_total`,
    `checkpoint_capture_duration_seconds`, `checkpoint_archive_size_bytes`, `kubelet_checkpoint_restore_total` and
    `kubelet_checkpoint_restore_duration_seconds`;
  - in pkg/controller/checkpoint/metrics.go: `checkpoint_store_probe_total` and
    `checkpoint_store_probe_duration_seconds`.
- [X] T026 [P] Add the Pod-side event reasons `Restored`, `RestoreFailed`, `RestoreSettingsExceedPod`,
  `CheckpointAccessDenied` and `RestoreImageDiffers` in pkg/kubelet/events/event.go.
- [X] T027 Write strategy tests in pkg/registry/checkpoint/containercheckpoint/strategy_test.go: spec and status
  separation, and field-selector attributes.

**Checkpoint**: The group is served behind the gate, the generated clients exist, the egress transport and OCI client
are tested, and the scaffolding is wired in. User stories can start.

---

## Phase 3: User Story 1 - Capture a running container and download it without node access (Priority: P1) 🎯 MVP

**Goal**: An `edit` user creates a Diagnostic checkpoint. The controller assigns it to the Pod's node, the kubelet
captures it and uploads it to the default ClusterCheckpointStore, and status reports progress and the result. The
user downloads the archive through the API and its digest is verified. The node-local copy is always removed.

**Independent Test**: With only a default ClusterCheckpointStore, run
`kubectl checkpoint web-1 -c app -n team-a --wait` as `edit`, then
`kubectl checkpoint download <name> -o w.tar`. Then check:

- `sha256sum` equals `status.archive.digest`;
- the container is still running;
- no tar is left under the kubelet checkpoints dir;
- a `view` user can list checkpoints but gets `Forbidden` on download (quickstart scenarios 1, 1b, 1c).

### Tests for User Story 1 ⚠️

- [X] T028 [P] [US1] Write capture reconciler tests in pkg/controller/checkpoint/capture_test.go:
  - `PodNotRunning`;
  - `ContainerNotFound`, while regular, init and ephemeral containers are all found;
  - oldest-first assignment per (pod UID, container), with the second checkpoint staying `Pending`;
  - `status.store` and `status.archiveSizeLimitBytes` stamped once;
  - `NodeLost` and `PodGone`, with partial-upload deletion against registrytest;
  - an ambiguous default leading to refusal.
- [X] T029 [P] [US1] Write kubelet capture tests in pkg/kubelet/checkpointapi/capture_test.go, using the fake
  `RuntimeService` from staging/src/k8s.io/cri-api/pkg/apis/testing and registrytest:
  - the phases Capturing→Uploading→Completed, with all status fields set;
  - the local file removed on success **and** on every failure path (US1-AS6);
  - `ArchiveTooLarge` with nothing pushed;
  - no `StopContainer` call for Diagnostic.
- [X] T030 [P] [US1] Write cleanup and TTL tests in pkg/controller/checkpoint/cleanup_test.go:
  - deletion `ttlSecondsAfterCompletion` after `completionTime`;
  - the KCM default used when the field is nil (TG2);
  - manifest DELETE plus an `ArchiveDeleted` event, then the finalizer removed;
  - 404 treated as done;
  - other errors setting `ArchiveCleanupFailed` and retrying.
- [X] T031 [P] [US1] Write Node authorizer tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go and
  graph_populator_test.go:
  - a node can `get` only checkpoints whose `status.nodeName` is itself;
  - `list` and `watch` require the field selector `status.nodeName=<self>`;
  - a node can update or patch `containercheckpoints/status` only for checkpoints assigned to it;
  - everything is denied when the gate is off.
- [X] T032 [P] [US1] Write NodeRestriction tests in plugin/pkg/admission/noderestriction/admission_test.go:
  - status writes are allowed only when `data-model.md → ContainerCheckpoint.nodeName` equals the node;
  - changes to `ContainerCheckpoint.nodeName`, `ContainerCheckpoint.store` or
    `ContainerCheckpoint.archiveSizeLimitBytes` are rejected;
  - backward `ContainerCheckpoint.phase` transitions are rejected.
- [X] T033 [P] [US1] Write admission tests in plugin/pkg/admission/checkpoint/admission_test.go:
  - an empty `storeRef` with no default store is rejected with the message from research R11;
  - a `ClusterCheckpointStore` name that does not exist is rejected;
  - a second `spec.default: true` store is rejected, naming the existing one;
  - everything is a no-op when the gate is off.
- [X] T034 [P] [US1] Write archive subresource tests in pkg/registry/checkpoint/containercheckpoint/archive_test.go:
  - 409 with the exact non-Completed message;
  - 200 with `Content-Type`, `Content-Length` and `Docker-Content-Digest`;
  - 502 with the redacted URL and excerpt;
  - the stream aborted on a mid-stream digest mismatch;
  - a blocked destination refused (the egress transport is used).
- [X] T035 [P] [US1] Write kubectl tests in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go and
  download_test.go:
  - name and container defaulting;
  - parsing a `d` duration;
  - `--wait` exit codes and the failure message format;
  - download writing `FILE.partial` with mode 0600, then renaming it on a match;
  - on a mismatch, removing the partial file and printing `digest mismatch: expected <a>, got <b>`;
  - an existing file refused unless `--overwrite` is set.
- [X] T036 [P] [US1] Write integration tests in test/integration/checkpoint/capture_test.go and rbac_test.go:
  - The API lifecycle, with the controller running and status written under a node identity (exercising
    NodeRestriction).
  - US1-AS3 and US1-AS4.
  - The RBAC matrix:
    - `view` can list and watch but gets Forbidden on `containercheckpoints/archive` (SC-008);
    - `edit` and `admin` can GET the archive;
    - no aggregated role can write `clustercheckpointstores`.
- [X] T037 [P] [US1] Write node e2e tests in test/e2e_node/checkpoint_api_test.go, tagged
  `[Feature:ContainerCheckpointAPI]` and extending the helpers in test/e2e_node/checkpoint_container.go:
  - a Diagnostic capture to an HTTPS test registry reaches `Completed`;
  - the container is still running;
  - the kubelet checkpoints dir is empty afterwards.
- [X] T038 [P] [US1] Write an e2e test in test/e2e/checkpoint/download.go (and register the package in
  test/e2e/e2e_test.go): an `edit` user captures, downloads through the archive subresource, and verifies the digest.

### Implementation for User Story 1

- [X] T039 [US1] In the strategy (pkg/registry/checkpoint/containercheckpoint/strategy.go), add the finalizer
  `data-model.md → Finalizers.checkpoint.k8s.io/archive-cleanup` on create when
  `data-model.md → ContainerCheckpoint.source.pod.name` is set.
- [X] T040 [US1] Implement store resolution in admission, in plugin/pkg/admission/checkpoint/admission.go (research R11
  and R12, data-model §1 rule 6):
  - On containercheckpoints CREATE, resolve `data-model.md → ContainerCheckpoint.storeRef.kind` = `ClusterCheckpointStore`
    together with `ContainerCheckpoint.storeRef.name`, or the default store when `storeRef` is empty.
    - The rejection message names the fix.
  - On clustercheckpointstores CREATE and UPDATE, enforce uniqueness of `data-model.md → ClusterCheckpointStore.spec.default`,
    naming the existing default store.
  - The `CheckpointStore` kind is handled in US4.
- [X] T041 [US1] Implement controller store resolution in pkg/controller/checkpoint/store.go:
  - Resolve the effective ClusterCheckpointStore.
  - On ambiguous defaults, refuse to resolve and set `Ready=False reason=DuplicateDefault` on every store involved.
  - Build `data-model.md → ContainerCheckpoint.store`: endpoint plus `<repositoryPrefix>/<namespace>/<checkpoint-name>`,
    tagged with the UID (research R11).
- [X] T042 [US1] Implement the capture reconciler in pkg/controller/checkpoint/capture.go (research R13, steps 1–3
  and 7):
  - Source validation, which fails `PodNotRunning` or `ContainerNotFound`.
  - Serialization per (pod UID, container): assign `data-model.md → ContainerCheckpoint.nodeName` only to the oldest
    Pending checkpoint.
  - Stamp `ContainerCheckpoint.store` and `ContainerCheckpoint.archiveSizeLimitBytes` from config.
  - Detect `NodeLost` (Node Ready=Unknown beyond the grace period) and `PodGone`, delete any partial upload, then
    advance the queue.
  - Every failure sets `Ready=False` with the reason, records a `CaptureFailed` event, and gives a specific message.
- [X] T043 [US1] Extend the Node authorizer in plugin/pkg/auth/authorizer/node/graph.go, graph_populator.go and
  node_authorizer.go. All of this is gated on `ContainerCheckpointAPI`.
  - Add the containercheckpoint vertex type and the edge containercheckpoint→node, created when `status.nodeName` is
    set.
  - Allow `get` through that edge.
  - Allow `list` and `watch` only with the field selector `status.nodeName=<self>`.
  - Allow `update` and `patch` on `containercheckpoints/status`.
  - Wire the informer handlers where `AddGraphEventHandlers` is called (pkg/kubeapiserver/authorizer/config.go).
- [X] T044 [US1] Extend NodeRestriction in plugin/pkg/admission/noderestriction/admission.go to enforce the
  containercheckpoints/status rules in data-model.md §1 (NodeRestriction paragraph). Those rules cover
  `data-model.md → ContainerCheckpoint.nodeName`, `ContainerCheckpoint.store`,
  `ContainerCheckpoint.archiveSizeLimitBytes` and forward-only `ContainerCheckpoint.phase`.
- [X] T045 [P] [US1] Add a summary reader in pkg/checkpoint/archive/summary.go (TG6). It streams the archive tar and
  extracts:
  - `data-model.md → ContainerCheckpoint.summary.image` from `config.dump`;
  - `ContainerCheckpoint.summary.processCount` from the CRIU process tree in `checkpoint/`.

  `ContainerCheckpoint.summary.runtime` comes from the caller (the CRI `Version()` on the node). Treat the input as
  untrusted: bound entry sizes and fail closed on malformed data.
- [X] T046 [US1] Implement the kubelet uploader in pkg/kubelet/checkpointapi/upload.go and credentials.go:
  - Build the OCI artifact per data-model.md §6, with the annotations `io.kubernetes.checkpoint.namespace`, `.name`,
    `.uid` and `.purpose`.
  - Stream the push through pkg/checkpoint/registry.
  - Return `data-model.md → ContainerCheckpoint.archive.reference`, `ContainerCheckpoint.archive.digest` and
    `ContainerCheckpoint.archive.sizeBytes`.
  - Get default-store credentials from the kubelet credential-provider keyring (pkg/credentialprovider, research
    R10).
- [X] T047 [US1] Implement the kubelet capture worker in pkg/kubelet/checkpointapi/capture.go (research R13, steps
  4–5):
  - For each Pending checkpoint assigned to this node:
    - set `Capturing`;
    - call CRI `CheckpointContainer` into a 0700 directory under the kubelet checkpoints dir, and remove that
      directory in a `defer`;
    - enforce `data-model.md → ContainerCheckpoint.archiveSizeLimitBytes` (failure `ArchiveTooLarge` with a message
      naming the size and the limit);
    - set `Uploading`, then push (T046).
  - On success, set `Completed` with `ContainerCheckpoint.captureTime`, `ContainerCheckpoint.completionTime`,
    `ContainerCheckpoint.archive.origin` = `Captured`, `ContainerCheckpoint.archive.mediaType`, and the summary from
    T045.
  - Record the `Captured`, `Uploaded` and `CaptureFailed` events and the capture metrics.
  - Map any CRI error to `RuntimeError`.
- [X] T048 [US1] Implement the cleanup and TTL reconciler in pkg/controller/checkpoint/cleanup.go (research R15):
  - delete the object `ttlSecondsAfterCompletion` after `completionTime`, using the KCM default when the field is
    nil;
  - on deletion, run the manifest DELETE against `status.store`, emit `ArchiveDeleted`, and remove the
    `archive-cleanup` finalizer;
  - treat 404 as done;
  - on other errors, set `ArchiveCleanupFailed` and back off.
- [X] T049 [US1] Implement the `containercheckpoints/archive` subresource (research R18):
  - Write the streaming REST handler (the `pods/log` pattern) in
    pkg/registry/checkpoint/containercheckpoint/archive.go and register it in the T012 storage provider.
  - Use the default-store credentials file (T023) and the egress transport (T015), and verify the digest while
    streaming.
  - Add `archive` to the long-running subresources in `LongRunningFunc` in pkg/controlplane/apiserver/config.go.
- [X] T050 [US1] Add default RBAC aggregation for containercheckpoints and `containercheckpoints/archive` (`view`,
  `edit` and `admin`, per contracts/checkpoint.k8s.io-v1alpha1.md) in
  plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go.
  - `view` does not get the archive (spec D4).
  - Regenerate plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml with
    `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`.
- [X] T051 [US1] Add the kubectl feature gate `ContainerCheckpoint FeatureGate = "KUBECTL_CONTAINER_CHECKPOINT"` in
  staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go, and register the `checkpoint` command behind it in
  staging/src/k8s.io/kubectl/pkg/cmd/cmd.go.
- [X] T052 [US1] Implement `kubectl checkpoint` capture in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go
  and duration.go, per contracts/kubectl-checkpoint.md:
  - Arguments and flags: `POD`, `-c`, `-n`, `--cluster-store`, `--ttl`, `--name`, `--wait`, `--timeout` and `-o`.
  - Container defaulting works as in `kubectl exec`.
  - Durations accept a `d` suffix.
  - The other flags arrive with US4, US5 and US7 (TG3).
- [X] T053 [US1] Implement `kubectl checkpoint download NAME -o FILE [--overwrite]` in
  staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go, exactly as contracts/kubectl-checkpoint.md specifies
  (Download steps 1–4).

**Checkpoint**: US1 works on its own. It must not merge without US6 (TG4).

---

## Phase 4: User Story 2 - Restore a checkpoint into new Pods, including in another namespace (Priority: P1)

**Goal**: A container with `restoreFrom` starts from a Completed checkpoint through the new CRI `RestoreContainer`,
never cold. Cross-namespace restore requires a `CheckpointRestoreGrant` in the source namespace. Archives are cached
per node and their digest is verified.

**Independent Test**: Run quickstart scenario 2.

1. Checkpoint a counter app in `match-staging`.
2. Create a Deployment in `match-prod` with `restoreFrom`. Pod creation is rejected with the grant message.
3. Add the grant. The replicas resume the counter, each has a `Restored` event, and there is one blob GET per node.

**Merge gate**: Do not merge without Phase 5 (US3) (TG5).

### Tests for User Story 2 ⚠️

- [X] T054 [P] [US2] Write Pod validation tests in pkg/apis/core/validation/validation_test.go:
  - `restoreFrom` is accepted on `containers[]` and `initContainers[]`;
  - it is rejected on `ephemeralContainers[]` with `restoreFrom is not supported for ephemeral containers` (TG1);
  - `image` is still required;
  - it is immutable on Pod update;
  - it is mutable in Pod templates.
- [X] T055 [P] [US2] Write tests in pkg/api/pod/util_test.go for `dropDisabledPodFields`: the field is dropped on
  create when the gate is off, preserved when the old Pod used it, and the same holds for templates.
- [X] T056 [P] [US2] Write CheckpointRestoreGrant validation tests in pkg/apis/checkpoint/validation/validation_test.go.
  - `from`: 1..64 entries; duplicate namespaces and invalid DNS labels are rejected.
  - `checkpointNames`: at most 64 entries; duplicates are rejected.
- [X] T057 [P] [US2] Write admission tests in plugin/pkg/admission/checkpoint/admission_test.go for Pod CREATE:
  - same-namespace references are always admitted;
  - a cross-namespace reference without a grant is rejected with the exact message from
    contracts/checkpoint.k8s.io-v1alpha1.md;
  - grants with empty `checkpointNames` and with a named checkpoint both match;
  - a grant listing a different namespace does not match.
- [X] T058 [P] [US2] Write Node authorizer tests in plugin/pkg/auth/authorizer/node/graph_test.go and
  node_authorizer_test.go:
  - the pod→containercheckpoint edge exists only for a permitted reference;
  - adding a grant adds the edge, and deleting it removes the edge;
  - a node with a bound Pod can `get` a permitted checkpoint and is Forbidden otherwise.
- [X] T059 [P] [US2] Write kubelet restore tests in pkg/kubelet/checkpointapi/restore_test.go and
  pkg/kubelet/kuberuntime/kuberuntime_container_test.go:
  - Waiting reasons and events:
    - NotFound or not Completed → `CheckpointNotReady`;
    - Forbidden → `CheckpointAccessDenied`, with the event text from contracts/pod-restorefrom.md;
    - a digest mismatch → `RestoreFailed` with both digests.
  - Never a cold start:
    - CRI `Unimplemented` → `RestoreFailed`, and `CreateContainer` is never called;
    - `DeadlineExceeded` → `RestoreFailed: runtime did not restore within <d>`;
    - the gate off on the node → `RestoreFailed`, naming the gate, and no cold start.
  - Other behaviour:
    - `RestoreImageDiffers` is emitted;
    - `Restored` is emitted on success;
    - the `ContainerConfig` sent to `RestoreContainer` equals the cold-start config, including env, volumes and the
      ServiceAccount token (US2-AS6).
- [X] T060 [P] [US2] Write restore cache tests in pkg/kubelet/checkpointapi/cache_test.go:
  - LRU eviction by bytes;
  - concurrent requests for the same digest fetch once;
  - an archive larger than the cache is used, then deleted;
  - the directory mode is 0700;
  - reclaim on nodefs pressure.
- [X] T061 [P] [US2] Write a CRI client test in staging/src/k8s.io/cri-client/pkg/remote_runtime_test.go:
  `RestoreContainer` passes the request through, sets a deadline and maps errors.
- [X] T062 [P] [US2] Write an integration test in test/integration/checkpoint/restore_grant_test.go (SC-008):
  - ReplicaSet Pod creation is rejected without a grant and admitted after one;
  - with a Pod bound to the node, the node identity can GET the referenced checkpoint only through a permitted edge;
  - revoking the grant removes access.
- [X] T063 [P] [US2] Extend test/e2e_node/checkpoint_api_test.go:
  - restore a counter app and observe the resumed state and the `Restored` event;
  - two Pods on one node fetch the archive once.

  Use the fake-runtime path until real runtimes ship `RestoreContainer` (quickstart prerequisites).
- [X] T064 [P] [US2] Write an e2e test in test/e2e/checkpoint/restore.go: a cross-namespace restore is rejected without
  a grant and succeeds with one.

### Implementation for User Story 2

- [X] T065 [US2] Add `RestoreFrom *ContainerCheckpointReference` with the next free protobuf tag and
  `+featureGate=ContainerCheckpointAPI`, per contracts/pod-restorefrom.md:
  - On `Container` in staging/src/k8s.io/api/core/v1/types.go and pkg/apis/core/types.go.
  - On `EphemeralContainerCommon` in both files, for struct parity (TG1).
  - The fields cite `data-model.md → restoreFrom.name` and `data-model.md → restoreFrom.namespace`. The namespace is
    not defaulted into the object.
- [X] T066 [US2] Implement Pod validation in pkg/apis/core/validation/validation.go:
  - validate `data-model.md → restoreFrom.name` and `data-model.md → restoreFrom.namespace`;
  - forbid the field on ephemeral containers (TG1);
  - make it immutable in Pod update validation.
- [X] T067 [US2] Drop `restoreFrom` in `dropDisabledPodFields` in pkg/api/pod/util.go: the field is removed when the
  gate is off, unless the old Pod or template used it.
- [X] T068 [US2] Add the `CheckpointRestoreGrant` types to staging/src/k8s.io/api/checkpoint/v1alpha1/types.go and
  pkg/apis/checkpoint/types.go. The fields cite `data-model.md → CheckpointRestoreGrant.spec.from[].namespace`
  (`listType=map`, key `namespace`) and `data-model.md → CheckpointRestoreGrant.spec.checkpointNames`
  (`listType=set`).
- [X] T069 [US2] Implement grant validation in pkg/apis/checkpoint/validation/validation.go for
  `data-model.md → CheckpointRestoreGrant.spec.from[].namespace` and
  `data-model.md → CheckpointRestoreGrant.spec.checkpointNames`.
- [X] T070 [US2] Add the grant registry and wiring:
  - pkg/registry/checkpoint/checkpointrestoregrant/strategy.go and storage/storage.go, with the short name
    `ckptgrant`;
  - add it to pkg/registry/checkpoint/rest/storage_checkpoint.go;
  - etcd fixtures in test/integration/etcd/data.go.
- [X] T071 [US2] Add the CRI `RestoreContainer` RPC, `RestoreContainerRequest` and `RestoreContainerResponse` to
  staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto, exactly as contracts/cri-restorecontainer.md specifies,
  including the comments.
  - Add `RestoreContainer` to `RuntimeService` in staging/src/k8s.io/cri-api/pkg/apis/services.go.
- [X] T072 [US2] Run `make update` to regenerate:
  - core/v1 protobuf, openapi and applyconfigurations;
  - the grant clients, informers and listers;
  - `api.pb.go`;
  - the API testdata fixtures.
- [X] T073 [US2] Implement `RestoreContainer` everywhere `CheckpointContainer` is implemented:
  - staging/src/k8s.io/cri-client/pkg/remote_runtime.go, which requires a deadline;
  - staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go;
  - pkg/kubelet/metrics/cri/instrumented_services.go;
  - any other `internalapi.RuntimeService` implementer; find them with `grep -rn "CheckpointContainer(ctx"`.
- [X] T074 [US2] Implement the Pod CREATE grant check in plugin/pkg/admission/checkpoint/admission.go (research R3.1).
  - For each `restoreFrom` whose namespace differs from the Pod's, require a grant matching
    `data-model.md → CheckpointRestoreGrant.spec.from[].namespace` and
    `data-model.md → CheckpointRestoreGrant.spec.checkpointNames`, using a grant lister.
  - The rejection message follows the contract.
- [X] T075 [US2] Add restore edges to the Node authorizer in plugin/pkg/auth/authorizer/node/graph.go and
  graph_populator.go (research R3.2):
  - a pod→containercheckpoint edge for each permitted `restoreFrom`;
  - watch CheckpointRestoreGrants and recompute affected edges when a grant is added, updated or removed.
- [X] T076 [US2] Add the KubeletConfiguration field `checkpointRestoreCacheMaxBytes`, default 20 GiB:
  - in pkg/kubelet/apis/config/types.go and staging/src/k8s.io/kubelet/config/v1beta1/types.go;
  - with the default in pkg/kubelet/apis/config/v1beta1/defaults.go;
  - with validation in pkg/kubelet/apis/config/validation/validation.go.

  Run `make update` and refresh the kubelet config scheme testdata.
- [X] T077 [US2] Implement the restore cache in pkg/kubelet/checkpointapi/cache.go:
  - It lives at `/var/lib/kubelet/checkpoint-cache/<digest>`, with mode 0700.
  - It is LRU-bounded by `checkpointRestoreCacheMaxBytes`, and concurrent fetches of the same digest are coalesced.
  - Register it as reclaimable on nodefs pressure with the eviction manager in pkg/kubelet/eviction, wired in
    pkg/kubelet/kubelet.go.
- [X] T078 [US2] Implement restore preparation in pkg/kubelet/checkpointapi/restore.go:
  - Resolve the checkpoint. `restoreFrom.namespace` falls back to the Pod namespace at read time.
  - Map errors to waiting reasons:
    - NotFound or not Completed → `CheckpointNotReady`;
    - Forbidden → `CheckpointAccessDenied`, with the event naming the missing grant.
  - Fetch the archive through the cache with the default-store keyring credentials.
  - Verify `data-model.md → ContainerCheckpoint.archive.digest` while streaming.
  - Extract into a per-restore directory.
- [X] T079 [US2] Add the restore branch to `startContainer` in pkg/kubelet/kuberuntime/kuberuntime_container.go
  (research R14, contracts/cri-restorecontainer.md "Kubelet obligations"):
  - When the gate is off on the node, fail with `RestoreFailed`, naming the gate.
  - Otherwise:
    1. prepare the restore (T078);
    2. generate `ContainerConfig` exactly as for a cold start;
    3. call the privilege pre-check hook (US3, T088);
    4. emit `RestoreImageDiffers` if the image differs;
    5. call `RestoreContainer` with a deadline, then `StartContainer`;
    6. emit `Restored` and record restore metrics.
  - Never call `CreateContainer` for a container with `restoreFrom`.
  - Add the typed errors for the waiting reasons in pkg/kubelet/container/sync_result.go.
- [X] T080 [US2] Add the expiring-in-use warning to pkg/controller/checkpoint/cleanup.go (research R15):
  - Index the `restoreFrom` references of Pods and of the Pod templates of Deployments, ReplicaSets, StatefulSets,
    DaemonSets, Jobs and CronJobs.
  - Emit `Warning CheckpointExpiringInUse` 24 h before TTL deletion.
  - Add the needed list and watch permissions to the controller role in controller_policy.go.
- [X] T081 [US2] Add grant RBAC aggregation in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:
  - `view` and `edit`: `get`, `list` and `watch` on `checkpointrestoregrants`;
  - `admin`: all verbs.

  Regenerate testdata/cluster-roles.yaml.

**Checkpoint**: Restore works end-to-end for archives that are no broader than the Pod. Merge only together with US3.

---

## Phase 5: User Story 3 - Restored containers never exceed the privileges their Pod was admitted with (Priority: P1)

**Goal**: The kubelet treats `spec.dump` and `config.dump` as untrusted. Restore fails with
`RestoreSettingsExceedPod`, listing every differing dimension, when the archive needs anything that the admitted Pod
did not allow. Mounts come only from Pod volumes.

**Independent Test**: Run quickstart scenario 3. An archive pushed with `oras` and recording `privileged`,
`CAP_SYS_ADMIN` and a `/host` bind mount is imported into a `restricted` PSA namespace and restored. The container
waits with `RestoreSettingsExceedPod`, the event lists the three dimensions, and `crictl ps -a` shows no running
container.

### Tests for User Story 3 ⚠️

- [X] T082 [P] [US3] Add fixtures under pkg/checkpoint/archive/testdata/:
  - baseline `spec.dump` and `config.dump` from containerd 2.x and CRI-O ≥ 1.25;
  - one over-privileged variant per research R7 dimension: privileged, an added capability, a different
    uid/gid/supplemental groups, `no_new_privs=false`, seccomp unconfined, AppArmor unconfined, an SELinux label,
    host network/PID/IPC, a `/host` bind mount, and a mount with no Pod volume;
  - malformed and missing `spec.dump`.
- [X] T083 [P] [US3] Write comparison tests in pkg/checkpoint/archive/compare_test.go:
  - every dimension is detected on its own;
  - several dimensions are all listed, in the event format from contracts/pod-restorefrom.md;
  - equal or narrower archives pass;
  - malformed or missing input fails closed as `RestoreFailed`, never as a pass.
- [X] T084 [P] [US3] Extend pkg/kubelet/kuberuntime/kuberuntime_container_test.go:
  - a pre-check failure gives the waiting reason `RestoreSettingsExceedPod` and an event, and `RestoreContainer` is
    never called;
  - `ContainerConfig.Mounts` come only from the Pod volume mounts.
- [X] T085 [P] [US3] Extend test/e2e_node/checkpoint_api_test.go (SC-007): an over-privileged archive is restored
  under `privileged`, `baseline` and `restricted` PSA namespaces with a narrower Pod security context, and in each
  case the result is `RestoreSettingsExceedPod` with no container running.

### Implementation for User Story 3

- [X] T086 [US3] Implement the archive reader in pkg/checkpoint/archive/reader.go:
  - parse `spec.dump` with the vendored `opencontainers/runtime-spec`, and `config.dump`, from an extracted directory
    or a tar stream;
  - bound sizes;
  - unknown, missing or malformed data is an error (fail closed).
- [X] T087 [US3] Implement `Compare(archive, *runtimeapi.ContainerConfig, *runtimeapi.PodSandboxConfig) []Violation`
  in pkg/checkpoint/archive/compare.go, covering every dimension in research R7:
  - for capabilities, the archive's set must be a subset of the admitted set;
  - uid, gid and supplemental groups must be equal;
  - seccomp, AppArmor and SELinux must be equal or stricter;
  - for mounts, every recorded destination must map to a Pod volume mount at the same path.

  Violations render as `<dimension> (archive=<a>, pod=<b>)`.
- [X] T088 [US3] Wire the pre-check into the restore branch in pkg/kubelet/kuberuntime/kuberuntime_container.go, after
  extraction and before `RestoreContainer`:
  - on violations, set the waiting reason `RestoreSettingsExceedPod`, emit a `Warning RestoreSettingsExceedPod` event
    listing all dimensions, and record metric result `settings_exceed_pod`;
  - assert that no mount source is ever read from the archive.

**Checkpoint**: US2 and US3 together are mergeable as slice 2, together with US4 and US8.

---

## Phase 6: User Story 4 - Bring your own registry with self-service troubleshooting (Priority: P2)

**Goal**: Namespace admins create CheckpointStores with dockerconfigjson credentials. Every store, namespace or
cluster, is probed on creation and periodically, with specific `Ready` reasons and sanitized messages. Checkpoints
can target a namespace store.

**Independent Test**: Run quickstart scenario 4:

- a wrong password gives `AuthFailed` within 60 s, with the URL, `HTTP 401` and an excerpt;
- `https://169.254.169.254` gives `DestinationNotAllowed`, naming the link-local rule;
- `http://` is rejected at create;
- fixing the Secret gives `Ready=True`;
- a checkpoint that references the store is uploaded there.

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Write CheckpointStore validation tests in pkg/apis/checkpoint/validation/validation_test.go:
  - an `http://` endpoint, userinfo, a path or a query are rejected;
  - the repository grammar is enforced;
  - `caBundle` must be at most 64 KiB and parse;
  - the credentials Secret name is required.
- [X] T090 [P] [US4] Write probe tests in pkg/controller/checkpoint/probe_test.go against registrytest and the egress
  transport:
  - each reason in the research R16 table;
  - the message format `<METHOD> <redacted-url>: HTTP <status>: <≤1 KiB sanitized body>`;
  - `lastProbeTime` is always set;
  - a Secret fix flips the store to `Ready=True` on the next probe;
  - a redirect or token realm on a blocked IP gives `DestinationNotAllowed`;
  - the 10 s per-request timeout gives `Unreachable`;
  - `DuplicateDefault` is reported.
- [X] T091 [P] [US4] Write admission tests in plugin/pkg/admission/checkpoint/admission_test.go: `storeRef.kind:
  CheckpointStore` must name an existing store in the checkpoint's namespace.
- [X] T092 [P] [US4] Write Node authorizer tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go for the
  edges secret→checkpointstore→containercheckpoint→node (capture) and secret→checkpointstore→containercheckpoint→pod
  (restore). Secrets of unrelated stores stay Forbidden.
- [X] T093 [P] [US4] Write an integration test in test/integration/checkpoint/store_test.go:
  - the probe outcome arrives within one interval against registrytest (loopback allowed through
    `EgressAllowedCIDRs`);
  - a checkpoint whose `storeRef` is a namespace store is stamped with that store's path.
- [X] T094 [P] [US4] Extend pkg/kubelet/checkpointapi/capture_test.go: an upload to a namespace store uses the
  credentials from that store's Secret, and the default-store keyring is not used.

### Implementation for User Story 4

- [X] T095 [US4] Add the `CheckpointStore` type, plus `CheckpointStoreSpec` and `LocalSecretReference`, to
  staging/src/k8s.io/api/checkpoint/v1alpha1/types.go and pkg/apis/checkpoint/types.go. The fields cite:
  - `data-model.md → CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`,
    `CheckpointStore.spec.credentialsSecretRef.name` and `CheckpointStore.spec.caBundle`;
  - `CheckpointStore.status.conditions` and `CheckpointStore.status.lastProbeTime`.
- [X] T096 [US4] Implement CheckpointStore validation in pkg/apis/checkpoint/validation/validation.go for
  `data-model.md → CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`,
  `CheckpointStore.spec.credentialsSecretRef.name` and `CheckpointStore.spec.caBundle`.
- [X] T097 [US4] Add the CheckpointStore registry and wiring:
  - pkg/registry/checkpoint/checkpointstore/strategy.go and storage/storage.go, with the short name `ckptstore`;
  - add it to the storage provider;
  - printer columns in pkg/printers/internalversion/printers.go;
  - etcd fixtures in test/integration/etcd/data.go.

  Run `make update`.
- [X] T098 [US4] Extend admission store resolution in plugin/pkg/admission/checkpoint/admission.go: resolve
  `data-model.md → ContainerCheckpoint.storeRef.kind` = `CheckpointStore` with `ContainerCheckpoint.storeRef.name` in
  the checkpoint's own namespace.
- [X] T099 [US4] Add the namespace-store branch to controller store resolution in pkg/controller/checkpoint/store.go.
  `data-model.md → ContainerCheckpoint.store` becomes `<endpoint>/<repository>/<checkpoint-name>:<uid>` (research
  R11).
- [X] T100 [P] [US4] Add a dockerconfigjson credential helper in pkg/checkpoint/registry/credentials.go. It parses a
  `kubernetes.io/dockerconfigjson` Secret or file and picks the entry for the store host. A missing or wrong-type
  Secret, or a Secret with no entry for the host, gives a typed error that maps to `InvalidCredentialsSecret`.
- [X] T101 [US4] Implement the store probe reconciler in pkg/controller/checkpoint/probe.go (research R16) for
  CheckpointStore and ClusterCheckpointStore:
  - Probe on create, on a change to the referenced Secret, and every `StoreProbeInterval`.
  - Credentials:
    - namespace stores use the T100 helper on `data-model.md → CheckpointStore.spec.credentialsSecretRef.name`;
    - cluster stores use `DefaultStoreCredentialsFile`.
  - Use `data-model.md → CheckpointStore.spec.caBundle` for TLS.
  - Each request has a 10 s timeout.
  - Write `data-model.md → CheckpointStore.status.conditions` and `CheckpointStore.status.lastProbeTime`, and record
    the probe metrics.
- [X] T102 [US4] Extend the Node authorizer in plugin/pkg/auth/authorizer/node/graph.go, graph_populator.go and
  node_authorizer.go:
  - add the checkpointstore vertex and the edges checkpointstore→containercheckpoint and secret→checkpointstore;
  - allow `get` on graph-reachable `checkpointstores` and `secrets`.
- [X] T103 [US4] Have the kubelet read namespace-store credentials in pkg/kubelet/checkpointapi/credentials.go through
  T100, for both capture (T046) and restore (T078). Fetch the store and its Secret through the Node-authorizer edges.
- [X] T104 [US4] Use namespace-store credentials, through T100 and a kube-apiserver loopback client, for archive
  download in pkg/registry/checkpoint/containercheckpoint/archive.go and for cleanup in
  pkg/controller/checkpoint/cleanup.go.
- [X] T105 [US4] Add `checkpointstores` RBAC aggregation in
  plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:
  - `view` and `edit`: `get`, `list` and `watch`;
  - `admin`: all verbs.

  Regenerate the fixtures. Then add `--store NAME` (mutually exclusive with `--cluster-store`) to
  staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go.

**Checkpoint**: US4 works on its own on top of US1.

---

## Phase 7: User Story 5 - Forensic capture by security responders, preserved for the retention period (Priority: P2)

**Goal**: Only holders of `containercheckpoints/forensic` can create Forensic checkpoints. These go to the operator's
forensic store, carry a hold and retention, and can't be deleted, shortened or altered by namespace users. The
`checkpoint-responder` role grants forensic capture, viewing, download and retention extension only.

**Independent Test**: Run quickstart scenario 5.

- As the responder: `--forensic --retain 400d --wait`.
- As the `payments` admin: delete the checkpoint, remove the finalizer and lower the retention. Each is denied,
  naming `release`.
- The responder can extend the retention.
- The responder's Diagnostic create is denied (`containercheckpoints/capture`).

### Tests for User Story 5 ⚠️

- [X] T106 [P] [US5] Write the admission forensic matrix (SC-009) in plugin/pkg/admission/checkpoint/admission_test.go:
  - Creating a Forensic checkpoint:
    - `edit` or `admin` is denied, naming `containercheckpoints/forensic`;
    - the responder is allowed;
    - the responder is denied for Diagnostic or Migration (`capture`).
  - Under the hold:
    - admin DELETE, `forensic-hold` removal, a retention decrease and any other spec change are denied without
      `release`;
    - a responder retention increase is allowed;
    - status writes by the controller and the node are exempt.
  - Stores:
    - Forensic with `CheckpointStore` is rejected;
    - Forensic must name a store with the `forensic` or `default` role;
    - a second `spec.forensic: true` store is rejected.
- [X] T107 [P] [US5] Write retention tests in pkg/controller/checkpoint/retention_test.go:
  - `retainUntil` = captureTime + retentionSeconds, recomputed when retention is extended;
  - the hold is removed only after `retainUntil`;
  - the cleanup reconciler never deletes an archive while the hold is present.
- [X] T108 [P] [US5] Write an integration test in test/integration/checkpoint/forensic_test.go with real bootstrap
  RBAC: a responder bound cluster-wide, and the namespace `admin` as the actor for every denial.
- [X] T109 [P] [US5] Extend staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go:
  - `--forensic --retain 400d` gives `retentionSeconds=34560000`;
  - `--retain` without `--forensic` is an error;
  - `--store` or `--ttl` with `--forensic` is an error;
  - `--migrate` with `--forensic` is an error.

### Implementation for User Story 5

- [X] T110 [US5] Add the finalizer `data-model.md → Finalizers.checkpoint.k8s.io/forensic-hold` on create when
  `data-model.md → ContainerCheckpoint.purpose` is `Forensic`, in
  pkg/registry/checkpoint/containercheckpoint/strategy.go.
- [X] T111 [US5] Implement the virtual subresource checks in plugin/pkg/admission/checkpoint/admission.go (data-model
  §1 rule 5, and the Finalizers admission rules):
  - authorizer checks for `<verb> containercheckpoints/capture` on non-forensic create, update and delete;
  - `create` and `update` on `containercheckpoints/forensic`;
  - `release` on `containercheckpoints/forensic` for DELETE, hold removal, a `ContainerCheckpoint.retentionSeconds`
    decrease or any other spec change while the hold is present;
  - denial messages name the missing verb and subresource.
- [X] T112 [US5] Implement the forensic store rules in plugin/pkg/admission/checkpoint/admission.go (data-model §1
  rule 3):
  - `data-model.md → ContainerCheckpoint.purpose` = `Forensic` requires a resolved store with
    `data-model.md → ClusterCheckpointStore.spec.forensic` or `ClusterCheckpointStore.spec.default`;
  - enforce uniqueness of `ClusterCheckpointStore.spec.forensic`, naming the existing store.
- [X] T113 [US5] Update the controller:
  - Forensic store resolution in pkg/controller/checkpoint/store.go: the store with `spec.forensic`, otherwise the
    default.
  - A retention reconciler in pkg/controller/checkpoint/retention.go:
    - compute `data-model.md → ContainerCheckpoint.retainUntil` from `ContainerCheckpoint.captureTime` and
      `ContainerCheckpoint.retentionSeconds`;
    - remove `forensic-hold` after the deadline.
  - Guard pkg/controller/checkpoint/cleanup.go so that it does nothing while the hold is present (FR-032).
- [X] T114 [US5] Update RBAC in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go, per
  contracts/checkpoint.k8s.io-v1alpha1.md:
  - add `create update patch delete` on `containercheckpoints/capture` to `edit` and `admin`;
  - add the new non-aggregated ClusterRole `checkpoint-responder`;
  - add `capture` and `release` on `containercheckpoints/forensic` to the controller role in controller_policy.go.

  Regenerate the fixtures.
- [X] T115 [US5] Add `--forensic` and `--retain DURATION` to
  staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go, with the flag conflicts from
  contracts/kubectl-checkpoint.md.

**Checkpoint**: Forensic capture works on its own on top of US1, and is mergeable as slice 3.

---

## Phase 8: User Story 6 - Opt a workload out of checkpointing entirely (Priority: P2)

**Goal**: `checkpoint.k8s.io/policy: Never` on a Pod annotation or a Namespace label blocks capture for every purpose
and every requester. It is checked by the controller at assignment and again by the kubelet immediately before the CRI
call, using fresh reads.

**Independent Test**: Run quickstart scenario 6. Diagnostic, Migration and Forensic captures of an annotated Pod, and
then of a Pod in a labelled namespace, all end `Failed/PolicyNever`. There are no new registry manifests and no
node-local files.

### Tests for User Story 6 ⚠️

- [X] T116 [P] [US6] Write policy tests in pkg/checkpoint/policy/policy_test.go: the Pod annotation, the namespace
  label, both together, and other values being ignored. The namespace label wins regardless of the Pod annotation.
- [X] T117 [P] [US6] Extend pkg/controller/checkpoint/capture_test.go: `PolicyNever` fail-fast for each purpose, with
  no `nodeName` assigned.
- [X] T118 [P] [US6] Extend pkg/kubelet/checkpointapi/capture_test.go for US6-AS4: the annotation or label is added
  after assignment. The fresh GET is detected, `CheckpointContainer` is never called, and nothing is written.
- [X] T119 [P] [US6] Extend plugin/pkg/auth/authorizer/node/node_authorizer_test.go: a node can `get namespaces/<ns>`
  only while it has an assigned checkpoint in `<ns>`.
- [X] T120 [P] [US6] Write the integration policy matrix (SC-006) in test/integration/checkpoint/policy_test.go:
  - every purpose;
  - every requester: `edit`, and the responder identity when US5 is present;
  - both the Pod and the namespace marker;
  - the expected result in each case is `Failed/PolicyNever` with no registry writes.
- [X] T121 [P] [US6] Extend test/e2e_node/checkpoint_api_test.go: a Pod annotated `Never` ends `PolicyNever`, and the
  checkpoints dir stays empty.

### Implementation for User Story 6

- [X] T122 [US6] Implement pkg/checkpoint/policy/policy.go: `IsNever(pod *v1.Pod, ns *v1.Namespace) bool` for
  `data-model.md → Policy markers.checkpoint.k8s.io/policy`. Only the exact value `Never` matters.
- [X] T123 [US6] Add the policy check to pkg/controller/checkpoint/capture.go before assignment, failing `PolicyNever`
  with `Ready=False` and a `CaptureFailed` event.
- [X] T124 [US6] Extend the Node authorizer in plugin/pkg/auth/authorizer/node/graph.go, graph_populator.go and
  node_authorizer.go (research R5):
  - add the namespace vertex and the edge namespace→containercheckpoint→node;
  - allow `get namespaces/<ns>` through that edge.
- [X] T125 [US6] In pkg/kubelet/checkpointapi/capture.go, immediately before CRI `CheckpointContainer`, do a fresh
  `GET` (not from a cache) of the Pod and the Namespace and evaluate T122. On `Never`, fail with `PolicyNever` and
  write nothing.

**Checkpoint**: US1 and US6 together form slice 1 (the MVP that can merge).

---

## Phase 9: User Story 7 - Move a preempted Job to another node (Priority: P3)

**Goal**: For opted-in Jobs, a termination-notice taint triggers a Migration checkpoint. The container stops only after
the upload succeeds, and then the Pod is evicted. The Job's replacement Pod restores on another node, or starts cold if
the checkpoint failed.

**Independent Test**: Run quickstart scenario 7. A Job annotated `checkpoint.k8s.io/migrate-container: trainer` is on
a node that is tainted with `checkpoint.k8s.io/termination-notice`. Expect a Completed Migration checkpoint, then the
eviction. The replacement Pod has `restoreFrom` and anti-affinity to the old node, and it resumes.

### Tests for User Story 7 ⚠️

- [X] T126 [P] [US7] Write preemption tests in pkg/controller/checkpoint/preemption_test.go:
  - only taints listed in `TerminationNoticeTaints` trigger;
  - only opted-in Pods are captured;
  - Pods with `PolicyNever` are skipped (US6-AS3);
  - the checkpoint is named `<pod>-migrate-<hash>` with the Pod as owner, and the Pod gets the annotation
    `data-model.md → Policy markers.checkpoint.k8s.io/migration-checkpoint`;
  - the Pod is evicted through `pods/eviction` after `Completed`.
- [X] T127 [P] [US7] Write Job controller tests in pkg/controller/job/job_controller_test.go:
  - the replacement waits at most 120 s for a terminal checkpoint;
  - `Completed` injects `restoreFrom` into the named container and adds a required anti-affinity to the old hostname;
  - `Failed` gives a normal cold Pod;
  - with the gate off, behaviour is unchanged.
- [X] T128 [P] [US7] Extend pkg/kubelet/checkpointapi/capture_test.go:
  - for Migration, `StopContainer` is called only after the manifest PUT succeeds;
  - when the upload fails, the container keeps running;
  - the controller marks `UploadIncomplete` when the node goes away mid-upload (pkg/controller/checkpoint/capture_test.go).
- [X] T129 [P] [US7] Extend staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go: `--migrate` sets
  `purpose: Migration`.

### Implementation for User Story 7

- [X] T130 [US7] In pkg/kubelet/checkpointapi/capture.go, for `data-model.md → ContainerCheckpoint.purpose` =
  `Migration`, stop the container through the CRI only after the manifest PUT succeeds, and never before.
- [X] T131 [US7] Update pkg/controller/checkpoint/capture.go:
  - evict the source Pod through `pods/eviction` after a Migration checkpoint is `Completed`;
  - fail with `UploadIncomplete` when the node is lost during the upload of a Migration checkpoint.
- [X] T132 [US7] Implement the preemption hook in pkg/controller/checkpoint/preemption.go (research R17):
  - handle Node taints in `TerminationNoticeTaints`;
  - opt in through `data-model.md → Policy markers.checkpoint.k8s.io/migrate-container`;
  - skip Pods where T122 reports `Never`;
  - create the Migration checkpoint with the Pod as owner;
  - annotate the Pod with `data-model.md → Policy markers.checkpoint.k8s.io/migration-checkpoint`.
- [X] T133 [US7] Implement replacement wiring in pkg/controller/job/job_controller.go, gated on
  `ContainerCheckpointAPI`:
  - when a failed Pod carries `checkpoint.k8s.io/migration-checkpoint`, wait (at most 120 s) for the checkpoint to
    become terminal;
  - inject `restoreFrom` and the node anti-affinity on `Completed`, and create a cold Pod otherwise;
  - grant the job-controller role `get list watch` on `containercheckpoints` in
    plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go, and regenerate the fixtures.
- [X] T134 [US7] Add `--migrate` (mutually exclusive with `--forensic`) to
  staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go.

**Checkpoint**: Migration works on top of US1, US2 and US3, and is mergeable as slice 4.

---

## Phase 10: User Story 8 - Import a checkpoint built elsewhere (Priority: P3)

**Goal**: Register an existing OCI artifact, by digest, inside a store the checkpoint may use as a Completed
checkpoint, without capturing anything. The cluster never deletes the external artifact.

**Independent Test**: Run quickstart scenario 8.

1. `oras push` a `crictl checkpoint` tar into the team store, then import it by digest. It becomes `Completed` with an
   `Imported` event.
2. A reference outside the prefix is rejected, naming the prefix.
3. After the delete, `oras manifest fetch` still succeeds.
4. Restoring the import applies the US3 checks.

### Tests for User Story 8 ⚠️

- [X] T135 [P] [US8] Write import admission tests in plugin/pkg/admission/checkpoint/admission_test.go:
  - a reference with a different host is rejected;
  - a path outside `<repository>/` is rejected;
  - for the default store, a path outside `<repositoryPrefix>/<namespace>/` is rejected;
  - a reference without a digest is rejected;
  - each message names the allowed prefix.
- [X] T136 [P] [US8] Write import reconciler tests in pkg/controller/checkpoint/import_test.go against registrytest:
  - success records the archive and summary, with origin `Imported`, plus the `Imported` event;
  - `ImportNotFound`, `ImportAccessDenied`, `ImportWrongMediaType`, `ImportTooLarge` and `DestinationNotAllowed`.
- [X] T137 [P] [US8] Write an integration test in test/integration/checkpoint/import_test.go (SC-011):
  - deleting an imported checkpoint leaves the registry manifest in place;
  - deleting a captured checkpoint removes it.

### Implementation for User Story 8

- [X] T138 [US8] Implement the import prefix check in plugin/pkg/admission/checkpoint/admission.go (data-model §1 rule
  7):
  - parse `data-model.md → ContainerCheckpoint.source.import.reference` with `distribution/reference`;
  - require that it is canonical, includes a digest, and has a host equal to the store host;
  - require that the path starts with `data-model.md → CheckpointStore.spec.repository` plus `/`, or for the default
    store with `ClusterCheckpointStore.spec.repositoryPrefix` + `/<namespace>/`.
- [X] T139 [US8] Implement the import reconciler in pkg/controller/checkpoint/import.go:
  - Fetch the manifest through the egress transport, using the store's credentials (T100, or the default credentials
    file).
  - Verify the `artifactType` and the layer media type against `data-model.md → ContainerCheckpoint.archive.mediaType`,
    and the size against the configured maximum.
  - Stream the layer through pkg/checkpoint/archive (T045) to compute the summary.
  - Set `data-model.md → ContainerCheckpoint.archive.origin` = `Imported`, plus `ContainerCheckpoint.archive.reference`,
    `ContainerCheckpoint.archive.digest`, `ContainerCheckpoint.archive.sizeBytes`, the summary and `Completed`, and
    emit `Imported`.
  - On failure, set the specific `Import*` reasons.
- [X] T140 [US8] Update pkg/controller/checkpoint/cleanup.go to skip the archive DELETE when
  `data-model.md → ContainerCheckpoint.archive.origin` = `Imported` (FR-035, spec D8). Confirm that the strategy
  (T039) adds no `archive-cleanup` finalizer for `source.import`.

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Behaviour across stories, regenerated fixtures, and verification

- [X] T141 [P] Add platform handling in pkg/kubelet/checkpointapi/platform_windows.go and platform_others.go. On
  Windows nodes:
  - capture fails with `RuntimeError` ("checkpoint is not supported on Windows nodes");
  - restore fails with `RestoreFailed`;
  - there is never a cold start.
- [X] T142 [P] Write a feature-gate-off integration test in test/integration/checkpoint/gate_test.go (quickstart
  scenario 10, spec edge case):
  - `restoreFrom` is dropped on create;
  - existing checkpoint objects remain readable after the gate is turned off;
  - the admission plugin and the controller are no-ops;
  - `nodes/checkpoint` behaviour is unchanged (FR-002).
- [X] T143 [P] Write an audit integration test in test/integration/checkpoint/audit_test.go (FR-045): creates,
  updates and deletes of all four kinds, and every archive download, appear in the audit log.
- [X] T144 Run `make update` to regenerate the feature lists in
  test/compatibility_lifecycle/reference/versioned_feature_list.yaml and feature_list.md, plus every other generated
  artifact touched by the stories. Confirm that `git diff` shows no hand-edited generated file.
- [X] T145 Review every user-facing failure message added by this feature for specificity (object, value and fix),
  against AGENTS.md and the data-model.md "Failure reasons" section. Messages live in:
  - plugin/pkg/admission/checkpoint/admission.go;
  - pkg/controller/checkpoint/;
  - pkg/kubelet/checkpointapi/;
  - pkg/checkpoint/egress/;
  - staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/.
- [X] T146 Run `make verify`, which covers boilerplate, API lint, generated code, feature-gate lists and
  import-boss/staging rules. Fix any findings without hand-editing generated files.
- [X] T147 Run the automated validation in quickstart.md: the `make test` targets, `make test-integration
  WHAT=./test/integration/checkpoint` and the node e2e focus `ContainerCheckpointAPI`. Then walk through manual
  scenarios 1–10 and the security regression table for SC-006 to SC-011.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories. T009 (`make update`) gates every task
  that uses generated clients.
- **User stories (Phases 3–10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on all the stories being shipped.

### User Story Dependencies

| Story | Depends on | Notes |
|---|---|---|
| US1 (P1) | Foundational | MVP. Mergeable only together with US6 (TG4). |
| US2 (P1) | Foundational; uses a US1 capture (or a US8 import) to produce a Completed checkpoint for testing | Must merge together with US3 (TG5). T079 calls the hook implemented in T088. |
| US3 (P1) | US2 (restore branch T079, CRI T071–T073) | Release blocker for US2. |
| US4 (P2) | US1 (capture path, store resolution, uploader) | Extends T040, T041, T046, T049 and T048. |
| US5 (P2) | US1 | Extends admission, strategy, controller and RBAC. |
| US6 (P2) | US1 | Ships in the same slice as US1. |
| US7 (P3) | US1, US2, US3, US6 (T122 for the hook skip) | |
| US8 (P3) | US1 (T045, cleanup), US4 (namespace-store credentials T100), US3 (reader for restore of imports) | Import into the default store works without US4. |

### Within Each User Story

- Test tasks are written first and fail before implementation.
- Order: types → `make update` → validation and strategy → admission and authorizer → controller → kubelet →
  kubectl.
- Shared files are edited sequentially across stories. These are never [P] with each other:
  - plugin/pkg/admission/checkpoint/admission.go;
  - plugin/pkg/auth/authorizer/node/*.go;
  - pkg/controller/checkpoint/capture.go and store.go;
  - pkg/kubelet/checkpointapi/capture.go;
  - bootstrappolicy/policy.go;
  - staging/src/k8s.io/api/checkpoint/v1alpha1/types.go.

### Parallel Opportunities

- Phase 1: T002 and T003.
- Phase 2:
  - T011, T013, T014, T015/T016, T017, T018, T023, T025 and T026 run in parallel after T009;
  - T015, T017 and T018 are independent of the API types and can start right after Setup.
- After Phase 2: US1, US4's type and validation work (T095–T097), US5 tests, US6 (T116, T122) and US3's
  pkg/checkpoint/archive work (T082, T083, T086, T087) can proceed in parallel when staffed.
- Within each story, every test task marked [P] runs in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Capture reconciler tests in pkg/controller/checkpoint/capture_test.go"
Task: "Kubelet capture tests in pkg/kubelet/checkpointapi/capture_test.go"
Task: "Cleanup/TTL tests in pkg/controller/checkpoint/cleanup_test.go"
Task: "Node authorizer tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go"
Task: "NodeRestriction tests in plugin/pkg/admission/noderestriction/admission_test.go"
Task: "Archive subresource tests in pkg/registry/checkpoint/containercheckpoint/archive_test.go"
Task: "kubectl tests in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/"

# Independent US1 implementation files that can proceed together:
Task: "Summary reader in pkg/checkpoint/archive/summary.go"                    # T045
Task: "Archive subresource in pkg/registry/checkpoint/containercheckpoint/archive.go"  # T049
Task: "kubectl download in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go"  # T053
```

## Parallel Example: User Story 3

```bash
Task: "Fixtures in pkg/checkpoint/archive/testdata/"            # T082
Task: "Compare tests in pkg/checkpoint/archive/compare_test.go" # T083
Task: "Reader in pkg/checkpoint/archive/reader.go"              # T086 (then T087)
```

---

## Implementation Strategy

### MVP First (US1 + US6 = slice 1)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1). **Validate** it with quickstart scenarios 1, 1b, 1c and 9.
3. Complete Phase 8 (US6). **Validate** it with quickstart scenario 6.
4. Merge slice 1, which is the MVP (milestone 2027-01-26).

### Incremental Delivery

1. Slice 2 (2027-02-23):
   - US2 and US3 together (scenarios 2 and 3);
   - US4 (scenario 4);
   - US8 (scenario 8).
2. Slice 3 (2027-03-09): US5 (scenario 5).
3. Slice 4 (before the v1.39 code freeze): US7 (scenario 7).
4. Polish (Phase 11) before Alpha: run `make verify` and do a full quickstart pass.

### Parallel Team Strategy

After Foundational:

| Developer | Work |
|---|---|
| A | US1, then US6 |
| B | US3's `pkg/checkpoint/archive` (T082–T087), then US2 |
| C | US4 types and probe (T089–T101), then US8 |
| D | US5 once US1's admission and strategy land |

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- The [Story] label maps each task to a spec user story for traceability.
- Never hand-edit generated files; rerun `make update` after any change to types, proto or config.
- Commit after each task or logical group. Each PR slice must be independently testable and stay behind the gate.
- Remind the human author: they are responsible for every submitted change (see CONTRIBUTING.md), and PRs must
  disclose AI use.
