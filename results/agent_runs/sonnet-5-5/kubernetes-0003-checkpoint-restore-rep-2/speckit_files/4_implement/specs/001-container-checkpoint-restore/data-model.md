# Data Model: Container Checkpoint & Restore API

Group/version: `checkpoint.k8s.io/v1alpha1`. Field-level wire contract is in [contracts/api-types.md](contracts/api-types.md). This document covers entities, validation rules and state transitions.

## ContainerCheckpoint (namespaced)

| Field | Writable by | Notes |
|---|---|---|
| `spec.source.pod.name`, `.container` | user, create only | Mutually exclusive with `source.import`. Container may be regular, init or ephemeral |
| `spec.source.import.storeRef`, `.reference` | user, create only | `reference` is a repository path + tag/digest inside the store |
| `spec.storeRef` | user, create only | Empty selects the default `ClusterCheckpointStore`. Kind is `CheckpointStore` (same namespace) or `ClusterCheckpointStore` |
| `spec.purpose` | user, create only | `Diagnostic` (default), `Migration`, `Forensic` |
| `spec.ttl` | user | Mutable. Rejected for `Forensic` (never applies). Default from controller config (7d) |
| `spec.retainUntil` | user, extend-only | Only for `Forensic`. Defaulted to capture time + 90d by the controller if unset at creation, and may be set at creation as the requested retention |
| `status.phase` | controller/kubelet | `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed` |
| `status.nodeName` | controller only | Copied from the Pod |
| `status.podUID` | controller only | Pins the capture to one Pod incarnation |
| `status.capturedAt` | kubelet | |
| `status.archive.reference`, `.digest`, `.sizeBytes`, `.owned` | controller (reference/owned), kubelet (digest/sizeBytes) | `owned=false` for imports. Reference is what nodes pull from |
| `status.summary` | kubelet / controller (import) | `image`, `runtime`, `runtimeVersion`, `processCount`, plus recorded security settings digest for restore comparison |
| `status.retainUntil` | controller | Authoritative retention date |
| `status.conditions` | controller/kubelet | `Ready`-style reasons, see below |

Finalizers: `checkpoint.k8s.io/archive` (delete archive, owned only) and `checkpoint.k8s.io/hold` (Forensic, controller-released only).

### Validation rules

- Exactly one of `source.pod` / `source.import`.
- All `spec` fields immutable after creation except `ttl` and `retainUntil` (FR-020). `retainUntil` can only increase (FR-019, enforced by admission, also by strategy as a defense).
- `purpose: Forensic` forbids `ttl`.
- Import with `storeRef` empty (default store): `reference` must start with `<namespace>/` (FR-010). Cluster stores other than default and namespaced stores in other namespaces are rejected.
- Names are DNS subdomains. Archive paths derive from UID, never name.
- `status.archive.reference` and `status.nodeName` must not change once `Completed`.

### Phase state machine

```text
          create
            │
            ▼
        Pending ──(source import: read manifest)──────────────────► Completed
            │ controller: store Ready, quota ok, policy ok,
            │ no other in-flight capture for this container
            ▼
        Capturing ──(runtime error, timeout, pod gone, over size)──► Failed
            │ kubelet: CRI checkpoint done
            ▼
        Uploading ──(push error, store not Ready)───────────────────► Failed
            │ digest + size recorded
            ▼
        Completed ──(ttl elapsed, non-forensic) / (user delete)──► deleting
                                                                   │ finalizer removes owned archive,
                                                                   │ retried; failure visible in conditions
                                                                   ▼
                                                                  gone
Pending ──(PolicyNever, Pod not Running, container missing, store not Ready)──► Failed
```

- `Failed` and `Completed` are terminal.
- `PolicyNever` is checked at `Pending → Capturing` and again by the kubelet before the CRI call. A store that is not `Ready` fails fast with the store's own reason (Story 4 scenario 5).
- Failure reasons (non-exhaustive, each carries a specific message): `PolicyNever`, `PodNotRunning`, `PodNotFound`, `ContainerNotFound`, `StoreNotReady`, `ArchiveTooLarge`, `NamespaceQuotaExceeded`, `CaptureFailed`, `UploadFailed`, `CaptureTimeout`, `ImportNotFound`, `ImportNotACheckpoint`.
- Migration: after `Completed` upload succeeds, the kubelet stops the container (FR-003). If upload fails, the container is left running.

### Retention and deletion

- Non-forensic: controller deletes at `completionTime + ttl`.
- Forensic: `status.retainUntil` ≥ requested. The `hold` finalizer is removed only by the controller after the date. After release the object deletes normally, and the `archive` finalizer removes the archive.

## CheckpointStore (namespaced) and ClusterCheckpointStore (cluster-scoped)

| Field | Notes |
|---|---|
| `spec.endpoint` | `https://host[:port]`, scheme validated. Endpoint policy applied at probe/dial time |
| `spec.repository` | Registry repository prefix |
| `spec.credentialsRef` | Secret name (namespaced store: same namespace; cluster store: namespace given explicitly) of type `kubernetes.io/dockerconfigjson`. Optional |
| `spec.caBundle` | PEM, optional |
| `spec.default` | Cluster store only. Exactly one `true` (enforced in create/update validation using a lookup in the strategy's PrepareForCreate-time admission check) |
| `status.conditions[Ready]` | Reasons: `Ready`, `AuthFailed`, `Unreachable`, `CertificateUntrusted`, `PushDenied`, `EndpointNotAllowed`, `ProbeError` |
| `status.lastProbeTime` | |
| `status.observedGeneration` | Probe after every spec change |

Validation: `ClusterCheckpointStore` create/update restricted to cluster operators by RBAC (no aggregation to admin). Messages for failures list each URL, status code and first 1024 bytes of body, with `Authorization`, tokens and credentials scrubbed. Refused destinations add only class + host.

## Container.restoreFrom (core/v1 `Container`)

| Field | Notes |
|---|---|
| `restoreFrom.name` | Required, a `ContainerCheckpoint` name |
| `restoreFrom.namespace` | Optional, defaults to the Pod's namespace |

- Valid for regular and init containers; rejected on ephemeral containers (no restart path). Setting `command`/`args` together with `restoreFrom` is a validation error, since the archive replaces the entrypoint.
- Immutable after Pod creation. Dropped on create/update when the gate is off unless already present (drop-disabled-fields).
- Cross-namespace form is authorized at admission (contracts/admission-rbac.md).

## Other entities

- **Archive**: runtime's tar, pushed as an OCI artifact (layout in contracts/oci-layout.md). Not an API object.
- **Checkpoint policy**: Pod/template annotation `checkpoint.k8s.io/policy: Never`. Read live by controller and kubelet.
- **Roles**: `checkpoint-responder` (ClusterRole), plus aggregated rules on `view`, `edit`, `admin`. Controller and kubelet identities are described in contracts/admission-rbac.md.
