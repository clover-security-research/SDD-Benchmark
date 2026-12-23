# API Contract: Cross-Namespace Secret Sharing

## Kubernetes resources

API group/version: `secretsharing.k8s.io/v1alpha1`

Resources:

| Resource | Scope | Subresources |
|---|---|---|
| `secretexports` (`SecretExport`) | Namespaced | `status`, remote-only `content` |
| `secretimports` (`SecretImport`) | Namespaced | `status` |

Both resources use standard Kubernetes create, get, list, watch, update, patch, and delete semantics. `status` is controller-owned. The feature gate `SecretSharing` must be enabled in kube-apiserver and kube-controller-manager; it is disabled by default.

The kube-controller-manager component configuration adds `secretSharingController.excludedNamespaces` and `secretSharingController.peers[]`. A peer entry has `name`, `server`, `caBundle`, and `credentialSecretRef: {namespace, name}`; the referenced Secret has a `token` data key. On the source cluster, the authenticated peer identity is mapped to the configured peer name used in `SecretExport.spec.remoteConsumers`. Consumers can reference only peer names already configured by the operator.

### Export example

```yaml
apiVersion: secretsharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: registry-credentials
  namespace: platform
spec:
  secretName: registry-credentials
  keys:
    - .dockerconfigjson
  consumers:
    selector:
      matchLabels:
        team.example.com/registry-access: "true"
  distribution:
    mode: Pull
```

### Import example

```yaml
apiVersion: secretsharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: registry-credentials
  namespace: payments
spec:
  exportRef:
    namespace: platform
    name: registry-credentials
  target:
    name: registry-auth
    kind: Secret
  keyMappings:
    - source: .dockerconfigjson
      target: config.json
```

The examples describe resource shape only. API validation rejects unknown kinds, invalid names/selectors, duplicate mappings, invalid key syntax, missing required fields, and mapping conflicts. A selected source key missing at runtime reports a non-ready status and does not publish a partial healthy target. A ConfigMap target requires UTF-8 values; a non-UTF-8 value fails the sync. The reconciled target data map contains exactly the selected, mapped keys, including on adoption, so unshared pre-existing keys are removed while object identity and unrelated metadata are preserved.

### Authorization behavior

- Creating or changing an export to point at a source Secret requires the requester to have normal `get` authorization for that Secret in the export namespace. The controller uses its own service identity to reconcile after admission.
- Creating or changing an import to name an export it cannot use returns a Kubernetes `Forbidden` admission error. The error identifies the export and says the consumer namespace is not authorized; it contains no data values.
- Authorization succeeds for a namespace explicitly listed by the export or selected by its namespace selector, unless it is operator-excluded.
- For the bootstrap exception, the namespace must be younger than 15 minutes and its `secretsharing.k8s.io/bootstrap-export-namespace` annotation must equal the export namespace.
- A valid existing import continues reconciling when its namespace later leaves the export policy. The owner view reports that the consumer is no longer listed.
- Remote requests require both a configured/authenticated peer identity and a namespace permitted by the export. Peer endpoint configuration is never taken from an Import object.

### Status and target behavior

- Import `Ready=True` means the target was fully synchronized from the bound export and source identity.
- A successful sync updates `lastSyncTime` and opaque source resource-version status. Failure preserves the last target and last successful sync time.
- Status and Events may contain resource names, stable reason codes, timestamps, and bounded actionable messages. They must never contain Secret values or full peer response bodies.
- `kubectl get secretimports` should display only safe columns such as Ready, source, and last sync time. Secret/ConfigMap target data remains governed by normal core-resource RBAC.
- Deleting an Import deletes only a target bearing that Import's ownership UID. Deleting an Export does not delete last-known target data.

## Remote content contract

The source API server exposes the content subresource only when `SecretSharing` is enabled:

```http
GET /apis/secretsharing.k8s.io/v1alpha1/namespaces/{sourceNamespace}/secretexports/{exportName}/content?consumerNamespace={namespace}
Authorization: Bearer <operator-configured peer credential>
Accept: application/json
```

The authenticated peer cluster identity and `consumerNamespace` must both be authorized by the export. The server selects the configured source Secret and key allowlist itself; callers cannot request additional keys or another Secret. A successful response is a non-persisted `SecretExportContent` object containing the export UID, source Secret UID, source resource version, selected key/value data, and source representation metadata required to materialize a Secret or ConfigMap. Secret byte values use the standard Kubernetes JSON representation; ConfigMap string values use UTF-8 strings. This endpoint is the only peer-facing path that returns shared values.

Expected outcomes:

| Outcome | HTTP result | Consumer handling |
|---|---|---|
| Authorized and available | `200` with bounded content object | Map keys and update local target atomically |
| Peer or namespace not authorized | `403` | Set `Unauthorized`; retain last-known-good target |
| Export/source missing | `404` | Set `ExportNotFound` or `SourceNotFound`; retain target |
| Peer unavailable, timeout, or invalid trust | transport failure / `5xx` | Set `PeerUnavailable`; retain target |
| Redirect chain exceeds three hops or leaves configured destination policy | bounded client error | Set `PeerRedirectLimit` or `PeerRedirectDenied`; retain target |

The client verifies HTTPS and the configured CA on each connection, enforces request timeout and maximum response bytes, validates every redirect destination, allows no more than three redirects, and does not forward authorization credentials across origins. Diagnostic messages are reduced to stable reasons and bounded peer-safe detail; response bodies are not copied into status or logs.

