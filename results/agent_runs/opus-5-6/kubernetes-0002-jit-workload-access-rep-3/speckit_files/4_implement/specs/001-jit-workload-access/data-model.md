# Data Model: Just-in-Time Workload Access

All kinds are in `access.k8s.io/v1alpha1`. Rationale is in [research.md](./research.md); endpoints are in [contracts/api.md](./contracts/api.md).

| Kind | Scope | Written by |
|---|---|---|
| `WorkloadAccessRequest` | Namespaced | Requester (`spec`), server (`status`) |
| `WorkloadAccessSession` | Namespaced | Server only |
| `WorkloadAccessRecordingChunk` | Cluster | Server only |
| `WorkloadAccessPolicy` | Namespaced | Namespace admin |
| `NodeAccessDelegation` | Cluster | Cluster operator |

"Server only" means the write needs cluster-wide authorization, checked in the registry in addition to RBAC. A wildcard Role in a namespace is not enough.

## WorkloadAccessRequest

### spec

| Field | Type | Rules |
|---|---|---|
| `targets[]` | `{kind, name}` | 1-20, unique. Kind: `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node`. Same namespace as the request, except Node |
| `verbs[]` | enum | 1-3, unique: `exec`, `attach`, `portforward`. No `portforward` if any target is a Node |
| `durationSeconds` | int32 | Default 3600, range 1-28800. Measured from first approval |
| `maxSessions` | *int32 | Optional, 1-1000. Lifetime count of sessions, not concurrency |
| `reason` | string | Required, not blank, up to 1024 characters |
| `incidentRef` | string | Optional, up to 256 characters |
| `severity` | enum | Optional: `sev1` to `sev4` |

### status

| Field | Content |
|---|---|
| `phase` | `Pending`, `Active`, `Denied`, `Revoked`, `Expired` |
| `requester` | `username`, `uid`, `groups`, and `impersonatedBy` if used. Set at creation, immutable |
| `jitEpoch` | Namespace epoch at filing |
| `severitySince` | When the current severity was set; drives escalation |
| `resolvedTargets[]` | `{kind, name, uid}` for the current spec |
| `approved` | Scope in force: `generation`, targets with UID and `nodeDelegated`, `verbs`, `durationSeconds`, `maxSessions` |
| `approvals[]` | `approver`, `impersonatedBy`, `time`, `generation`, `scope`, `reason` text as reviewed |
| `firstApprovedAt`, `expiresAt` | `expiresAt = firstApprovedAt + approved.durationSeconds` |
| `endedAt`, `endReason`, `endedBy` | Set once on entering a final state |
| `amendment` | `generation`, `state` (`Pending`, `Denied`, `Lapsed`), `diff[]` of `{field, from, to}` |
| `countedSessions[]` | Set of session names, at most 1000 |
| `grantTokens[]` | `id`, `sha256`, `issuedAt`, `expiresAt`. At most 20. Never the token |
| `nodeEnvironments[]` | `node`, `namespace`, `podName`, `podUID`, `state`, `message` |
| `history[]` | `sequence`, `type`, `time`, `actor`, `message`, `diff[]` |
| `escalatedAt`, `publishedSequence` | Controller progress |

### State transitions

| From | To | Trigger | Actor |
|---|---|---|---|
| (new) | Pending | Create | Requester |
| Pending | Active | Approve current generation | Approver, not the requester |
| Pending | Denied | Deny | Approver |
| Pending | Expired | 24 hours undecided | Time |
| Pending, Active | Revoked | Revoke, complete, or namespace leaves JIT mode | Requester, approver, controller |
| Active | Expired | `now >= expiresAt` | Time |

`Denied`, `Revoked` and `Expired` are final. Time-based transitions are computed on every read that matters (gate, approval, spec update, token issue). The controller only stores the result.

### Spec update rules

1. Only the requester may change `spec`. Refused in a final or effectively expired state.
2. Reason, incident reference and severity change without approval; the approval record keeps the reviewed text.
3. While `Pending`, any valid change bumps `generation`; earlier reviews no longer apply.
4. While `Active`, compare the new spec with `status.approved`:

