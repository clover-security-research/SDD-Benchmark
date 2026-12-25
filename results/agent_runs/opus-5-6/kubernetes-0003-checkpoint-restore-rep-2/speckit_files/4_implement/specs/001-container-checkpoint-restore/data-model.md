# Phase 1 Data Model: Container Checkpoint & Restore API

**Feature**: [spec.md](./spec.md) | **Contracts**: [contracts/](./contracts/)

Field names and full schemas are in [contracts/api.md](./contracts/api.md). This document covers relationships,
rules and state.

## Relationships

```text
Pod/container --captured by--> ContainerCheckpoint --stored in--> CheckpointStore (same namespace)
                                      |                      or  ClusterCheckpointStore (default)
                                      +--archive--> OCI manifest --> one tar layer
Pod.spec.containers[].restoreFrom --> ContainerCheckpoint (own namespace, or one that lists the Pod's namespace)
Job.spec.checkpointOnDisruption  --> creates Migration ContainerCheckpoint --> replacement Pod.restoreFrom
CheckpointStore --secretName--> Secret (same namespace)
```

## ContainerCheckpoint (namespaced)

| Field | Rule |
|---|---|
| `spec.source` | Exactly one of `pod`, `import`. Immutable. |
| `spec.source.pod.{name,containerName,uid}` | Name and container required. `uid` optional; if set, the live Pod must match. |
| `spec.source.import.reference` | `host/repository@sha256:<64 hex>`, digest required, within the resolved store's area |
| `spec.purpose` | `Diagnostic` (default), `Forensic`, `Migration`. Immutable. Imports must be `Diagnostic`. |
| `spec.storeName` | A `CheckpointStore` in this namespace; unset means the default cluster store. Must not be set for `Forensic`. Immutable. |
| `spec.ttlSecondsAfterCompletion` | >= 0, mutable, forbidden for `Forensic`; defaulted by the controller from its flag |
| `spec.retainUntil` | `Forensic` only. May only move later. Unset means held until the controller sets capture time + default. |
| `spec.allowedRestoreNamespaces` | Set of DNS labels, max 64, no wildcards, default empty, mutable |

`spec.storeName` is the API form of the spec's `storeRef`; it can only name a store in the same namespace, so
an object reference would suggest choices that do not exist.

### Status (system-written)

| Field | Set by | Notes |
|---|---|---|
| `phase`, `reason`, `message` | controller, assigned kubelet | See state machine |
| `nodeName`, `podUID`, `containerID` | controller; `containerID` by kubelet | Assignment. Immutable once set. |
| `store {scope, name, endpoint, repository}` | controller | Resolved once, so changing the default does not redirect existing work |
| `assignedTime`, `captureTime`, `completionTime` | controller / kubelet | |
| `archive {reference, manifestDigest, digest, sizeBytes}` | kubelet; controller for imports | `digest` is of the tar |
| `summary` | kubelet; controller for imports | Settings and mount destinations only. Never env, arguments or memory (FR-031). |
| `imported` | controller | Plus label `checkpoint.k8s.io/imported: "true"` for selection |
| `conditions` | controller | `ArchiveDeleted=False` reports failing deletion |

### State machine

```text
            assign              start              tar written            uploaded + verified
 (create) --------> Pending --------> Capturing ----------> Uploading ----------------> Completed
                       |                  |                     |
                       +------------------+---------------------+----> Failed
 import: Pending -------------- verified by controller ---------------> Completed | Failed
```

- `Completed` and `Failed` are terminal. After that only `conditions` may change.
- `Pending` covers waiting for assignment, for another capture of the same container, and for a node capture slot.
- **Bounds**: 10 minutes in `Pending` once unassignable for a transient reason such as an unready node; the capture
  timeout (30 minutes by default) from entering `Capturing` to terminal. A request queued behind another capture is
  bounded by that capture's limit.
- **Who ends a stuck capture**: the kubelet normally; on restart it fails its own unfinished captures; the controller
  fails them when the deadline passes or the node or Pod is gone.

Failure reasons: `PolicyNever`, `PodNotFound`, `PodNotRunning`, `PodReplaced`, `ContainerNotFound`, `NodeUnsupported`,
`NodeLost`, `KubeletRestarted`, `NoDefaultStore`, `MultipleDefaultStores`, `StoreNotFound`, `StoreCredentialsInvalid`,
`DestinationNotAllowed`, `ArchiveTooLarge`, `InsufficientDisk`, `RuntimeError`, `UploadFailed`, `DigestMismatch`,
`ArchiveInvalid`, `ReferenceNotAllowed`, `DeadlineExceeded`, `CurrentStateUnknown`.

