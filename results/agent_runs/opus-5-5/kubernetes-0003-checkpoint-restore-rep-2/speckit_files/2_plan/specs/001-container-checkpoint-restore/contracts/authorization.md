# Contract: Authorization, Admission and Node Restrictions

Rationale: [research R2, R3, R5, R13, R15](../research.md).

## Custom verbs on `containercheckpoints` (checked by admission via the authorizer)

| Verb | Required for |
|---|---|
| `capture` | CREATE with `purpose: Diagnostic` (pod source) or any import |
| `migrate` | CREATE with `purpose: Migration` |
| `forensic` | CREATE with `purpose: Forensic` |
| `release` | shortening `spec.retainUntil` via `/retention` |

RBAC `create` on `containercheckpoints` is still required for every CREATE.

## Default roles (bootstrap policy, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`)

Aggregation rules apply only when the feature gate is enabled on the apiserver.

| Role | containercheckpoints | `/archive` | `/forensicarchive` | `/retention` | custom verbs | checkpointstores | clustercheckpointstores |
|---|---|---|---|---|---|---|---|
| `view` | get, list, watch | – | – | – | – | get, list, watch | – |
| `edit` | all standard | get | – | – | capture, migrate | get, list, watch | – |
| `admin` | all standard | get | – | – | capture, migrate | all | – |
| `checkpoint-responder` (ClusterRole, bind cluster-wide) | create, get, list, watch | – | get | get, update, patch | forensic | – | – |
| `system:controller:containercheckpoint-controller` | all + `status` | – | – | update | – | get, list, watch, `status` update | get, list, watch, `status` update |
| `system:controller:job` (added) | create, get, list, watch, delete | – | – | – | migrate | – | – |

`checkpoint-responder` also gets `get` on `pods`. Secrets read by the controller: `get` on `secrets` (cluster-wide,
controller role only). No default namespace role has `forensic`, `release`, or `/forensicarchive`.

## ContainerCheckpoint admission plugin

New plugin `plugin/pkg/admission/containercheckpoint`, enabled by default in the kube-apiserver plugin list, no-op
when the gate is off.

| Operation | Check | Error (example) |
|---|---|---|
| CREATE ContainerCheckpoint | purpose verb (table above) | `Forbidden: creating a Forensic checkpoint requires the "forensic" verb on containercheckpoints.checkpoint.k8s.io in namespace "payments"` |
| CREATE (pod source) | source Pod has `checkpoint.k8s.io/policy: Never` | `Forbidden: pod "payments/hsm-proxy-0" is annotated checkpoint.k8s.io/policy=Never; no checkpoint of any purpose can be taken` |
| CREATE (storeRef) | store exists in namespace | `Invalid: spec.storeRef.name: CheckpointStore "x" not found in namespace "team-a"` |
| CREATE (import) | reference within resolved store scope | `Invalid: spec.source.import.reference: "reg.other/x" is outside store CheckpointStore/team-reg (reg.example/team-a)` |
| DELETE ContainerCheckpoint | forensic and `retainUntil` unset/future | `Forbidden: forensic checkpoint "payments/evidence-1" is held until 2028-01-17T10:00:00Z` |
| CREATE/UPDATE ClusterCheckpointStore | second `default: true` | `Invalid: spec.default: another ClusterCheckpointStore ("primary") is already the default` |
| CREATE Pod | each `restoreFrom` (see research R5): cross-ns requires existing, non-forensic, granted; any forensic rejected | `Forbidden: spec.containers[0].restoreFrom: checkpoint "match-staging/warm-1" does not grant restore to namespace "team-b" (or does not exist); ask the owners of "match-staging" to add "team-b" to spec.restoreGrant.namespaces` |

The policy check also runs in the controller and kubelet (admission alone is racy with annotation edits).

## Strategy-level (always on) update rules

- Main resource UPDATE: spec immutable except `ttlSecondsAfterCompletion` and `restoreGrant` on non-forensic
  checkpoints; `retainUntil` changes are rejected here (use `/retention`).
- Forensic: removing `checkpoint.k8s.io/forensic-hold` before `retainUntil` →
  `Forbidden: metadata.finalizers: checkpoint.k8s.io/forensic-hold cannot be removed before retainUntil (…)`.

## Node authorizer graph (`plugin/pkg/auth/authorizer/node`)

New vertex types: `containerCheckpoint`, `checkpointStore`, `clusterCheckpointStore`. Edges:

| Edge | Added when | Grants kubelet |
|---|---|---|
| `containerCheckpoint → node` | `status.nodeName == node` and phase non-terminal | get checkpoint, update `/status` |
| `containerCheckpoint → pod` | Pod bound to node references it, permitted (same ns or granted), non-forensic | get checkpoint |
| `store → containerCheckpoint` | resolved store from `status.archive.store` | get store |
| `secret → store` | store `credentialsSecretRef` | get Secret |

Kubelet gets no list/watch on stores or Secrets; it may list/watch `containercheckpoints` only with field selector
`status.nodeName=<self>` (authorizer checks the selector like it does for Pods).

## NodeRestriction

For `containercheckpoints/status` from `system:node:<n>`:
- object `status.nodeName` must equal `<n>` (old and new);
- unchanged: `nodeName`, `sourcePodUID`, `maxArchiveSizeBytes`, `archive.store`, `archive.origin`, all `spec`;
- phase transitions allowed: `Pending→Capturing→Uploading→Completed`, any non-terminal → `Failed`.
Nodes may not create, delete or update the main resource. Pod status updates for `DisruptionTarget` reason
`CheckpointMigration` are allowed (existing pod status path).

## Unchanged

`nodes/checkpoint` and the kubelet `/checkpoint/` endpoint (FR-035).
