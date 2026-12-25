# Phase 1 Data Model: Just-in-Time Workload Access

Group `workloadaccess.k8s.io/v1alpha1`. Wire-level details are in [contracts/api.md](./contracts/api.md); reasons for the choices are in [research.md](./research.md).

| Kind | Scope | Written by |
|---|---|---|
| `WorkloadAccessRequest` | Namespaced | `spec`: requester. `status`: API server in-process; the controller for a few fields |
| `WorkloadAccessRecording` | Namespaced | API server in-process only |
| `WorkloadAccessPolicy` | Namespaced, singleton `default` | Namespace admin |
| `WorkloadAccessNodeDelegation` | Cluster | Cluster operator |
| `WorkloadAccessReview`, `WorkloadAccessRevocation`, `WorkloadAccessGrant` | Subresource bodies, not stored | Approver, revoker, requester |

## WorkloadAccessRequest

### spec: what the requester wants

| Field | Type | Rules |
|---|---|---|
| `targets` | list, 1–16, unique | Each has `kind` and `name`. `kind`: `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node` |
| `verbs` | set, 1–3 | `exec`, `attach`, `portforward`. No `portforward` if any target is a Node |
| `durationSeconds` | int32 | 1–28800, and at most the policy maximum. Default 3600, or the policy maximum if lower. Counted from first approval |
| `reason` | string | 1–1024 bytes, not blank, no control or bidirectional-override characters |
| `incidentRef` | string, optional | At most 256 bytes, same character rules |
| `severity` | enum, optional | `sev1`–`sev4`. Never read by authorization code |
| `maxSessions` | *int32, optional | At least 1. Absent means unlimited, subject to policy |

### status: what is true

| Field | Meaning |
|---|---|
| `requester` | `username`, `uid`, `groups`, set from the authenticated user on create; immutable |
| `phase` | `Pending`, `Active`, `Denied`, `Revoked`, `Expired`, `Lapsed` |
| `approved` | Effective scope: targets, verbs, duration, maxSessions. **The only scope authorization reads** |
| `approvedAt`, `expiresAt` | First approval; `approvedAt + approved.durationSeconds` |
| `endedAt` | When a final phase was reached; starts retention |
| `approvals[]` | Approver username and UID, time, generation, amendment ID if any |
| `pendingAmendment` | `id`, `generation`, proposed scope, `changes[]`, `proposedAt` |
| `history[]` | Append-only: `sequence`, `type`, `actor`, `time`, `changes[]` (`field`, `old`, `new`) |
| `sessions[]` | See below; at most 256 |
| `nodeEnvironments[]` | `nodeName`, `podName`, `podUID`, `phase` (`Preparing`, `Ready`, `Failed`, `Removing`, `Removed`), `reason`, `message` |
| `notifiedSequence` | Last history entry turned into events |
| `conditions[]` | `EnvironmentsReady`, `CleanupComplete` |

Controller-writable through `/status`: `nodeEnvironments`, `notifiedSequence`, `conditions`, transitions to `Expired`, `Lapsed`, or `Revoked` because JIT mode was removed, escalation history entries, and `Interrupted` for orphaned sessions. The strategy verifies each transition and restores every other field.

### Metadata rules

- No `ownerReferences` or `finalizers`.
- Only the requester may change `spec`, labels or annotations, and only while `Pending` or `Active`.
- At most 50 requester changes per request; then the requester is told to file a new one. System transitions are exempt.

### States

```text
            approve                    expiresAt reached
 Pending ───────────▶ Active ───────────────────────────▶ Expired
    │                   │  ▲ amend: stays Active
    │ deny              │ revoke / done / JIT mode removed
    ├──────▶ Denied     └───────────────────────────────▶ Revoked
    │ revoke / done / JIT mode removed
    ├──────▶ Revoked
    │ 24 h undecided
    └──────▶ Lapsed
```

