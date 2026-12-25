# Contract: `sharing.k8s.io/v1alpha1` (in-cluster API)

**Feature**: `001-secret-sharing` | **Gate**: `SecretSharing` (alpha, default off) | **Data model**: [data-model.md](../data-model.md)

This is the user-facing contract. The OpenAPI and discovery documents are generated from the types
in `staging/src/k8s.io/api/sharing/v1alpha1/` by `make update`; they must not be hand-edited.

## Resources

| Resource | Scope | Short description |
|---|---|---|
| `secretexports` | Namespaced | Owner declares what to share and with whom. |
| `secretexports/status` | Namespaced | Consumer list and source state (FR-006, FR-007). |
| `secretexports/shared` | Namespaced, subresource, `get` only | Serves shared data to a connected peer cluster (FR-037). Not for in-cluster users. |
| `secretimports` | Namespaced | Consumer declares a local copy bound to an export. |
| `secretimports/status` | Namespaced | Sync condition and last sync details (FR-027). |

## Access (RBAC, FR-030, FR-041)

| Verb set | Who | Effect |
|---|---|---|
| `get, list, watch, create, update, patch, delete` on `secretexports` and `secretimports` | Users with edit in the namespace | Create, change and delete exports and imports there. |
| `get, list, watch` on `secretexports`, `secretimports`, and their `status` | Users with view in the namespace | Read status and events; they cannot read shared values through this API. |
| `get` on `secretexports/shared` | Peer clusters only (mTLS identity) | Shared data for listed namespaces only. |

Consumers cannot change an export's consumer list: the list lives on the export in the owner's
namespace, and only that namespace's editors can write it (FR-004).

## `SecretExport` (request/response, abbreviated)

Create (owner namespace `payments`):

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: payments-signing-key
  namespace: payments
spec:
  sourceSecretName: payments-signing-key
  keys: [tls.crt]              # optional subset (FR-002)
  distribution: Pull           # or Push (FR-005)
  consumers:
    namespaces: [checkout]     # explicit list (FR-003)
    namespaceSelector: {}      # empty selector: all non-excluded namespaces
```

Rules:

- `spec.keys`, when set, restricts every copy to those keys (FR-002).
- `spec.pushTargetName` is accepted only when `distribution: Push`.
- Status is written only by the controller. A user update to `status` is ignored.

## `SecretImport` (request/response, abbreviated)

Create (consumer namespace `checkout`):

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: signing-key
  namespace: checkout
spec:
  export:
    namespace: payments
    name: payments-signing-key
  targetName: payments-signing-key
  as: Secret                   # or ConfigMap (FR-012)
  keyMapping:
    - from: tls.key
      to: private.key          # rename only (FR-013)
```

### Admission refusal (FR-009, FR-010, SC-004)

Creation is refused when the namespace is not a consumer, the namespace is excluded, or the export is
missing. One message template covers all three so the request does not reveal whether the export exists:

```text
Forbidden: namespace "<importing-namespace>" is not a consumer of SecretExport "<export-namespace>/<export-name>"
```

Other refusals name the offending field and value, for example:

```text
Invalid: spec.keyMapping[0].from: key "tls.key" is not shared by SecretExport "payments/payments-signing-key"
Invalid: spec.server: must be an https address when spec.export.cluster is set, got scheme "http"
Invalid: spec.keyMapping: keys "a" and "b" both map to "private.key"
Conflict: SecretImport "checkout/signing-key" targetName "payments-signing-key" is already used by another SecretImport in this namespace
```

Admission accepts a bootstrap import when the namespace is younger than 15 minutes and carries
`sharing.k8s.io/bootstrap-from: <export namespace>` (FR-021).

## Status

`SecretImport.status.conditions` (FR-027, FR-028):

| Type | Reason | Status | Message content (FR-029) |
|---|---|---|---|
| `Synced` | `Synced` | True | Keys synced, count only. No values. |
| `Synced` | `ExportMissing` | False | Export name and namespace. |
| `Synced` | `RemoteUnavailable` | False | Status code and up to 512 bytes of body for HTTP errors (FR-039), or the dial or TLS error. |
| `Synced` | `Conflict` | False | Name of the other manager and the kind mismatch if any. |
| `Synced` | `SourceMissing` | False | Source Secret name. |

Also on status: `lastSyncTime`, `sourceVersion` (source `resourceVersion`, research Decision 6),
`copyKind`.

`SecretExport.status.consumers[]` rows: `cluster`, `namespace`, `lastSyncTime`, `listed`,
`excluded` (FR-006, FR-045).

## Events

| Reason | Object | Type | When |
|---|---|---|---|
| `Adopted` | SecretImport or SecretExport | Normal | An existing unmanaged object with the target name was taken over (FR-019). |
| `Synced` | SecretImport | Normal | First successful sync after a failure, or after creation. |
| `ExportMissing` | SecretImport | Warning | Bound export is gone. |
| `RemoteUnavailable` | SecretImport | Warning | Remote fetch failed. |
| `Conflict` | SecretImport or SecretExport | Warning | Target name is managed by another export, or the kind differs (FR-020). |

Event messages follow the same rule as status: no values (FR-029).

## Compatibility

- Alpha. Fields can change between releases without conversion, as the `v1alpha1` rules allow.
- With the gate off, the API is not served and existing copies stay as ordinary objects (FR-043).
