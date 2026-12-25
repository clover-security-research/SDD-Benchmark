# Contract: Authorization, Authentication and Roles

## Authorizer (`ModeWorkloadAccess`)
- **Position**: after RBAC in the union. Added by `--authorization-mode=...,WorkloadAccess`, only when the gate is on.
- **Inputs**: attributes (user, verb, resource, subresource, namespace, name), the namespace label, the live state cache.
- **Allow iff all hold**:
  1. The resource is `pods/exec`, `pods/attach` or `pods/portforward` and the namespace has label `access.k8s.io/jit=required`.
  2. The user's UID equals `status.requester.uid` of a request with `phase=Active` and `now < status.activeUntil`.
  3. `spec.verbs` contains the matching verb.
  4. The pod is covered: it is directly named, or its ownership chain (Pod → ReplicaSet → Deployment, StatefulSet, DaemonSet, Job) matches `status.resolvedTargets` by **UID**, not just by an owner reference name.
  5. If the caller carries the grant-token marker, the marker's request is that covering request.
- **Otherwise**: `NoOpinion`. Never Deny.
- **State not synced** (`HasSynced()==false`): `NoOpinion` for all, so RBAC still decides.
- The chosen request name goes into the request context for session admission and audit.

## Grant-token authenticator and filter
- Validates signature, `aud`, `exp` and claims. Yields the requester's `user.Info` with `Extra["access.k8s.io/grant-request"]=<ns>/<name>/<uid>`.
- Filter: if the marker is present, allow only `create` on `pods/exec`, `pods/attach`, `pods/portforward`. Everything else returns 403 `grant tokens may only open sessions`. If the cache is not synced, or the request is not Active, return 403 `request state is not current; retry shortly`.

## Admission
- `plugin/pkg/admission/workloadaccess` (gated): validates that debug pods match the controller and approved-request rules, and supplies the PSA exemption callback.
- PSA: generic `ExemptionFunc(ctx, attrs) bool`, additive to existing static exemptions.

## Bootstrap RBAC (`bootstrappolicy`)
| Role | Rules |
|---|---|
| `admin` (via aggregation labels) | `workloadaccessrequests` all, `.../approval` `update`, `approve`/`deny`/`revoke`, `workloadaccesspolicies` all, `workloadaccessrecordings` `get,list,watch` |
| `edit` | none |
| `view` | `workloadaccessrequests` `get,list,watch`. **No** recordings. |
| `workload-access-requester` (new, namespace-bindable) | `workloadaccessrequests` `create,get,list,watch,update,patch`, `.../token` `create` |
| `system:controller:workload-access-controller` | requests (+status), recordings (delete), pods (create/delete labelled), events, namespaces (read) |

`workloadaccessrequests/nodeapproval` is in **no** bootstrap role. Operators bind it with a ClusterRole.
