# Contract: controller configuration

kube-controller-manager flags (only meaningful with the gate on):

| Flag | Default | Purpose |
|------|---------|---------|
| `--feature-gates=CrossNamespaceSecretSharing=true` | off | Also required on kube-apiserver. |
| `--secret-sharing-config=<file>` | none | Component config below. |

```yaml
apiVersion: secretsharingcontroller.config.k8s.io/v1alpha1
kind: SecretSharingControllerConfiguration
excludedNamespaces: [kube-system, kube-public, kube-node-lease]   # FR-002, FR-029
remoteSyncPeriod: 60s                                              # FR-029
pushResyncPeriod: 10m
peers:
- clusterID: eu-central
  url: https://eu-central.example.internal:6443
  caBundleFile: /etc/kubernetes/sharing/eu-central-ca.crt
  audience: sharing.eu-central
```

Rules enforced at load: `url` must be https; `clusterID` and `audience` unique; `excludedNamespaces` replaces the default (an empty list is rejected so the defaults cannot be dropped by accident); `remoteSyncPeriod` at least 10s.

A remote import is processed only if its `spec.remote.server` equals a registered peer's `url` (scheme, host, port) for the same `clusterID`.

## Metrics

| Metric | Labels |
|--------|--------|
| `secret_sharing_sync_total` | `result` |
| `secret_sharing_sync_duration_seconds` | `type` (local, push, remote) |
| `secret_sharing_remote_fetch_total` | `cluster`, `code` |
| `secret_sharing_export_consumers` | `namespace` (export namespace) |

## Events on `SecretImport`

`Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`.
