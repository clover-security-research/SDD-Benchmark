# Research: Container Checkpoint & Restore API

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

No clarification round was held. Each decision below was made by the planner and is open to review. The spec's own Assumptions section already resolves the PRD conflicts (policy `Never` covers all purposes; cross-namespace restore needs only Pod create).

## Existing code this feature builds on

| Area | Location | State today |
|------|----------|-------------|
| Feature gate `ContainerCheckpoint` | `pkg/features/kube_features.go:199,1455` | Beta since 1.30, on by default. New gate must depend on it. |
| Kubelet checkpoint endpoint | `pkg/kubelet/server/server.go:118,702-709,1298` (`/checkpoint/{podNamespace}/{podID}/{containerName}`) | Node-level, gated, writes to the kubelet's local checkpoints directory. Returns the path as `items`. |
| Kubelet host method | `pkg/kubelet/kubelet.go:3797` (`CheckpointContainer`) | Resolves the container, sets `options.Location` under `getCheckpointsDir()`, calls the runtime. |
| Node authorization of the endpoint | `pkg/kubelet/server/auth.go:76,127` | Maps `/checkpoint/*` to `nodes/checkpoint` subresource. Must stay unchanged (FR-045, FR-050). |
| CRI capture RPC | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:163-164,2440-2451` | `CheckpointContainer(container_id, location, timeout)`. No restore RPC. |
| CRI container creation | `api.proto:1438` (`ContainerConfig`), `:1570` (`CreateContainerRequest`) | `image` is an `ImageSpec`. No typed restore source. Annotations are documented as not to be used for behaviour. |
| Pod spec, restart rules precedent | `staging/src/k8s.io/api/core/v1/types.go:3356,5724` | `RestartPolicyRules` was added as an alpha per-container field behind a gate. Same wiring pattern applies to `restoreFrom`. |
| New alpha API group precedent | `staging/src/k8s.io/api/lifecycle/v1alpha1`, `pkg/apis/lifecycle`, `pkg/registry/lifecycle/{eviction,evictionrequest}`, gate `EvictionRequestAPI` (`kube_features.go:486,1643`) | Full alpha group with API, registry, controller and an eviction responder. Closest model for this feature. |
| Controller wiring precedent | `cmd/kube-controller-manager/app/lifecycle.go` (evictionrequest, imperativeevictionresponder), `pkg/controller/imperativeevictionresponder/metrics` | Controllers under `pkg/controller/<name>` with `config/`, `metrics/` subpackages, registered in `cmd/kube-controller-manager/app`. |
| Built-in role aggregation | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:402-435` | `view`, `edit`, `admin` aggregate by `rbac.authorization.k8s.io/aggregate-to-*` labels. |
| Pod container status reasons | `pkg/kubelet/kubelet_pods.go:89` (`ContainerCreating`) | Existing waiting reason to reuse for `CheckpointNotReady`. |
| E2E node test | `test/e2e_node/checkpoint_container.go`, feature tag `test/e2e/feature/feature.go:51` (`CheckpointContainer`) | Exercises the node endpoint only. Feature tag can be reused. |
| Integration tests | `test/integration/{evictionrequest,evictions,imperativeevictionresponder,job,cronjob}` | Pattern for controller integration tests. |
| Eviction responders | `staging/src/k8s.io/api/core/v1/types.go:4932` (`Pod.spec.evictionResponders`) | Gated by `EvictionRequestAPI`. Candidate hook for the Migration flow. |

## Decisions

### D1. API group and object shape

- **Decision**: New group `checkpoint.k8s.io`, version `v1alpha1`, with namespaced `ContainerCheckpoint` and `CheckpointStore`, and cluster-scoped `ClusterCheckpointStore`. Subresources: `containercheckpoints/status` and `containercheckpoints/archive` (GET, streamed download).
- **Rationale**: The spec's Key Entities and PRD name these objects. A subresource for the archive keeps RBAC expressible with the standard `get` verb (FR-041, FR-043).
- **Alternatives considered**:
  - Pod annotations and a status-only design: rejected, since archive metadata, retention, TTL, finalizers and per-container queueing need their own lifecycle and status.
  - Reuse of the `lifecycle.k8s.io` group: rejected, since checkpoints are not eviction intents.

