# Data Model: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

API group `checkpoint.k8s.io/v1alpha1` unless noted. Field names follow Kubernetes API conventions (camelCase JSON,
`+optional`/`+required` markers, `metav1.Condition` for conditions). The Go type sketch is in
[contracts/checkpoint-v1alpha1-types.md](./contracts/checkpoint-v1alpha1-types.md); this document defines meaning,
validation and lifecycle.

## Entity overview

```text
             ┌──────────────────────┐   credentialsSecretRef   ┌────────┐
             │ CheckpointStore (ns) │─────────────────────────►│ Secret │ (same namespace)
             └──────────▲───────────┘                          └────────┘
                        │ spec.storeRef (kind=CheckpointStore)
┌───────────────────────┴──────────────┐ spec.source.pod     ┌─────┐
│ ContainerCheckpoint (ns)             │────────────────────►│ Pod │ (same namespace)
│  status.nodeName ─► Node             │                     └─────┘
│  status.archive  ─► OCI artifact     │
└───────────────▲──────────┬───────────┘
                │          │ spec.storeRef (kind=ClusterCheckpointStore; default or forensic only)
                │          ▼
                │   ┌──────────────────────────────┐   credentialsSecretRef (ns/name)  ┌────────┐
                │   │ ClusterCheckpointStore (cl.) │──────────────────────────────────►│ Secret │ (operator ns)
                │   └──────────────────────────────┘                                    └────────┘
                │ checkpointNames / checkpointSelector
     ┌──────────┴──────────────┐        consumerNamespaces
     │ CheckpointShare (src ns)│───────────────────────────► Namespace(s)
     └─────────────────────────┘
                ▲
                │ (authorizes cross-namespace reference)
     Pod (consumer ns).spec.containers[*].restoreFrom ──► ContainerCheckpoint
```

---

## 1. ContainerCheckpoint (namespaced)

One captured or imported container state. Short name `ckpt`. Lives in the namespace of the captured Pod (captures)
or the importing namespace (imports).

### Spec

| Field | Type | Req. | Mutability | Meaning / validation |
|---|---|---|---|---|
| `purpose` | enum `Diagnostic` \| `Migration` \| `Forensic` | yes | immutable | Defaults to `Diagnostic`. Authorized via `containercheckpointpurposes/<purpose>` verb `capture` (R7). |
| `source` | union, exactly one of `pod`, `import` | yes | immutable | |
| `source.pod.name` | string (DNS subdomain) | yes¹ | immutable | Pod in the same namespace. |
| `source.pod.uid` | UID | no | immutable | Set by kubectl/Job controller; if set and different from the live Pod's UID ⇒ `PodGone`. |
| `source.pod.containerName` | string (DNS label) | yes¹ | immutable | Regular, init or ephemeral container. |
| `source.import.reference` | string | yes² | immutable | Digest-pinned OCI reference (`…@sha256:<64 hex>`). Must be under the store's allowed prefix (FR-009); rejected otherwise with the prefix in the message. Not allowed with `purpose: Forensic`. |
| `storeRef` | `{kind: CheckpointStore\|ClusterCheckpointStore, name}` | no | immutable | Empty ⇒ cluster default store; if none exists, create is rejected (spec edge case). `Forensic` ⇒ must be empty or the forensic store; defaulted to the forensic store, rejected if none designated (FR-030). `ClusterCheckpointStore` names other than the default/forensic store are rejected (FR-012). |
| `ttlSecondsAfterCompletion` | int64 ≥ 0 | no | mutable (non-forensic only) | Default from controller config (7 d). Forbidden for `Forensic`. |
| `retainUntil` | `metav1.Time` | no | extend-only (forensic only) | Forbidden for non-forensic. On update: new value ≥ old value, else rejected (FR-029). |

¹ when `source.pod` is set. ² when `source.import` is set.

### Status (written by controller and assigned kubelet only)

