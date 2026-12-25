# Data Model: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

API group `access.k8s.io/v1alpha1`. All objects are namespaced. Field names are the proposed JSON names. Server-owned fields are noted; the apiserver overwrites any client-supplied value for them.

## WorkloadAccessRequest

The ask and, once approved, the grant (spec Key Entities).

| Field | Type | Rules | Source |
|---|---|---|---|
| `spec.requester` | `{username, uid, groups[]}` | Server-set on create from the authenticated caller; immutable afterwards | FR-002, A-14 |
| `spec.targets[]` | `Target` (see below) | 1 to 16 entries; no duplicates | FR-003 |
| `spec.verbs[]` | enum `exec`, `attach`, `port-forward` | 1 or more; no duplicates; node targets allow only `exec`, `attach` | FR-004, FR-027 |
| `spec.durationSeconds` | int | Default 3600; 1 to 28800 | FR-005 |
| `spec.reason` | string | Required; 1 to 1024 chars | FR-006 |
| `spec.incidentRef` | string | Optional; 0 to 128 chars | FR-006 |
| `spec.severity` | enum `sev1`..`sev4` | Optional | FR-006 |
| `spec.maxSessions` | int | Optional; must be >= 1 when set; required when the namespace policy requires a limit | FR-007, FR-042 |
| `status.phase` | enum `Pending`, `Active`, `Denied`, `Revoked`, `Completed`, `Expired` | Transitions only as in the state table below | FR-047 |
| `status.approval` | `{by: {username, uid}, at}` | Set on first approval; append-only history in `status.history` | FR-010 |
| `status.approvedAt` | time | Start of the active window | FR-010 |
| `status.expiresAt` | time | `approvedAt + durationSeconds`, server-computed | FR-048 |
| `status.maxExpiresAt` | time | `originalApprovedAt + 8h`; hard ceiling for extensions | FR-017 |
| `status.denial` | `{by, at, reason}` | Set only when `Denied`; reason required | FR-011 |
| `status.revocation` | `{by, at}` | Set when `Revoked` | FR-022 |
| `status.completedAt` | time | Set when `Completed` | FR-018 |
| `status.pendingChange` | `{by, at, reason, diff[]}` | Present only while a widening change awaits a different approver | FR-014, FR-015 |
| `status.history[]` | `Event`-like record `{type, by, at, diff[]}` | Append-only; capped at 64 entries | FR-015, FR-025 |
| `status.sessionsAdmitted` | int | CAS-updated on each session admission | FR-021, A-10 |
| `status.conditions[]` | standard conditions: `RecordingFailure`, `EscalationSent`, `NotificationFailed` | Set by controller or recorder | FR-024, FR-033, FR-026 |

### Target

Exactly one of:

| Variant | Fields | Verbs allowed | Coverage |
|---|---|---|---|
| Pod | `pod.name` | exec, attach, port-forward | Named pod only; deleted pod grants nothing new (edge case) |
| Workload | `workload.kind` (`Deployment`, `StatefulSet`, `DaemonSet`, `Job`), `workload.name` | exec, attach, port-forward | Current and future pods via the owner chain (Pod → ReplicaSet → Deployment, or direct) |
| Node | `node.name` | exec, attach | Only the controller-created debug pod for this request on this node (R-6) |

### Request state transitions

| From | Event | To | Actor | Guard |
|---|---|---|---|---|
| (create) | file | `Pending` | requester | Policy checks pass (session limit, verbs, duration, node allowed) |
| `Pending` | approve | `Active` | approver ≠ requester | Namespace RBAC `approve`; node target requires pod-on-node check (FR-028); `approvedAt` set |
| `Pending` | deny | `Denied` | approver ≠ requester | `reason` required |
| `Active` | approve pending change | `Active` | approver ≠ change author | Scope updated; history appended |
| `Active` | narrow change | `Active` | requester | Applied immediately; history appended |
| `Active` | revoke | `Revoked` | approver with `approve` rights | Open streams closed within 30 s |
| `Active` | complete | `Completed` | requester | Immediate |
| `Active` | time passes | `Expired` | controller (and handler check) | `now >= expiresAt` |
| `Pending` | time passes | (unchanged) | n/a | Expiry does not apply before approval |

Ended states (`Denied`, `Revoked`, `Completed`, `Expired`) are terminal (FR-047). The apiserver refuses any transition out of them.

