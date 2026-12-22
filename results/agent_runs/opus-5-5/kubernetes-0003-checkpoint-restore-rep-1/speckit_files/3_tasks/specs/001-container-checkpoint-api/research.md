# Research: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Plan**: [plan.md](plan.md)

Each entry resolves an unknown from the plan's Technical Context or a design choice the spec left to planning.
No reviewer was available; every decision below was made by the planner and should be confirmed in KEP/API review.

Repository facts the decisions rest on (verified in this checkout):

- The tree is in the v1.38→v1.39 cycle (`pkg/features/kube_features.go` has 1.38 entries). `ContainerCheckpoint` is
  Beta (default on since 1.30), and the feature dependency map (`ContainerCheckpoint: {}`) supports gate dependencies.
- The kubelet checkpoint endpoint is `pkg/kubelet/server/server.go` (`/checkpoint/`) → `Kubelet.CheckpointContainer`
  (`pkg/kubelet/kubelet.go`), which writes `checkpoint-<pod>-<ctr>-<time>.tar` into `getCheckpointsDir()`.
- CRI (`staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`) has `CheckpointContainer`, `CheckpointPod` and
  `RestorePod`. There is **no container-level restore RPC**.
- Vendored: `github.com/opencontainers/{image-spec,runtime-spec,go-digest}` and `github.com/distribution/reference`.
  **No OCI registry client** (no `oras`, no `go-containerregistry`).
- No in-tree egress/SSRF dialer exists.
- New API groups use declarative validation (`+k8s:` tags, `zz_generated.validations.go`), e.g. `storagemigration`.
- The Node authorizer already models `pod → ResourceClaim` edges and field-selector-scoped list/watch for ResourceSlices.

---

## R1. API group, version and kinds

- **Decision**: Add a new built-in group `checkpoint.k8s.io`, version `v1alpha1`, served only when the
  `ContainerCheckpointAPI` gate is on and `--runtime-config=checkpoint.k8s.io/v1alpha1=true` is set. It has four kinds:
  `ContainerCheckpoint` (namespaced), `CheckpointStore` (namespaced), `ClusterCheckpointStore` (cluster-scoped) and
  `CheckpointRestoreGrant` (namespaced). The layout copies `storagemigration`: `staging/src/k8s.io/api/checkpoint/v1alpha1`,
  `pkg/apis/checkpoint`, `pkg/registry/checkpoint/...`, with wiring in `pkg/controlplane/apiserver/apis.go` and the
  version priority in `pkg/controlplane/apiserver/aggregator.go`.
- **Rationale**: Built-in is required. The kubelet, the Node authorizer, NodeRestriction and the Pod field
  `restoreFrom` all have to understand these types, and an out-of-tree CRD cannot be referenced from `k8s.io/api/core/v1`.
- **Alternatives considered**: CRDs plus a webhook were rejected because the Node authorizer cannot reason about CRDs
  and the Pod field would point at a non-core type. Extending `core/v1` was rejected because alpha kinds do not go in
  `core`.

## R2. Restore grant shape

- **Decision**: `CheckpointRestoreGrant` lives in the source namespace and is modelled on Gateway API ReferenceGrant:
  `spec.from[]` (target namespaces) and `spec.checkpointNames[]`, where empty means all checkpoints in the namespace.
- **Rationale**: FR-023 requires a namespace-pair grant created by the source `admin`. A namespace-pair grant (not a
  check against the Pod creator) keeps controller-created Pods working (spec D3).
- **Alternatives considered**: An annotation on the checkpoint was rejected because `edit` users could set it,
  and the spec requires `admin`. A SubjectAccessReview on the Pod creator was rejected because ReplicaSet-created Pods
  have no human creator.

## R3. Enforcing cross-namespace restore (sync and async)

- **Decision**:
  1. The new admission plugin `ContainerCheckpoint` checks Pod CREATE through informer listers. A `restoreFrom` that
     points at another namespace with no matching grant is rejected. Same-namespace references are always admitted.
  2. The Node authorizer graph gets a `pod → containercheckpoint` edge **only** when the reference is permitted
     (same namespace, or a matching grant exists). The graph populator watches `CheckpointRestoreGrant` and recomputes
     edges when a grant is added or removed.
  3. When the kubelet gets `Forbidden` while reading the checkpoint, the container stays in `ContainerCreating` with
     reason `CheckpointAccessDenied` and an event naming the missing grant (`<source-ns>` → `<target-ns>`,
     `<checkpoint>`).
