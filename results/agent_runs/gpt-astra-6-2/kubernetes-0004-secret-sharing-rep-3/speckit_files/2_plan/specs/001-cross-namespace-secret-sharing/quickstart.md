# Validate the alpha implementation

Use a disposable cluster, a matching development kubectl and synthetic credentials. These commands target the planned API. From repository root, with the local cluster prerequisites installed, run in one terminal:

```sh
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true hack/local-up-cluster.sh
```

In a second terminal use the kubeconfig printed by local-up-cluster and put the built kubectl on PATH. Confirm discovery with `kubectl api-resources --api-group=sharing.k8s.io`.

## Local rotation, continuity and cleanup

```sh
set -eu
kubectl create namespace payments
kubectl create namespace checkout
kubectl -n payments create secret generic signing --from-literal=active=pilot1 --from-literal=private=unused
kubectl -n payments create secretexport published --secret=signing --consumer-namespace=checkout --key=active
kubectl -n checkout create secretimport binding --export=payments/published --target=local-signing
kubectl -n checkout wait --for=condition=Synced secretimport/binding --timeout=60s
test "$(kubectl -n checkout get secret local-signing -o go-template='{{len .data}} {{index .data "active"}}')" = "1 cGlsb3Qx"
kubectl -n payments patch secretexport published --type=merge -p '{"spec":{"consumerNamespaces":[]}}'
if kubectl -n checkout create secretimport second --export=payments/published --target=second; then exit 1; fi
kubectl -n payments patch secret signing --type=merge -p '{"stringData":{"active":"pilot2"}}'
kubectl -n checkout wait --for=jsonpath='{.data.active}'=cGlsb3Qy secret/local-signing --timeout=60s
kubectl -n payments get secretexport published -o yaml
kubectl -n payments delete secretexport published
kubectl -n checkout wait --for=jsonpath='{.status.conditions[?(@.type=="Synced")].reason}'=ExportMissing secretimport/binding --timeout=60s
kubectl -n checkout describe secretimport binding
kubectl -n checkout get secret local-signing -o name
kubectl -n checkout delete secretimport binding
kubectl -n checkout wait --for=delete secret/local-signing --timeout=60s
```

Check listed=false on the established recipient, and verify describe retains its last successful time/version after export deletion. Repeat describe using a namespace view RoleBinding. That identity must be denied `get secret local-signing` and `get secretexports/data`.

## Push migration

```sh
kubectl -n payments create secret generic registry --type=kubernetes.io/dockerconfigjson --from-literal=.dockerconfigjson='{"auths":{}}'
kubectl -n checkout create secret generic registry --type=kubernetes.io/dockerconfigjson --from-literal=.dockerconfigjson='{"auths":{}}'
uid=$(kubectl -n checkout get secret registry -o jsonpath='{.metadata.uid}')
kubectl -n payments create secretexport registry --secret=registry --consumer-namespace=checkout
exportuid=$(kubectl -n payments get secretexport registry -o jsonpath='{.metadata.uid}')
kubectl -n checkout annotate secret registry sharing.k8s.io/adopt-from="$exportuid"
kubectl label namespace checkout sharing.k8s.io/accept-push=true
kubectl -n payments patch secretexport registry --type=merge -p '{"spec":{"mode":"Push"}}'
kubectl -n checkout wait --for=jsonpath='{.metadata.labels.sharing\.k8s\.io/managed-by}'=secret-sharing-controller secret/registry --timeout=60s
test "$uid" = "$(kubectl -n checkout get secret registry -o jsonpath='{.metadata.uid}')"
```

For the pilot, substitute a disposable private registry credential, stop the old writer, and repeatedly start pods with imagePullPolicy Always and imagePullSecrets naming registry during handover. Watch the Secret from its initial resourceVersion and require zero deletes, failed pulls or UID changes. Create another eligible, opted-in namespace and require delivery within ten minutes. Withdraw opt-in, rotate and verify its last copy remains unchanged.

## Public bundle and connected-cluster checks

```sh
kubectl -n payments create secret generic bundle --from-literal=ca=pilot-ca
kubectl -n payments create secretexport bundle --secret=bundle --consumer-namespace=checkout --key=ca
kubectl -n payments patch secretexport bundle --type=merge -p '{"spec":{"configMapKeys":["ca"]}}'
kubectl -n checkout create secretimport bundle --export=payments/bundle --target=collector --dry-run=client -o json |
  jq '.spec += {targetKind:"ConfigMap",keyMapping:{ca:"ca.pem"}}' | kubectl create -f -
kubectl -n checkout wait --for=jsonpath='{.data.ca\.pem}'=pilot-ca configmap/collector --timeout=60s
kubectl -n payments patch secret bundle --type=merge -p '{"stringData":{"ca":"pilot-ca2"}}'
kubectl -n checkout wait --for=jsonpath='{.data.ca\.pem}'=pilot-ca2 configmap/collector --timeout=60s
```

With jq and a second gated cluster configured as peer regional, give each cluster the other's operator-approved endpoint and identity. Set REGIONAL_CONTEXT and PUBLISHER_URL to the regional kubectl context and approved publisher URL. Use publisher as the regional configuration's ID for the source cluster.

```sh
kubectl -n payments patch secretexport bundle --type=merge -p '{"spec":{"remoteConsumers":[{"clusterID":"regional","namespace":"checkout"}]}}'
kubectl --context="$REGIONAL_CONTEXT" create namespace checkout
kubectl -n checkout create secretimport regional --export=payments/bundle --target=regional --dry-run=client -o json |
  jq --arg url "$PUBLISHER_URL" '.spec.peer={clusterID:"publisher",server:$url}' |
  kubectl --context="$REGIONAL_CONTEXT" create -f -
kubectl --context="$REGIONAL_CONTEXT" -n checkout wait --for=condition=Synced secretimport/regional --timeout=120s
```

Rotate ca on the publisher and compare the regional target within two minutes. Interrupt peer connectivity, inspect describe and verify RemoteUnavailable with unchanged data and successful version. Restore connectivity and verify recovery. Remove the exact remote grant and require NotAConsumer at the next refresh.

## Automated and scale validation

After implementation run `make test WHAT='./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/...'` and `make test-integration WHAT=./test/integration/secretsharing`. Cover the 15-minute boundary, absent/empty selectors, trusted namespace metadata, source recreation, competing claims and delete races, immutable targets, malformed key projections, redirects, TLS failures, feature rollback and view/edit/peer RBAC. Exercise dry-run and describe through the staged kubectl package tests.

Measure readable-target arrival intervals from a single source revision across 4,100 pilot namespaces. Report local p99, slowest receipt, target UID changes, missing credentials and continuous unsynced intervals. Require p99 ≤60s, all pilot deliveries under 120s and fewer than 1% of pilot imports unsynced continuously for more than ten minutes. Verify metrics and audit attribution using synthetic marker values and check that markers never appear in telemetry.
