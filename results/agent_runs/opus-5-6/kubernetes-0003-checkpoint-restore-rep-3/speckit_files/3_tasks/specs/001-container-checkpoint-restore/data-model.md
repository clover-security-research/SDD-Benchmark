# Data Model: Container Checkpoint & Restore API

Group `checkpoint.k8s.io`, version `v1alpha1`. Conventions follow the existing API types: pointers for optional scalars, declarative validation tags where available, hand-written validation in `pkg/apis/checkpoint/validation` for the rest.

## ContainerCheckpoint (namespaced)

### spec

Immutable after creation except the fields marked *mutable*.

| Field | Type | Rules |
|---|---|---|
| `source` | union | Exactly one of `pod`, `import` |
| `source.pod.podName` | string | Required. Same namespace by construction |
| `source.pod.containerName` | string | Required. Regular, init or ephemeral container |
| `source.import.reference` | string | Required. Must be `host/repo@sha256:…`; no digest is rejected |
| `purpose` | enum | `Diagnostic` (default), `Forensic`, `Migration`. Imports allow only `Diagnostic` |
| `storeRef.name` | string | Optional; a `CheckpointStore` in the same namespace. Absent means the default cluster store. Forbidden for `Forensic` |
| `ttlSecondsAfterCompletion` | *int64 | *Mutable*. ≥ 0. Forbidden for `Forensic`. Unset: controller default (7 days) |
| `retainUntil` | *Time | *Mutable, later only*, needs `forensic`. Only for `Forensic`. In the future, at most 10 years ahead. Unset: controller sets capture time + 90 days |
| `allowedRestoreNamespaces` | []string (set) | *Mutable*. Max 64, DNS labels, no wildcard. Own namespace is always allowed |

### status

Written only by the controller and the assigned kubelet.

| Field | Written by | Meaning |
|---|---|---|
| `phase` | both | `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed` |
| `reason`, `message` | both | Failure or waiting reason; message ≤ 1 KiB |
| `nodeName`, `podUID` | controller | Assignment; set once, never changed. `nodeName` is selectable |
| `store` | controller | Resolved store: kind, name, UID. Set once |
| `destination` | controller | Repository to push to. Set once |
| `lastHeartbeatTime` | kubelet | Liveness for queued and running work |
| `captureTime`, `completionTime` | kubelet; controller for imports | Capture and terminal times |
| `expirationTime` | controller | Effective TTL or hold end |
| `archive.reference` | kubelet; controller for imports | `host/repo@sha256:<manifest>` |
| `archive.digest`, `archive.sizeBytes` | same | Digest and size of the archive file itself |
| `summary` | same | Optional: runtime name and version, container image and image digests, architecture, memory and rootfs-diff bytes |
| `conditions` | controller | `ArchiveDeleted`, `HoldActive` |

### Failure and waiting reasons

`PolicyNever`, `PodNotFound`, `PodNotRunning`, `PodReplaced`, `ContainerNotFound`, `ContainerNotRunning`, `NoDefaultStore`, `StoreNotFound`, `StoreNotReady`, `NodeNotSupported`, `NodeUnresponsive`, `KubeletRestarted`, `InsufficientDisk`, `ArchiveTooLarge`, `CaptureFailed`, `CaptureTimeout`, `UploadFailed`, `UploadStalled`, `PolicyUnavailable`, `Cancelled`, `InvalidReference`, `ArchiveNotFound`, `NotACheckpointArchive`, `DigestMismatch`. Waiting only: `CaptureInProgress`.

### State transitions

```text
             +------------------------ Failed <-----------+--------------+
             |                                            |              |
  create -> Pending --(kubelet starts)--> Capturing --> Uploading --> Completed
             |                                                           ^
             +--(import verified by controller)--------------------------+
```

- `Completed` and `Failed` are terminal. No status field may change afterwards except `conditions` and `expirationTime`, and only by the controller.
- Only the assigned kubelet moves a Pod-sourced checkpoint forward. The controller may move it to `Failed`.
- Status validation requires `archive`, `captureTime` (Pod source) and `completionTime` when the phase is `Completed`.

### Finalizers