- `Denied`, `Revoked`, `Expired` and `Lapsed` are final.
- Servers evaluate the **effective** phase: an `Active` request past `expiresAt` is Expired, and a `Pending` one older than 24 h is Lapsed, even if the controller has not yet written it.
- Duration shortened below elapsed time ends the request at once.

### Classifying a spec change on an active request

| Change against `status.approved` | Class |
|---|---|
| Target or verb removed; duration shortened; `maxSessions` lowered or added | Reduction |
| Target or verb added or replaced; duration extended; `maxSessions` raised or removed | Increase |
| Only `reason`, `incidentRef` or `severity` | Descriptive: applied and recorded in history |

- Reductions only: `approved` changes in the same write and any pending amendment is dropped.
- Any increase: the whole change is held in `pendingAmendment`, replacing an earlier one with a new ID.
- Spec equal to `approved`: a pending amendment is withdrawn.
- Every case appends a `RequestUpdated` history entry with field differences.

## Session (`status.sessions[]`)

| Field | Meaning |
|---|---|
| `id` | Random UUID, assigned at reservation |
| `verb`, `podName`, `podUID`, `target` | What was opened, and the approved target that covered it |
| `username`, `viaGrantToken` | The requester; whether a token was used |
| `server` | Holder identity of the API server process |
| `reservedAt`, `startedAt`, `endedAt` | |
| `state` | `Reserved`, `Active`, `Ended`, `Failed`, `Interrupted` |
| `endReason` | `ClientClosed`, `Revoked`, `Expired`, `ScopeReduced`, `RecordingFailed`, `LimitReached`, `StateUnconfirmed`, `ServerShutdown`, `ConnectFailed`, `ServerLost` |
| `recording` | `state` (`Recording`, `Complete`, `Incomplete`), `chunks`, `bytes`, `reservedBytes`, `restricted` |

The command line is not stored here, because arguments may contain secrets and `view` can read status. It is in the recording header.

```text
Reserved ──kubelet connected──▶ Active ──▶ Ended | Interrupted
    ├──failed before connect──▶ Failed        (does not count)
    └──server lost────────────▶ Interrupted   (counts)
```

**Limit**: a reservation succeeds only if entries in `Reserved`, `Active`, `Ended` and `Interrupted` number fewer than `approved.maxSessions`.

**`restricted`**: true if the session's node was not delegated to the namespace when it opened. Reading then requires cluster-wide permission. If the delegation is later removed, earlier recordings become restricted too.

## WorkloadAccessRecording

One object per chunk, named `<session ID>-<six-digit sequence>`.

| Field | Meaning |
|---|---|
| `requestName`, `requestUID`, `sessionID` | Owner; UID stops a recreated request inheriting recordings |
| `sequence` | From 0; chunk 0 holds the header |
| `final` | Set on the last chunk of a complete recording |
| `restricted` | Copied from the session |
| `data` | At most 256 KiB of frames, see [contracts/sessions.md](./contracts/sessions.md#recording-format) |

A recording is complete only if the session says `Complete`, the last chunk is `final`, and no sequence number is missing.

## WorkloadAccessPolicy

Name must be `default`. All fields are optional: `maxSessions` (≥1), `maxDurationSeconds` (1–28800), `allowedVerbs` (non-empty if set), `allowNodeTargets` (default true).

- If `maxSessions` is set, a request without a value, or with a higher one, is rejected with the allowed value.
- Checked on filing, on increases and on approval, against the live object. Existing grants are unaffected.

## WorkloadAccessNodeDelegation

`spec.namespace` (immutable) and `spec.nodeNames` (1–500, unique, exact names). A node is delegated to a namespace if any delegation for that namespace lists it.

## Grant token claims

`iss`, `aud=workloadaccess.k8s.io/grant`, `iat`, `nbf`, `jti`, `exp`, and `workloadaccess.k8s.io: {namespace, name, uid}`. No scope claim. `jti` is audited; the token is never stored.

## Retention

After `endedAt` plus the retention period (default 30 days), and once no debug pod remains, the controller deletes the recordings and then the request.
