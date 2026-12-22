# Contract: Authorization, admission and node scoping

## Bootstrap RBAC (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, gated on `ContainerCheckpointAPI`)

The rules are added only when the gate is on. `testdata/cluster-roles-featuregates.yaml` is updated accordingly.

| Role | `containercheckpoints` | `containercheckpoints/archive` | `checkpointstores` | `clustercheckpointstores` | `checkpointrestoregrants` |
|---|---|---|---|---|---|
| `view` (aggregate) | get, list, watch | — | get, list, watch | — | get, list, watch |
| `edit` (aggregate) | + create, update, patch, delete, deletecollection, **capture** | get | get, list, watch | — | get, list, watch |
| `admin` (aggregate) | as edit | get | + create, update, patch, delete | — | + create, update, patch, delete |
| `checkpoint-responder` (new ClusterRole, all namespaces via ClusterRoleBinding) | get, list, watch, create, update, patch, **forensic** | get | — | get, list | — |
| `cluster-admin` | `*` | `*` | `*` | `*` | `*` |
| `system:controller:container-checkpoint-controller` | get, list, watch, update, patch, delete; `status`: update, patch | — | get, list, watch; `status`: update | get, list, watch; `status`: update | get, list, watch |
| `system:controller:job-controller` (added) | create, get, list, watch, **capture** | — | — | — | — |


`checkpoint-responder` also gets `pods`: get, list, watch.

`clustercheckpointstores` writes are cluster-admin only (FR-043). The responder role has no `pods` write, no `nodes`, no `nodes/proxy`, no `secrets` and no `capture` (FR-042). Its `update/patch` is only useful for raising `retainUntil`, because admission rejects everything else on held objects.

## Admission plugin `ContainerCheckpoint` (`plugin/pkg/admission/containercheckpoint`)

It is enabled by default in `pkg/kubeapiserver/options/plugins.go` and is a no-op when the gate is off. It uses the apiserver authorizer and informers for checkpoints, stores and grants.

| Operation | Condition | Decision / message |
|---|---|---|
| CREATE ckpt | `purpose ∈ {Diagnostic, Migration}` and user lacks `capture` | Forbidden: `creating a Diagnostic or Migration checkpoint requires verb "capture" on containercheckpoints in namespace "<ns>"` |
| CREATE ckpt | `purpose = Forensic` and user lacks `forensic` | Forbidden: `creating a Forensic checkpoint requires verb "forensic" on containercheckpoints (checkpoint-responder role)` |
| CREATE ckpt | `storeRef` empty and no default `ClusterCheckpointStore` | Invalid: `spec.storeRef: no default ClusterCheckpointStore exists; set storeRef or ask an operator to mark one default` |
| CREATE ckpt | `storeRef` names a missing store | Invalid: `spec.storeRef: CheckpointStore "<n>" not found in namespace "<ns>"` |
| CREATE ckpt | non-default cluster store, non-Forensic, ns not in `allowedNamespaces` | Forbidden: `ClusterCheckpointStore "<n>" does not allow namespace "<ns>"` |
| CREATE ckpt | import reference outside the store prefix | Invalid: `spec.source.import.reference must start with "<host>/<repo>/<ns>/"` |
| UPDATE ckpt | `retainUntil` changed by a user lacking `forensic` (the controller's one-time set is exempt) | Forbidden: `changing retainUntil requires verb "forensic"` |
| UPDATE ckpt | removes the `checkpoint.k8s.io/forensic-hold` finalizer and requester ≠ controller SA | Forbidden: `forensic hold is active until <t>; only the container-checkpoint controller releases it` |
| DELETE ckpt | Forensic and (`retainUntil` unset or in the future) | Forbidden: `ContainerCheckpoint <ns>/<n> is under forensic hold until <t>; it cannot be deleted before then` |
| CONNECT ckpt/archive | phase ≠ Completed | Conflict: `checkpoint <ns>/<n> is <phase>; only Completed checkpoints can be downloaded` |
| CONNECT ckpt/archive | Forensic and user lacks `forensic` | Forbidden: `downloading a Forensic checkpoint requires verb "forensic" on containercheckpoints` |
| CREATE/UPDATE ClusterCheckpointStore | `default=true` and another default exists | Invalid: `another ClusterCheckpointStore "<n>" is already default` |
| CREATE Pod | cross-ns `restoreFrom` without a matching grant | Forbidden (see [core-batch-api-additions.md](./core-batch-api-additions.md)) |

## Node authorizer (`plugin/pkg/auth/authorizer/node`)

New vertex types: `containerCheckpoint`, `checkpointStore`, `clusterCheckpointStore`.

| Edge | Added when | Grants the node |
|---|---|---|
| containerCheckpoint → node | `status.nodeName = node` | get checkpoint; update `containercheckpoints/status` |
| containerCheckpoint → pod (→ node) | Pod on node has `restoreFrom` to it, same namespace **or** a matching grant exists | get checkpoint |
| checkpointStore → containerCheckpoint | `storeRef` points at it | get store |
| clusterCheckpointStore → containerCheckpoint | as above | get store |
| secret → checkpointStore | `credentialsSecretRef` | get secret |
| secret → clusterCheckpointStore | `credentialsSecretRef` and `nodeCredentials=Secret` | get secret |

List/watch of `containercheckpoints` is allowed only with field selector `status.nodeName=<node>`. Nodes get no access to grants.

## NodeRestriction additions

On kubelet updates of `containercheckpoints/status`, NodeRestriction rejects:
- a change to `status.nodeName` or `status.podUID`
- a change to `status.archive` after it is set
- a phase transition not in the state machine (see [../data-model.md](../data-model.md))
- any update to a checkpoint whose `status.nodeName` ≠ node

## Audit (FR-045)

No new mechanism. Creates, CONNECT `archive`, grant writes and Pod annotation updates are ordinary API requests and are audited by the configured policy.
