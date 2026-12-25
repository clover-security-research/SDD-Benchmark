# Data Model: access.k8s.io/v1alpha1

All kinds are namespaced. `status` is never written through the main resource (FR-043).

## WorkloadAccessRequest

**spec** (requester-editable; defaulting + validation in `pkg/apis/access`)

| Field | Type | Rules |
|-------|------|-------|
| `targets[]` | `{kind: Pod\|Deployment\|StatefulSet\|DaemonSet\|Job\|Node, name}` | ≥1, ≤32, unique; `Node` is cluster-scoped name; name is a DNS subdomain |
| `verbs[]` | set of `exec`, `attach`, `portforward` | ≥1; if any target is `Node`, `portforward` rejected (FR-020) |
| `duration` | duration | default 1h, min 1m, max 8h; ≤ policy `maxDuration` |
| `maxSessions` | *int32 | ≥1; unset = unlimited; required when policy `requireSessionLimit` |
| `reason` | string | required, ≤ 1024 chars |
| `incidentRef` | string | optional, ≤ 256 chars |
| `severity` | `sev1`..`sev4` | optional |

**status**

| Field | Notes |
|-------|-------|
| `requester` | `{username, uid, groups}` set by strategy on create from the request context; immutable (FR-001); lives in status so spec updates cannot touch it |
| `specHash` | hash of the current `spec`, set by strategy on every spec change; used for stale-approval check (FR-010) |
| `approval` | `{approver{username,uid}, approvedAt, specHash}`; written only by the approval subresource |
| `approved` | copy of the approved spec; effective access = `approved ∩ spec` (research D2) |
| `pendingExpansion` | `{since, diff[]{field, from, to}}`; computed by controller |
| `conditions[]` | `Pending`, `Approved`, `Denied`, `Active`, `Expired`, `Revoked`, `Escalated` (+ reason/message) |
| `endedAt` | set once on Denied/Expired/Revoked; starts retention |
| `escalated` | bool, set by controller after 10 min sev1 |
| `nextSessionID` | int64, only advanced by `sessions` subresource |
| `sessionsAdmitted` | int32, same transaction |
| `sessions[]` | `Session` (below), capped at 1000 (limit enforced; unlimited requests also stop at the cap) |
| `recordedBytes` | total across sessions |
| `nodeDebugPods[]` | names of controller-created pods |

### State machine

```
Pending --approve--> Active --time/ revoke / done / delete--> Expired | Revoked
   |                    ^  \--update (expansion)--> Active (+pendingExpansion) --approve--> Active
   \--deny--> Denied
```

`Active` = approved ∧ now < approvedAt + effective duration ∧ not revoked. Time check is evaluated by every consumer
(authorizer, admission, registry), not only the controller (FR-017). Revoke is a status condition written through
the `revoke` subresource; `done` is the same call made by the requester.

## Session (embedded in status)

| Field | Notes |
|-------|-------|
| `id` | int64, unique within request (from `nextSessionID`) |
| `user` | username, UID |
| `verb` | exec/attach/portforward |
| `target` | `{namespace, pod, container?}` or node debug pod |
| `startedAt`, `endedAt` | endedAt set on close by the registry/controller |
| `closeReason` | `Completed`, `Revoked`, `Expired`, `RecordingFailed`, `RecordingLimit`, `PodDeleted`, `StateUnknown` |
| `recordedBytes`, `chunks` | updated on flush |
| `viaCredential` | bool |

## WorkloadAccessPolicy (name must be `default`)

`spec`: `requireSessionLimit` bool, `maxDuration` (≤ 8h), `allowedVerbs[]`, `allowNodeTargets` (default true).
Validation rejects values looser than the hard limits. Applies to create/update of requests and approval.

## WorkloadAccessRecording

| Field | Notes |
|-------|-------|
| metadata | name `<request>-s<id>-c<seq>`; ownerReference → request; labels `access.k8s.io/request`, `/session`, `/user-uid` |
| `sessionID`, `sequence` | ordering key within session |
| `verb`, `startTime` | |
| `events[]` | exec/attach: `{offsetMs, stream: stdin\|stdout\|stderr\|resize, data(bytes)}`; port-forward: `{offsetMs, event: open\|close, port, bytes}` |
| `final` | bool, last chunk of the session |

Immutable after create. Max serialized size ≈ 256 KiB. Deletion rules per research D13.

## Relationships

```
Namespace(label access.k8s.io/mode=jit) 1─* WorkloadAccessRequest 1─* Session(status)
                                       1─0..1 WorkloadAccessPolicy
WorkloadAccessRequest 1─* WorkloadAccessRecording (owner ref)
WorkloadAccessRequest(Node target) 1─* debug Pod (label access.k8s.io/request, owner ref)
```

## Grant credential (not stored)

Signed token: issuer `kubernetes.io/workload-access`; claims: requester username/uid/groups, request namespace/name/UID, `exp = approvedAt + 8h`, `iat`, `jti`.
Authority is never read from it (FR-034).
