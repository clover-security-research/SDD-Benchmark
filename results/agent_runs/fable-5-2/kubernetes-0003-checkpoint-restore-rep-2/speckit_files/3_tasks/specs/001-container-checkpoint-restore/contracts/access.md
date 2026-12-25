# Contract: Access control

Covers FR-019, FR-022, FR-028 – FR-032, FR-039 – FR-043. Reasoning: [research.md](../research.md) R7, R8, R15.

## Default roles (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`)

All rules are in API group `checkpoint.k8s.io` and are added only when the gate is on.

| Role | Rules |
|---|---|
| `system:aggregate-to-view` | `get,list,watch` on `containercheckpoints`, `checkpointstores`, `checkpointrestoregrants` |
| `system:aggregate-to-edit` | view + `create,update,patch,delete,deletecollection` on `containercheckpoints`; `get` on `containercheckpoints/archive`; `request` on `checkpointpurposes` with resourceNames `diagnostic`, `migration` |
| `system:aggregate-to-admin` | edit + all write verbs on `checkpointstores`, `checkpointrestoregrants` |
| `checkpoint-responder` (ClusterRole, unbound) | `create,get,list,watch,update,patch` on `containercheckpoints`; `get` on `containercheckpoints/archive`; `request,download,extend` on `checkpointpurposes` resourceName `forensic`; `get,list,watch` on core `pods` |
| `system:controller:container-checkpoint-controller` | read `pods`, `nodes`, `secrets` (get), `servicecidrs`, `endpointslices`; all on the four kinds and their `status`; `request` on `checkpointpurposes/migration`; events; `evictions` status for the responder |
| `system:controller:job-controller` (addition) | `get,list,watch` on `containercheckpoints` |

Not granted to anyone by default: `override` on `checkpointpurposes`; any write on `clustercheckpointstores`; `containercheckpoints/status` for human roles. Cluster operators hold these through `cluster-admin`'s wildcard.

`view` cannot download (spec assumption 4). An admin grants download to a viewer with a Role on `containercheckpoints/archive`.

## Virtual permission checks

Performed with the request's user by the `ContainerCheckpoint` admission plugin and the `archive` handler, as a namespaced check in the checkpoint's namespace:

| Check | When |
|---|---|
| `request checkpointpurposes/<purpose>` | every create |
| `extend checkpointpurposes/forensic` | `retainUntil` moved later |
| `override checkpointpurposes/forensic` | `retainUntil` moved earlier or cleared; delete before `retainUntil` |
| `download checkpointpurposes/forensic` | `GET …/archive` of a forensic checkpoint |

## Cross-namespace restore

A Pod in namespace `B` may restore `A/X` iff `A == B`, or a `CheckpointRestoreGrant` in `A` has `B` in `spec.to` and `X` in `spec.checkpointNames`. `X` must not be `Forensic`. The identity that created the Pod is not consulted. Enforcement is in the node authorizer (below); there is no "allowed" verdict stored anywhere.

## Node authorizer (`plugin/pkg/auth/authorizer/node`)

For `system:node:<N>`:

| Request | Allowed when |
|---|---|
| `list`/`watch` `containercheckpoints` | field selector is exactly `status.nodeName=<N>` |
| `get` `containercheckpoints` `A/X` | `X.status.nodeName == N`; **or** a Pod bound to `N` has `restoreFrom` → `A/X` and the cross-namespace rule above holds |
| `update`/`patch` `containercheckpoints/status` `A/X` | `X.status.nodeName == N` |
| `get` `checkpointstores` / `clustercheckpointstores` | referenced by a checkpoint `N` may `get`, and that checkpoint is either a non-terminal capture assigned to `N` or a restore source for a Pod bound to `N` |
| `get` `secrets` | the credentials Secret of a store allowed by the previous row |
| anything on `checkpointrestoregrants`; create/delete of any checkpoint kind | never |

Edges are removed when the capture reaches a terminal phase, the Pod is deleted or unbound, or the grant stops matching.

## NodeRestriction admission (`plugin/pkg/admission/noderestriction`)

- Status updates by a node are accepted only if `status.nodeName` is the node, and `nodeName`, `podUID`, `archive.repository` are unchanged.
- Allowed phase moves by a node: `Pending → Capturing → Uploading → Completed`, any of these `→ Failed`. Terminal phases cannot be left.
- Mirror Pods with any `restoreFrom` are rejected.

## Things that deliberately need no new permission

- Restoring from a checkpoint in the Pod's own namespace (creating the Pod is enough).
- The legacy kubelet `/checkpoint` endpoint still needs `nodes/checkpoint`; nothing in this feature uses or grants it (FR-041).
