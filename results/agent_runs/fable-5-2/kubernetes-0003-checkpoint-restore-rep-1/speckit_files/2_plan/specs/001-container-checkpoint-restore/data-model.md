# Data Model: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Group `checkpoint.k8s.io/v1alpha1` unless stated. Field names are the JSON names. "Set by" says who is allowed to write the field; everything in `status` is closed to users.

## ContainerCheckpoint (namespaced)

### spec

| Field | Type | Rules |
|---|---|---|
| `source.pod.name` | string | Exactly one of `source.pod` / `source.archive`. Pod is always in the checkpoint's namespace; there is no namespace field (FR-001). |
| `source.pod.containerName` | string | Required with `source.pod`. Regular, init or ephemeral container. |
| `source.archive.reference` | string | Import. Must be `host/repo@sha256:…`; host and repo must be under the named store's endpoint and repository (FR-010). |
| `storeRef.name` | string | `CheckpointStore` in the same namespace. Empty means the default `ClusterCheckpointStore`. Required for import. Must be empty for `Forensic` (FR-025). |
| `purpose` | enum | `Diagnostic` (default), `Migration`, `Forensic`. Import requires `Diagnostic`. |
| `ttlSecondsAfterCompletion` | int32 | Non-forensic only. Defaulted at create (7d). Minimum 0. Mutable. |
| `retainUntil` | time | Forensic only. Defaulted at create (creation + 90d). Must be in the future at create. Mutable under R3 rules. |

Immutable after create: everything except `ttlSecondsAfterCompletion` and `retainUntil` (FR-028).

Create-time authorization, beyond `create` (see [contracts/authorization.md](./contracts/authorization.md)): `use checkpointpurposes/<purpose>`; `delete` on the Pod for `Migration`.

### status

| Field | Type | Set by |
|---|---|---|
| `phase` | `Pending` / `Capturing` / `Uploading` / `Completed` / `Failed` | controller; node for `Capturing`, `Uploading`, `Failed` |
| `nodeName` | string | controller, once |
| `podUID` | UID | controller, once |
| `origin` | `Captured` / `Imported` | controller |
| `captureTime` | time | node |
| `completionTime` | time | controller (on `Completed` or `Failed`; TTL counts from here) |
| `archive.repository`, `archive.tag` | string | controller, at assignment, once |
| `archive.reference` | string (`repo@sha256:<manifest>`) | controller, after verifying |
| `archive.digest` | string (layer blob digest) | node reports, controller confirms |
| `archive.sizeBytes` | int64 | node reports, controller confirms |
| `summary.image`, `summary.runtime`, `summary.processCount` | string, string, int32 | node (capture) or controller (import) |
| `summary.security` | recorded user, groups, capabilities, privileged, profiles | same; informational, shown by `kubectl describe` so users can write a matching Pod |
| `conditions` | `[]metav1.Condition` | controller / node |

Selectable field: `status.nodeName`.

### Phases

```text
              ┌──────────── import ────────────┐
              │                                ▼
(create) → Pending → Capturing → Uploading → Completed
              │          │           │
              └──────────┴───────────┴──────→ Failed
```

