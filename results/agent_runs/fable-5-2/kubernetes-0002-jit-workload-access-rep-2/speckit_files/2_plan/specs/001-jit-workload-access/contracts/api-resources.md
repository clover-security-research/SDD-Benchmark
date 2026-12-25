# Contract: `access.k8s.io/v1alpha1` REST API

Served only with feature gate `WorkloadAccessRequests` on and
`--runtime-config=access.k8s.io/v1alpha1=true`. Object shapes are in
[../data-model.md](../data-model.md). Paths are relative to `/apis/access.k8s.io/v1alpha1`.

## Resources and verbs

| Path | Verbs | Body | RBAC rule needed |
|---|---|---|---|
| `/namespaces/{ns}/workloadaccessrequests` | create, list, watch | `WorkloadAccessRequest` | `workloadaccessrequests` |
| `/namespaces/{ns}/workloadaccessrequests/{name}` | get, update, patch, delete | `WorkloadAccessRequest` | `workloadaccessrequests` |
| `…/{name}/approval` | create | `WorkloadAccessApproval` | `create` on `workloadaccessrequests/approval` |
| `…/{name}/revocation` | create | `WorkloadAccessRevocation` | `create` on `workloadaccessrequests/revocation` |
| `…/{name}/completion` | create | `WorkloadAccessCompletion` | `create` on `workloadaccessrequests/completion` |
| `…/{name}/token` | create | `WorkloadAccessTokenRequest` | `create` on `workloadaccessrequests/token` |
| `…/{name}/recording?sessionID={id}` | get | stream, `application/x-ndjson` | `get` on `workloadaccessrequests/recording` |
| `…/{name}/status` | get, update, patch | `WorkloadAccessRequest` | `workloadaccessrequests/status` (controller only) |
| `/namespaces/{ns}/workloadaccesspolicies[/default]` | full CRUD, watch | `WorkloadAccessPolicy` | `workloadaccesspolicies` |
| `/workloadaccessenrollments[/{namespace}]` | full CRUD, watch; `/status` | `WorkloadAccessEnrollment` | `workloadaccessenrollments` (cluster-scoped) |

No `deletecollection` on requests. Action subresources return the updated `WorkloadAccessRequest`,
except `token`, which returns `WorkloadAccessTokenRequest`.

## Behaviour beyond RBAC

RBAC decides who may call a route. These checks then apply whatever roles the caller holds.

### create / update `workloadaccessrequests`

| Condition | Result |
|---|---|
| Namespace has no enrolment | `403` "namespace \"{ns}\" is not enrolled for just-in-time access; a cluster operator must create WorkloadAccessEnrollment \"{ns}\"" |
| Client set `spec.requester` | ignored on create (overwritten); `422` if changed on update |
| Policy violated | `422` naming the policy field, e.g. "spec.sessionLimit: Required value: WorkloadAccessPolicy \"default\" requires a session limit (spec.sessionLimit.required)" |
| Node target, no debug image in enrolment | `422` "node targets are not configured for namespace \"{ns}\"" |
| Update by anyone but the requester | `403` "only the requester ({username}) may change this request" |
| Update when final, lapsed or expired by the clock | `409` "request is {phase} and can no longer be changed" |
| Extension beyond cap | `422` "spec.durationSeconds: total active time may not exceed {cap} from first approval" |

A narrowing update of an active request takes effect in that write. A widening update is stored and
reported as `ChangePending`; the grant is unchanged.

### `approval`

Evaluated inside a single storage write on the request.

| Condition | Result |
|---|---|
| Caller is `system:*`, a service account, unauthenticated, or a grant token | `403` "only human users may approve access requests" |
| Caller has the requester's username, or the same non-empty UID | `403` "the requester may not approve their own request" |
| `spec.requestUID` or `spec.observedGeneration` ≠ stored | `409` "the request changed after you read it (generation {g} → {g'}); review it again" |
| Request final, lapsed, expired, or active with nothing pending | `409` with the reason |
| That generation's change was already denied | `409` "this change was denied; the requester must propose it again" |
| Content fails current validation or current policy | `422` with the field |
| A node target is neither delegated to this namespace nor approvable by the caller cluster-wide | `403` "node \"{n}\" requires cluster-level approval (verb \"approve\" on nodeaccess.access.k8s.io)"; nothing is granted |
| `decision: Deny` on pending request | request becomes `Denied` |
| `decision: Deny` on active request with pending change | `ChangeDenied`; grant unchanged |
| `decision: Approve` | `status.approved := spec`; first approval sets `firstApprovalTime`; `expirationTime := firstApprovalTime + durationSeconds`; approver and time recorded by the server |

### `revocation` / `completion`

| Route | Extra check | Effect |
|---|---|---|
| `revocation` | request is active (else `409`) | `Revoked`; caller and time recorded |
| `completion` | caller is the requester (else `403`); request pending or active | `Done` |

New sessions are refused from the moment the write commits; open sessions close per
[session-streams.md](./session-streams.md).

### `token`

| Condition | Result |
|---|---|
| Caller is not the requester, or is a grant-token identity | `403` |
| Request not active | `409` "grant tokens are only issued for active requests" |
| OK | token returned once; only its hash is stored; the response body is not exposed to audit |

### `recording`

`sessionID` is required. Returns the session's chunks in order as one stream. `404` if the session
does not exist; a session still in progress streams what has been stored so far. There is no route
that lists or returns chunk objects, and no write route.

### delete `workloadaccessrequests/{name}`

Refused with `403` "request has recorded sessions and is retained until {time}" when the request
has sessions and its retention deadline has not passed, unless the caller is authorized to delete
`workloadaccessrequests` in all namespaces.

### `status`

Only controller-owned fields are honoured (see data model). Any other difference is silently
replaced by the stored value.

## Bootstrap roles

| Role | Rules |
|---|---|
| `system:aggregate-to-view` (adds to `view`, `edit`, `admin`) | get/list/watch `workloadaccessrequests`, `workloadaccesspolicies` |
| `system:aggregate-to-admin` (adds to `admin`) | create `workloadaccessrequests/approval`, `…/revocation`; get `…/recording`; all verbs on `workloadaccesspolicies` |
| `workload-access-requester` | create/get/list/watch/update/patch `workloadaccessrequests`; create `…/completion`, `…/token` |
| `workload-access-recording-reviewer` | get/list/watch `workloadaccessrequests`; get `…/recording` |
| `workload-access-node-approver` (cluster) | `approve` on `nodeaccess`; create `workloadaccessrequests/approval`, `…/revocation`; get/list/watch requests |
| `system:controller:workload-access-controller` | what the controller needs, including `…/status`, delete on requests, pods in `kube-node-debug`, events |

`view` does not receive `…/recording`. No namespace-bindable role receives `delete` or `…/status`.

## Table columns (`kubectl get war`)

`NAME`, `REQUESTER`, `PHASE` (computed with the server clock), `TARGETS` (node targets prefixed
`NODE:`), `VERBS`, `EXPIRES`, `SESSIONS` (`admitted/limit`), `SEVERITY`, `AGE`; wide adds
`APPROVER`, `INCIDENT`, `REASON`.
