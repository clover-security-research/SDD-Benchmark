# Data Model: Just-in-Time Workload Access

**Feature**: `001-workload-access-jit` | **Group**: `access.k8s.io/v1alpha1` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Field names are the proposed API names. Types are defined in `staging/src/k8s.io/api/access/v1alpha1/` and mirrored in `pkg/apis/access/`. Protobuf and OpenAPI are generated.

## Entities

### WorkloadAccessRequest (namespaced, one per request)

The request and, once approved, the grant. Lives in exactly one namespace (spec Assumptions: namespace scope).

| Field | Type | Required | Rules |
|-------|------|----------|-------|
| `spec.targets` | `[]Target` | yes | 1 or more. Each target is a pod, workload or node (see Target). |
| `spec.verbs` | `[]Verb` | yes | Subset of `exec`, `attach`, `port-forward`. Node targets accept only `exec` and `attach` (FR-004). |
| `spec.duration` | `Duration` (seconds) | no | Default 3600. Must be > 0 and ≤ 28800 (FR-005). Also capped by policy (`maxDurationSeconds`). |
| `spec.reason` | string | yes | Non-empty, max 1024 bytes. |
| `spec.incidentReference` | string | no | Max 256 bytes. Visible to approvers (FR-006). |
| `spec.severity` | enum | no | `sev1`, `sev2`, `sev3`, `sev4`. Drives escalation (FR-043). |
| `spec.sessionLimit` | int | conditional | Optional. ≥ 1. Required when namespace policy sets `requireSessionLimit` (FR-007, FR-033). When unset, the limit is the duration. |
| `spec.requester` | identity | system-set | Set from the authenticated user on create. Client value is ignored and any attempt to set it is refused (FR-002). |
| `status.phase` | enum | system-set | `Pending`, `Active`, `Denied`, `Revoked`, `Completed`, `Expired`. See state machine. |
| `status.approver` | identity | system-set | Set on approval. Must differ from `spec.requester` (FR-009). For escalation, `system:workloadaccess-escalation`. |
| `status.approvedAt` | time | system-set | Set on approval. Effective end = `approvedAt + duration` (FR-010). |
| `status.endedAt` | time | system-set | Set on revoke, complete, or expiry. |
| `status.endReason` | enum | system-set | `Revoked`, `Completed`, `Expired`. |
| `status.denial` | string | system-set | Denial reason from approver, shown to requester (FR-012). |
| `status.sessionsStarted` | int | system-set | Count of admitted sessions. Also the source of session sequence numbers (R4). |
| `status.conditions` | `[]Condition` | system-set | `Escalated`, `NodeApprovalScope` and similar. |

**Relationships**: owns `WorkloadAccessSession` objects. Each session owns its `WorkloadAccessRecording` chunks (R12). Deleting the request, after retention, removes all of them.

### Target

Embedded in `spec.targets`. Exactly one of the following is set.

| Field | Rules |
|-------|-------|
| `pod.name` | Must exist when filed (spec edge case). Covers only that pod. |
| `workload.kind` + `workload.name` | Kind is `Deployment`, `StatefulSet`, `DaemonSet` or `Job`. Covers current and future pods via owner resolution (FR-017). Must exist when filed. |
| `node.name` | Must exist when filed. Node requests accept only `exec` and `attach` (FR-004). Node targets can be disallowed by policy (FR-032). |

A pod covered through a workload is matched at admission time: the pod's owner chain must reach the workload (Pod → ReplicaSet → Deployment, or Pod → controller for the other kinds). A target that is deleted after approval stays in the request and grants nothing until a matching pod exists again (spec edge case).

### WorkloadAccessSession (namespaced, owned by request, read-only to clients)

One exec, attach or port-forward stream opened under a request.

