# Phase 1 Data Model: Just-in-Time Workload Access

**Feature**: `001-jit-workload-access` | **Date**: 2026-12-25

API group `access.k8s.io`, version `v1alpha1`. Field names are the JSON names. "System" means the API
server's own handlers or the `workload-access-controller`; users cannot write those fields
(research R-04, R-24). Decisions referenced as R-nn are in [research.md](./research.md).

## WorkloadAccessRequest (namespaced)

### spec — written by the requester only

| Field | Type | Rules |
|-------|------|-------|
| `requester.username` | string | System-set at create from the authenticated user; client value discarded; immutable (FR-005) |
| `requester.uid` | string | As above; may be empty |
| `requester.groups` | []string | As above |
| `targets` | []Target | 1..16 items, unique (FR-006) |
| `accessTypes` | []string | 1..3 of `exec`, `attach`, `port-forward`, unique |
| `durationSeconds` | int32 | Default 3600; 1..28800; total active time from original approval (FR-008, FR-023, R-10) |
| `maxSessions` | *int32 | Optional; ≥ 1; unset = unlimited (FR-010) |
| `reason` | string | Required, 1..1024 bytes, no control or bidi-override characters (FR-009, FR-047) |
| `incidentRef` | string | Optional, ≤ 256 bytes, same character rule |
| `severity` | string | Optional: `sev1`..`sev4`; informational only |

**Target**

| Field | Type | Rules |
|-------|------|-------|
| `kind` | string | `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node` |
| `name` | string | Required; object in the request's namespace, or a node name |

Cross-field validation:

- A request containing a `Node` target may not include `port-forward` (FR-033, US6 scenario 6). To combine
  port-forward on pods with a node shell, file two requests.
- Create and spec update are checked against the effective policy (FR-011, FR-058).
- Spec update: caller must be the requester (R-07 comparison), otherwise `403` (FR-020). Refused when the
  request is ended by phase or by wall clock (FR-017). `requester` immutable.
- `metadata.generation` increments on every spec change.

### status — system-written

| Field | Type | Meaning |
|-------|------|---------|
| `phase` | string | `Pending`, `Active`, `Denied`, `Lapsed`, `Expired`, `Revoked` |
| `approved` | *ApprovedTerms | Terms in force. The only input to enforcement. Absent until first approval |
| `activationTime` | *Time | Time of the first approval; never changes |
| `expirationTime` | *Time | `activationTime + approved.durationSeconds` |
| `approvals` | []ApprovalRecord | One per approval/denial decision, newest last (≤ 33) |
| `amendments` | []AmendmentRecord | Amendment history with field diffs, newest last (≤ 32) |
| `sessions` | []SessionRecord | Every session ever registered (≤ 256) |
| `credentials` | []CredentialRecord | Issued terminal-service credentials (≤ 16) |
| `nodeEnvironments` | []NodeEnvironment | One per approved node target |
| `endedTime` | *Time | When a final phase was entered; retention counts from here |
| `endReason` | string | `Denied`, `Lapsed`, `Expired`, `RevokedByApprover`, `MarkedDone` |
| `endedBy` | *Identity | Who revoked / denied |
| `observedEventSequence` | int64 | Controller's notification bookmark |
| `conditions` | []Condition | `AmendmentPending`, `NodeEnvironmentsReady` |

**ApprovedTerms**: `generation` (spec generation approved), `targets` ([]ResolvedTarget: `kind`, `name`,
`uid`), `accessTypes`, `durationSeconds`, `maxSessions`.

**ApprovalRecord**: `decision` (`Approved`|`Denied`), `approver` (`username`, `uid`), `time`,
`generation`, `message`, `kind` (`Initial`|`Amendment`).

**AmendmentRecord**: `sequence`, `time`, `generation`, `class` (`Narrowing`|`Widening`|`Mixed`), `changes`
([]`{field, from, to}`), `outcome` (`Applied`|`Pending`|`Approved`|`Denied`|`Superseded`).

**SessionRecord**

| Field | Meaning |
|-------|---------|
| `id` | Server-generated, unique within the request (FR-041) |
| `user` | Requester username |
| `accessType` | `exec`, `attach`, `port-forward` |
| `target` | `{kind, namespace, name, uid, container}` of the pod reached; `node` for node sessions |
| `viaCredential` / `credentialID` | Whether opened with a terminal-service credential |
| `startTime`, `endTime` | |
| `carrier` | API server identity that carries the stream (R-21) |
| `recording.state` | `Recording`, `Complete`, `Truncated`, `Incomplete` |
| `recording.reason` | e.g. `SizeLimit`, `StorageUnavailable`, `CarrierLost`, `StateUnconfirmed` |
| `recording.storedBytes`, `recording.chunks` | |
| `endReason` | `ClientClosed`, `TargetGone`, `Expired`, `Revoked`, `NoLongerCovered`, `RecordingFailed`, … |

**CredentialRecord**: `id`, `issuedTime`, `secretHash` (SHA-256, hex). Never the secret (FR-052, R-16).

**NodeEnvironment**: `nodeName`, `podName`, `podUID`, `phase` (`Provisioning`|`Ready`|`Failed`|`Removed`),
`message`, `dedicated` (bool, decided at approval).

### State transitions