| Field | Type | Writer | Meaning |
|---|---|---|---|
| `phase` | enum `Pending` \| `Capturing` \| `Uploading` \| `Completed` \| `Failed` | controller, kubelet | See state machine. |
| `reason` | string (CamelCase, from fixed set below) | controller, kubelet | Set when `Failed`. |
| `message` | string ≤ 4 KiB | controller, kubelet | Actionable message. |
| `nodeName` | string | controller (once) | Capture assignment. Field-selectable (`status.nodeName`). |
| `captureTime` | `metav1.Time` | kubelet | Time the runtime finished the dump. |
| `completionTime` | `metav1.Time` | kubelet / controller | Time phase became `Completed`. |
| `archive.reference` | string | kubelet / controller | `<endpoint>/<repo-path>@sha256:<manifest>` |
| `archive.digest` | string | kubelet / controller | `sha256:` of the archive tar (layer) — what `download` returns. |
| `archive.sizeBytes` | int64 | kubelet / controller | |
| `archive.origin` | enum `Captured` \| `Imported` | controller / kubelet | Drives deletion rules (FR-032). |
| `summary.image` | string | kubelet / controller | Image of the captured container. |
| `summary.runtime` / `summary.runtimeVersion` | string | kubelet / controller | From CRI `Version()` or manifest annotations. |
| `summary.architecture` | string | kubelet / controller | |
| `summary.processCount` | int32 | kubelet | Optional. |
| `retainUntil` | `metav1.Time` | controller | Forensic default deadline (capture time + configured retention). |
| `hold.active` | bool | controller | Mirrors presence of finalizer `checkpoint.k8s.io/forensic-hold`. |
| `conditions` | `[]metav1.Condition` | controller, kubelet | `Assigned`, `Captured`, `Uploaded`, `Ready`. |

### Failure reasons (fixed set)

`PolicyNever`, `PodNotRunning`, `PodGone`, `ContainerNotFound`, `RuntimeUnsupported`, `StoreNotFound`,
`StoreNotReady`, `NoDefaultStore` (only if the default store is removed after creation), `ArchiveTooLarge`,
`InsufficientNodeStorage`, `UploadFailed`, `NodeLost`, `InvalidArchive`, `DestinationNotAllowed`, `CaptureFailed`
(runtime error, message carries the cause).

### State machine

```text
                     create
                       │
                       ▼
                ┌────────────┐ controller: source/store invalid ──────────────────────────┐
                │  Pending   │ (PolicyNever, PodNotRunning, ContainerNotFound,             │
                │            │  StoreNotFound, StoreNotReady)                              │
                └─────┬──────┘                                                             │
  controller assigns  │ status.nodeName (only if no other in-flight capture for            │
  this container)     │ pod UID + container; otherwise stays Pending)                      │
                      │                                                                     │
      import: controller verifies artifact ───────────────► Completed / Failed(InvalidArchive)
                      │
                      ▼  kubelet picks up
                ┌────────────┐  kubelet: PolicyNever (re-check), RuntimeUnsupported,       │
                │ Capturing  │  InsufficientNodeStorage, ArchiveTooLarge, CaptureFailed,   │
                └─────┬──────┘  PodGone ───────────────────────────────────────────────────┤
                      ▼                                                                     │
                ┌────────────┐  UploadFailed, DestinationNotAllowed                         │
                │ Uploading  │─────────────────────────────────────────────────────────────┤
                └─────┬──────┘                                                             │
                      ▼  (Migration: kubelet stops container after this transition)        ▼
                ┌────────────┐                                                     ┌────────────┐
                │ Completed  │                                                     │   Failed   │
                └────────────┘                                                     └────────────┘
  controller: Capturing/Uploading with node NotReady / lease stale > timeout ──► Failed(NodeLost)
```

`Completed` and `Failed` are terminal. Phases never move backwards; the status strategy rejects regressions.

### Lifecycle and deletion

- **TTL (non-forensic)**: controller deletes the object `ttlSecondsAfterCompletion` after `completionTime` (also
  after `Failed`, measured from the failure time).
- **Forensic hold**: finalizer `checkpoint.k8s.io/forensic-hold` added at create by the admission plugin. Deadline =
  `max(spec.retainUntil, status.retainUntil)`. Only the `checkpoint-controller` removes the finalizer, and only after
  the deadline. DELETE while held ⇒ denied by admission (not merely deferred).
- **Archive cleanup**: finalizer `checkpoint.k8s.io/archive-cleanup` on every object with `origin: Captured`. On
  deletion the controller deletes the manifest from the store **unless** another ContainerCheckpoint (any namespace)
  has the same `archive.reference` manifest digest in the same repository, or any held forensic checkpoint does
  (informer index on `status.archive.reference`). `origin: Imported` ⇒ finalizer not added; artifact never deleted.
