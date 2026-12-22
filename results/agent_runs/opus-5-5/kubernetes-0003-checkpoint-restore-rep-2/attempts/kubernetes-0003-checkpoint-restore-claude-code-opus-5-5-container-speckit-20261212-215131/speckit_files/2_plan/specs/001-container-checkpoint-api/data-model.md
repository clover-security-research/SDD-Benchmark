# Data Model: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Group `checkpoint.k8s.io/v1alpha1` unless noted. Go field names follow `staging/src/k8s.io/api` conventions. The field-level contract (JSON names, markers, protobuf tags) is in [contracts/checkpoint.k8s.io-v1alpha1.md](./contracts/checkpoint.k8s.io-v1alpha1.md). This document covers the entities, their relationships, validation rules and state transitions.

## Entity relationships

```text
                         (same ns)                        (same ns | cluster)
 Pod ◄──source.pod────── ContainerCheckpoint ──storeRef──► CheckpointStore / ClusterCheckpointStore
  ▲                            ▲    │                                  │
  │ restoreFrom                │    └─status.nodeName──► Node           └─credentialsSecretRef / pullSecretRef ──► Secret
  │ (name, namespace?)         │
 Pod (restoring) ──────────────┘ cross-ns only if ◄── CheckpointRestoreGrant (in source ns)
  ▲
  │ replacement pod sets restoreFrom
 Job (nodeTerminationPolicy=CheckpointAndRestore) ──owns──► ContainerCheckpoint (purpose=Migration)
```

## 1. ContainerCheckpoint (namespaced, `containercheckpoints`, short name `ckpt`)

Subresources: `/status`, `/archive` (connect, GET).

### Spec

| Field | Type | Req | Mutable | Notes |
|---|---|---|---|---|
| `source` | union | yes | no | Exactly one of `pod`, `import`. |
| `source.pod.name` | string (DNS subdomain) | yes | no | Pod in the **same namespace**. There is no namespace field (FR-003). |
| `source.pod.container` | string (DNS label) | yes | no | A regular, init or ephemeral container name. |
| `source.import.reference` | string (OCI ref, ≤ 1024) | yes | no | Must lie under the store's endpoint/repository; for a cluster store, under `<repo>/<namespace>/` (FR-016). |
| `storeRef` | `CheckpointStoreReference` | no | no | `{kind: CheckpointStore\|ClusterCheckpointStore, name}`. Empty means the default `ClusterCheckpointStore` (FR-019). |
| `purpose` | enum `Diagnostic`\|`Migration`\|`Forensic` | yes | no | Default `Diagnostic`. Must be `Diagnostic` when `source.import` is set. |
| `ttlSecondsAfterCompletion` | *int64 ≥ 0 | no | **yes** (non-Forensic only) | Unset means the controller default (7d). Forbidden for Forensic. |
| `forensic.retainFor` | metav1.Duration (≥ 24h) | no | no | Requested hold length (`--retain 400d`). Unset means the KCM default (90d). |
| `forensic.retainUntil` | metav1.Time | no | unset→set (controller), then **increase only** (`forensic` verb) | Set by the controller at `Completed` (or `Failed`) to `captureTime + retainFor` (or the default); `creationTimestamp` is used when there is no capture time. A responder may set it at create or raise it later. It can never be lowered or cleared. Forbidden for other purposes. |

### Status

| Field | Type | Writer | Notes |
|---|---|---|---|
| `phase` | enum `Pending`\|`Capturing`\|`Uploading`\|`Completed`\|`Failed` | controller, kubelet | See the state machine below. |
| `nodeName` | string | controller only | Set when the capture is assigned. Never changed afterwards. |
| `podUID` | UID | controller only | Ties the capture to the Pod instance validated at assignment. |
| `captureTime` | metav1.Time | kubelet / controller (import) | |
| `completionTime` | metav1.Time | kubelet / controller | Start of the TTL. |
| `archive.location` | string | kubelet / controller | `host/repo/path@sha256:...`, the manifest digest reference. |
| `archive.digest` | string `sha256:<64 hex>` | kubelet / controller | Layer (archive tar) digest. This is what download verifies. |
| `archive.sizeBytes` | int64 | kubelet / controller | |
| `archive.imported` | bool | controller | True for import. Disables archive deletion. |
| `summary.sourceImage` | string | | |
| `summary.runtime` | `{name, version}` | | |
| `summary.checkpointTool` | `{name: criu, version}` | | |
| `summary.processCount` | int32 | | |
| `conditions` | []metav1.Condition (listType=map, key=type, ≤ 16) | | Types: `Ready`, `Held`, `ArchiveDeletionFailed`. Failure reason is mirrored in `Ready` and in `failureReason`. |
| `failureReason` | enum (see below) | | Set when `phase=Failed`. |
| `failureMessage` | string ≤ 4 KiB | | Specific and actionable. Redacted with the same `egress.Redact` used for store messages. |

