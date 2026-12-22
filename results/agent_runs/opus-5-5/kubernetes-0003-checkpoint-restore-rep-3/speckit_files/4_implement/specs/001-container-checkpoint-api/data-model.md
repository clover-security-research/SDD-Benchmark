# Data Model: Container Checkpoint & Restore API

**Group/Version**: `checkpoint.k8s.io/v1alpha1` (plus one field in `core/v1`). Field names below are the JSON names; Go types follow API conventions (pointers for optional scalars, `+optional`/`+required`, `+k8s:` declarative validation tags where the generator supports the rule, hand-written validation otherwise). Wire-level contracts are in [contracts/checkpoint-api.md](./contracts/checkpoint-api.md).

## 1. ContainerCheckpoint (namespaced)

One captured or imported container state. Lives in the namespace of the Pod it captures (or of the store it imports from).

### spec

| Field | Type | Req | Default | Rules |
|---|---|---|---|---|
| `source` | `CheckpointSource` | yes | — | exactly one of `pod`, `import` (FR-004) |
| `source.pod.name` | string | yes (if pod) | — | DNS subdomain; Pod in same namespace |
| `source.pod.container` | string | yes (if pod) | — | DNS label; resolved against containers, initContainers, ephemeralContainers at capture |
| `source.import.storeRef.name` | string | yes (if import) | — | must name a `CheckpointStore` in same namespace; default/cluster store forbidden (FR-021) |
| `source.import.reference` | string | yes (if import) | — | valid OCI reference; must be inside `<store endpoint host>/<store repository>/`; tag or digest |
| `storeRef` | `StoreReference{kind, name}` | no | empty = cluster default store | `kind` ∈ {`CheckpointStore`, `ClusterCheckpointStore`}; `CheckpointStore` must be same namespace (implied); `ClusterCheckpointStore` must be the one marked default; must be empty/default when `purpose=Forensic`; forbidden with `source.import` |
| `purpose` | enum | no | `Diagnostic` | `Diagnostic` \| `Migration` \| `Forensic`; `Migration`/`Forensic` require `source.pod` |
| `ttlSecondsAfterCompletion` | *int64 | no | nil → controller config (604800) | ≥ 0; ignored and forbidden when `purpose=Forensic` |
| `retainUntil` | *metav1.Time | Forensic only | admission: now + 90 d | required (after defaulting) iff Forensic; forbidden otherwise; update: may only increase |
| `activeDeadlineSeconds` | *int64 | no | nil (no deadline) | > 0; capture not `Completed` by creation + deadline → `Failed/CaptureDeadlineExceeded` |

**Immutability (FR-039)**: whole `spec` immutable except `ttlSecondsAfterCompletion` (non-Forensic) and `retainUntil` (Forensic, extend-only; admission additionally requires `forensic` verb). `purpose` immutable.

### status (written by controller and assigned kubelet only)

| Field | Type | Notes |
|---|---|---|
| `phase` | enum | `Pending` \| `Capturing` \| `Uploading` \| `Completed` \| `Failed` |
| `nodeName` | string | set once by controller; selectable field `status.nodeName` |
| `captureTime` | *metav1.Time | when runtime checkpoint finished |
| `completionTime` | *metav1.Time | when phase became `Completed`/`Failed`; TTL anchor |
| `archive.reference` | string | `<repo>@sha256:<manifest digest>` |
| `archive.digest` | string | `sha256:<archive layer digest>` |
| `archive.sizeBytes` | int64 | |
| `archive.imported` | bool | true for `source.import` |
| `summary.image` | string | recorded image reference |
| `summary.imageID` | string | recorded image ID/digest (used for FR-032) |
| `summary.runtime` | string | e.g. `containerd 2.1.0`, `cri-o 1.33.1` |
| `summary.processCount` | int32 | count of CRIU `core-*.img` entries |
| `conditions[]` | []metav1.Condition | types: `Ready` (true when Completed), `Failed`, `ArchiveCleanupFailed`; `reason` from the enum in §1.2 |
| `observedGeneration` | int64 | |

