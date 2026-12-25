# Phase 0 Research: Container Checkpoint & Restore API

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions. Every item below is a decision taken for planning, with the reasoning and the options that lost. Items marked **(review)** change or pin down behaviour a PRD/spec owner may want to look at before implementation.

## What the repository already has

| Finding | Where | Consequence |
|---|---|---|
| Kubelet `POST /checkpoint/{ns}/{pod}/{container}` behind `ContainerCheckpoint` (beta, on), authorised as `nodes/checkpoint` | `pkg/kubelet/server/server.go`, `pkg/kubelet/server/auth.go`, `pkg/kubelet/kubelet.go` (`CheckpointContainer`) | Reuse `Kubelet.CheckpointContainer` → CRI `CheckpointContainer` for capture. Endpoint and its authz stay as they are (FR-041). |
| CRI has `CheckpointContainer`, and pod-level `CheckpointPod` / `RestorePod`; no per-container restore | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` | Container restore needs a CRI addition (R6). `RestorePod` restores a whole sandbox and is not usable for one container in a new Pod. |
| No OCI registry client vendored; `opencontainers/image-spec`, `opencontainers/go-digest`, `distribution/reference` are | `vendor/` | Registry client is written in-tree (R4). |
| Alpha API group with a KCM controller and REST storage, added recently | `pkg/apis/lifecycle`, `staging/src/k8s.io/api/lifecycle/v1alpha1`, `pkg/registry/lifecycle`, `pkg/controller/evictionrequest`, `cmd/kube-controller-manager/app/lifecycle.go` | Template for the new group's wiring. |
| `EvictionRequest` / `Eviction` API and `pod.spec.evictionResponders` (`EvictionRequestAPI` gate) with a built-in responder | `pkg/apis/lifecycle/types.go`, `pkg/controller/imperativeevictionresponder` | Hook for migration on preemption (R11). |
| Node authorizer graph + field-selector-scoped node list/watch; NodeRestriction admission | `plugin/pkg/auth/authorizer/node`, `plugin/pkg/admission/noderestriction` | Enforcement point for FR-019 / FR-042 and for cross-namespace restore (R7). |
| Node declared features framework with scheduler/admission integration | `staging/src/k8s.io/component-helpers/nodedeclaredfeatures`, `plugin/pkg/admission/nodedeclaredfeatures` | Keeps `restoreFrom` Pods off nodes that would ignore the field (R9). |
| Aggregated default roles, controller roles | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy,controller_policy}.go` | Where FR-039 / FR-040 land. |
| Pod log streaming subresource | `pkg/registry/core/pod/rest/log.go` | Pattern for the `archive` subresource (R10). |
| Versioned feature gates with dependency map | `pkg/features/kube_features.go`, `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` | `ContainerCheckpointAPI`: alpha 1.39, depends on `ContainerCheckpoint`. |

## Decisions

### R1. API surface: new group `checkpoint.k8s.io/v1alpha1`, four kinds

- **Decision**: Built-in group `checkpoint.k8s.io/v1alpha1` with `ContainerCheckpoint` (namespaced; subresources `status`, `archive`), `CheckpointStore` (namespaced; `status`), `ClusterCheckpointStore` (cluster; `status`), and `CheckpointRestoreGrant` (namespaced, in the *source* namespace). `restoreFrom` is a new field on core/v1 `Container`.
- **Rationale**: The annotation key in the PRD already uses `checkpoint.k8s.io`. `restoreFrom` must live in Pod templates (FR-020), so the types must be built in rather than a CRD. The spec's "cross-namespace restore allowance" needs an object owned by the source namespace; a dedicated kind lets `admin` own it without being able to edit checkpoints' immutable specs, and mirrors the ReferenceGrant shape people already know.
- **Alternatives**: allowance as a field on `ContainerCheckpoint` (spec is immutable and editable by `edit`, wrong owner); allowance as a namespace annotation (not per checkpoint, no RBAC granularity); putting the kinds in `node.k8s.io` or `lifecycle.k8s.io` (unrelated ownership).

### R2. Division of labour between components

