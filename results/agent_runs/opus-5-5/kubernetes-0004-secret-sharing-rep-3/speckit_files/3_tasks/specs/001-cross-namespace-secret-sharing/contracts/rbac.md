# Contract: Default RBAC changes

Implemented in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `controller_policy.go`, gated on `CrossNamespaceSecretSharing`; golden files under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` updated (`cluster-roles-featuregates.yaml`, `controller-roles*.yaml`, `cluster-role-bindings*.yaml`).

## Aggregated user-facing roles (FR-027, FR-028)

| ClusterRole | Group / resources | Verbs |
|---|---|---|
| `system:aggregate-to-edit` | `sharing.k8s.io`: `secretexports`, `secretimports` | create, delete, deletecollection, patch, update |
| `system:aggregate-to-view` | `sharing.k8s.io`: `secretexports`, `secretexports/status`, `secretimports`, `secretimports/status` | get, list, watch |

Not granted to any aggregated role: `broadcast` on `secretexports`, `secretexports/fetch`, `*/status` writes, `sharingpeers`.

## New bootstrap roles

| Name | Rules | Bound to |
|---|---|---|
| ClusterRole `system:sharing:peer` | `sharing.k8s.io` `secretexports/fetch`: create | ClusterRoleBinding `system:sharing:peer` → Group `sharing.k8s.io:peers` |

Example (documentation only, not bootstrapped) for platform teams:

```yaml
kind: ClusterRole
metadata: {name: secret-sharing-broadcaster}
rules:
- apiGroups: [sharing.k8s.io]
  resources: [secretexports]
  verbs: [broadcast]
```

## Controller role `system:controller:secret-sharing-controller`

| apiGroups | resources | verbs | Why |
|---|---|---|---|
| `""` | secrets, configmaps | get, list, watch, create, update, patch | Read sources, write copies. **No delete**: import copies are removed by GC via ownerReference. |
| `""` | namespaces | get, list, watch | Selector and push opt-in evaluation. |
| `""` | serviceaccounts/token | create (resourceNames: `secret-sharing-controller`) | Per-peer audience tokens. |
| `""`, `events.k8s.io` | events | create, patch, update | FR-040 |
| `sharing.k8s.io` | secretexports, secretimports, sharingpeers | get, list, watch | |
| `sharing.k8s.io` | secretexports/status, secretimports/status | update, patch | FR-030 |

All writes are made with the controller's own ServiceAccount credentials and therefore attributed in audit to `system:serviceaccount:kube-system:secret-sharing-controller` (FR-042).
