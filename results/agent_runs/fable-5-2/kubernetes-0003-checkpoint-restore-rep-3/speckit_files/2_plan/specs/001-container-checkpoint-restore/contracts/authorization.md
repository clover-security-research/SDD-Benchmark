# Contract: Authorization

## Default roles (bootstrap RBAC, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`)

Added only when the gate is on. All rules are in API group `checkpoint.k8s.io`.

| Role | Rules |
|---|---|
| `view` (aggregated) | `get, list, watch` on `containercheckpoints`, `checkpointstores` |
| `edit` (aggregated) | view rules, plus `create, update, patch, delete, deletecollection` on `containercheckpoints`; `create` on `containercheckpoints/diagnostic`, `containercheckpoints/migration`; `get` on `containercheckpoints/archive` |
| `admin` (aggregated) | edit rules, plus `create, update, patch, delete, deletecollection` on `checkpointstores` |
| `checkpoint-responder` (ClusterRole, not bound by default) | `get, list, watch` on `containercheckpoints` and core `pods`; `create` on `containercheckpoints` and `containercheckpoints/forensic`; `get` on `containercheckpoints/archive`; `get, update, patch` on `containercheckpoints/retention` |
| `system:controller:containercheckpoint-controller` | checkpoints and status: full; `pods`: get, list, watch, delete; stores: get, list, watch; `secrets`: get; `events`: create, patch |
| `system:controller:checkpointstore-controller` | stores and status: get, list, watch, update, patch; `secrets`: get; `events`: create, patch |
| `system:controller:job-controller` (addition) | `create, get, list, watch, delete` on `containercheckpoints`; `create` on `containercheckpoints/migration` |

Not granted to any namespace role: `containercheckpoints/forensic`, `containercheckpoints/retention`, `containercheckpoints/status`, `clustercheckpointstores` writes. `cluster-admin` has everything through `*`, including `delete` on `containercheckpoints/retention` (release or shorten a hold).

`checkpoint-responder` can read the memory of every workload that has not opted out. Bind it sparingly.

A custom role that should create checkpoints needs both `create` on `containercheckpoints` and `create` on the purpose permission.

## Admission plugin `ContainerCheckpoint`

Checks made with the requesting user's identity, in addition to the request's own RBAC check:

| Request | Check |
|---|---|
| CREATE `containercheckpoints` | `create` on `containercheckpoints/<purpose>` in that namespace |
| CREATE, `Migration` | also `delete` on `pods/<source pod>` |
| CREATE, `source.archive` | reference inside the named store (or the namespace's path in the default store) |
| UPDATE `containercheckpoints/retention`, value lower or removed | `delete` on `containercheckpoints/retention` |
| DELETE `containercheckpoints` under hold | refused |
| CREATE/UPDATE `clustercheckpointstores` with `default: true` | no other default exists |

It also fills `spec.source.pod.uid` on create when empty and the Pod exists.

## Nodes (`system:nodes`, node authorizer + `NodeRestriction`)

| Request by node N | Allowed when |
|---|---|
| `list`/`watch` `containercheckpoints` | field selector `status.nodeName=N` |
| `get` a `containercheckpoint` | it is assigned to N and not terminal, **or** a Pod bound to N restores from it and is entitled |
| `get` a `checkpointstore` | a checkpoint N may get names it |
| `get` a `secret` | (existing rules) **or** a store N may get names it |
| `update`/`patch` `containercheckpoints/status` | assigned to N; only node-owned fields change; `nodeName`, `podUID`, `imported`, `retainUntil` unchanged; phase does not leave a terminal value |
| anything else on these resources, including `/archive` and `clustercheckpointstores` credentials | denied |

"Entitled" means the Pod and checkpoint are in the same namespace, or the Pod's namespace is listed in `spec.sharedWith` and the checkpoint is not `Forensic`.

## Unchanged

`nodes/checkpoint` and the kubelet `/checkpoint/` endpoint keep their current authorization and behaviour, and do not consult `checkpoint.k8s.io/policy`.
