# Kubernetes API Contract

## Scope

This contract describes the proposed built-in `sharing.k8s.io/v1alpha1` API. It is served only when the `SecretSharing` feature gate is enabled and the resources are enabled by API resource configuration. Both resources are namespace-scoped and expose a `status` subresource.

| Kind | Resource | Scope | Purpose |
|---|---|---|---|
| `SecretExport` | `secretexports` | Namespaced | Publish selected keys from a Secret in the same namespace. |
| `SecretImport` | `secretimports` | Namespaced | Request an authorized source export in the local namespace. |

## Authorization and RBAC contract

- Kubernetes authentication and authorization apply to create, get, list, watch, update, patch, and delete operations on each resource.
- Namespace editors can manage exports/imports in their namespace subject to API validation and admission. Creating an import cannot change an export's consumer rules.
- Import admission checks source availability and authorization against the export and consumer namespace. A rejected request returns an actionable Kubernetes `Forbidden` or `Invalid` status; it does not create an import object.
- `SecretExport` normal reads contain references and policy only, never payload data. `SecretImport` normal reads contain references, target configuration, and status only.
- Reading export/import status does not grant `get`, `list`, or `watch` on Secrets or ConfigMaps. Access to materialized data continues to use ordinary Secret/ConfigMap RBAC.
- Status writes use the `/status` subresource and do not permit changes to spec.

## Resource shapes

The following examples show the public fields and defaults. Generated OpenAPI schemas and API validation define the authoritative field constraints.

### SecretExport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: registry-auth
  namespace: platform
spec:
  source:
    secretName: registry-auth
    # Omit keys to share all keys. An explicitly empty list is invalid.
    keys: [".dockerconfigjson"]
  consumers:
    namespaces: ["payments", "orders"]
    selector:
      matchLabels:
        sharing.example.com/team: apps
    peerClusters:
      - clusterID: west-prod
        namespaces: ["payments"]
  delivery:
    mode: Pull
```

`namespaces` and `selector` are additive. An empty selector matches all namespaces except operator exclusions. `delivery.mode` defaults to `Pull`. For push, set `mode: Push`; `push.targetName` defaults to the source Secret name and `push.representation` defaults to `Secret`.

### SecretImport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: shared-registry-auth
  namespace: payments
spec:
  source:
    namespace: platform
    name: registry-auth
    # Set clusterID for a configured remote peer.
  target:
    name: registry-auth
    representation: Secret
  keyMappings:
    - sourceKey: .dockerconfigjson
      targetKey: config.json
```

Admission binds an accepted import to the export UID. The UID is immutable and server-managed. `target.representation` defaults to `Secret`; a `ConfigMap` target must have valid UTF-8 values. Mapping target keys must be unique, and every source key must be part of the export.

## Status contract

`SecretImport.status` reports synchronization condition, last successful sync time, opaque source revision, and a human-readable failure reason. Remote failures include the HTTP status and no more than 512 bytes of known-safe structured reason text, or an actionable connection/TLS reason; arbitrary peer response text is discarded. `SecretExport.status` reports consumer namespaces, current authorization/selection, and last synchronization time. Neither status includes shared values.

## Namespace labels

- `sharing.k8s.io/accept-push=true`: namespace opts in to automatic delivery. Selection by export is also required.
- `sharing.k8s.io/bootstrap-from=<export-namespace>`: permits an import during the first 15 minutes after namespace creation from exports in that named source namespace, subject to export existence and source availability.

The default excluded namespaces are `kube-system`, `kube-public`, and `kube-node-lease`; exclusions override selectors and push acceptance.

## Lifecycle guarantees

- Export allow-list/selector removal blocks new imports but does not stop an existing pull import from syncing. Existing push targets remain and stop refreshing after the namespace is no longer selected or accepted.
- Export deletion makes bound imports report the missing source and retains their last successful target.
- Import deletion removes only the target object still marked as managed by that import UID.
- Disabling the feature gate stops serving the sharing API and reconciliation but preserves materialized Secret and ConfigMap objects.

## Generic kubectl workflow

Use standard object operations:

- Create/update: `kubectl apply -f <manifest.yaml>`
- Inspect status: `kubectl get secretimports -n <namespace> -o yaml` or `kubectl describe secretimport <name> -n <namespace>`
- Remove a request: `kubectl delete secretimport <name> -n <namespace>`

The API server's admission response explains rejected imports; status reasons explain later synchronization failures.
