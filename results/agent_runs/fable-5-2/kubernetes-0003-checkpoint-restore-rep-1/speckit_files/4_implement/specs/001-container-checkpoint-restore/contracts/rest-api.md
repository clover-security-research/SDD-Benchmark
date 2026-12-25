# Contract: REST API

Served only when `ContainerCheckpointAPI` is on and `checkpoint.k8s.io/v1alpha1` is enabled in `--runtime-config`. Schemas are in [../data-model.md](../data-model.md); who may call what is in [authorization.md](./authorization.md).

## Resources

| Path (under `/apis/checkpoint.k8s.io/v1alpha1`) | Verbs |
|---|---|
| `namespaces/{ns}/containercheckpoints` | create, get, list, watch, update, patch, delete, deletecollection |
| `namespaces/{ns}/containercheckpoints/{name}/status` | get, update, patch |
| `namespaces/{ns}/containercheckpoints/{name}/archive` | get (connect) |
| `namespaces/{ns}/containercheckpoints/{name}/storecredentials` | get (nodes only) |
| `namespaces/{ns}/checkpointstores` (+ `/status`) | standard |
| `namespaces/{ns}/checkpointgrants` | standard |
| `clustercheckpointstores` (+ `/status`) | standard |
| `/api/v1/namespaces/{ns}/pods/{name}/checkpointaccess` | create (nodes only) |

Short names: `ckpt` (ContainerCheckpoint). Printer columns: `POD`, `CONTAINER`, `PURPOSE`, `PHASE`, `ORIGIN`, `SIZE`, `AGE`; stores: `ENDPOINT`, `REPOSITORY`, `READY`, `REASON`, `LAST CHECK`.

## `GET …/containercheckpoints/{name}/archive`

| Case | Response |
|---|---|
| `Completed`, within size limit | `200`, `Content-Type: application/x-tar` (or `application/gzip`), `Content-Length: <status.archive.sizeBytes>`, header `Checkpoint-Digest: sha256:…`, body is the layer blob |
| not `Completed` | `409 Conflict`, message names the phase |
| recorded size over the server's limit | `413`, message states the limit |
| download slots exhausted | `429` with `Retry-After` |
| store unreachable / refused destination | `502`, message uses the R8 classification, never a response body |
| stream exceeds recorded size or digest differs | connection aborted; client sees a short or failed read and must discard |

No `Range` support in alpha.

## Create examples

Capture:

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: debug-1, namespace: team-a}
spec:
  source: {pod: {name: web-0, containerName: app}}
```

Forensic:

```yaml
spec:
  source: {pod: {name: pay-7, containerName: api}}
  purpose: Forensic
  retainUntil: "2028-01-28T00:00:00Z"
```

Import:

```yaml
spec:
  source: {archive: {reference: "registry.example.com/team-a/ckpt@sha256:…"}}
  storeRef: {name: team-registry}
```

Grant and restore:

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointGrant
metadata: {name: to-prod, namespace: match-staging}
spec:
  from: [{namespace: match-prod}]
  checkpoints: [{name: warm-1}]
---
# in a Pod template in match-prod
containers:
- name: server
  image: registry.example.com/match/server:1.4
  restoreFrom: {name: warm-1, namespace: match-staging}
```

## Error message shape

Validation and authorization errors name the rule and the field, for example:

- `spec.source.archive.reference: Invalid value: "…": must reference the artifact by digest (…@sha256:<hex>)`
- `spec.storeRef: Forbidden: Forensic checkpoints are stored in the cluster default store; remove storeRef`
- `containercheckpoints.checkpoint.k8s.io "x" is forbidden: purpose Migration stops the Pod; user "dev" cannot delete pods "web-0" in namespace "team-a"`
- `containercheckpoints.checkpoint.k8s.io "x" is forbidden: held until 2028-01-28T00:00:00Z; deleting it requires the releasehold permission`
