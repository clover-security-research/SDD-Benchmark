# Research: Container Checkpoint & Restore API

All items below resolve planning decisions; none remain open. Repo facts were checked against the current tree (`pkg/features`, `pkg/kubelet`, CRI proto, `pkg/apis/lifecycle`, node authorizer, bootstrap RBAC).

## R1. Feature gate

- **Decision**: Add `ContainerCheckpointRestore` (Alpha 1.39, default false) in `pkg/features/kube_features.go` plus versioned-feature-list update. At startup, components fail validation if it is on while `ContainerCheckpoint` is off (use `featuregate` dependency declaration in `pkg/features/kube_features.go` dependency map).
- **Rationale**: `ContainerCheckpoint` already exists and is Beta/default-on (since 1.30) for the node endpoint; reusing it would make the new API default-on. FR-033 requires a separate alpha gate that depends on it.
- **Alternatives**: one gate per component (rejected: spec requires one); reuse `ContainerCheckpoint` (rejected: default-on).

## R2. API group and kinds

- **Decision**: New group `checkpoint.k8s.io`, version `v1alpha1`, kinds `ContainerCheckpoint` (namespaced), `CheckpointStore` (namespaced), `ClusterCheckpointStore` (cluster-scoped). Mirrors `pkg/apis/lifecycle` + `staging/src/k8s.io/api/lifecycle/v1alpha1`. Annotation `checkpoint.k8s.io/policy` already uses this domain.
- **Rationale**: Dedicated RBAC/discovery surface; `lifecycle.k8s.io` is owned by eviction work. Spec fixes the kind name `ContainerCheckpoint`.
- **Alternatives**: `core/v1` (rejected: core is frozen for new kinds); CRDs (rejected: need Pod-field integration, node authorizer edges, admission, built-in roles).

## R3. Node assignment and kubelet watch

- **Decision**: The checkpoint controller (KCM) resolves the Pod and sets `status.nodeName` and initial phase. Kubelets run a field-selected informer on `status.nodeName=<self>`; the field selector is registered in the strategy's `GetAttrs`. Update access is limited by extending the node authorizer graph (checkpoint→node edge, pod→checkpoint edge for restore references, checkpoint→store→secret edge) and a NodeRestriction rule limiting status updates to own-node checkpoints.
- **Rationale**: Reuses the established pattern (e.g. other node-scoped resources) and satisfies FR-023 without a bespoke mechanism. Capture-time Pod re-read for `PolicyNever` (FR-004) is done by the kubelet from its Pod manager (live Pod) and, redundantly, by the controller before assignment.
- **Alternatives**: kubelet lists all checkpoints (rejected: leaks, violates FR-023); direct apiserver→kubelet call from a REST handler (rejected: not asynchronous, no retries/Pending queue).

## R4. Restore mechanism in the runtime

- **Decision**: No new CRI RPC. The kubelet pulls the archive to the node cache (digest-addressed file), then calls `CreateContainer` with the container config's image set to the local archive path, which is how CRI-O (≥1.25) and containerd (≥2.0) restore from checkpoint archives. The kubelet builds the `ContainerConfig` from the admitted Pod spec only (env, mounts, token volume, security context), then **compares** archive-recorded settings (read from the archive's `config.dump`/`spec.dump` metadata) with that config before calling the runtime (FR-017, FR-018).
- **Rationale**: Existing CRI has `CheckpointContainer`, `CheckpointPod`/`RestorePod` (pod-level, different feature) but no container restore RPC; adding one is out of scope for an alpha tied to current runtimes. Pre-flight comparison in the kubelet is the only place that sees both sides.
- **Alternatives**: new CRI `RestoreContainer` RPC (deferred; requires runtime changes); use `RestorePod` (rejected: pod-level, replaces sandbox lifecycle).
- **Risk**: archive-metadata layout is runtime-specific; the comparison code isolates parsing behind a small `ArchiveSettings` reader per runtime and fails closed (`RestoreFailed`) on unreadable metadata.

## R5. Registry client and artifact format

