# Contract: admission, RBAC, node authorization

## Admission plugin `CheckpointPolicy` (`plugin/pkg/admission/checkpoint`)

Active only when `ContainerCheckpointAPI` is on. Added to the default-on list only after Alpha review. For Alpha it is off by default and enabled together with the gate by the same flag set in kube-apiserver. If the gate is on and the plugin is not enabled, the apiserver refuses to start. This prevents a silent hole in the security rules.

| Trigger | Rule | Rejection message (shape) |
|---|---|---|
| CREATE/UPDATE of Pods and workload templates (extractor shared with PodSecurity) with `restoreFrom.namespace` ≠ object namespace | SAR for submitting user: verb `restore`, `containercheckpoints`, namespace = target, name = referenced | `user "X" may not restore ContainerCheckpoint "ns/name": missing verb "restore" on containercheckpoints in namespace "ns"` |
| CREATE ContainerCheckpoint with `purpose: Forensic` | SAR: `create` on `containercheckpoints/forensic` | `purpose Forensic requires create on containercheckpoints/forensic` |
| UPDATE ContainerCheckpoint (Forensic) | `retainUntil` may not decrease; held finalizer may not be removed; unless user is `system:serviceaccount:kube-system:checkpoint-controller` and `now > retainUntil` | `retainUntil may only be extended until <date>` |
| DELETE ContainerCheckpoint (Forensic, before `retainUntil`) | Reject for everyone, including cluster-admin. The controller deletes only after it releases the hold | `held until <date>; deletion is refused` |

Strategy-level backstops (no identity): immutability of spec fields, `retainUntil` monotonic, `status.archive.reference` frozen after `Completed`.

## RBAC bootstrap policy (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy`)

| Role | Grants |
|---|---|
| `view` (aggregated) | get/list/watch on `containercheckpoints`, `checkpointstores` |
| `edit` (aggregated) | all verbs on `containercheckpoints`, get on `containercheckpoints/archive`, create on `containercheckpoints/forensic` is **not** granted, read on `checkpointstores` |
| `admin` (aggregated) | edit + all verbs on `checkpointstores`, `create` on `containercheckpoints/forensic`, `restore` on `containercheckpoints` (so an admin can grant it via RoleBinding) |
| `checkpoint-responder` (new ClusterRole, not aggregated) | create/get/list/watch/update on `containercheckpoints`, `create` on `containercheckpoints/forensic`, get on `containercheckpoints/archive`, get/list/watch on `pods`. **No** delete, **no** `nodes/*`, **no** secrets |
| `system:controller:checkpoint-controller` | Store/checkpoint reconcile verbs, status update, finalizers, read Secrets referenced by stores, read Pods |
| `system:controller:job-controller` | add `create` on `containercheckpoints` (Story 8) |
| Cluster operators only | `create/update/delete` on `clustercheckpointstores`. Never aggregated to namespace roles |

Notes: "edit has all verbs on checkpoints" (FR-024) is true at the RBAC layer, and the admission rules above remove the ability to defeat holds. Role testdata (`testdata/cluster-roles.yaml`, `cluster-role-bindings.yaml`, `controller-roles.yaml`) is regenerated and reviewed.

## Kubelet node authorization (`noderestriction` + `node` authorizer)

- Node `X` may `get/list/watch` `ContainerCheckpoint` only where `status.nodeName == X`, or where referenced by `restoreFrom` of a Pod bound to X (graph edge added in `plugin/pkg/auth/authorizer/node/`).
- Node may update `status` only of checkpoints with `status.nodeName == X`, and cannot write `status.archive.reference` or `status.nodeName`.
- Node may read the store credential Secrets only for stores of checkpoints it is capturing or restoring (graph edges checkpoint → store → secret).
- `NodeRestriction` rejects node-created checkpoints.
