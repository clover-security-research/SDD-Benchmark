# Contract: `access.k8s.io/v1alpha1` REST API

Served by kube-apiserver when `--feature-gates=WorkloadAccessRequests=true` and
`--runtime-config=access.k8s.io/v1alpha1=true`. Object schemas are in [../data-model.md](../data-model.md).

## Resources

| Path (under `/apis/access.k8s.io/v1alpha1/namespaces/{ns}/`) | Verbs | Notes |
|---|---|---|
| `workloadaccessrequests` | create, get, list, watch, update, patch, delete, deletecollection | `delete` is blocked by admission while the request is active or inside retention, unless the caller has the cluster-scoped permission. |
| `workloadaccessrequests/{name}/status` | get, update, patch | Controllers and operator only. No built-in namespace role grants it. |
| `workloadaccessrequests/{name}/approve` | create | Body `WorkloadAccessDecision`. |
| `workloadaccessrequests/{name}/deny` | create | Body `WorkloadAccessDecision`. |
| `workloadaccessrequests/{name}/revoke` | create | Body `WorkloadAccessDecision`. |
| `workloadaccessrequests/{name}/done` | create | Body `WorkloadAccessDecision`. Requester only. |
| `workloadaccessrequests/{name}/token` | create | Body `WorkloadAccessTokenRequest`. Requester only. Active only. |
| `workloadaccessrecordings` | create, get, list, watch, delete, deletecollection | Create only by `system:apiserver`. Update is always rejected. |
| `workloadaccesspolicies` | create, get, list, watch, update, patch, delete | The name must be `default`. |

Every collection supports label/field selectors and server-side apply, as standard. Field selectors on
`workloadaccessrequests`: `spec.requester.username`, `status.phase`. They are used by the authorizer
index and by `kubectl access list --mine`.

## `WorkloadAccessDecision` (request body)

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessDecision
observedGeneration: 3      # required for approve; ignored for revoke/done/deny-of-pending
reason: "LGTM, INC-4411"   # optional, ≤ 1024 chars
```

Response: `200` with the updated `WorkloadAccessRequest`.

## `WorkloadAccessTokenRequest`

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessTokenRequest
spec:
  expirationSeconds: 3600   # optional; clamped to [600, firstApproval+8h-now]
status:                      # response only
  token: "<jwt>"
  expirationTimestamp: "..."
  tokenID: "..."
```

## Decision handler semantics

| Action | Allowed from phase | Caller check | Effect |
|---|---|---|---|
| approve | Pending, or Approved with `AmendmentPending` | Not the requester (UID **and** username both differ), not in `system:workloadaccess` / `system:serviceaccounts` / `system:nodes`, `observedGeneration == generation`. If node targets are being added, the cluster-scoped `approve` on `nodetargets` is also required. | Binds UIDs of the targets now in scope. Sets `approvedScope := spec`. On first approval sets `approval` and `expirationTime`. Otherwise appends to `amendmentApprovals`. |
| deny | Pending → Denied. Approved with amendment → amendment dropped. | Same identity rules as approve. No generation check needed for Pending. | |
| revoke | Approved | Has `create` on `/revoke`. | → Revoked, `endedTime` set. |
| done | Pending or Approved | Caller is the requester. Grant identities rejected. | → Revoked (`decision.action=Done`). |

## Error contract (actionable messages)

| Situation | HTTP | `reason` | Message (template) |
|---|---|---|---|
| Self-approval | 403 | Forbidden | `requester "alice" cannot approve their own request; another approver must approve it` |
| Stale approval | 409 | Conflict | `request payments/war-x changed since you reviewed it (reviewed generation 3, current 4); run 'kubectl access describe war-x -n payments' and approve again`. `details.causes` carries the current generation. |
| Node target without permission | 403 | Forbidden | `approving node target "gpu-a17" requires 'approve' on nodetargets.access.k8s.io (resourceName "gpu-a17", "pool:gpu", or any) at cluster scope` |
| Non-requester update/done/token | 403 | Forbidden | `only the requester ("alice") may modify this request` |
| Over 8h / policy max | 422 | Invalid | `spec.duration: extension exceeds maximum active time of 8h0m0s from first approval (namespace policy: 4h0m0s)` |
| Policy requires session limit | 422 | Invalid | `spec.sessionLimit: required by WorkloadAccessPolicy payments/default (requireSessionLimit=true)` |
| Node + portforward | 422 | Invalid | `spec.verbs: node targets allow only exec and attach` |
| Terminal phase edit | 422 | Invalid | `request is Revoked; terminal requests cannot change, file a new request` |
| Delete in retention | 403 | Forbidden | `request payments/war-x retains session recordings until 2027-01-11T10:00:00Z; only a cluster operator may delete it earlier` |
| Recording update | 422 | Invalid | `workloadaccessrecordings are immutable` |

## Pod streaming endpoints (existing, behaviour change in JIT namespaces only)

`pods/{name}/exec`, `pods/{name}/attach`, `pods/{name}/portforward`. Changes in a JIT namespace when the
session is under a request:

| Situation | HTTP | Message |
|---|---|---|
| No covering request, no standing RBAC | 403 | Standard RBAC forbidden message, followed by the authorizer reason: `namespace "payments" requires just-in-time access; file a request with 'kubectl access request -n payments ...'` |
| Session limit reached | 403 | `session limit (1) reached for request payments/war-x` |
| Reservation write conflict / storage error / view not synced | 503 + `Retry-After: 1` | `could not register session for recording; retry` |
| Legacy SPDY client | 400 | `sessions under a WorkloadAccessRequest require websocket streaming (kubectl >= 1.31); upgrade kubectl or unset KUBECTL_REMOTE_COMMAND_WEBSOCKETS=false` |
| Session record cap | 403 | `session record limit (256) reached for request payments/war-x; file a new request` |
| Terminated mid-session | stream closed. kubectl prints the status error on the error channel. | `session ended: request payments/war-x was revoked` / `...expired` / `...target no longer in approved scope` / `recording could not be persisted` |

Non-JIT namespaces: no change of any kind (FR-002).

## Audit annotations on admitted sessions

`access.k8s.io/request: payments/war-x`, `access.k8s.io/request-uid`, `access.k8s.io/session-id`,
`access.k8s.io/session-index`, `access.k8s.io/approver: bob`, `access.k8s.io/auth-path: User|GrantCredential`.
