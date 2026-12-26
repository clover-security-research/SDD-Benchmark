# Phase 0 Research: Container Checkpoint & Restore API

Nobody was available to answer questions, so every open point was decided here. Decisions that change or narrow what the spec says, or that a reviewer is likely to push back on, are marked **[confirm]**.

Findings about the repository that the decisions rest on:

- The kubelet already has the node-local endpoint (`pkg/kubelet/server/server.go`, `/checkpoint/`, gate `ContainerCheckpoint`, authorized as `nodes/checkpoint`) and `Kubelet.CheckpointContainer` → CRI `CheckpointContainer` (`pkg/kubelet/kubelet.go`, `pkg/kubelet/kuberuntime/kuberuntime_manager.go`).
- The CRI has `CheckpointContainer`, `CheckpointPod` and `RestorePod`. There is no way to restore a single container into an existing sandbox, and the kubelet does not call `RestorePod`.
- No OCI registry client is vendored. Only `github.com/distribution/reference`, `github.com/opencontainers/image-spec`, `github.com/opencontainers/go-digest` and `github.com/opencontainers/runtime-spec` are.
- `staging/src/k8s.io/component-base/version/base.go` has `DefaultKubeBinaryVersion = "1.38"`; a gate whose first version is later than that is `PreAlpha` and cannot be set (`featuregate/feature_gate.go`).
- The node authorizer is a graph (`plugin/pkg/auth/authorizer/node`) with per-type vertices; `PodCertificateRequest` is the most recent precedent for a node-scoped resource with a field selector and a `NodeRestriction` rule.
- `lifecycle.k8s.io/v1alpha1` (`EvictionRequest`, `Eviction`, `pod.spec.evictionResponders`, gate `EvictionRequestAPI`) is the repository's mechanism for a controller to act before a Pod is evicted, and the most recent example of adding an API group.
- `.specify/memory/constitution.md` is the unfilled template.

---

## R1. API group, version and kinds

- **Decision**: New group `checkpoint.k8s.io`, version `v1alpha1`, kinds `ContainerCheckpoint` (namespaced), `CheckpointStore` (namespaced), `ClusterCheckpointStore` (cluster-scoped). Internal types in `pkg/apis/checkpoint`, external in `staging/src/k8s.io/api/checkpoint/v1alpha1`, storage in `pkg/registry/checkpoint`. The group is alpha and therefore off unless `--runtime-config=checkpoint.k8s.io/v1alpha1=true`; all resources are additionally gated on `ContainerCheckpointAPI`.
- **Rationale**: Matches the `checkpoint.k8s.io/policy` key the spec already fixes. A dedicated group keeps RBAC rules, storage and enablement separate from `core`. `pkg/apis/lifecycle` is the template to copy.
- **Alternatives considered**: Adding to `node.k8s.io` (the objects are user-facing, not node configuration); a CRD (the node authorizer, `restoreFrom` and the download subresource need in-tree types).

## R2. Feature gate and version **[confirm]**

- **Decision**: One gate, `ContainerCheckpointAPI`, alpha, default off, read by kube-apiserver, kube-controller-manager and kubelet. It is registered at the version in `DefaultKubeBinaryVersion` at implementation time. That is `1.38` in this tree, not the `1.39` the spec names.
- **Rationale**: A gate registered at 1.39 in a 1.38 tree is `PreAlpha`; setting it is an error, so nothing could be tested. The version literal is one line to change when the tree moves to 1.39.
- **Alternatives considered**: Registering at 1.39 as the spec says (untestable here); separate gates per component (no user benefit, more skew combinations).
- The existing `ContainerCheckpoint` gate and endpoint are untouched (FR-002). Capture through the new API calls the same CRI RPC and does not require the old gate.

## R3. Who captures and uploads

