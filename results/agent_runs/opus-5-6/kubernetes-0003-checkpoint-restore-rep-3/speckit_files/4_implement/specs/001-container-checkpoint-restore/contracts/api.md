# Contract: Kubernetes API

Field rules are in [data-model.md](../data-model.md). The API is off unless the `ContainerCheckpointAPI` gate is on **and** `--runtime-config=checkpoint.k8s.io/v1alpha1=true` is set.

## Endpoints

Base: `/apis/checkpoint.k8s.io/v1alpha1`

| Resource | Verbs | Subresources |
|---|---|---|
| `namespaces/{ns}/containercheckpoints` | all standard | `status`, `archive` |
| `namespaces/{ns}/checkpointstores` | all standard | `status` |
| `clustercheckpointstores` | all standard | `status` |

Selectable fields on `containercheckpoints`: `metadata.name`, `metadata.namespace`, `status.nodeName`, `status.phase`.

Object-count quota works through the standard key `count/containercheckpoints.checkpoint.k8s.io`.

## Examples

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: warm-match, namespace: match-staging}
spec:
  source:
    pod: {podName: match-7d9f, containerName: server}
  allowedRestoreNamespaces: [match-prod]
  ttlSecondsAfterCompletion: 1209600
---
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: ci-warm, namespace: research}
spec:
  source:
    import: {reference: "registry.example.com/research/ckpt@sha256:<64 hex>"}
  storeRef: {name: team}
---
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata: {name: team, namespace: research}
spec:
  endpoint: registry.example.com
  repository: research/ckpt
  credentialsSecretRef: {name: registry-push}
---
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ClusterCheckpointStore
metadata: {name: platform}
spec:
  endpoint: registry.example.com
  repository: platform/checkpoints
  credentialsSecretRef: {namespace: checkpoint-system, name: push}
  isDefault: true
```

```yaml
# Pod template fragment
containers:
- name: server
  image: match:1.4
  restoreFrom:
    checkpoint: {name: warm-match, namespace: match-staging}
```

## `GET …/containercheckpoints/{name}/archive`

Authorized as `get` on `containercheckpoints/archive`.

| Response | When |
|---|---|
| `200`, `application/octet-stream`, `Content-Length`, `X-Kubernetes-Checkpoint-Digest: sha256:…` | Streaming. The last chunk is sent only after the digest matches |
| Connection ends before `Content-Length` | Digest mismatch or registry failure. **The body must be discarded** |
| `409 Conflict` | Checkpoint is not `Completed` |
| `404 NotFound` | No checkpoint |
| `429` with `Retry-After` | Download limit reached |
| `502`-class `Status`, reason only | Registry unusable; no remote content included |

No range requests in Alpha.

## Restore outcomes on Pods

| Condition | Container state | Message |
|---|---|---|
| Missing, not shared, or node not authorized | Waiting, `CheckpointNotReady` | Fixed: `checkpoint "<ns>/<name>" does not exist or is not available to namespace "<pod ns>"` |
| Accessible, not `Completed` | Waiting, `CheckpointNotReady` | Current phase |
| Cannot be restored | Waiting, `RestoreFailed`, retried with backoff | Names the setting, mount or image |

The first row must be byte-identical for all its causes, and must not differ in Event or metric. The container never falls back to its image entrypoint.
