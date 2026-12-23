# Quickstart: Validate Cross-Namespace Secret Sharing

This guide validates the user-visible API after an implementation is built. It assumes a Kubernetes test cluster whose kube-apiserver and kube-controller-manager have `SecretSharing=true`, the `sharing.k8s.io/v1alpha1` API is served, and the controller has the required source Secret and destination object permissions. Do not use production credentials.

## 1. Pull a selected key into a local ConfigMap

Create two namespaces and a source Secret with two keys:

```sh
kubectl create namespace platform
kubectl create namespace apps
kubectl -n platform create secret generic app-credentials \
  --from-literal=username=demo-user \
  --from-literal=password=demo-password
```

Publish only the username key to `apps`:

```yaml
# export.yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: app-credentials
  namespace: platform
spec:
  source:
    secretName: app-credentials
    keys: [username]
  consumers:
    namespaces: [apps]
  delivery:
    mode: Pull
```

```sh
kubectl apply -f export.yaml
```

Create an import that renames the selected key and converts it to ConfigMap data:

```yaml
# import.yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: app-credentials
  namespace: apps
spec:
  source:
    namespace: platform
    name: app-credentials
  target:
    name: app-credentials
    representation: ConfigMap
  keyMappings:
    - sourceKey: username
      targetKey: app-user
```

```sh
kubectl apply -f import.yaml
kubectl -n apps get secretimport app-credentials -o yaml
kubectl -n apps get configmap app-credentials -o jsonpath='{.data.app-user}'
```

Expected result: import status becomes synchronized, the command prints `demo-user`, and the resulting ConfigMap has only the `app-user` data key. The source `password` key is not present.

## 2. Validate source updates and stale-data retention

Update the source Secret:

```sh
kubectl -n platform create secret generic app-credentials \
  --from-literal=username=demo-user-v2 \
  --from-literal=password=demo-password \
  --dry-run=client -o yaml | kubectl apply -f -
```

Within 60 seconds, the ConfigMap value should become `demo-user-v2`, and the import's source revision and last synchronization time should advance. Then make the source unavailable (for example, rename it in a disposable test cluster). The import should report a failure and keep the last successful ConfigMap value.

## 3. Validate rejected unauthorized imports

Create a namespace not listed by the export, then submit the same import there:

```sh
kubectl create namespace outside
sed 's/namespace: apps/namespace: outside/' import.yaml | kubectl apply -f -
```

Expected result: the API request is rejected with a reason identifying the source export and the missing consumer authorization. No `SecretImport` object is stored in `outside`.

## 4. Validate automatic push delivery

Create a destination namespace carrying the acceptance label:

```sh
kubectl create namespace platform-consumer
kubectl label namespace platform-consumer sharing.k8s.io/accept-push=true
```

Create a second `SecretExport` in `platform` with a namespace selector matching `platform-consumer`, `delivery.mode: Push`, and a configured target name. Expected result: the target object appears without a `SecretImport`. Verify that a namespace without the acceptance label and each configured excluded namespace receive no object. Updating the source should update the push target in place; an existing target UID should remain unchanged during adoption/update.

Remove the consumer label or change its labels so it no longer matches. The push target should remain available and stop receiving source changes. The export status should retain a consumer entry marked no longer selected/authorized.

## 5. Validate remote peer synchronization

Prerequisites: two disposable clusters are connected by operator-configured HTTPS peer entries with stable cluster IDs, peer-scoped trust roots and credentials. Configure one cluster as the remote source and the other as the importing peer. Confirm an export explicitly authorizes the importing cluster ID and namespace.

Apply a remote `SecretImport` in the authorized namespace with `source.clusterID`, source namespace/name, and a local target name. Expected result: the import synchronizes within two minutes and exposes only status/revision through the import resource. Repeat from an unauthorized namespace and an unauthorized cluster; both requests must be rejected or denied by the remote fetch endpoint. Exercise a peer endpoint that redirects up to three times, then one that redirects a fourth time, and confirm only the former can succeed. With the peer unavailable, verify the old target remains and status contains an actionable bounded failure reason without any shared value.

## 6. Validate feature-gate disable behavior

In a disposable cluster, first materialize a Secret or ConfigMap, then disable `SecretSharing` and restart the control plane components as required by the cluster configuration. The sharing APIs should no longer be served and the controller should stop reconciling. The already-materialized Secret/ConfigMap should still be retrievable through its ordinary core API.

## References

- Resource fields, RBAC, and lifecycle guarantees: [Kubernetes API contract](contracts/sharing-api.md)
- Remote request, TLS, redirect, and bounded-error behavior: [Remote fetch contract](contracts/remote-fetch.md)
- Entity fields and state transitions: [Data model](data-model.md)
