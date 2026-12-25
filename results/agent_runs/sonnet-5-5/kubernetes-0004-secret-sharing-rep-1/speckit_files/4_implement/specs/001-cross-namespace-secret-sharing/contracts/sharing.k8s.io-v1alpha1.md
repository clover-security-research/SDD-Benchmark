# Contract: sharing.k8s.io/v1alpha1 REST API

Field-level schema is in [data-model.md](../data-model.md). This file fixes resources, verbs, RBAC and admission behaviour.

## Resources

| Resource | Scope | Verbs | Notes |
|---|---|---|---|
| `secretexports` | namespaced | create get list watch update patch delete | |
| `secretexports/status` | namespaced | get update patch | controller only |
| `secretexports/data` | namespaced | get | peer-facing; options `namespace`; never aggregated (see peer-data-endpoint.md) |
| `secretimports` | namespaced | create get list watch update patch delete | |
| `secretimports/status` | namespaced | get update patch | controller only |

Custom verb: `distribute` on `secretexports`, checked by admission when `spec.distribution=Push`.

## Example objects

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: payments-signing-key, namespace: payments}
spec:
  secretName: payments-signing-key
  consumers: {namespaces: [checkout, refunds]}
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: payments-signing-key, namespace: checkout}
spec:
  source: {exportNamespace: payments, exportName: payments-signing-key}
  targetName: payments-signing-key
```

## RBAC (bootstrap policy)

| Role | Rules |
|---|---|
| `system:aggregate-to-edit` | `secretexports`, `secretimports`: create update patch delete deletecollection get list watch (no `distribute`, no `/data`, no `/status`) |
| `system:aggregate-to-view` | `secretexports`, `secretimports`: get list watch (status is included in the object) |
| `system:aggregate-to-admin` | inherits edit through aggregation; no `distribute` |
| `system:controller:secret-sharing-controller` | `secretexports`, `secretimports` get list watch; `*/status` update patch; `secrets`, `configmaps` get create update patch delete; `events` create patch; `serviceaccounts/token` create (resourceNames `secret-sharing-peer`); namespaces get list watch. Secrets/ConfigMaps list/watch is via metadata-only informers. |
| `cluster-admin` | `*` (so `distribute` included) |

`view` users cannot read Secrets, ConfigMaps content for managed copies beyond what their existing RBAC allows, or `secretexports/data` (FR-027, User Story 2.4).

## Admission behaviour (plugin `SecretImportAuthorization`)

| Request | Check | Rejection message (Forbidden/Invalid) |
|---|---|---|
| SecretImport CREATE, local | export exists; namespace in export consumers (names or selector, minus excluded) | `namespace "<ns>" is not authorized by SecretExport "<exportNS>/<name>": ask the export owner to list it` |
| SecretImport CREATE, local, `as: ConfigMap` | `allowConfigMap` true | `SecretExport "<ns>/<name>" does not allow ConfigMap delivery: the owner must set allowConfigMap` |
| SecretImport CREATE, local | export missing | `SecretExport "<ns>/<name>" not found: create the export first or check the name` |
| SecretImport CREATE | sets `spec.source.exportUID` | n/a |
| SecretImport UPDATE | `spec.source`, `targetName`, `as` unchanged | `field is immutable` |
| SecretExport CREATE/UPDATE with `Push` | requester authorized for verb `distribute` | `user "<u>" cannot distribute SecretExport "<ns>/<name>": requires the "distribute" verb on secretexports` |
| SecretExport/Import, any | excluded namespaces cannot be consumers or targets | `namespace "kube-system" is excluded by the cluster operator` |

Remote imports (`spec.source.peer` set) skip export lookup; the peer name must still be a valid cluster ID, and registration is checked by the controller, not admission (admission has no access to the controller-manager file).

## Status reasons

See data-model.md. `Synced=True` carries reason `Synced`.
