# API Contract: workloadaccess.k8s.io/v1alpha1

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

This is the external contract. Client-visible behaviour, status codes and error shapes are fixed here; internal details are in the plan and research.

## Gate and registration

- Group `workloadaccess.k8s.io`, version `v1alpha1`. Served only when the `WorkloadAccessRequests` feature gate is enabled on kube-apiserver (FR-039, US8-1). When disabled, the group is absent from discovery and requests return `404`.
- Namespaced resources only. Cluster scope is not used by the request object (approval for node targets uses a cluster-scoped RBAC grant, not a cluster-scoped object).

## Resources and subresources

| Method and path | Purpose | Verb for RBAC | Serves |
|---|---|---|---|
| `GET /apis/workloadaccess.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests` | List requests in namespace. | `list` | FR-037 |
| `POST /apis/.../namespaces/{ns}/workloadaccessrequests` | File a request. Requester set by server. | `create` | FR-001 |
| `GET /apis/.../namespaces/{ns}/workloadaccessrequests/{name}` | Read one request, its grant, denial, counts. | `get` | FR-037 |
| `GET /apis/.../namespaces/{ns}/workloadaccessrequests?watch=true` | Watch requests and state changes. | `watch` | FR-042 |
| `PUT` or `PATCH /apis/.../workloadaccessrequests/{name}` | Update `spec` (narrow now; widen awaits approval). | `update` | FR-011, FR-012 |
| `PUT /apis/.../workloadaccessrequests/{name}/approval` | Approve (with `status.grant`) or deny (with `status.denial`). | `approve` on `workloadaccessrequests/approval` | FR-006 to FR-009 |
| `PUT /apis/.../workloadaccessrequests/{name}/status` | Mark `Done` (requester) or `Revoked` (approver). | `update` (done, by requester) or `approve` (revoke) | FR-016, FR-038 |
| `POST /apis/.../workloadaccessrequests/{name}/credentials` | Mint a request credential for an active request. | `create` on `workloadaccessrequests/credentials` (requester only) | FR-032 to FR-034 |
| `GET /apis/.../workloadaccessrequests/{name}/sessions` | List sessions opened under the request. | `get` on the request | FR-030 |
| `GET /apis/.../workloadaccessrequests/{name}/sessions/{session}/recording` | Replay data for one session, with offsets. | `get` on the request | FR-030, SC-006 |
| `GET /apis/.../workloadaccessrequests/{name}/events` | Event list (also available via watch). | `get` on the request | FR-042 |

Users with `view` in a namespace can `list`, `get`, `watch`, read sessions and recordings, and cannot approve, update or revoke (FR-037). A namespace admin can approve only in namespaces where they hold admin (FR-038, A15).

## Request body (create and update)

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata:
  name: exec-payments-api-7f9c   # example
  namespace: payments
spec:
  targets:
    - pod:
        name: payments-api-7f9c
    - workload:
        kind: Deployment
        name: payments-api
    - node:
        name: gpu-a17             # node targets allow exec and attach only
  verbs: [exec]                   # subset of exec, attach, port-forward
  duration: 30m                   # default 1h, max 8h
  reason: "Investigating p99 spike"
  incident: "INC-1234"            # optional
  severity: sev2                  # optional: sev1..sev4
  sessionLimit: 1                 # optional; required if policy says so
```

The server sets `spec.requester` (name, UID, groups) from the authenticated user. A client value is ignored. (FR-001)

## Status (read-only to clients except through the subresources above)

```yaml
status:
  phase: Active                   # Pending | Active | Denied | Lapsed | Expired | Revoked | Done
  grant:                          # written by the approval subresource only
    targets: [...]
    verbs: [exec]
    duration: 30m
    approver: {name: "alice", uid: "..."}
    approvedAt: "2026-12-24T10:00:00Z"
    approvedGeneration: 2
  denial:                         # written by the approval subresource only
    denier: {name: "bob", uid: "..."}
    reason: "Use a read-only role instead"
    deniedAt: "..."
  sessionCount: 1
  escalatedAt: null               # set for sev1 after 10 minutes with no decision
  recordingError: null
```

The effective grant and its end time are computed from `status.grant` and `spec` (research R-04; data-model "Effective grant"). The `status` view shows the computed `effectiveEnd` as a convenience. Clients must not rely on it for enforcement.

## Approval subresource

`PUT .../approval` body:

```yaml
decision: Approve                 # Approve | Deny
reason: ""                        # required for Deny
```

Responses:

| Status | When | Message (actionable) |
|---|---|---|
| `200 OK` | Approval or denial recorded. | Returns the updated request. |
| `403 Forbidden` | Approver is the requester. | `approver must differ from requester (FR-007)` |
| `403 Forbidden` | Node target with no pod from the namespace on the node, and the caller lacks cluster-scoped `approve`. | `node gpu-a17 runs no pod from namespace payments; only a cluster operator may approve it` |
| `403 Forbidden` | No `approve` in this namespace. | `no approve permission on workloadaccessrequests/approval in namespace payments` |
| `409 Conflict` | Another approval or update won the race (resourceVersion mismatch). | `request changed since it was read; re-read and retry` |
| `422 Unprocessable Entity` | Request is not `Pending` (or a change is not awaiting approval). | `request is Active; only Pending requests or pending changes can be approved` |

## Credentials subresource

`POST .../credentials` returns a token response (`expirationTimestamp` is the lesser of TTL and approvedAt + 8h). Refusals:

| Status | When | Message |
|---|---|---|
| `403 Forbidden` | Caller is not the requester. | `only the requester may obtain a credential for this request` |
| `409 Conflict` | Request is not `Active` (pending, denied, revoked, expired, done). | `request is Pending; a credential is issued only for an active request` |

## Session refusals (the pod subresource path)

Refused sessions return `403 Forbidden` when the authorizer denies, or the session gate's own refusal, with a message that names the rule:

| Message fragment | Cause | Serves |
|---|---|---|
| `no active workload access request covers pod payments/payments-api-7f9c for exec` | No covering grant. | FR-017, SC-002 |
| `request payments/exec-1 is Revoked` | Revoked, done or expired. | FR-020, SC-008 |
| `session limit 1 reached for request payments/exec-1` | Limit reached. | FR-019 |
| `session recording could not be established; session not started` | Recording failed at start. | FR-029 |
| `namespace payments is no longer labelled for just-in-time access` | JIT label removed. | A10 |

## Watch and events

The request is watchable. Every state change emits a request event (`Filed`, `Approved`, `Denied`, `Updated`, `Revoked`, `Done`, `Lapsed`, `Expired`, `Escalated`, `SessionStarted`, `SessionEnded`, `RecordingFailed`). Update events carry a field-level diff (FR-015).

## Audit annotations

Each approval, update, revocation and session start or end adds `workloadaccess.k8s.io/request`, `.../requester`, `.../approver`, and for sessions `.../session` to the audit event (FR-043). The annotation keys are part of this contract.

## Namespace policy (`WorkloadAccessPolicy`)

Namespaced, name `default`. Fields as in data-model "Namespace Policy". Writes require `update` on `workloadaccesspolicies` in the namespace (namespace admin). Violating requests are refused with the rule named (FR-036, SC-009).
