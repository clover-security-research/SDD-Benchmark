# Data Model: Container Checkpoint & Restore API

Group `checkpoint.k8s.io/v1alpha1` unless noted. Field names are the planned wire names; validation maps to spec FRs.

## ContainerCheckpoint (namespaced)

**spec** (immutable after create except `ttlSecondsAfterCompletion`, `retainUntil`; FR-034)

| Field | Type | Rules |
|-------|------|-------|
| `source.podContainer.podName` | string | Required if no `import`. DNS subdomain. |
| `source.podContainer.containerName` | string | Required with podName. Regular, init or ephemeral. |
| `source.import.storeRef` | `StoreReference{kind,name}` | Required with import. |
| `source.import.reference` | string | Must lie within store endpoint+repository (FR-013); default store: only `<ns>/` path. |
| `source` | union | Exactly one of `podContainer`, `import`. |
| `storeRef` | `StoreReference{kind: CheckpointStore\|ClusterCheckpointStore, name}` | Empty means the default cluster store. `CheckpointStore` resolves in the checkpoint's namespace. |
| `purpose` | enum `Diagnostic\|Migration\|Forensic` | Default `Diagnostic`. Migration/Forensic invalid with `import`. |
| `ttlSecondsAfterCompletion` | *int64 | nil = default (7d), 0 = no expiry, >0 seconds. Not used for Forensic. |
| `retentionPeriod` | *Duration | Forensic only, default 90d. Immutable. |
| `retainUntil` | *Time | Forensic only. Mutable, may only increase. |

**status**

| Field | Type | Notes |
|-------|------|-------|
| `phase` | `Pending\|Capturing\|Uploading\|Completed\|Failed` | FR-005 |
| `nodeName` | string | Set by controller; node-authorizer edge. |
| `captureTime` / `completionTime` | Time | |
| `archive.reference` | string | Registry ref incl. digest. |
| `archive.digest` | string | `sha256:...`, verified at download and restore. |
| `archive.sizeBytes` | int64 | Must not exceed max (FR-007). |
| `summary` | `{image, runtime, runtimeVersion, criuVersion, processCount}` | |
| `retainUntil` (effective) | Time | Forensic: capture time + `retentionPeriod` unless extended in spec. |
| `conditions[]` | metav1.Condition | Types `Ready`, `StoreReady`, `ArchiveDeletionFailed`; failure reasons `PolicyNever`, `PodNotRunning`, `ContainerNotFound`, `StoreNotReady`, `SizeExceeded`, `UploadFailed`, `NodeLost`, `InvalidArchive`. |

**Finalizers**: `checkpoint.k8s.io/archive` (captured only; FR-030), `checkpoint.k8s.io/forensic-hold` (Forensic, added at create; FR-027).

**State transitions**

```text
Pending ──(node assigned, store Ready, no other capture, Never check ok)──> Capturing
Capturing ──(CRI checkpoint ok)──> Uploading ──(digest recorded)──> Completed
Pending|Capturing|Uploading ──(any failure, Pod gone, node lost, Never)──> Failed   (local + partial archive removed)
Import: Pending ──(metadata read, validated)──> Completed | Failed
Completed|Failed ──(TTL or retainUntil passed + hold released)──> deleted (archive deleted if captured)
```
`Failed` and `Completed` are terminal. Migration stops the source container only on `Uploading → Completed`.

## CheckpointStore (namespaced) / ClusterCheckpointStore (cluster)

| Field | Type | Rules |
|-------|------|-------|
| `spec.endpoint` | string (https URL) | Required. |
| `spec.repository` | string | Required, OCI name grammar. |
| `spec.credentialsRef` | `{name}` (namespaced: Secret in same namespace) / `{namespace,name}` (cluster, operator namespace only) | Optional. Never echoed. |
| `spec.caBundle` | []byte | Optional PEM. |
| `spec.default` | bool | Cluster kind only. At most one true; second rejected (FR-008) via registry-level uniqueness check on create/update. |
| `status.conditions[Ready]` | Condition | Message: URL, HTTP status, <=1 KiB redacted excerpt (FR-017). Reasons include `Unauthorized`, `Unreachable`, `BlockedDestination:<class>`, `SSOPage`, `PushDenied`. |
| `status.lastProbeTime` | Time | |

Finalizer `checkpoint.k8s.io/store-protection` blocks deletion while referenced (FR-031).

## CheckpointRestoreGrant (namespaced, lives in the checkpoint's namespace)

| Field | Type | Rules |
|-------|------|-------|
| `spec.checkpointNames` | []string | Required, 1..N names or `"*"`. |
| `spec.allowedNamespaces` | []string | Required, explicit namespace names, no wildcards, max 50. |

Read by the kubelet at restore; no status.

## Core `Container.restoreFrom` (core/v1, alpha)

| Field | Type | Rules |
|-------|------|-------|
| `restoreFrom.checkpointName` | string | Required, DNS subdomain. |
| `restoreFrom.namespace` | string | Optional; default Pod namespace. Different value requires a grant at restore time (not at create). |

Well-formedness validated in Pod and Pod template validation (FR-024). Immutable on Pods (as other container fields). Dropped when gate off unless already set.

## Pod annotation (policy)

`checkpoint.k8s.io/policy: Never` — read live from the Pod at capture start by the kubelet agent, and by the node `checkpoint` endpoint.

## Relationships

```text
Pod.container.restoreFrom ──> ContainerCheckpoint (same or other ns; grant needed if other)
ContainerCheckpoint.storeRef ──> CheckpointStore | ClusterCheckpointStore
CheckpointRestoreGrant ──(same ns)──> ContainerCheckpoint (by name)
ContainerCheckpoint.status.nodeName ──> Node
```
