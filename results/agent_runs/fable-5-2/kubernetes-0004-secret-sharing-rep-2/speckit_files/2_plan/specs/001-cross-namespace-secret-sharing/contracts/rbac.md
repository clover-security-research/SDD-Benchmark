# Contract: Permissions

All rules exist only when `CrossNamespaceSecretSharing` is enabled. Source: `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`.

## Default user-facing roles

| Role | Resource (`sharing.k8s.io`) | Verbs |
|---|---|---|
| `view` (aggregated) | `secretexports`, `secretimports` | `get`, `list`, `watch` |
| `edit`, `admin` (aggregated) | `secretexports`, `secretimports` | `create`, `update`, `patch`, `delete`, `deletecollection` plus the read verbs |

Not in any of the three, by design:

| Permission | Why |
|---|---|
| `secretexports/status`, `secretimports/status` (write) | Ownership records and the export binding live there (FR-012, FR-022). Status is still *readable* through the main resource. |
| `push` on `secretexports` | Gate for Push distribution (FR-019). |
| `get` on `secretexports/peerdata` | Returns Secret data (FR-038). |
| anything on `secretsharingpeers`, `secretsharingconfigurations` | Operator-only (FR-031, FR-050). |

## Extra checks at request time (not expressible as role rules)

| Request | Required of the requester | Enforced in |
|---|---|---|
| create `SecretExport`, or update changing `spec` | `get` on `secrets/<spec.secretName>` in the same namespace | storage wrapper (cannot be disabled) |
| create/update `SecretExport` whose result is `distribution: Push` | `push` on `secretexports` in that namespace | storage wrapper |
| create/update `SecretImport` (local) | none beyond RBAC; the *namespace* must be a current consumer | admission, then controller on every sync |
| create/update `SecretImport` (remote) | none beyond RBAC; the cluster ID must be a registered peer | admission, then controller |

Refusal messages:

- Missing Secret read: `Forbidden: user "<u>" cannot export secret "<name>": requires "get" on secrets "<name>" in namespace "<ns>"`
- Missing push: `Forbidden: user "<u>" cannot create or modify a Push export: requires verb "push" on secretexports.sharing.k8s.io in namespace "<ns>"`
- Not a consumer: `Forbidden: secretexport "<ns>/<name>" does not exist or does not list namespace "<importNS>" as a consumer`
- Unknown peer: `Forbidden: peer cluster "<id>" is not configured; a cluster operator must register it before it can be imported from`

## Shipped ClusterRoles

| ClusterRole | Rules | Bound to |
|---|---|---|
| `system:secret-sharing:pusher` | `push` on `secretexports` | nobody; operators bind it to the platform team |
| `system:secret-sharing:peer` | `get` on `secretexports/peerdata` | group `sharing.k8s.io:peers` (ClusterRoleBinding of the same name) |
| `system:controller:secret-sharing-controller` | see below | ServiceAccount `kube-system/secret-sharing-controller` |

## Controller identity

| Resource | Verbs | Used for |
|---|---|---|
| `secretexports`, `secretimports` | `get`, `list`, `watch`, `update`, `patch` | reconcile; finalizer on imports |
| `secretexports/status`, `secretimports/status` | `update`, `patch` | status, binding, ownership records |
| `secretsharingpeers`, `secretsharingconfigurations` | `get`, `list`, `watch` | peers, excluded set |
| `namespaces` | `get`, `list`, `watch` | selector matching, push acceptance |
| `secrets` | `get`, `list`, `watch`, `create`, `update`, `delete` | read sources; write copies |
| `configmaps` | `get`, `list`, `watch`, `create`, `update`, `delete` | write copies |
| `serviceaccounts/token`, resourceName `secret-sharing-controller` | `create` | peer-scoped tokens |
| `events` (core and `events.k8s.io`) | `create`, `patch`, `update` | events |

Every write to a consuming namespace is made with this identity and appears under it in the audit log (FR-042). It is subject to that namespace's quota and admission like any other writer (FR-025).

## What the feature does not change (FR-041)

- Reading a copy needs `get` on that Secret or ConfigMap in the consuming namespace, exactly as for a hand-made one.
- `view` on an import or export shows names, namespaces, reasons, timestamps and resource versions; never data, never a hash of data.
- Creating an export gives the creator nothing they could not already read (they must be able to `get` the Secret).