### D2. Restore field on the Pod spec

- **Decision**: Add `Container.restoreFrom` (type `ContainerRestoreSource`: `name`, `namespace` optional). Container only, not `EphemeralContainerCommon`. Behind `ContainerCheckpointAPI`.
- **Rationale**: FR-023 requires it in Pod templates, so it must be in `PodSpec`. Ephemeral containers are not restorable in the spec, so leaving them out keeps the surface small.
- **Alternatives considered**: a new Pod-level list of restore sources (rejected: the spec ties a restore to one container). An annotation (rejected: controllers must see it in typed form and validation must run on it).

- **Revision (implementation)**: `EphemeralContainerCommon` must mirror `Container` field for field. `staging/src/k8s.io/api/core/v1/types_test.go` (`TestEphemeralContainer`) enforces it. So `restoreFrom` is also added to `EphemeralContainerCommon` with the same tag, and `pkg/apis/core/validation` rejects it there (FR-024). The field is not usable on ephemeral containers.
### D3. Where capture runs and who uploads

- **Decision**: The kubelet performs capture via the existing CRI `CheckpointContainer` into a node-local staging path, then the kubelet pushes the archive to the store as an OCI artifact. The control plane owns the object lifecycle and the store probe.
- **Rationale**: Only the node can reach the runtime and the process state. The archive is written once and addressed by digest (spec Key Entities).
- **Alternatives considered**: a control-plane uploader that pulls from the node through the kubelet proxy (rejected: moves large archives through the API server path, and the spec puts the store probe in the control plane, not on nodes).

### D4. Store credentials reach the node

- **Decision**: The node authorizer gains a graph edge so that a kubelet may `get` the credentials Secret of a `CheckpointStore` (namespace Secret) or the default store Secret only when a `ContainerCheckpoint` bound to that node references the store. The node uses the Secret only for that upload or restore pull.
- **Rationale**: Keeps nodes unable to read arbitrary Secrets (the existing node-authorizer rule for pod-referenced Secrets is the model). Tenants still cannot read the default store Secret (FR-018), because the edge exists only for the node bound to the capture.
- **Alternatives considered**: nodes holding cluster-wide Secret read (rejected: broad). Tokens to the registry from the API server (rejected: registry does not accept Kubernetes tokens).
- **Verify**: the node authorizer graph in `plugin/pkg/auth/authorizer/node/` for how pod-scoped Secret edges are added.

### D5. Restore path into the runtime

- **Decision**: Add a typed restore source to CRI `ContainerConfig` (new field, next free number, verified at implementation time). The kubelet fetches and caches the archive per digest under the node's checkpoints directory (FR-031), then calls `CreateContainer` with that source. The runtime restores instead of starting the image entrypoint. If restore fails, the kubelet reports `RestoreFailed` and never starts a cold container (FR-030).
- **Rationale**: Restore must be expressed in CRI for every runtime. An untyped annotation would make the contract weaker.
- **Alternatives considered**: a separate `RestoreContainer` RPC (rejected: a restored container is still a container created in a sandbox, so `CreateContainer` is the natural hook).
- **Risk**: the CRI runtimes named in the spec (containerd 2.x, CRI-O 1.25+) must implement this field. This is an external dependency that gates Phase E. Confirm with runtime maintainers before implementing.

- **Implementation findings (T001, T003)**:
  - T001: the next free `ContainerConfig` field number is **19**. Fields 1–18 are in use and no number is reserved. Recorded for T079, which is not yet implemented.
  - T003 result: **blocked**. A search on 2026 containerd advisories found that restore through `CreateContainer` is being removed. containerd 2.2.7 and 2.3.4 disable it by default (`enable_experimental_restore_via_create`), and 2.4.0 removes it. CVE-2026-95837 says CRIU takes the process security state from the checkpoint, so a restore can bypass the destination security context. A SIG Node thread proposes removing this path. Sources: https://groups.google.com/a/kubernetes.io/g/sig-node/c/tsdff1ptP-0 and https://osv.dev/CVE-2026-95837
  - Consequence: the CRI field (T079/T080) and the runtime-facing restore tasks (T081, T085, T090) stay open. D5 needs a new decision from sig-node before Phase E. Non-runtime parts of US2 can still land.

