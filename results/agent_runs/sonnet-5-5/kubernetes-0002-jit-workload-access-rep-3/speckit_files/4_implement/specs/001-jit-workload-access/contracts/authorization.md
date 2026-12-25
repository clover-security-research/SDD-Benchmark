# Contract: Authorization

## Authorizer `WorkloadAccess`

- Enabled by listing `type: WorkloadAccess` (name `workload-access`) in the `AuthorizationConfiguration` file, before `RBAC`. Requires the feature gate. The flag mode list (`--authorization-mode=WorkloadAccess`) is also accepted for parity.
- Inputs: request attributes, namespace label, request object, pod and owner chain, all from informers.
- Output: `Allow` or `NoOpinion`. Never `Deny`. `NoOpinion` whenever caches are unsynced, the namespace is not JIT, the attributes are not pod exec/attach/portforward, the request is not Active, UID differs, the verb is not allowed, or the pod is not covered.
- HTTP verbs mapped: exec/attach `create` and `get`; portforward `create` and `get` (matches the existing `AuthorizePodWebsocketUpgradeCreatePermission` double check).
- Pods in JIT namespaces for which this returns NoOpinion fall through to the rest of the chain, so standing RBAC still applies until the operator removes it (migration guide).

## Namespace guard admission plugin

`WorkloadAccessNamespaceGuard` (gate-dependent, off unless enabled in `--enable-admission-plugins`):
1. Namespace create/update that adds, changes or removes `access.k8s.io/mode` requires `update` on `namespaces/workload-access-mode` (cluster scope).
2. Pods carrying label `access.k8s.io/request` may only be created by the controller identity.

## RBAC bootstrap roles (`bootstrappolicy`)

| Role (aggregation) | Grants |
|---|---|
| `admin` / `edit` aggregate | `workloadaccessrequests`: create, get, list, watch, update, patch; `/done`, `/credential` |
| `admin` aggregate (extra) | `approve` on `workloadaccessrequests`, `/approval`, `/revoke`, delete, `workloadaccessrequests/recording` get, policies get/list/watch |
| `view` aggregate | `workloadaccessrequests` get, list, watch (metadata and session list only) |
| `system:controller:workload-access-controller` | status writes, pods create/delete (labelled), events, namespaces get/list/watch, delete requests |
| `system:node-target-approver` (new ClusterRole, not bound by default) | cluster-scope `approve` on `workloadaccessrequests/node-targets` |

`edit` does not receive approve, delete or recording. `view` never receives recording.

## Operator steps (documented, not automated)

1. Enable the gate on apiserver and controller manager; enable the API in runtime-config.
2. Add `WorkloadAccess` to authorization config.
3. Enable the namespace guard plugin; add the controller user to PodSecurity exemptions.
4. Label namespaces and remove standing exec/attach/port-forward from their roles.
