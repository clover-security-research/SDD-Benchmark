# Contract: `sharing.k8s.io/v1alpha1`

Fields and validation are in [../data-model.md](../data-model.md). Serving requires both `--feature-gates=CrossNamespaceSecretSharing=true` and `--runtime-config=sharing.k8s.io/v1alpha1=true`.

| Resource | Scope | Subresources |
|---|---|---|
| `secretexports` | Namespaced | `status`, `shareddata` (create only) |
| `secretimports` | Namespaced | `status` |
| `secretsharingpeers` | Cluster | none |

## Examples

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: payments-signing-key, namespace: payments}
spec:
  secretName: payments-signing-key
  keys: [ca.crt, signing.key]
  configMapKeys: [ca.crt]
  consumers:
    namespaces: [checkout, refunds]
    remote:
    - cluster: us-east
      namespaces: [checkout]
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: signing-key, namespace: checkout}
spec:
  exportRef: {namespace: payments, name: payments-signing-key}
  target: {name: payments-signing-key}
  keyMappings:
  - {from: signing.key, to: key.pem}
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: registry-pull, namespace: platform}
spec:
  secretName: registry-pull
  consumers: {namespaceSelector: {}}
  distribution: Push
  push: {targetName: registry-pull, adopt: true}
```

## Creation and update outcomes

| Request | Result |
|---|---|
| Export by a user without `get` on the Secret | 403 naming the missing permission |
| Export with an untrusted selector key | 422 naming the key and the trusted keys |
| Export with `namespaces` and `namespaceSelector: {}` | 422 |
| Push export outside a push-source namespace | 422 suggesting `distribution: Pull` with `SecretImport` |
| Export of a managed copy, ServiceAccount token or bootstrap token | 422 |
| Import without `create`, `update` and `delete` on the target kind | 403 naming the missing verb |
| Local import, not listed | 403: `SecretExport "<ns>/<name>" does not exist or does not list namespace "<ns>" as a consumer; ask its owner to add it` |
| Same, in a valid bootstrap namespace | 201 with `AwaitingApproval` |
| Remote import with an unknown peer | 201, then `PeerNotConfigured` |
| Changing an immutable import field | 422 |
| Caller sets or changes `status.exportUID` through the main resource | 422 |

The "not listed" response is identical for a missing export. A bootstrap namespace is less than 15 minutes old by `creationTimestamp` and has `sharing.k8s.io/bootstrap-from` equal to `spec.exportRef.namespace`.

## Default roles (gate enabled)

| Role | Rules |
|---|---|
| `view` | Read `secretexports`, `secretimports` and their `status` |
| `edit`, `admin` | Also write `secretexports` and `secretimports`; not `status` |
| `system:secret-sharing-peer` | `create` on `secretexports/shareddata`. Not aggregated and not bound by default. |
| `system:controller:secret-sharing-controller` | Secrets and ConfigMaps: get, list, watch, create, update, delete. Namespaces and peers: get, list, watch. Exports: get, list, watch. Imports: get, list, watch, update. Both `status`: update. Events: create, update, patch. |
| Role of the same name in `kube-system` | `create` on `serviceaccounts/token`, `resourceNames: [secret-sharing-controller]` |

No aggregated role grants access to `secretsharingpeers` or `secretexports/shareddata`.
