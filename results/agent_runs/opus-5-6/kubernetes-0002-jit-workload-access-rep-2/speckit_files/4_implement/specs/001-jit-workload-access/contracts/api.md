# Contract: `access.k8s.io/v1alpha1`

Field rules and transitions are in [data-model.md](../data-model.md).

## Endpoints

Base: `/apis/access.k8s.io/v1alpha1/namespaces/{ns}`

| Resource | Verbs | Permission checked |
|---|---|---|
| `workloadaccessrequests` | get, list, watch, create, update, patch, delete, deletecollection | same verb |
| `workloadaccessrequests/approval` | POST | `create` on the subresource **and** `approve` on `workloadaccessrequests` |
| `workloadaccessrequests/end` | POST | `create` on the subresource, and be the requester **or** hold `revoke` on `workloadaccessrequests` |
| `workloadaccessrequests/token` | POST | `create` on the subresource, and be the requester |
| `workloadaccessrequests/status` | get, update, patch | same verb; writes also need it at cluster scope |
| `workloadaccesspolicies` | all standard | same verb |
| `workloadaccessrecordings` | get, list, watch, delete, deletecollection | same verb |
| `workloadaccessrecordingchunks` | get, list, delete, deletecollection | same verb |

Node targets also need `approve` on cluster-scoped `nodetargets.access.k8s.io` with the node's name. That resource
exists only in RBAC.

## File a request

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata:
  generateName: payments-
  namespace: payments-prod
spec:
  targets:
  - kind: Deployment
    name: checkout
  verbs: [exec, portforward]
  duration: 30m
  maxSessions: 3
  reason: "Checkout latency, need heap dump"
  incidentRef: INC-4821
  severity: sev2
```

`201`. Any `status` in the body is ignored. The response has a `Warning` header saying that sessions, including typed
input, are recorded.

## Decide

`POST .../workloadaccessrequests/{name}/approval`

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessApproval
spec:
  decision: Approve            # or Deny
  requestUID: 0d1c...          # required
  reviewedGeneration: 2        # required
  message: "ok, INC-4821"      # optional, up to 1 KiB
```

Applies to the pending request, or to the pending amendment if the request is active. Returns the updated request.

## End

`POST .../{name}/end` with `WorkloadAccessEnd` and optional `spec.message`. The recorded reason comes from the caller:
requester → `Completed` (`Withdrawn` while pending), others → `Revoked`. Ending an ended request returns 409.

## Get a grant token

`POST .../{name}/token` with an empty `WorkloadAccessTokenRequest`. Only the response contains:

```yaml
status:
  token: k8s-wag-v1....
  expirationTimestamp: "2026-12-25T11:00:00Z"
```

The token can be used only for `get`/`create` on `pods/{exec,attach,portforward}` allowed by that request. Browsers can use
the existing `base64url.bearer.authorization.k8s.io.<base64url(token)>` WebSocket subprotocol.

## Opening sessions

Existing pod endpoints, methods and protocols, unchanged. For a node target the requester may also `get` the debug pod while
the request is active, because `kubectl exec` does so first. New refusals:

| Case | Status | Message says |
|---|---|---|
| no covering active request | 403 | which verb and pod, and to file a request |
| session limit used up | 403 | limit, and to amend or refile |
| grant token out of scope, ended or expired | 401 or 403 | the token's request does not allow this (403 only) |
| shared recording storage full | 503, no `Retry-After` | which limit, and to contact the operator |
| recording cannot start | 503, `Retry-After: 1` | recording could not start |
| state cannot be read | 503, `Retry-After: 1` | retry |

A token whose id is unknown or past its own expiry fails authentication (401). A valid token used outside its request's
current state or scope is 403. Messages mention only the caller's own requests. Failure after the upgrade is reported on
the protocol's error stream with the close reason.

## Errors on requests

| Case | Status |
|---|---|
| namespace not in JIT mode | 403, with the required label |
| caller or original identity is a service or system identity | 403 |
| approver is the requester, by username or UID, directly or impersonating | 403 |
| no `approve` on a targeted node | 403, naming the node |
| outside policy | 422, with the allowed maximum |
| stale generation or UID, target replaced, or a lost race | 409, asking to review again |
| request already ended or lapsed | 409, asking for a new request |
| edit by someone other than the requester | 403 |
| delete before retention ends | 403, with the date |
| over 16 targets, 50 changes or the size limit | 422 |

## Built-in roles

| ClusterRole | Added rules |
|---|---|
| `view` | read requests, policies |
| `admin` | `view` rules; `approve`, `revoke`; create `/approval`, `/end`; write policies; get/list recordings and chunks, watch recordings |
| `workload-access-requester` | read, create, update, patch requests; read policies; create `/end`, `/token` |
| `workload-access-approver` | read requests, policies; `approve`, `revoke`; create `/approval`, `/end` |
| `workload-access-recording-reader` | read requests; get/list recordings and chunks, watch recordings |
| `system:controller:workload-access-controller` | what [R18](../research.md#r18-controller) needs, cluster-wide |

`edit` receives only what it aggregates from `view`.