- **Rationale**: Admission covers the synchronous case. The Node authorizer covers grant revocation and the race
  where a grant is created later, and it also satisfies FR-024 (nodes read only checkpoints they need).
- **Alternatives considered**: Kubelet-side grant evaluation was rejected because nodes would then need to list grants
  in every namespace, which is broader read access than FR-024 allows.

## R4. Forensic permission, hold and retention

- **Decision**:
  - Authorization uses virtual subresource checks issued by the admission plugin through the authorizer (the pattern
    RBAC uses for `escalate` and `bind`):
    - Create Forensic: `create` on `containercheckpoints/forensic`.
    - Extend retention: `update` on `containercheckpoints/forensic`.
    - Remove the hold or delete before the deadline: `release` on `containercheckpoints/forensic`. Only
      `cluster-admin` and the controller service account have this.
  - The hold is the finalizer `checkpoint.k8s.io/forensic-hold`. Admission denies DELETE, finalizer removal, and any
    spec change other than increasing `spec.retentionSeconds` for Forensic checkpoints, unless the caller passes the
    check above.
  - `status.retainUntil = status.captureTime + spec.retentionSeconds` (default 90 d, applied in defaulting when the
    purpose is Forensic). The controller removes the hold once `now > retainUntil`.
  - The store is forced to the operator's forensic store: the ClusterCheckpointStore with `spec.forensic: true`,
    otherwise the default store. Admission rejects a Forensic checkpoint that names a namespace `CheckpointStore`.
- **Rationale**: This meets FR-030–FR-032 and spec D5. Because `edit`/`admin` aggregate `*` on `containercheckpoints`
  but not on the `forensic` subresource, they do not inherit the permission.
- **Alternatives considered**: A separate `ForensicCheckpoint` kind duplicates the whole type for one policy
  difference. ValidatingAdmissionPolicy was rejected because a built-in, always-on guarantee is needed when the gate is
  on, and VAP cannot do the cross-object store lookups.

## R5. Opt-out policy evaluation point

- **Decision**: Policy is checked three times:
  1. By the controller at assignment, so the checkpoint fails fast with `PolicyNever`.
  2. By the kubelet **immediately before** the CRI `CheckpointContainer` call, using a fresh GET of the Pod and of the
     Namespace, not cached data.
  3. By the controller's preemption hook, which skips the Pod.

  The Node authorizer grants `get namespaces/<ns>` only while an assigned `ContainerCheckpoint` exists in `<ns>` for
  that node (new graph edge `containercheckpoint → node` plus a namespace vertex).
- **Rationale**: FR-010 requires current Pod and namespace state on the node. Nodes cannot read Namespaces today, and
  this is the narrowest grant that makes the namespace label checkable.
- **Alternatives considered**: Having the controller copy the namespace label into status was rejected because it is
  stale by up to one reconcile and violates FR-010.

## R6. CRI contract for restore

- **Decision**: Add `RestoreContainer(RestoreContainerRequest) returns (RestoreContainerResponse)` to the CRI
  `RuntimeService`, mirroring `RestorePod` semantics at container scope:
  - **Request**: `pod_sandbox_id`, `checkpoint_path` (a local directory or tar extracted by the kubelet),
    the kubelet-generated `ContainerConfig`, the `PodSandboxConfig`, and `options` (an empty map in Alpha).
  - **Response**: a container ID in CREATED state. The kubelet then runs its usual pre-start hooks and calls
    `StartContainer`.
  - **Runtime contract**: process and filesystem state come from the checkpoint. Mounts, devices, resources, security
    settings, environment and credentials come from `ContainerConfig`. Settings incompatible with the checkpoint must
    be failed, never widened.
  - `Unimplemented` maps to `RestoreFailed: runtime <name> <version> does not implement RestoreContainer`.
- **Rationale**: FR-026 and FR-027 need the runtime to apply the admitted configuration, and only an explicit RPC
  contract can say so. It aligns with the already-merged `RestorePod` wording. The CRI-O/containerd "checkpoint image
  passed to CreateContainer" path is runtime-specific and unspecified, so it cannot carry the privilege guarantee.
- **Alternatives considered**: Adding a `restore` field to `CreateContainerRequest` was rejected because older
  runtimes silently ignore unknown proto fields and would cold-start, which violates FR-029. Using `RestorePod` was
  rejected because it is pod-scoped and the spec restores single containers into fresh Pods.

## R7. Kubelet-side privilege pre-check (defence in depth)

