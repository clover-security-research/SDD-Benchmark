# Contract: `sharing.k8s.io/v1alpha1`

Field rules are in [data-model.md](../data-model.md).

## Export to named namespaces

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: signing-key
  namespace: payments
spec:
  secretName: payments-signing-key
  keys: ["tls.key", "tls.crt"]
  consumers:
    namespaces: ["checkout", "refunds"]
```

## Push to every accepting namespace

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: registry-pull
  namespace: platform
spec:
  secretName: registry-pull
  consumers:
    namespaceSelector: {}
  distribution: Push
  push:
    targetName: regcred
    adoptionPolicy: Adopt
```

## Share with a peer cluster and permit ConfigMaps

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: ca-bundle
  namespace: edge
spec:
  secretName: edge-ca
  keys: ["ca.crt"]
  configMapPolicy: Allow
  remoteConsumers:
  - clusterID: eu-west
    namespaces: ["observability"]
```

## Imports

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: signing-key
  namespace: checkout
spec:
  exportRef: {namespace: payments, name: signing-key}
  targetName: payments-signing-key
  keyMapping:
  - {from: tls.key, to: private.pem}
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: ca-bundle
  namespace: observability
spec:
  source:
    type: Remote
    remote: {clusterID: eu-central}
  exportRef: {namespace: edge, name: ca-bundle}
  targetName: edge-ca
  as: ConfigMap
```

## Admission behavior

| Request | Check | Result on failure |
|---|---|---|
| Create export, or change its spec | Requester can `get` the named Secret | 403 naming the Secret |
| Same | Source is not a token Secret or a copy | 403 naming the reason |
| Same | Selector keys are trusted | 403 naming the key and `trustedSelectorLabels` |
| Create import, or change its spec | Requester can `create` and `update` the target kind | 403 naming the verb and kind |
| Create local import | Namespace is a consumer, or qualifies for bootstrap | The fixed 403 below |
| Same | No key collision detectable from the export's `keys` | 403 naming the key |
| Set an empty `exportUID` | Requester has `bind` on `secretimports` | 403 |

- An export may name a Secret that does not exist yet. It reports `SourceMissing`.
- Bootstrap requires a namespace less than 15 minutes old, by its server-set creation time, with `sharing.k8s.io/bootstrap-from` equal to `exportRef.namespace`.
- A remote import is accepted without contacting the peer.
- A check that cannot complete refuses the request.

The refusal for a missing or unlisted export is identical apart from names the requester supplied:

```text
SecretExport "payments/signing-key" is not available to namespace "billing". Ask the
owner of namespace "payments" to add "billing" to the export's spec.consumers, then retry.
```

## Permissions

| Subject | Rule |
|---|---|
| `view` | get, list, watch on `secretexports`, `secretimports` and their `/status` |
| `edit` | also create, update, patch, delete, deletecollection on the two resources |
| `system:secret-sharing-peers` (group) | get on `secretexports/data`, through ClusterRole `system:secret-sharing-peer` |
| `secret-sharing-controller` | see below |

The aggregated roles never include `secretexports/data`, `/status` writes or `bind`. All rules exist only while the gate is on.

Controller permissions:

- ClusterRole `system:controller:secret-sharing-controller`:
  - `secretexports`: get, list, watch; `/status`: update.
  - `secretimports`: get, list, watch, update, `bind`; `/status`: update.
  - `secrets`, `configmaps`: get, list, watch, create, update, delete.
  - `namespaces`: get, list, watch.
  - `events`: create, patch, update.
- Role in `kube-system`: create on `serviceaccounts/token`, limited to `secret-sharing-controller`.
