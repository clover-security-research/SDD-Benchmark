# Phase 0 Research: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every item below is a decision taken from the spec and from what the repository already does. Items marked **CONFIRM** are the ones a SIG reviewer should look at first; none of them blocks planning.

## What the repository already has

| Area | Finding | Where |
|---|---|---|
| Node-local capture | `POST /checkpoint/{ns}/{pod}/{container}` on the kubelet, gated by `ContainerCheckpoint` (beta, on). Writes `checkpoint-<pod>-<container>-<time>.tar` into the kubelet checkpoints dir and leaves it there. | `pkg/kubelet/server/server.go`, `pkg/kubelet/kubelet.go` (`CheckpointContainer`) |
| CRI | `CheckpointContainer(container_id, location, timeout)`. Pod-level `CheckpointPod`/`RestorePod` RPCs exist but nothing in the kubelet calls them, and there is **no per-container restore** and no restore capability flag in `RuntimeFeatures`. | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` |
| Registry client | None. Only `distribution/reference`, `opencontainers/go-digest`, `opencontainers/image-spec` are vendored. | `go.mod`, `vendor/` |
| Node authorization | Graph authorizer with per-type vertices, field-selector-scoped list/watch for pods and ResourceSlices, and a pod-bound `serviceaccounts/token` rule. | `plugin/pkg/auth/authorizer/node/` |
| Authorizer checks inside storage | RBAC escalation checks wrap the REST storage with an authorizer. | `pkg/registry/rbac/role/policybased/` |
| Version-skew protection | Node declared features: a feature infers its requirement from the Pod spec; scheduler and admission keep such Pods off nodes that do not declare it. | `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/` |
| Pre-eviction hooks | `lifecycle.k8s.io/v1alpha1` `EvictionRequest`/`Eviction` with prioritized responders taken from `pod.spec.evictionResponders` (gate `EvictionRequestAPI`). | `pkg/apis/lifecycle/`, `pkg/controller/evictionrequest/` |
| Object-count quota | `count/<resource>.<group>` works for any namespaced resource without registration. | `staging/src/k8s.io/apiserver/pkg/admission/plugin/resourcequota/controller.go` |
| Release | Tree builds as 1.38 (`DefaultKubeBinaryVersion`). | `staging/src/k8s.io/component-base/version/base.go` |

---

## R1. API group and kinds

- **Decision**: New group `checkpoint.k8s.io/v1alpha1` with `ContainerCheckpoint`, `CheckpointStore`, `CheckpointGrant` (namespaced) and `ClusterCheckpointStore` (cluster-scoped). Built-in types, not CRDs. `restoreFrom` is a new field on `core/v1.Container`.
- **Rationale**: The opt-out annotation already fixes the domain. The feature needs a connect subresource, storage-level authorizer checks and node-authorizer integration, none of which a CRD can provide.
- **Alternatives considered**: Reusing `lifecycle.k8s.io` (wrong owner, unrelated graduation schedule). CRDs plus webhooks (cannot enforce FR-008 or FR-025 against a namespace admin who can delete the webhook's backing objects only if misconfigured, and gives no download subresource).

## R2. Sharing grant shape (FR-018)

- **Decision**: `CheckpointGrant` in the checkpoint's namespace: `spec.from[].namespace` (explicit names, max 64) and optional `spec.checkpoints[].name` (empty means all checkpoints in the namespace). No label selectors, no wildcards.
- **Rationale**: Same shape as Gateway API's ReferenceGrant, which reviewers already know. Explicit names make "is namespace B entitled to A/X" a bounded lookup that can run on every restore.
- **Alternatives considered**: A `sharedWith` list on the checkpoint (spec is immutable under FR-028, and `edit` could then share; the spec reserves sharing for `admin`). Namespace selectors (a tenant who can label their own namespace could match themselves).

## R3. Who may create what: purposes, forensics, holds (FR-005, FR-024, FR-025, FR-030)

- **Decision**: Three authorizer checks, made in a storage wrapper (`pkg/registry/checkpoint/containercheckpoint/policybased`), in addition to the ordinary verb check:
  1. `use` on virtual resource `checkpointpurposes` with resourceName `diagnostic`, `migration` or `forensic`, matching `spec.purpose`. `edit` gets `diagnostic` and `migration`; `checkpoint-responder` gets only `forensic`.
  2. For `Migration`: `delete` on the target Pod, evaluated for the requesting user.
  3. `releasehold` on `containercheckpoints` to delete a held checkpoint or move `retainUntil` earlier. Only `cluster-admin` (via `*`) has it. Changing `retainUntil` at all requires `use forensic`.
- **Rationale**: The responder role needs `create` cluster-wide but must be confined to `Forensic`; RBAC has no "create only when field = X", so the purpose is modelled as a named virtual resource, as `certificates.k8s.io` does with `signers`. The hold is derived from `purpose == Forensic && now < retainUntil`, both fixed fields, so there is no separate marker to strip. Because the check sits in storage, it also covers `deletecollection`, the garbage collector and the namespace controller: none of them hold `releasehold`, so a namespace containing a held checkpoint stays `Terminating` with the standard content-failure condition (spec edge case).
- **Alternatives considered**: An admission plugin (can be switched off by flag, taking the holds with it). A finalizer as the hold (namespace `edit` can patch finalizers).
- **Related**: removal of the archive-cleanup finalizer requires `update` on `containercheckpoints/finalizers`, which no default tenant role gets, so a user cannot orphan an archive by stripping it.

## R4. Status ownership and what a node may do (FR-008)

- **Decision**:
  - The checkpoint controller validates the request and assigns it: sets `status.nodeName`, `status.podUID` and the **target archive location** (`status.archive.repository` and tag). It alone moves a checkpoint to `Completed`, after it has seen the artifact in the registry with the digest the node reported.
  - The kubelet lists/watches checkpoints only with field selector `status.nodeName=<self>`, and updates status only for those. `NodeRestriction` admission limits what a node may change: phase `Capturing`/`Uploading`/`Failed`, digest, size, summary, capture time, conditions. It may not change node, Pod UID, repository or tag, and may not set `Completed`.
  - Node authorizer: one new vertex type (checkpoint) with an edge to the assigned node.
- **Rationale**: If the node chose the archive location, a compromised node could point a checkpoint at another namespace's artifact in the default store and have the controller delete it, or have a later restore pull it. With the location fixed by the controller and the digest checked by the controller, a node can only spoil its own captures.
- **Alternatives considered**: Kubelet-only status (above problem). A `spec.nodeName` set by the user (lets a user aim work at an arbitrary node).

## R5. How a node gets what it needs to restore (FR-008, FR-018, FR-019)

- **Decision**: A pod-scoped subresource, `POST /api/v1/namespaces/{ns}/pods/{pod}/checkpointaccess` taking and returning a `CheckpointAccess` object, modelled on `serviceaccounts/token`. The node names its own Pod and container; the API server
  1. is reached only if the node authorizer finds the Pod bound to that node (existing pod→node edge, no new graph data),
  2. resolves `restoreFrom` from the stored Pod, not from the request,
  3. checks same-namespace or a matching `CheckpointGrant`,
  4. requires `phase == Completed`,
  5. returns the pinned reference, digest, size, recorded summary and registry credentials for that store's host only.

  A missing checkpoint and an ungranted one return the same `NotFound`; the kubelet reports both as `CheckpointNotFound` and keeps the container waiting. Not-yet-complete returns a distinct status that becomes `CheckpointNotReady`.

  For capture, the assigned node reads push credentials from `containercheckpoints/{name}/storecredentials` (GET), allowed by the node authorizer only for checkpoints assigned to it.
- **Rationale**: Entitlement is a property of *(Pod namespace, checkpoint)*, and it can change (grant withdrawn). A per-Pod call evaluates it fresh, in one place, each time a container is about to be restored. It also solves the cache rule in FR-019: the kubelet may use a cached blob only after a successful `checkpointaccess` call for *this* Pod whose digest matches the cached one. Nodes never read `Secrets` for stores, so the node graph needs no store, secret or grant edges, and default-store credentials are never readable as a Secret by nodes.
- **Alternatives considered**:
  - Graph edges secret→store→checkpoint→pod→node. Cross-namespace edges depend on grants, so the populator would have to recompute on every grant change, and a node-level "may read A/X" answer cannot tell an honest kubelet *which* of its Pods is entitled.
  - Proxying archive bytes to nodes through the API server. Up to 64 GiB per restore through the control plane.
  - API server exchanging the store credential for a short-lived, repository-scoped registry token and handing nodes only that. Better in principle; rejected for alpha because basic-auth registries have no token service and token lifetime versus multi-GiB uploads varies by registry. Worth revisiting for beta.
- **Accepted consequence** (already in spec Assumptions): a node receives the long-lived credential of any store it captures to or restores from, including the shared default-store credential. Responses carry credentials, so audit policy should log this subresource at `Metadata` level, as for Secrets and TokenRequests.

## R6. Registry client

- **Decision**: A small in-tree OCI distribution client in `pkg/checkpoint/registry` on `net/http`, using the already-vendored `go-digest` and `image-spec` types. Operations: ping, token auth (Basic and Bearer challenge), blob upload (chunked, resumable within one attempt), manifest put/head/get/delete, blob get, upload cancel. Used by the kubelet, the controller and the API server download handler.
- **Rationale**: The security requirements are about exactly the parts a library hides: where connections go, which redirects are followed, and which hosts see credentials. Adding a registry client dependency to `k8s.io/kubernetes` is also a large review cost for an alpha feature. `image-spec` moves from indirect to direct via `hack/pin-dependency.sh` / `hack/update-vendor.sh`; nothing new is vendored.
- **Alternatives considered**: `oras.land/oras-go/v2`, `go-containerregistry` (new dependency trees, redirect and credential behaviour would still need wrapping). Having the container runtime push and pull through CRI image RPCs (no push RPC exists; pull would apply image semantics to an untrusted archive).

## R7. Destination restrictions (FR-016, SC-010)

- **Decision**: One guard in `pkg/checkpoint/egress`, used by every store connection in all three components:
  - `https` only, for the endpoint, every redirect hop and the token realm.
  - Resolve the name ourselves, check **every** returned address, then dial the checked IP literal with the original name as TLS server name. No second lookup, so DNS rebinding cannot swap the destination.
  - Always denied: loopback, link-local unicast and multicast (covers `169.254.169.254` and `fe80::/10`), unspecified, multicast, IPv6 metadata `fd00:ec2::254`, IPv4-mapped forms of the above, and control-plane addresses (the `kubernetes` Service ClusterIP and the addresses in its EndpointSlices; on the kubelet, the API server address it is configured with).
  - Operator-configured `deniedCIDRs` and optional `allowedCIDRs` (allow-list mode) per component.
  - Redirects: at most 5, `Authorization` never forwarded to a different host. Credentials go only to the store's endpoint host and to the realm in that host's own `WWW-Authenticate` challenge.
  - No environment proxy (`Proxy: nil`): with a forward proxy the dialled address is the proxy and the check is meaningless.
  - A blocked destination produces no connection at all and reason `DestinationNotPermitted`.
- **Rationale**: Checking the URL string is not enough (redirects, rebinding, decimal/hex IP spellings); checking at dial time on the resolved address is.
- **Alternatives considered**: Blocking all private ranges by default (breaks in-cluster registries, which the design partners use; operators can add them to `deniedCIDRs`). `net.Dialer.Control` hook (works, but does not compose with the API server's egress selector; resolve-then-dial-IP does).
- **Known limit**: clusters that can only reach registries through a forward proxy cannot use the feature in alpha.

## R8. Store check results (FR-014, FR-015, SC-005)

- **Decision**: The controller probes on create/update and every interval: `GET /v2/`, authenticate, then start and cancel a blob upload in the repository. The `Ready` condition message is built from fixed parts: failing URL (userinfo and query removed), HTTP status or a network/TLS error class, and a reason from a closed set: `Ready`, `AuthFailed`, `PushDenied`, `RepositoryNotFound`, `Unreachable`, `TLSFailed`, `NotARegistry`, `DestinationNotPermitted`, `CredentialsInvalid`. Body text is included only when the body is JSON in the registry error format (`errors[].code/message`) or the token-service error format; then code and message are copied, control characters removed, total capped at 1 KiB. Anything else is described by kind only ("HTML page, likely a login or proxy page", "non-registry JSON", "empty body", "binary data"). At most 64 KiB of a body is ever read.
- **Rationale**: The message is readable by `view`, and the request is made from the control plane to a tenant-chosen URL; the content must not become a read primitive.
- **Alternatives considered**: PRD behaviour (first 1 KiB of any body) — rejected in the spec.

## R9. Archive format (FR-009, FR-011)

- **Decision**: One OCI image manifest with one layer: the runtime's checkpoint tar as produced by `CheckpointContainer`, uncompressed or gzip (media type by content sniffing), annotated with the container name the way CRI-O/Podman checkpoint images already are, plus `artifactType: application/vnd.k8s.checkpoint.container.v1`. `status.archive.digest` is the digest of the layer blob (the bytes `kubectl checkpoint download` writes); `status.archive.reference` is `repo@<manifest digest>`.
  Layout: namespace store `<repository>:<checkpoint-uid>`; default store `<repository>/<namespace>:<checkpoint-uid>`.
  Imports accept any manifest by digest with exactly one tar/tar+gzip layer.
- **Validation** (`pkg/checkpoint/archive`), streaming, before any use: size cap; outer tar entries must be regular files or directories with clean relative names from the known checkpoint layout; no links, devices or `..`; `spec.dump`/`config.dump` must parse; `rootfs-diff.tar` headers scanned for absolute paths, `..` and links leaving the root. Local unpacking of metadata uses `os.Root`.
- **Rationale**: Reuses the format existing tools (`checkpointctl`, buildah, CRI-O) already read and write, which is what FR-009 "any compatible runtime" needs.
- **Alternatives considered**: A Kubernetes-specific multi-layer artifact (breaks import of existing archives).

## R10. Restore in the kubelet and CRI (FR-017, FR-020, FR-022)

- **Decision**:
  - CRI: add `ContainerConfig.restore` (`ContainerRestoreConfig{ archive_path }`) and `RuntimeFeatures.container_restore`. `CreateContainer` with `restore` set creates the container from the archive in `CREATED` state; `StartContainer` resumes it. The contract text mirrors the existing `RestorePod` wording: the request's config is authoritative for user, groups, capabilities, privileged, no-new-privileges, seccomp, AppArmor/SELinux, namespaces, mounts, devices and resources; the checkpoint is authoritative only for process and filesystem state; process credentials found in the checkpoint that disagree with the config must fail the call.
  - Kubelet, in `startContainer`, before `CreateContainer`: call `checkpointaccess`; fetch or reuse the blob, verifying the digest while streaming; validate (R9); build the `ContainerConfig` from the Pod exactly as for a cold start; compare it with the archive's recorded `spec.dump`/`config.dump` (image, uid/gid/supplemental groups, capability sets, privileged, no-new-privileges, seccomp, AppArmor, SELinux, read-only rootfs, masked/read-only paths, host namespaces, mount destinations/types/read-only flags). Any difference → `RestoreFailed` listing the fields.
  - If `restoreFrom` is set and the gate is off on the node, per-node enablement is off, or the runtime does not report `container_restore` → `RestoreFailed`. There is no code path from a `restoreFrom` container to a plain `CreateContainer`. A restarted container restores again.
  - The Pod's own image is pulled normally and must equal the image recorded in the archive.
  - Older kubelets that do not know the field: a node declared feature `ContainerRestore` is inferred from any container with `restoreFrom`, so the scheduler and the declared-features admission keep such Pods off nodes that do not declare it.
- **Rationale**: Admission (Pod Security, policies) judged the Pod spec, so the Pod spec must be what runs. The kubelet comparison catches honest mismatches and gives the user a list to fix; the CRI contract is what stops a crafted archive, because CRIU process images carry their own credentials that a recorded `spec.dump` can lie about.
- **Risk, CONFIRM (sig-node)**: enforcement against crafted CRIU images lives in the runtime. The kubelet cannot verify it. Mitigations in this plan: the capability flag is defined to mean "implements the enforcement", a `critest`-style conformance case and an e2e test restore a crafted archive (root credentials, full capabilities, recorded as unprivileged) into a `restricted` namespace and require failure (SC-006, US3 scenario 7). Parsing CRIU `creds`/`core` images in the kubelet was considered as a second check and left out: it needs the `go-criu` dependency and still would not bind what the runtime actually does.
- **Alternatives considered**: Today's CRI-O convention of putting a checkpoint image in `container.image` (applies archive settings; an older node would treat it as a normal image; nothing tells the kubelet the runtime understood). `RestorePod` (creates a whole sandbox; the feature is per container).

## R11. Capture in the kubelet (FR-002 to FR-007)

- **Decision**: A `pkg/kubelet/containercheckpoint` manager watches assigned checkpoints. Per container it runs one capture at a time in creation order (FR-006). Before the CRI call it re-reads the Pod from the pod manager and fails with `PolicyNever` if the annotation is present (the authoritative FR-004 check; the controller and the Job controller also check, earlier, to fail fast). It checks free space on the checkpoint filesystem against a reserve above the eviction threshold, writes to a per-checkpoint `0700` directory, pushes, and removes the directory on every exit path and on kubelet start. Size is enforced after capture and during upload.
  `Migration`: once the controller has marked the checkpoint `Completed`, the controller deletes the source Pod with a UID precondition. This is the "stop".
- **Rationale**: Deleting the Pod through the API is the only stop that restart policy does not undo, and it is why FR-005 demands Pod-delete permission from the requester: the controller acts with its own identity on the requester's behalf.
- **Known limit**: CRI `CheckpointContainer` leaves the container running, so a migrating process keeps running between capture and Pod deletion; work done in that window is lost and side effects may repeat after restore. Documented, not solved, in alpha.
- **Alternatives considered**: Kubelet stops the container itself (restart policy restarts it; needs new pod-worker state).

## R12. The existing kubelet `/checkpoint` endpoint and the opt-out — **CONFIRM**

- **Decision**: Leave the endpoint and its behaviour untouched; it does not consult `checkpoint.k8s.io/policy`.
- **Rationale**: FR-031 says the endpoint and its authorization are unchanged. Its callers hold `nodes/checkpoint`, which is node-level access under which the annotation is not a boundary anyway.
- **Alternative**: Honour the annotation there when `ContainerCheckpointAPI` is on. Cheap, and it would make SC-002 literally true for every Kubernetes path. Not done because it changes a beta endpoint's behaviour that the spec says to leave alone. Spec owners should decide.

## R13. Download (FR-029, SC-009)

- **Decision**: `GET .../containercheckpoints/{name}/archive`, a connect subresource on the API server that streams the layer blob from the store with the store's credentials. Separate RBAC resource, so `view` (which gets `containercheckpoints` read) does not get it. Refuses when not `Completed` or when recorded size exceeds the limit; aborts the stream when bytes exceed the recorded size or the digest of the full stream differs; sends the recorded digest in a response header. Marked long-running (exempt from the request timeout) and therefore given its own limiter: a fixed number of concurrent downloads per API server (default 4), `429` with `Retry-After` beyond that. `kubectl checkpoint download` hashes while writing to a temporary file and renames only on a digest match.
- **Rationale**: Users have no registry credentials for the default store, so a redirect is not possible. Long-running requests bypass priority-and-fairness seats, hence the explicit cap.
- **Alternatives considered**: Proxy through the kubelet (the archive is not on the node after upload).

## R14. Deletion, TTL, retention (FR-024 to FR-027, SC-008)

- **Decision**: Finalizer `checkpoint.k8s.io/archive` added at creation for captured checkpoints. The controller deletes the manifest (and blob where the registry allows) and then removes the finalizer; on failure it retries with backoff and sets condition `ArchiveDeleted=False` with the reason. Imported checkpoints get no finalizer. The same controller deletes non-forensic checkpoints `ttlSecondsAfterCompletion` after they finish, and never TTL-deletes forensic ones. Stores carry a finalizer that is removed only when no captured checkpoint references them.
  `retainUntil` default is stamped at creation as creation time plus the configured retention.
- **Deviation noted**: the spec says "capture time plus 90 days"; stamping at creation makes the hold exist from the first moment and keeps the field immutable-by-default, at the cost of being shorter by however long the request sat in `Pending`.
- **Alternatives considered**: Reusing `ttlafterfinished` (Job-specific). Stamping `retainUntil` on completion (leaves a window with no hold date).

## R15. Job migration trigger (FR-036, US7)

- **Decision**: New alpha field `JobSpec.migrationPolicy{ containerName }`. When set and both gates are on, the Job controller adds itself to its Pods' `spec.evictionResponders` (`job-migration.k8s.io/controller`, priority 10000). When it becomes the active responder for an `Eviction` of one of its Pods it creates a `Migration` checkpoint owned by the Job, heartbeats while it runs, and completes the responder when the checkpoint is `Completed` or `Failed`. The replacement Pod for that index gets `restoreFrom` pointing at the checkpoint. If the replacement reports `RestoreFailed`, the controller deletes it and the checkpoint and creates a cold replacement under the normal failure policy. Opted-out Pods are never checkpointed (the controller skips them; the kubelet would refuse regardless).
- **Rationale**: Core has no standard "node is being reclaimed" signal that arrives before termination; `DisruptionTarget` is set as the Pod is already being killed. The eviction-request responder chain in this tree exists for precisely this hand-off, and falls through to ordinary eviction if the responder stalls.
- **Consequence**: Job migration needs `EvictionRequestAPI` (alpha) as well as `ContainerCheckpointAPI`, and whatever handles the reclaim notice must create an `EvictionRequest`. With either gate off, Jobs behave as today (US7 scenario 2).
- **Alternatives considered**: Watching node taints (provider-specific keys, no hand-off protocol). A kubelet-driven capture on graceful shutdown (no way to hand the result to the Job controller in time).

## R16. Feature gate and version — **CONFIRM**

- **Decision**: `ContainerCheckpointAPI`, alpha, default off, depends on `ContainerCheckpoint`. The spec targets v1.39 but this tree builds as 1.38, and a gate versioned ahead of the binary cannot be enabled. The gate is registered at the tree's current version at implementation time and must read 1.39 if the change lands after the version bump. API group `checkpoint.k8s.io/v1alpha1` is off by default like every alpha group and needs `--runtime-config`.
- **Gate off**: group not served; `restoreFrom` and `migrationPolicy` dropped on create and preserved on update if already set (standard `dropDisabledFields`); controllers not started; kubelet manager not started. A kubelet with the gate off that still sees `restoreFrom` (API server on, node off) fails the container with `RestoreFailed`.

## R17. Configuration (FR-034)

- **Decision**:
  | Setting | Default | Where |
  |---|---|---|
  | Store check interval | 60s | kube-controller-manager component config |
  | Default `ttlSecondsAfterCompletion` | 7d | kube-apiserver flag (stamped at create) |
  | Default forensic retention | 90d | kube-apiserver flag (stamped at create) |
  | Max archive size | 64Gi | kube-apiserver (download), kube-controller-manager (import/verify), `KubeletConfiguration` (capture/restore) |
  | Egress denied/allowed CIDRs | none | all three |
  | Per-node enablement | on when gate on | `KubeletConfiguration.containerCheckpoint.enabled` |
- **Rationale**: Defaults that become part of the stored object are applied by the API server so they are visible and immutable from creation. The size limit is enforced where bytes flow; each component enforces its own value, so the smallest wins.

## R18. Quota, events, metrics, audit (FR-007, FR-035)

- **Decision**: No quota code; `count/containercheckpoints.checkpoint.k8s.io` already works, covered by an integration test. Events and metrics as listed in [data-model.md](./data-model.md) and [contracts/observability.md](./contracts/observability.md). Audit needs no code: object writes and `archive` GETs are ordinary API requests.

## R19. Testing approach

- **Decision**: Unit tests beside each package; integration tests under `test/integration/checkpoint` against a real API server with an in-process TLS registry fake (authz matrix, holds, grants, node restriction, egress guard, probe messages, download limits); node e2e in `test/e2e_node` extending `checkpoint_container.go` for capture and restore on a CRIU-capable runtime, skipped when the runtime lacks `container_restore`; cluster e2e under `test/e2e/node` tagged with the feature gate. The CRI fake (`cri-api/pkg/apis/testing`) gains restore support so kubelet unit tests cover the no-cold-start paths.

---

## Open points for reviewers

1. R10: runtime-side enforcement against crafted CRIU images (sig-node, runtime maintainers).
2. R12: whether the legacy kubelet endpoint should honour the opt-out.
3. R16: gate version versus the tree's current version.
4. R5: handing long-lived store credentials to nodes versus scoped registry tokens (sig-auth).
5. R14: `retainUntil` counted from creation rather than capture.

No `NEEDS CLARIFICATION` items remain.