- **Decision**: The kubelet captures and pushes. A new kube-controller-manager controller (`containercheckpoint-controller`) validates and assigns a request by writing `status.nodeName` and `status.podUID`; the kubelet watches `ContainerCheckpoints` with field selector `status.nodeName=<node>`, re-checks the live Pod, calls CRI `CheckpointContainer` into a private directory, hashes the archive, pushes it and writes the result to `status`.
- **Rationale**: The archive is on the node; routing tens of GiB through the API server or a controller is not viable. The controller/kubelet split is the same as scheduler/kubelet for Pods and gives the node authorizer a single field to key on (FR-022).
- **Alternatives considered**: kube-apiserver proxying to the kubelet `/checkpoint` endpoint and uploading (API server becomes a data path and needs registry push credentials); a DaemonSet uploader (needs node access, which the feature exists to remove).

## R4. Registry client

- **Decision**: A small in-tree OCI distribution client in `pkg/checkpoint/registry` built on `net/http`, using the vendored `image-spec`, `go-digest` and `distribution/reference` types. Operations: ping `/v2/`, bearer/basic token flow, start and cancel a blob upload (push probe), chunked blob upload, put/get/delete manifest, get/delete blob. No new vendored dependency.
- **Rationale**: Three binaries need it (kubelet push/pull, controller-manager probe/import/delete, API server download) and all control-plane use must go through one guarded transport (R10). The needed protocol subset is small; adding `oras-go` or `go-containerregistry` to `k8s.io/kubernetes` is a dependency-review item on its own and would not give the per-hop destination check.
- **Alternatives considered**: `oras.land/oras-go/v2` (new dependency tree, own redirect/token handling to audit); pulling through the CRI image service (no push, and the runtime would treat the archive as an image).

## R5. Artifact format, location and digest