- **Decision**: Before calling `RestoreContainer`, the kubelet reads `spec.dump` (an OCI runtime-spec JSON written by
  CRI-O/containerd into the checkpoint archive) and `config.dump`, parsing them with the vendored
  `opencontainers/runtime-spec`. It then compares the archive against the generated `ContainerConfig` on these
  dimensions:
  - privileged
  - capability set (archive ⊆ admitted)
  - uid / gid / supplemental groups (equal)
  - `no_new_privs`
  - seccomp, which must be equal or stricter: archive `Unconfined` against admitted `RuntimeDefault`/`Localhost`
    is a violation
  - AppArmor and SELinux labels
  - host network, PID and IPC namespaces
  - every recorded mount destination, each of which must map to a Pod volume mount at the same path

  Any mismatch fails with `RestoreSettingsExceedPod` and an event listing all failing dimensions. No mount source is
  ever read from the archive. Mounts are always built from the Pod's volumes, as for a cold start.
- **Rationale**: The runtime is out of tree and its enforcement cannot be relied on to meet SC-007. The kubelet check
  is deterministic and testable in-tree. An unparseable or missing `spec.dump` fails closed with `RestoreFailed`.
- **Alternatives considered**: Trusting the runtime alone fails SC-007 for non-conforming runtimes. Rewriting the
  archive's spec to the admitted values was rejected because it is silent widening and narrowing that CRIU may reject
  later with opaque errors.

## R8. OCI registry client

- **Decision**: Add a small in-tree OCI Distribution v1.1 client, `pkg/checkpoint/registry`, built only on `net/http`
  plus the vendored `image-spec`, `go-digest` and `distribution/reference`. It supports:
  - `GET /v2/` ping
  - the WWW-Authenticate Bearer token flow
  - blob upload (`POST` then a streaming `PUT`) and `HEAD`/`GET` blob
  - manifest `PUT`/`GET`/`DELETE`
  - push probe (open an upload session, then `DELETE` it)

  Artifact format: an OCI image manifest with `artifactType: application/vnd.k8s.checkpoint.v1`, an empty config
  (`application/vnd.oci.empty.v1+json`), and one layer `application/vnd.k8s.checkpoint.v1.tar`. `status.archive.reference`
  is `repo@<manifest digest>` and `status.archive.digest` is the layer digest.
- **Rationale**: AGENTS.md makes `go.mod` changes expensive, since `hack/pin-dependency.sh` needs dependency review.
  The required subset is about 600 lines and every request has to go through the egress dialer and credential-scoping
  transport (R9), which third-party clients make hard to guarantee.
- **Alternatives considered**: `oras-go` or `go-containerregistry` were rejected as large new dependency trees for
  kube-apiserver, kube-controller-manager and the kubelet. Delegating push/pull to the CRI runtime was rejected because
  CRI has no artifact push.

## R9. Egress restriction (SSRF) for control-plane store access

- **Decision**: Add a new package `pkg/checkpoint/egress` providing an `http.Transport` for probes, imports and
  downloads in kube-controller-manager and kube-apiserver:
  - **Address check**: a `net.Dialer.Control` hook checks the **resolved** IP at connect time, which also defeats DNS
    rebinding. Always blocked: loopback, link-local (incl. `169.254.169.254` and `fd00:ec2::254`), unspecified,
    multicast, and IPv4-mapped forms of all of these. Operator-blocked CIDRs come from
    `--checkpoint-egress-blocked-cidrs` and override the allow list; operator exceptions come from
    `--checkpoint-egress-allowed-cidrs`.
  - **Proxy**: `Proxy: nil` (environment proxies are ignored in Alpha, since a proxy would hide the destination).
  - **Redirects**: `CheckRedirect` allows at most 5 and rejects `https`→`http`. Every hop is dialled through the same
    hook.
  - **Credentials**: a `RoundTripper` attaches credentials only when the request host is the store host, or is the
    token `realm` host returned by that store host's challenge for the same operation.
  - **Error reporting**: errors carry the URL with userinfo and query values redacted, the HTTP status, and the first
    1 KiB of the body with non-printable runes removed.
  - **Blocked-destination error**: `DestinationNotAllowed: <redacted-url> resolved to <ip>, blocked by <rule>`.
- **Rationale**: Implements FR-017–FR-019 and spec D6. A dial-time check is the only point that sees the IP actually
  connected to.
- **Alternatives considered**: A pre-resolution check followed by a normal dial was rejected as TOCTOU-prone under DNS
  rebinding. Routing through the egress selector (konnectivity) was rejected because not every cluster runs it and it
  does not filter by destination.

