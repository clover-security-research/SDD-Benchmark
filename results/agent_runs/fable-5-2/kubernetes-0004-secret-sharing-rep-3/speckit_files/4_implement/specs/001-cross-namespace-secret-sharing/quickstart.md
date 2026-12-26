# Quickstart: validating Cross-Namespace Secret Sharing

How to prove the feature works once it is built. Schemas: [contracts/api-types.md](./contracts/api-types.md). Permissions: [contracts/rbac.md](./contracts/rbac.md). States: [data-model.md](./data-model.md).

## Prerequisites

- This repository, built (`make`), with etcd available (`hack/install-etcd.sh`).
- Generated code current: `make update`, then `make verify`.

## 1. Automated checks

```bash
make test WHAT=./pkg/apis/sharing/...
make test WHAT=./pkg/registry/sharing/...
make test WHAT=./pkg/controller/secretsharing/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create/...
make test-integration WHAT=./test/integration/secretsharing
make test-integration WHAT=./test/integration/etcd
```

Expected: all pass. The integration suite carries the security outcomes (SC-005, SC-006, SC-009) and the disabled-gate check (SC-011).

## 2. Local cluster

```bash
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Expected: `kubectl api-resources --api-group=sharing.k8s.io` lists `secretexports`, `secretimports`, `secretsharingpeers`. Without the two settings it lists nothing.

## 3. Scenarios

Each maps to a user story. Run as a namespace `edit` user unless stated.

### Share and import (US1)

```bash
kubectl create ns payments; kubectl create ns checkout; kubectl create ns marketing
kubectl -n payments create secret generic payments-signing-key --from-literal=k=v1
kubectl -n payments create secretexport payments-signing-key \
  --secret=payments-signing-key --consumer-namespace=checkout
kubectl -n checkout create secretimport payments-signing-key --export=payments/payments-signing-key
kubectl -n marketing create secretimport payments-signing-key --export=payments/payments-signing-key
```

Expected: `checkout` has Secret `payments-signing-key` with key `k`; the import shows `SYNCED True`. The `marketing` command fails with `namespace "marketing" is not a consumer of SecretExport "payments/payments-signing-key"`.

### Rotate (US2)

```bash
kubectl -n payments create secret generic payments-signing-key --from-literal=k=v2 \
  --dry-run=client -o yaml | kubectl apply -f -
```

Expected: within 60 s the copy in `checkout` holds `v2`; the import's `LAST SYNC` and source version advance.

### Observe as `view` (US3)

```bash
kubectl -n checkout describe secretimport payments-signing-key --as=viewer   # bound to `view`
kubectl -n checkout get secret payments-signing-key --as=viewer
```

Expected: the first shows condition, time, source version and events, with no value; the second is forbidden.

### Withdraw (US4)

Remove `checkout` from the export, then rotate to `v3`.

Expected: the copy still exists and still holds `v2`; the import reports `NotAConsumer`; `kubectl -n payments describe secretexport` shows `checkout` with `LISTED false`. Re-adding `checkout` delivers `v3` without touching the import. Deleting the import removes the copy.

### Push (US5)

As an `edit` user: `kubectl -n platform create secretexport registry --secret=registry --push --consumer-selector=''` fails, naming the `push` verb. Grant the Role from [contracts/rbac.md](./contracts/rbac.md), repeat, and label two namespaces `sharing.k8s.io/accept-push=true`.

Expected: both get `registry`; unlabelled namespaces and `kube-system` do not. A namespace labelled later receives it within 10 minutes. A namespace with a pre-existing `registry` Secret is untouched and appears with a conflict in the export's status.

### Adopt (US6)

Pre-create Secret `legacy` in `checkout`; create an import with `--target-name=legacy`.

Expected: `Conflict`, Secret unchanged. Recreate the import with `--adopt-existing`: same object (same UID) now carries the shared data and markers; an `Adopted` event exists.

### ConfigMap (US7)

Import with `--as-configmap` from an export without `--allow-configmap` → refused. With it → ConfigMap whose values are byte-identical to the source.

### Peers (US8)

Covered by the two-API-server integration test (`test/integration/secretsharing`, peer tests) rather than by hand: delivery, refresh within 2 minutes, refusal for an unlisted namespace, an unknown peer, a non-controller identity, a token replayed at another peer, and a redirect to an unregistered host.

### Disable (FR-044)

Restart without the gate. Expected: copies remain and are plain objects to their namespaces; `sharing.k8s.io` is not served. Re-enable: imports resume without being recreated.

## 4. Scale check (SC-002)

```bash
make test-integration WHAT=./test/integration/secretsharing KUBE_TEST_ARGS='-run TestPushFanout -bench .'
```

Expected: 4,000 accepting namespaces updated in under 2 minutes after a source change.
