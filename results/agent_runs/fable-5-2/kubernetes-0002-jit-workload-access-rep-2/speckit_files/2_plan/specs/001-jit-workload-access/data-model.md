# Data Model: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

API group `access.k8s.io`, version `v1alpha1`. Field names are the JSON names. "Server" means the
kube-apiserver itself, never a client.

## WorkloadAccessRequest (namespaced; short name `war`)

### spec — written by the requester only

| Field | Type | Rules |
|---|---|---|
| `requester` | `{username, uid, groups[]}` | Set by server from the authenticated caller at create; any client value is overwritten; immutable (FR-006) |
| `targets` | list of `{kind, name}` | 1–32, unique. `kind` ∈ `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node`. `name` is a valid object name. Pod and workload targets are implicitly in the request's namespace (FR-007) |
| `verbs` | set | 1–3 of `exec`, `attach`, `portforward` (FR-008). `portforward` is invalid if any target is a `Node` (FR-032) |
| `durationSeconds` | int32 | Default 3600; 60–28800. Total active period, counted from first approval (FR-028) |
| `sessionLimit` | *int32 | Optional, ≥ 1. Unset = unlimited (FR-010) |
| `reason` | string | Required, 1–1024 bytes, no control/format characters (FR-009) |
| `incidentReference` | string | Optional, ≤ 256 bytes, same character rule |
| `severity` | enum | Optional: `sev1`…`sev4` |

Create-time checks beyond field validation: gate on; namespace enrolled (FR-003); namespace policy
satisfied (FR-053); node targets only if the enrolment has a debug image and policy allows them.

Update checks: caller identity equals `spec.requester` (FR-025); request is pending or active by
the clock (FR-017); same validation and policy as create (FR-029);
`durationSeconds` ≤ policy maximum and ≤ 28800 (so no extension past 8 h from first approval);
any spec change increments `metadata.generation`.

### status — written by the server (controller-owned fields marked ◦)

| Field | Type | Notes |
|---|---|---|
| `phase` ◦ | enum | `Pending`, `Active`, `Denied`, `Lapsed`, `Revoked`, `Done`, `Expired`. Bookkeeping; decisions use the function below. `Active`, `Denied`, `Revoked`, `Done` are set by the server in the action write; `Lapsed`, `Expired` by the controller |
| `approved` | `{observedGeneration, enrollmentUID, targets[], verbs[], sessionLimit, durationSeconds}` | Snapshot accepted by the latest approval. Shrunk in the same write when the requester narrows `spec`. `enrollmentUID` pins the grant to the enrolment that existed at approval |
| `firstApprovalTime` | time | Set once |
| `expirationTime` | time | `firstApprovalTime + approved.durationSeconds` |
| `approvals` | list ≤ 32 | `{decision: Approved\|Denied, approver{username, uid}, time, generation, message}` |
| `termination` | `{reason, by{username, uid}, time, message}` | `reason` ∈ `Denied`, `Revoked`, `Done`, `Lapsed`, `Expired`. Present ⇒ final |
| `sessionsAdmitted` | int32 | Monotonic; compared with the effective limit |
| `sessions` | list ≤ 256 | See Session |
| `tokens` | list ≤ 8 | `{id, sha256, issuedAt, expirationTime}`. Never the token |
| `nodeEnvironments` ◦ | list | `{nodeName, podName, phase: Pending\|Ready\|Failed\|Removed, message}`; pods are in `kube-node-debug` |
| `escalationTime` ◦ | time | Set once for an unanswered `sev1` |
| `conditions` ◦ | list | `ChangePending`, `ChangeDenied`, `NodeEnvironmentsReady` |

The `status` subresource accepts only the ◦ fields and the closing of sessions whose API server is
gone; everything else is copied from the stored object.

### Derived values (one implementation, `pkg/workloadaccess/grant`)

```text
lapsed(now)    = approved == nil ∧ termination == nil ∧ now ≥ creationTimestamp + 24h
expiry         = min(status.expirationTime, firstApprovalTime + spec.durationSeconds)
active(now)    = approved ≠ nil ∧ termination == nil ∧ now < expiry ∧ gate on
                 ∧ current enrolment exists with UID == approved.enrollmentUID
effective      = { targets: approved.targets ∩ spec.targets,
                   verbs:   approved.verbs ∩ spec.verbs,
                   limit:   min(approved.sessionLimit, spec.sessionLimit)   (unset = ∞) }
widening       = spec ⊄ approved   (new target, new verb, longer duration, higher or removed limit)
```

### State transitions

```text
                 create
                   │
                   ▼
   ┌──────────► Pending ──deny────────────► Denied   (final)
   │ requester     │   ──completion───────► Done     (final, withdrawn)
   │ edits         │   ──24h, no decision─► Lapsed   (final)
   └───────────────┤
                approve (other human, reviewed generation, authority for every target)
                   ▼
                 Active ──revocation──────► Revoked  (final)
                   │    ──completion──────► Done     (final)
                   │    ──clock ≥ expiry──► Expired  (final)
                   │
                   ├─ requester narrows  → effective at once; approved shrinks; uncovered sessions close
                   ├─ requester widens   → ChangePending; grant unchanged
                   │      ├─ approve     → approved := spec; expiry recomputed from firstApprovalTime
                   │      └─ deny        → ChangeDenied for that generation; grant unchanged
                   └─ enrolment deleted / gate off → not active; re-enrolling does not revive it
```