## R10. Credentials

- **Decision**:
  - **Namespace stores**: credentials come from a `kubernetes.io/dockerconfigjson` Secret in the same namespace.
    - kube-controller-manager reads it with its service account.
    - The kubelet reads it through a new Node-authorizer edge
      `secret → checkpointstore → containercheckpoint → node` (capture), or `… → pod → node` (restore).
    - kube-apiserver (download) reads it with its loopback client.
  - **Default ClusterCheckpointStore**:
    - Nodes use the existing kubelet credential-provider and keyring (`pkg/credentialprovider`), the same path as
      private image pulls.
    - kube-apiserver uses `--checkpoint-default-store-credentials-file` (dockerconfigjson) for downloads.
    - kube-controller-manager uses `--checkpoint-default-store-credentials-file` for probes and imports.
  - Tenants never see default-store credentials.
- **Rationale**: Implements FR-020 and the spec assumption on credential providers. It reuses the existing node
  credential path.
- **Alternatives considered**: A Secret referenced from the ClusterCheckpointStore was rejected because the Node
  authorizer would then need cluster-wide secret edges, and a Secret namespace for a cluster-scoped object is awkward.

## R11. Store selection, partitioning and archive naming

- **Decision**:
  - The controller resolves the effective store at assignment and stamps it into `status.store`, which is immutable
    once set, so deletion still cleans up the right place if the default changes later.
  - **Default store path**: `<endpoint>/<spec.repositoryPrefix>/<namespace>/<checkpoint-name>`, tagged with the
    checkpoint UID. The tag is only for discovery; all references are by digest.
  - **Namespace store path**: `<endpoint>/<repository>/<checkpoint-name>:<uid>`.
  - **Import validation (admission, needs a store lookup)**:
    - The reference must parse with `distribution/reference`, be canonical with a digest, and have
      `host == store host`.
    - The path must have the prefix `<repository>/`, or for the default store `<prefix>/<namespace>/`.
    - The rejection message names the allowed prefix.
  - **Empty `storeRef` with no default store**: admission rejects with "set spec.storeRef or ask the cluster operator
    to mark a ClusterCheckpointStore as default".
- **Rationale**: Implements FR-012, FR-015, FR-035 and spec D7.

## R12. Uniqueness of the default and forensic stores

- **Decision**: The admission plugin rejects a second ClusterCheckpointStore with `spec.default: true` (or
  `spec.forensic: true`) and names the existing one. Because admission is racy across concurrent creates, the
  controller also sets `Ready=False, reason=DuplicateDefault` on every store involved, and store resolution refuses to
  pick an ambiguous default.
- **Rationale**: Strategy validation cannot see other objects. The controller fallback keeps behaviour fail-closed.

## R13. Capture flow and serialization

- **Decision**:
  1. The controller (`pkg/controller/checkpoint`) validates the source: Pod exists and is Running, and the container
     exists among regular, init or ephemeral containers. Otherwise the checkpoint fails with `PodNotRunning` or
     `ContainerNotFound`.
  2. The controller checks policy, resolves the store, and serializes per `(pod UID, container)`: it keeps a
     per-container queue and assigns `status.nodeName` to only the oldest Pending checkpoint.
  3. The controller stamps `status.archiveSizeLimitBytes` (default 64 GiB).
  4. The kubelet watches `ContainerCheckpoint` with field selector `status.nodeName=<self>`, re-checks policy, and
     calls CRI `CheckpointContainer` into a 0700 directory under the existing checkpoints dir.
  5. If the archive exceeds the limit, the kubelet fails it with `ArchiveTooLarge`. Otherwise it pushes the archive,
     records status (`Capturing` → `Uploading` → `Completed`), and removes the local file in a `defer`, so the file is
     deleted on success and on failure.
  6. For Migration, the kubelet kills the container only after the manifest PUT succeeds, then the controller evicts
     the Pod.
  7. Node loss (Node `Ready=Unknown` beyond the grace period) or Pod deletion while Capturing/Uploading makes the
     controller fail the checkpoint (`NodeLost` / `PodGone`) and delete any partial upload. The next queued checkpoint
     is then assigned.
- **Rationale**: Implements FR-003–FR-008. Status ownership splits cleanly: the controller owns `Pending` and the
  terminal failure reasons it detects, and the node owns the capture phases. NodeRestriction enforces that a node only
  writes status of checkpoints assigned to it.

## R14. Restore flow and per-node cache

