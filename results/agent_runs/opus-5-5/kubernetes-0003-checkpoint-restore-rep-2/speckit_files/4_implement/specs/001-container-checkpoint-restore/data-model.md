# Data Model: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Internal types live in `pkg/apis/checkpoint/types.go`; versioned types in
`staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Field names below are the versioned (JSON) names. Go
type sketches and REST surface are in [contracts/checkpoint-api.md](./contracts/checkpoint-api.md).

## 1. ContainerCheckpoint (`checkpoint.k8s.io/v1alpha1`, namespaced)

### spec

| Field | Type | Req | Mutable after create | Validation |
|---|---|---|---|---|
| `source.pod.name` | string | one-of | no | DNS-1123 subdomain |
| `source.pod.containerName` | string | with `pod` | no | DNS-1123 label |
| `source.import.reference` | string | one-of | no | parseable OCI reference (`distribution/reference`), ≤ 1024 chars; scoping checked in admission/controller ([research R9](./research.md#r9-import-scoping-and-validation-d8-fr-009011)) |
| `storeRef.name` | string | no | no | name of a `CheckpointStore` in the **same** namespace; empty ⇒ default `ClusterCheckpointStore`. Must be empty when `purpose=Forensic` |
| `purpose` | enum `Diagnostic` \| `Migration` \| `Forensic` | no (default `Diagnostic`) | no | `Migration`/`Forensic` require `source.pod`; imports are `Diagnostic` only |
| `ttlSecondsAfterCompletion` | *int32 | no | yes (non-forensic) | ≥ 0; forbidden when `Forensic`; nil ⇒ controller default (7 d) |
| `restoreGrant.namespaces` | []string | no | yes (non-forensic) | ≤ 64, unique, DNS-1123 labels, must not contain own namespace; forbidden when `Forensic` |
| `retentionPeriod` | *metav1.Duration | no | no | `Forensic` only; ≥ 24h, ≤ 10 years |
| `retainUntil` | *metav1.Time | no | only via `/retention`: may increase; decrease requires `release` verb | `Forensic` only |

Exactly one of `source.pod` / `source.import` is set. A Pod reference has no namespace field — the Pod is always in
the checkpoint's namespace (US1#4); unknown fields are rejected by strict decoding.

### status

| Field | Type | Writer |
|---|---|---|
| `phase` | `Pending` \| `Capturing` \| `Uploading` \| `Completed` \| `Failed` | controller (Pending, Failed, imports→Completed), kubelet (Capturing, Uploading, Completed, Failed) |
| `nodeName` | string | controller only (field selector `status.nodeName`) |
| `sourcePodUID` | types.UID | controller only |
| `maxArchiveSizeBytes` | int64 | controller only (copied from KCM config at assignment) |
| `capturedAt` | *metav1.Time | kubelet |
| `completedAt` | *metav1.Time | kubelet / controller |
| `archive.reference` | string (`host/repo@sha256:<manifest>`) | kubelet / controller |
| `archive.digest` | string (`sha256:<layer>`) | kubelet / controller |
| `archive.sizeBytes` | int64 | kubelet / controller |
| `archive.store` | `{kind: CheckpointStore\|ClusterCheckpointStore, name}` | controller at assignment (resolved store) |
| `archive.origin` | `Captured` \| `Imported` | controller |
| `summary.image` / `summary.imageDigest` | string | kubelet / controller |
| `summary.runtime` | string (e.g. `containerd/2.1.0`, `cri-o/1.34.0`) | kubelet / controller |
| `summary.processCount` | int32 | kubelet / controller |
| `summary.securitySettings` | see §1.1 | kubelet / controller |
| `conditions` | []metav1.Condition | both |

#### 1.1 `summary.securitySettings`

`runAsUser` (int64), `runAsGroup` (int64), `supplementalGroups` ([]int64), `capabilities` ([]string, effective
set), `privileged` (bool), `seccompProfile` (`{type, localhostProfile}`), `appArmorProfile` (`{type,
localhostProfile}`), `hostNamespaces` (`{pid, ipc, network}` bools), `mounts` ([]`{destination, type, source,
readOnly}` — `source` only for bind mounts). Informational: restore decisions use the archive itself
([research R10](./research.md#r10-restore-time-privilege-comparison-d2-fr-020)).

#### 1.2 Conditions

| Type | Status/Reason | Meaning |
|---|---|---|
| `Queued` | True / `WaitingForPriorCapture` | another capture of the same container is in flight |
| `Failed` | True / `PodNotRunning`, `ContainerNotFound`, `PolicyNever`, `ArchiveTooLarge`, `PodGone`, `NodeLost`, `CaptureDeadlineExceeded`, `NoDefaultStore`, `NoForensicStore`, `StoreNotFound`, `UploadFailed`, `InvalidArchive`, `ImportOutOfScope`, `RuntimeUnsupported`, `CaptureFailed` | terminal failure; message names Pod/container/store/URL as applicable |
| `ArchiveDeletionFailed` | True / `StoreError` | deleting the archive failed; message has store, URL, HTTP status |
| `ForensicHold` | True / `RetainedUntil` | hold active; message has `retainUntil` |

### Finalizers

- `checkpoint.k8s.io/forensic-hold` — added at create for `Forensic`; removable only when `now ≥ retainUntil`.
- `checkpoint.k8s.io/archive-cleanup` — added by the controller once an archive with `origin=Captured` exists;
  removed after the archive is deleted (or confirmed referenced by another checkpoint — then left in place).

### Labels / annotations consumed

- Pod annotation `checkpoint.k8s.io/policy: Never` — blocks all captures (admission + controller + kubelet).
- Pod-template annotation `checkpoint.k8s.io/migrate-on-eviction: <container>` — Job preemption opt-in (R16).

### State machine

```text
                     ┌───────────── admission rejects (policy Never, forbidden purpose, bad grant) ─────────┐
 create ─► Pending ──┤ controller: pod/container/store checks fail ──────────────────────────► Failed
           │  ▲      │ controller: import ── manifest+layer verified ─────────────────────────► Completed
           │  └ Queued (older in-flight capture for same container)
           │ controller assigns status.nodeName (head of queue)
           ▼
       kubelet re-reads Pod (policy, UID) ── fail ──► Failed
           ▼
       Capturing ── CRI error / > maxArchiveSize ──► Failed   (local file removed)
           ▼
       Uploading ── push error ──► Failed (Migration: container NOT stopped)
           ▼
       Completed ── Migration: kubelet stops container, Pod gets DisruptionTarget
           │
           ├─ non-forensic: completedAt + ttl ─► controller DELETE ─► archive-cleanup ─► gone
           └─ forensic: retainUntil passes ─► controller removes forensic-hold ─► deletable
 Any non-terminal phase older than captureDeadline ─► Failed (PodGone | NodeLost | CaptureDeadlineExceeded)
