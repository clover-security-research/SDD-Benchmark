# Contract: RBAC

All rules below exist only when `CrossNamespaceSecretSharing` is enabled (same gating pattern as `EvictionRequestAPI` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`). Golden files: `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml`, `controller-roles-featuregates.yaml`.

## Aggregated user-facing roles (FR-031, FR-032)

| Role | apiGroup | Resources | Verbs |
|---|---|---|---|
| `view` (→ `edit`, `admin`) | `sharing.k8s.io` | `secretexports`, `secretexports/status`, `secretimports`, `secretimports/status` | get, list, watch |
| `edit` (→ `admin`) | `sharing.k8s.io` | `secretexports`, `secretimports` | create, update, patch, delete, deletecollection |

Not granted to any aggregated role: `push` on `secretexports`, `create` on `secretexports/fetch`, writes to `*/status`.

## Non-aggregated bootstrap ClusterRoles (unbound)

| Role | Rule | Intended binding |
|---|---|---|
| `system:sharing:push-exporter` | `push` on `secretexports` | platform teams that run Push exports without cluster-admin |
| `system:sharing:peer-fetch` | `create` on `secretexports/fetch` | group `sharing.k8s.io:peers` (operator, per R13) |

## Controller role `system:controller:secret-sharing-controller`

| apiGroup | Resources | Verbs | Why |
|---|---|---|---|
| `sharing.k8s.io` | secretexports, secretimports | get, list, watch | informers |
| `sharing.k8s.io` | secretexports/status, secretimports/status | update, patch | status |
| `""` | secrets | get, list, watch, create, update, patch | source read, materialize |
| `""` | configmaps | get, list, watch, create, update, patch | ConfigMap representation |
| `""` | namespaces | get, list, watch | consent labels |
| `""`, `events.k8s.io` | events | create, patch, update | FR-037 |
| `""` | serviceaccounts/token | create (resourceNames: `secret-sharing-controller`) | peer tokens (R13) |

No `delete` on secrets/configmaps: deletion is done by the garbage collector via ownerReferences (FR-022), which keeps "the controller never deletes anything" true by construction.

## Checks the API server performs with the requester's identity

| Operation | SubjectAccessReview-equivalent |
|---|---|
| create/update SecretExport (spec change) | `get` `secrets` `{ns}/{spec.secretName}` |
| create/update SecretExport with `distribution: Push` | `push` `secretexports.sharing.k8s.io` `{ns}/{name}` |