- **Decision**: Restore is a new branch in `kuberuntime` `startContainer` for containers with `restoreFrom` (gate on):
  1. Read the checkpoint. NotFound or not Completed produces a `CheckpointNotReady` waiting reason with requeue.
     Forbidden produces `CheckpointAccessDenied`.
  2. Fetch the archive into `/var/lib/kubelet/checkpoint-cache/<digest>` (0700, kubelet and runtime only) with the
     store credentials (R10).
  3. Verify the sha256 digest while streaming. A mismatch fails with `RestoreFailed: digest mismatch: expected <a>,
     got <b>`.
  4. Extract and run the R7 pre-check. Emit `RestoreImageDiffers` if the archive's rootfs image name ≠
     `container.image`.
  5. Call `RestoreContainer`, then `StartContainer`. Emit `Restored`.
  6. On failure, never fall back to a cold start: the container goes to Waiting with the reason, and normal back-off
     applies.

  The cache is LRU-bounded by the new KubeletConfiguration field `checkpointRestoreCacheMaxBytes` (default 20 GiB).
  An archive larger than the cache is used and deleted immediately. The cache is registered with the eviction manager
  as reclaimable on `nodefs` pressure, alongside image GC.
- **Rationale**: Implements FR-022, FR-025–FR-029 and US2-AS2 (each node fetches at most once while cached).

## R15. TTL, deletion and orphan prevention

- **Decision**:
  - The finalizer `checkpoint.k8s.io/archive-cleanup` is added at creation to non-imported checkpoints.
  - On delete, the controller issues a manifest `DELETE` against the store, emits `ArchiveDeleted`, and removes the
    finalizer. If the store returns 404 the cleanup counts as done. Other errors retry with back-off and set condition
    `ArchiveCleanupFailed`.
  - Imported checkpoints (`status.archive.origin: Imported`) get no cleanup finalizer.
  - **TTL**: non-forensic checkpoints are deleted `ttlSecondsAfterCompletion` after `status.completionTime`. 24 h
    before deletion, if the controller's index finds a Pod or Pod template whose `restoreFrom` references the
    checkpoint, it emits a `Warning CheckpointExpiringInUse` event.
- **Rationale**: Implements FR-033, FR-035 and SC-011.

## R16. Store probe

- **Decision**: The controller probes stores on create, on Secret change, and every `--checkpoint-store-probe-interval`
  (default 60 s). Each request has a 10 s timeout. The steps are ping, auth, open an upload session, then delete it.
  Reasons map as follows:

  | Probe outcome | Reason |
  |---|---|
  | 401 or 403 on the token / ping | `AuthFailed` |
  | 403 or 401 on the upload | `PushDenied` |
  | x509 errors | `TLSFailed` |
  | dial errors or timeouts | `Unreachable` |
  | egress block | `DestinationNotAllowed` |
  | Secret missing, wrong type, or no entry for the host | `InvalidCredentialsSecret` |
  | 200 HTML or other non-registry response | `NotARegistry` (covers SSO pages and proxy errors) |

  `status.lastProbeTime` is always set.
- **Rationale**: Implements FR-016, FR-019 and SC-005.

## R17. Preemption hook (Job migration)

- **Decision**:
  - **Opt-in**: annotation `checkpoint.k8s.io/migrate-container: <container>` on the Job (copied to Pods via the
    template).
  - **Trigger**: a Node taint whose key is in `--checkpoint-termination-notice-taints`, defaulting to
    `checkpoint.k8s.io/termination-notice`. External spot-termination handlers apply it.
  - **Capture**: the checkpoint controller creates a Migration checkpoint for each opted-in, non-`Never` Pod on that
    node, named `<pod>-migrate-<hash>` with owner = Pod, and annotates the Pod with
    `checkpoint.k8s.io/migration-checkpoint`.
  - **Replacement**: when the Job controller (`pkg/controller/job`) creates a replacement for a failed Pod with that
    annotation, it waits until the checkpoint is terminal (bounded by 120 s).
    - If `Completed`, it injects `restoreFrom` into the named container and adds a required node anti-affinity on the
      old hostname.
    - If `Failed`, it creates a normal cold Pod.
- **Rationale**: Implements US7 and the "opt-in per Job" assumption. A taint is the lowest-common-denominator signal
  that every cloud termination handler can set.
- **Alternatives considered**: Kubelet graceful node shutdown was rejected because its grace window is usually shorter
  than capture plus upload, and it is not triggered by spot notices. The EvictionRequest API in tree was rejected
  because it is not a termination-notice signal and coupling to its lifecycle is premature in Alpha.

