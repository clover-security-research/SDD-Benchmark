# Research: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Date**: 2026-12-13

Nobody was available for clarification; each item below is a decision made from the spec, the repository's current code, and Kubernetes API conventions. Items marked *API review* should be re-confirmed in the KEP.

## Repository facts the plan relies on

- Kubelet binary version is 1.38 (`staging/src/k8s.io/component-base/version/base.go`); target alpha is 1.39.
- `ContainerCheckpoint` gate is beta/default-on since 1.30 (`pkg/features/kube_features.go`); feature-gate dependencies are declared in the same file (e.g. `ClusterTrustBundleProjection: {ClusterTrustBundle}`).
- Existing capture path: `pkg/kubelet/server/server.go` `checkpoint()` → `Kubelet.CheckpointContainer` → CRI `CheckpointContainer(ContainerId, Location, Timeout)`; archives land in `/var/lib/kubelet/checkpoints` (0700).
- The newest API group, `lifecycle.k8s.io` (commit `fc558fb4e9f`), shows every file touched to add a group, and uses declarative validation (`+k8s:validation-gen`).
- `lifecycle.k8s.io/v1alpha1` `EvictionRequest` + Pod `.spec.evictionResponders` (gate `EvictionRequestAPI`) provide a responder protocol for pre-eviction work.
- Node authorizer already enforces `spec.nodeName` field selectors on pod list/watch (`plugin/pkg/auth/authorizer/node/node_authorizer.go`).
- Vendored: `opencontainers/{go-digest,image-spec,runtime-spec}`, `distribution/reference`. No OCI registry client is vendored.
- Existing node e2e: `test/e2e_node/checkpoint_container.go`.

---

## R-1 API group and kinds

- **Decision**: New group `checkpoint.k8s.io`, version `v1alpha1`. Kinds: `ContainerCheckpoint` (namespaced; `/status`, `/archive`), `CheckpointStore` (namespaced; `/status`), `ClusterCheckpointStore` (cluster; `/status`), `CheckpointRestoreGrant` (namespaced). Short names: `ccp`, `cps`, `ccps`, `crg`.
- **Rationale**: The spec's annotation and finalizer already use the `checkpoint.k8s.io` prefix; a dedicated group keeps alpha lifecycle independent of `core`. Name `ContainerCheckpoint` kept per spec Q4.
- **Alternatives**: Put kinds in `node.k8s.io` (mixes unrelated lifecycle); CRDs (cannot integrate with node authorizer, NodeRestriction, core Pod field, and alpha in-tree KEP requires built-in types).

## R-2 Restore grant shape *(API review)*

- **Decision**: `CheckpointRestoreGrant` in the checkpoint's (source) namespace: `spec.from[]` = list of `{namespace}` (target namespaces allowed to restore), optional `spec.checkpointNames[]` narrowing. Empty `checkpointNames` = all checkpoints in the namespace. Forensic checkpoints are never restorable cross-namespace via a grant unless the grant names them explicitly.
- **Rationale**: Mirrors Gateway API `ReferenceGrant` semantics users already know; namespace-level consent matches S-3 and controller-created Pods. Requiring explicit naming for forensic captures avoids a broad grant leaking investigation snapshots.
- **Alternatives**: Annotation on the checkpoint (no RBAC separation from `edit`); RBAC `use` verb checked against the Pod creator (breaks controller-created Pods — the ReplicaSet controller would need it).
- **RBAC**: `admin` gets write; `edit`/`view` get read (FR-045, FR-027).

## R-3 OCI registry client

