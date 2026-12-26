# Data Model: Container Checkpoint & Restore API

Group `checkpoint.k8s.io`, version `v1alpha1`. Field names are the JSON names. Go types, defaults and generated code are produced during implementation; `make update` generates everything under `zz_generated.*`, protobuf, OpenAPI, clients, listers, informers and apply configurations.

## ContainerCheckpoint (namespaced)

### spec

| Field | Type | Rules |
|---|---|---|
| `source.pod.name` | string | Exactly one of `source.pod`, `source.archive`. DNS subdomain. Immutable. |
| `source.pod.uid` | UID | Optional on create; filled at admission from the live Pod. Immutable. |
| `source.pod.containerName` | string | Required with `source.pod`. Regular, init or ephemeral container. Immutable. |
| `source.archive.reference` | string | Import. Must be `host[:port]/repo@sha256:<64 hex>`; no tag-only references. ≤ 1024 bytes. Immutable. Must lie inside the store (admission, re-checked by the controller). |
| `storeName` | string | Optional. Names a `CheckpointStore` in the same namespace. Empty = cluster default store. Must be empty when `purpose` is `Forensic`. Immutable. |
| `purpose` | enum | `Diagnostic` (default), `Migration`, `Forensic`. Immutable. `source.archive` requires `Diagnostic`. |
| `ttlSecondsAfterFinished` | int64 | Optional, > 0. Mutable. Not allowed with `Forensic`. Unset = controller default (7 days). |
| `retentionSeconds` | int64 | `Forensic` only, > 0. Unset = controller default (90 days). Changed only through the `retention` subresource. |
| `sharedWith` | []string | Namespace names, set semantics, ≤ 64 entries, each a DNS label, must not include own namespace. Mutable. Must be empty when `purpose` is `Forensic`. |

Update through the main resource may change only `ttlSecondsAfterFinished` and `sharedWith`.

### status

| Field | Type | Written by | Notes |
|---|---|---|---|
| `phase` | enum | controller, kubelet | `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`. |
| `nodeName` | string | controller | Assignment. Set once. Field-selectable. |
| `podUID` | UID | controller | The Pod instance accepted for capture. Set once. |
| `captureTime` | time | kubelet | When the runtime finished the capture. |
| `archive.reference` | string | kubelet / controller (import) | `registry/repository@sha256:<manifest digest>`. |
| `archive.digest` | string | kubelet / controller (import) | Digest of the archive file (the layer). What download and restore verify. |
| `archive.sizeBytes` | int64 | kubelet / controller (import) | |
| `summary.image` | string | kubelet / controller (import) | ≤ 256 bytes. Untrusted for imports. |
| `summary.runtime` | string | same | ≤ 256 bytes. |
| `summary.processCount` | int32 | same | Omitted when unknown. |
| `imported` | bool | controller | True for `source.archive`. |
| `sourceStopped` | bool | kubelet | `Migration` only: the container was stopped after upload. |
| `retainUntil` | time | controller | `Forensic` only: `captureTime + retentionSeconds`. |
| `conditions` | []Condition | controller, kubelet | `Failed` (reason = failure reason), `ArchiveCleanupFailed`. |

`status` is a subresource. Nodes may write only `phase`, `captureTime`, `archive`, `summary`, `sourceStopped` and conditions, only on checkpoints assigned to them.

### Phase transitions

```text
            (import ok)
Pending ───────────────────────────────► Completed
   │  assigned (status.nodeName set)         ▲
   ▼                                         │ pushed, digest recorded
Capturing ──────────► Uploading ─────────────┘
   │                      │
   └──────────┬───────────┘
              ▼
            Failed            (also reachable directly from Pending)
```

`Completed` and `Failed` are terminal. No transition leaves a terminal phase. A second request for the same container stays `Pending`, unassigned, until the first is terminal.

### Failure reasons (condition `Failed`, and events)

`PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `PolicyNever`, `NoDefaultStore`, `DefaultStoreAmbiguous`, `StoreNotFound`, `StoreNotReady` (message carries the store's own reason), `ArchiveTooLarge`, `CaptureFailed`, `UploadFailed`, `PodDeleted`, `NodeLost`, `DeadlineExceeded`, `ImportReferenceNotAllowed`, `ImportManifestInvalid`, `EndpointNotAllowed`.

### Deletion and hold

- Finalizer `checkpoint.k8s.io/archive-cleanup` on captured checkpoints that reached `Uploading` or later; never on imports.
- Hold: `purpose == Forensic` and `phase != Failed` and (`retainUntil` unset or in the future). DELETE under hold is refused at admission for every requester.

### Subresources

| Subresource | Verbs | Purpose |
|---|---|---|
| `status` | get, update, patch | Controller and assigned node. |
| `retention` | get, update, patch | Changes `spec.retentionSeconds` only. Later: allowed. Earlier or unset: needs `delete` on `containercheckpoints/retention`. |
| `archive` | get | Streams the archive. |
| `diagnostic`, `migration`, `forensic` | (authorization only) | Checked at admission on create; they serve no requests. |

## CheckpointStore (namespaced) and ClusterCheckpointStore (cluster-scoped)

### spec

| Field | Type | Rules |
|---|---|---|
| `registry` | string | `host[:port]`. No scheme, path, userinfo. HTTPS is implied and the only transport. |
| `repository` | string | OCI repository path, lowercase path components. |
| `credentialsSecretRef.name` | string | Secret of type `kubernetes.io/dockerconfigjson`. Optional (anonymous registry). |
| `credentialsSecretRef.namespace` | string | `ClusterCheckpointStore` only, required when the ref is set. `CheckpointStore` always uses its own namespace. |
| `caBundle` | bytes | Optional PEM, ≤ 1 MiB, at least one valid certificate. Unset = system roots. |
| `default` | bool | `ClusterCheckpointStore` only. At most one object may have it true (admission); if more than one is found the controller treats the cluster as having no usable default (`DefaultStoreAmbiguous`). |

### status

| Field | Type | Notes |
|---|---|---|
| `conditions[Ready]` | Condition | Reasons: `Ready`, `EndpointNotAllowed`, `Unreachable`, `TLSFailed`, `AuthFailed`, `PushDenied`, `RepositoryNotFound`, `NotARegistry`, `CredentialsNotFound`, `InvalidCredentials`. |
| `lastProbeTime` | time | |
| `failedURL` | string | Sanitized: no userinfo, query or fragment. Empty when ready. |
| `httpStatus` | int32 | Of the failing response; 0 when there was none. |
| `observedGeneration` | int64 | |

## Core API additions

| Object | Field | Rules |
|---|---|---|
| `Container` (containers, initContainers) | `restoreFrom.name` | Name of a `ContainerCheckpoint`. Immutable. Rejected on ephemeral containers. Dropped on create when the gate is off. `image` stays required. |
| | `restoreFrom.namespace` | Optional; empty = the Pod's namespace. |
| `Pod` | annotation `checkpoint.k8s.io/policy` | `Never` or `Allowed`. Once `Never`, cannot be changed or removed. |
| `ContainerStateWaiting.reason` | values | `CheckpointNotFound`, `CheckpointNotReady`, `CheckpointNotShared`, `RestoreSettingsMismatch`, `RestoreFailed`. |
| `JobSpec` | `checkpointPolicy.onPreemption.containerName` | Must name a container in the template. Immutable. |
| | `checkpointPolicy.onPreemption.storeName` | Optional namespace store. |

## Relationships

```text
ClusterCheckpointStore(default) ◄──── ContainerCheckpoint.spec.storeName == ""
CheckpointStore (same ns) ◄────────── ContainerCheckpoint.spec.storeName
Secret (same ns as store) ◄────────── CheckpointStore.spec.credentialsSecretRef
Pod (same ns, by UID) ◄────────────── ContainerCheckpoint.spec.source.pod
ContainerCheckpoint ◄──────────────── Pod.spec.containers[].restoreFrom   (same ns, or ns ∈ sharedWith and not Forensic)
Job ──owns──► ContainerCheckpoint (Migration, created by the preemption hook)
```

Node authorizer edges mirror these: `secret → store → checkpoint → node` (assigned, non-terminal) and `secret → store → checkpoint → pod → node` (entitled restore).

## Node-local state (kubelet)

| Path under the kubelet root dir | Mode | Lifetime |
|---|---|---|
| `checkpoints/api/<checkpoint-uid>/` | 0700 root | Created before capture; removed after upload, on any failure, and on kubelet start if left over. |
| `checkpoints/cache/sha256/<hex>` | 0700 dir, 0600 files | Bounded by `containerCheckpoint.cacheMaxBytes`; LRU; entries verified by digest when written. |

The existing `checkpoints/` files written by the node endpoint are not touched.

## Configuration

| Component | Setting | Default |
|---|---|---|
| all three | feature gate `ContainerCheckpointAPI` | off |
| kube-apiserver | `--runtime-config=checkpoint.k8s.io/v1alpha1` | off |
| kube-apiserver | `--container-checkpoint-max-concurrent-downloads` | 5 |
| kube-apiserver, kube-controller-manager | `--container-checkpoint-store-allowed-cidrs`, `--container-checkpoint-store-denied-cidrs` | empty |
| kube-controller-manager | `--container-checkpoint-store-probe-interval` | 60s |
| kube-controller-manager | `--container-checkpoint-default-ttl` | 168h |
| kube-controller-manager | `--container-checkpoint-default-forensic-retention` | 2160h |
| kube-controller-manager | `--container-checkpoint-max-archive-bytes` (imports) | 64Gi |
| kubelet (`KubeletConfiguration.containerCheckpoint`) | `maxArchiveBytes` | 64Gi |
| kubelet | `maxConcurrentCaptures` | 1 |
| kubelet | `cacheMaxBytes` | 10Gi |
| per namespace | `ResourceQuota` `count/containercheckpoints.checkpoint.k8s.io` | unset |