- **Immutability**: `spec` immutable except `ttlSecondsAfterCompletion` (non-forensic) and `retainUntil`
  (forensic, extend-only). While held, `metadata.labels` and `metadata.annotations` are immutable too.

### Indexes / selectors

- Field selectors: `status.nodeName`, `spec.purpose`, `status.phase`.
- Informer indexes (controller): by `(source pod UID, containerName)` for in-flight serialization; by archive manifest
  digest for refcounted deletion; by store reference for store-deletion checks.

---

## 2. CheckpointStore (namespaced) and ClusterCheckpointStore (cluster-scoped)

Same spec shape (`CheckpointStoreSpec`), different scope and extra cluster-only fields.

### Spec

| Field | Type | Req. | Validation |
|---|---|---|---|
| `endpoint` | string | yes | `https://host[:port]` (no path, no query, no userinfo). `http://` allowed only if `insecure: true`. Host must not be an IP literal in loopback/link-local (early, friendly rejection; the dial-time check in R6 is authoritative). |
| `repository` | string | yes | OCI repository path (`[a-z0-9]+([._-][a-z0-9]+)*(/…)*`), ≤ 255 chars. |
| `credentialsSecretRef` | `CheckpointStore`: `{name}` (same namespace); `ClusterCheckpointStore`: `{namespace, name}` | yes | Secret of type `kubernetes.io/dockerconfigjson` or `kubernetes.io/basic-auth`. |
| `caBundle` | bytes (PEM) | no | ≤ 64 KiB, must parse. |
| `insecure` | bool | no | Plain HTTP; for test registries. Rejected for `ClusterCheckpointStore` with `forensic: true`. |
| `default` | bool | no | **Cluster only.** At most one `true` across all ClusterCheckpointStores (admission plugin; second one rejected). |
| `forensic` | bool | no | **Cluster only.** At most one `true`. May be the same object as `default`. |

### Status

| Field | Type | Meaning |
|---|---|---|
| `conditions[type=Ready]` | `metav1.Condition` | `status` True/False; `reason` ∈ {`Ready`, `Unreachable`, `TLSError`, `AuthFailed`, `PushDenied`, `InvalidResponse`, `DestinationNotAllowed`}; `message` = failing URL + HTTP status + ≤ 1 KiB sanitized response excerpt (no excerpt for `DestinationNotAllowed`). `observedGeneration` set. |
| `lastProbeTime` | `metav1.Time` | Last probe attempt. |

### Probe state transitions

```text
created/changed or Secret changed or interval elapsed ─► probe (10 s timeout)
  GET /v2/ ─ dial blocked ─────────────► Ready=False DestinationNotAllowed
           ─ TLS failure ──────────────► Ready=False TLSError
           ─ network failure/timeout ──► Ready=False Unreachable
           ─ 401 + challenge ─► token exchange ─ 401/403 ─► Ready=False AuthFailed
  POST /v2/<repo>/blobs/uploads/ ─ 401/403 ─► Ready=False PushDenied
                                 ─ 202 ─► DELETE upload session ─► Ready=True Ready
  any unexpected status / malformed body ─► Ready=False InvalidResponse
```

### Deletion

- `ClusterCheckpointStore`: DELETE denied while any held forensic checkpoint references it.
- Either scope: existing checkpoints keep `status.archive.reference`; new captures ⇒ `StoreNotFound`; restores that
  need the credentials ⇒ waiting `StoreNotFound`.

---

## 3. CheckpointShare (namespaced, source namespace)

| Field | Type | Req. | Validation |
|---|---|---|---|
| `spec.checkpointNames` | `[]string` | one of | 1–256 DNS subdomain names, unique. |
| `spec.checkpointSelector` | `metav1.LabelSelector` | one of | Must be non-empty (empty selector would share everything — rejected). |
| `spec.consumerNamespaces` | `[]string` | yes | 1–64 DNS labels, unique; must not include the share's own namespace; no wildcards. |

No status. A Pod in namespace C may restore checkpoint N from namespace S iff some CheckpointShare in S matches N
(by name or labels) and lists C. Revocation affects only new restores (running containers unaffected). Forensic
checkpoints are never matched by a share (a share is not a way to move evidence).

---

