# Quickstart: Validating Cross-Namespace Secret Sharing

Contracts: [API](./contracts/api.md), [configuration](./contracts/configuration.md),
[kubectl and observability](./contracts/cli-and-observability.md).

## Prerequisites

- Linux, the Go version in `go.mod`, a container runtime, and etcd (`hack/install-etcd.sh`).
- `make update` has run after API changes, and `make verify` passes.

## Automated checks

```bash
make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/secretsharing/... ./pkg/controller/secretsharing/..."
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./staging/src/k8s.io/kubectl/pkg/...
make test-integration WHAT=./test/integration/secretsharing GOFLAGS=-v
make test-integration WHAT=./test/integration/etcd
```

Expected: all pass. The integration suite starts two API servers for the peer tests.

## Local cluster

```bash
FEATURE_GATES=CrossNamespaceSecretSharing=true RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true hack/local-up-cluster.sh
kubectl create ns payments; kubectl create ns checkout; kubectl create ns marketing
for ns in payments checkout marketing; do
  kubectl create rolebinding dev --clusterrole=edit --user="$ns-dev" -n "$ns"
done
kubectl -n payments create secret generic signing-key --from-literal=key=v1
```

### 1. Share and import (US1)

```bash
kubectl --as=payments-dev -n payments create secretexport signing-key --secret=signing-key --namespace-consumer=checkout
kubectl --as=checkout-dev -n checkout create secretimport signing-key --from=payments/signing-key --target=signing-key
kubectl -n checkout wait secretimport/signing-key --for=condition=Synced
kubectl --as=marketing-dev -n marketing create secretimport a --from=payments/signing-key --target=a
kubectl --as=marketing-dev -n marketing create secretimport a --from=payments/no-such-export --target=a
```

Expected: `checkout` has the Secret. Both `marketing` requests fail with the same wording apart from the export name.

### 2. Rotate, then remove a consumer (US2)

1. Patch the source to `v2`. The copy follows within 60 s.
2. Remove `checkout` from the export. The copy stays; the import reports `NotAConsumer`; the export shows `listed: false`.
3. Patch the source to `v3`. The copy still holds `v2`.
4. List `checkout` again. The copy becomes `v3`.

### 3. Push (US3)

1. As `payments-dev`, create an export with `--push`: rejected, naming the `push` permission.
2. As admin, push to all namespaces. Only those labelled `sharing.k8s.io/accept-push=true` receive it, and `kube-system`
   does not even when labelled.
3. Create a new labelled namespace. It receives the copy without further action.

### 4. Takeover (US4)

1. Pre-create the target Secret and import without adoption: `NameConflict`, Secret unchanged.
2. Set `adoptionPolicy: IfExists`: same Secret UID, new data, one `Adopted` event.
3. Delete the import. The Secret remains, without sharing label or annotations.

### 5. Diagnose with `view` (US5)

As a `view` user, `kubectl describe secretimport` identifies the cause in each case above and shows no value.

### 6. ConfigMap (US6)

Request `--target-kind=ConfigMap`: `ConfigMapNotPermitted`. Set `configMapPolicy: Allow`: the ConfigMap appears, and
binary values are byte-identical.

### 7. Peers (US7)

Covered by `test/integration/secretsharing`, which loads the documented authentication configuration. To try it by hand,
follow [Accepting a peer](./contracts/configuration.md#accepting-a-peer) with two clusters. Confirm that:

- a listed remote namespace syncs, and rotation arrives within 2 minutes;
- a token for any other ServiceAccount is refused, also when the `sub` rule is left out;
- a token issued for peer A is refused by peer B;
- a redirect to an unapproved endpoint never receives the token;
- cluster-admin is refused by the shared-data endpoint.

## Scale (SC-001)

`make test-integration WHAT=./test/integration/secretsharing KUBE_TEST_ARGS="-run=^$ -bench=BenchmarkRotation"` rotates one
export with 5,000 consumers. Expected: 99% current within 60 s, all within 2 minutes, export object under 1.5 MB in etcd.

## Turning it off

Restart both components without the gate. Copies remain, are readable, and are not garbage collected.