### 1.1 State machine

```text
            create
              │
              ▼
          ┌────────┐  policy Never / PodNotRunning / ContainerNotFound / StoreNotReady
          │Pending │──────────────────────────────────────────────────────────┐
          └───┬────┘  (wait while another capture of same container runs)     │
  kubelet     │ start                                                         │
              ▼                                                               │
          ┌─────────┐  PolicyNever (re-check) / PodGone / InsufficientNode-   │
          │Capturing│──Storage / RuntimeError / CaptureDeadlineExceeded ──────┤
          └───┬─────┘                                                         │
              ▼                                                               ▼
          ┌─────────┐  UploadFailed / ArchiveTooLarge / PodGone          ┌──────┐
          │Uploading│─────────────────────────────────────────────────►│Failed│
          └───┬─────┘                                                   └──────┘
              ▼
          ┌─────────┐
          │Completed│ ── TTL (non-forensic) / retainUntil passed (forensic) ──► deletion
          └─────────┘

import: Pending ──(controller reads manifest)──► Completed | Failed(InvalidArchive|UnknownMediaType|ArchiveTooLarge|ImportNotFound|UploadFailed)
```

Terminal phases are `Completed` and `Failed`; no transitions out of them. Phase may only move forward (validated in status strategy).

### 1.2 Failure / condition reasons (enum)

`PolicyNever`, `PodNotRunning`, `ContainerNotFound`, `PodGone`, `StoreNotReady`, `StoreNotFound`, `NoDefaultStore`, `InsufficientNodeStorage`, `ArchiveTooLarge`, `UploadFailed`, `RuntimeError`, `UnsupportedPlatform`, `CaptureDeadlineExceeded`, `InvalidArchive`, `UnknownMediaType`, `ImportNotFound`, `FeatureDisabled`. Messages always name Pod/container or reference and the next action.

### 1.3 Finalizers & labels

- `checkpoint.k8s.io/forensic-hold` — added by admission on Forensic create; removed only by the controller after `retainUntil`.
- `checkpoint.k8s.io/archive-cleanup` — added by controller to non-imported checkpoints; removed after archive deletion (or when no archive was written).
- Labels set by Job hook: `batch.kubernetes.io/job-name`, `batch.kubernetes.io/job-completion-index` (Indexed), `checkpoint.k8s.io/consumed-by=<pod UID>` once attached to a replacement.

## 2. CheckpointStore (namespaced)

| Field | Type | Req | Rules |
|---|---|---|---|
| `spec.endpoint` | string | yes | `https://host[:port]`; no path, query, userinfo, or fragment; host is DNS name or IP literal |
| `spec.repository` | string | yes | OCI repository path components (`[a-z0-9]+([._-][a-z0-9]+)*` joined by `/`), ≤ 255 chars |
| `spec.credentialsSecretRef.name` | string | yes | Secret in same namespace, type `kubernetes.io/dockerconfigjson` (checked by prober → `InvalidCredentialsSecret`) |
| `spec.caBundle` | []byte | no | PEM; ≤ 64 KiB; empty → system roots |
| `status.conditions[Ready]` | metav1.Condition | — | reason ∈ {`Ready`, `EndpointUnreachable`, `TLSError`, `AuthFailed`, `PushDenied`, `EndpointNotAllowed`, `InvalidCredentialsSecret`} (plus `DuplicateDefault` for cluster stores) |
| `status.lastProbeTime` | metav1.Time | — | |
| `status.observedGeneration` | int64 | — | |

State: `Ready=Unknown` (new) → `True`/`False` after each probe; transitions only via prober.

## 3. ClusterCheckpointStore (cluster-scoped)

Same as `CheckpointStore`, plus:

| Field | Type | Rules |
|---|---|---|
| `spec.credentialsSecretRef.namespace` | string | required; Secret used by apiserver (download) and KCM (probe, import n/a, delete) |
| `spec.default` | bool | at most one object with `true` cluster-wide. The `ContainerCheckpoint` admission plugin rejects create/update that would add a second default (lister check). Two concurrent creates can both pass the lister check, so the prober also marks every default except the oldest `Ready=False, reason=DuplicateDefault`, and default resolution ignores those |

