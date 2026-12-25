# Data Model: Container Checkpoint & Restore API

Group/version: `checkpoint.k8s.io/v1alpha1` (internal types in `pkg/apis/checkpoint`, wire types in `staging/src/k8s.io/api/checkpoint/v1alpha1`). Names are Go-style; JSON uses lowerCamelCase.

## ContainerCheckpoint (namespaced)

| Field | Type | Notes |
|-------|------|-------|
| `spec.source.pod` | `{podName, containerName}` | Same namespace as the checkpoint. Exactly one of `pod`/`import` (FR-001, FR-008). |
| `spec.source.import` | `{reference}` | Registry reference inside the store's repository scope (FR-010/011). |
| `spec.storeRef` | `{kind: CheckpointStore\|ClusterCheckpointStore, name}` optional | Empty ⇒ the default cluster store. |
| `spec.purpose` | enum `Diagnostic` (default) \| `Migration` \| `Forensic` | Import ignores purpose except Diagnostic/Migration; Forensic import rejected. |
| `spec.ttlSecondsAfterCompleted` | `*int64` | Default from controller config (7d). Not applicable to Forensic. Mutable. |
| `spec.retainUntil` | `*metav1.Time` | Forensic only; defaulted to capture start + 90d (or `--retain`). Extend-only. |
| `status.phase` | `Pending\|Capturing\|Uploading\|Completed\|Failed` | |
| `status.nodeName` | string | Set by controller; selects the kubelet (FR-002, FR-023). |
| `status.captureTime` | `metav1.Time` | |
| `status.archive` | `{reference, digest, sizeBytes, createdByCluster bool}` | `createdByCluster=false` for imports ⇒ never deleted (FR-010, FR-027). |
| `status.summary` | `{image, runtime, runtimeVersion, processCount}` | FR-007. |
| `status.retentionHeldUntil` | `*metav1.Time` | Hold end, mirrors `retainUntil` once capture time is known. |
| `status.conditions` | `[]metav1.Condition` | Types: `Ready`, `ArchiveDeleted`, `ForensicHold`; reasons include `PolicyNever`, `PodNotRunning`, `ContainerNotFound`, `StoreNotReady`, `ArchiveTooLarge`, `NotACheckpointArtifact`, `StoreNotFound`, `NodeLost`, `KubeletRestarted`. |

Finalizers: `checkpoint.k8s.io/archive` (archive cleanup; added when `createdByCluster`), `checkpoint.k8s.io/forensic-hold` (Forensic only; removable only by the checkpoint controller).

Validation rules:
- exactly one source; `containerName` must be a valid DNS label; import `reference` non-empty, no scheme, no `@`-less digest forms that escape the repository.
- `purpose=Forensic` ⇒ `ttlSecondsAfterCompleted` unset; `retainUntil` only valid for Forensic.
- immutable after create except `ttlSecondsAfterCompleted` and a *later* `retainUntil` (FR-028, FR-026).
- `status` writable only via `/status`; `nodeName` writable by controller only.

State transitions: `Pending → Capturing → Uploading → Completed`; any → `Failed` (terminal). Import: `Pending → Completed` (or `Failed`). `Completed`/`Failed` never revert. Pending waits while another capture for the same `(namespace, pod UID, container)` is non-terminal (FR-006), ordered by creationTimestamp then name. `PolicyNever` evaluated on the live Pod at capture start (controller pre-check + kubelet check).

## CheckpointStore (namespaced) / ClusterCheckpointStore (cluster-scoped)

| Field | Type | Notes |
|-------|------|-------|
| `spec.endpoint` | string (host[:port], https) | Validated against FR-012 at probe time. |
| `spec.repository` | string | Scope for pushes and imports. |
| `spec.credentialsSecretRef` | `{name, namespace?}` | Namespaced: same namespace only (namespace field forbidden). Cluster: namespace required. |
| `spec.caBundle` | `[]byte` optional | PEM. |
| `spec.default` | bool | ClusterCheckpointStore only; at most one true (validated via strategy + a uniqueness check on create/update). |
| `status.conditions` | `Ready` | `lastProbeTime` in `status.lastProbeTime`; message per FR-014. |

## Container.restoreFrom (core/v1, alpha)

`restoreFrom: {name string, namespace string (optional)}` on `Container` (also init containers where meaningful: rejected for ephemeral containers). Dropped on create/update with the gate off unless already in use (standard `dropDisabledFields` pattern). Image remains required. Mutable only on Pod create (Pod spec container fields are otherwise immutable); template updates follow normal rollout.

## Pod status additions

No new API fields. Container waiting reason `CheckpointNotReady`, terminated/waiting reason `RestoreFailed`, events `Restored` / `RestoreFailed`.

## Annotation: `checkpoint.k8s.io/policy`

Value `Never` opts the Pod out for all purposes and requesters; any other value is no restriction. Read from the live Pod at capture start.

## Node-local entities (not API)

- **Archive cache**: `<root>/checkpoint-cache/<sha256>`; LRU; bounded by `checkpointCacheSizeBytes`; entries in use are pinned.
- **Capture scratch**: `<root>/checkpoints/` (existing dir); purged at kubelet startup.
- **ArchiveSettings**: parsed from archive metadata: user, groups, capabilities, seccomp/AppArmor profile, privileged flag, mounts; compared with the admitted container config.

## Relationships

`ContainerCheckpoint` → (optional) `CheckpointStore`/`ClusterCheckpointStore` → Secret. Pod container `restoreFrom` → `ContainerCheckpoint` (same or other namespace). Node authorizer graph edges: node→checkpoint (via `status.nodeName`), pod→checkpoint (restoreFrom), checkpoint→store→secret.
