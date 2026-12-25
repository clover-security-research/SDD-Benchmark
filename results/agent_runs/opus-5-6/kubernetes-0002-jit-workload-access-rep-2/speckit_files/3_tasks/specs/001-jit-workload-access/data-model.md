# Data Model: Just-in-Time Workload Access

Group `access.k8s.io`, version `v1alpha1`. All resources are namespaced. Wire examples and endpoint behavior are in
[contracts/api.md](./contracts/api.md); reasons are in [research.md](./research.md).

## WorkloadAccessRequest

### spec - written only by the requester

(One exception: denying an amendment makes the server reset it to the approved scope.)

| Field | Type | Rules |
|---|---|---|
| `targets` | list, 1-16, unique by kind+name | |
| `targets[].kind` | enum | `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node` |
| `targets[].name` | string | must exist when filed or added |
| `targets[].uid` | UID | filled by the server; if supplied, must match |
| `verbs` | set, 1-3 | `exec`, `attach`, `portforward`; `portforward` not allowed with a Node target |
| `duration` | Duration | default 1h; > 0 and ≤ 8h |
| `maxSessions` | *int32 | optional; ≥ 1 and ≤ 1000; absent means the 1,000 ceiling |
| `reason` | string | required, not blank, ≤ 1 KiB |
| `incidentRef` | string | optional, ≤ 256 B |
| `severity` | *enum | optional; `sev1`-`sev4` |

*Scope* means `targets`, `verbs`, `duration` and `maxSessions`. After approval, `reason`, `incidentRef` and
`severity` are fixed, so the text the approver relied on stays as it was.

### status - written only by the server