**Validation rules**:
- Requester may not approve their own request (FR-009), checked against `spec.requester.uid`.
- Scope change classification: a change is narrowing if every added set is a subset of the previous set and duration does not grow. Otherwise it is widening and goes to `pendingChange`.
- Duration growth: `approvedAt + newDuration` must not exceed `maxExpiresAt` (FR-017, US3-5).
- Node targets cannot appear with `port-forward` (FR-027).
- Policy: if `WorkloadAccessPolicy` requires a session limit, `maxSessions` must be set (US4-1). Policy verb restriction and duration cap are checked the same way.

## WorkloadAccessSession

One exec, attach or port-forward stream opened under a request. Owned by the request.

| Field | Type | Notes |
|---|---|---|
| `spec.requestName` | string | Owning request |
| `spec.verb` | enum | `exec`, `attach`, `port-forward` |
| `spec.target` | `{pod: {name} \| node: {name}}` | Resolved target at admission |
| `spec.containerName` | string | Optional |
| `status.phase` | enum `Recording`, `Closed`, `Refused`, `Failed` | `Refused` objects are not created; refusals are returned to the caller and audited. `Failed` marks mid-session storage failure (A-9) |
| `status.requester` | `{username, uid}` | Copied at admission (FR-031) |
| `status.approver` | `{username, uid}` | Copied at admission (FR-031, FR-036) |
| `status.startedAt`, `status.endedAt` | time | |
| `status.bytesIn`, `status.bytesOut` | int64 | Port-forward byte counts (FR-032) |
| `status.port` | int | Port-forward only |
| `status.chunkCount` | int | For paging the recording subresource |

**State**: `Recording` → `Closed` (normal end, including revocation or expiry closure) or `Failed` (storage failure). There is no `Refused` stored object.

## WorkloadAccessRecordingChunk (internal)

| Field | Type | Notes |
|---|---|---|
| `metadata.ownerReferences` | owner: request | Cascades on request deletion (FR-035) |
| `spec.sessionName` | string | |
| `spec.seq` | int | 0-based, contiguous per session |
| `spec.offsetMillis` | int64 | Time since session start; used for replay timing (FR-034) |
| `spec.channel` | enum `stdin`, `stdout`, `stderr`, `meta` | `meta` for port-forward open/close |
| `spec.data` | bytes | At most 256 KiB total per object (A-6) |

**Constraints**: `seq` gap-free per session. Writer-owned; never updated after write.

**Not exposed as a public resource.** Readable only via `workloadaccesssessions/{name}/recording`.

## WorkloadAccessGrant

| Field | Type | Notes |
|---|---|---|
| `spec.requestName` | string | Bound request; FR-040 checks equality |
| `spec.requesterUID` | string | Must match the request's requester at issue time |
| `spec.expiresAt` | time | `min(issue time + requested lifetime, request.expiresAt)`; never beyond `request.maxExpiresAt` (FR-041). The request's state still governs use (FR-039) |
| `status.tokenHash` | string | SHA-256 of the token; the plaintext token is returned once on create and never stored |
| `status.lastUsedAt` | time | Optional, for audit |

**Lifecycle**: Created by `POST …/workloadaccessrequests/{name}/grants`. Honored only while the request is `Active` and `now < request.expiresAt` (FR-039, A-11). Not reissued on request change (FR-041).

## WorkloadAccessPolicy

| Field | Type | Rules | Source |
|---|---|---|---|
| `metadata.name` | string | Must be `default` | R-9 |
| `spec.requireMaxSessions` | bool | When true, `maxSessions` is required on new requests | FR-042, US4 |
| `spec.maxDurationSeconds` | int | Must be < 28800 when set | FR-042 |
| `spec.allowedVerbs[]` | enum subset | Restricts request verbs | FR-042 |
| `spec.allowNodeTargets` | bool | Default false; a request with node targets is refused when false | FR-042, A-4 |

## Just-in-time namespace (label, not a resource)

Label key `access.k8s.io/just-in-time` with value `"true"`. Set by a cluster operator. Removing it stops new requests immediately and leaves active requests valid until expiry or revocation (edge case).

## Relationships

- Request 1 — * Session (owned, by `spec.requestName`)
- Session 1 — * RecordingChunk (owned by request; grouped by `spec.sessionName`)
- Request 1 — * Grant (owned, by `spec.requestName`)
- Request * — 1 Policy (namespace; policy applies to requests filed in the namespace)
- Request 0..* — Debug pod (controller-created for node targets; owner reference to request; labelled `access.k8s.io/request`)

## Retention

- Owner references cascade deletion of sessions, chunks and grants with the request (FR-035).
- The controller deletes requests 30 days after their terminal timestamp (`completedAt`, `revocation.at`, `expiresAt`, or `denial.at`). Configurable with `--workload-access-recording-retention`, default `720h`.