- **Decision**:
  - **kube-apiserver**: types, validation, strategies, the `archive` streaming subresource, and a `ContainerCheckpoint` admission plugin for purpose authorisation, defaulting and retention holds.
  - **kube-controller-manager**, new `container-checkpoint-controller`: capture scheduling (Pod/container/store checks, one-in-flight, node assignment), imports, TTL expiry, archive deletion via finalizer, store probing, migration eviction responder.
  - **kubelet**: capture, upload, restore, archive cache. Only component that touches container state.
  - **kube-scheduler**: nothing new beyond the node-declared-feature filter it already runs.
- **Rationale**: Follows the existing split (controller decides, kubelet actuates through a node-scoped watch, as with Pods and ResourceClaims). Probing from one place gives one `Ready` condition per store.
- **Alternatives**: kubelet-driven probing (N nodes × M stores, conflicting results); apiserver-driven capture via the kubelet `/checkpoint` proxy (apiserver would hold long synchronous requests and still could not upload).

### R3. Archive envelope in the registry

- **Decision**: One OCI image manifest per checkpoint: `artifactType: application/vnd.kubernetes.containercheckpoint.v1`, empty config descriptor, exactly one layer of media type `application/vnd.kubernetes.containercheckpoint.archive.v1+tar` holding the runtime's tar byte-for-byte. `status.archive.digest` is the **layer** digest (what `kubectl checkpoint download` verifies); `status.archive.reference` is `<endpoint>/<repository>@<manifest digest>`. Repository layout: default store `<store repo>/<namespace>/<checkpoint name>`; namespace store `<store repo>/<checkpoint name>`. The manifest is also tagged with the checkpoint UID so a half-finished upload can be found and removed. Summary values (image, runtime, process count) are written as manifest annotations by the capturing kubelet and read from there for imports.
- **Rationale**: FR-007 (unmodified, single artifact, by digest). Per-namespace repository paths give FR-011 and the "separated per namespace and checkpoint name" entity rule a path prefix the control plane can compute itself. Reading the summary from annotations means the controller never downloads a 64 GiB layer to register an import.
- **Alternatives**: reuse CRI-O's "checkpoint image" convention (runtime-specific, and runtimes apply the archive's settings when restoring from it — the opposite of FR-024); gzip the layer (digest would no longer be the runtime output's digest).
- **(review)** Imports must use this envelope. "Any supported runtime" (FR-010) refers to the tar inside it; CI pushes with any OCI artifact tool. Missing annotations give an empty summary, not a failure.

### R4. Registry client: in-tree, minimal

- **Decision**: New package `pkg/checkpoint/registry` over `net/http`, using the vendored `image-spec`, `go-digest` and `distribution/reference`. Operations: ping, token exchange (Bearer challenge), start/cancel blob upload, chunked blob upload, blob GET, manifest PUT/GET/HEAD/DELETE, blob DELETE. Used by KCM, kubelet and kube-apiserver.
- **Rationale**: FR-017/FR-018 need control of every dial, redirect and `Authorization` header; a general-purpose client would have to be wrapped at every one of those points anyway. No new module in `go.mod`, so no `hack/pin-dependency.sh` work.
- **Alternatives**: `oras-go` or `go-containerregistry` (new vendored dependency trees for three core binaries; credential and redirect behaviour not ours to define); shelling out to the runtime's image service (CRI has no push).

### R5. Tenant-store egress policy (FR-017, FR-018)

- **Decision**: Package `pkg/checkpoint/egress` supplies the only `http.Transport` permitted for tenant-store traffic:
  - `https` only; `Proxy` disabled; no HTTP/3.
  - `net.Dialer.Control` checks the **connected IP** (after resolution, IPv4-mapped addresses unwrapped) against the policy, so every hop — endpoint, each redirect, token realm — is checked where rebinding cannot dodge it. A refused dial returns a typed error that callers map to `EndpointNotAllowed`; no request bytes are written and nothing from the destination is read.
  - `CheckRedirect` caps hops at 5, refuses downgrade to `http`, and never carries `Authorization` to a different host.
  - Credentials go only to the store endpoint's scheme+host+port and to the `realm` that endpoint's `WWW-Authenticate` names; the realm must be `https` and pass the same dial check. Bearer tokens go only to the store endpoint.
  - Always denied: loopback, link-local (incl. `169.254.169.254`, `fe80::/10`), unspecified, multicast, broadcast. Additionally denied: cluster ranges — KCM and kube-apiserver discover them from `ServiceCIDR` objects, `Node.spec.podCIDRs`, `Node.status.addresses`, the `kubernetes` EndpointSlices and their own `--service-cluster-ip-range` / `--cluster-cidr`; plus operator `deniedCIDRs`. Operator `allowedCIDRs` punches holes (for an in-cluster registry).
  - The kubelet cannot watch every Node, so it takes cluster ranges from `KubeletConfiguration.containerCheckpoint.tenantStoreEgress.clusterCIDRs`, adds its own addresses and Pod CIDRs, and **refuses tenant-store transfers when `clusterCIDRs` is empty** (reason `TenantStoreEgressNotConfigured`). The default store is unaffected.
  - Failure messages: URL, HTTP status and ≤ 1 KiB of body, with the password, the basic-auth string, and any token this client sent or received redacted, non-printable bytes escaped, and the URL's query and userinfo stripped.
- **Rationale**: Checking at connect time is the only place that covers DNS, redirects and token realms uniformly. Failing closed on the kubelet avoids a silent gap where a node would dial the service range because nobody told it what the range is.
- **Alternatives**: validate the hostname/IP once at admission or at probe time (rebinding and redirects bypass it); deny all RFC 1918 space by default (breaks ordinary on-prem registries; the operator can add it); a cluster-scoped policy object read by all three components (another kind; revisit for Beta).
- **(review)** The policy is configured in three components. `contracts/operations.md` lists the knobs; drift between them is an operator risk called out in the feature documentation.

### R6. Restore mechanism and "the Pod spec wins" (FR-024 – FR-027)

- **Decision**:
  - CRI: add `ContainerRestoreConfig restore` to `ContainerConfig` (`checkpoint_path`, `archive_digest`) and `bool container_restore` to `RuntimeFeatures`. Contract: the runtime builds the container from the `ContainerConfig`, sandbox and image exactly as for a cold start, then restores process state and the root-filesystem diff into it. It must compare the settings recorded in the archive (user, groups, capabilities, privileged, seccomp, AppArmor/SELinux, host namespaces, mount destinations) with the ones it just built and fail `CreateContainer` with `FAILED_PRECONDITION` and a message listing the differences. It must never apply a recorded setting or mount.
  - Kubelet: generates the config with the unchanged `generateContainerConfig` path (so volumes, env, ServiceAccount token and security context come from the Pod), sets `restore`, and never passes an archive through the `image` field. If the runtime does not advertise `container_restore`, the container fails `RestoreFailed`. After `CreateContainer` and before `StartContainer`, the kubelet reads `ContainerStatus` and checks mounts and `user` against what it sent; a mismatch removes the container and fails the restore.
  - Pod Security and other admission are untouched: they judge the Pod spec, and the Pod spec is what runs.
- **Rationale**: Only the runtime knows both the archive format and the effective OCI spec (image `USER`, default capabilities), so the comparison has to be there; the kubelet's post-create check and the feature bit keep an old or lax runtime from turning into a privilege path. Archive contents are parsed by the runtime only, and by nothing in the control plane (FR-012).
- **Alternatives**: kubelet parses `spec.dump`/`config.dump` itself (runtime-specific formats, untrusted parsing inside the kubelet, cannot compute image-derived defaults); new `RestoreContainer` RPC (duplicates `CreateContainer`'s whole config surface); apply archive settings and re-run admission (admission would be judging something the user did not submit).
- **(review)** Restore depends on container runtimes implementing the new CRI field. In-tree tests use the fake runtime and `test/e2e_node/criproxy`; node e2e against real runtimes is skipped until they advertise the feature.

### R7. Where restore permission is enforced (FR-021 – FR-023, FR-019, FR-042)

- **Decision**: The node authorizer is the gate. A node may `get` `ContainerCheckpoint` `A/X` only if (a) `X.status.nodeName` is that node and the capture is not terminal, or (b) a Pod bound to the node has a container with `restoreFrom` → `A/X`, `X` is not `Forensic`, and either the Pod is in `A` or a `CheckpointRestoreGrant` in `A` lists both the Pod's namespace and `X`. The same edges extend to the store object and its credentials Secret. The graph populator gains informers for the three checkpoint kinds it needs; grant changes re-evaluate affected edges. The kubelet does a live `GET` on every restore attempt (including restarts) and maps `403` → `CheckpointNotPermitted`, `404` or a non-`Completed` phase → `CheckpointNotReady`. NodeRestriction rejects mirror Pods that set `restoreFrom`.
  - Grants name checkpoints and namespaces explicitly (no selectors, no wildcards) in Alpha.
- **Rationale**: The archive and the store credentials must be unreachable, not merely unused, when the allowance is missing; the node authorizer already decides which Secrets a node can read from the Pods bound to it. The check is namespace-to-namespace and independent of who created the Pod. Because nothing is cached as "allowed", a cached archive never substitutes for the check.
- **Alternatives**: check at Pod admission (checkpoint may not exist yet; says nothing about later withdrawal; controllers create the Pods); a controller writing a verdict into Pod status (Pod status is writable by nodes); kubelet reads grants itself (nodes would need read access to every grant, and a compromised node would simply skip the check).
- **(review)** A restart of a restored container after the grant is withdrawn fails with `CheckpointNotPermitted`. The spec says running containers are unaffected and is silent on restarts; this is the conservative reading. Clusters that do not run the Node authorizer and NodeRestriction must not enable the gate; this is stated in the gate's documentation.

### R8. Purposes, forensic rules and holds (FR-028 – FR-032, FR-035, FR-039, FR-040)

- **Decision**: A virtual resource `checkpointpurposes` in `checkpoint.k8s.io`, checked by the admission plugin and the `archive` handler with `resourceNames` `diagnostic` / `migration` / `forensic`:

  | Verb | Needed for |
  |---|---|
  | `request` | creating a checkpoint with that purpose (in addition to `create containercheckpoints`) |
  | `download` | `forensic` only: reading `containercheckpoints/archive` of a forensic checkpoint |
  | `extend` | `forensic` only: moving `retainUntil` later |
  | `override` | `forensic` only: moving `retainUntil` earlier, or deleting before `retainUntil` |

  `edit` gets `request` on `diagnostic` and `migration`. `checkpoint-responder` gets `request`, `download`, `extend` on `forensic` and nothing on `migration`. Nobody but wildcard holders (cluster-admin) has `override`; RBAC escalation prevention stops namespace admins granting it. Forensic checkpoints must use the default store, cannot be imports, cannot carry owner references, are refused as `restoreFrom` sources by R7, and get `retainUntil` defaulted at admission.
- **Rationale**: One mechanism covers "responders cannot migrate", "ordinary users cannot create undeletable objects", "only responders download evidence" and "only operators lift holds", and it is ordinary RBAC that operators can audit. Precedent: `signers` with `approve`/`sign` in the certificates admission plugins.
- **Alternatives**: separate kind for forensic captures (duplicates the whole pipeline); a finalizer as the hold (anyone with `update` removes it); a validating admission policy shipped by default (no in-tree precedent for built-in VAPs carrying security guarantees).
- **(review)**
  - `retainUntil` defaults to *creation* time + 90 d (admission cannot know capture time; the difference is seconds).
  - Deleting a namespace that holds an unexpired forensic checkpoint blocks in `Terminating` until the hold expires or an operator overrides it. This is what "MUST NOT be deletable" implies; it is surfaced through the namespace's `NamespaceContentRemaining` condition.

### R9. Never cold-start a container that asked for restore (FR-026, gate-off edge case)

- **Decision**:
  - A node declared feature `ContainerCheckpointAPI`, inferred as required for any Pod with `restoreFrom`. Kubelets declare it when the gate is on, `containerCheckpoint.enabled` is true and the runtime advertises `container_restore`. Older kubelets, which would drop the unknown field and run the entrypoint, never get such Pods.
  - `restoreFrom` is dropped on create when the gate is off (`pkg/api/pod/util.go`), kept on update if already set. A kubelet that sees `restoreFrom` with its gate off fails the container with `RestoreFailed`.
  - Outcomes on the node: `CheckpointNotReady` / `CheckpointNotPermitted` → container `Waiting` with that reason, retried with back-off. Any other restore failure → `RestoreFailed`: with `restartPolicy: Always` the container stays `Waiting{RestoreFailed}` and restore is retried with the normal container back-off; with `Never`/`OnFailure` the kubelet fails the Pod with reason `RestoreFailed`. No path reaches the image entrypoint.
  - A restart of a restored container restores again.
- **Rationale**: Version skew is the realistic way to get a silent cold start; the declared-features filter exists for this. Failing the Pod for run-to-completion workloads lets Job-style controllers react instead of leaving a Pod waiting forever.
- **Alternatives**: a RuntimeClass or node label managed by operators (opt-in, easy to forget); always `Waiting` (Jobs hang); always fail the Pod (ReplicaSets hot-loop on a transient registry outage).

### R10. Download subresource (FR-036 – FR-038)

- **Decision**: `GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive`, implemented as a streamer in `pkg/registry/checkpoint/containercheckpoint`. The handler requires phase `Completed`, applies R8's `download` check for forensic checkpoints, **recomputes** the repository from store + namespace + name instead of trusting `status.archive.reference`, fetches the blob by `status.archive.digest` with the store's credentials (through `pkg/checkpoint/egress` for namespace stores), and streams it with `Content-Length` and a digest header. The request is classified long-running; a per-apiserver semaphore (`--checkpoint-archive-max-concurrent-downloads`, default 10) returns `429` with `Retry-After` when full; streams have an idle timeout and a fixed-size copy buffer. No range/resume. Audit logging comes from the normal request audit of the subresource.
- **Rationale**: Users have neither node nor registry access, so the apiserver has to carry the bytes; the semaphore keeps that from crowding out ordinary requests, since long-running requests bypass API Priority and Fairness seat accounting. Recomputing the path means a node that writes a bogus reference into status cannot make the apiserver serve another tenant's archive with operator credentials.
- **Alternatives**: redirect the client to the registry with a short-lived token (not portable across registries, exposes the registry); proxy through a kubelet (no node holds the archive after upload).

### R11. Migration (FR-004, FR-048, User Story 7)

- **Decision**:
  - `Migration` capture: the kubelet captures with the container left running, uploads, and only after the upload is verified terminates the **Pod** — target container first — setting phase `Failed`, reason `Migrated`, with a `DisruptionTarget` condition. A failed capture or upload leaves the Pod alone.
  - Opt-in: new `JobSpec.checkpointOnEviction{containerName, storeRef}`. When set (and `EvictionRequestAPI` is on), the Job controller adds the eviction responder `checkpoint.k8s.io/migrator` to the Pods it creates. The checkpoint controller implements that responder: on an Eviction that reaches it, it creates a `Migration` checkpoint labelled with the Job and completion index, heartbeats while it runs, and reports completion when the Pod has been terminated; on `Failed` it yields to the next responder so the Pod is evicted as it is today.
  - Replacement: when the Job controller creates a Pod and an unconsumed `Completed` `Migration` checkpoint exists for that Job (and index), it sets `restoreFrom` on the named container. A checkpoint is consumed once any Pod of the Job references it, whatever that Pod's outcome, so a failed restore is followed by an ordinary cold-start replacement.
- **Rationale**: Stopping one container of a Pod and leaving the rest would have the kubelet restart it from the image. Marking the Pod `DisruptionTarget` makes Job `podFailurePolicy` treat it as a disruption. The Eviction API is the in-tree, cloud-neutral form of a "termination notice" and already sequences responders ahead of the imperative eviction.
- **Alternatives**: hook into kubelet graceful node shutdown (seconds of budget, and the kubelet would need to create API objects); a Job annotation as opt-in (new behaviour belongs in a typed field); freezing the container during upload (no CRI pause).
- **(review)**
  - The spec says the *container* is stopped; this plan stops the Pod.
  - Work done between capture and stop is discarded — the replacement resumes from the capture point. Workloads with external side effects must tolerate replay; documented.
  - The automatic hook needs `EvictionRequestAPI` as well. `kubectl checkpoint --migrate` does not.

### R12. Opt-out annotation (FR-005)

- **Decision**: The kubelet reads `checkpoint.k8s.io/policy` from its own copy of the Pod immediately before calling the runtime, for every purpose; `Never` → `Failed/PolicyNever` with no file created. The controller applies the same check before assignment as a fast path, and the migration responder skips opted-out Pods. Any other annotation value is rejected by Pod validation when the gate is on. With `ContainerCheckpointAPI` on, the legacy kubelet `/checkpoint` endpoint also returns `403` for opted-out Pods.
- **Rationale**: SC-006 counts archives on any node, and the legacy endpoint shares `Kubelet.CheckpointContainer`. With the gate off nothing changes (SC-013).
- **(review)** The last sentence changes the legacy endpoint's behaviour for annotated Pods when the gate is on; its path and authorisation (FR-041) are untouched.

### R13. Capture safety on the node (FR-006 – FR-008, edge cases)

- **Decision**: Captures go to `<kubelet root>/checkpoints/api/<checkpoint UID>.tar` (`0600`, directory `0700`). Before capture the kubelet requires free space on that filesystem of at least the container's memory working set plus writable-layer usage plus the eviction-threshold headroom, capped by the maximum archive size; otherwise `Failed/InsufficientDisk`. After capture, size above the maximum → `Failed/ArchiveTooLarge`. The file is removed on every exit path and a start-up sweep removes leftovers. One capture per container on the kubelet in addition to the controller's one assignment per container. The controller fails assigned captures whose Pod is gone, whose node is lost, or that exceed a capture deadline, and removes any tagged partial upload.
- **Rationale**: Covers the disk-pressure and partial-file edge cases without a new resource-accounting mechanism.
- **Alternatives**: streaming straight from the runtime to the registry (CRI writes to a path).

### R14. Expiry and deletion (FR-033, FR-034)

- **Decision**: `spec.expiration{policy: AfterTTL|Never, ttlSeconds}`; unset `ttlSeconds` means the controller's `--container-checkpoint-default-ttl`. Forensic checkpoints have no expiration and are never auto-deleted. Captured checkpoints carry finalizer `checkpoint.k8s.io/archive-cleanup`: the controller deletes the manifest (and blob) and treats `404` as done. Imports get no finalizer. If the store object or its Secret no longer exists the finalizer is released with a warning event `ArchiveOrphaned` and a metric. Expiry of a checkpoint still referenced by non-terminated Pods emits a warning event first, then deletes.
- **Rationale**: A separate policy field removes the "is nil default or disabled?" ambiguity. Releasing the finalizer when the store is gone keeps namespace deletion from hanging forever.
- **(review)** The orphan case is a gap against SC-011 that only arises when a team deletes its store before its checkpoints.

### R15. Trust in node-reported status

- **Decision**: The controller writes `status.nodeName`, `status.podUID` and `status.archive.repository` at assignment. NodeRestriction lets a node update `containercheckpoints/status` only where `status.nodeName` is itself, only along `Capturing → Uploading → Completed|Failed`, and never those three fields. Summary strings are length-limited and treated as display-only.
- **Rationale**: FR-042, and it is the precondition for R10's recomputed path.

### R16. Testing approach

- **Decision**: Unit tests beside each package (validation, strategies, admission, authorizer graph, registry client and egress against `httptest` TLS servers including redirect/realm/rebinding cases, controller sync with fakes, kubelet managers with the fake runtime). Integration tests under `test/integration/checkpoint` with a real apiserver + controller, an in-process fake registry and a fake "node" client for RBAC, holds, grants, node authorisation, download limits and gate-off behaviour. `test/integration/etcd/data.go` and API round-trip fixtures for the new group. Node e2e extends `test/e2e_node/checkpoint_container.go` using `criproxy`; cluster e2e under `test/e2e/node` tagged `[Feature:ContainerCheckpointAPI]`, skipped unless the runtime advertises restore.
- **Rationale**: The security-relevant rules are all decidable without a real CRIU-capable runtime, so they get integration coverage that runs in presubmit.

## Open risks carried into implementation

1. Runtime support for the CRI restore field (R6) is outside this repository.
2. Three-place egress configuration (R5).
3. Namespace deletion blocked by forensic holds (R8).
4. Store credentials are push-capable and reach nodes that restore (FR-019 bounds *when*, not *what*); a separate pull credential is a Beta candidate.
5. No per-namespace quota on default-store bytes (spec assumption).