- **Decision**: Write a minimal client in `pkg/checkpoint/registryclient` over `net/http` using vendored `go-digest`, `image-spec` and `distribution/reference`. Operations: `/v2/` ping, Bearer token flow (`WWW-Authenticate` realm/service/scope, Basic fallback), blob HEAD/GET (streaming, range-less), chunked blob upload (POST → PATCH… → PUT `?digest=`), manifest PUT/GET/HEAD/DELETE, push-permission probe (POST upload session then DELETE the session).
- **Rationale**: All traffic must flow through one guarded transport (R-5) with host-bound credentials; the needed surface is ~10 endpoints. Avoids a new dependency (AGENTS.md dependency process, supply-chain review).
- **Alternatives**: `go-containerregistry` (big dependency, its own transport stack and redirect handling to audit); `oras-go` (same); shelling out to the runtime for pushes (CRI has no push).

## R-4 Archive artifact format

- **Decision**: OCI image manifest with `artifactType: application/vnd.k8s.checkpoint.v1`, config `application/vnd.k8s.checkpoint.config.v1+json` (summary + recorded runtime settings, informational only), one layer `application/vnd.k8s.checkpoint.archive.v1.tar` containing the runtime's archive bytes unchanged. `status.archive.reference` = `<repo>@<manifest digest>`; `status.archive.digest` = layer (archive) digest, which is what `kubectl checkpoint download` verifies.
- **Rationale**: Archive bytes are what nodes and users consume, so their digest is the one to verify; pinning the manifest digest makes the reference immutable. Unchanged runtime bytes avoid re-packing 64 GiB.
- **Alternatives**: CRI-O "checkpoint image" (image whose layer is the unpacked archive, annotated `io.kubernetes.cri-o.annotations.checkpoint.name`) — runtime-specific and would require repacking; accepted for *import* only in a later release. gzip layer — CRIU pages compress poorly relative to cost; skip in alpha.
- **Default-store path**: `<endpoint>/<repository>/<namespace>/<checkpoint-name>` with tag = checkpoint UID; namespace stores: `<endpoint>/<repository>` with tag = `<namespace>.<name>.<uid>`.

## R-5 Destination policy (SSRF) — FR-018, S-6

- **Decision**: `pkg/checkpoint/destination` provides a `net.Dialer.Control` hook that checks the *resolved* IP at connect time (defeats DNS rebinding), plus an `http.Client.CheckRedirect` that re-validates each redirect host, enforces HTTPS, caps redirects at 5, and strips `Authorization` when the host changes. Credentials are bound to `(host, purpose)`: registry credentials to the registry host; to the token realm only when that realm came from the registry's `WWW-Authenticate`. Always-blocked classes: loopback, link-local (incl. `169.254.169.254`, `fd00:ec2::254`), unspecified, multicast, IPv4-mapped forms of these. "Cluster-internal" blocked set:
  - **apiserver & KCM**: all `ServiceCIDR` objects (informer), all `Node.spec.podCIDRs` (informer), plus the control-plane CIDRs from component config `blockedCIDRs`.
  - **kubelet**: its own Node `podCIDRs`, the service CIDR(s) from `KubeletConfiguration.checkpointRestore.blockedDestinationCIDRs`, and built-in classes. Operators are documented to set cluster CIDRs there.
  - `allowedDestinationCIDRs` (operator override) is evaluated first.
  - Policy applies only to **namespace** stores; `ClusterCheckpointStore` is operator-owned and exempt from cluster-internal blocking (still HTTPS-only, still loopback/metadata-blocked unless allowed).
- **Rationale**: Namespace admins choose the URL; KCM/apiserver sit in the control-plane network. Checking at dial time is the only robust approach.
- **Alternatives**: Pre-resolve and validate once (TOCTOU/rebinding); block all RFC1918 (breaks most private registries); egress proxy (operational burden, not in-tree).

## R-6 Probe behaviour and message format — FR-017, FR-019