## 4. ContainerRestoreSource (`core/v1` Container field `restoreFrom`)

| Field | Type | Req. | Validation |
|---|---|---|---|
| `checkpointName` | string | yes | DNS subdomain. |
| `namespace` | string | no | DNS label; empty = Pod's namespace. |

- Allowed only on `spec.containers[*]`; on `initContainers`/`ephemeralContainers` rejected with
  `restoreFrom is only supported on regular containers`.
- Dropped on create when `ContainerCheckpointAPI` is disabled; preserved on update if already set.
- Usable in Pod templates of Deployments, ReplicaSets, StatefulSets, Jobs, DaemonSets (no extra validation there).

### Container waiting/terminated reasons (kubelet)

| Reason | Kind | When |
|---|---|---|
| `CheckpointNotFound` | waiting | Referenced checkpoint does not exist. |
| `CheckpointNotShared` | waiting | Cross-namespace reference without matching share (node authorizer denies the read). |
| `CheckpointNotReady` | waiting | Checkpoint not `Completed`. |
| `StoreNotFound` | waiting | Store or its Secret gone. |
| `RestoreDisabled` | waiting | Gate disabled on the kubelet. |
| `RestoreSettingsExceedPod` | waiting (with backoff) + Event | Archive settings exceed declaration (list in message). |
| `RestoreFailed` | waiting (with backoff) + Event | Runtime restore error, digest mismatch, runtime/arch mismatch. |

None of these fall back to a cold start.

---

## 5. Checkpoint archive (OCI artifact)

| Part | Content |
|---|---|
| Manifest | OCI image manifest, one layer, annotations `io.kubernetes.cri-o.annotations.checkpoint.name`, `checkpoint.k8s.io/runtime`, `checkpoint.k8s.io/runtime-version`, `checkpoint.k8s.io/image`, `checkpoint.k8s.io/source-pod-uid`. |
| Config | OCI image config with `architecture`, `os`. |
| Layer | Runtime checkpoint tar unchanged: `checkpoint/` (CRIU images), `config.dump`, `spec.dump`, `rootfs-diff.tar`, `deleted.files`, container log, optional `stats-dump`. |

Treated as Secret-equivalent: never logged, never cached in the API server, node cache is the runtime image store.

---

## 6. Virtual authorization resource

`checkpoint.k8s.io/containercheckpointpurposes` — not served, used only in authorization checks.

| resourceName | verbs | Default holders |
|---|---|---|
| `Diagnostic` | `capture`, `download` | `edit`, `admin` (aggregated) |
| `Migration` | `capture`, `download` | `edit`, `admin`, `system:controller:job-controller`, `system:controller:checkpoint-controller` |
| `Forensic` | `capture`, `download` | `checkpoint-responder` |

---

## 7. Annotations and labels

| Key | On | Values | Meaning |
|---|---|---|---|
| `checkpoint.k8s.io/policy` | Pod | `Never` | Opt out of every capture (FR-004). Other values ignored (reserved). |
| `checkpoint.k8s.io/on-preemption` | Job | `Migrate` | Opt in to migration on preemption (R16). |
| `checkpoint.k8s.io/consumed-by` | ContainerCheckpoint (label) | Pod UID | Set by Job controller when a replacement restores from it. |
| `checkpoint.k8s.io/source-pod` | ContainerCheckpoint (label) | Pod name | Set by kubectl/Job controller for discovery. |

## 8. Configuration (FR-041)

| Setting | Component | Default |
|---|---|---|
| `--checkpoint-store-probe-interval` | kube-controller-manager | `60s` |
| `--checkpoint-default-completion-ttl` | kube-controller-manager | `168h` |
| `--checkpoint-forensic-retention` | kube-controller-manager | `2160h` (90 d) |
| `--checkpoint-node-lost-timeout` | kube-controller-manager | `5m` |
| `--checkpoint-preemption-taint-keys` | kube-controller-manager | empty |
| `containerCheckpointMaxArchiveSize` | kubelet config | `64Gi` |
| `--checkpoint-store-denied-cidrs` / `--checkpoint-store-allowed-cidrs` | kube-apiserver, kube-controller-manager; kubelet config `containerCheckpointStoreDeniedCIDRs` / `…AllowedCIDRs` | empty (loopback/link-local always denied) |
| `--checkpoint-store-max-redirects` | all three | `5` |
