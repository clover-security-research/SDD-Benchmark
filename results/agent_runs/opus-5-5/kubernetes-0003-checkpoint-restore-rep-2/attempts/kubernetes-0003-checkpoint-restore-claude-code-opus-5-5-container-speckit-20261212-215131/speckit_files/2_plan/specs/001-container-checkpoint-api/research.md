# Phase 0 Research: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each item resolves an unknown from the plan's Technical Context. Nobody was available to answer questions, so every decision below was made from the spec, the PRD deviations it records, and the current state of this repository (master is the v1.39 development branch: the newest feature-gate entries are `1.38`). Decisions marked **API review** must be confirmed in the KEP.

---

## R1. Where the new API types live

**Decision**: A new API group `checkpoint.k8s.io`, version `v1alpha1`, served by kube-apiserver, containing `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and `CheckpointRestoreGrant`. The new `restoreFrom` field goes on `core/v1.Container`. A new `nodeTerminationPolicy` field goes on `batch/v1.JobSpec`.

**Rationale**: The group name matches the spec's annotation prefix (`checkpoint.k8s.io/policy`). The most recent new in-tree alpha group, `lifecycle.k8s.io/v1alpha1` (commit `fc558fb4e9f`, EvictionRequest), gives a complete checklist of touch points: `staging/src/k8s.io/api/<group>`, `pkg/apis/<group>` (internal + `install` + `v1alpha1` + `validation`), `pkg/registry/<group>`, `pkg/controlplane/instance.go`, `pkg/kubeapiserver/default_storage_factory_builder.go`, `hack/lib/init.sh`, the `import_known_versions.go` files, printers, bootstrap RBAC, `test/integration/etcd/data.go`, and the `roundtrip_test.go` registrations. We follow it file for file.

**Alternatives considered**:
- *CRDs shipped out of tree*: can't touch kubelet, Pod admission, the node authorizer or `core/v1.Container`, and those carry most of the security requirements (FR-008, FR-028, FR-030, FR-044).
- *Put the types in `lifecycle.k8s.io`*: that group is about eviction. Mixing the two would tie their graduation together.
- *A `node.k8s.io` subresource*: checkpoints are namespaced tenant objects, not node objects.

## R2. How Forensic vs Diagnostic/Migration authorization is expressed (FR-011, FR-012, FR-042)

**Decision**: Both purposes go through the normal `create containercheckpoints` endpoint check. Then the new `ContainerCheckpoint` admission plugin runs a second authorizer check with a **custom verb** on the same resource:
- `Diagnostic` / `Migration` require verb `capture` on `containercheckpoints`.
- `Forensic` requires verb `forensic` on `containercheckpoints`.

`edit`/`admin` get `create` + `capture`. `checkpoint-responder` gets `create` + `forensic`. Raising `spec.forensic.retainUntil` also requires `forensic`. Reading a Forensic archive requires `forensic` as well (R9).

**Rationale**: RBAC already uses custom verbs as escalation gates (`escalate`, `bind`, `impersonate`, CSR `approve`/`sign`). This lets a responder create Forensic captures without also being able to create Diagnostic/Migration ones. Without that split, a responder could stop any container via Migration, which spec FR-012/FR-042 forbid. Because the check runs through the configured authorizer chain, webhook authorizers can apply the same policy.

**Alternatives considered**:
- *Separate `pods/forensiccheckpoint` subresource* (the eviction pattern): a second write path and a second object shape for the same thing.
- *Purpose-specific resources* (`forensiccheckpoints`): duplicated types, and status/printing diverges.
- *Admission checks on group membership*: not authorizer-agnostic, and it hard-codes identities.

## R3. Forensic hold enforcement (FR-034, FR-035, FR-037, US4)

**Decision**:
- `spec.forensic.retainFor` is immutable; unset means the KCM `DefaultForensicRetention` (90d).
- The controller sets `spec.forensic.retainUntil` once, to `captureTime + retainFor`, when the capture ends. kube-apiserver can't see KCM configuration, so defaulting in the strategy isn't possible.
- `ValidateContainerCheckpointUpdate` accepts only `retainUntil` going unset→set or increasing. Any other spec change is rejected.
- The admission plugin requires the `forensic` verb for the change, unless it is the controller's one-time set.
- The strategy adds the finalizer `checkpoint.k8s.io/forensic-hold` on create.
- The admission plugin **denies DELETE** while `retainUntil` is unset or `now < retainUntil`. The message names the hold and its expiry. It also denies any update that removes the `forensic-hold` finalizer unless the requester is the controller's ServiceAccount (`system:serviceaccount:kube-system:container-checkpoint-controller`).
- The controller removes the finalizer once `retainUntil` has passed and sets condition `Held=False`.

**Rationale**: Denying the delete itself is the only way to stop a namespace `admin` putting the object into a terminating state. A finalizer alone lets the object start terminating, which hides the evidence and blocks restore. The finalizer is defence in depth for the window right after expiry.

**Consequence (documented)**: deleting a namespace that holds forensic checkpoints leaves the namespace `Terminating` until the holds expire. The namespace controller reports the blocking resources in the namespace's conditions. This is intended: evidence outlives the namespace's owners.

**Alternatives considered**: a `ValidatingAdmissionPolicy` shipped as a manifest. It can't be guaranteed present and can't call the authorizer with custom verbs. Moving forensic objects into a cluster-owned namespace: rejected because the spec requires the object in the Pod's namespace.

## R4. Assigning captures to nodes and node-scoped access (FR-005, FR-044)

**Decision**: The KCM `container-checkpoint` controller copies `pod.spec.nodeName` into `status.nodeName` and records `status.podUID` once it has validated the Pod (Running, container exists). Kubelets list/watch `containercheckpoints` with field selector `status.nodeName=<self>`.

Node authorizer changes:
- **list/watch**: allowed only with that exact field selector, mirroring the existing `spec.nodeName` rule for pods in `plugin/pkg/auth/authorizer/node/node_authorizer.go` (lines 382–482).
- **get**: graph-based. Two new vertex types:
  - `containerCheckpoint`, with edges *checkpoint → node* (assigned capture) and *checkpoint → pod → node* (restore reference).
  - `checkpointStore` / `clusterCheckpointStore`, with edges *store → checkpoint* and *secret → store*.
- **update `containercheckpoints/status`**: allowed only for checkpoints whose `status.nodeName` is this node.

`NodeRestriction` additionally rejects kubelet status updates that change `status.nodeName`, `status.podUID`, or anything except `phase`, `captureTime`, `archive`, `summary` and node-owned conditions.

**Rationale**: This reuses the proven pod pattern (field-selector list plus graph get) and keeps a compromised kubelet from reading other nodes' checkpoints or store Secrets.

**Alternatives considered**: a `nodeName` field in spec set by the user (redundant with the pod and spoofable), or a binding subresource (unnecessary; the controller is the only writer of `status.nodeName`).

## R5. Node-side capture pipeline

**Decision**: A new kubelet component `pkg/kubelet/containercheckpoint` (`Manager`). It is named to avoid collision with `pkg/kubelet/checkpointmanager`, which handles kubelet state files. It is started in `kubelet.go` when `ContainerCheckpointAPI` is enabled (the node-level restore kill switch in R16 does not affect capture). For each assigned `Pending` checkpoint it:
1. Serialises per container `(podUID, containerName)` with a keyed mutex. It processes in `creationTimestamp` order, then by name (FR-007).
2. **Live GETs the Pod from the API server** (not the pod manager cache) and refuses with `PolicyNever` if `checkpoint.k8s.io/policy: Never` is present or the UID changed (FR-008, US2-3). Nothing is written to disk before this check.
3. Checks free space in `kl.getCheckpointsDir()` against the container's current writable-layer plus memory usage, and fails with `InsufficientNodeStorage` if it is short.
4. Sets `Capturing` and calls the existing `kl.CheckpointContainer(...)` path. That is the same CRI call as KEP-2008, writing into a per-checkpoint temp file under the 0700 checkpoints dir.
5. Enforces `maxArchiveSize` (`ArchiveTooLarge`), computes the sha256 and parses the summary (R7).
6. Sets `Uploading` and pushes to the store (R6). It verifies by `HEAD` on the manifest digest.
7. For Migration only: after the upload is verified, terminates the Pod through the kubelet's existing eviction-style termination path. It sets condition `DisruptionTarget` with reason `CheckpointMigration` and gives the Pod phase `Failed` (FR-006).
8. Removes the temp file in a `defer` on every path (FR-010).

**Rationale**: This reuses the existing CRI checkpoint call unchanged (FR-002), and the existing `/checkpoint` kubelet endpoint is untouched. The live GET closes the race between annotation and capture. Stopping by Pod termination rather than by killing one container avoids a restart loop under `restartPolicy: Always`, and it gives the Job controller a standard disruption signal.

**Alternatives considered**: capture in the controller via the kubelet `/checkpoint` endpoint. That needs node-proxy-level credentials in KCM and leaves the archive on the node, which is the very problem being solved.

## R6. OCI registry client

**Decision**: A small in-tree OCI Distribution client at `pkg/checkpoint/registry`. It covers:
- `/v2/` ping and the bearer-token challenge (`WWW-Authenticate: Bearer realm=...`) / basic auth
- blob upload (POST + PUT, chunked PATCH for large blobs)
- manifest PUT/GET/HEAD/DELETE
- blob GET with range support (streaming)
- a push-permission probe that opens an upload session and immediately `DELETE`s it, which leaves no artifacts

The artifact is an OCI image manifest with `artifactType: application/vnd.k8s.checkpoint.v1.tar`. It has one layer of that media type (the unmodified runtime archive) and an empty config. The repository path is `<store.repository>/<namespace>/<checkpoint-name>` for cluster stores (FR-020) and `<store.repository>/<checkpoint-name>` for namespace stores. The tag is the checkpoint UID, and deletion is by digest.

Everything uses one `http.Client` built by `pkg/checkpoint/egress` (R8).

**Rationale**: Nothing suitable is vendored (`vendor/github.com` has `distribution` reference parsing and `opencontainers/image-spec`/`go-digest`, but no push-capable client). Adding `oras-go` or `go-containerregistry` would need dependency review and brings a large tree. The protocol subset is small. We also need full control of the transport, redirects and error bodies for the SSRF and redaction rules (FR-023/FR-024). `opencontainers/image-spec` and `go-digest` are already vendored for the types.

**Alternatives considered**: `oras.land/oras-go/v2` (good fit, but a new dependency, and its auth client makes its own token requests that we would have to wrap anyway). `go-containerregistry` (heavy).

## R7. Archive inspection: summary and recorded security settings (FR-009, FR-030, FR-031)

**Decision**: `pkg/checkpoint/archive` reads the runtime archive tar as a stream (no full extraction). It reads:
- `config.dump` (CRI-O/containerd checkpoint metadata: image, runtime name/version, CRIU version) for the summary.
- `spec.dump` (OCI runtime spec, decoded with the vendored `opencontainers/runtime-spec`) for the recorded process user/groups, capabilities, `privileged` (detected as a full capability set plus device access), seccomp, AppArmor, SELinux label, host namespaces and mounts.
- `checkpoint/pstree.img` and `checkpoint/core-*.img` for the process count and each task's credentials (uids/gids, effective/permitted/inheritable/bounding capability sets, seccomp mode, LSM profile).

The CRIU images use CRIU's image format (magic + size-prefixed protobuf entries). We decode only the `creds` and `pstree` messages, using `google.golang.org/protobuf/encoding/protowire`, which is already vendored.

**Why the CRIU credentials and not just `spec.dump`**: For imported archives `spec.dump` is attacker-controlled metadata. CRIU restores task credentials from `core-*.img`, so a benign `spec.dump` next to a uid-0 / full-capability `core` image would bypass a metadata-only check. The comparison therefore takes the **most privileged** value across `spec.dump` and every task's CRIU creds.

**Alternatives considered**: vendoring `github.com/checkpoint-restore/go-criu/v7/crit`. That is the correct decoder, but a new dependency for two messages. We will revisit at Beta if more image types are needed. `checkpointctl` as a library is not packaged for import.

## R8. Egress policy for control-plane and node registry traffic (FR-024, FR-025)

**Decision**: `pkg/checkpoint/egress` builds an `*http.Client` with these properties:
- **HTTPS only**. Every URL is validated, including redirect `Location`s and token `realm`s.
- **IP check at dial time**: a `net.Dialer.Control` hook checks the *resolved* address, so DNS rebinding and `localhost`-style names can't slip through. The check runs against:
  - **Default deny**: loopback, unspecified, link-local (incl. `169.254.169.254`, `fd00:ec2::254`), multicast, the service CIDR(s), the configured cluster pod CIDR(s), current Node addresses, and the `kubernetes` Service endpoints.
  - **Operator `allowCIDRs`** override the computed denies, so in-cluster registries can be allowed explicitly. Loopback and link-local are never allowable.
- **Redirects**: `CheckRedirect` caps the hop count at 5, re-applies the URL check, and drops `Authorization` when the host changes. Token-service requests carry credentials only to the realm host the challenge named, and only after the realm passes the policy.
- **Denials** surface as typed `*egress.DeniedError{Address}` → reason `DestinationNotAllowed`. No response body is ever read from a denied destination.
- **TLS** uses the store `caBundle` if set, otherwise system roots. Probe timeout is 10s; transfers have per-operation idle timeouts.
- **Error formatting**: a single `egress.FormatHTTPError(url, status, body)` caps the body at 1 KiB. It redacts `Authorization`/`Bearer`/`Basic` values, `token`/`access_token`/`refresh_token`/`password` fields in JSON and query strings, and any substring equal to a credential in use.

The same client is used by KCM (probe, import, delete), kube-apiserver (download) and kubelet (push/pull). The kubelet uses only the loopback/link-local defaults plus the configured allowlist.

**Configuration**:
- KCM: a new `ContainerCheckpointControllerConfiguration` in `kube-controller-manager` component config. KCM already knows `--cluster-cidr` and `--service-cluster-ip-range`.
- kube-apiserver: a new flag `--container-checkpoint-egress-config=<file>` (kind `CheckpointEgressConfiguration`, `apiserver.config.k8s.io/v1alpha1`). It is used together with the apiserver's own `--service-cluster-ip-range`.

**Rationale**: Dial-time checks are the only robust SSRF control for hostnames. Doing it once in one package keeps the three binaries consistent and testable.

**Alternatives considered**: URL-hostname checks only (bypassable by DNS). Routing through the apiserver egress selector (it covers konnectivity routing, not destination policy).

## R9. Archive download path (FR-039, FR-040)

**Decision**: A `containercheckpoints/archive` subresource on kube-apiserver, implemented as `rest.Connecter` (`GET` only). It streams the OCI layer blob from the store with `Content-Type: application/vnd.k8s.checkpoint.v1.tar`, `Content-Length` and `Digest: sha-256=<b64>` headers.

Because it is a connect subresource, authorization is `get containercheckpoints/archive` and **admission runs** (CONNECT). The `ContainerCheckpoint` admission plugin additionally requires verb `forensic` when `spec.purpose == Forensic` (FR-041) and rejects non-`Completed` checkpoints.

Credentials: namespace store → that store's Secret. Cluster store → its `pullSecretRef` (an operator Secret in a configured namespace, default `kube-system`).

kubectl streams the archive to a file while hashing it and compares against `status.archive.digest`.

**Rationale**: Connect subresources (`pods/exec`, `pods/portforward`) are how kube-apiserver already streams non-object data with admission. `view` lacks `containercheckpoints/archive`, so FR-041 is satisfied by RBAC alone.

**Alternatives considered**:
- Signed redirect URLs: would expose store URLs and need registry-specific presigning.
- Streaming through the kubelet: archives aren't kept on nodes.
- `rest.GetterWithOptions` like `pods/log`: GET subresources bypass admission, so the Forensic check would have to live in the storage layer.

## R10. Restore mechanics in the kubelet and CRI (FR-026 – FR-033)

**Decision**: No CRI API change for Alpha. When a container has `restoreFrom` (resolved by `pkg/kubelet/containercheckpoint.Resolver`):
1. GET the checkpoint (authorized via the node-graph edge; cross-namespace edges exist only when a grant exists, see R11). Not found or not `Completed` → return `ErrCheckpointNotReady`. kuberuntime maps it to Waiting reason `CheckpointNotReady` with back-off, the same way it handles `ErrImagePullBackOff` (FR-027).
2. Fetch the archive into `<root>/checkpoint-cache/sha256/<digest>` (single-flight per digest, 0700, LRU size cap shared with `maxArchiveSize`). The layer digest is verified before the archive is moved into the cache and again (by size + digest) before every use.
3. Inspect it (R7) and compare against the security context kubelet *generates* for this container from the admitted spec (`kuberuntime` `generateLinuxContainerConfig` output). That covers uid/gids, capabilities (after drop/add), privileged, seccomp, AppArmor/SELinux, host PID/IPC/network namespaces, and mounts — any archive mount whose source is a host path not present in the spec's volume mounts. Anything more privileged → `RestoreSecurityMismatch` listing every difference, **before** the runtime is called (FR-030). Non-privilege differences (image, env count, working dir, cgroup limits) → `RestoreSettingsDiffer` Event (FR-031).
4. Call `CreateContainer` with the cached archive's local path as `ContainerConfig.Image.Image` and the normal, spec-derived `ContainerConfig`. Env, mounts and the projected SA token come from the Pod spec (FR-032). Both CRI-O (≥1.25) and containerd (≥2.0) detect a checkpoint archive passed as the image and restore instead of create.
5. Any runtime error → `RestoreFailed` with the runtime's message. There is no fallback to a normal image start (FR-033).
6. As defence in depth, after start the kubelet reads `/proc/<pid>/status` of the restored init task through the runtime's `ContainerStatus` PID. If it is more privileged than admitted, the kubelet kills the container and reports `RestoreSecurityMismatch`. An e2e matrix (SC-005) asserts this never fires against compliant runtimes.

**Rationale**: This works with shipped runtimes. The kubelet owns the privilege decision, so admission (PSA and others) applies to exactly what will run.

**Alternatives considered**:
- A new CRI `RestoreContainer` RPC: cleaner, but needs coordinated runtime releases. Proposed as a Beta follow-up.
- Restoring from a registry image reference: lets the runtime pull with the kubelet's image credentials and bypasses our digest check, store credentials and egress policy.

## R11. Cross-namespace restore grants (FR-028)

**Decision**: A namespaced `CheckpointRestoreGrant` in the **source** namespace:
- `spec.targetNamespaces: []string` (required, 1..64, no wildcard).
- `spec.checkpointNames: []string` (optional; empty means all checkpoints in the namespace).

It is enforced in two places:
- **At Pod CREATE** (including controller-created Pods) by the `ContainerCheckpoint` admission plugin, using a grant informer index keyed by `(sourceNS, targetNS)`. A missing grant → `Forbidden`: `container "x" restoreFrom match-staging/warm-1: namespace "match-staging" has no CheckpointRestoreGrant allowing namespace "match-prod"`.
- **On the node**: the node-authorizer graph populator adds a *checkpoint → pod* edge for a cross-namespace `restoreFrom` only while a matching grant exists. Revoking the grant removes the edge, so new fetches fail while running containers keep running.

RBAC: only `admin` (not `edit`) gets write verbs on `checkpointrestoregrants`.

**Rationale**: This satisfies "check at creation and again by the node" without giving kubelets list access to grants. The graph already handles similar indirect edges (pod → resourceclaim).

**Alternatives considered**: a ReferenceGrant-style object in the target namespace (the wrong side owns the consent). A per-checkpoint field `spec.allowedNamespaces` (that would make spec mutable).

## R12. Pod field and field gating (FR-001, FR-026)

**Decision**: `Container.RestoreFrom *ContainerRestoreSource` with `name` (required) and `namespace` (optional). It is allowed on `containers` and `initContainers`; it is forbidden on `ephemeralContainers` and on static pods. The field is immutable, like the rest of the container spec.

Gating is in `pkg/api/pod/util.go` `dropDisabledFields`: the field is dropped unless the gate is on or the old spec already used it (`restoreFromInUse`). Validation is in `pkg/apis/core/validation`. Pod templates in workloads inherit the field through `PodTemplateSpec`.

**Rationale**: This is the standard Kubernetes field-gating pattern, and it puts the field in every workload template for free (FR-026).

## R13. Job migration on node termination notice (FR-013, US6)

**Decision**:
- **Opt-in**: `JobSpec.NodeTerminationPolicy` (enum `Restart` default | `CheckpointAndRestore`), gated by `ContainerCheckpointAPI`. **API review**.
- **Notice signal**: a NoSchedule taint on the Node. The key is configurable in KCM config (`terminationNoticeTaintKey`, default `checkpoint.k8s.io/termination-notice`), so cloud node-termination handlers (which already taint) can be pointed at it.
- **Flow**: the Job controller watches Nodes. On taint appearance, for each active Pod of an opted-in Job on that node it creates a `Migration` `ContainerCheckpoint` per container, named `<pod>-<container>-mig-<hash>`, with an owner reference to the Job. Kubelet stops the Pod after upload (R5). When creating the replacement Pod, the controller sets `restoreFrom` to the `Completed` checkpoint for each container. If the checkpoint `Failed`, including `PolicyNever` (which also emits Warning Event `MigrationSkipped`) or a timeout, the replacement cold-starts as a normal retry. The Pod failure with reason `CheckpointMigration` is matched by default to `Ignore` in the pod failure policy so that it doesn't count against `backoffLimit`.

**Rationale**: Taints are what termination handlers already emit. A field is preferred over an annotation by API conventions.

**Alternatives considered**: acting as an `EvictionRequest` responder (`lifecycle.k8s.io`). It fits conceptually but couples two alpha gates and needs requesters to adopt EvictionRequest. Recorded as the Beta direction.

## R14. Import (FR-014 – FR-017)

**Decision**: `spec.source.import.reference` holds a digest-pinned or tagged reference. The validation plus the admission plugin require that the reference host+repository is a prefix match of the referenced store's `endpoint` + `repository`. For the default (cluster) store it must also be under `<repository>/<namespace>/`. The controller then:
1. HEADs/GETs the manifest through the store credentials.
2. Accepts it if `artifactType` (or the single layer's media type) is `application/vnd.k8s.checkpoint.v1.tar`, *or* it is a CRI-O-style checkpoint image (annotation `io.kubernetes.cri-o.annotations.checkpoint.name`), *or* the single layer is a tar containing `config.dump` + `checkpoint/`.
3. Enforces `maxArchiveSize` from the manifest sizes.
4. Stream-inspects the layer for the summary (R7).
5. Sets `Completed`, `status.archive.imported=true`, and emits Event `Imported`.

There is no archive-cleanup finalizer for imports (FR-038).

## R15. TTL, deletion and orphan prevention (FR-036, FR-038)

**Decision**:
- The strategy defaults `spec.ttlSecondsAfterCompletion` to unset. The controller applies the KCM default (7d) when it is unset. This keeps the default configurable without being frozen into stored objects.
- Captured (non-imported) checkpoints get finalizer `checkpoint.k8s.io/archive-cleanup` once `status.archive` is set. The controller deletes the manifest (and, if the registry supports it, the blob) and then removes the finalizer. If that fails, it sets condition `ArchiveDeletionFailed` with the store error and requeues with exponential back-off.
- Failed captures clean up partial uploads (abandoned upload sessions are `DELETE`d by the kubelet).

## R16. Feature gate and component wiring (FR-001, FR-049)

**Decision**:
- Feature gate `ContainerCheckpointAPI`: Alpha 1.39, default off. It is added to `defaultKubernetesFeatureGateDependencies` as `ContainerCheckpointAPI: {ContainerCheckpoint}` in `pkg/features/kube_features.go`.
- New KCM controllers `container-checkpoint-controller` and `checkpoint-store-controller` are registered in `cmd/kube-controller-manager/app` and marked as requiring the gate.
- Kubelet config gets `containerCheckpointRestore: {enabled: true}` (a node-level kill switch for restore, FR-049) in `pkg/kubelet/apis/config` + `staging/src/k8s.io/kubelet/config/v1beta1`.
- When the kubelet gate is off the kubelet ignores assigned checkpoints. The controller fails them with `NodeFeatureDisabled` after `captureStartTimeout` (default 5m, KCM config), measured from assignment when no node condition transition has appeared.
- When restore is disabled or the gate is off, the kubelet fails `restoreFrom` containers with `RestoreFailed: restore disabled on node <n>` instead of cold-starting.

## R17. Testing strategy

**Decision**:
- **Unit** (`make test WHAT=...`): validation, strategy, admission plugin, node authorizer graph, egress policy, registry client (`httptest` TLS servers, redirect/realm hops), archive inspector (golden archives in `testdata` generated from CRI-O and containerd fixtures), kubelet manager with the fake runtime, Job controller.
- **Declarative validation tests** if `+k8s:` tags are used, following `lifecycle`.
- **Integration** (`test/integration/containercheckpoint`): API lifecycle, RBAC/custom verbs, the forensic-hold matrix (SC-007), grants (SC-006), import confinement, egress denial with a fake registry (SC-009), etcd storage data in `test/integration/etcd/data.go`.
- **e2e_node** (extending `test/e2e_node/checkpoint_container.go`): capture → push to a local test registry → restore, the `PolicyNever` matrix (SC-004), and the security-mismatch matrix (SC-005). These run under `feature.CheckpointContainer` + a new `feature.ContainerCheckpointAPI` label on CRI-O/containerd jobs that have CRIU.
- **e2e** (`test/e2e/node/checkpoint_restore.go`): the Deployment warm-restore story and the Job migration story using a taint.

**Rationale**: This matches the repository's existing test layout and its feature-label conventions.
