# Data Model: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Plan**: [plan.md](plan.md)

Group `checkpoint.k8s.io`, version `v1alpha1`. Types live in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`;
internal types live in `pkg/apis/checkpoint/types.go`. All optional fields are pointers with `omitempty`. Validation
uses `+k8s:` declarative tags where possible and handwritten validation (`pkg/apis/checkpoint/validation`) for
cross-field rules. Admission-time rules that need other objects are marked **[admission]**.

The Go-level field listing is in [contracts/checkpoint.k8s.io-v1alpha1.md](contracts/checkpoint.k8s.io-v1alpha1.md).
This document covers semantics, validation and state.

---

## 1. ContainerCheckpoint (namespaced)

### Spec

| Field | Type | Req | Notes |
|---|---|---|---|
| `source.pod.name` | string | one-of | DNS-1123 subdomain; Pod in the same namespace. |
| `source.pod.container` | string | with pod | DNS-1123 label; regular, init or ephemeral container. |
| `source.import.reference` | string | one-of | Canonical OCI reference **with digest** (`host/repo@sha256:…`). |
| `storeRef.kind` | enum `CheckpointStore` \| `ClusterCheckpointStore` | opt | Omitted → default ClusterCheckpointStore. There is no namespace field, so cross-namespace stores cannot be expressed. |
| `storeRef.name` | string | with kind | |
| `purpose` | enum `Diagnostic` \| `Migration` \| `Forensic` | opt | Default `Diagnostic`. |
| `ttlSecondsAfterCompletion` | *int64 | opt | Non-forensic only. Default 604800 (7 d; the operator can change it in KCM config). Must be ≥ 0. Forbidden when `purpose=Forensic`. |
| `retentionSeconds` | *int64 | opt | Forensic only. Default 7776000 (90 d). Must be > 0. Forbidden otherwise. |

**Validation rules**:

1. Exactly one of `source.pod` and `source.import` (`+k8s:unionMember`).
2. `source.import` is forbidden with `purpose ∈ {Migration, Forensic}`, because import captures nothing.
3. `purpose=Forensic` ⇒ `storeRef.kind ≠ CheckpointStore` **[admission also checks the store has `forensic` or
   `default` role]**.
4. Immutable after create (FR-034), except:
   - `ttlSecondsAfterCompletion` (non-forensic, any value ≥ 0);
   - `retentionSeconds` (forensic, **increase only**) **[admission: requires `update containercheckpoints/forensic`]**.
5. **[admission]** `purpose=Forensic` on create requires `create containercheckpoints/forensic`. Creating, updating
   or deleting a non-forensic checkpoint requires the same verb on `containercheckpoints/capture`.
6. **[admission]** `storeRef` resolves to an existing store. An empty `storeRef` with no default store is rejected.
   The message names the fix.
7. **[admission]** Import reference: the host equals the store endpoint host, and the path starts with
   `<repository>/`. For the default store the prefix is `<repositoryPrefix>/<namespace>/`. The rejection message
   names the allowed prefix.

### Status (written by the controller and the assigned node only)

| Field | Type | Writer | Notes |
|---|---|---|---|
| `phase` | enum `Pending` \| `Capturing` \| `Uploading` \| `Completed` \| `Failed` | ctrl / node | See the state machine. |
| `nodeName` | string | ctrl | Set on assignment and immutable afterwards. Field-selectable (`status.nodeName`). |
| `store` | `ResolvedStoreReference{kind,name,endpoint,repository}` | ctrl | Stamped at assignment and immutable. Used for cleanup. |
| `archiveSizeLimitBytes` | *int64 | ctrl | From KCM config; the kubelet enforces it. |
| `captureTime` | *metav1.Time | node | |
| `completionTime` | *metav1.Time | node / ctrl | The TTL clock starts here. |
| `retainUntil` | *metav1.Time | ctrl | Forensic only: `captureTime + retentionSeconds`. Recomputed when retention is extended. |
| `archive.reference` | string | node / ctrl | `host/repo@sha256:<manifest>`. |
| `archive.digest` | string | node / ctrl | `sha256:<layer>` (the tar). Downloads and restores verify against this. |
| `archive.sizeBytes` | int64 | node / ctrl | |
| `archive.mediaType` | string | node / ctrl | `application/vnd.k8s.checkpoint.v1.tar`. |
| `archive.origin` | enum `Captured` \| `Imported` | node / ctrl | Drives deletion semantics (FR-035). |
| `summary.image` | string | node / ctrl | Rootfs image recorded in the archive. |
| `summary.runtime` | string | node / ctrl | e.g. `containerd 2.1.0`, `cri-o 1.38.0`. |
| `summary.processCount` | int32 | node / ctrl | |
| `conditions` | []metav1.Condition | ctrl / node | `listType=map`, `listMapKey=type`. Types: `Ready`, `Captured`, `Uploaded`, `ArchiveCleanupFailed`. |

**NodeRestriction**: a node may update `containercheckpoints/status` only when `status.nodeName == <node>`, may not
change `nodeName`, `store` or `archiveSizeLimitBytes`, and may only make forward phase transitions.

### Failure reasons

These appear in the `Ready=False` condition reason and in `CaptureFailed` events:

- Source: `PodNotRunning`, `ContainerNotFound`, `PodGone`, `NodeLost`
- Policy: `PolicyNever`
- Size: `ArchiveTooLarge`
- Store: `StoreNotReady`, `UploadFailed`, `UploadIncomplete` (migration interrupted)
- Runtime: `RuntimeError`
- Import: `ImportNotFound`, `ImportAccessDenied`, `ImportWrongMediaType`, `ImportTooLarge`, `DestinationNotAllowed`

Each message is specific. For example, `ArchiveTooLarge: archive is 71.2 GiB, limit is 64 GiB`, or a store error
with the redacted URL, HTTP status and a ≤ 1 KiB sanitized excerpt.

### State machine

```text
             create
               │
               ▼
          ┌─────────┐  policy Never / pod not running / container missing / store unresolvable
          │ Pending │──────────────────────────────────────────────────────────────► Failed
          └────┬────┘
               │ ctrl assigns nodeName (oldest pending for this pod+container)
               │                       import: ctrl reads manifest ─► Completed | Failed
               ▼
         ┌───────────┐ node re-checks policy → PolicyNever; CRI error → RuntimeError; size → ArchiveTooLarge
         │ Capturing │──────────────────────────────────────────────────────────────► Failed
         └─────┬─────┘
               ▼
         ┌───────────┐ store error → UploadFailed; node lost → NodeLost (ctrl); pod deleted → PodGone (ctrl)
         │ Uploading │──────────────────────────────────────────────────────────────► Failed
         └─────┬─────┘
               ▼   (Migration: container stopped after manifest PUT succeeds)
         ┌───────────┐
         │ Completed │── TTL elapsed (non-forensic) ─► deleted (archive deleted if origin=Captured)
         └───────────┘── retainUntil passed (forensic) ─► hold removed ─► deletable
