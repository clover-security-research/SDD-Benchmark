# Data Model: Just-in-Time Workload Access

Group `access.k8s.io/v1alpha1`. Field names below are the plan; exact JSON tags follow API conventions at implementation time.

## WorkloadAccessRequest (namespaced)

### spec (requester-writable)

| Field | Type | Rules |
|---|---|---|
| `targets[]` | `{kind, name}` | 1–20 entries. `kind` ∈ Pod, Deployment, StatefulSet, DaemonSet, Job, Node. Node must exist at filing (FR-002, edge cases); other kinds may not exist yet. No cross-namespace targets. |
| `verbs[]` | enum Exec, Attach, PortForward | At least one. If any target is a Node, only Exec and Attach (FR-021, Story 5 scenario 3). |
| `duration` | duration | Default 1h. Must satisfy policy `maxDuration` and the 8h total cap. |
| `maxSessions` | *int | Optional, ≥ 1. Required when policy says so (FR-005, Story 4 scenario 2). |
| `reason` | string | Required, 1–1024 chars. |
| `incident` | string | Optional. |
| `severity` | enum Sev1–Sev4 | Optional. Sev1 enables escalation. |

### status (written only by system paths)

| Field | Meaning |
|---|---|
| `requester` | `{username, uid, groups}`, set on create from the authenticated user. Immutable (FR-001). |
| `phase` | `Pending`, `Active`, `Denied`, `Expired`, `Revoked`, `Completed`. |
| `approval` | `{approver{username,uid}, time, specHash, approvedDuration}`. |
| `pendingExpansion` | Proposed spec delta `{addTargets, addVerbs, newDuration, newMaxSessions, specHash, proposedAt}`; not usable until approved. |
| `expansions[]` | Approved expansions `{approver, time, diff}`. |
| `denial` | `{denier, time, reason}`. |
| `activeFrom`, `activeUntil`, `maxEnd` | Window. `maxEnd` = first approval + 8h. |
| `endedAt`, `endReason` | Set on terminal transition. |
| `sessionsAdmitted` | Counter reserved by CAS at admission (FR-018). |
| `sessions[]` | Ledger `{index, id, user, verb, target{pod,container,node}, startTime, endTime, bytes, recordingChunks}`; appended off the stream path. |
| `nodeDebug[]` | `{node, podName}` for node targets. |
| `conditions[]` | Standard conditions (`Approved`, `Active`, `Escalated`, `RecordingHealthy`). |

### Validation and invariants

1. `status.requester` is set at create and never changes; user-supplied values are overwritten (FR-001).
2. Only the `approval` subresource may set `approval`, `denial`, `expansions`, `phase` to Active or Denied. Approver UID ≠ requester UID; approver is a human identity; `specHash` must equal the hash of the current spec (FR-008, FR-010, FR-011).
3. Increase detection in `PrepareForUpdate`: added target, added verb, longer duration, higher `maxSessions` (or removal of the limit) go to `pendingExpansion` and leave the approved view untouched. Reductions apply at once (FR-013).
4. `sessionsAdmitted` only increases, and never exceeds `maxSessions` of the approved view (FR-018).
5. Terminal phases (`Denied`, `Expired`, `Revoked`, `Completed`) are final. Spec is frozen.
6. `activeUntil` ≤ `maxEnd`; `maxEnd - firstApproval` ≤ 8h (FR-003).
7. Delete: refused for the requester; only retention or an authorised operator removes (FR-025).
8. Effective approved view = spec fields minus `pendingExpansion`; the authorizer and gate use only this view.

### State transitions

```text
Pending --approve(different human)--> Active
Pending --deny--------------------> Denied
Active  --time >= activeUntil-----> Expired
Active  --requester done----------> Completed
Active  --approver revoke---------> Revoked
Active  --expansion proposed------> Active (pendingExpansion set)
Active  --expansion approved------> Active (view widened, window recomputed)
```

Concurrent approve and revoke resolve through resourceVersion conflicts: the later writer re-reads and a revoked request stays revoked.

## WorkloadAccessPolicy (namespaced, name `default`)

| Field | Rules |
|---|---|
| `maxDuration` | ≤ 8h, default 8h. |
| `allowedVerbs[]` | Subset of the three verbs. |
| `allowNodeTargets` | Default true (FR-021). |
| `requireSessionLimit` | Default false. |
| `maxSessions` | Optional upper bound. |

Write permission is operator-only (R10). Validation rejects any value looser than the platform maximum (FR-033).

## WorkloadAccessRecordingChunk (internal)

| Field | Meaning |
|---|---|
| `requestUID`, `sessionID`, `seq` | Key. Unique per session, so sessions never collide (FR-026). |
| `data` | gzip-compressed JSON lines, ≤ 256 KiB. |
| `final` | Marks last chunk of a session. |
| ownerReference | The request, so deletion cascades (FR-025). |

Not served by REST. Read via `workloadaccessrequests/recording` (verb `get`, separate resource name from the request).

## Session (embedded in status.sessions)

Index is the ledger ordinal assigned when the entry is appended. `id` is the collision-free identifier used for chunks, allocated at admission.

## Namespace label

`access.k8s.io/mode=jit`. Mutations require cluster-scope permission (FR-034).

## Credential (not stored)

Signed JWT; claims in [contracts/credential.md](contracts/credential.md). Validity is always determined by the live request.

## Node debug pod (not a new type)

Standard `Pod` in the request namespace labelled `access.k8s.io/request`, owned by the request, pinned to the node, created only by the controller identity.