- **Decision**: A small `pkg/util/registryclient` implementing OCI distribution: `/v2/` ping, Bearer token flow (realm/service/scope), blob upload (monolithic/chunked, streamed), manifest PUT/GET/HEAD, blob GET, manifest/blob DELETE. Archive = one layer blob in an OCI artifact manifest with media type `application/vnd.kubernetes.checkpoint.archive.v1.tar` and `artifactType` for checkpoint identification (import rejects others, FR-009). Digest is sha256 of the blob. Capture tags use `ckpt-<namespace>-<name>-<uid8>`; default-store area is `<repository>/<namespace>/` (FR-011).
- **Rationale**: Needed operations are few; hand-rolled client over `net/http` avoids a new vendored dependency (AGENTS.md go.mod rules) and lets us control dialing for FR-012. Runtime-produced checkpoint OCI images (CRI-O/containerd) are accepted on import by recognizing their checkpoint annotation in the manifest (`org.criu.checkpoint.*`).
- **Alternatives**: `oras-go`/`go-containerregistry` (rejected for alpha: new vendor surface, harder to enforce dialer rules); non-registry stores (out of scope).

## R6. SSRF protection (FR-012)

- **Decision**: All store HTTP traffic uses one `http.Client` whose `net.Dialer.Control` rejects loopback, link-local (incl. 169.254.169.254, fd00:ec2::254), unspecified, multicast, and any CIDR in a new operator deny list; checks run on the resolved IP at connect time (defeats DNS rebinding), and a `CheckRedirect` + token-realm validator re-applies the same rules. Operator allow-list configured via KCM/apiserver/kubelet flag `--checkpoint-store-allowed-cidrs` (needed for in-cluster registries on cluster IPs, which are not blocked by default but are blocked if they match control-plane-internal ranges the operator lists). Refusal messages contain only "address X is not permitted"; response bodies from refused addresses are never read.
- **Rationale**: Dial-time enforcement is the only robust check. Redaction (tokens, `Authorization`, passwords, `Set-Cookie`) applies to every excerpt (FR-014), truncated to 1 KiB after redaction.
- **Alternatives**: validate only hostnames at admission (rejected: rebinding, redirects).

## R7. Cross-namespace restore authorization (FR-015)

- **Decision**: Validating admission plugin `CheckpointRestore` runs a `SubjectAccessReview` for the **request user** (verb `restore`, resource `containercheckpoints.checkpoint.k8s.io`, namespace and name of the referenced checkpoint) whenever a container's `restoreFrom.namespace` differs from the object's namespace. It applies to Pods and to every workload that embeds a Pod template (Deployment, StatefulSet, DaemonSet, ReplicaSet, Job, CronJob), on create and on update when `restoreFrom` is added or changed. `restore` is in no default role, so the default is deny; the source namespace's admin grants it explicitly (RoleBinding in the checkpoint's namespace).
- **Controller-created Pods**: the workload write was already authorized against the human user. The Pod create comes from a controller service account, so the plugin performs the same check for that identity too; operators who want cross-namespace restore through Deployments grant `restore` on the specific checkpoints to the controller identity as well as to the user. Both checks must pass, so neither Pod-create rights nor controller rights alone are sufficient. This is a documented alpha limitation; a `ReferenceGrant`-style object in the source namespace is the beta follow-up.
- **Rationale**: Meets "evaluated against the identity creating or updating the workload/Pod, not satisfied merely by Pod-creation rights" with standard authorization primitives and no new objects or forgeable annotations.
- **Alternatives**: annotation stamped at workload admission (rejected: forgeable); grant object in source namespace (deferred to beta).

## R8. Forensic hold, retention and immutability (FR-026, FR-028)

- **Decision**: Enforced in the REST strategy and storage layer, not by a user-visible finalizer alone: (a) validation on update rejects any change to `spec` except `ttlSecondsAfterCompleted` and extension of `retainUntil`; (b) a `Hold` finalizer `checkpoint.k8s.io/forensic-hold` is added at creation for Forensic purpose; updates that remove it are rejected unless the request user is the checkpoint controller's identity (`system:controller:checkpoint-controller`), compared in the strategy via request user info (admission plugin `CheckpointHold`, validating); (c) `BeforeDelete` in the storage rejects deletes while `now < retainUntil` (checked against server time, including namespace-controller deletes); (d) namespace deletion then stalls on the object with a condition `ForensicHoldActive`, and the namespace controller's existing content-deletion reporting surfaces it.
- **Rationale**: Finalizer-only protection is bypassable by anyone with `update` (the PRD flaw). Server-side checks with controller-only removal close it.
- **Alternatives**: ValidatingAdmissionPolicy shipped as default (rejected: operators can disable/modify).

## R9. Store probing in the controller

