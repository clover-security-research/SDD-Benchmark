# Data Model: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Field names here are the logical model. Exact JSON names and types follow `contracts/api.md`. Each entity maps to spec "Key Entities" and cites the requirements it serves.

## WorkloadAccessRequest

A namespaced object that is both the request and, once approved, the grant (FR-001 to FR-016).

| Field | Kind | Rule | Serves |
|---|---|---|---|
| `metadata.name`, `metadata.uid`, `metadata.namespace` | identity | Standard. `uid` is the anchor for the credential binding (R-10) and debug pod name (R-09). | FR-033 |
| `spec.requester` | system-set | Set by the server from the authenticated user (name, UID, groups). Any client value is ignored. Immutable. | FR-001 |
| `spec.targets[]` | requested | One or more. Each is `pod`, `workload` (Deployment, StatefulSet, DaemonSet, Job), or `node`. | FR-002 |
| `spec.verbs[]` | requested | Subset of `exec`, `attach`, `port-forward`. Node targets allow only `exec` and `attach`. | FR-003, FR-023 |
| `spec.duration` | requested | Default `1h`. Must be `> 0` and `<= 8h` (ceiling applies to `spec` and to the effective grant). | FR-003, FR-013 |
| `spec.reason` | requested | Free text, required, non-empty. | FR-004 |
| `spec.incident` | requested, optional | Incident reference (free text). | FR-004 |
| `spec.severity` | requested, optional | `sev1`, `sev2`, `sev3`, `sev4`. Drives escalation for `sev1` only. | FR-004, FR-045 |
| `spec.sessionLimit` | requested, optional | Integer `>= 1`. Unset means unlimited within duration. Required when the namespace policy requires it. | FR-005, FR-019, FR-036 |
| `status.phase` | derived | `Pending`, `Active`, `Denied`, `Lapsed`, `Expired`, `Revoked`, `Done`. Derived from the state machine below. | FR-008 to FR-010 |
| `status.grant` | approved | `targets`, `verbs`, `duration`, `approver` (name, UID), `approvedAt`, `approvedGeneration`. Written only by the approval path. | FR-006, FR-008, FR-012 |
| `status.denial` | decision | `denier` (name, UID), `reason`, `deniedAt`. Written only by the deny path. | FR-009 |
| `status.sessionCount` | derived | Count of sessions started under the request. Changed only by CAS in the session gate. | FR-019 |
| `status.recordingError` | derived | Last recording failure, when logged. | FR-029 |
| `status.escalatedAt` | derived | Set when a `sev1` escalation is recorded. | FR-045 |

### Effective grant (derived, not stored)

Defined once in `pkg/auth/workloadaccess/grant.go` and used by the authorizer, the session gate and the controller.

- `targets` = `grant.targets` intersected with `spec.targets` (narrowing is immediate, widening needs approval).
- `verbs` = `grant.verbs` intersected with `spec.verbs`.
- `end` = `grant.approvedAt + min(grant.duration, spec.duration)`.
- The grant is active when `phase == Active`, `now < end`, and the namespace still carries the JIT label.

## Approval change rule

A change that widens `targets`, adds a `verbs` entry, or raises `duration` past `grant.duration` does not apply until a different user approves it. The approval handler copies `spec` into `status.grant` and sets `approvedGeneration` to the current `metadata.generation`. The approver must differ from the requester (FR-007).

## Request state machine

```text
                       file (spec valid, policy ok)
                                 │
                                 ▼
                            ┌─────────┐   no decision in 24h     ┌────────┐
                            │ Pending │ ───────────────────────► │ Lapsed │  (terminal, never grants)
                            └─────────┘                          └────────┘
                       deny │      │ approve (approver ≠ requester)
                            ▼      ▼
                      ┌────────┐  ┌────────┐
                      │ Denied │  │ Active │ ──── now ≥ approvedAt + duration ──► Expired (terminal)
                      └────────┘  └────────┘
                      (terminal;    │  │  │
                       new request  │  │  └── done (requester) ──► Done (terminal)
                       needed)      │  │
                                    │  └──── revoke (approver) ──► Revoked (terminal)
                                    │
                                    └── update (spec changed):
                                        narrowing applies at once (phase stays Active);
                                        widening pending until a different user approves
```

Transitions:

- **Pending → Active**: an approval by a user with `approve` in the namespace (R-02), who is not the requester (R-03), and who satisfies the node rule for node targets (R-09). Sets `status.grant` and `approvedAt`.
- **Pending → Denied**: a deny by a user with `approve` in the namespace. Requires a reason. Terminal.
- **Pending → Lapsed**: the controller, after 24 hours with no decision (FR-010, A7). Terminal.
- **Active → Expired**: inline check on access; the controller records the transition for display (R-08). Terminal.
- **Active → Done**: the requester marks it done (FR-016). Terminal.
- **Active → Revoked**: an approver revokes (FR-038). Terminal. Triggers stream closure (R-07).
- **Escalation**: a `sev1` request still pending at 10 minutes records `status.escalatedAt` and an event. This is **not** a transition (FR-045, A1).

Terminal states (`Denied`, `Lapsed`, `Expired`, `Revoked`, `Done`) never return to `Active`. A new request is required (A8).

