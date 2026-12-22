# Contract: Authorization

## Default role aggregation (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, added only when gate on)

| Role | `containercheckpoints` | `containercheckpoints/archive` | `containercheckpoints/status` | `checkpointstores` | `checkpointrestoregrants` | `clustercheckpointstores` |
|---|---|---|---|---|---|---|
| `view` | get, list, watch | — | get | get, list, watch | get, list, watch | — |
| `edit` | create, update, patch, delete, deletecollection, get, list, watch | get | get | get, list, watch | get, list, watch | — |
| `admin` | same as edit | get | get | all (create…deletecollection) | all | — |
| `checkpoint-responder` (ClusterRole, not aggregated) | create, get, list, watch, update, patch, **forensic** | get | get | — | — | — |
| `cluster-admin` | * | * | * | * | * | * |

`checkpoint-responder` also grants `get, list` on `pods` (all namespaces). It grants nothing on nodes, `nodes/proxy`, Secrets, or stores.

Non-forensic archive download by `edit`/`admin` is plain RBAC; forensic restrictions come from the admission plugin.

## Custom verb `forensic`

Checked by admission plugin `ContainerCheckpoint` via `authorizer.Authorize(user, verb=forensic, group=checkpoint.k8s.io, resource=containercheckpoints, namespace, name)`:

| Operation | Object | Requires `forensic` | Additional rule |
|---|---|---|---|
| CREATE | `purpose=Forensic` | yes | defaults `retainUntil`, adds `forensic-hold` finalizer, forces default store |
| UPDATE/PATCH (incl. metadata, finalizers) | Forensic | yes | `retainUntil` extend-only; removing `forensic-hold` only by controller SA after `retainUntil` |
| DELETE / DELETECOLLECTION item | Forensic, now < `retainUntil` | n/a | rejected for every user except the controller SA, unless `checkpoint.k8s.io/release-hold` annotation set by a user holding cluster-wide `forensic` |
| CONNECT `archive` | Forensic | yes | — |
| UPDATE `status` | Forensic | n/a | only controller SA / assigned kubelet |

Error format: `containercheckpoints "<name>" is forbidden: <user> cannot <action> forensic checkpoint <ns>/<name>: requires verb "forensic" on containercheckpoints.checkpoint.k8s.io (granted by ClusterRole checkpoint-responder)`.

## Controller roles (`controller_policy.go`)

- `system:controller:containercheckpoint-controller`: containercheckpoints (get/list/watch/update/patch/delete), `/status` (update/patch), checkpointstores & clustercheckpointstores (get/list/watch), `/status` (update/patch), checkpointrestoregrants (get/list/watch), pods (get/list/watch), `pods/eviction` (create), secrets (get — only resolves names referenced by stores; read through a namespaced lister keyed by reference), servicecidrs & nodes (list/watch, for destination policy), events (create/patch).
- Job controller role gains: containercheckpoints (create/get/list/watch/patch), `evictionrequests`/`evictions` per existing responder pattern.

## Node authorizer (`plugin/pkg/auth/authorizer/node`)

New vertex types: `containercheckpoint`, `checkpointstore`, `clustercheckpointstore`.

Edges:
- `containercheckpoint → node` when `status.nodeName=<node>` (capture).
- `pod → containercheckpoint` for each `restoreFrom` (restore).
- `containercheckpoint → checkpointstore → secret` (namespace store, via `storeRef` or `source.import.storeRef`).
- No edge to `clustercheckpointstore`'s Secret (kubelet uses its credential provider) — kubelet may `get` the ClusterCheckpointStore object only (endpoint/repository/CA).

Decisions:
- `get containercheckpoints` allowed iff path exists from object to node; if the path goes through a `pod → containercheckpoint` edge that crosses namespaces, additionally require `CheckpointRestoreGrant` predicate at decision time.
- `list/watch containercheckpoints` allowed only with field selector `status.nodeName=<node>`.
- `get secrets` via store path as above.

## NodeRestriction admission

- Kubelet may `update/patch containercheckpoints/status` only if the stored object's `status.nodeName` equals its node; it may not change `nodeName`, spec, or metadata; may not create/delete checkpoints or stores.

## Audit

No new audit machinery: all create/update/delete, grant changes, and `archive` CONNECTs are standard API requests audited with the requesting identity. Recommended audit-policy snippet in docs logs `containercheckpoints` with `purpose=Forensic` at `RequestResponse` minus `status.archive`.