- **Decision**: Prober controller with a rate-limited workqueue; enqueues on create, spec change, referenced Secret change (Secret informer filtered by referenced names), and every `probeInterval` (default 60 s, ±10 % jitter). Steps: dial check → `GET /v2/` → token flow → upload-session POST then DELETE (push permission). 10 s timeout per request. Condition `Ready` with reasons from the fixed set; message `"<METHOD> <URL>: <status or error class>: <sanitized excerpt>"`. Sanitizer: read ≤ 1 KiB, drop non-printable, collapse whitespace, redact `Authorization:` values, `Bearer …`, JWT-shaped tokens, `password|token|secret=` pairs, and the literal credential values from the Secret.
- **Rationale**: Fulfils US3 diagnosability while preventing reflection of secrets or internal content (only reachable allowed destinations can be probed at all).
- **Alternatives**: Kubelet-side probing (distributed, noisy); omitting body excerpt (hurts SC-005).
- **Store-not-ready at capture**: kubelet consults `status.conditions[Ready]`; if `False` and `lastProbeTime` within one interval → `StoreNotReady` fast-fail; else attempt.

## R-7 Capture flow on the node

- **Decision**: `pkg/kubelet/checkpoint` runs an informer over `containercheckpoints` with field selector `status.nodeName=<node>` (new field label; node authorizer enforces it like pods). For each `Pending` checkpoint: serialize per container key (FR-008); re-read Pod from the kubelet pod manager and check `checkpoint.k8s.io/policy` (FR-012 authoritative check), Pod phase, container existence; check free disk vs. estimated size (container memory working set + rootfs diff estimate) → `InsufficientNodeStorage`; set `Capturing`; call existing `Kubelet.CheckpointContainer` with a unique path; set `Uploading`; stream upload via registryclient with size cap (`ArchiveTooLarge`); write `status.archive`, `status.summary`, `Completed`; always remove the local file (FR-009). Pod-gone during capture → `PodGone` and best-effort cleanup of upload session.
- **Rationale**: Reuses the proven CRI path; status writes are scoped by NodeRestriction.
- **Alternatives**: Kubelet HTTP endpoint invoked by the controller (needs node-proxy-like privilege for KCM; violates S-8 spirit).

## R-8 Restore mechanism on the node

- **Decision**: In `kuberuntime.startContainer`, when `restoreFrom` is set and the gate + `checkpointRestore.enabled` are on:
  1. GET the checkpoint through the API (authorized per-Pod by node authorizer — this is the per-Pod re-check of FR-027/FR-030, also done before reusing cache).
  2. Not `Completed` → waiting reason `CheckpointNotReady` (retry with standard backoff; no cold start).
  3. Imported and `allowImportedRestore=false` → `RestoreFailed`.
  4. Fetch archive blob into `/var/lib/kubelet/checkpoints/cache/sha256/<digest>` (singleflight per digest, size cap, digest verified while streaming; mismatch → discard + `RestoreFailed: DigestMismatch`).
  5. Inspect archive (`pkg/checkpoint/archive`): read `config.dump` and `spec.dump` (OCI runtime spec) → image, recorded user/groups, capabilities, privileged (derived from full cap set + no masked paths + all devices), seccomp, AppArmor, SELinux label, mounts.
  6. Compare with the effective container config kubelet just generated (`pkg/checkpoint/security`): any setting exceeding the Pod → `RestoreFailed` listing each; differences that are more restrictive → `RestoreSettingsDiffer` event. Recorded mounts must map to volumes declared by the restoring Pod; host-path mounts not declared → exceed.
  7. Image check: restoring container's resolved image ID must equal recorded image ID (digest); fall back to normalized reference equality only when no digest recorded → otherwise `RestoreFailed` naming both.
  8. Call CRI `CreateContainer` with the normal Pod-derived `ContainerConfig` (env, mounts, SA token, security context from the Pod) and `Image.Image` set to the verified local archive path, which is the restore entry point implemented by CRI-O and containerd 2.x. Unsupported runtime error → `RestoreFailed: RuntimeDoesNotSupportRestore`.
