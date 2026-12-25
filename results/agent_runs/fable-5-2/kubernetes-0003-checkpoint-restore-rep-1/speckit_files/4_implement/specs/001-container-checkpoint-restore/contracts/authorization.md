# Contract: Authorization

Group is `checkpoint.k8s.io` unless stated. Field definitions are in [../data-model.md](../data-model.md); reasons for each rule are in [../research.md](../research.md) R3–R5.

## Default roles (FR-030)

| ClusterRole | Rules |
|---|---|
| `view` (via `system:aggregate-to-view`) | `get list watch` on `containercheckpoints`, `checkpointstores`, `checkpointgrants`. **Not** `containercheckpoints/archive`. |
| `edit` (via `system:aggregate-to-edit`) | `create update patch delete deletecollection` on `containercheckpoints`; `get` on `containercheckpoints/archive`; `use` on `checkpointpurposes` names `diagnostic`, `migration`. |
| `admin` (via `system:aggregate-to-admin`) | all verbs on `checkpointstores`, `checkpointgrants`. |
| `checkpoint-responder` (cluster-wide, not aggregated, unbound by default) | `get list watch create update patch` on `containercheckpoints`; `get` on `containercheckpoints/archive`; `use` on `checkpointpurposes` name `forensic`; `get list watch` on core `pods`. No `delete`. |
| `system:controller:checkpoint-controller` | checkpoints and stores incl. `/status` and `/finalizers`; grants read; `get` Secrets; `get list watch delete` Pods; events. |
| `system:controller:job-controller` (addition) | `create get list watch delete` on `containercheckpoints`; `use checkpointpurposes/migration`; `evictions/status` update in `lifecycle.k8s.io`. |
| `cluster-admin` | unchanged; holds `releasehold` and `clustercheckpointstores` through `*`. |

Nobody but `cluster-admin` gets `clustercheckpointstores` write, `containercheckpoints/status`, `containercheckpoints/finalizers` or `releasehold` by default.

## Checks made in storage, after the verb check

All use the request's user and the server's authorizer. A failed check is `403 Forbidden` naming the missing permission.

| Request | Additional requirement |
|---|---|
| create, `purpose: P` | `use checkpointpurposes/<p>` in the namespace |
| create, `purpose: Migration` | `delete pods/<source.pod.name>` in the namespace |
| update changing `retainUntil` | `use checkpointpurposes/forensic` |
| update moving `retainUntil` earlier, or to the past | `releasehold containercheckpoints/<name>` |
| delete / deletecollection of a held checkpoint | `releasehold containercheckpoints/<name>` |
| update removing finalizer `checkpoint.k8s.io/archive` | `update containercheckpoints/finalizers` |

Validation (not authorization) rejects: Pod in another namespace (no such field); `Forensic` with `storeRef`; import with a purpose other than `Diagnostic`, without `storeRef`, without a digest, or outside the store's endpoint/repository; any change to other spec fields.

## Nodes

| Request by `system:node:N` | Allowed when |
|---|---|
| `list`/`watch containercheckpoints` | field selector is exactly `status.nodeName=N` |
| `get containercheckpoints/<x>` | assigned to N |
| `update`/`patch containercheckpoints/<x>/status` | assigned to N; `NodeRestriction` further limits the fields (R4) and forbids `phase: Completed` |
| `get containercheckpoints/<x>/storecredentials` | assigned to N and phase is `Pending`, `Capturing` or `Uploading` |
| `create pods/<p>/checkpointaccess` | Pod `p` is bound to N |
| anything on stores, grants, or store Secrets | never |

`checkpointaccess` evaluation, in order; steps 2–3 fail identically with `404`:

1. Container exists in the stored Pod and has `restoreFrom` — else `400`.
2. Referenced checkpoint exists.
3. Same namespace, or a `CheckpointGrant` in the checkpoint's namespace permits the Pod's namespace.
4. `phase == Completed` — else `409` with reason `CheckpointNotReady`.
5. Respond with reference, digest, size, summary and host-scoped credentials.

## Outcomes that must hold (tests assert these)

- `view` cannot download (SC-009).
- A user with `edit` cannot create `Forensic`, cannot change `retainUntil`, cannot delete a held checkpoint (US5).
- A responder cannot create `Diagnostic` or `Migration` (US5 scenario 6).
- A user with checkpoint create but no Pod delete cannot create `Migration` (US7 scenario 4).
- The namespace controller and garbage collector cannot remove a held checkpoint.
- A node cannot read or update a checkpoint assigned to another node, cannot get credentials for it, and cannot get `checkpointaccess` for a Pod on another node (FR-008).
- Without a grant, cross-namespace `checkpointaccess` is indistinguishable from a missing checkpoint (FR-018).
