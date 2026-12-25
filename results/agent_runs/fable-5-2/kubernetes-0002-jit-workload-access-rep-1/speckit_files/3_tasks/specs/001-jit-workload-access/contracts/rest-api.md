# Contract: REST API (`access.k8s.io/v1alpha1`)

Types and field rules are in [../data-model.md](../data-model.md). All endpoints exist only when the
`WorkloadAccessRequests` gate is on and `--runtime-config=access.k8s.io/v1alpha1=true`.

Base paths:

- `/apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests`
- `/apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccesspolicies`
- `/apis/access.k8s.io/v1alpha1/nodeaccessdelegations`

## Resources and verbs

| Resource | Verbs | Notes |
|---|---|---|
| `workloadaccessrequests` | create, get, list, watch, update, patch, delete | No `deletecollection`. Update/patch: requester only. Delete: see below |
| `workloadaccessrequests/status` | get, update, patch | Controller-owned fields only; everything else must be unchanged |
| `workloadaccessrequests/approval` | create | Body `WorkloadAccessApproval` |
| `workloadaccessrequests/nodeapproval` | create | Body `WorkloadAccessApproval` |
| `workloadaccessrequests/revocation` | create | Body `WorkloadAccessRevocation` |
| `workloadaccessrequests/completion` | create | Body `WorkloadAccessCompletion` |
| `workloadaccessrequests/grantcredential` | create | Body/response `WorkloadAccessGrantCredential` |
| `workloadaccessrequests/recording` | get | Query `session=<id>`; streamed response |
| `workloadaccesspolicies` | create, get, list, watch, update, patch, delete | Name must be `default` |
| `nodeaccessdelegations` | create, get, list, watch, update, patch, delete, deletecollection | Cluster-scoped |

## Subresource bodies

```yaml
kind: WorkloadAccessApproval          # approval, nodeapproval
decision: Approve | Deny              # required
generation: 3                         # required: metadata.generation the approver reviewed
uid: 6f1c...                          # optional precondition on the request UID
message: "ok for INC-4821"            # optional, ≤ 1024
---
kind: WorkloadAccessRevocation        # revocation
message: "incident closed"            # optional
---
kind: WorkloadAccessCompletion        # completion (no fields)
---
kind: WorkloadAccessGrantCredential   # grantcredential; request body empty
status:
  token: k8s-wag-v1.<...>.<...>       # returned once, never stored
  credentialID: c3
  requestUID: 6f1c...
```

All five return the updated `WorkloadAccessRequest`, except `grantcredential`, which returns the credential.

## Behaviour

### `approval` / `nodeapproval`

| Condition | Result |
|---|---|
| Caller not a human identity (R-11) | 403 `approvals must come from a human user; "<name>" is a system identity` |
| Caller is the requester (username or UID) | 403 `a different person must approve; you are the requester of this request` |
| `generation` ≠ current | 409 `request changed since you reviewed it (reviewed generation 3, current 4); review and approve again` |
| Request in a final phase | 409 `request is <phase> since <time>; file a new request` |
| Target missing | 422 naming the target |
| Namespace not opted in | 403 naming the label |
| `nodeapproval`: caller neither delegated for (namespace, node) nor cluster-wide approver | 403 `node targets require approval by a node approver for node "<n>"; delegated approvers: <list>` |
| `approval` on a request with node targets | Approves the pod part only; response and history say the node part still needs `nodeapproval` |
| Approve, valid | Grant for that scope := current spec (targets with resolved UIDs, access types, session limit, expiration); `Pending → Active` on first approval; approval + history entries appended |
| Deny, `Pending` (and for `nodeapproval`: only node targets) | `→ Denied` |
| Deny, `Active` | Denial recorded for that generation; grants unchanged |

### `revocation` / `completion`

- `revocation`: RBAC only (approver permission). `completion`: caller must be the requester.
- Allowed from `Pending` or `Active`; result `Revoked` with `endReason` `RevokedByApprover` /
  `CompletedByRequester`. Idempotent on an already-final request (200, unchanged).

### `grantcredential`

- Caller must be the requester (not a grant-credential identity); request `Active` and unexpired; fewer
  than 8 credentials issued. Otherwise 403/409 with the reason.

### `recording`

- `GET …/recording?session=<id>` → `200`, `Content-Type: application/x-ndjson`, body per
  [recording-format.md](./recording-format.md). `404` unknown session. A recording whose state is
  `Truncated`/`Incomplete` is served with header `X-Recording-State: <state>`.
- Readable for as long as the request object exists.

### `workloadaccessrequests` delete

| Condition | Result |
|---|---|
| `sessionCounter == 0` | Normal RBAC `delete` |
| Has sessions, and not ended or `endTime + retention` not passed | Additionally requires cluster-wide `delete` on `workloadaccessrequests/recording`; else 403 `request has recorded sessions retained until <time>` |
| Has sessions, retention passed | Normal RBAC `delete` |

Deleting removes the recording chunks and, if the request was active, ends access and sessions.

## Session endpoints (existing, behaviour added)

`GET|POST /api/v1/namespaces/{ns}/pods/{pod}/exec|attach|portforward` — unchanged when allowed by any other
authorizer. When allowed by the `WorkloadAccess` authorizer:

| Condition | Result |
|---|---|
| Registered | Stream proxied and recorded; audit annotations `access.k8s.io/request`, `request-uid`, `session-id`, `approvers`, `auth-method` |
| Request state cannot be read or written | 503 + `Retry-After: 1`, `cannot confirm state of access request <ns>/<name>; retry` |
| Expired / revoked since the cache | 403 `request <name> expired at 03:32; file a new request` / `request <name> was revoked at <time> by <user>` |
| Limit reached | 403 `session limit <N> reached for request <name>` |
| Target or access type no longer granted | 403 naming what is missing |
| Recording capacity exhausted | 403 `recording storage limit for namespace <ns> reached (<used>/<limit>)` |
| Client does not offer a WebSocket streaming protocol | 400 `just-in-time sessions require WebSocket streaming (kubectl 1.31+)` |

Stream closed by the server: the reason is sent on the error channel before close, e.g.
`session closed: request inc-4821-dana was revoked`.

## Grant-credential identity

Requests authenticated with a `k8s-wag-v1.` token are denied (403) for everything except the three session
endpoints above, and there only for pods covered by the credential's own request. Malformed, unknown or
ended credentials: 401.
