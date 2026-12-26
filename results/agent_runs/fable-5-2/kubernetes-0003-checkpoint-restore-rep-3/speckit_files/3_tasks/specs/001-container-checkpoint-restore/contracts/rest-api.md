# Contract: REST API (`checkpoint.k8s.io/v1alpha1`)

Served only when the `ContainerCheckpointAPI` gate is on and the group version is enabled in `--runtime-config`. Field rules are in [data-model.md](../data-model.md).

## Resources

| Path | Verbs |
|---|---|
| `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints[/{name}]` | create, get, list, watch, update, patch, delete, deletecollection |
| `…/containercheckpoints/{name}/status` | get, update, patch |
| `…/containercheckpoints/{name}/retention` | get, update, patch |
| `…/containercheckpoints/{name}/archive` | get |
| `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/checkpointstores[/{name}]` (+ `/status`) | standard |
| `/apis/checkpoint.k8s.io/v1alpha1/clustercheckpointstores[/{name}]` (+ `/status`) | standard |

`containercheckpoints` supports field selectors `metadata.name`, `metadata.namespace`, `status.nodeName`, `status.phase`.

## Examples

Capture:

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: web-warm, namespace: staging}
spec:
  source:
    pod: {name: web-7d4f9, containerName: app}
  purpose: Diagnostic
  sharedWith: [production]
```

Import:

```yaml
spec:
  storeName: team-registry
  source:
    archive: {reference: "registry.example.com/team/ckpt@sha256:<64 hex>"}
```

Restore:

```yaml
apiVersion: v1
kind: Pod
spec:
  containers:
  - name: app
    image: registry.example.com/team/web:1.4
    restoreFrom: {name: web-warm, namespace: staging}
```

Store:

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata: {name: team-registry, namespace: staging}
spec:
  registry: registry.example.com
  repository: team/ckpt
  credentialsSecretRef: {name: team-registry-push}
```

## Create/update/delete outcomes

| Request | Result |
|---|---|
| Create, gate or group off | 404 |
| Create with both or neither of `source.pod` / `source.archive` | 422 |
| Create `Forensic` with `storeName`, `sharedWith` or `ttlSecondsAfterFinished` | 422 |
| Create, user lacks the purpose permission | 403 naming the missing permission |
| Create `Migration`, user may not delete the Pod | 403 |
| Create import, reference not digest-pinned | 422 |
| Create import, reference outside the store | 403 `ImportReferenceNotAllowed` |
| Create for a missing Pod / stopped Pod / unknown container | 201; object ends `Failed` with the reason |
| Update changing an immutable spec field | 422 |
| Update `sharedWith` on `Forensic` | 422 |
| Update `/retention` to a later date | 200 |
| Update `/retention` to an earlier date without the release permission | 403 |
| Delete under forensic hold | 403 `ForensicHold`, with the retain-until date |
| Delete captured checkpoint | 200; object stays with `deletionTimestamp` until the archive is confirmed removed |
| Pod update removing or changing `checkpoint.k8s.io/policy: Never` | 422 |
| Second `ClusterCheckpointStore` with `default: true` | 403 |

## `GET …/containercheckpoints/{name}/archive`

| Case | Response |
|---|---|
| OK | 200, `Content-Type: application/octet-stream`, `Content-Length`, `X-Checkpoint-Digest: sha256:<hex>`, body = archive bytes |
| Not `Completed` | 409 with the phase |
| No permission on the subresource | 403 |
| Too many concurrent downloads | 429 with `Retry-After` |
| Store not usable (missing, credentials missing, destination refused, registry error) | 502/503 with the store reason; registry text only as allowed for store status |
| Feature off | 404 |

The stream is not resumable in Alpha. The server does not buffer the archive.

## Events

On `ContainerCheckpoint`: `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`.
On the restoring Pod: `Restored`, `RestoreFailed`, `RestoreSettingsMismatch`.
