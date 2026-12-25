# Contract: authorization

Bootstrap policy changes in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`. All rules are added
only when the feature gate is on.

## Standard roles (FR-027)

| Role | API group | Resources | Verbs |
|------|-----------|-----------|-------|
| `edit` (aggregates into `admin`) | `sharing.k8s.io` | `secretexports`, `secretimports` | create, update, patch, delete, deletecollection |
| `view` (aggregates into `edit`, `admin`) | `sharing.k8s.io` | `secretexports`, `secretimports`, `secretexports/status`, `secretimports/status` | get, list, watch |

Deliberately absent from `view`, `edit` and `admin`: verb `push`; `secretexports/peerfetch`;
writes to `*/status`; anything on `clusterpeers`.

## New ClusterRoles (not aggregated, bound by cluster administrators)

| ClusterRole | Rules | Purpose |
|-------------|-------|---------|
| `system:secret-sharing:pusher` | `push` on `secretexports` | Bind with a RoleBinding in the platform namespace to allow push exports there (FR-026) |
| `system:secret-sharing:peer` | `create` on `secretexports/peerfetch` | Bind with a ClusterRoleBinding to a peer's `ClusterPeer.spec.identity.username` (FR-029) |

## Controller role

`system:controller:secret-sharing-controller`, bound to ServiceAccount
`kube-system/secret-sharing-controller`:

| API group | Resources | Verbs |
|-----------|-----------|-------|
| `sharing.k8s.io` | `secretexports`, `secretimports`, `clusterpeers` | get, list, watch |
| `sharing.k8s.io` | `secretimports` | update, patch (finalizer only) |
| `sharing.k8s.io` | `secretexports/status`, `secretimports/status`, `clusterpeers/status` | update, patch |
| core | `namespaces` | get, list, watch |
| core | `secrets`, `configmaps` | get, list, watch, create, update, delete |
| core | `serviceaccounts/token` (resourceName `secret-sharing-controller`) | create |
| core, `events.k8s.io` | `events` | create, patch, update |

## Checks made by the API server beyond RBAC on the resource itself

| Request | Additional authorization attribute checked | Refused with |
|---------|--------------------------------------------|--------------|
| Create or update `SecretExport` | `get` `secrets/<spec.secretName>` in the export's namespace | `403` |
| Create or update `SecretExport` with Push (see [api-types.md](./api-types.md)) | `push` `secretexports` in the export's namespace | `403` naming the verb |
| Create or update `SecretImport` with `adoptExisting: true` | `update` `secrets/<targetName>` or `configmaps/<targetName>` in the import's namespace | `403` |
| Create `secretexports/peerfetch` | Caller must resolve to exactly one accepted `ClusterPeer` | `403` |

Requests from the controller's own identity are not exempt from any of these.
