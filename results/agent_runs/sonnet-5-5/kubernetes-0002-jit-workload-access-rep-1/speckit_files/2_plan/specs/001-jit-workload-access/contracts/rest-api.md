# Contract: REST API (`access.k8s.io/v1alpha1`)

Served only when gate `WorkloadAccessRequests` and `--runtime-config=access.k8s.io/v1alpha1=true` are set.

| Resource / subresource | Verbs | Who | Notes |
|---|---|---|---|
| `workloadaccessrequests` | create, get, list, watch, update, patch | create/update: requester role. Read: `view`+ | Create overwrites `status.requester` from the caller. Update of spec only by the requester (UID match), otherwise 403. Delete: see below. |
| `workloadaccessrequests/status` | update, patch | controller and apiserver only | Session bookkeeping goes through CAS on this subresource. |
| `workloadaccessrequests/approval` | update | `approve`/`deny`/`revoke` verbs on `workloadaccessrequests/approval` (in `admin`) | Body `{action: approve|deny|revoke, message}`. Pod/workload targets only. 403 if the request has a node target, naming `nodeapproval`. |
| `workloadaccessrequests/nodeapproval` | update | `approve` on `workloadaccessrequests/nodeapproval`, cluster-scoped binding only | Same body. Used when any target is a Node. |
| `workloadaccessrequests/token` | create | requester only (UID match) | Returns `{token, expirationTimestamp}`. 403 unless phase is `Active`. |
| `workloadaccesspolicies` | full CRUD | `admin` | Name must be `default`. |
| `workloadaccessrecordings` | get, list, watch | verb `get`/`list` on `workloadaccessrecordings` (in `admin`, **not** `view`) | Create/update by apiserver/controller identity only. |

## Error contract (FR-036)
Messages state the rule and the remedy, for example:
- `spec.duration: Invalid value: "9h": must be at most 8h; lower it, or ask a cluster operator if a longer window is needed`
- `policy default in namespace payments requires spec.maxSessions <= 1; set maxSessions: 1`
- `approver must differ from requester (UID match); ask another user holding workloadaccessrequests/approval`
- `request has a Node target; approval requires cluster-level workloadaccessrequests/nodeapproval`

## Deletion
`DELETE` on a request or recording returns 403 `retention not elapsed (retainUntil=<t>); deletion is allowed after that time` unless `now >= status.retainUntil`, or the caller is the controller or namespace controller identity.

## Status codes
201/200 success, 400 validation, 403 policy/four-eyes/retention/forbidden, 404 not found, 409 conflict (resourceVersion or already-terminal approval), 429 session limit reached at session open.
