# Contract: `checkpoint.k8s.io/v1alpha1` REST API

Served only when `ContainerCheckpointAPI` is enabled **and** `--runtime-config=checkpoint.k8s.io/v1alpha1=true`. Fields and rules: [data-model.md](../data-model.md). Access rules: [access.md](./access.md).

## Resources

| Resource | Scope | Verbs | Subresources | Short name |
|---|---|---|---|---|
| `containercheckpoints` | Namespaced | create, get, list, watch, update, patch, delete, deletecollection | `status` (get, update, patch), `archive` (get) | `cckpt` |
| `checkpointstores` | Namespaced | all standard | `status` | |
| `clustercheckpointstores` | Cluster | all standard | `status` | |
| `checkpointrestoregrants` | Namespaced | all standard | — | |
| `checkpointpurposes` | — | virtual; authorisation checks only, never served | — | |

Selectable fields on `containercheckpoints`: `metadata.name`, `metadata.namespace`, `status.nodeName`, `status.phase`, `spec.purpose`.

`kubectl get` columns: `containercheckpoints` — NAME, POD, CONTAINER, PURPOSE, PHASE, SIZE, AGE (wide: NODE, STORE, RETAIN-UNTIL); stores — NAME, ENDPOINT, REPOSITORY, READY, REASON, AGE (cluster: DEFAULT).

## Examples

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: match-warm, namespace: match-staging}
spec:
  source:
    podContainer: {podName: match-7c9-abcde, containerName: server}
  storeRef: {kind: CheckpointStore, name: team-registry}   # omit for the cluster default
  purpose: Diagnostic                                      # default
  expiration: {policy: Never}                              # default: AfterTTL, 7d
status:
  phase: Completed
  nodeName: node-a
  podUID: 6e0c…
  captureTime: "2026-12-25T10:00:00Z"
  completionTime: "2026-12-25T10:00:41Z"
  archive:
    repository: registry.example.com/team/ckpt/match-warm
    reference: registry.example.com/team/ckpt/match-warm@sha256:aaaa…
    digest: sha256:bbbb…
    sizeBytes: 1288490188
  summary: {image: registry.example.com/match:v12, runtime: cri-o, processCount: 14}
  conditions:
  - {type: Ready, status: "True", reason: Completed}
```

```yaml
kind: ContainerCheckpoint            # import
spec:
  source:
    import: {reference: "registry.example.com/team/ckpt/ci-warm@sha256:cccc…"}
  storeRef: {kind: CheckpointStore, name: team-registry}
```

```yaml
kind: ContainerCheckpoint            # forensic
spec:
  source: {podContainer: {podName: payments-api-6f8-qwz, containerName: api}}
  purpose: Forensic
  retainUntil: "2028-01-29T00:00:00Z"   # defaulted to now + 90d if omitted
```

```yaml
kind: CheckpointStore
metadata: {name: team-registry, namespace: match-staging}
spec:
  endpoint: https://registry.example.com
  repository: team/ckpt
  credentialsSecretRef: {name: registry-robot}
status:
  lastProbeTime: "2026-12-25T10:01:00Z"
  conditions:
  - type: Ready
    status: "False"
    reason: AuthFailed
    message: 'GET https://auth.example.com/token: 401 Unauthorized: {"errors":[{"code":"UNAUTHORIZED",…'
```

```yaml
kind: CheckpointRestoreGrant
metadata: {name: promote-to-prod, namespace: match-staging}
spec:
  to: [{namespace: match-prod}]
  checkpointNames: [match-warm]
```

## Create / update / delete rules enforced by the API server

| Rule | Response |
|---|---|
| Not exactly one of `source.podContainer` / `source.import` | 422 |
| `import` without `storeRef`, without a digest, or outside the store's endpoint/repository (default store: outside `<repo>/<namespace>/`) | 422 where decidable from the object; otherwise `Failed/ImportReferenceInvalid` |
| `import` with purpose other than `Diagnostic` | 422 |
| `storeRef` to a `ClusterCheckpointStore` that is not the default | 422 / `Failed/StoreNotFound` |
| `Forensic` with a `storeRef` other than the default store, with `expiration`, or with `ownerReferences` | 422 |
| `retainUntil` on a non-forensic checkpoint | 422 |
| Requester lacks `request` on `checkpointpurposes/<purpose>` | 403 |
| Spec change other than `expiration` / `retainUntil` | 422 |
| `retainUntil` moved later without `extend`; moved earlier or cleared without `override` | 403 |
| `DELETE` (incl. `deletecollection`, namespace teardown, GC) of a `Forensic` checkpoint before `retainUntil` without `override` | 403 |
| Second `ClusterCheckpointStore` with `default: true` | 422 |
| Store `endpoint` not `https`, or with path/query/userinfo | 422 |
| Status update by a node: see [access.md](./access.md) | 403 |

Pod-side rules for `restoreFrom`: [pod-restore.md](./pod-restore.md).

## `archive` subresource

```text
GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive
```

| Case | Response |
|---|---|
| Phase `Completed`, caller authorised | `200`, `Content-Type: application/x-tar`, `Content-Length: <sizeBytes>`, `X-Checkpoint-Archive-Digest: sha256:…`, body = archive bytes |
| Phase not `Completed` | `409` naming the phase |
| `Forensic` and caller lacks `download` on `checkpointpurposes/forensic` | `403` |
| Download slots exhausted | `429` + `Retry-After` |
| Store missing / not reachable / egress refused | `502` or `503` with the reason; no upstream body is relayed |
| Upstream digest or length differs from status | stream aborted; server logs and counts the mismatch; the client's own digest check fails |

- The blob is fetched from the repository the server computes from the store, namespace and name, by `status.archive.digest`. Nothing else can be served through this path.
- No `Range` support. The request is long-running and exempt from the request timeout; it has an idle timeout instead.
- Audited as `get` on `containercheckpoints/archive`.

## Client surface

- Generated clientset, listers, informers and apply configurations under `staging/src/k8s.io/client-go`.
- Expansion `ContainerCheckpoints(ns).GetArchive(name) *rest.Request`, mirroring `Pods(ns).GetLogs`.