- **Decision**: One OCI image manifest per checkpoint with `artifactType: application/vnd.kubernetes.checkpoint.container.v1`, an empty config descriptor and exactly one layer, the runtime's archive byte-for-byte (`application/vnd.oci.image.layer.v1.tar`). `status.archive.reference` is `<registry>/<repository>@sha256:<manifest digest>`; `status.archive.digest` is the layer digest, which is the digest of the file a user downloads. Summary fields are also written as manifest annotations. Imports accept any OCI/Docker v2 manifest with exactly one layer of media type tar or tar+gzip.
- Location: namespace store → the store's repository, tag `<checkpoint-name>-<uid>`. Cluster default store → repository `<store repository>/<namespace>/<checkpoint-name>-<uid>`.
- **Rationale**: Unmodified single artifact (FR-008); layer digest lets `kubectl` verify without understanding manifests (FR-055); the per-namespace path gives import confinement something to check (FR-021, FR-030); single-layer images are what existing runtime tooling produces for checkpoint images (FR-029).
- **Alternatives considered**: Layer digest as the reference (cannot be deleted or listed in most registries); zstd layers (no decoder vendored, and the kubelet must read the archive's recorded settings).

## R6. Credentials

- **Decision**: `CheckpointStore.spec.credentialsSecretRef` names a `kubernetes.io/dockerconfigjson` Secret in the same namespace. Kubelets read it through the node authorizer only while entitled (R8). `ClusterCheckpointStore.spec.credentialsSecretRef` names a Secret in an operator-chosen namespace, read only by kube-controller-manager (probe, delete) and kube-apiserver (download). Kubelets authenticate to the default store with their existing image credential keyring (`pkg/credentialprovider`: node docker config and credential-provider plugins) matched on the store's registry host.
- **Rationale**: Tenants never see default-store credentials (FR-021); no new node-side secret distribution; the spec already accepts one node credential for the whole default store.
- **Alternatives considered**: Letting nodes read the default-store Secret (every node could then read a kube-system Secret through the API); per-namespace short-lived tokens for the default store (registry-specific, out of Alpha).

## R7. Request acceptance, assignment and serialization

- **Decision**:
  - The admission plugin (R9) stamps `spec.source.pod.uid` from the live Pod when the client left it empty. The controller and the kubelet both require the live Pod's UID to match; a namesake is never captured.
  - The controller fails a request (`PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `PolicyNever`, `StoreNotFound`, `StoreNotReady`, `NoDefaultStore`, `DefaultStoreAmbiguous`) without assigning it. Otherwise it assigns the oldest non-terminal checkpoint per (Pod UID, container) and leaves later ones `Pending` (FR-007).
  - The kubelet holds a per-container lock, limits concurrent captures per node (`KubeletConfiguration.containerCheckpoint.maxConcurrentCaptures`, default 1), re-reads the Pod from its own pod manager immediately before the CRI call (FR-013) and enforces the size limit after capture, before upload (FR-010).
  - The controller fails an assigned checkpoint whose Pod is gone, whose node is gone or `NotReady` beyond a timeout, or that has made no progress within a deadline (default 30 min), so nothing stays in progress forever.
  - Per-namespace count limits use the existing generic object-count quota: `count/containercheckpoints.checkpoint.k8s.io` in a `ResourceQuota` (FR-011). No new quota code.
- **Rationale**: Uses existing mechanisms; every check that guards a security property is made twice, once where it gives a good error and once where it cannot be bypassed.
- **Alternatives considered**: Rejecting bad requests at admission (the spec asks for `Failed` with a reason, and the Pod may legitimately appear moments later for controllers); a bespoke quota (object-count quota already does it).

## R8. Node access (FR-022)

- **Decision**: Extend the node authorizer graph with `containerCheckpoint` and `checkpointStore` vertices and these edges, each present only while the stated condition holds:
  - checkpoint → node: `status.nodeName` is that node and the phase is not terminal.
  - checkpoint → pod: the Pod is bound, has a container with `restoreFrom` naming the checkpoint, and is entitled (same namespace, or the Pod's namespace is in `spec.sharedWith` and the purpose is not `Forensic`).
  - store → checkpoint (`spec.storeName`), secret → store (`credentialsSecretRef`).
  Nodes get `get` on a reachable checkpoint, store and secret; `list`/`watch` on checkpoints only with `status.nodeName=<self>`; `update`/`patch` on `containercheckpoints/status` only for checkpoints assigned to them. `NodeRestriction` additionally limits a node's status update to `phase`, `captureTime`, `archive`, `summary`, `sourceStopped` and node-owned conditions, forbids changing `nodeName`, `podUID`, `imported` and `retainUntil`, and forbids leaving a terminal phase.
- **Rationale**: This is how Secrets, ConfigMaps, ResourceClaims and PodCertificateRequests are already scoped. Entitlement is in the graph, so an unshared checkpoint is unreadable by the node regardless of what is in its cache.
- **Alternatives considered**: A blanket RBAC grant to `system:nodes` (any node reads every archive location and store credential); kubelet-only checks (a compromised node ignores them).

## R9. Authorization beyond plain RBAC verbs

- **Decision**: A new admission plugin `ContainerCheckpoint` (`plugin/pkg/admission/containercheckpoint`, validating plus one mutation, on by default, inert when the gate is off) performs secondary authorization with the API server's authorizer, the way the certificates plugins check `approve`/`sign`:

  | Action | Extra check for the requesting user |
  |---|---|
  | create, purpose `Diagnostic` | `create` on `containercheckpoints/diagnostic` |
  | create, purpose `Migration` | `create` on `containercheckpoints/migration` **and** `delete` on the target Pod |
  | create, purpose `Forensic` | `create` on `containercheckpoints/forensic` |
  | update `containercheckpoints/retention`, later date | none beyond the subresource verb |
  | update `containercheckpoints/retention`, earlier date or unset | `delete` on `containercheckpoints/retention` |
  | delete a Forensic checkpoint under hold | always refused; an operator first releases the hold |

  `edit`/`admin` get `diagnostic` and `migration`; only `checkpoint-responder` gets `forensic`. Download is the real subresource `containercheckpoints/archive` (verb `get`), granted to `edit`, `admin` and `checkpoint-responder`, not `view`.
- **Rationale**: FR-044 says the responder role creates Forensic checkpoints and nothing else, in every namespace. With a single `create` verb that is impossible, since the role must hold `create` on the resource. A per-purpose permission makes the role table in FR-057 exact. Refusing DELETE at admission (rather than a finalizer) keeps a held object from ever entering a terminating state, and makes namespace deletion wait, which is the edge case the spec asks for.
- **Alternatives considered**: Forensic-only extra check (responders could then create Diagnostic checkpoints anywhere); a finalizer for the hold (anyone with `update` can strip finalizers, and a terminating object cannot be un-deleted); virtual verbs on the main resource (`create-forensic`; less conventional than subresource-shaped permissions).
- **Cost [confirm]**: a custom role needs two rules to create checkpoints (`containercheckpoints` and `containercheckpoints/<purpose>`). Documented in the contract.

## R10. Destination restriction for control-plane connections (FR-026)

- **Decision**: `pkg/checkpoint/registry` builds its `http.Transport` with a `net.Dialer.Control` hook that checks the resolved IP of every connection — first request, each redirect hop, token service, blob CDN — against a policy before connecting. The transport sets `Proxy: nil` so the checked address is the address used. Policy:
  - Always refused, not overridable: loopback, link-local (including `169.254.169.254` and `fe80::/10`), unspecified, multicast.
  - Refused by default: RFC 1918, CGNAT `100.64.0.0/10`, IPv6 ULA `fc00::/7`, the service and cluster CIDRs known to the component, the API server's advertise address.
  - Operator additions and exceptions: `--container-checkpoint-store-allowed-cidrs` and `--container-checkpoint-store-denied-cidrs` on kube-apiserver and kube-controller-manager. Denied wins over allowed.
  A refusal surfaces as `EndpointNotAllowed` with the sanitized URL and no response content. Redirects are followed manually (max 5), HTTPS only, and `Authorization` is never forwarded across hosts.
- **Rationale**: Checking at dial time is the only place immune to DNS rebinding and redirects. "Control-plane addresses" cannot be enumerated reliably, so private ranges are closed by default and the operator opens the ranges where trusted registries live (an in-cluster registry Service is the common case and needs one flag).
- **Alternatives considered**: Validating the hostname at admission (rebinding, redirects); routing through the egress selector only (it chooses a path, it does not restrict destinations).
- Kubelet connections are not in scope of FR-026: a kubelet reaching a tenant-named registry is what image pulls already do. The kubelet uses the same client with only the non-overridable refusals.
- **[confirm]** The two flags must be kept equal on both control-plane binaries; a mismatch means a store that probes `Ready` cannot be downloaded from, or the reverse.

## R11. Probe and its diagnostics (FR-023 to FR-025, FR-027)

- **Decision**: `checkpointstore-controller` in kube-controller-manager probes on create/update and every `--container-checkpoint-store-probe-interval` (60s), 10s total per probe: `GET /v2/` → token flow if challenged → `POST /v2/<repo>/blobs/uploads/` → cancel the upload session. Result goes to condition `Ready` with reasons `Ready`, `EndpointNotAllowed`, `Unreachable`, `TLSFailed`, `AuthFailed`, `PushDenied`, `RepositoryNotFound`, `NotARegistry`, `CredentialsNotFound`, `InvalidCredentials`, plus `status.lastProbeTime`, `status.failedURL`, `status.httpStatus`.
  - Registry-protocol error (JSON body with an `errors` array): message includes code and message text, control characters stripped, truncated to 1 KiB.
  - Anything else: message gives content type, body length, "not a registry response" and the redirect host if any; the body is discarded unread beyond what is needed to classify it.
  - URLs are printed without userinfo, query or fragment. Credentials and tokens are never passed to loggers; the client type has no `String()` that includes them.
- **Rationale**: Starting and cancelling an upload proves push permission without leaving an artifact.
- **Alternatives considered**: Pushing and deleting a marker blob (leaves garbage when delete is denied, which is common).

## R12. Container restore in the CRI

- **Decision**: Add to the CRI (`staging/src/k8s.io/cri-api`):
  - `ContainerConfig.restore` (`ContainerRestore { string checkpoint_path }`): create this container from the archive at that node-local path. The supplied `ContainerConfig` is authoritative for security context, mounts, devices, environment and resources; the runtime must fail the call rather than apply a setting from the archive that differs, and must not create mounts the config does not list.
  - `RuntimeFeatures.container_restore`: set by runtimes that implement the field.
  The kubelet refuses to start a `restoreFrom` container with `RestoreFailed` when the runtime does not advertise the feature, so an older runtime that would ignore the field never cold-starts it (FR-041).
- **Rationale**: `RestorePod` creates a new sandbox and takes all containers; the spec restores one container into a normally created Pod. The wording mirrors the contract `RestorePod` already sets for restore-time configuration.
- **Alternatives considered**: Passing the archive as the container image (today's CRI-O convention; restore is then implicit, the runtime applies the archive's settings, and the kubelet cannot tell an unsupporting runtime from a supporting one); reusing `RestorePod` (wrong granularity).
- **[confirm]** This is a CRI change and needs sig-node and runtime maintainers' agreement; until a runtime ships it, restore e2e runs against a patched runtime.

## R13. Security settings and mounts on restore (FR-038 to FR-040, FR-042)

- **Decision**: Two independent layers.
  1. Kubelet pre-check. After the digest check and before any CRI call, the kubelet reads the archive's recorded OCI runtime spec (`spec.dump`, via the vendored `runtime-spec` types) and compares it with the `ContainerConfig` it generated for this container from the admitted Pod: uid, gid, supplementary groups; each capability set; `noNewPrivileges`; seccomp profile; AppArmor profile; SELinux label; which of pid/net/ipc/user namespaces are private; masked and read-only paths and device access (how "privileged" shows up in a runtime spec). Any difference → `RestoreSettingsMismatch`, with an event listing the differing setting names (not values from the archive beyond a bounded length). Every bind mount destination recorded in the archive must be one the kubelet generates for this Pod (declared volumes plus the kubelet's own standard mounts); an extra one is the same failure. An archive with no readable recorded spec fails the same way.
  2. CRI contract (R12): the runtime applies the kubelet's config, not the archive's.
  Environment, volumes and the service-account token come from the kubelet-generated config, as for any container. No admission step is added; Pod Security and policy engines see the Pod as submitted.
- **Rationale**: The archive is untrusted input (imports, FR-029). The kubelet check gives the specified failure and event; the CRI contract means a kubelet parsing gap does not become a privilege gain.
- **Alternatives considered**: Comparing in the runtime only (no uniform reason or event, and trust in every runtime's diligence); the PRD's "apply the archive's settings" (rejected by the spec).

## R14. Restore flow in the kubelet

- **Decision**: In `startContainer`, for a container with `restoreFrom` (gate on): resolve the checkpoint through the API (authorized per R8) → entitlement re-check → fetch the archive into a digest-keyed cache under `<root-dir>/checkpoints/cache` (mode 0700, bounded by `containerCheckpoint.cacheMaxBytes`, least-recently-used eviction, never evicting an archive in use) → verify the layer digest against `status.archive.digest` → R13 pre-check → `CreateContainer` with `restore` → normal start. Failures surface as the container's waiting reason and an event, retried with the existing back-off, never falling back to a cold start: `CheckpointNotFound`, `CheckpointNotReady`, `CheckpointNotShared`, `RestoreSettingsMismatch`, `RestoreFailed`. A restart of a restored container restores again.
  - `restoreFrom` is allowed on containers and init containers, not ephemeral containers, and is immutable.
  - Scheduling to capable nodes uses the existing node-declared-features framework (`staging/src/k8s.io/component-helpers/nodedeclaredfeatures`): kubelets with the gate on declare `ContainerCheckpointAPI`, and Pods using `restoreFrom` require it.
- **Rationale**: Same shape as image pull errors, so users and tooling already know where to look. The cache is consulted only after the API-level entitlement check for this Pod (FR-037).
- **Alternatives considered**: Blocking in the scheduler until the checkpoint completes (the spec says the Pod waits after scheduling).
- **Gate off after use**: the API server drops `restoreFrom` on create unless already set (`pkg/api/pod/util.go`), and a kubelet with the gate off does not restore. For a Pod that already carries the field it reports `RestoreFailed` ("feature disabled") rather than cold-starting, so FR-041 holds across a disable. **[confirm]** This is the one place where "disabled" is distinguishable from "never existed" (SC-012); the alternative is silently cold-starting a workload that asked for restore.

## R15. Migration stop and the Job hook (FR-015 to FR-017) **[confirm]**

- **Decision — stop**: For a `Migration` checkpoint the kubelet, after the push is confirmed, kills the container immediately, suppresses its restart for that Pod UID, and reports `Completed` with `status.sourceStopped=true`. The controller then deletes the Pod with a UID precondition. On any failure the container is not touched and the Pod is not deleted.
- **Rationale**: A stopped container in a Pod with `restartPolicy: Always` would be restarted cold within seconds, so the only stop that holds is removing the Pod; this is also why FR-016 requires permission to delete it. Killing first avoids a graceful-termination window in which the process changes external state after its memory was captured.
- **Alternatives considered**: Graceful Pod deletion only (state diverges after capture); stopping the container and leaving the Pod (it restarts cold, or sits broken).
- The CRI's `CheckpointContainer` leaves the process running, so work between capture and stop is lost; SC-011 allows exactly that.
- **Decision — Job hook**: New optional `JobSpec.checkpointPolicy.onPreemption { containerName, storeName }`. When set (and both `ContainerCheckpointAPI` and `EvictionRequestAPI` are on), the Job controller adds itself as an eviction responder (`batch.kubernetes.io/job-checkpoint`) to the Pods it creates. On an `Eviction` for such a Pod it creates a `Migration` checkpoint owned by the Job, reports progress on the `Eviction`, and completes its responder turn when the checkpoint is `Completed` or `Failed`. A replacement Pod gets `restoreFrom` pointing at the newest `Completed` Migration checkpoint of that Job not yet used by another of its Pods (matched by completion index for Indexed Jobs). A failed or refused checkpoint (`PolicyNever` included) means the replacement starts cold, as today.
- **Rationale**: The eviction-responder API is this repository's way to do work before a Pod goes away; watching `DisruptionTarget` is too late because the Pod is already terminating.
- **Alternatives considered**: Annotation opt-in (untyped, unvalidated); a node-shutdown hook in the kubelet (covers only one preemption source and needs API access the kubelet should not have).
- **Limit**: preemption paths that delete Pods without an `EvictionRequest` are not covered in Alpha. The Job controller's service account passes the `migration` and Pod-delete checks through its bootstrap role.

## R16. Import (FR-028 to FR-031, FR-051)

- **Decision**: `spec.source.archive.reference` must parse as a digest-pinned reference (API validation). The admission plugin rejects a reference outside the named store's registry and repository (equal to, or a sub-path of, the store repository; for the default store, under `<repository>/<namespace>/`). The controller re-checks, fetches only the manifest with the store's credentials through the guarded client, requires one layer within the size limit, and sets `Completed`, `status.imported=true`, archive reference/digest/size and a summary from manifest annotations (each value sanitized and cut to 256 bytes). Imports are `Diagnostic` only. Deleting an imported checkpoint never touches the registry.
- **Rationale**: The summary cannot come from the archive contents without downloading up to 64 GiB into the control plane; annotations are what capture writes and what other tools can set.
- **Alternatives considered**: Kubelet-side import job to read the archive (a node gets work for an object not bound to it).

## R17. Lifetime, hold and deletion (FR-045 to FR-052)

- **Decision**:
  - `spec.ttlSecondsAfterFinished` (mutable; default from `--container-checkpoint-default-ttl`, 7 days) applies to `Completed` and `Failed` non-forensic checkpoints and to `Failed` forensic ones.
  - Forensic: `spec.retentionSeconds` (set at creation or defaulted by the controller from `--container-checkpoint-default-forensic-retention`, 90 days). The controller sets `status.retainUntil = captureTime + retention`. The value changes only through the `containercheckpoints/retention` subresource (R9). A Forensic checkpoint is under hold from creation until it is `Failed` or `retainUntil` has passed. After that it is deletable normally; it is not deleted automatically.
  - Finalizer `checkpoint.k8s.io/archive-cleanup` on captured (not imported) checkpoints: on deletion the controller deletes the manifest and blob with the store's credentials, records `ArchiveDeleted` or a condition `ArchiveCleanupFailed` with the store's reason, and retries with back-off. Registry "not found" counts as deleted.
  - Update validation allows changes to `spec.ttlSecondsAfterFinished` and `spec.sharedWith` only; everything else in `spec` is immutable. `sharedWith` must be empty for `Forensic`.
- **Rationale**: Retention relative to capture time needs a controller-computed date; keeping the user's input as a duration avoids clock arithmetic in clients. A finalizer is correct here, unlike for the hold, because it expresses pending cleanup rather than permission.
- **Alternatives considered**: Auto-deleting forensic checkpoints at expiry (the spec says "becomes deletable"); owner references to the Pod (the checkpoint must outlive it).

## R18. Download (FR-053 to FR-056)

- **Decision**: `GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive`, a connect-style subresource that streams the layer blob with `Content-Length` and `Docker-Content-Digest`-style header `X-Checkpoint-Digest`. The API server reads the store Secret with its loopback client, uses the guarded client and the egress selector, and limits concurrency with `--container-checkpoint-max-concurrent-downloads` (default 5; excess gets 429 with `Retry-After`). Non-`Completed` checkpoints return 409. The request is long-running for timeout purposes and appears in audit like any subresource GET. `kubectl checkpoint download` writes to `<file>.partial`, hashes while writing, renames on match and deletes on mismatch. No range/resume in Alpha.
- **Rationale**: The API server is the only component users can reach without node or registry access. A separate subresource gives the separate permission (FR-054).
- **Alternatives considered**: Redirecting the client to the registry with a signed URL (needs registry access and is registry-specific).

## R19. Opt-out marking (FR-012 to FR-014)

- **Decision**: `checkpoint.k8s.io/policy` is a Pod **annotation**. With the gate on, Pod validation accepts only `Never` or `Allowed` for it and Pod update validation refuses to change or remove it once it is `Never` (adding `Never` to a running Pod is allowed). Evaluation fails closed: any value other than absent or `Allowed` is treated as `Never`. The controller checks before assignment, the kubelet checks its own copy of the Pod immediately before the CRI call; either yields `PolicyNever` with nothing written.
- **Rationale**: Annotations are where per-Pod policy markers live; metadata annotations are otherwise mutable, so the immutability rule has to be explicit in validation.
- **Alternatives considered**: A label (not selected on, and label updates are commonly delegated more widely); a Pod spec field (larger API change for a boolean).

## R20. Tooling, metrics, events, audit (FR-058 to FR-061)

- **Decision**:
  - `kubectl checkpoint create POD -c CONTAINER [--purpose] [--retention] [--store] [--ttl] [--name] [--wait]` and `kubectl checkpoint download NAME -o FILE`, in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`; `--purpose=Forensic` and `--purpose=Migration` are the forensic and migration forms. Printers and `describe` for the three kinds.
  - Metrics (component-base, ALPHA): controller-manager `container_checkpoint_captures_total{purpose,result}`, `container_checkpoint_archive_size_bytes`, `checkpoint_store_probe_total{scope,result}`; kubelet `kubelet_container_checkpoint_capture_duration_seconds{purpose,result}`, `kubelet_container_restore_total{result}`, `kubelet_container_restore_duration_seconds{result}`; apiserver `apiserver_container_checkpoint_downloads_total{code}`. No namespace, name or URL labels.
  - Events exactly as listed in FR-060.
  - Audit needs no code: the resources and subresources are ordinary API requests. The plan adds an integration test asserting the audit entries exist.
- **Rationale**: Follows existing `kubectl` verb-noun subcommands (`kubectl rollout`, `kubectl certificate`) and metric naming rules.

## R21. Constitution

- **Decision**: The constitution file is an unfilled template, so there are no ratified principles. The gates in `plan.md` are taken from `AGENTS.md`, which is the binding project guidance in this repository.
- **Alternatives considered**: Inventing principles (not this step's job; `/speckit-constitution` exists for that).

## Remaining unknowns

None block planning. Items marked **[confirm]** are decisions made without an owner available: R2 (gate version), R9 (two-rule custom roles), R10 (flag parity), R12 (CRI change), R14 (behaviour of a set `restoreFrom` after disable), R15 (Pod deletion after Migration; dependency on `EvictionRequestAPI`).