Kubelet authenticates to the default store via its image credential provider, never via this Secret (FR-020).

## 4. CheckpointRestoreGrant (namespaced, in the source namespace)

| Field | Type | Req | Rules |
|---|---|---|---|
| `spec.from[]` | `[]GrantFrom{namespace}` | yes | 1–64 entries, valid namespace names, unique |
| `spec.checkpointNames[]` | []string | no | ≤ 256 names; empty = all **non-forensic** checkpoints; forensic checkpoints are covered only when named |

Authorization predicate `Allowed(srcNS, name, targetNS)`: exists grant in `srcNS` with `targetNS ∈ from` and (`checkpointNames` empty ∧ checkpoint not Forensic, or `name ∈ checkpointNames`). Used by admission at Pod create and by node authorizer at kubelet GET.

## 5. core/v1 additions

```text
Container.restoreFrom *ContainerRestoreSource        (+optional, +featureGate=ContainerCheckpointAPI)
ContainerRestoreSource.checkpoint *CheckpointReference (required when restoreFrom set)
CheckpointReference.name       string  required, DNS subdomain
CheckpointReference.namespace  string  optional, defaults (semantically) to Pod namespace; not defaulted on the wire
```

Validation: allowed only in `spec.containers[]`; forbidden in `initContainers`/`ephemeralContainers`. Dropped on create/update when gate off and not already used by the old object.

New container waiting reasons: `CheckpointNotReady`, `RestoreFailed`. New Pod events: `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`.

## 6. Checkpoint archive (registry artifact)

See [contracts/oci-artifact.md](./contracts/oci-artifact.md). Identity = layer digest; location = manifest reference. Contents treated as Secret-equivalent. Recorded runtime settings extracted on the node (`RecordedSettings`):

| Setting | Source in archive | "Exceeds Pod" when |
|---|---|---|
| user/group/supplementalGroups | `spec.dump` `process.user` | uid/gid differs from Pod's effective `runAsUser`/`runAsGroup` (any difference = exceed; a different identity is not "more restrictive") |
| privileged | `spec.dump` derived | archive privileged ∧ Pod not privileged |
| capabilities | `process.capabilities.{bounding,effective,permitted}` | any cap ∉ Pod effective set |
| seccomp | `linux.seccomp` | archive unconfined ∧ Pod confined, or profile differs and is not provably stricter (treated as exceed) |
| AppArmor | `process.apparmorProfile` | archive unconfined ∧ Pod confined, or different named profile |
| SELinux | `process.selinuxLabel` | type/level differ from Pod's effective label |
| noNewPrivileges | `process.noNewPrivileges` | archive false ∧ Pod true |
| readOnlyRootFilesystem | `root.readonly` | archive false ∧ Pod true |
| mounts | `mounts[]` | any non-runtime-default mount whose destination is not a volumeMount of the restoring container, or whose source is a host path not declared as a `hostPath` volume |

"Differs but not exceeding" (e.g. fewer caps in archive) → `RestoreSettingsDiffer` event.

## 7. Configuration entities

See [contracts/configuration.md](./contracts/configuration.md): `ContainerCheckpointControllerConfiguration` (KCM), admission plugin `ContainerCheckpointConfiguration`, `KubeletConfiguration.checkpointRestore`.

## 8. Relationships

```text
Pod ──(source.pod)──► ContainerCheckpoint ──(storeRef)──► CheckpointStore ──► Secret (same ns)
                              │                └──(empty)──► ClusterCheckpointStore[default] ──► Secret (operator ns)
                              ├─(status.nodeName)──► Node
                              └─(archive.reference)──► registry artifact
Pod.containers[].restoreFrom ──► ContainerCheckpoint (same ns, or other ns iff CheckpointRestoreGrant in that ns allows)
Job (annotation opt-in) ──► Pod.evictionResponders ──► Migration ContainerCheckpoint ──► replacement Pod.restoreFrom
```
