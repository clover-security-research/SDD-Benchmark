# Contract: `sharing.k8s.io/v1alpha1` API

**Feature**: Cross-Namespace Secret Sharing | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This is the user-facing API surface for alpha. It is served only when the `CrossNamespaceSecretSharing` gate is on (FR-037). Only `v1alpha1` is served (FR-040).

## Resources

| Resource | Kind | Scope | Verbs | Subresources |
|---|---|---|---|---|
| `secretexports` | `SecretExport` | Namespaced | create, get, list, watch, update, patch, delete | `status`, `peerdata` (see [peer-share-endpoint.md](./peer-share-endpoint.md)) |
| `secretimports` | `SecretImport` | Namespaced | create, get, list, watch, update, patch, delete | `status` |

Access follows the namespace's existing model (FR-028):
- `edit` and above in a namespace: create, update, delete exports and imports there.
- `view` and above: read exports and imports, including `status`. Views never return Secret or ConfigMap data (FR-029).

## Example objects

Producer side, pull distribution to two namespaces, key subset:

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: payments-signing-key
  namespace: payments
spec:
  secretName: payments-signing-key
  keys: [tls.crt]
  consumers:
    namespaces: [checkout]
    namespaceSelector: {}   # non-nil empty selector: all namespaces except excluded
```

Consumer side, rename a key and import as a ConfigMap:

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: signing-cert
  namespace: checkout
spec:
  source:
    namespace: payments
    name: payments-signing-key
  target:
    name: signing-cert
    as: ConfigMap
  keyMapping:
    tls.crt: ca.crt
```

Push distribution with an accept-push label:

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: registry-pull
  namespace: platform
spec:
  secretName: registry-pull
  distribution: Push
  consumers:
    namespaceSelector: {}
  push:
    targetName: regcred
    as: Secret
```

## Status shape

`SecretExport.status`:

```yaml
status:
  consumers:
    - namespace: checkout
      listed: true
      lastSyncTime: "2026-12-24T10:00:00Z"
    - namespace: marketing
      listed: false
      lastSyncTime: "2026-12-20T08:12:00Z"
  conditions:
    - type: ExcludedNamespaceListed
      status: "True"
      reason: ExcludedNamespace
      message: "namespace kube-system is excluded by operator policy and was ignored"
```

`SecretImport.status`:

```yaml
status:
  lastSyncTime: "2026-12-24T10:00:00Z"
  sourceResourceVersion: "481123"
  conditions:
    - type: Synced
      status: "False"
      reason: ExportMissing
      message: "export payments/payments-signing-key was not found; the local copy keeps its last synced data"
```

## Creation-time errors (FR-012, FR-013, SC-004)

Rejected with HTTP 422 (Invalid) or 404 (missing export). Messages name the export and the namespace.

| Case | HTTP | Message (shape) |
|---|---|---|
| Export does not exist | 404 | `secretexport "<name>" in namespace "<exportNs>" not found; the import in "<importNs>" cannot be created` |
| Namespace not a consumer | 422 | `secretexport "<name>" in namespace "<exportNs>" does not list namespace "<importNs>" as a consumer` |
| Namespace excluded by operator | 422 | `namespace "<importNs>" is excluded from secret sharing by operator policy` |

Bootstrap-window creation is accepted and reported as `listed: false` on the export status (FR-024).

## Sync reasons (status, not creation)

| Reason | When | Local copy |
|---|---|---|
| `ExportMissing` | Export deleted or renamed after creation | Kept as-is |
| `NotAConsumer` | Namespace removed from list after creation | Kept as-is |
| `Conflict` | Pull target name exists and is unmanaged | Existing object untouched |
| `RemoteUnavailable` | Peer unreachable, HTTP error, TLS error, or redirect limit | Kept as-is |

Each reason appears in an event on the import (FR-035). Remote messages include the HTTP status and up to the first 512 bytes of the response body, or the dial or TLS error, and never Secret values (FR-034).

## Events

| Reason | Object | Type |
|---|---|---|
| `Synced` | SecretImport | Normal |
| `ExportMissing` | SecretImport | Warning |
| `NotAConsumer` | SecretImport | Warning |
| `RemoteUnavailable` | SecretImport | Warning |
| `Conflict` | SecretImport | Warning |
| `Adopted` | SecretExport (push) and the adopted copy | Normal |

## Labels and annotations on controller-written objects

| Key | Value | Notes |
|---|---|---|
| `sharing.k8s.io/managed` | `"true"` | Marks objects the controller may update or delete. |
| `sharing.k8s.io/accept-push` | `"true"` | Set by a consuming team on its namespace. Opt-in for push copies. |
| `sharing.k8s.io/bootstrap-from` | exporting namespace name | Set on a new namespace; honored for 15 minutes (FR-024). |
| `sharing.k8s.io/source-namespace` | namespace | On copies. |
| `sharing.k8s.io/source-name` | name | On copies. |
| `sharing.k8s.io/source-resource-version` | string | On copies. |

## Compatibility

- Alpha: no compatibility guarantee beyond the gate; the API may change before beta (no storage migration in alpha, FR-040).
- Turning the gate off stops serving both resources and stops the controller. Existing copies remain as ordinary objects that no longer update (FR-039).