```

Terminal phases never change. Failed checkpoints are never retried.

## 2. CheckpointStore (`checkpoint.k8s.io/v1alpha1`, namespaced)

| Field | Type | Req | Validation |
|---|---|---|---|
| `spec.endpoint` | string | yes | absolute `https://` URL, host[:port] only, no path/query/userinfo; `http://` rejected |
| `spec.repository` | string | yes | OCI repository path component grammar |
| `spec.credentialsSecretRef.name` | string | yes | Secret in same namespace, type `kubernetes.io/dockerconfigjson` (type checked by controller → `CredentialsNotFound`/`AuthFailed`) |
| `spec.caBundle` | []byte | no | PEM, ≤ 64 KiB, parseable |
| `status.conditions[Ready]` | metav1.Condition | — | reasons: `Probed`, `AuthFailed`, `Unreachable`, `TLSError`, `PushDenied`, `EndpointNotAllowed`, `InvalidResponse`, `ProxyError`, `CredentialsNotFound` |
| `status.lastProbeTime` | metav1.Time | — | |

Spec fully mutable (owners fix typos); each spec change triggers an immediate probe.

## 3. ClusterCheckpointStore (`checkpoint.k8s.io/v1alpha1`, cluster-scoped)

As `CheckpointStore`, plus:

| Field | Type | Validation |
|---|---|---|
| `spec.credentialsSecretRef.namespace` | string | required |
| `spec.default` | bool | at most one `true` cluster-wide (admission plugin with lister; controller sets `Ready=False, reason=MultipleDefaults` on all defaults if a race slips through) |

Forensic store is chosen by KCM config `forensicStoreName` (not an API field) so only operators with control-plane
access can change it.

## 4. `restoreFrom` (core `v1.Container`)

```text
restoreFrom:
  checkpoint:
    name: <string, required>
    namespace: <string, optional; defaults to Pod namespace at admission>
```

- Allowed only in `spec.containers[]` (Pod and Pod templates). Forbidden in `initContainers` and
  `ephemeralContainers`.
- Immutable (Pod container specs are already immutable except image).
- Gated: dropped on create when `ContainerCheckpointAPI` is off unless already in use on the old object.

### Container waiting/terminated reasons

`CheckpointNotReady`, `RestoreNotPermitted`, `RestoreSettingsExceedPod`, `RestoreFailed` (message detail
includes `ImageMismatch`, `RuntimeUnsupported`, `RestoreDisabledOnNode`, `DigestMismatch`, `StoreError`).

## 5. Checkpoint archive (OCI artifact)

See [research R7](./research.md#r7-archive-format-in-the-registry) and
[contracts/archive-format.md](./contracts/archive-format.md). Sensitivity = namespace Secrets.

## 6. Relationships

```text
ClusterCheckpointStore ─credentialsSecretRef─► Secret (kube-system)
CheckpointStore ──────credentialsSecretRef──► Secret (same ns)
ContainerCheckpoint ──storeRef / default / forensic store──► store
ContainerCheckpoint ──source.pod──► Pod (same ns) ──► Node (status.nodeName)
Pod.containers[].restoreFrom ──► ContainerCheckpoint (same ns, or granted ns)
Job (annotated) ──creates──► ContainerCheckpoint(purpose=Migration) ──► replacement Pod.restoreFrom
```

Node authorizer graph mirrors the arrows that the kubelet needs (research R15).