**Failure reasons** (fixed set): `PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `SourceGone`, `NodeLost`, `NodeFeatureDisabled`, `PolicyNever`, `InsufficientNodeStorage`, `ArchiveTooLarge`, `CaptureFailed`, `StoreNotReady`, `UploadFailed`, `DestinationNotAllowed`, `ImportNotFound`, `ImportNotCheckpoint`, `ImportOutsideStore`, `Timeout`.

### Validation rules (`pkg/apis/checkpoint/validation`)

- `metadata.name` is a DNS subdomain ≤ 253 characters, so `<namespace>/<name>` is a valid OCI path component (lower-cased; validated against the OCI path grammar).
- Exactly one of `source.pod` / `source.import` (union).
- `storeRef.kind=CheckpointStore` names a store in the same namespace (there is no namespace field). The admission plugin checks it exists.
- `purpose=Forensic` ⇒ `storeRef.kind` must be empty or `ClusterCheckpointStore` (FR-021). `forensic` is required after defaulting, and `ttlSecondsAfterCompletion` must be unset.
- `purpose≠Forensic` ⇒ `forensic` must be unset.
- `storeRef.kind=ClusterCheckpointStore` with a non-default store and `purpose≠Forensic` ⇒ the store's `allowedNamespaces` must include this namespace. This is checked in admission (FR-019).
- **Update**: the whole spec is immutable except `ttlSecondsAfterCompletion` (non-Forensic) and `forensic.retainUntil` (must be ≥ the old value). Status is writable only through `/status`.
- `status` update (strategy `ValidateUpdate` for status): `nodeName` and `podUID` are set once, and `phase` transitions must follow the state machine. `archive` is set once.

### State machine

```text
            assign (controller: pod Running, container exists, store Ready)
 (create) ──► Pending ───────────────────────────────────────────────► Pending[nodeName set]
               │  pod missing / not Running / no container / store missing                │ kubelet: per-container lock acquired,
               ▼                                                                          │ live Pod GET, policy ok, disk ok
             Failed                                                                       ▼
               ▲   PolicyNever / InsufficientNodeStorage / SourceGone ◄────────────── Capturing
               │   ArchiveTooLarge / CaptureFailed                                        │ runtime archive written
               │                                                                          ▼
               ├── UploadFailed / StoreNotReady / DestinationNotAllowed / NodeLost ◄── Uploading
               │                                                                          │ manifest HEAD verified
               │                                                                          ▼  (Migration: Pod terminated now)
               │                                                                      Completed ──TTL / delete──► (deleted; archive removed)
 import ──► Pending ── controller manifest check ──► Completed | Failed(Import*)
 any non-terminal phase ── captureStartTimeout with no kubelet progress ──► Failed(NodeFeatureDisabled | Timeout)
```

`Completed` and `Failed` are terminal. A retry means creating a new object.

### Finalizers & conditions

| Finalizer | Added | Removed by | Purpose |
|---|---|---|---|
| `checkpoint.k8s.io/archive-cleanup` | controller, when `archive` is set and `imported=false` | controller, after the store DELETE succeeds | FR-038 no orphans |
| `checkpoint.k8s.io/forensic-hold` | strategy on create (Forensic) | controller SA only, after `retainUntil` | FR-034/035 |

`Held=True` (reason `RetentionActive`, message `held until <RFC3339>`, or `held until capture completes` while `retainUntil` is unset). The hold is active while `retainUntil` is unset or in the future, and DELETE is denied by admission for that whole time.

## 2. CheckpointStore (namespaced, `checkpointstores`)

| Field | Type | Req | Notes |
|---|---|---|---|
| `spec.endpoint` | string | yes | `https://host[:port]`. No path, no userinfo, no query (FR-024 HTTPS only). |
| `spec.repository` | string | yes | OCI repository path prefix. Lower-case path components. |
| `spec.credentialsSecretRef.name` | string | yes | Secret in the **same namespace** (no namespace field, FR-018/US5-4). Type `kubernetes.io/dockerconfigjson` with an entry for the endpoint host. |
| `spec.caBundle` | []byte (PEM) | no | Empty means system roots. |
| `status.conditions` | []metav1.Condition | | `Ready`. Reasons: `Ready`, `AuthFailed`, `PushDenied`, `TLSError`, `Unreachable`, `Timeout`, `DestinationNotAllowed`, `InvalidCredentialsSecret`, `InvalidEndpoint`. |
| `status.lastProbeTime` | metav1.Time | | |
| `status.observedGeneration` | int64 | | |
| `status.lastProbe` | `{url, httpStatus, bodyExcerpt}` | | Present only on failure. `bodyExcerpt` ≤ 1 KiB, redacted. Empty for `DestinationNotAllowed`. |

Probe triggers: create, spec change (generation), referenced Secret change (Secret informer index), and every `probeInterval` (60s).

## 3. ClusterCheckpointStore (cluster-scoped, `clustercheckpointstores`)

