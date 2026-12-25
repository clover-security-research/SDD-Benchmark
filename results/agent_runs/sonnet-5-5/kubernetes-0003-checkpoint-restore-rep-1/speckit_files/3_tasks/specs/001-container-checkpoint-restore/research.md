# Research: Container Checkpoint & Restore API

No NEEDS CLARIFICATION remain. Each entry: Decision / Rationale / Alternatives.

## R1. API group, kinds and versioning
- **Decision**: New group `checkpoint.k8s.io`, version `v1alpha1`. Kinds: `ContainerCheckpoint` (ns), `CheckpointStore` (ns), `ClusterCheckpointStore` (cluster), `CheckpointRestoreGrant` (ns). Subresources: `containercheckpoints/status`, `containercheckpoints/archive`. Group served only when gate on and enabled in `--runtime-config`.
- **Rationale**: Matches the spec/PRD names; the name `ContainerCheckpoint` is kept (spec assumption 4). Separate group avoids touching core.
- **Alternatives**: Put in `node.k8s.io` (rejected: unrelated semantics); CRDs (rejected: needs node authorizer graph, node restriction, streaming subresource and a core Pod field, none available to CRDs).

## R2. Cross-namespace grant shape (spec leaves to planning)
- **Decision**: `CheckpointRestoreGrant` namespaced object in the checkpoint's namespace with `spec.checkpointNames []string` (empty = all checkpoints in namespace is NOT allowed; use explicit `"*"` entry) and `spec.allowedNamespaces []string` (explicit names, no wildcard). Default deny. Checked by the kubelet at restore time by reading the grant from the checkpoint's namespace; writing grants needs `admin` (grants are in the `admin` role, not `edit`).
- **Rationale**: Owned by the source namespace (D2), checked at restore (FR-021) so controller-created Pods are covered, revocation naturally affects new Pods only (US6-3). Separate object keeps `ContainerCheckpoint.spec` immutable (FR-034).
- **Alternatives**: Annotation/field on the checkpoint (rejected: spec immutable, edit role could grant); SubjectAccessReview on the Pod creator (rejected: controller-created Pods have a different identity); `ReferenceGrant`-style in destination namespace (rejected: destination tenants would grant themselves).

## R3. OCI registry client
- **Decision**: Small in-tree client (`pkg/checkpoint/ociclient`): `/v2/` ping, Bearer/Basic challenge handling, blob monolithic/chunked upload, manifest PUT/GET/DELETE, HEAD by digest. Archive is stored as an OCI artifact: one layer blob (the tar), config blob with summary JSON, manifest with `artifactType` `application/vnd.kubernetes.container-checkpoint.v1`. Tag by `<namespace>-<name>-<uid>` to avoid name reuse collisions; fetch always by digest.
- **Rationale**: No `go-containerregistry`/`oras` in `vendor/`; adding one means a go.mod/vendor change that AGENTS.md restricts to pin scripts and a large review. The protocol subset is small and testable with `httptest`.
- **Alternatives**: Vendor `oras-go` (rejected for review size and dependency risk; revisit post-Alpha); shell out to a CLI (rejected: security, node dependency).

## R4. Who does what
- **Decision**: Controller (KCM) owns: store probing, assigning `status.nodeName`/phase transitions for non-node-owned phases, import resolution (metadata read), TTL expiry, hold release after `retainUntil`, archive deletion via finalizer with retry, `Never`/store-readiness pre-checks. Kubelet owns: capture, upload, local cleanup, restore, cache. API server owns: validation, immutability, hold rules, archive proxy.
- **Rationale**: Credentials for the default store stay with the operator side (FR-033): controller and API server read cluster-store secrets from a configured operator namespace; kubelet gets only what node authorizer graph allows.
- **Alternatives**: Scheduler-style binding subresource (rejected: overkill); kubelet does all registry deletes (rejected: node may be gone).

