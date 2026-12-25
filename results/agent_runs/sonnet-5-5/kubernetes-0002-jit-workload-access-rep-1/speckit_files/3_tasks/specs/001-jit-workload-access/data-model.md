# Data Model: Just-in-Time Workload Access

Group/version: `access.k8s.io/v1alpha1`. All kinds are namespaced. Field names are indicative. Final shapes follow API conventions during implementation.

## WorkloadAccessRequest

### spec (the *approved* scope, after updates are reconciled; see research R9)

| Field | Type | Rules |
|-------|------|-------|
| `targets[]` | `{kind, name}` | 1–64 items. `kind` ∈ `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node`. `name` required, DNS subdomain. No duplicates. |
| `verbs[]` | enum | ⊆ {`exec`,`attach`,`portforward`}, at least 1. If a `Node` target exists, ⊆ {`exec`,`attach`} (FR-019). |
| `duration` | `metav1.Duration` | Default 1h, max 8h, min 1m (FR-003). |
| `maxSessions` | `*int32` | Optional, ≥1. Unset means unlimited. |
| `reason` | string | Required, ≤ 1024 bytes. |
| `incidentRef` | string | Optional, ≤ 256 bytes. |
| `severity` | enum | Optional `sev1`..`sev4`. |

### status

| Field | Type | Notes |
|-------|------|-------|
| `phase` | enum | `Pending`, `Active`, `Denied`, `Revoked`, `Expired`, `Unusable` (node gone). |
| `requester` | `{name, uid, groups[]}` | Set from caller on create. Immutable (FR-001). |
| `approver` | `{name, uid}` | Server-set at approval (FR-008). |
| `approvedAt`, `activeUntil` | time | `activeUntil = approvedAt + duration`, and ≤ `approvedAt + 8h` (cap is measured from the first approval). |
| `endedAt`, `retainUntil` | time | Set when the phase becomes terminal. `retainUntil` is stamped by the controller (R11). |
| `resolvedTargets[]` | `{kind, name, uid}` | Workload UIDs captured at approval for verified ownership. |
| `pendingWidening` | `*{spec, diff[], requestedAt}` | Proposed full spec. Not read by the authorizer. |
| `lastUpdateDiff` | `[]FieldDiff` | Shown by `kubectl access describe`. |
| `sessionsAdmitted` | int32 | Live count against `maxSessions`. |
| `nextSessionIndex` | int32 | Monotonic and never reused. |
| `sessions[]` | `Session` | Max 1000. |
| `recordedBytes` | int64 | Aggregated for the per-request cap. |
| `conditions[]` | `metav1.Condition` | `Approved`, `Escalated`, `Ready`, `NodeDebugPodsReady`. |

### Session (element of `status.sessions`)

`index` (int32, unique within the request), `user`, `verb`, `target` (`{namespace, pod}`), `startTime`, `endTime`, `phase` (`Admitted`, `Established`, `Ended`, `Failed`, `Terminated`), `endReason` (string, e.g. `RecordingFailed`), `recordingRef` (name prefix), `chunkCount`, `bytes`. A session in `Failed` released its slot (FR-017).

### State transitions

```
Pending --approve--> Active --expiry--> Expired
   |                    |--revoke/done--> Revoked
   |--deny--> Denied     |--node deleted--> Unusable
Pending --expiry (unanswered, spec.duration cap)--> Expired
```
- `Approved`, `Denied` and `Revoked` are terminal for approval (FR-009). Approving a non-`Pending` request is rejected, and so is approval after expiry.
- `Active → Active` via widening approval (re-approval) does not change `approvedAt`.
- A pending request with no answer expires after 24 h (platform constant). This prevents unbounded pending objects.

## WorkloadAccessPolicy

Name fixed to `default`, one per namespace.

| Field | Rules |
|-------|-------|
| `requiredMaxSessions` | `*int32`. If set, requests must set `maxSessions` ≤ it. |
| `maxDuration` | ≤ 8h. |
| `allowedVerbs[]` | ⊆ platform set. |
| `allowNodeTargets` | bool, default true. FR-020 still applies. |

Edits can only tighten against platform limits. There is no field that raises a platform limit. Validation rejects values above them.

## WorkloadAccessRecording

| Field | Notes |
|-------|-------|
| `metadata.name` | `<request>-s<index>-<seq>`. The unique name prevents overwrites (US2-2). |
| `metadata.ownerReferences` | The request (cascade on request deletion). |
| `spec.requestName`, `spec.sessionIndex`, `spec.sequence` | Ordering keys. |
| `spec.encoding` | `gzip+jsonl`. |
| `spec.data` | ≤ 256 KiB compressed. Frames `{t, ch, data}`. Port-forward frames carry only open/close, port and byte counts. |
| `spec.final` | bool, true on the last chunk. |

Immutable after create.

## Grant token (not stored)

JWT claims: `iss`, `aud=["access.k8s.io/grant"]`, `exp ≤ approvedAt+8h`, `sub` = requester, `kubernetes.io/workloadaccessrequest.{namespace,name,uid}`, optional `scope` (can only intersect). Validation always reloads live request state.

## Node debug pod

Pod `wad-<request>-<node>` in the request's namespace. Label `access.k8s.io/request=<request>`, `spec.nodeName=<node>`, owner reference to the request, `sysadmin`-equivalent spec. Created and deleted only by the controller.

## Namespace opt-in

Label `access.k8s.io/jit=required` on the Namespace.

## Relationships

```
Namespace --labels--> (opt-in)
WorkloadAccessPolicy (0..1/ns) ---validates--> WorkloadAccessRequest
WorkloadAccessRequest 1 --- * Session (embedded) 1 --- 1..* WorkloadAccessRecording (owned)
WorkloadAccessRequest 1 --- * Node debug Pod (owned, labelled)
```