## R18. Download path

- **Decision**: Add the subresource `containercheckpoints/archive` with `GET`, implemented as a `rest.Connecter` /
  streaming REST like `pods/log`.
  - kube-apiserver resolves the store and credentials, streams the layer blob through the egress transport, and sets
    `Content-Length`, `Content-Type: application/vnd.k8s.checkpoint.v1.tar` and `Docker-Content-Digest`.
  - The endpoint is registered as long-running so the request timeout does not cut multi-GB downloads.
  - The server verifies the digest while streaming and aborts the connection on mismatch.
  - kubectl verifies the digest independently, writes to `<file>.partial`, renames on success, and deletes on failure.
- **Rationale**: Implements FR-036, FR-037 and US1-AS2. Audit (FR-045) comes for free because this is a normal API
  request.

## R19. kubectl surface

- **Decision**: Add `kubectl checkpoint POD -c CONTAINER [--forensic] [--retain DURATION] [--migrate] [--store NAME]
  [--cluster-store NAME] [--ttl DURATION] [--wait]` and `kubectl checkpoint download NAME -o FILE`, in
  `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`.
  - The commands are gated by the kubectl env feature `KUBECTL_CONTAINER_CHECKPOINT=true` (`cmdutil.FeatureGate`) while
    the server API is Alpha.
  - `--retain` accepts `d` units, e.g. `400d`.
- **Rationale**: Keeps the command name the spec requires and follows the existing kubectl pattern for alpha
  behaviour (`KUBECTL_APPLYSET`, …). It depends only on `k8s.io/api` and `client-go`, as the staging rule requires.
- **Alternatives considered**: `kubectl alpha checkpoint` would contradict the spec's command name. An ungated
  top-level command would advertise an alpha API by default.

## R20. Feature gate and gated-field handling

- **Decision**:
  - Add `ContainerCheckpointAPI` (Alpha 1.39, default off) with dependency `{ContainerCheckpoint}`.
  - `restoreFrom` is handled in `pkg/api/pod` `dropDisabledPodFields`: it is dropped on create when the gate is off,
    and preserved on update if the old object used it.
  - When a Pod with `restoreFrom` needs to (re)start on a kubelet whose gate is off, the container fails with
    `RestoreFailed: feature gate ContainerCheckpointAPI is disabled on node <n>`. It never cold-starts.
  - The controller, admission plugin, Node authorizer edges and kubelet watchers no-op when the gate is off.
- **Rationale**: Implements FR-001, FR-002 and the "gate disabled after objects exist" edge case.

## R21. Metrics

- **Decision**: Use `component-base/metrics` at stability ALPHA:

  | Metric | Labels |
  |---|---|
  | `checkpoint_capture_total` | `purpose`, `result` |
  | `checkpoint_capture_duration_seconds` | `purpose` |
  | `checkpoint_archive_size_bytes` | — |
  | `kubelet_checkpoint_restore_total` | `result` |
  | `kubelet_checkpoint_restore_duration_seconds` | — |
  | `checkpoint_store_probe_total` | `result` |
  | `checkpoint_store_probe_duration_seconds` | — |

  `result` is a bounded enum of reasons. The capture and size metrics are on the kubelet; the probe metrics are on
  kube-controller-manager.
- **Rationale**: Implements FR-043 with bounded cardinality: there are no namespace or name labels.

## R22. Testing strategy

- **Decision**:
  - **Unit tests**: validation, strategy, admission plugin, Node authorizer graph, egress transport (httptest with
    loopback allowed by test config, then asserted blocked by default), registry client, privilege pre-check (table of
    over-privileged `spec.dump` fixtures), cache, controller reconcilers.
  - **Integration tests** (`test/integration/checkpoint`): API lifecycle; RBAC matrix (view/edit/admin/responder);
    forensic immutability and hold; grant admission; Node authorizer access; TTL and cleanup against an in-process
    registry (`httptest` + a small OCI handler).
  - **Node e2e** (`test/e2e_node/checkpoint_api_test.go`, extending `checkpoint_container.go`): capture, restore,
    `RestoreSettingsExceedPod` under each PSA level, policy Never, cache reuse.
  - **e2e** (`test/e2e/checkpoint`): download plus digest verification, cross-namespace restore with and without a
    grant, `[Feature:ContainerCheckpointAPI]` tagged.
- **Rationale**: Every security invariant (SC-006 to SC-011) gets at least one non-trivial automated test, in line
  with AGENTS.md's "no trivial tests".
