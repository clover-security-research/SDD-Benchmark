# Contract: Authorization

## Custom verbs on `containercheckpoints.checkpoint.k8s.io`

| Verb | Checked when |
|---|---|
| `forensic` | Creating with `purpose: Forensic`; setting or extending `retainUntil` |
| `migrate` | Creating with `purpose: Migration` |
| `release-hold` | Removing a protected finalizer from a `Forensic` checkpoint, in addition to the time rule |

They are checked in the storage strategy, on every path that can change the field (`update`, `patch`, server-side apply), and are additional to `create`/`update`.

## Bootstrap roles (only when the gate is on)

| Role | Rules in `checkpoint.k8s.io` |
|---|---|
| `view` (aggregated) | `get,list,watch`: `containercheckpoints`, `checkpointstores` |
| `edit` (aggregated) | plus `create,update,patch,delete,deletecollection`: `containercheckpoints`; `get`: `containercheckpoints/archive`; `migrate` |
| `admin` (aggregated) | plus write on `checkpointstores` |
| `checkpoint-responder` (new ClusterRole, bound by the operator) | `get,list,watch,create,update,patch`: `containercheckpoints`; `get`: `containercheckpoints/archive`; `forensic` |
| `system:controller:container-checkpoint-controller` | checkpoints and status, `forensic`, `release-hold`, read Pods, Nodes, namespaces and stores, `get` Secrets, events |
| `system:controller:checkpoint-store-controller` | stores and status, read checkpoints, `get,update` Secrets, read Nodes, ServiceCIDRs, EndpointSlices and namespaces, write the policy ConfigMap |
| `system:controller:job-controller` | plus `create,get,list,watch,update` on `containercheckpoints`, and `migrate` |

No tenant role gets `*/status` or `clustercheckpointstores`. Tenants can use the default store without reading it. The API server reads stores and Secrets for downloads with its own loopback identity.

## Node authorizer

New graph edges. Reads follow a path to the requesting node.

```text
node <- containercheckpoint          while assigned and not terminal
node <- pod <- containercheckpoint   when restoreFrom names it AND namespaces match or the checkpoint permits it
containercheckpoint <- checkpointstore | clustercheckpointstore <- secret
```

| Resource | Node may |
|---|---|
| `containercheckpoints` | `get` by path; `list,watch` only with `status.nodeName=<self>` |
| `containercheckpoints/status` | `update,patch` if assigned to it |
| `checkpointstores`, `clustercheckpointstores`, `secrets` | `get` by path |
| `containercheckpoints/archive` | nothing |

- Changing `allowedRestoreNamespaces` recomputes the Pod edges. The kubelet also checks the list itself on every restore, using a live GET.
- Mirror Pods never create edges.
- A node cannot tell a forbidden checkpoint from a missing one; both are `403`.

## NodeRestriction

A node updating `containercheckpoints/status` must be `status.nodeName`; must not change `nodeName`, `podUID`, `store`, `destination`, `expirationTime` or `conditions`; must not modify a terminal checkpoint or an import. `archive.reference` must lie in `status.destination`.