## Target

A union on `spec.targets[]`. Matching is done in `pkg/auth/workloadaccess/target.go` against the pod being accessed.

| Kind | Fields | Covers | Serves |
|---|---|---|---|
| `pod` | `name` | One pod by name. Refused once that pod is gone (edge case). | FR-002 |
| `workload` | `kind` (Deployment, StatefulSet, DaemonSet, Job), `name` | Any pod whose owner chain leads to the workload now or later. Covers a workload with no pods yet. | FR-002, edge cases |
| `node` | `name` | The node's debug pod (R-09). Approval requires a pod from the namespace on the node at approval time. | FR-023 to FR-026 |

## Session

One `exec`, `attach` or `port-forward` opened under a request. Created by the session gate before the stream is admitted (FR-027, FR-029).

| Field | Rule | Serves |
|---|---|---|
| `id` | Unique. Recording key. | FR-027 |
| `request` | Name and UID. | FR-027 |
| `requester`, `approver` | Copied from the request at session start. | FR-027, FR-043 |
| `verb`, `target` | Verb used and the pod (or node debug pod). | FR-030 |
| `startedAt`, `endedAt` | Start is set before admission. End is set on close or failure. | FR-030, FR-042 |
| `endReason` | `Closed`, `Revoked`, `Expired`, `RecordingFailed`, `RecordingCapExceeded`, `Error`. | FR-020, FR-029 |

Counted toward `status.sessionCount` from `startedAt` (FR-019). An open session is not reversed when the request ends. It is closed within 30 seconds (FR-020).

## Recording

The captured content of one session. Belongs to its request and is removed with it after retention (FR-031).

| Field | Rule | Serves |
|---|---|---|
| `session` | The session ID. | FR-030 |
| `chunks[]` | Ordered, each at most 256 KiB, each with a millisecond offset from `startedAt`. Stored as separate objects under a dedicated prefix (R-06). | FR-028, FR-031 |
| `bytes` | Running total. Compared with the cap (default 64 MiB). Exceeding it ends the session (`RecordingCapExceeded`). | FR-028, A13 |
| `completedAt` | Set when the session ends. The recording is complete and replayable only after this. | FR-030 |

Recording content for `exec` and `attach` is input and output with offsets. For `port-forward` it is open, close, port and byte counts (FR-028).

## Request Credential

Minted by `credentials` (R-10). Not a stored object.

| Field | Rule | Serves |
|---|---|---|
| Subject | The requester's user name and groups. | FR-033 |
| Extra claim | Request name and UID. | FR-033 |
| Expiry | Lesser of token TTL and `grant.approvedAt + 8h`. | FR-034 |
| Reissue | Not reissued on request update. | FR-034 |

A credential admits no session when the request is not `Active`, even when unexpired (FR-021).

## Namespace Policy

A namespaced `WorkloadAccessPolicy` named `default` (R-11).

| Field | Rule | Serves |
|---|---|---|
| `requireSessionLimit` | Boolean. When true, a request without `spec.sessionLimit` is refused. | FR-035, FR-036 |
| `maxDuration` | `<= 8h`. A request over it is refused, and the message states the maximum. | FR-035, FR-036 |
| `allowedVerbs` | Subset of the three verbs. A request with a verb outside it is refused. | FR-035, FR-036 |
| `allowNodeTargets` | Default `true`. When false, node targets are refused. | FR-035 |

Each refusal names the rule. Example: `spec.sessionLimit is required by the namespace policy (requireSessionLimit=true)`.

## JIT Namespace

A `Namespace` with label `workloadaccess.k8s.io/jit=true`, set only by a cluster operator (R-11). The authorizer and session gate check it on each decision. Removing the label stops grants at once (A10). It carries no other data.

## Node Debug Environment

A pod created by the controller in the dedicated system namespace (`workloadaccess-system`), one per approved node request. Name is derived from the request UID. Carries a finalizer, and is removed when the request ends for any reason (FR-026). It is covered only by the node target of its request.

## Request Event

A namespaced object owned by its request (garbage-collected with it). Holds `type` (`Filed`, `Approved`, `Denied`, `Updated`, `Revoked`, `Done`, `Lapsed`, `Expired`, `Escalated`, `SessionStarted`, `SessionEnded`, `RecordingFailed`), the actor, the timestamp, and for `Updated` a field-level diff (`path`, `old`, `new`) (FR-015, FR-042). The diff is also what the approver sees when reviewing a change (FR-015).

## Validation rules (collected)

- `spec.targets` has at least one entry; each entry has exactly one kind. (FR-002)
- `spec.verbs` is non-empty, drawn from the three verbs. Node targets allow only `exec` and `attach`. (FR-003, FR-023)
- `spec.duration` in `(0, 8h]`, default `1h`. (FR-003, FR-013)
- `spec.reason` is non-empty. (FR-004)
- `spec.severity`, when set, is one of `sev1` to `sev4`. (FR-004)
- `spec.sessionLimit`, when set, is `>= 1`. (FR-005)
- `spec.requester` is server-set and immutable. (FR-001)
- A deny requires a reason. (FR-009)
- Approver differs from requester. (FR-007)
- Policy violations are refused with the rule named. (FR-036)
