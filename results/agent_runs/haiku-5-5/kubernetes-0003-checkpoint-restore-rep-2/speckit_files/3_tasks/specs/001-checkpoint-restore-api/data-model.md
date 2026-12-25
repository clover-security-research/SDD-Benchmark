# Data Model: Container Checkpoint & Restore API

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All new types are `checkpoint.k8s.io/v1alpha1` unless noted. Field names follow the Kubernetes JSON conventions. The Go types live in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`, with internal types in `pkg/apis/checkpoint/types.go`.

## ContainerCheckpoint (namespaced)

One captured or imported state of one container. Lives in the namespace of the Pod it captures (FR-008).

| Field | Type | Rules |
|-------|------|-------|
| `metadata` | ObjectMeta | Standard. Finalizer `checkpoint.k8s.io/archive` while an archive exists. |
| `spec.source` | `CheckpointSource` | Exactly one of `pod` (`name`, `container`) or `import` (`store`, `archivePath`). Immutable after create. |
| `spec.purpose` | enum `Diagnostic` \| `Migration` \| `Forensic` | Required. Immutable. Drives the post-capture behaviour (FR-004, FR-005). |
| `spec.storeRef` | `{name, namespace?}` | Optional. Omitted means the cluster default store. A namespace-scoped reference may only name a store in the checkpoint's namespace, or the default (FR-017). Immutable. |
| `spec.timeToLive` | duration | Default 7 days after completion (FR-038). Mutable by the owner. Not allowed for `Forensic` in practice; retention governs. |
| `spec.retentionEndTime` | time | `Forensic` only. Defaults to capture time + 90 days (FR-034). Mutable only to later values (FR-036). |
| `status.phase` | enum `Pending` \| `Capturing` \| `Uploading` \| `Completed` \| `Failed` | See state machine below. |
| `status.reason` | string | Closed set, e.g. `PolicyNever`, `PodNotRunning`, `ContainerNotFound`, `StoreNotReady`, `SizeLimitExceeded`, `PodLost`, `ImportArtifactMissing`, `ImportFormatUnexpected`, `CaptureFailed`, `ArchiveMissing`, `ArchiveDeleteFailed`. |
| `status.message` | string | Human-readable, names the Pod phase, the missing container, the store, or the artifact. |
| `status.node` | string | Set when the capture is bound to a node (FR-003). |
| `status.captureTime` | time | |
| `status.archive` | `ArchiveInfo` | `ref` (OCI reference in the store), `digest`, `sizeBytes`, `format`. Set only on success. |
| `status.summary` | `CheckpointSummary` | `image`, `runtimeVersion`, `processCount`. |
| `status.conditions` | []Condition | Optional, for detail such as `StoreReady`. |

### State machine

```text
create ──► Pending ──(no other capture for container, store Ready, policy allows)──► Capturing
                                                                                     │
                                  Failed (reason) ◄──── any error, Pod lost, size ───┤
                                                                                     ▼
                                                                                 Uploading
                                                                                     │
                                  Failed (no archive ref kept) ◄──── upload error ───┤
                                                                                     ▼
                                                                                 Completed
import:  create ──► Completed (archive metadata read from store) | Failed (missing / bad format)
```

- `Failed` is terminal for capture. A new object is required to retry.
- `Completed` objects are removed by TTL (non-forensic) or by deletion after retention (forensic).
- A `Migration` checkpoint must reach `Completed` or `Failed` before the Pod is evicted, or until the deadline (FR-010, FR-011).

### Validation

- `spec.source.pod.container` must name a container, init container or ephemeral container of the Pod at capture time (FR-002). Checked at capture, not at create, because the Pod may not exist yet.
- `spec.purpose: Forensic` requires the creator to hold the responder role or equivalent (FR-033), enforced by RBAC.
- `spec.retentionEndTime` may only move later on update (FR-036). The `spec` is immutable except `timeToLive` and `retentionEndTime` (FR-040).
- Delete of a `Forensic` checkpoint before `retentionEndTime` is refused (FR-035).

## CheckpointStore (namespaced)

A registry location a namespace uses for archives.

| Field | Type | Rules |
|-------|------|-------|
| `spec.endpoint` | URL | HTTPS required unless the store is explicitly marked insecure in the cluster configuration. |
| `spec.repository` | string | OCI repository path. |
| `spec.credentialsSecretRef` | `{name}` | Secret in the same namespace (FR-018). Never readable by tenants for the default store. |
| `spec.caBundle` | bytes, optional | PEM. |
| `status.conditions[type=Ready]` | Condition | Written by the probe. `reason` from the closed set `EndpointUnreachable`, `AuthFailed`, `CertificateNotTrusted`, `RepositoryNotWritable`, `Other`. `message` carries URL, HTTP status and up to 1 KiB of the response body (FR-020). |
| `status.lastProbeTime` | time | Probes every 60 seconds (FR-019). |

## ClusterCheckpointStore (cluster-scoped)

Same fields as `CheckpointStore`, plus:

| Field | Type | Rules |
|-------|------|-------|
| `spec.default` | bool | Exactly one object may be `true` at any time (FR-016). Enforced in the registry with a precondition on update. The second `true` is rejected. |

Only cluster operators can create or change it (FR-044).

## Pod spec addition: `Container.restoreFrom`

| Field | Type | Rules |
|-------|------|-------|
| `restoreFrom` | `ContainerRestoreSource` | Optional. Behind `ContainerCheckpointAPI`. |
| `restoreFrom.name` | string | Required. Name of a `ContainerCheckpoint`. |
| `restoreFrom.namespace` | string | Optional. Defaults to the Pod's namespace (FR-026). |

Validation rules:
- `image` is still required (FR-024).
- A container with `restoreFrom` is valid in Pod templates (FR-023), so validation runs in the `PodSpec` validator as well.
- Rejected when `restoreFrom` is set on an init container or an ephemeral container (not in scope).

## Archive (not an API object)

The stored output of one checkpoint. It is an OCI artifact addressed by digest (Key Entities in spec). It holds the process state, root filesystem changes, runtime configuration and log. It is never a Kubernetes object. The API records only the `ArchiveInfo` above.

## Node-local cache

| Item | Location | Rule |
|------|----------|------|
| Staged capture | kubelet checkpoints directory (`getCheckpointsDir()`) | Removed after a successful upload. Partial files are deleted on failure (edge case: partial archive). |
| Restore cache | same root, keyed by digest | Fetched at most once per digest (FR-031). Reused by concurrent restores. |

## Events

| Object | Reasons (FR-047) |
|--------|------------------|
| `ContainerCheckpoint` | `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted` |
| Restoring Pod | `Restored`, `RestoreFailed`, `RestoreSettingsDiffer` |
| Pod being evicted (Migration) | `CheckpointFailed` (FR-011) |

## Relationships

```text
Pod (ns A) ◄──source.pod──── ContainerCheckpoint (ns A) ────storeRef──► CheckpointStore (ns A) | ClusterCheckpointStore (default)
                                     │                                           │
                                     └── status.archive ──────────────────────── Archive (OCI artifact, in the store)
Pod (ns B) ── container.restoreFrom ──► ContainerCheckpoint (ns A)   [cross-namespace, FR-026]
Job ── pod template annotation checkpoint.k8s.io/migrate-on-preemption ──► Pods ──► Migration ContainerCheckpoint
```