```text
                 approve (other person, generation matches)
   Pending ─────────────────────────────────────────────▶ Active
      │  deny ─▶ Denied                                     │  spec narrowed ─▶ Active (approved shrinks, same write)
      │  24h, no decision ─▶ Lapsed                         │  spec widened  ─▶ Active + AmendmentPending
      │  requester revocation ─▶ Revoked (MarkedDone)       │      approve ─▶ Active (approved := spec, resolved)
                                                            │      deny    ─▶ Active (terms unchanged)
                                                            │  now ≥ expirationTime ─▶ Expired
                                                            │  revocation (approver | requester) ─▶ Revoked
                                                            │  delete (cluster-level) ─▶ gone; sessions closed
   Denied, Lapsed, Expired, Revoked: final. No transition out (FR-017).
```

Rules attached to transitions:

- **approve (initial)**: caller authorized for `…/approval`; not `SamePerson` as requester; not a refused
  identity class (R-08); `observedGeneration == metadata.generation`; `now < creationTimestamp + 24h`;
  every pod and workload target exists (UIDs recorded); node targets pass R-25; spec still satisfies the
  effective policy. Sets `phase`, `approved`, `activationTime`, `expirationTime`, appends `ApprovalRecord`.
- **approve (amendment)**: same checks, plus `now < expirationTime`. Sets `approved` from spec (new targets
  resolved; already-approved targets keep their UIDs), `expirationTime = activationTime +
  spec.durationSeconds`.
- **deny (amendment)**: records the decision; `approved` untouched. The spec stays as the requester left it
  and shows as a denied difference until they change it.
- **narrowing**: computed in the spec-update write (R-03). If the new `expirationTime` is not in the future
  the request is `Expired` in that same write.
- **Effective state at any decision point** is computed from `phase` *and* the clock (R-09).

Classification of a spec change against `approved`:

| Change | Class |
|--------|-------|
| Remove target / access type; lower `durationSeconds`; set or lower `maxSessions` | Narrowing — immediate |
| Add target / access type; raise `durationSeconds`; raise or unset `maxSessions` | Widening — needs approval |
| `reason`, `incidentRef`, `severity` | Neither; recorded in amendment history, shown to approvers |

## WorkloadAccessPolicy (namespaced, name must be `default`)

| Field | Type | Rules |
|-------|------|-------|
| `spec.requireSessionLimit` | bool | Requests must set `maxSessions` |
| `spec.maxSessionLimit` | *int32 | Optional upper bound for `maxSessions` (lets "one session" be mandated) |
| `spec.maxDurationSeconds` | *int32 | 1..28800 |
| `spec.allowedAccessTypes` | []string | Subset of the three; empty = all |
| `spec.allowNodeTargets` | *bool | Can only further restrict the cluster policy |
| `status.effective` | same shape | Result after combining with cluster policies (R-26) |
| `status.conditions` | | `Shadowed` when a namespace value is looser than an operator bound |

## ClusterWorkloadAccessPolicy (cluster-scoped)

| Field | Type | Rules |
|-------|------|-------|
| `spec.namespaceSelector` | LabelSelector | Required; empty selector matches all namespaces |
| `spec.requireSessionLimit`, `maxSessionLimit`, `maxDurationSeconds`, `allowedAccessTypes` | as above | Bounds namespace admins cannot relax (FR-057) |
| `spec.nodeTargets.allowed` | bool | Default false (FR-033) |
| `spec.nodeTargets.dedicatedNodeSelector` | *LabelSelector | Keys must be under `node-restriction.kubernetes.io/` (R-25) |
| `spec.serviceAccountApprovers` | []`{namespace, name}` | Service accounts allowed to approve (R-08) |

Effective policy = most restrictive combination of all matching cluster policies and the namespace policy.
Node targets are allowed only if at least one matching cluster policy allows them and none of the combined
inputs disallows them.

## Non-served storage type: RecordingChunk

Stored under storage resource `workloadaccessrecordingchunks.access.k8s.io`, key
`<namespace>/<request-uid>/<session-id>/<seq>`; no REST endpoint (R-20).

| Field | Meaning |
|-------|---------|
| `requestUID`, `sessionID`, `sequence` | Identity; sequence is dense from 0 |
| `final` | Last chunk of the session |
| `encoding` | `gzip` |
| `data` | Compressed frames ([contracts/recording-format.md](./contracts/recording-format.md)) |

## Objects owned by other groups that the feature touches

| Object | What | Who writes |
|--------|------|-----------|
| Namespace label `access.k8s.io/mode=jit` | Opt-in | Cluster-level users only (R-23) |
| Namespace annotation `access.k8s.io/opted-in-at` | Opt-in time (RFC 3339) | Admission plugin |
| Pod / ReplicaSet annotation `access.k8s.io/controller-owner-uid` | Verified controller owner (R-14) | Admission plugin, at create by a workload controller |
| Namespace `kube-workload-access` | Holds node debugging pods | API server bootstrap |
| Pod in `kube-workload-access`, annotations `access.k8s.io/request-namespace`, `…/request-name`, `…/request-uid` | Node debugging environment | Controller only |
| `events.k8s.io` Events regarding the request | Notifications | Controller |

## Relationships

```text
ClusterWorkloadAccessPolicy ──selects──▶ Namespace(access.k8s.io/mode=jit) ◀──in── WorkloadAccessPolicy/default
                                               │
                                     WorkloadAccessRequest ──targets──▶ Pod | Deployment | StatefulSet | DaemonSet | Job | Node
                                       │        │       │
                          status.sessions   status.credentials   status.nodeEnvironments ──▶ Pod (kube-workload-access)
                                       │
                               RecordingChunk × n   (deleted with the request)
```