```

`Completed` and `Failed` are terminal. In every failure path the node-local file is removed, and partial uploads are
removed by the controller.

### Finalizers

| Finalizer | Added when | Removed by |
|---|---|---|
| `checkpoint.k8s.io/archive-cleanup` | create, `source.pod` | controller, after the archive is deleted (or a 404) |
| `checkpoint.k8s.io/forensic-hold` | create, `purpose=Forensic` | controller after `retainUntil`, or `release containercheckpoints/forensic` holder |

**[admission]** A Forensic checkpoint under hold rejects the following unless the caller has
`release containercheckpoints/forensic`:

- DELETE;
- removal of the `forensic-hold` finalizer;
- a `retentionSeconds` decrease;
- any other spec change.

Status writes by the controller and the node are exempt.

---

## 2. CheckpointStore (namespaced)

| Field | Type | Req | Validation |
|---|---|---|---|
| `spec.endpoint` | string | yes | Absolute URL, scheme `https` **only** (message: "only HTTPS endpoints are accepted"), no userinfo, no path/query/fragment, host required. |
| `spec.repository` | string | yes | OCI repository path grammar (`distribution/reference` path component rules). |
| `spec.credentialsSecretRef.name` | string | yes | Secret in the same namespace. Its type is checked by the controller (`InvalidCredentialsSecret`). |
| `spec.caBundle` | []byte | opt | PEM, ≤ 64 KiB, must parse. |
| `status.conditions` | []metav1.Condition | ctrl | `Ready` with reasons `Probed`, `AuthFailed`, `TLSFailed`, `Unreachable`, `DestinationNotAllowed`, `PushDenied`, `InvalidCredentialsSecret`, `NotARegistry`. |
| `status.lastProbeTime` | *metav1.Time | ctrl | |

Message format on failure:

```text
<METHOD> <redacted-url>: HTTP <status>: <≤1 KiB sanitized body>
```

The probe time is in `lastProbeTime`.

## 3. ClusterCheckpointStore (cluster-scoped)

These are the same as CheckpointStore, except:

| Field | Notes |
|---|---|
| `spec.repositoryPrefix` | Replaces `repository`. Archives go to `<prefix>/<namespace>/<checkpoint>`. |
| `spec.credentialsSecretRef` | **Absent.** Credentials come from component configuration (research R10). |
| `spec.default` | bool. At most one store **[admission + controller `DuplicateDefault`]**. |
| `spec.forensic` | bool. At most one store. If none is set, the default store is the forensic store. |

Only cluster operators can write these: no default role grants write.

## 4. CheckpointRestoreGrant (namespaced, in the source namespace)

| Field | Type | Req | Validation |
|---|---|---|---|
| `spec.from[].namespace` | string | yes, 1..64 entries | DNS-1123 label, unique. `listType=map`, key `namespace`. |
| `spec.checkpointNames` | []string | opt, ≤ 64 | `listType=set`. Empty means all checkpoints in this namespace. |

A grant matches a reference `(sourceNS, name)` from a Pod in namespace `T` when the grant is in `sourceNS`, `T` is in
`from`, and `checkpointNames` is empty or contains `name`.

## 5. Pod container field `restoreFrom` (`core/v1`)

Added to `Container` (and so to `PodTemplateSpec`). It is **not** added to `EphemeralContainer`, because ephemeral
containers are not restorable in Alpha and validation rejects it there.

| Field | Type | Req | Notes |
|---|---|---|---|
| `restoreFrom.name` | string | yes | ContainerCheckpoint name. |
| `restoreFrom.namespace` | string | opt | Defaults to the Pod namespace at read time. It is not defaulted into the object, so templates stay portable. |

Validation and gating:

- `image` is still required.
- `restoreFrom` is immutable on Pods.
- `dropDisabledPodFields` drops the field when the gate is off and the old object did not use it.
- **[admission]** A cross-namespace reference requires a matching grant at Pod CREATE (research R3).

### Pod-side waiting and failure reasons (kubelet)

| Reason | Container state | Meaning |
|---|---|---|
| `CheckpointNotReady` | Waiting | Checkpoint missing or not yet `Completed`; retried. |
| `CheckpointAccessDenied` | Waiting | Node authorizer denied (no grant); retried. |
| `RestoreSettingsExceedPod` | Waiting (back-off) | The R7 pre-check failed. The event lists dimensions. |
| `RestoreFailed` | Waiting (back-off) | Digest mismatch, runtime error, `Unimplemented`, gate off on node. |

Events: `Restored`, `RestoreFailed`, `RestoreSettingsExceedPod`, `CheckpointAccessDenied`, `RestoreImageDiffers`.

## 6. Checkpoint archive (OCI artifact)

```text
manifest (application/vnd.oci.image.manifest.v1+json)
  artifactType: application/vnd.k8s.checkpoint.v1
  config:  application/vnd.oci.empty.v1+json
  layers:  [ application/vnd.k8s.checkpoint.v1.tar ]   ← status.archive.digest
  annotations:
    io.kubernetes.checkpoint.namespace / .name / .uid / .purpose
