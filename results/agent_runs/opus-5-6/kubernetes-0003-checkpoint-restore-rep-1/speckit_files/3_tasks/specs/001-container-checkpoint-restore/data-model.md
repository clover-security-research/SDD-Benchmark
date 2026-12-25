# Data Model: Container Checkpoint & Restore API

Decisions are explained in [research.md](./research.md). Permissions and reasons are in [contracts/api.md](./contracts/api.md).

## ContainerCheckpoint (`checkpoint.k8s.io/v1alpha1`, namespaced)

### Spec

Immutable unless noted.

| Field | Type | Rules |
|---|---|---|
| `source` | union | Exactly one of `pod`, `import` |
| `source.pod.name` | string | Required. Pod in the same namespace |
| `source.pod.uid` | UID | Optional precondition |
| `source.pod.containerName` | string | Required. Regular, init or ephemeral container |
| `source.import.reference` | string | Required. `host[:port]/repository@sha256:<hex>`; tags rejected |
| `purpose` | enum | `Diagnostic` (default), `Migration`, `Forensic`. Must be unset for imports |
| `storeName` | string | Optional `CheckpointStore` in the same namespace. Empty means the cluster default. Forbidden for `Forensic` |
| `allowedNamespaces` | set of string, max 64 | **Mutable.** Exact namespace names, no wildcards. Default empty. Forbidden for `Forensic` |
| `ttlSecondsAfterCompletion` | int64 >= 0 | **Mutable.** Defaulted at creation (7 days). Forbidden for `Forensic` |
| `retentionSeconds` | int64, 1 to 100 years | `Forensic` only. Defaulted to 90 days when both retention fields are unset |
| `retainUntil` | Time | `Forensic` only. Settable at creation; afterwards **only later dates, only through `/hold`** |

### Status

Written only by the controller and the assigned node.

| Field | Writer | Notes |
|---|---|---|
| `phase` | both | See transitions |
| `reason`, `message` | both | Message at most 1 KiB, sanitised |
| `origin` | controller | `Captured` or `Imported` |
| `podUID` | controller | Set at acceptance, before queueing |
| `nodeName` | controller | Set at assignment. Selectable field |
| `store` | controller | Resolved `{kind, name, endpoint, repository}` |
| `captureDeadline`, `maxArchiveBytes` | controller | Limits the node must follow |
| `captureTime` | node | |
| `archive.digest`, `archive.size` | node or controller | The tar layer; equals the downloaded file |
| `archive.manifestDigest` | node or controller | Written before the manifest is pushed |
| `summary` | node or controller | Image, image ID and digests, runtime name and version, recorded settings. No arguments, no environment. Strings at most 256 bytes |
| `completionTime` | both | Starts the lifetime |
| `holdRelease` | API server | `{time, reason}`; set only by `/release` |
| `conditions` | controller | `StoreAvailable`, `ArchiveDeleted` |

### Phases

```text
Pending ──> Capturing ──> Uploading ──> Completed
   │            │             │
   ├────────────┴─────────────┴──> Failed
   └──> Completed                  (imports only)
```

- `Completed` and `Failed` are terminal; the registry rejects any transition out and any backward step.
- `Pending` covers acceptance, waiting for another capture of the same container, and waiting for the node.
- Time in the queue does not count towards the deadline. The controller fails the checkpoint two minutes after `captureDeadline`, to allow for clock skew. The kubelet cancels its own work at the deadline.
- `Migration` reaches `Completed` only after the container has stopped.

### Hold

```text
holdEnd = max(captureTime + retentionSeconds, retainUntil)

active  = purpose == Forensic
          and holdRelease unset
          and phase != Failed
          and (phase != Completed or now < holdEnd)
```

A forensic checkpoint has no automatic deletion. After the hold it is deleted when someone deletes it.

### Finalizer

`checkpoint.k8s.io/archive-protection`, added by the API server at creation for captures. The controller removes it when the archive is gone, when another object still refers to the archive, or one hour after deletion was requested if the store keeps failing. While a hold is active it cannot be removed by anyone.

## CheckpointStore (namespaced)

| Field | Rules |
|---|---|
| `spec.endpoint` | Required, immutable. `https://host[:port]` only: no user info, path, query or fragment |
| `spec.repository` | Required, immutable. OCI repository name |
| `spec.credentialSecretName` | Required, mutable. Secret of type `kubernetes.io/dockerconfigjson` in the same namespace |
| `spec.caBundle` | Optional, mutable. PEM certificates, at most 256 KiB |
| `status.conditions` | `Ready` |
| `status.lastProbeTime` | Updated when the outcome changes, otherwise at most every 10 minutes, to limit writes |
| `status.observedGeneration` | |

## ClusterCheckpointStore (cluster-scoped)

As `CheckpointStore`, with these differences:

| Field | Rules |
|---|---|
| `spec.default` | Mutable. At most one `true` |
| `spec.credentialSecretRef` | `{namespace, name}`. Pull and delete rights; used only by the control plane |
| `spec.repository` | A prefix. Archives go to `<repository>/<checkpoint namespace>`. Limited so that the full name stays within 255 characters |
| `status.conditions` | `Ready`, `PushVerified`, `DefaultConflict` |

## CheckpointDestinationReview (create-only, not stored)

| Field | Notes |
|---|---|
| `spec.address`, `spec.port` | The resolved IP address about to be connected to |
| `spec.host` | Host name of the hop |
| `spec.clusterStoreName` | Set only for a cluster store's own endpoint |
| `status.allowed` | Default false |
| `status.reason` | `Allowed` or `EndpointNotAllowed`; no detail about which rule matched |

## Additions to existing types

| Type | Field | Rules |
|---|---|---|
| `core/v1 Container` | `restoreFrom: {namespace?, name}` | Regular containers only. Rejected on init and ephemeral containers, containers added through `pods/dynamic`, static and mirror Pods, and Windows Pods. Immutable on Pods. Namespace defaults to the Pod's when resolved; not written back |
| `core/v1 Pod` annotation | `checkpoint.k8s.io/policy` | Presence means `Never`. May be added, not changed or removed |
| `core/v1 Pod` annotation | `checkpoint.k8s.io/on-preemption: <container>` | Set by the Job controller. Only affects how the Pod uses its own grace period |
| `batch/v1 JobSpec` | `preemptionCheckpoint: {containerName}` | Immutable. Must name a regular container; requires `podReplacementPolicy: Failed` |

`restoreFrom` and `preemptionCheckpoint` are dropped on write when the gate is off, unless the old object already uses them.

## Node-local state

Root: `/var/lib/kubelet/container-checkpoints`, mode 0700; files 0600. The existing `/var/lib/kubelet/checkpoints` is never read or changed.

| Path | Content | Cleanup |
|---|---|---|
| `captures/<checkpoint UID>/` | Archive being captured or uploaded | On any terminal outcome; everything at kubelet start |
| `cache/sha256/<digest>` | Verified archives | Least recently used beyond the size limit; when the checkpoint is gone or unreadable; after one idle hour. Entries used by a running restore are kept |
| `state` | Migrated containers that must not restart | When the Pod is gone |

## Relationships

```text
Pod.container --restoreFrom--> ContainerCheckpoint --store--> CheckpointStore --> Secret
Job --owns--> ContainerCheckpoint (Migration)                 ClusterCheckpointStore --> Secret
ContainerCheckpoint --(endpoint, repository, manifestDigest)--> Archive
```

Several checkpoints can refer to one archive: one capture and any number of imports.