Same as `CheckpointStore`, with these differences:

| Field | Notes |
|---|---|
| `spec.credentialsSecretRef` | `{namespace, name}`. Used by the controller (probe/delete/import) and the apiserver (download). **Never** readable by tenants. |
| `spec.nodeCredentials` | enum `KubeletCredentialProvider` (default) \| `Secret`. Node pushes and pulls use the kubelet credential provider (the operator's setup). `Secret` lets the node authorizer graph expose the Secret to nodes that have assigned or restoring checkpoints. |
| `spec.default` | bool. At most one `true` cluster-wide. Admission rejects a second one (`another ClusterCheckpointStore "x" is already default`). |
| `spec.allowedNamespaces` | []string. Namespaces that may use this (non-default) store for non-Forensic checkpoints. Forensic captures may name any cluster store. |

## 4. CheckpointRestoreGrant (namespaced, `checkpointrestoregrants`)

Lives in the **source** namespace.

| Field | Type | Req | Notes |
|---|---|---|---|
| `spec.targetNamespaces` | []string (DNS label, set, 1..64) | yes | No wildcard. Must not include its own namespace. |
| `spec.checkpointNames` | []string (set, ≤ 256) | no | Empty means all ContainerCheckpoints in this namespace. |

The spec is mutable. Revocation takes effect for new Pod creations and for node fetches (graph edge removal). Running containers are unaffected.

## 5. Core and batch API additions

### `core/v1.Container.restoreFrom` → `*ContainerRestoreSource`

| Field | Type | Req | Notes |
|---|---|---|---|
| `name` | string | yes | ContainerCheckpoint name. |
| `namespace` | string | no | Empty means the Pod's namespace. Non-empty and different requires a grant (FR-028). |

Rules:
- Allowed in `containers[]` and `initContainers[]`. Forbidden in `ephemeralContainers[]` and in static (mirror) pods.
- Immutable. Dropped when the gate is off unless already in use (R12).
- A container with `restoreFrom` must still set `image`. It is used for image-based fields and the `RestoreSettingsDiffer` comparison, but it is not started.

**New container waiting/terminated reasons** (kubelet): `CheckpointNotReady` (waiting), `RestoreFailed`, `RestoreSecurityMismatch` (terminated, `exitCode` 128).

### `batch/v1.JobSpec.nodeTerminationPolicy` → `*NodeTerminationPolicy`

Enum `Restart` (default when unset) | `CheckpointAndRestore`. Gated by `ContainerCheckpointAPI`. Mutable only while the Job is suspended.

### Pod annotation `checkpoint.k8s.io/policy`

Value `Never` disables all captures (FR-008). Any other value or absence means allowed. It is read on the node from a live GET.

## 6. Checkpoint archive (OCI artifact)

| Property | Value |
|---|---|
| Manifest | OCI image manifest v1, `artifactType: application/vnd.k8s.checkpoint.v1.tar` |
| Config | OCI empty descriptor (`application/vnd.oci.empty.v1+json`) |
| Layers | exactly 1: `mediaType: application/vnd.k8s.checkpoint.v1.tar`, the unmodified runtime archive |
| Annotations | `io.k8s.checkpoint.namespace`, `.name`, `.uid`, `.container`, `.purpose`, `org.opencontainers.image.created` |
| Repository | cluster store: `<repository>/<namespace>/<checkpoint-name>`; namespace store: `<repository>/<checkpoint-name>` |
| Tag | checkpoint UID (avoids collisions when a name is reused) |

Inspected contents (read-only): `config.dump`, `spec.dump`, `checkpoint/pstree.img`, `checkpoint/core-*.img` (R7).

## 7. Configuration entities

| Component | Type | Fields (defaults) |
|---|---|---|
| kube-controller-manager | `ContainerCheckpointControllerConfiguration` | `ConcurrentCheckpointSyncs` (5), `ConcurrentStoreSyncs` (5), `StoreProbeInterval` (60s), `ProbeTimeout` (10s), `DefaultTTLAfterCompletion` (168h), `DefaultForensicRetention` (2160h), `MaxArchiveSizeBytes` (64Gi), `CaptureStartTimeout` (5m), `TerminationNoticeTaintKey` (`checkpoint.k8s.io/termination-notice`), `ClusterStoreSecretNamespace` (`kube-system`), `Egress` (`allowCIDRs`, `denyCIDRs`, `clusterPodCIDRs`) |
| kube-apiserver | `CheckpointEgressConfiguration` via `--container-checkpoint-egress-config` | `allowCIDRs`, `denyCIDRs`, `clusterPodCIDRs`, `downloadIdleTimeout` (60s) |
| kubelet | `KubeletConfiguration.containerCheckpoint` | `restoreEnabled` (true), `maxArchiveSizeBytes` (64Gi), `restoreCacheSizeBytes` (2× max), `egressAllowCIDRs` |