| Field | Rules |
|-------|-------|
| `metadata.ownerReferences` | Owned by the request (R12). |
| `spec.requestName` | Name of the request. Redundant with owner reference, kept for indexing. |
| `spec.sequence` | Assigned from `status.sessionsStarted` at admission (R4). Unique within the request. |
| `spec.user` | Requester identity (the session's user). |
| `spec.verb` | `exec`, `attach` or `port-forward`. |
| `spec.target` | Pod name (for pods) or node name (for node debug). |
| `status.startedAt` | Set on admission, before forwarding (FR-028). |
| `status.endedAt` | Set on end. |
| `status.state` | `Open`, `Closed`, `Incomplete` (abnormal end, spec edge case), `Refused` (not used for stored sessions; refusals are not stored). |
| `status.bytesIn`, `status.bytesOut`, `status.bytesErr` | Byte counts. Port-forward uses `status.bytes` for combined count, plus `port`. |
| `status.port` | Port-forward only. |

**Validation**: a session record is written before forwarding. If the write fails, the session is refused (FR-028).

### WorkloadAccessRecording (namespaced, owned by session, read-only to clients)

One chunk of one session's captured stream (R7).

| Field | Rules |
|-------|-------|
| `metadata.ownerReferences` | Owned by the session. |
| `spec.sequence` | Chunk index within the session, from 0. |
| `spec.offsetMillis` | Milliseconds since session start for the first byte in this chunk. Used for replay timing (FR-030). |
| `spec.channel` | Exec and attach: `stdin`, `stdout`, `stderr`, `error`, or `mixed`. Port-forward: not used. |
| `spec.encoding` | `gzip` for this version. |
| `spec.data` | Compressed bytes. Max 256 KiB uncompressed before compression. |

**Validation**: chunks of one session are contiguous in `sequence`. Replay stops at a gap and reports it.

### WorkloadAccessPolicy (namespaced, one per namespace, named `default`)

| Field | Rules |
|-------|-------|
| `spec.requireSessionLimit` | bool, default false. When true, requests without `sessionLimit` are refused (FR-032). |
| `spec.maxDurationSeconds` | Optional. ≤ 28800. Requests above it are refused (FR-032). |
| `spec.allowedVerbs` | Optional subset. Requests with other verbs are refused (FR-032). |
| `spec.allowNodeTargets` | bool, default true. False refuses node targets (FR-032). |

Refusal messages name the violated rule (FR-033).

### Update record (in request history)

Not a separate resource. Each update to an active request appends an event with a field-level diff (`old`, `new` per changed field). The event carries the requester, the time and a sequence number. It is visible to anyone who can read the request (FR-020, FR-029).

### Grant token (not stored)

A signed bearer credential (see `contracts/tokens-and-authn.md`). It is not an API object and is not stored in etcd (R3).

### Node debug environment (pod, owned by node request)

A pod created on approval of a node request. It has the request UID as a label and an owner reference to the request. It is deleted when the request ends (FR-035). Details in R9.

## State machine: WorkloadAccessRequest

```text
               create
                 │
                 ▼
            ┌─────────┐   deny (approver ≠ requester)   ┌────────┐
            │ Pending │────────────────────────────────►│ Denied │
            └─────────┘                                 └────────┘
                 │  approve (approver ≠ requester,
                 │  node scope check passed)
                 │  or escalate (sev1, 10 min, enabled)
                 ▼
            ┌─────────┐  revoke (approver)        ┌─────────┐
            │ Active  │──────────────────────────►│ Revoked │
            │         │  complete (requester)     ├─────────┤
            │         │──────────────────────────►│Completed│
            │         │  effective end passed     ├─────────┤
            │         │──────────────────────────►│ Expired │
            └─────────┘                           └─────────┘
```

**Transitions and rules**:

- `Pending → Denied`: approver only, with a `denial` reason. Requester sees the reason (FR-012).
- `Pending → Active`: approver only, approver ≠ requester (FR-009), approver has approval rights in the namespace (FR-008, FR-013), and for node targets the node scope check holds (FR-034). Sets `approvedAt`, `approver`.
- `Pending → Active` (escalation): reserved identity only, sev1 only, no decision for 10 minutes, escalation enabled (FR-043). Records an escalation condition and event.
- `Active → Revoked | Completed | Expired`: sets `endedAt` and `endReason`. Effects per FR-023, FR-024, FR-025. Node debug pod deleted (FR-035).
- `Active` updates (targets, verbs, duration, sessionLimit, reason) are allowed. Duration cannot take the total above 8 h (FR-018, US4). Each change writes an update event with a field diff (FR-020). Changes do not interrupt open sessions (FR-019).
- `Revoked | Completed | Expired | Denied`: terminal. Updates refused and the requester is told to file a new request (FR-022, US4 AS5).
- Retention: `endedAt + retention` → the controller deletes the request (R12).

**Pending requests** have no timeout (R13).

## Validation summary (where enforced)

| Rule | Enforced in |
|------|-------------|
| Targets exist when filed | Create strategy (registry) |
| Duration range | Validation (`pkg/apis/access/validation`) and policy check |
| Node verbs restricted | Validation |
| Single namespace per request | Schema (request is namespaced; no cross-namespace target field) |
| Requester set by system | Create strategy |
| Approver ≠ requester | Approve subresource |
| Approver rights for namespace | Approve subresource through RBAC on `workloadaccessrequests/approve` in that namespace (FR-013) |
| Node approval scope | Approve subresource (R9) |
| Policy violations | Create/update strategy (R10, FR-033) |
| Session limit and expiry | Session admission with live read and CAS (R4) |
| Covered target and verb | JIT authorizer (R2) and session admission (R5) |

## Indexing and watch

- Requests indexed by requester and by namespace for `kubectl access list`.
- Sessions indexed by request name and sequence.
- Recording chunks listed by session and ordered by sequence for replay.