## R5. Node data access (FR-025, FR-033)
- **Decision**: Extend the node authorizer graph (`plugin/pkg/auth/authorizer/node`): edges checkpoint→node (via `status.nodeName`/spec node), pod→checkpoint (via `restoreFrom`), store→checkpoint, secret→store, grant→checkpoint. Node restriction admission: nodes may update only `containercheckpoints/status` of checkpoints assigned to them. Default-store credentials reach the kubelet only through the node-local credential provider mechanism (spec assumption), not via the API.
- **Rationale**: Reuses the proven graph pattern used for secrets, PVs and ResourceClaims.
- **Alternatives**: Broad `system:nodes` RBAC (rejected: violates FR-025).

## R6. Kubelet capture and restore mechanics
- **Decision**: Capture: kubelet agent watches checkpoints with a node field selector (`status.nodeName`), re-checks `Never` annotation on the live Pod at capture start (FR-009), takes a per-container lock (FR-004), calls CRI `CheckpointContainer` into the checkpoints dir, streams to registry with size cap, deletes local file on all exits. Migration stops the container only after the upload returns success. Restore: kuberuntime checks gate and `--` kubelet config switch, verifies grant (R2) and checkpoint `Completed`, pulls by digest via the cache, parses archive's runtime config (`config.dump`/spec) and compares against the admitted container security context (R8) before any CRI restore call, then restores. CRI support: if the vendored `cri-api` lacks a restore RPC, restore is done via the runtime's image-based restore (checkpoint OCI image handed to `CreateContainer` as the image reference, as containerd/CRI-O implement); this is isolated behind a `Restorer` interface so a CRI RPC can replace it without touching callers.
- **Rationale**: Only existing CRI surface is `CheckpointContainer`; runtime restore through checkpoint images is how CRI-O and containerd work today.
- **Alternatives**: Add a new CRI RPC now (rejected: cross-runtime coordination, out of Alpha scope).

## R7. Probe SSRF guard (FR-016, FR-017)
- **Decision**: `ssrf` package provides an `http.Transport` with `DialContext` that resolves the host, rejects loopback, link-local (169.254/16, fe80::/10, metadata), unspecified, and configured control-plane-internal ranges (service CIDR for kubernetes service, apiserver/etcd addresses) after resolution, and dials the vetted IP directly (defeats DNS rebinding). `CheckRedirect` re-validates and refuses redirects to blocked classes; token endpoint goes through the same transport; `Authorization` is stripped on cross-host redirects and never sent to hosts other than the store endpoint and its advertised token realm host. 10 s timeout. Blocked responses never read. Excerpt: first 1 KiB, redacted by regexes (Bearer/Basic tokens, JWT shapes, `password=`, `token":"`, base64 long secrets) and sanitized for control characters. An operator allowlist flag can permit specific ranges.
- **Rationale**: Resolution-time IP checks plus pinned dial are the standard SSRF defence; shared by API server archive proxy and controller.
- **Alternatives**: Hostname deny-list (rejected: bypassable); egress network policy only (rejected: not enforceable by the API).

