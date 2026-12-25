# Quickstart: validating Cross-Namespace Secret Sharing

Object shapes are in [api.md](contracts/api.md); flags and files are in [operations.md](contracts/operations.md).

## Prerequisites

- A Linux host with the repository's Go toolchain, and etcd from `hack/install-etcd.sh` on `PATH`.
- For live clusters, `DefaultKubeBinaryVersion` must be 1.39 (research R2). The automated tests do not need this.

## Automated checks

```bash
make update
make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/... ./plugin/pkg/admission/secretsharing/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy ./pkg/controlplane/apiserver/..."
make test WHAT="./test/declarative_validation/sharing/..."
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe"
make test-integration WHAT=./test/integration/secretsharing GOFLAGS=-v
make test-integration WHAT=./test/integration/etcd
make verify
```

All must pass.

## Start a cluster

```bash
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

For scenario 3, add `platform` to `--secret-sharing-push-source-namespaces` on kube-controller-manager.

## 1. Share with named namespaces

```bash
kubectl create ns payments; kubectl create ns checkout; kubectl create ns billing
kubectl -n payments create secret generic signing --from-literal=key=MARKER-v1
kubectl -n payments create secretexport signing --secret=signing --to-namespace=checkout
kubectl -n checkout create secretimport signing --from=payments/signing --target=signing
kubectl -n checkout wait secretimport/signing --for=condition=Synced --timeout=60s
kubectl -n billing create secretimport signing --from=payments/signing --target=signing
kubectl -n billing create secretimport absent --from=payments/absent --target=absent
```

**Expect**: `checkout` syncs. Both `billing` commands fail with the same message apart from the export name.

## 2. Rotate, remove, rotate

1. Change the source to `MARKER-v2`. **Expect** `checkout/signing` to match within 60 s.
2. Replace `checkout` with `billing` in `spec.consumers.namespaces`, then change the source to `MARKER-v3`.
3. **Expect**, after 60 s: `checkout/signing` still holds `MARKER-v2`, its import reports `NotAConsumer`, and the export shows `checkout` with `listed: false`.
4. List `checkout` again. **Expect** `MARKER-v3` without recreating the import.
5. Delete and recreate the export. **Expect** `ExportMissing`, and the copy unchanged.

## 3. Push

1. Create a replicator-style `regcred` Secret in a namespace labelled `sharing.k8s.io/accept-push=true`, and watch it with `kubectl get secret regcred -w`.
2. Push from `platform` without adoption. **Expect** `TargetConflict` on the export and no change to `regcred`.
3. Set `adoptionPolicy: Adopt`. **Expect** an in-place update: same UID, no delete event.
4. Create another labelled namespace. **Expect** `regcred` there within 60 s.
5. Repeat from a namespace that is not designated. **Expect** `PushSourceNotDesignated` and no writes.

## 4. Diagnose without values

As a `view` user, describe the objects from scenarios 1 to 3. Then search for the marker:

```bash
kubectl get secretexports,secretimports,events -A -o yaml | grep MARKER
```

**Expect**: Each failure has a reason and a next step, and the search finds nothing. Search component logs and `/metrics` for the marker as well.

## 5. ConfigMap

**Expect**: Importing with `--target-as=ConfigMap` reports `ConfigMapNotPermitted` until the owner names keys and sets `configMapPolicy: Allow`. Setting `Allow` without `keys` is refused.

## 6. Peer clusters

Covered by `test/integration/secretsharing` with two API servers. It must show that:

- import and rotation work, and an outage keeps the last copy and then recovers;
- an unregistered cluster ID causes no connection;
- a token for another ServiceAccount, or for another peer's audience, is refused;
- a refused redirect target receives no request;
- with a `RequestResponse` audit policy for everything, the marker is absent from `secretexports/data` audit events;
- text returned by a hostile peer never reaches status, events or logs.

## 7. Bootstrap

Apply a new namespace labelled `sharing.k8s.io/bootstrap-from: payments` and its import together. **Expect** `AwaitingApproval` with no copy, whether or not the export exists. After the owner lists the namespace, **expect** `Synced`.

## 8. Disable the feature

Restart both components with the gate off. **Expect**: copies remain, and namespaces containing imports can be deleted.

## 9. Scale

Push to 4,100 accepting namespaces with default client limits, then rotate. **Expect**: 99% updated within 60 s, all within 2 min, and an export status with at most 1,000 entries and correct counts.

## Validation record (2026-12-25)

| What | Result |
|---|---|
| Automated checks | Pass. `make update` and `make verify` were run script by script; the checks that need a clean tree ran in a scratch copy. |
| Scenarios 1 to 5, 7 and 8 | Pass with kube-apiserver, kube-controller-manager and kubectl built from a scratch copy in which only `DefaultKubeBinaryVersion` was raised to 1.39. There were no nodes, so no Pod mounted a copy. |
| Scenario 6 | Pass, `test/integration/secretsharing`. |
| Scenario 9 | Pass, `TestScale`. The measured times are in research R6. |
| `test/e2e/auth/secret_sharing.go` | Compiles, and registers its tests in a 1.39 binary. **Not run**: this needs a cluster with nodes and a 1.39 binary. |

With the binary at 1.38, `api/openapi-spec` and `api/discovery` do not contain the API. Run `hack/update-openapi-spec.sh` again after the version is raised.
