# Contract: permissions

## Default roles (bootstrap policy, only when the feature gate is on)

| Role | Rule |
|------|------|
| `system:aggregate-to-view` (→ `view`, `edit`, `admin`) | get, list, watch on `secretexports`, `secretimports` |
| `system:aggregate-to-edit` (→ `edit`, `admin`) | create, update, patch, delete, deletecollection on `secretexports`, `secretimports` |
| `system:secret-sharing:peer` (ClusterRole, **unbound**) | create on `secretexports/fetch` |
| `system:controller:secret-sharing-controller` | see below |

Not granted by any default role other than `cluster-admin`:

- `secretexports/status`, `secretimports/status` (FR-016)
- verb `push` on `secretexports` (FR-018)
- `secretexports/fetch` (FR-034)
- any verb on `secretsharingpeers` (FR-030)

## Checks made as the requesting user

| Request | Required in addition to the verb itself |
|---------|------------------------------------------|
| create / update spec of a `SecretExport` | `get` on `secrets/<spec.secretName>` in the same namespace |
| … when the resulting `distribution` is `Push` | `push` on `secretexports.sharing.k8s.io` in the same namespace |
| create / update spec of a `SecretImport` | `create` on the target resource and `update` on `<targetName>` (`secrets` or `configmaps`) in the same namespace |
| delete a `SecretImport` | `delete` on the target object |

Checked on every spec change, so a user who cannot read the Secret cannot alter who receives it.

## Controller role

`system:controller:secret-sharing-controller`, bound to `kube-system/secret-sharing-controller`:

| Resources | Verbs |
|-----------|-------|
| `secrets`, `configmaps` | get, list, watch, create, update |
| `namespaces` | get, list, watch |
| `secretexports`, `secretimports`, `secretsharingpeers` | get, list, watch |
| `secretexports/status`, `secretimports/status` | update, patch |
| `serviceaccounts/token` (resourceName `secret-sharing-controller`) | create |
| `events` (core and `events.k8s.io`) | create, update, patch |

No `delete` on Secrets or ConfigMaps: removal of import copies is the garbage collector's job.

## Operator procedures

Grant push to the platform team (namespace-scoped):

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: {name: secret-pusher, namespace: platform}
rules:
- apiGroups: [sharing.k8s.io]
  resources: [secretexports]
  verbs: [push]
```

Connect a peer (once per pair, in each direction that is needed):

1. Exporting cluster: add the importing cluster's ServiceAccount issuer to the authentication configuration with the agreed audience and a username prefix.
2. Exporting cluster: create `SecretSharingPeer/<importing-id>` with `identity.username` set to the prefixed controller username; bind `system:secret-sharing:peer` to that username.
3. Importing cluster: create `SecretSharingPeer/<exporting-id>` with endpoints, CA bundle and the same audience.