| Field | Narrower or equal | Wider |
|---|---|---|
| Targets | Subset by kind, name and UID | Any addition |
| Verbs | Subset | Any addition |
| Duration | Shorter or equal | Longer |
| Session limit | Lower, equal, or newly added | Higher, or removed |

5. All narrower or equal: update `approved` and `expiresAt` in the same write and clear any amendment. If `expiresAt` is now past, the request ends as `Expired`.
6. Any wider: set `amendment` to `Pending`. `approved` is untouched.
7. At most 64 content changes per request, which bounds history. After that, a new request is needed. Revocation is always possible.

### Approval rules

All are checked inside one compare-and-swap, except the authorization lookups just before it:

1. Request UID and generation match. Mismatch gives 409.
2. Phase is `Pending`, or `Active` with a pending amendment for this generation.
3. Approver is human and not the requester ([R12](./research.md#r12-human-identity-and-self-approval)).
4. Target UIDs still match. If a workload was recreated, the requester must update the request.
5. The current policy allows the scope.
6. Each Node target in the scope being approved is delegated to the namespace, or the approver has cluster-wide approval permission.

### Deletion

Cluster-wide deleters may always delete. Others may delete only while `countedSessions` is empty; that ends access as revocation does. The check and delete share a resource-version precondition.

## WorkloadAccessSession

Named `<request-name truncated to 40>-<10 random characters>`. Owned by its request.

| Field | Content |
|---|---|
| `spec.requestRef` | `name`, `uid` |
| `spec.user`, `spec.approver` | Requester, and approver of the scope in force |
| `spec.verb`, `spec.target` | Verb; pod namespace, name, UID and container; `node` and `nodeDelegated` for node sessions |
| `spec.command` | For exec, truncated to 4 KiB |
| `spec.grantTokenID` | Set if a grant token was used |
| `status.phase` | `Pending`, `Active`, `Completed`, `Failed`, `Interrupted` |
| `status.startTime`, `endTime`, `endReason` | |
| `status.recording` | `state` (`Recording`, `Complete`, `Incomplete`), `chunks`, `storedBytes`, `droppedBytes`, `reason` |
| `status.connections[]` | Port-forward: `port`, `openedAt`, `closedAt`, `bytesIn`, `bytesOut`. At most 1000; the session closes at the limit |
| `status.lastHeartbeatTime` | Every 60 seconds while open |

`spec` is immutable. Transitions: `Pending` to `Active` or `Failed` (never reached the container, un-counted); `Active` to `Completed`, or `Interrupted` if the API server vanished.

## WorkloadAccessRecordingChunk

| Field | Content |
|---|---|
| `spec.sessionRef`, `spec.requestRef` | Namespace, name and UID |
| `spec.sequence` | From 0, no gaps in a complete recording |
| `spec.data` | Independent gzip member, at most 256 KiB, holding newline-delimited frames `{t, s, d}`: offset in milliseconds; stream `i`, `o`, `e`, or `r` for resize; base64 data |

Immutable. Labels `access.k8s.io/request-uid` and `access.k8s.io/session-uid` support clean-up. Cluster-scoped objects cannot have namespaced owners, so the controller deletes chunks itself.

## WorkloadAccessPolicy

Must be named `default`, which limits it to one per namespace.

| Field | Rules |
|---|---|
| `spec.maxSessions` | Optional, 1-1000. If set, every request must state a limit no higher |
| `spec.maxDurationSeconds` | Optional, 1-28800 |
| `spec.allowedVerbs[]` | Optional; unset allows all |
| `spec.allowNodeTargets` | Default true |

Read live on filing, amendment and approval. Never applied to scope already approved.

## NodeAccessDelegation

| Field | Rules |
|---|---|
| `spec.namespace` | Namespace whose approvers may approve |
| `spec.nodeNames[]` | 1-500 exact names. No selectors: node labels are not a safe trust boundary |

## Constants

| Item | Value |
|---|---|
| Pending lapse / escalation | 24 hours / 10 minutes |
| Retention after end | 30 days (configurable) |
| Recording limits: session / namespace / cluster | 16 MiB / 128 MiB / 2 GiB compressed (configurable) |
| Near-limit warning | 80% of the session limit |
