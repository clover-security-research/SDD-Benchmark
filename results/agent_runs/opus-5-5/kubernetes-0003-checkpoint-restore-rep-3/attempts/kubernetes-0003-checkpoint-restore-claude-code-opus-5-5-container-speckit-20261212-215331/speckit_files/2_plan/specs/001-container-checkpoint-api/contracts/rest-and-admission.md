# Contract: REST endpoints, admission and validation errors

Base path: `/apis/checkpoint.k8s.io/v1alpha1`. Standard verbs (`get`, `list`, `watch`, `create`, `update`, `patch`,
`delete`, `deletecollection`) on every resource below unless restricted. All writes go through validation
(`pkg/apis/checkpoint/validation`) and the `ContainerCheckpoint` admission plugin
(`plugin/pkg/admission/checkpoint`, enabled by default when the gate is on).

## Endpoints

| Method | Path | Notes |
|---|---|---|
| CRUD | `/namespaces/{ns}/containercheckpoints[/{name}]` | |
| GET/PUT/PATCH | `/namespaces/{ns}/containercheckpoints/{name}/status` | Controller and assigned kubelet only (RBAC + node authorizer + NodeRestriction). |
| GET | `/namespaces/{ns}/containercheckpoints/{name}/archive` | Streams the archive tar. See below. |
| CRUD | `/namespaces/{ns}/checkpointstores[/{name}]`, `/status` | |
| CRUD | `/clustercheckpointstores[/{name}]`, `/status` | |
| CRUD | `/namespaces/{ns}/checkpointshares[/{name}]` | |

### `GET …/containercheckpoints/{name}/archive`

- Authorization: `get` on `containercheckpoints/archive` **and** `download` on
  `containercheckpointpurposes/<spec.purpose>`.
- Preconditions: `status.phase == Completed`, else `409 Conflict` "checkpoint <ns>/<name> is <phase>; download is
  available once it is Completed".
- Success: `200`, `Content-Type: application/x-tar`, `Content-Length: <status.archive.sizeBytes>`,
  `X-Checkpoint-Digest: <status.archive.digest>`, body = archive tar streamed from the store.
- Store errors: `502 Bad Gateway` with a Status whose message names the store and failing URL/HTTP status (no
  response body excerpt, no credentials); `DestinationNotAllowed` → `502` "store <kind>/<name> endpoint resolves to a
  blocked address (<host>)".
- Audit annotations: `checkpoint.k8s.io/purpose`, `checkpoint.k8s.io/archive-digest`.

## Admission / validation rules and their errors

Errors use `field.ErrorList` (422 Invalid) for object-local validation and `403 Forbidden` for authorization-style
checks done in admission. Messages below are the contract; wording can be refined but each must name the field,
the offending value and what to do.

| # | Operation | Rule | Response |
|---|---|---|---|
| A1 | create ckpt | Caller lacks `capture` on `containercheckpointpurposes/<purpose>` | 403 `user "<u>" cannot create <purpose> checkpoints in namespace "<ns>": requires verb "capture" on containercheckpointpurposes "<purpose>"` |
| A2 | update/patch/delete ckpt | Same as A1 for the object's purpose | 403, same shape with the verb used |
| A3 | create ckpt | `storeRef` empty, purpose ≠ Forensic, no default ClusterCheckpointStore | 422 `spec.storeRef: Required value: no default checkpoint store is configured; set spec.storeRef to a CheckpointStore in this namespace or ask a cluster operator to mark a ClusterCheckpointStore as default` |
| A4 | create ckpt | Forensic and no forensic store | 422 `spec.storeRef: … no forensic checkpoint store is designated; ask a cluster operator to set spec.forensic on a ClusterCheckpointStore` |
| A5 | create ckpt | `storeRef` names a ClusterCheckpointStore that is not default (non-forensic) / not forensic (forensic); or Forensic + CheckpointStore | 422 naming the allowed store(s) |
| A6 | create ckpt | Import reference outside allowed prefix, or not digest-pinned | 422 `spec.source.import.reference: Invalid value: "<ref>": must start with "<prefix>/" and be pinned by digest (@sha256:…)` |
| A7 | create ckpt | Forensic + import | 422 `spec.source.import: Forbidden: forensic checkpoints must capture a running container` |
| A8 | update ckpt | Any spec change other than `ttlSecondsAfterCompletion` (non-forensic) or `retainUntil` (forensic) | 422 `spec: Invalid value: field is immutable` |
| A9 | update ckpt | Forensic `retainUntil` decreased | 403 `spec.retainUntil can only be extended while the forensic hold is active (current <t>, requested <t'>)` |
| A10 | update ckpt | Held forensic: label/annotation change, or removal of `checkpoint.k8s.io/forensic-hold` finalizer by anyone other than the checkpoint controller after the deadline | 403 `forensic checkpoint <ns>/<name> is held until <t>; <what> cannot be changed` |
| A11 | delete ckpt | Held forensic | 403 `forensic checkpoint <ns>/<name> is held until <t> and cannot be deleted` |
| A12 | create/update ClusterCheckpointStore | Second `default: true` or second `forensic: true` | 422 `spec.default: Invalid value: true: ClusterCheckpointStore "<other>" is already the default store` |
| A13 | delete ClusterCheckpointStore | Referenced by a held forensic checkpoint | 403 naming one referencing checkpoint and the count |
| A14 | create/update store | Endpoint not `https://host[:port]` (or `http` without `insecure`), IP literal in loopback/link-local, Secret ref in another namespace (namespaced store) | 422 with field path |
| A15 | create/update CheckpointShare | Neither/both of names/selector; empty selector; own namespace in consumers | 422 with field path |
| A16 | create Pod | `restoreFrom` on init/ephemeral container | 422 `spec.initContainers[0].restoreFrom: Forbidden: restoreFrom is only supported on regular containers` |
| A17 | create Pod, gate off | `restoreFrom` silently dropped (standard disabled-field handling) | — |
| A18 | update ckpt status by kubelet | Not assigned to node, or changes `nodeName`/spec/metadata | 403 from node authorizer / NodeRestriction |
| A19 | status update | Phase regression (e.g. `Completed`→`Uploading`) | 422 `status.phase: Invalid value: transition from <a> to <b> is not allowed` |

## Field selectors

`containercheckpoints`: `metadata.name`, `metadata.namespace`, `spec.purpose`, `status.phase`, `status.nodeName`.

## Events (reason → object)

ContainerCheckpoint: `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`.
Pod: `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`, `RestoreSettingsExceedPod`.