Final states never leave (FR-017). Two concurrent actions are serialised by the storage
compare-and-swap; the loser is re-evaluated against the winner's result and rejected if the request
is no longer in a state that admits it.

## Session (entry in `status.sessions`)

| Field | Notes |
|---|---|
| `id` | Server-generated random identifier, unique within the request (FR-039) |
| `verb` | `exec`, `attach`, `portforward` |
| `target` | The `{kind, name}` target that covered the pod |
| `podName`, `podUID`, `container` | What was actually entered; for node targets the debug pod |
| `openedBy` | `Direct` or `GrantToken`; `tokenID` when the latter (FR-040) |
| `requester`, `approver` | Usernames/UIDs copied at admission; approver is the latest `Approved` record |
| `apiServerID` | Identity of the API server holding the stream |
| `startTime`, `endTime` | `endTime` unset while open |
| `endReason` | `ClientClosed`, `Revoked`, `Completed`, `Expired`, `ScopeNarrowed`, `Unenrolled`, `RecordingFailed`, `RecordingLimit`, `Interrupted` |
| `recording` | `{bytes, chunks, complete}` |

Created only by the session gate, before any data flows (FR-038). Entries are never removed or
edited except to set the end fields once.

## Recording (internal; not an API resource)

Chunks keyed `<namespace>/<requestUID>/<sessionID>/<sequence>`, each ≤ 256 KiB, written only by the
recorder and read only through `workloadaccessrequests/recording`. Chunk 0 is a header
(request name/UID, session ID, requester, approver, verb, target, pod, start time, opened-by).
The last chunk of a complete recording carries a trailer (end time, end reason, totals). Format in
[contracts/session-streams.md](./contracts/session-streams.md). Immutable; removed with the request
after retention.

## Grant token (not stored)

`k8s-wag-v1.<requestUID>.<tokenID>.<secret>`. Only `{id, sha256(secret), issuedAt, expirationTime}`
is kept, in `status.tokens`. `expirationTime = firstApprovalTime + 8h`. Valid only while the
request is active.

## WorkloadAccessPolicy (namespaced; name must be `default`)

| Field | Rules |
|---|---|
| `spec.sessionLimit.required` | bool; when true every request must set `sessionLimit` |
| `spec.sessionLimit.max` | *int32 ≥ 1; ceiling for `sessionLimit` |
| `spec.maxDurationSeconds` | *int32, 60–28800 |
| `spec.allowedVerbs` | optional non-empty subset of the three verbs |
| `spec.allowNodeTargets` | *bool; unset = allowed |

Only tightens (FR-053). Evaluated at create, at update and at approval (fresh read) (FR-054). Has no
effect on `status.approved` of existing requests.

## WorkloadAccessEnrollment (cluster-scoped; name = namespace name)

| Field | Rules |
|---|---|
| `spec.nodeDebugImage` | Optional image reference; empty ⇒ node targets are rejected in this namespace |
| `spec.delegatedNodes.names` | Optional set of node names, ≤ 1000 |
| `spec.delegatedNodes.selector` | Optional label selector; every key must be under `node-restriction.kubernetes.io/` |
| `spec.recording.maxBytesPerSession` | Default 4 MiB; 64 KiB–64 MiB |
| `spec.recording.maxBytesPerNamespace` | Default 64 MiB; ≤ 1 GiB; ≥ `maxBytesPerSession` |
| `spec.recording.retentionDays` | Default 30; 1–3650 |
| `status.recordingReservedBytes` | Server-maintained: bytes stored plus full-cap reservations of open sessions |

Existence = the namespace is in JIT mode (FR-002). Deleting it stops all grants there and closes
open sessions (FR-005).

## Action bodies (subresources; not stored)

| Kind | Fields |
|---|---|
| `WorkloadAccessApproval` | `spec.decision` (`Approve`\|`Deny`), `spec.requestUID`, `spec.observedGeneration`, `spec.message` (≤ 1024, same character rule) |
| `WorkloadAccessRevocation` | `spec.message` |
| `WorkloadAccessCompletion` | `spec.message` |
| `WorkloadAccessTokenRequest` | `status.token`, `status.expirationTimestamp` (response only) |

## Relationships

```text
WorkloadAccessEnrollment (cluster) ──names──► Namespace ◄── contains ── WorkloadAccessPolicy "default"
        │ delegates                                 │
        ▼                                           ▼
      Node ◄── target ── WorkloadAccessRequest ── target ──► Pod / Deployment / StatefulSet / DaemonSet / Job
                              │        │
                 status.sessions[]   status.nodeEnvironments[] ──► debug Pod in kube-node-debug
                              │
                        recording chunks (internal)
```