## R8. Privilege ceiling (FR-020, D1)
- **Decision**: Pure function `restore.CheckCeiling(podContainerSpec, podSecurityContext, archiveSpec) (differences, violations)` in kubelet. Compare: privileged, added capabilities (archive caps ⊆ effective pod caps), seccomp (archive profile must be same or stricter; Unconfined only if pod allows it), AppArmor likewise, runAsUser/groups (archive identity may be used since processes resume in it; allowed only if pod doesn't force `runAsNonRoot` with uid 0 and, when `runAsUser` is set, equality required), and every archive mount: hostPath/bind sources not backed by the Pod's volumes are violations. Any violation → `RestoreFailed` naming the setting, before the CRI call. Equal/stricter differences emit `RestoreSettingsDiffer`. The archive's env/volumes/token are ignored in favour of the Pod's (FR-022).
- **Rationale**: Keeps Pod admission as the sole authority with no new admission step.
- **Alternatives**: New admission plugin inspecting archives (rejected: spec says none; admission cannot read archives).

## R9. Forensic hold (FR-027, FR-028, D5)
- **Decision**: Finalizer `checkpoint.k8s.io/forensic-hold` added by the registry strategy at create for `purpose: Forensic` (same write, no failure window). `retainUntil` defaulted in strategy at create (capture time unknown then, so stored as `retentionPeriod` default and `retainUntil` computed by the controller at completion to capture time + period; until then hold is present with no early-release). Update validation: `retainUntil` may only increase; finalizer removal by anyone but the controller's service account is rejected (checked via request user in a validating step on `Update`); deletion sets `deletionTimestamp` but finalizer persists. The namespace controller shows the blocking finalizer through existing `NamespaceContentRemaining` conditions. Controller releases only when `now > retainUntil`. Store deletion blocked by a store finalizer while any checkpoint (held or not) references it (FR-031, FR-028).
- **Rationale**: Finalizers are the established deletion-defer mechanism; strategy-level defaulting removes the unprotected window.
- **Alternatives**: Validating admission policy (rejected: ships separately, can be disabled); separate Hold object (rejected: more surface).

## R10. Archive download (FR-035, D3)
- **Decision**: `GET .../containercheckpoints/{name}/archive` as a streaming connecter-style subresource. Authorized on resource `containercheckpoints/archive` verb `get`. Handler uses the store's credentials (default store: operator secret; namespace store: its Secret), fetches by recorded digest through the SSRF-guarded transport, streams to the client with `Docker-Content-Digest`-style `X-Checkpoint-Digest` header, and does not buffer. Audited at `RequestResponse`-excluded metadata level (body never logged). Client verifies digest.
- **Rationale**: Separate subresource gives RBAC separation; `view` excludes it.
- **Alternatives**: Return a pre-signed registry URL (rejected: leaks credentials, bypasses audit).

## R11. Feature gate dependency
- **Decision**: `ContainerCheckpointAPI` alpha, off, version 1.39 in `kube_features.go` and the versioned feature list. Dependency on `ContainerCheckpoint` enforced at component startup (API server, controller, kubelet fail validation with an actionable message if the dependency is off). Pod field drop in `pkg/api/pod/util.go` when off and not already in use.
- **Rationale**: Gate dependency pattern exists in startup validation for other features.

## R12. Retention & lifecycle details
- **Decision**: TTL controller deletes non-forensic checkpoints `ttlSecondsAfterCompletion` after completion. `nil` means the configured default (7d); `0` means no expiry (FR-029). This differs from Job, where 0 means immediate; flagged for API review.
- Archive deletion: finalizer `checkpoint.k8s.io/archive` on captured checkpoints only; retry with backoff, `ArchiveDeleted` event, failure reported in condition `ArchiveDeletionFailed`. Imported checkpoints get no archive finalizer (FR-030).
- Node death: controller marks `Failed` when node deleted or `NotReady` beyond grace (reuses node lifecycle signals). Name reuse: tag includes UID.

## R13. Job preemption hook (US8, P3)
- **Decision**: Opt-in annotation on Job template `checkpoint.k8s.io/on-preemption: migrate`; Job controller creates Migration checkpoints for eligible Pods when it observes the node termination signal (existing `DisruptionTarget`/pod condition path). Delivered as the last slice; no scheduler change.
- **Rationale**: Smallest hook with no new controller.

## R14. kubectl
- **Decision**: `kubectl checkpoint POD -c CONTAINER [--forensic] [--retain 400d] [--migrate] [--store NAME] [--wait]` and `kubectl checkpoint download NAME [-o FILE]` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`, using the generated typed client (dynamic client acceptable if clientset codegen lags). Digest verified while streaming; exit non-zero on mismatch and delete the partial file. `--retain` accepts day suffix `d`.

## R15. Observability
- **Decision**: Metrics (stability ALPHA, no namespace/name labels): `checkpoint_capture_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_size_bytes`, `checkpoint_restore_total{result}`, `checkpoint_restore_duration_seconds`, `checkpoint_store_probe_total{result,reason}`. Events per FR-038. Audit: new resources added to default audit policy docs; archive downloads logged at Metadata level with user and object.