| Field | Meaning |
|---|---|
| `requester` | username, UID, groups from authentication; immutable |
| `phase` | `Pending`, `Active`, `Denied`, `Lapsed`, `Revoked`, `Expired` |
| `approval` | approver username and UID, original identity if impersonating, `approvedAt`, approved generation |
| `approvedScope` | the scope being enforced; empty until approved |
| `expiresAt` | `approval.approvedAt + approvedScope.duration` |
| `pendingAmendment` | at most one: generation, proposer, time, `from`, `to` |
| `history` | append-only: `seq`, `type`, `time`, `actor`, `generation`, and `from`/`to` for amendments |
| `sessions` | see [Session](#session) |
| `nodeAccess[]` | per Node target: node name and UID, debug pod namespace/name/UID, container, `ready`, message |
| `grantTokens[]` | ≤ 50: `id`, `secretHash` (SHA-256), `issuedAt`, `expiresAt` |
| `endedAt`, `endedBy`, `endReason` | `Completed`, `Withdrawn`, `Revoked`, `Expired`, `Lapsed`, `Denied` |
| `retainUntil` | `endedAt` + configured retention |
| `escalation` | count and last time |
| `delivery` | last history `seq` sent as Event and to the hook |
| `conditions` | `NodeAccessReady`, `RecordingStorageAvailable` |

History types: `Filed`, `PendingChanged`, `Approved`, `Denied`, `AmendmentProposed`, `AmendmentApproved`,
`AmendmentDenied`, `Narrowed`, `Ended`, `TokenIssued`.

### State transitions

```text
          approve                        expiresAt reached
Pending ───────────► Active ───────────────────────────────► Expired
   │                   │
   │ deny              │ revoke (approver) / complete (requester)
   ├──────► Denied     └────────────────────────────────────► Revoked
   │ 24h undecided
   ├──────► Lapsed
   │ requester withdraws, or someone with revoke ends it
   └──────► Revoked
```

- The four right-hand and lower states are final. No update, approval or token issue is accepted in them.
- The **effective phase** is computed from timestamps on every decision. `Pending` older than 24 h counts as `Lapsed`
  and `Active` past `expiresAt` as `Expired`, whether or not the controller has updated `phase`.
- All transitions use compare-and-swap. In a race, one wins and the other gets 409.

### Amending an active request

One write computes, with *A* = approved scope and *P* = proposed `spec`:

| Part | New approved value | Widening if |
|---|---|---|
| targets (by kind, name, UID) | A ∩ P | P has a target not in A |
| verbs | A ∩ P | P has a verb not in A |
| duration | min(A, P) | P > A |
| maxSessions (absent = 1,000) | min(A, P) | P > A |

- Any widening is stored in `pendingAmendment`, replacing an earlier one. Otherwise it is cleared.
- Approving sets A = P for the reviewed generation. `approvedAt` never changes, so 8 h always counts from the first
  approval. Denying sets `spec` back to A.
- If narrowing would leave no targets or no verbs, the update is rejected with a hint to end the request instead.
- If shortening puts `expiresAt` in the past, the request ends as `Expired` at once.
- While `Pending`, changes only edit `spec` and bump `generation`; earlier reviews become stale.
- The namespace policy is checked on every one of these paths.
- Limits: 50 `spec` changes after filing, counting pending edits, amendments and narrowing; and 1 MiB encoded size.
  Neither ever blocks ending or denying.

### Write rules by path

| Path | Who | May change |
|---|---|---|
| create | human with `create` | `spec`, name, labels, annotations |
| update/patch | requester only | `spec`, labels, annotations |
| `/approval` | human with `approve`, not the requester | decision fields |
| `/end` | requester, or caller with `revoke` | ends the request |
| `/token` | requester, not impersonated | adds one `grantTokens` entry |
| `/status` | cluster-scope permission (the controller) | time-based phase if the clock agrees, `nodeAccess`, lost sessions, `escalation`, `delivery`, `conditions` |
| delete | after `retainUntil`, or cluster-scope permission, or namespace terminating | |
| in-process broker | not reachable by API | `sessions` |

`ownerReferences` and `finalizers` are rejected on every path.

## Session

An entry in `status.sessions`. At most 1,000.

| Field | Meaning |
|---|---|
| `id` | random UUID |
| `verb`, `pod` (namespace, name, UID), `container` | what was opened |
| `user` | requester username |
| `tokenID` | set if opened with a grant token |
| `serverID` | API server identity carrying it |
| `startedAt`, `endedAt` | |
| `closeReason` | `ClientClosed`, `CommandExited`, `Revoked`, `Completed`, `Expired`, `RecordingFailed`, `RecordingLimit`, `StorageLimit`, `ServerShutdown`, `ServerLost` |
| `recordingRef` | namespace and name |

```text
claimed ──kubelet accepts upgrade──► open ──► closed
   └──no stream established──► entry removed, slot returned
```

Slots used = number of entries, open or closed.

## WorkloadAccessRecording

Named after the session id. In the request's namespace, or `kube-workload-access` for node sessions.

- `spec` (immutable): request namespace/name/UID, session id, requester, approver, verb, pod, container, TTY, start time.
- `status`: `state` (`Recording`, `Complete`, `Incomplete`), end time, close reason, `chunkCount`, `uncompressedBytes`,
  `storedBytes`, `reservedBytes`; for port-forward, connection count and bytes each way.

## WorkloadAccessRecordingChunk

Named `<session id>-<sequence>`, labelled `access.k8s.io/session=<session id>`. Immutable. Fields: `sequence`,
`startOffset`, `endOffset`, `data` (gzip JSON Lines, [R7](./research.md#r7-recording-format-and-durability)).
No `watch`.

## WorkloadAccessPolicy

The only accepted name is `default`, so there is at most one per namespace.

| `spec` field | Rules |
|---|---|
| `maxSessions` | optional, 1-1000; requests must state a value ≤ this |
| `maxDuration` | optional, > 0 and ≤ 8h; also caps the default duration |
| `allowedVerbs` | optional; absent = all; an empty list is rejected |
| `allowNodeTargets` | default `true` |

Checked with a fresh read. Tightening leaves existing approvals alone.

## Supporting markers

| Marker | On | Set by |
|---|---|---|
| `access.k8s.io/mode=jit` label | Namespace | callers with `update namespaces` at cluster scope. Guarded on create, update, patch **and** `/status`, which can also change labels |
| `access.k8s.io/mode-since` annotation | Namespace | admission plugin |
| `access.k8s.io/controller-uid` annotation | Pod, ReplicaSet in JIT namespaces | admission plugin |
| `access.k8s.io/request-uid` label | debug Pod | controller |

## Requirement coverage

| Area | Requirements | Where |
|---|---|---|
| Opt-in | FR-001 to FR-004 | R2, R3; [operator-config.md](./contracts/operator-config.md) |
| Filing, approval, amending | FR-005 to FR-020 | this file; R10, R11 |
| Sessions | FR-021 to FR-026 | R3, R4, R6, R15 |
| Node targets | FR-027 to FR-032 | R12 |
| Recordings | FR-033 to FR-042 | R6 to R9, R19 |
| Grant tokens | FR-043 to FR-048 | R13, R14, R17 |
| Policy and roles | FR-049 to FR-051 | policy above; R20 |
| CLI, notifications, observability | FR-052 to FR-057 | [kubectl-access.md](./contracts/kubectl-access.md); R16, R17; [operator-config.md](./contracts/operator-config.md) |