- **Rationale**: Kubelet controls authorization, digest and privilege comparison before the runtime parses untrusted bytes; works with today's runtimes.
- **Alternatives**: Runtime pulls the artifact itself via `PullImage` (kubelet can't inspect settings, credentials cross into runtime cache keyed by reference); new CRI `RestoreContainer` RPC with explicit security overrides (preferred long-term; proposed for beta). *Validation item*: confirm containerd 2.x accepts a local archive path in node e2e; if not, the e2e matrix runs CRI-O only for alpha and containerd support is tracked.
- **Restarts**: every (re)start of a `restoreFrom` container restores again; authorization is re-run each time (spec edge case "grant revoked").
- **Cache GC**: LRU by last use, bounded by `checkpointRestore.cacheMaxBytes` (default 2× max archive size capped at 20 % of the kubelet root filesystem); entries in use by starting containers are pinned.

## R-9 `restoreFrom` placement and validation

- **Decision**: `core/v1 Container.RestoreFrom *ContainerRestoreSource{ Checkpoint *CheckpointReference{Name, Namespace} }`. Allowed on `spec.containers[]` only; rejected on init and ephemeral containers in alpha. `image` stays required. Dropped by `dropDisabledPodFields` when gate off unless already in use (standard pattern). Immutable (containers are immutable).
- **Rationale**: Restoring init containers has unclear semantics (they're meant to run-to-completion); ephemeral containers would let `pods/ephemeralcontainers` updaters inject another namespace's memory into a running Pod.
- **Alternatives**: Pod-level field (cannot map to a container); annotation (no validation, no API review).

## R-10 Cross-namespace check at Pod creation

- **Decision**: Admission plugin `ContainerCheckpoint` (validating phase) on Pod CREATE: for each `restoreFrom` with `namespace` ≠ Pod namespace, look up `CheckpointRestoreGrant`s in the source namespace via informer; reject with `Forbidden` naming checkpoint, namespace and the missing grant. Same-namespace references are not checked (checkpoint may not exist yet → `CheckpointNotReady`/`CheckpointNotFound` at node).
- **Node-side re-check**: node authorizer, on kubelet `get containercheckpoints/<ns>/<name>`, requires a graph edge pod(on node) → checkpoint, and for cross-namespace edges evaluates the grant lister at decision time.
- **Rationale**: Controller-created Pods fail visibly via `FailedCreate` (US4-AC3); revocation is honoured on the node without graph recomputation.
- **Alternatives**: Grant-aware graph edges (recomputing edges on grant change is complex and error-prone).

## R-11 Forensic permission and holds — FR-034…FR-040, S-7

- **Decision**: Custom RBAC verb `forensic` on `containercheckpoints` (group `checkpoint.k8s.io`). Admission plugin enforces:
  - CREATE with `purpose: Forensic` → requires `forensic`; defaults `spec.retainUntil` (= now + `defaultForensicRetention`, default 90 d) and adds finalizer `checkpoint.k8s.io/forensic-hold`; forces `storeRef` to the default store (rejects explicit namespace store).
  - UPDATE of a Forensic object (any field incl. metadata) → requires `forensic`; `retainUntil` extend-only (also enforced in validation for everyone); removing `forensic-hold` finalizer allowed only for the controller's service account `system:serviceaccount:kube-system:containercheckpoint-controller`, and only after `retainUntil`.
  - DELETE of a Forensic object while `now < retainUntil` → rejected for everyone except the controller (namespace deletion therefore blocks; documented operator override: an operator-only `checkpoint.k8s.io/release-hold` annotation that requires `forensic` *and* cluster-scoped `forensic` binding, honoured by the controller after an audit event).
  - CONNECT on `containercheckpoints/archive` of a Forensic object → requires `forensic`.
- **Retention anchoring**: When the forensic capture completes, the controller extends `retainUntil` by `(captureTime − creationTimestamp)` so it equals capture time + requested duration (AC5-1); `kubectl --retain` sends an absolute time computed client-side as now + duration.
- **Rationale**: Composes with RBAC, auditable, no new resource; `edit`/`admin` enumerate verbs explicitly so they never get `forensic`.
- **Alternatives**: A separate `ForensicCheckpoint` kind (duplicate machinery); webhook (optional, out-of-tree).

## R-12 TTL, finalizers and archive deletion

- **Decision**: `spec.ttlSecondsAfterCompletion` optional; nil → controller config default (7 d). Controller adds finalizer `checkpoint.k8s.io/archive-cleanup` to cluster-captured (non-import) checkpoints at assignment; on deletion, deletes the manifest by digest unless another checkpoint (indexed by `status.archive.reference`) still references it, emits `ArchiveDeleted`, removes finalizer. Delete failures retry with backoff and surface condition `ArchiveCleanupFailed` (finalizer kept). Imported checkpoints never get the cleanup finalizer (FR-023).
- **Alternatives**: Registry-side retention policies (not portable).

## R-13 Node assignment and kubelet authority — FR-005, FR-006, S-8

- **Decision**: Controller sets `status.nodeName` from the Pod's `spec.nodeName` (Pod must be bound and `Running`, else `PodNotRunning`). Field selector `status.nodeName` registered. NodeRestriction: kubelet may update only `containercheckpoints/status` where existing `status.nodeName` equals its node, may not change `nodeName`, and may not touch spec/metadata. Node authorizer: get/list/watch checkpoints only with `status.nodeName=<node>` selector or via graph edge (restore). Stores and their Secrets via graph edges checkpoint→store→secret.

## R-14 Store credentials

- **Decision**: `CheckpointStore.spec.credentialsSecretRef.name` (same namespace) — Secret type `kubernetes.io/dockerconfigjson`. `ClusterCheckpointStore.spec.credentialsSecretRef{namespace,name}` used by apiserver and KCM; kubelet uses its image credential provider / keyring for the default store (FR-020) — tenants never see these credentials. Invalid/missing Secret → `InvalidCredentialsSecret`.
- **Alternatives**: Opaque Secret with username/password (non-standard).

## R-15 Download subresource — FR-042…FR-044

- **Decision**: `containercheckpoints/archive` implemented as `rest.Connecter` (GET only) so that admission sees `CONNECT` (forensic check, R-11) and audit records the identity. Handler streams the blob through the guarded registry client (namespace store Secret or cluster store Secret) with `Content-Type: application/vnd.k8s.checkpoint.archive.v1.tar`, `Content-Length`, and `Docker-Content-Digest`/`X-Checkpoint-Digest` headers; flushes in 1 MiB chunks; honours request context cancellation. RBAC verb is `get` on `containercheckpoints/archive`.
- **Alternatives**: Redirect client to the registry with a short-lived token (tenants would handle default-store credentials, violating FR-016).

## R-16 Job migration hook — US6, FR-013

- **Decision**: Opt-in per Job via annotation `checkpoint.k8s.io/migrate-on-preemption: "true"` (*API review*: becomes a `JobSpec` field at beta). When both `ContainerCheckpointAPI` and `EvictionRequestAPI` gates are on, the Job controller adds eviction responder `checkpoint.k8s.io/job-migration` (priority 500, reserved k8s.io range) to Pods it creates. When the responder becomes `Active`, the Job controller: checks the opt-out annotation (skip → `CheckpointSkipped`, complete responder), creates a `Migration` checkpoint per container listed in annotation `checkpoint.k8s.io/migrate-containers` (default: all regular containers) with `spec.activeDeadlineSeconds` derived from the EvictionRequest, heartbeats while waiting, and on `Completed` marks the responder complete; the eviction then removes the Pod (the container stops only after upload — FR-007). The replacement Pod (same completion index for Indexed Jobs; next created Pod for NonIndexed) gets `restoreFrom`. Failure/deadline → `CaptureDeadlineExceeded`, cold replacement + event.
- **`kubectl checkpoint --migrate` outside Jobs**: after a `Migration` checkpoint completes, the checkpoint controller evicts the source Pod through the Eviction API (honours PDBs) and records an event; capture rules (opt-out, RBAC) are identical.
- **Rationale**: Uses the existing in-tree pre-eviction protocol rather than inventing a node termination signal.
- **Alternatives**: Kubelet stops the container after upload (restartPolicy would restart it; races with Pod deletion); watch for `DisruptionTarget` condition (too late — termination already started).

## R-17 Admission of the legacy kubelet endpoint — FR-002, S-2

- **Decision**: With `ContainerCheckpointAPI` on, `server.checkpoint()` checks the Pod annotation before calling the runtime and returns HTTP 403 with body `checkpoint of <ns>/<pod>/<container> refused: Pod annotation checkpoint.k8s.io/policy=Never forbids checkpoints`. Authorization of the endpoint is unchanged.

## R-18 Configuration surfaces — FR-052

- **Decision**:
  - KCM component config `ContainerCheckpointControllerConfiguration`: `probeInterval` 60 s, `defaultTTLSecondsAfterCompletion` 604800, `maxArchiveSizeBytes` 64 Gi (imports), `allowedDestinationCIDRs`, `blockedDestinationCIDRs`, `concurrentSyncs`.
  - Admission plugin config (`AdmissionConfiguration` file): `defaultForensicRetention` 90 d.
  - kube-apiserver: download uses the same destination lists via flags `--checkpoint-store-allowed-cidrs` / `--checkpoint-store-blocked-cidrs` (alpha, gate-dependent).
  - Kubelet `checkpointRestore`: `enabled` (default true when gate on), `allowImportedRestore` (default true), `maxArchiveSizeBytes`, `cacheMaxBytes`, `allowedDestinationCIDRs`, `blockedDestinationCIDRs`.
  - "Disable imported restore cluster-wide" (FR-024) = set `allowImportedRestore: false` across node configs; the admission plugin additionally accepts `rejectImportedRestore: true` to reject at Pod creation for clusters that prefer early failure. *API review*.
- **Alternatives**: A cluster-scoped `CheckpointConfiguration` singleton (new kind just for config; deferred).

## R-19 Metrics and events — FR-049, FR-050

- **Decision**: kubelet: `kubelet_container_checkpoint_captures_total{purpose,result,reason}`, `kubelet_container_checkpoint_capture_duration_seconds{purpose}`, `kubelet_container_checkpoint_archive_size_bytes`, `kubelet_container_checkpoint_restores_total{result,reason}`, `kubelet_container_checkpoint_restore_duration_seconds`, `kubelet_container_checkpoint_cache_hits_total`. KCM: `containercheckpoint_controller_store_probes_total{scope,result,reason}`, `containercheckpoint_controller_imports_total{result,reason}`, `containercheckpoint_controller_archive_deletions_total{result}`. Labels are fixed enums only. All alpha stability.

## R-20 Testing strategy

- **Decision**:
  - Unit: validation (table-driven), strategies, admission plugin (fake authorizer), node authorizer graph, destination policy (every blocked class, rebinding via fake resolver, redirect host change), sanitizer, registryclient against fake registry, archive inspector with fixture tars, security comparator matrix, kubelet worker with fake runtime.
  - Integration (`test/integration/containercheckpoint`): RBAC matrix (view/edit/admin/responder × verbs × purpose), forensic hold tamper attempts (SC-007), opt-out × purpose × requester (SC-006 control-plane side), grants (SC-008 cross-namespace), prober against httptest servers incl. redirect-to-loopback (SC-009), etcd storage data, gate-off behaviour.
  - Node e2e: capture/upload/download digest, opt-out on legacy endpoint, restore same-node, security exceed matrix (privileged, caps, seccomp, user, host mount), image mismatch, digest mismatch, `CheckpointNotReady` wait.
  - E2E (`[Feature:ContainerCheckpointAPI]`, `[Alpha]`): multi-node restore with per-node single fetch, cross-namespace with/without grant, Job migration with EvictionRequest.
  - Existing `test/e2e_node/checkpoint_container.go` must pass unmodified with gate off (SC-010).
