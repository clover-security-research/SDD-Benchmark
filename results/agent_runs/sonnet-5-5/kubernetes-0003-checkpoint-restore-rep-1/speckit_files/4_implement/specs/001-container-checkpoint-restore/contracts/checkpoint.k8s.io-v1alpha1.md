# Contract: checkpoint.k8s.io/v1alpha1

Fields: see [data-model.md](../data-model.md).

## Endpoints

| Path | Verbs | Notes |
|------|-------|-------|
| `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints` | create, get, list, watch, update, patch, delete | Field selector `status.nodeName` supported for kubelet watches. |
| `.../containercheckpoints/{name}/status` | get, update, patch | Controller and the assigned node only. |
| `.../containercheckpoints/{name}/archive` | get | Streams `application/octet-stream`. Headers `X-Checkpoint-Digest` (manifest digest = `status.archive.digest`) and `X-Checkpoint-Layer-Digest` (sha256 of the streamed bytes). 409 if not `Completed`. 502 with redacted reason on registry error. |
| `.../checkpointstores` | CRUD + status | |
| `/apis/checkpoint.k8s.io/v1alpha1/clustercheckpointstores` | CRUD + status | Cluster operators only. |
| `.../checkpointrestoregrants` | CRUD | |

Discovery: group is absent when `ContainerCheckpointAPI` is off or the group is not enabled in `--runtime-config`.

## Admission-time (registry strategy) behaviour

- Create: reject unknown `purpose`; reject both/neither `source`; apply Forensic finalizer and `retentionPeriod` default in the same write; reject import references outside the store (FR-013); reject a second default cluster store.
- Update: reject any `spec` change except `ttlSecondsAfterCompletion` and `retainUntil`; `retainUntil` decrease rejected (422, message cites the current value); removal of `forensic-hold` finalizer by anyone except the checkpoint controller identity rejected.
- Delete of held checkpoint: accepted as deletion request, object persists with `deletionTimestamp`; warning header names the hold and `retainUntil`.

## Errors (actionable messages)

`PolicyNever`, `StoreNotReady`, `PodNotRunning`, `ContainerNotFound`, `SizeExceeded` carry which object and why; no response content from blocked destinations.

## Example

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: server-warm, namespace: match-staging}
spec:
  source: {podContainer: {podName: server-0, containerName: server}}
  purpose: Diagnostic
  ttlSecondsAfterCompletion: 0
```
