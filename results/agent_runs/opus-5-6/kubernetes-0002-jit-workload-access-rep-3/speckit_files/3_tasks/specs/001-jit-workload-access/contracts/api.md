# Contract: API

Group `access.k8s.io/v1alpha1`. Fields are in [data-model.md](../data-model.md). Everything here is absent when the gate is off.

## Endpoints

`N` = `/apis/access.k8s.io/v1alpha1/namespaces/{ns}`, `C` = `/apis/access.k8s.io/v1alpha1`.

| Method and path | Purpose |
|---|---|
| CRUD, watch `N/workloadaccessrequests` | File, read, change, delete. Short name `war` |
| POST `N/workloadaccessrequests/{name}/approval` | Approve or deny |
| POST `N/workloadaccessrequests/{name}/revocation` | Revoke or complete |
| POST `N/workloadaccessrequests/{name}/token` | Issue a grant token |
| PUT, PATCH `.../{name}/status` | Server only |
| GET, list, watch `N/workloadaccesssessions` | Session metadata |
| GET `N/workloadaccesssessions/{name}/recording` | Replay stream |
| CRUD `N/workloadaccesspolicies` | Policy |
| CRUD `C/nodeaccessdelegations` | Delegation |
| GET, list, delete `C/workloadaccessrecordingchunks` | Operators and controller only |

Field selectors on requests: `status.phase`, `status.requester.username`. On sessions: `spec.requestRef.uid`.

## Subresource bodies

```yaml
kind: WorkloadAccessDecision      # /approval
spec:
  requestUID: 6b1f...             # required
  generation: 3                   # required: the version reviewed
  decision: Approve               # or Deny
  message: "checked with on-call" # optional, up to 1024 characters
---
kind: WorkloadAccessRevocation    # /revocation
spec:
  requestUID: 6b1f...
  reason: Completed               # requester only; or Revoked
---
kind: WorkloadAccessToken         # /token
spec:
  requestUID: 6b1f...
status:                           # response only
  token: k8s-wat-v1....
  expirationTimestamp: "..."      # first approval + 8 hours
```

Dry run works for all but `/token`, where it is refused.

`/recording` returns `application/x-ndjson`: one header line (`version`, `sessionUID`, `verb`, `startTime`, `state`), then the decompressed frames. Content is **raw**; clients must neutralise control sequences before display. For port-forward only the header is returned, with `connections`. The subresource is long-running, so slow readers are not cut off.

## Authorization

Beyond ordinary RBAC, the handler checks:

| Operation | Extra check |
|---|---|
| Create request | Human identity; JIT namespace; caller may `get` each namespaced target |
| Update request `spec` | Caller is the requester |
| `/approval` | [Approval rules](../data-model.md#approval-rules) |
| `/revocation` | Caller is the requester, or has `create` on `/approval` in the namespace |
| `/token` | Caller is the requester with their own credentials and no impersonation; request active |
| `/recording` | For a non-delegated node session, the same permission cluster-wide |
| Write requests `/status` or sessions | Cluster-wide permission |
| Change JIT label or epoch | Cluster-wide `update namespaces` |

A target the caller may not `get` and a target that does not exist give the same message. For Nodes only existence is checked, since pods already show node names.

## Built-in roles

Added only with the gate on.

| Role | Requests | `/approval` | `/revocation` | `/token` | Sessions | `/recording` | Policy |
|---|---|---|---|---|---|---|---|
| `view` | read | - | - | - | read | - | read |
| `edit` | read, write | - | create | create | read | - | read |
| `admin` | read, write | create | create | create | read | get | read, write |
| `system:workload-access-requester` | read, write | - | create | create | read | - | read |
| `system:workload-access-approver` | read | create | create | - | read | - | read |
| `system:workload-access-recording-reader` | read | - | - | - | read | get | - |

"Write" on requests is still limited to the caller's own. `admin` holds everything in the last three roles, so RBAC escalation checks let a namespace admin grant them. No built-in namespace role includes delegations or chunks.

## Errors

| Situation | Code | Reason |
|---|---|---|
| Not a JIT namespace, not human, self-approval, not the requester | 403 | Forbidden |
| Policy violation | 403 | Forbidden, names `WorkloadAccessPolicy "default"` |
| Bad field, missing target, over 8 hours | 422 | Invalid |
| Stale generation or UID, recreated workload, final state | 409 | Conflict |
| Token limit reached | 429 | TooManyRequests, no `Retry-After` |
