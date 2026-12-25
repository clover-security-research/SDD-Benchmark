# Contract: `sharing.k8s.io/v1alpha1` API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Research**: [research.md](../research.md)

This is the user-facing API surface. It is served by kube-apiserver when the `SecretSharingAPI` feature gate is on. The remote-read subresource is a separate contract, in [remote-read.md](./remote-read.md).

## Group and resources

| Kind | Resource | Scope | Short name |
|---|---|---|---|
| `SecretExport` | `secretexports` | Namespaced | none |
| `SecretImport` | `secretimports` | Namespaced | none |

Group `sharing.k8s.io`, version `v1alpha1`, no other versions in this release (FR-044).

## Verbs and RBAC

| Role | Export | Import | Secret values |
|---|---|---|---|
| `edit` (aggregated) | create, get, list, watch, update, patch, delete | same | per existing rules |
| `view` (aggregated) | get, list, watch | get, list, watch | not granted (already excluded) |
| Operator-only remote read | see remote-read.md | n/a | not granted to user roles (FR-038) |

`status` subresources: `secretexports/status`, `secretimports/status`. Only the controller writes status.

## SecretExport example

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: payments-signing-key
  namespace: payments
spec:
  secretName: payments-signing-key
  keys: [tls.crt, tls.key]          # omit to share all keys
  consumers:
    namespaces: [checkout]
    selector:                        # present but empty: every namespace outside excluded set
      matchLabels:
        team: checkout
  distribution: Pull
  bootstrapWindow: Enabled
```

Push example:

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: regcred
  namespace: platform
spec:
  secretName: regcred
  consumers:
    selector: {}
  distribution: Push
  push:
    targetName: regcred
    as: Secret
```

## SecretImport example

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: signing-key
  namespace: checkout
spec:
  exportRef:
    namespace: payments
    name: payments-signing-key
  targetName: payments-signing-key
  as: Secret
  keyMapping:
    - from: tls.key
      to: private-key
```

## Create-time responses

Every rejection is returned by admission at create. The message names the export and the reason.

| Condition | HTTP | Reason | Message shape |
|---|---|---|---|
| Export not found | 422 Invalid | `NotFound` | `secretimport "<name>": export "<ns>/<name>" not found` |
| Namespace not allowed | 403 Forbidden | `NotAConsumer` | `namespace "<ns>" is not a consumer of export "<ns>/<name>"` |
| Namespace excluded | 403 Forbidden | `NotAConsumer` | `namespace "<ns>" is excluded from sharing` |
| Duplicate `keyMapping.to` | 422 Invalid | `Invalid` | `spec.keyMapping[<i>].to: duplicate target key "<key>"` |
| `spec.source` without phase F gate | 422 Invalid | `Invalid` | `spec.source requires feature gate SecretSharingRemote` |

The bootstrap-window allow path returns success and sets `status.bootstrapWindowUsed: true` after the controller's first sync (FR-047).

## Status contract

### SecretImport

```yaml
status:
  conditions:
    - type: Synced
      status: "True" | "False"
      reason: Synced | ExportMissing | NotAConsumer | RemoteUnavailable | Conflict | KeyMissing | Adopted
      message: "<human readable; names the key, export, or HTTP status where relevant>"
      lastTransitionTime: <time>
  lastSyncTime: <time>
  sourceResourceVersion: "<rv>"
  bootstrapWindowUsed: <bool>
```

- `Synced=True` with reason `Synced` after a successful write. Reason `Adopted` when the first successful write took over an existing object (FR-024).
- Reasons match FR-042 exactly. Adding a reason is a breaking change for any tooling that switches on them; keep the list fixed for alpha.

### SecretExport

```yaml
status:
  conditions:
    - type: Ready
      status: "True" | "False"
      reason: Synced | SourceMissing
      message: "<string>"
  consumers:
    - namespace: checkout
      cluster: ""          # set for peer clusters only
      lastSyncTime: <time>
      listed: true
```

`consumers` includes namespaces that were removed from the list, with `listed: false`, for as long as they hold a copy (FR-009, FR-021).

## Events

Events are recorded on the `SecretImport` using the same reason strings as the Synced condition (FR-042). Events are emitted only on state change, not on every successful resync.

| Reason | Type | When |
|---|---|---|
| `Synced` | Normal | First successful write, or recovery from a failure |
| `Adopted` | Normal | A pre-existing unmanaged object was taken over |
| `ExportMissing` | Warning | Export deleted while import exists |
| `NotAConsumer` | Warning | Export recreated and namespace no longer allowed |
| `Conflict` | Warning | Target name managed by another owner |
| `KeyMissing` | Warning | Shared key absent from source |
| `RemoteUnavailable` | Warning | Phase F only |

## Compatibility

- Alpha. No conversion webhook, no storage migration (FR-044).
- Disabling `SecretSharingAPI` stops reconciliation; existing local copies remain as ordinary objects (FR-040). Objects remain in etcd and become unreadable through the group, but the Secrets and ConfigMaps they produced stay readable through core APIs.