```

The layer is the unchanged CRI `CheckpointContainer` output. It contains `spec.dump`, `config.dump`, `checkpoint/`,
`rootfs-diff.tar` and `container.log`. `spec.dump` and `config.dump` are **untrusted input**.

## 7. Policy markers

| Marker | Object | Values |
|---|---|---|
| `checkpoint.k8s.io/policy` | Pod annotation, Namespace label | `Never` (anything else is ignored) |
| `checkpoint.k8s.io/migrate-container` | Job annotation (propagated to Pod) | container name; opts the Job into the preemption hook |
| `checkpoint.k8s.io/migration-checkpoint` | Pod annotation (set by the controller) | name of the Migration checkpoint taken from this Pod |
| `checkpoint.k8s.io/termination-notice` | Node taint key (default, configurable) | presence triggers the preemption hook |

## 8. Relationships

```text
ClusterCheckpointStore ◄──storeRef── ContainerCheckpoint ──storeRef──► CheckpointStore ──► Secret (dockerconfigjson)
                                         │  ▲                                (same namespace)
                          source.pod ────┘  │ restoreFrom (same ns, or cross-ns via CheckpointRestoreGrant in source ns)
                          (same ns)         │
                                 Pod ───────┘ ──nodeName──► Node
```

Node authorizer edges (all gated):

- **Capture**: `containercheckpoint → node` (when `status.nodeName` is set), `checkpointstore → containercheckpoint`,
  `secret → checkpointstore`, `namespace → containercheckpoint` (for the policy re-check).
- **Restore**: `containercheckpoint → pod` (only if the reference is permitted), plus the same store and Secret edges
  through that checkpoint.
