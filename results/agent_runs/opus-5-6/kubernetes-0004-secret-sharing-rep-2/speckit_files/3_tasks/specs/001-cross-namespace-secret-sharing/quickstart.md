# Quickstart: validating Cross-Namespace Secret Sharing

Contracts: [API](contracts/api.md), [peer interface](contracts/shared-data.md), [flags and CLI](contracts/operator-and-cli.md).

## Prerequisites

- `DefaultKubeBinaryVersion` is 1.39 ([research R16](research.md#r16-version-prerequisite)).
- etcd for integration tests: `hack/install-etcd.sh`, then add it to `PATH`.

## Automated checks

```bash
make update
make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/... ./pkg/util/secretsharing/..."
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
(cd staging/src/k8s.io/apiserver && go test ./plugin/pkg/authenticator/token/oidc/...)
(cd staging/src/k8s.io/kubectl && go test ./pkg/cmd/create/... ./pkg/describe/...)
make test-integration WHAT=./test/integration/secretsharing GOFLAGS=-v
make test-integration WHAT=./test/integration/etcd
make verify
```

## Local cluster

```bash
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Push scenarios also need `--secret-sharing-push-namespaces=platform` on kube-apiserver and KCM.

### 1. Share, rotate, revoke (US1, US2)

```bash
for ns in payments checkout refunds marketing; do kubectl create ns $ns; done
kubectl -n payments create secret generic signing --from-literal=key=v1 --from-literal=private=x
kubectl -n payments create secretexport signing --secret=signing --key=key \
  --to-namespace=checkout --to-namespace=refunds
kubectl -n checkout create secretimport signing --from=payments/signing
kubectl -n refunds create secretimport signing --from=payments/signing
kubectl -n marketing create secretimport signing --from=payments/signing    # rejected
kubectl -n checkout wait secretimport/signing --for=condition=Synced
kubectl -n checkout get secret signing -o jsonpath='{.data}'                # only "key"

kubectl -n payments patch secretexport signing --type=merge \
  -p '{"spec":{"consumers":{"namespaces":["checkout"]}}}'
kubectl -n payments patch secret signing -p '{"stringData":{"key":"v2"}}'
```

**Expected**: within 60 s `checkout` has `v2`. `refunds` still has `v1` and reports `NotAConsumer`; `kubectl -n payments describe secretexport signing` shows it as not listed.

### 2. Push and adopt (US3)

Create `platform/registry-pull`, and a different Secret of the same name and type in a namespace labelled `sharing.k8s.io/accept-push=true`. Push without `--adopt`: the object is unchanged and the export shows `Conflict`. Recreate the export with `--adopt`: the data changes and the object's UID does not.

### 3. Rollback

Disable the gate and API with synced copies present, then restart the control plane. **Expected**: every copy still exists with the same UID after several GC cycles.

## Integration scenarios that must exist

| Scenario | Covers |
|---|---|
| Unlist, then rotate immediately, repeated under load; the removed namespace never gets the new value | FR-005, FR-023, SC-004 |
| Every consumer-controlled input varied against an unlisted namespace; zero deliveries | FR-006, SC-003 |
| Export deleted and recreated, including between import creation and first sync | FR-012 |
| API group stops being served while GC runs; copies survive | FR-040, R6 |
| Crash between copy write and status write, for both create and adopt | FR-021, FR-025 |
| Two API servers: rotation, revocation, unknown peer (request count is zero) | US6 |
| Peer tokens for an ordinary ServiceAccount, wrong audience, and a mapping that collapses usernames; all refused | FR-028, FR-029 |
| Redirect to an unregistered listener; it receives no connection | FR-030 |
| Missing versus unlisted export; responses are byte-identical | FR-011, FR-031 |
| Sentinel values searched for in status, events, logs, metrics and audit output | FR-035 |
| Token for another ServiceAccount requested as the controller; forbidden | FR-038 |

## Scale check

`test/integration/secretsharing` includes a benchmark, excluded from the default run, with one export and 5,000 consuming namespaces. **Pass**: p99 delivery latency under 60 s with default flags, for named and selector consumers. Record the result in the KEP. A second run adopts 4,100 existing copies and checks that every UID is unchanged and no copy was ever absent.