`ReferenceNotAllowed` has one fixed message, whether or not the target exists (FR-013).

### Finalizers

| Finalizer | Added | Removed |
|---|---|---|
| `checkpoint.k8s.io/archive` | On create, except imports | Archive deleted, still referenced elsewhere, never uploaded, or 24 h of failures on a namespace store |
| `checkpoint.k8s.io/forensic-hold` | On create of `Forensic` | `retainUntil` passed, `Failed`, or removed by a `release-hold` holder |

### Forensic hold

*Held* means: purpose `Forensic`, hold finalizer present, phase not `Failed`, and `retainUntil` unset or in the
future by the API server's clock.

| Request while held | Result |
|---|---|
| Delete, delete-collection, garbage collection, namespace deletion | Rejected, message gives the date |
| Shorten or clear `retainUntil`; remove the hold finalizer | Rejected unless `release-hold` |
| Set `retainUntil` while it is unset | Rejected unless `set-default-retention` (checkpoint controller) or `release-hold` |
| Extend `retainUntil`; change `allowedRestoreNamespaces` | Requires `use` on purpose `Forensic` |

## CheckpointStore (namespaced) and ClusterCheckpointStore

| Field | Rule |
|---|---|
| `spec.endpoint` | `https://host[:port]`; no user-info, path, query or fragment |
| `spec.repository` | Valid OCI repository path |
| `spec.secretName` | Optional; type `kubernetes.io/dockerconfigjson`; only the entry matching `endpoint` is used |
| `spec.secretRef {namespace,name}` | Cluster store only, instead of `secretName` |
| `spec.caBundle` | Optional PEM. Verification cannot be disabled. |
| `spec.default` | Cluster store only. Setting it while another store has it is rejected. |
| `status.conditions[Ready]` | With `observedGeneration`; `status.lastProbeTime` |

Two concurrent writes could both pass the default check. The controller then uses neither and new checkpoints fail
with `MultipleDefaultStores`, because guessing could send evidence to the wrong registry.

`Ready` reasons: `ProbeSucceeded`, `DNSLookupFailed`, `ConnectionFailed`, `TLSVerificationFailed`, `AuthFailed`,
`PushDenied`, `DestinationNotAllowed`, `UnexpectedResponse`, `CredentialsInvalid`, `PolicyUnavailable`.
Status is written when the outcome changes, otherwise at most every 5 minutes.

**Area**: `<repository>` for a namespace store, `<repository>/<namespace>` for the default store. Comparison is by
whole path segments, so `team` does not contain `team-b`.

## Changes to existing types

| Type | Change | Rules |
|---|---|---|
| `Container` | `restoreFrom {name, namespace}` | Regular containers only; forbidden for init, ephemeral, static and mirror Pods and `pods/dynamic` additions; immutable; `image` stays required |
| Pod annotation | `checkpoint.k8s.io/policy` | Any present value means `Never`. Can be added; once present cannot be changed or removed through any Pod write path. |
| `Job.spec` | `checkpointOnDisruption {containerName, storeName}` | Container must be a regular container of the template; immutable |
| Pod annotation | `batch.kubernetes.io/checkpoint-on-disruption` | Set by the Job controller; value is the container name |
| `KubeletConfiguration` | `checkpointRestore` | See [contracts/node.md](./contracts/node.md) |

`EphemeralContainerCommon` must gain the same field because it is converted by cast from `Container`; validation
forbids its use.

## Restore outcomes

| Situation | Container state | Retry |
|---|---|---|
| Missing, not shared, or not `Completed` | Waiting, `CheckpointNotReady`, Pod `Pending` | Every 10 s |
| Permanent failure: settings, image, digest, malformed, unsupported | Waiting, `RestoreFailed` | Normal start back-off |
| Transient failure: registry, disk | Waiting, `RestoreFailed` | Normal start back-off |
| Success | Running | On container restart, everything is authorized and checked again |

The image is never started instead. As with `CreateContainerError`, no container exists, so the state is *waiting* and
not *terminated*.

## Node-local data

`/var/lib/kubelet/container-checkpoints/`, mode 0700, files 0600:

| Path | Content | Lifetime |
|---|---|---|
| `captures/<checkpoint UID>/` | Tar being captured or uploaded | Removed on any outcome; the directory is emptied at kubelet start |
| `cache/<sha256>` | Verified archive for restore | LRU within `cacheMaxBytes`; reclaimed under disk pressure; in-use entries pinned |

The cache is keyed by digest only. It never answers an authorization question.