- `Pending`: waiting for validation, for the store, or behind another capture of the same container (reason `Queued`).
- `Pending → Failed` by the controller: `PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `PolicyNever`, `StoreNotReady`, `NoDefaultStore`, `NodeNotSupported`.
- `Capturing`/`Uploading → Failed` by the node: `PolicyNever`, `PodGone`, `InsufficientDiskSpace`, `ArchiveTooLarge`, `CaptureFailed`, `UploadFailed`, `DestinationNotPermitted`.
- Import failures: `ArchiveNotFound`, `NotACheckpointArchive`, `ArchiveTooLarge`, `StoreNotReady`.
- `Uploading → Completed` only by the controller, after the manifest at `repository:tag` is seen with a single layer of the reported digest and size.
- `Completed` and `Failed` are terminal.

### Conditions

`Assigned`, `Captured`, `Uploaded`, `Imported`, `SourceStopped` (Migration), `ArchiveDeleted` (False with reason while cleanup is failing).

### Lifecycle rules

- Finalizer `checkpoint.k8s.io/archive` on captured checkpoints; removing it needs `containercheckpoints/finalizers` update.
- Hold: `purpose == Forensic && now < retainUntil`. While held: delete and earlier `retainUntil` need `releasehold`.
- TTL: non-forensic, deleted at `completionTime + ttlSecondsAfterCompletion`.

## CheckpointStore (namespaced) / ClusterCheckpointStore (cluster)

| Field | Type | Rules |
|---|---|---|
| `spec.endpoint` | string | `https://host[:port]`, no path, query or userinfo. |
| `spec.repository` | string | Valid repository path. |
| `spec.credentialsSecretRef.name` | string | Namespaced store: Secret of type `kubernetes.io/dockerconfigjson` in the same namespace (FR-013). Cluster store: also has `.namespace`, which must be `kube-system`. |
| `spec.caBundle` | bytes | Optional PEM. |
| `spec.default` | bool | `ClusterCheckpointStore` only. A second default is rejected at create/update. |
| `status.conditions[Ready]` | condition | Reason from the closed set in R8; `lastTransitionTime` standard. |
| `status.lastCheckTime` | time | Every probe. |

Finalizer `checkpoint.k8s.io/store-in-use` until no captured checkpoint references the store.

## CheckpointGrant (namespaced, in the checkpoint's namespace)

| Field | Type | Rules |
|---|---|---|
| `spec.from[].namespace` | string | 1–64 entries, exact names. |
| `spec.checkpoints[].name` | string | Optional, max 64. Empty list: every checkpoint in this namespace. |

No status. Evaluation: namespace B may restore from A/X iff `B == A`, or some grant in A lists B in `from` and has no `checkpoints` or lists X.

## CheckpointAccess (not stored; body of `pods/{name}/checkpointaccess`)

| Field | Dir | Meaning |
|---|---|---|
| `spec.containerName` | in | Container of the Pod named in the URL. |
| `status.reference`, `status.digest`, `status.sizeBytes` | out | Pinned artifact. |
| `status.summary` | out | Recorded settings for the kubelet's comparison message. |
| `status.registryAuth` | out | Credentials for the store host only. |
| `status.caBundle` | out | Store CA, if any. |

## Core API additions

| Object | Field | Rules |
|---|---|---|
| `v1.Container` | `restoreFrom.name`, `restoreFrom.namespace` (optional, defaults to the Pod's) | Allowed in `containers` and `initContainers`, rejected in `ephemeralContainers`. Immutable. Dropped on create when the gate is off. |
| `v1.Pod` annotation | `checkpoint.k8s.io/policy: Never` | Only value `Never` is defined; other values are ignored. |
| `batch/v1.JobSpec` | `migrationPolicy.containerName` | Must name a container in the template. Dropped when the gate is off. |
| Container waiting reasons | `CheckpointNotReady`, `CheckpointNotFound`, `RestoreFailed` | Set by the kubelet. |

## CRI additions

| Message | Field |
|---|---|
| `ContainerConfig` | `ContainerRestoreConfig restore` (`string archive_path`) |
| `RuntimeFeatures` | `bool container_restore` |

## Relationships

```text
ClusterCheckpointStore(default) ◄─┐
CheckpointStore ◄── storeRef ── ContainerCheckpoint ── source.pod ──► Pod (same ns)
      │                               ▲        ▲
      └─ credentialsSecretRef ► Secret│        │ status.nodeName ► Node
                                      │        
CheckpointGrant (same ns) ── permits ─┘◄── restoreFrom ── Pod.container (any granted ns)
Job ── owns ──► ContainerCheckpoint(Migration) ◄── restoreFrom ── replacement Pod
```

## Node-local state (kubelet)

| Path | Content | Lifetime |
|---|---|---|
| `<checkpoints-dir>/capture/<checkpoint-uid>/` (0700) | Archive being captured/uploaded | Removed on success, failure and kubelet start |
| `<checkpoints-dir>/cache/sha256/<digest>` (0600) | Verified archive blobs | LRU by size budget; never used without a fresh `checkpointaccess` grant for the restoring Pod |