- **Decision**: `checkpoint-store-controller` in KCM probes each store at creation and every `--checkpoint-store-probe-interval` (default 60s), 10 s timeout, via R5/R6 client; push check = start and cancel a blob upload session in the repository. Credentials from Secret (type `kubernetes.io/dockerconfigjson` or `basic-auth`) in the store's namespace (cluster store: Secret reference includes namespace, restricted to operator-owned namespaces by RBAC on the KCM role). Status: `Ready` condition, `lastProbeTime`.
- **Rationale**: Matches spec; KCM already hosts reconcilers with informers on Secrets.
- **Alternatives**: kubelet-side probe (rejected: results vary by node, spec says control plane).

## R10. Download (FR-029, FR-030)

- **Decision**: `containercheckpoints/archive` subresource (GET, streaming, `Content-Type: application/x-tar`, `Docker-Content-Digest` header) implemented in `pkg/registry/checkpoint/containercheckpoint/storage`. Authorization is a separate RBAC resource so `view` does not get it. Credentials: operator pull credential for the default store (apiserver flag referencing a file), store Secret via a restricted apiserver reader for namespaced stores. kubectl verifies sha256 while streaming to a temp file and renames on success.
- **Rationale**: Subresource gives free audit (FR-035), RBAC, and reuse of the apiserver's authz chain. Streaming through apiserver is acceptable for alpha; no resume (spec assumption).
- **Alternatives**: node-served download (rejected: needs node access path); pre-signed registry URLs (rejected: exposes credentials/registry to clients).

## R11. Kubelet capture manager

- **Decision**: `pkg/kubelet/checkpoint` manager per node: one worker per container key (FR-006), calls the existing `Kubelet.CheckpointContainer` path (reuses `getCheckpointsDir`), streams the tar to the registry with a size cap (aborts at max size, deletes partial upload), removes the local file in `defer`, writes status phases Capturing→Uploading→Completed. Migration purpose stops the container via the existing kill path only after upload success. On kubelet restart, in-flight checkpoints are marked Failed (`KubeletRestarted`) and local scratch directory is purged at startup; the controller may retry from Pending when `spec.retryOnNodeLoss` is unset (alpha: no automatic retry, documented).
- **Rationale**: Reuses the tested node endpoint internals; the new manager only orchestrates.

## R12. Job preemption hook (FR-032)

- **Decision**: Opt-in annotation on the Job template `checkpoint.k8s.io/on-preemption: Migrate` and container name `checkpoint.k8s.io/preemption-container`. Job controller reacts to the node termination signal already modeled in the repo (Pod `DisruptionTarget` condition with reason `TerminationByKubelet`/node shutdown) by creating a Migration `ContainerCheckpoint` owned by the Pod's Job. Opt-out annotation checked first.
- **Alternatives**: separate controller (rejected: needs Job knowledge already in the Job controller).

## R13. Config surface (FR-034)

- **Decision**: KCM: `--checkpoint-store-probe-interval`, `--checkpoint-default-ttl`, `--checkpoint-default-forensic-retention`; shared `--checkpoint-max-archive-size` (KCM, apiserver import path, kubelet config `maxCheckpointArchiveSize`); kubelet config `disableContainerRestore` (bool) and `checkpointCacheSizeBytes`. KubeletConfiguration changes require `make update` for conversions/openapi.

## R14. Observability (FR-035)

- **Decision**: Metrics registered via `k8s.io/component-base/metrics` (`checkpoint_captures_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_size_bytes`, `checkpoint_restores_total{result}`, `checkpoint_restore_duration_seconds`, `checkpoint_store_probes_total{result}`) with alpha stability. Events via standard recorders. Audit: add resources to the example audit policy docs; the `archive` subresource is audited at RequestResponse-less Metadata level by default.

## R15. Testing approach

- **Decision**: Unit tests for validation, strategy, controller sync functions, admission, authorizer graph, registry client (against `httptest` servers including redirect/rebinding/realm cases), archive settings comparison with crafted archives (SC-007). Integration tests run the apiserver + controller with an in-process OCI registry fake. `test/e2e_node` covers real capture/restore, tagged `[Feature:ContainerCheckpointRestore]` `[NodeAlphaFeature]`. No trivial coverage tests.

## Implementation decisions

- **Gate version**: the tree's `DefaultKubeBinaryVersion` is 1.38, and a gate introduced at 1.39 would be filtered out of the feature gate set. `ContainerCheckpointRestore` is therefore registered as Alpha at 1.38 (and `introduced=1.38` on the API types) instead of the 1.39 written in R1.
