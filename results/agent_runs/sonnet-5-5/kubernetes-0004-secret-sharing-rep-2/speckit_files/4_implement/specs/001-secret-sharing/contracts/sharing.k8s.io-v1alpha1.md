# Contract: `sharing.k8s.io/v1alpha1` REST API

Served only when `CrossNamespaceSecretSharing` is enabled on kube-apiserver. Types in [data-model.md](../data-model.md).

| Resource | Verbs | Notes |
|----------|-------|-------|
| `secretexports` | get, list, watch, create, update, patch, delete, deletecollection | Creating/updating with `spec.mode: Push` additionally requires verb `push` on `secretexports` in the namespace. |
| `secretexports/status` | get, update, patch | Controller only. |
| `secretexports/data` | get | Peer clusters only. See [peer-data-endpoint.md](./peer-data-endpoint.md). |
| `secretimports` | get, list, watch, create, update, patch, delete, deletecollection | |
| `secretimports/status` | get, update, patch | Controller only. |

## Admission behavior (user-visible)

| Request | Outcome |
|---------|---------|
| Create local import, namespace not authorized | `403 Forbidden`: `secretexport "<ns>/<name>": namespace "<ns>" is not an authorized consumer` |
| Create local import, export missing | `404`-style message `secretexport "<ns>/<name>" not found`; does not reveal other exports |
| Update import changing `spec.exportRef` or `spec.remote` | `422 Invalid`: field is immutable |
| Create/update `Push` export without `push` verb | `403 Forbidden` naming the verb |

## RBAC defaults (bootstrap policy)

| Role | Grant |
|------|-------|
| `edit`, `admin` | CRUD on `secretexports`, `secretimports` (no `push`, no `/data`) |
| `view` | get/list/watch on both, including `/status` read |
| `cluster-admin` | everything, including `push` |
| `system:controller:secret-sharing-controller` | read exports/imports/namespaces, write `/status`, read/write Secrets and ConfigMaps, update imports (finalizer), create tokens for its own service account |

The `view` role has no `secrets` access, so Secret and `/data` reads stay denied (US2 scenario 4).

## kubectl

```text
kubectl create secretexport NAME --secret=SECRET [--keys=a,b] [--namespaces=x,y] [--mode=Pull|Push]
kubectl create secretimport NAME --from=NAMESPACE/EXPORT --target=NAME [--as=Secret|ConfigMap] [--map=src=dst]
kubectl describe secretimport NAME
```

`describe` prints source, target, conditions (reason and message), last sync time and source resource version. It never reads Secrets.