| Finalizer | Set on | Removed |
|---|---|---|
| `checkpoint.k8s.io/archive-protection` | Pod-sourced, at creation | By the controller after the archive is deleted or none exists |
| `checkpoint.k8s.io/forensic-hold` | `Forensic`, at creation | Only with the `release-hold` verb, and only when `Failed` without an archive, or `now ≥ retainUntil` |

On a held checkpoint both finalizers are protected. The time rule applies to every caller.

## CheckpointStore (namespaced)

| Field | Rules |
|---|---|
| `spec.endpoint` | Required, immutable. `host[:port]`, no scheme (HTTPS implied), path or user info |
| `spec.repository` | Required, immutable. Valid OCI repository path |
| `spec.credentialsSecretRef.name` | Required. Same namespace, type `kubernetes.io/dockerconfigjson` |
| `spec.caBundle` | Optional PEM, valid certificates only, ≤ 256 KiB |
| `status.conditions` | `Ready`, `InUse` |
| `status.lastProbe` | Step, URL without query, HTTP status, time |
| `status.observedGeneration` | |

Finalizer `checkpoint.k8s.io/store-protection`. While deletion is blocked, `InUse` gives the number of dependants and up to 10 names.

## ClusterCheckpointStore (cluster-scoped)

As `CheckpointStore`, plus:

| Field | Rules |
|---|---|
| `spec.credentialsSecretRef.namespace` | Required |
| `spec.isDefault` | Mutable |
| `status.conditions[Default]` | `True` on at most one store: the effective default ([R20](./research.md#r20-default-store-election)) |

Its `InUse` message gives a count only, because names would reveal other namespaces.

### `Ready` reasons

| Reason | Cause | Suggested next step in message |
|---|---|---|
| `Ready` | All steps passed | |
| `CredentialsNotFound` | Secret missing, wrong type, or no entry for the host | Create or fix the Secret |
| `NameResolutionFailed` | DNS | Check the endpoint |
| `ConnectionFailed`, `Timeout` | TCP or TLS setup, deadline | Check firewall and registry |
| `CertificateNotTrusted` | TLS verification | Set `caBundle` |
| `AuthFailed` | 401 or token refused | Check user and password |
| `PushDenied` | 403 on upload | Grant push on the repository |
| `UnexpectedResponse` | Not a registry reply, e.g. login page | Exempt the registry API from SSO |
| `GatewayError` | 502, 503, 504 | Check the proxy in front of the registry |
| `DestinationNotAllowed` | Blocked address | Ask the operator to allow the CIDR |
| `PolicyUnavailable` | Policy ConfigMap missing | Operator problem |

## Changes to existing types

| Type | Change | Rules |
|---|---|---|
| `core/v1.Container` | `restoreFrom.checkpoint.{name, namespace}` | Regular containers only. Mirrored in `EphemeralContainerCommon`, where validation rejects it. Forbidden with the mirror Pod annotation and in static Pods. Dropped when the gate is off unless already in use |
| `core/v1.Pod` annotation `checkpoint.k8s.io/policy` | New | Any value acts as `Never`. Cannot be removed; may change only to `Never` |
| `batch/v1.JobSpec` | `disruptionCheckpoint.{containerName, storeName}` | `containerName` is required with more than one regular container. Immutable. Dropped when the gate is off unless already in use |
| `core/v1.NodeRuntimeHandlerFeatures` | `containerRestore *bool` | From CRI |
| `kubelet/config/v1beta1.KubeletConfiguration` | `containerCheckpoint` | See [configuration](./contracts/configuration-and-observability.md) |

## Relationships

```text
ContainerCheckpoint --source.pod--> Pod (bound by UID) --> Node
ContainerCheckpoint --status.store--> CheckpointStore | ClusterCheckpointStore --> Secret
ContainerCheckpoint --status.archive--> manifest --> archive blob
Pod.containers[].restoreFrom --> ContainerCheckpoint (own or permitting namespace)
Job --owns--> ContainerCheckpoint (Migration) --claimed by--> replacement Pod
```

Annotations used by the Job controller: `batch.kubernetes.io/disruption-checkpoint` on Pods (container name) and `batch.kubernetes.io/restored-checkpoint-uid` on replacement Pods; `batch.kubernetes.io/claimed-by-pod-uid` and the existing completion index key on checkpoints.
