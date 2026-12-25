# Contract: sharing.k8s.io/v1alpha1

Types are defined in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`; shapes below are the contract (field tables in [../data-model.md](../data-model.md)).

## Resources

| Resource | Scope | Subresources | Verbs |
|----------|-------|--------------|-------|
| `secretexports` | Namespaced | `status`, `data` (get only, peer serving) | standard CRUD + virtual `push` |
| `secretimports` | Namespaced | `status` | standard CRUD |

## Example

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: registry-creds, namespace: payments}
spec:
  secretName: registry-creds
  keys: [".dockerconfigjson"]
  consumers:
    namespaces: [checkout]
    namespaceSelector: {matchLabels: {tier: prod}}
    clusters: [{clusterID: eu-central, namespaces: [edge]}]
  distribution: Pull
  allowConfigMap: false
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: registry-creds, namespace: checkout}
spec:
  exportRef: {namespace: payments, name: registry-creds}   # uid filled by admission
  targetName: registry-creds
  representation: Secret
  keyMappings: [{from: .dockerconfigjson, to: .dockerconfigjson}]
```

## Admission behaviour (SecretImport create)

| Condition | Result |
|-----------|--------|
| Export missing OR namespace not listed | Forbidden: `secretexport "<ns>/<name>" does not exist or does not list namespace "<importer-ns>"; ask the export owner to add it` (identical text for both, FR-011) |
| Importer namespace excluded | Forbidden, same uniform text |
| Representation ConfigMap, export `allowConfigMap=false` | Forbidden: owner must set `allowConfigMap` |
| Key mapping collision | Invalid (field error on `spec.keyMappings`) |
| Creator cannot create+update target object | Forbidden naming the target and verb |
| `spec.remote` not matching a registered peer | Forbidden; no network call is made |
| `spec.exportRef.uid` | Overwritten by admission; immutable after |

## Admission behaviour (SecretExport create/update)

| Condition | Result |
|-----------|--------|
| distribution Push (set or changed to/from) and user lacks `push` on `secretexports` | Forbidden naming the required verb |

## Status contract

SecretImport `Synced` condition reasons: `Synced`, `ExportMissing`, `SourceMissing`, `NotAConsumer`, `MissingKeys`, `NonTextValue`, `Conflict`, `RemoteUnavailable`, `ExcludedNamespace`. Messages are actionable and contain names and HTTP/TLS detail but never values (FR-022).

SecretExport `status.consumers[]`: `{namespace, kind, lastSyncTime, listed, message}`.

## Events (on imports)

`Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`, plus `Conflict`. No values.

## RBAC

- `edit`/`admin`: CRUD on `secretimports`, CRUD on `secretexports` (no `push` verb).
- `view`: get/list/watch on both and their `/status`. Not `secretexports/data`.
- `system:controller:secret-sharing`: get/list/watch + update status on both; Secrets and ConfigMaps in all namespaces (get/list/watch/create/update/delete); namespaces list/watch; events create.
- `cluster-admin`: holds `push` via wildcard.

## Gate

`CrossNamespaceSecretSharing` (alpha, default false) on kube-apiserver and kube-controller-manager. API group additionally requires `--runtime-config`.
