# Contract: RBAC and authorization

All rules are added in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` only when `CrossNamespaceSecretSharing` is enabled, and are reflected in `testdata/cluster-roles-featuregates.yaml` / `controller-roles*.yaml`.

## Built-in user-facing roles (FR-030)

| Role (via aggregation) | Group | Resources | Verbs |
|---|---|---|---|
| `view` (`system:aggregate-to-view`) | `sharing.k8s.io` | `secretexports`, `secretexports/status`, `secretimports`, `secretimports/status` | get, list, watch |
| `edit` (`system:aggregate-to-edit`) | `sharing.k8s.io` | `secretexports`, `secretimports` | create, update, patch, delete, deletecollection |

Not granted to any built-in user-facing role: `push` on `secretexports`, `secretexports/fetch`, `secretimports/status` write, `peerclusters` write.

## New bootstrap ClusterRoles (no default bindings)

| ClusterRole | Rules | Bound to |
|---|---|---|
| `system:sharing:pusher` | `push` on `secretexports.sharing.k8s.io` | Operator binds to platform teams. `cluster-admin` already has it via `*`. |
| `system:sharing:peer` | `create` on `secretexports/fetch` | Operator binds to group `sharing.k8s.io:peers` on serving clusters. |

## Controller role `system:controller:secret-sharing-controller`

| Group | Resources | Verbs |
|---|---|---|
| `""` | secrets, configmaps | get, list, watch, create, update, patch, delete |
| `""` | namespaces | get, list, watch |
| `sharing.k8s.io` | secretexports, secretimports, peerclusters | get, list, watch |
| `sharing.k8s.io` | secretexports/status, secretimports/status, peerclusters/status | update, patch |
| `""`, `events.k8s.io` | events | create, update, patch |

Namespaced Role in `kube-system` (in `namespace_policy.go`): `create` on `serviceaccounts/token` with `resourceNames: [secret-sharing-controller]`.

## Write-time authorization checks (registry, not admission)

| Trigger | Check (as requesting user) | Failure |
|---|---|---|
| create/update SecretExport | `get` `secrets` name=`spec.secretName` in export namespace | 403, message names verb/resource/name/namespace |
| create/update SecretExport where new object has `distribution: Push` | `push` `secretexports.sharing.k8s.io` name=export name in namespace | 403, message names verb and `system:sharing:pusher` |

The checks run in the storage layer (`pkg/registry/sharing/secretexport/storage`) so disabling admission plugins does not bypass them.