### D6. Serialization per container (FR-006)

- **Decision**: The checkpoint controller keeps one in-flight capture per `(podUID, containerName)`. Other requests stay `Pending`. The kubelet also refuses a second concurrent capture for the same container.
- **Rationale**: The controller owns scheduling, the kubelet guards the runtime call.
- **Alternatives considered**: kubelet-only queueing (rejected: the controller must show `Pending` and the reason).

### D7. Policy `checkpoint.k8s.io/policy: Never`

- **Decision**: Enforced in two places: the checkpoint controller marks the object `Failed` with reason `PolicyNever` before any node work, and the kubelet refuses the capture as a second check. No archive is written in either case.
- **Rationale**: Defense in depth for a compliance rule (US6, SC-006). The controller gives the visible reason. The kubelet guard covers direct node-side requests.
- **Alternatives considered**: admission-time rejection (rejected: the spec requires the object to exist and move to `Failed`).

### D8. Migration on preemption

- **Decision**: Opt-in via the Job's pod template annotation `checkpoint.k8s.io/migrate-on-preemption: "true"`. The controller honours it only when the Pod's controller owner is a Job. The reclaim signal is an `EvictionRequest` targeting the Pod. A checkpoint responder registered on the Pod's `evictionResponders` creates a `Migration` checkpoint and waits for it, bounded by a 90-second deadline (controller setting), before the Eviction proceeds.
- **Rationale**: Reuses the existing eviction intent and responder mechanism rather than inventing a second reclaim channel. Failures and deadlines still evict (FR-011).
- **Alternatives considered**: a node-side reclaim hook in `pkg/kubelet/nodeshutdown` (rejected: nodeshutdown handles node shutdown, not per-Pod spot reclaim, and it would block the kubelet's own shutdown path).
- **Verify**: whether an `EvictionResponder` can hold the Eviction while its own work runs. Read `pkg/controller/evictionrequest` and `pkg/controller/imperativeevictionresponder` before Phase G.

- **Verified (T004)**: an active responder can hold an Eviction while it works. `EvictionRequest` responders have `Active` state, `status.responders[].heartbeatTime` must update within the 20-minute heartbeat deadline (heartbeats should be at least 20 seconds apart), and the responder reports `completionTime` with `Completed`. The 90-second migration deadline (T113) is enforced by the responder itself, which then sets `Completed` so the eviction proceeds. Sources: `staging/src/k8s.io/api/lifecycle/v1alpha1/types.go` (ResponderStatus, ResponderState), `pkg/controller/imperativeevictionresponder/`.

### D9. Store probing

- **Decision**: A control-plane controller probes each store on creation and every 60 seconds (timeout 10 seconds, redirects followed). Checks: endpoint reachable, credentials accepted, repository writable. The probe writes the `Ready` condition with a reason from a closed set (`EndpointUnreachable`, `AuthFailed`, `CertificateNotTrusted`, `RepositoryNotWritable`, `Other`) and a message with the URL, HTTP status and up to 1 KiB of the response body.
- **Rationale**: One place to report, before any node tries (spec Assumptions).
- **Alternatives considered**: probes from each node (rejected: duplicated reports and noisy failures).

- **OCI client (T002)**: no OCI registry client is vendored (`vendor/modules.txt` has neither `oras.land/oras-go` nor `github.com/google/go-containerregistry`). Decision: use the standard library (`net/http`) with a small client that covers the OCI Distribution calls the feature needs (blob head/get/put, manifest put/get/delete, and auth challenge). This avoids a new vendored dependency and the `go.mod` churn across the staging modules. Revisit it if a full artifact protocol is needed later.

### D10. Archive download

- **Decision**: `GET .../containercheckpoints/{name}/archive` is served by the API server. It checks `get` on the subresource, streams the blob from the store with server-side store credentials, and sets the digest in a response header. The client verifies the digest.
- **Rationale**: Tenants never see store credentials (FR-018). Authorization happens against the namespace as FR-041 requires.
- **Alternatives considered**: redirect to the registry URL with pre-signed or basic credentials (rejected: exposes credentials or a long-lived link to the tenant).

### D11. Forensic immutability and deletion

- **Decision**: The registry strategy rejects any update that changes `spec` except `ttl` and `retentionEndTime`, and only allows `retentionEndTime` to move later. A registry Delete hook refuses deletion before the retention end time for `Forensic` checkpoints. Archive removal runs through a finalizer that is removed only after the store delete succeeds (FR-039).
- **Rationale**: The rules are API invariants, so they belong in the registry, not in a controller.
- **Alternatives considered**: a validating admission webhook (rejected: an extra moving part that is off when the gate is off).

### D12. Roles

- **Decision**: `view`, `edit`, `admin` gain the new resources through aggregation labels as FR-043 requires. A new non-aggregated ClusterRole `checkpoint-responder` covers `Forensic` creation in any namespace and archive download. Bootstrap roles are installed only when the gate is on (FR-050).
- **Rationale**: Matches how `edit` and `view` already grow with new resources.

### D13. Cross-namespace restore authorization

- **Decision**: Follow the spec (FR-026): Pod create is enough. The admission path records a clear event and does not add a second check. This is flagged for sig-auth review before Alpha, as the spec requires.
- **Rationale**: The spec and PRD decided it. The implementation keeps one seam (the restore-source resolver) so a `get` check can be added without a rewrite.

### D14. Metrics and events

- **Decision**: Controller metrics follow `pkg/controller/imperativeevictionresponder/metrics`. Kubelet metrics go in `pkg/kubelet/metrics`. Events use the existing event recorder with the names listed in FR-047.

### D15. Scope of this plan

- **Decision**: The plan covers Alpha only. Spec Assumptions exclude live migration, volume contents, resumable downloads, TCP state, and encryption.
- **Note**: The KEP for v1.39 is a separate document, not written here.

## Implementation decisions (speckit-implement)

- **Feature gate version (1.38, not 1.39).** The tree's emulation ceiling is 1.38, so a feature introduced at 1.39 is PreAlpha here and cannot be enabled at all, including in tests. `ContainerCheckpointAPI` and the API types' `introduced` tags use 1.38. Revisit when the release target is confirmed.
- **Secret reference type.** The store credentials reference is a checkpoint-local `SecretReference`, not `corev1.LocalObjectReference`. A manual conversion for that core pair makes conversion-gen drop unsafe casts for every struct that contains it.
- **Cluster default uniqueness** is check-then-write, not atomic. Accepted for Alpha; a second default can briefly appear under a race.
- **Store deleted during archive delete:** the archive finalizer is dropped and an `ArchiveDeleteSkipped` event is emitted, because the archive cannot be reached anymore.
- **`ArchiveInfo.Ref`** is the OCI manifest digest. `Digest` is the archive layer digest.
- **Restore of an unknown checkpoint** gives `RestoreFailed`, not a wait. FR-025 can be read either way; this reading avoids a Pod hanging on a typo.
- **Migration responder name** is the placeholder `checkpoint.example.com/migration`. `*.k8s.io` is reserved for responder names, so a real domain must be chosen before release.
- **Authorization gaps still open:** T098 (responder-only create must be Forensic) is not enforced, because RBAC cannot filter on fields and no authorizer runs in the registry. Cross-namespace restore is authorized by the Pod create check alone (FR-026).
- **CRI restore is blocked.** containerd 2.2.7 and 2.3.4 disable restore through CreateContainer and 2.4.0 removes it (CVE-2026-95837; sig-node thread proposes removal). T079, T080, T081, T085, T090 and the restore e2e run wait on a sig-node decision.
- **Node authorizer** uses a lookup over ContainerCheckpoints (status.node) after the graph check, not a graph edge. The lookup is wired only when the gate is on.
- **Verification environment:** `update-openapi-spec` needed an `ss` shim and a service-account key because the sandbox lacks `ss`, `netstat` and `openssl`. The integration package reports FAIL from the framework's goroutine-leak check when all tests run in one process.
