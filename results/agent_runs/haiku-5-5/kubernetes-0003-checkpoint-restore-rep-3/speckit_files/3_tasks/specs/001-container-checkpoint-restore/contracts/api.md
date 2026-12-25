# Contract: Checkpoint API (`checkpoint.k8s.io/v1alpha1`)

**Feature**: `001-container-checkpoint-restore` | **Data model**: [data-model.md](../data-model.md)

Available only when the `ContainerCheckpointAPI` gate is on (FR-044). With the gate off, the group is not served.

## Resources

| Resource | Scope | Verbs | Subresources |
|---|---|---|---|
| `containercheckpoints` | Namespaced | create, get, list, watch, update, patch, delete | `status`, `archive` (GET, streams the archive) |
| `checkpointstores` | Namespaced | create, get, list, watch, update, patch, delete | `status` |
| `clustercheckpointstores` | Cluster | create, get, list, watch, update, patch, delete | `status` |

`archive` is a read-only subresource. It streams the bytes with the store credentials the system already uses (FR-039). It returns `409 Conflict` with the current phase in the message when the checkpoint is not `Completed` (FR-040).

## Pod field

`spec.containers[].restoreFrom` (and the same field on `initContainers` where applicable) as defined in [data-model.md](../data-model.md#pod-restore-reference-extension-to-corev1-pod). Pod templates accept it, so controllers can produce restoring replicas (FR-022).

## Annotation

`checkpoint.k8s.io/policy: Never` on a Pod. Blocks every capture of that Pod for every purpose and every requester (FR-005). Checked by the API server at checkpoint creation and again by the kubelet before calling the runtime (defense in depth).

## Error reasons (contract for clients)

Clients may switch on these reason strings. They are stable within `v1alpha1`.

| Reason | Resource | Meaning |
|---|---|---|
| `PolicyNever` | ContainerCheckpoint | Pod is opted out (FR-005) |
| `StoreNotReady` | ContainerCheckpoint | Referenced store is not `Ready`; message includes the store's failure message (FR-007) |
| `ArchiveTooLarge` | ContainerCheckpoint | Size exceeds the limit; message states size and limit (FR-010) |
| `ArchiveNotFound` | ContainerCheckpoint | Import reference does not exist; message names the reference (FR-013) |
| `InvalidArchive` | ContainerCheckpoint | Import reference is not a checkpoint archive (FR-013) |
| `PodGone`, `ContainerExited`, `NodeUnavailable` | ContainerCheckpoint | Capture failed (Edge Cases) |
| `CheckpointNotReady`, `CheckpointNotFound` | Pod (container waiting reason) | Restore waiting on the referenced checkpoint (FR-024) |
| `RestoreFailed` | Pod (container terminated reason) | Restore failed; no cold start (FR-029) |
| `AuthFailed`, `Unreachable`, `TLSFailure`, `NotWritable` | CheckpointStore `Ready` condition | Probe failure class (FR-020) |

## Admission rules (summary)

- Create `ContainerCheckpoint` with `spec.source.pod`: Pod must exist in the same namespace, be `Running`, and contain the named container. Otherwise fail with a message naming the Pod, the container, and either the phase or the valid container names (FR-002).
- Create `CheckpointStore`: `spec.credentialsSecretRef` must resolve in the same namespace.
- Create or update of `ClusterCheckpointStore` with `default: true` when another default exists: rejected, message names the current default (FR-015).
- Update of `ContainerCheckpoint`: only `spec.timeToLiveSeconds`, `spec.retainUntil` (extension only), and metadata may change (FR-038, FR-034).
- Delete of a `Forensic` checkpoint before `retainUntil`: rejected or held by finalizer until the retention end (FR-033).

## Authorization

| Role | Checkpoints | Stores | Archive download |
|---|---|---|---|
| `view` | read, list, watch | read | yes (FR-042) |
| `edit` | create, update, delete | read | yes |
| `admin` | create, update, delete | create, update, delete (namespaced) | yes |
| `checkpoint-responder` (cluster-wide, FR-043) | create, read, list, watch, update | none | yes |
| `system:cluster-admin` / cluster operator | all | `ClusterCheckpointStore` | yes |

`checkpoint-responder` also needs read on Pods in all namespaces (FR-043). It has no node access and no `nodes/checkpoint` right.

## Audit

Create, update, delete, and archive-read requests are written to the API audit log (FR-045).

## Events and metrics

Per PRD §10 (FR-045). Event reasons used by this contract: `RestoreSettingsDiffer` on the Pod. Metric names are defined in implementation and listed in the PR.
