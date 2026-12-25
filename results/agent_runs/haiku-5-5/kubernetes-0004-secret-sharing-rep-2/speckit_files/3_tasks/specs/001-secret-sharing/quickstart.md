# Quickstart: Cross-Namespace Secret Sharing

**Feature**: Cross-Namespace Secret Sharing | **Plan**: [plan.md](./plan.md) | **Contracts**: [secretsharing-api.md](./contracts/secretsharing-api.md), [peer-share-endpoint.md](./contracts/peer-share-endpoint.md)

This guide proves the feature works end to end once it is built. It is a run guide, not an implementation guide; code belongs in `tasks.md` and the implementation phase.

## Prerequisites

- A checkout of this repository on the feature branch, built with the standard tooling (`make` targets in `make help`).
- A local cluster started with the gate on, for example via `hack/local-up-cluster.sh` with `--feature-gates=CrossNamespaceSecretSharing=true` on both `kube-apiserver` and `kube-controller-manager`.
- Two namespaces for the local flow (`payments`, `checkout`) and one unlabelled namespace (`marketing`).
- For the remote flow: a second cluster with the same gate, and a structured authentication configuration that trusts the first cluster's issuer (see [research.md](./research.md) §9).

## 1. Confirm the gate controls the surface

```sh
# Gate off: the resources are not served
kubectl api-resources --api-group=sharing.k8s.io   # expect no output
```

Restart the cluster with the gate on, then:

```sh
kubectl api-resources --api-group=sharing.k8s.io   # expect secretexports, secretimports
```

Expected: the resource types appear only with the gate on (FR-037, Story 9.1).

## 2. Pull to one namespace (User Story 1)

```sh
kubectl create namespace payments
kubectl create namespace checkout
kubectl -n payments create secret generic payments-signing-key \
  --from-literal=tls.crt=v1 --from-literal=password=s3cret
kubectl -n payments apply -f - <<'EOF'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: payments-signing-key}
spec:
  secretName: payments-signing-key
  consumers:
    namespaces: [checkout]
EOF
kubectl -n checkout apply -f - <<'EOF'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: payments-signing-key}
spec:
  source: {namespace: payments, name: payments-signing-key}
EOF
kubectl -n checkout get secret payments-signing-key -o jsonpath='{.data.tls\.crt}' | base64 -d; echo
kubectl -n checkout get secretimport payments-signing-key -o jsonpath='{.status.conditions[?(@.type=="Synced")]}'; echo
```

Expected: the import reports `Synced=True`; the local Secret carries `tls.crt=v1` and `password`. A Pod in `checkout` mounts `payments-signing-key` with no spec change.

## 3. Unlisted namespace is refused at creation (User Story 1.2, User Story 7, SC-004)

```sh
kubectl -n marketing apply -f - <<'EOF'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: payments-signing-key}
spec:
  source: {namespace: payments, name: payments-signing-key}
EOF
```

Expected: rejected with a message that names `payments-signing-key`, `payments`, and `marketing` and states the namespace is not a listed consumer.

Typo in the export name in `checkout` should fail with a not-found message naming the export and `payments`.

## 4. Rotation reaches the consumer (User Story 2, FR-016)

```sh
kubectl -n payments create secret generic payments-signing-key \
  --from-literal=tls.crt=v2 --from-literal=password=s3cret --dry-run=client -o yaml | kubectl -n payments replace -f -
time until [ "$(kubectl -n checkout get secret payments-signing-key -o jsonpath='{.data.tls\.crt}' | base64 -d)" = "v2" ]; do sleep 1; done
```

Expected: the local copy shows `v2` within 60 seconds. An unchanged resubmission does not rewrite the copy; the import's `lastSyncTime` still advances on the periodic resync (FR-018, Story 2.3).

## 5. Removing a consumer does not break the copy (User Story 3, SC-003)

```sh
kubectl -n payments patch secretexport payments-signing-key --type=merge \
  -p '{"spec":{"consumers":{"namespaces":[]}}}'
kubectl -n payments get secretexport payments-signing-key -o jsonpath='{.status.consumers}'; echo
kubectl -n checkout get secret payments-signing-key   # still present
```

Expected: `checkout` shows `listed: false`; the local Secret is unchanged and still updates on a source change.

Then delete the import and confirm only the controller-created copy goes:

```sh
kubectl -n checkout delete secretimport payments-signing-key
kubectl -n checkout get secret payments-signing-key   # NotFound
```

## 6. Push into labelled namespaces (User Story 4, SC-002)

```sh
kubectl create namespace team-a && kubectl label namespace team-a sharing.k8s.io/accept-push=true
kubectl create namespace team-b && kubectl label namespace team-b sharing.k8s.io/accept-push=true
kubectl create namespace team-c   # unlabelled
kubectl -n platform create secret docker-registry registry-pull \
  --docker-server=registry.example --docker-username=u --docker-password=p
kubectl -n platform apply -f - <<'EOF'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: registry-pull}
spec:
  secretName: registry-pull
  distribution: Push
  consumers: {namespaceSelector: {}}
  push: {targetName: regcred}
EOF
kubectl get secret regcred -n team-a
kubectl get secret regcred -n team-b
kubectl get secret regcred -n team-c 2>&1   # NotFound
kubectl label namespace team-c sharing.k8s.io/accept-push=true
```

Expected: `regcred` appears in `team-a` and `team-b` only; after the label on `team-c`, the copy appears within one resync period (10 minutes by default; set a shorter period in a test cluster).

Adoption (Story 4.4): create an unmanaged `regcred` in `team-d` first, then the export: the object becomes managed, its data is replaced, and an `Adopted` event appears on the export.

## 7. Health without values (User Story 8, SC-006)

As a user with `view` and no Secret read access in `checkout`:

```sh
kubectl -n checkout describe secretimport payments-signing-key
```

Expected: `Synced`, `lastSyncTime`, `sourceResourceVersion` and reason are shown; no Secret value is printed.

## 8. Remote share (User Story 6)

On the consuming cluster, create an import with a remote source (the peer and its audience are set by the operator):

```sh
kubectl -n checkout apply -f - <<'EOF'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: cdn-webhook-key}
spec:
  source: {clusterID: region-eu, namespace: webhooks, name: cdn-webhook-key}
EOF
kubectl -n checkout get secretimport cdn-webhook-key -o jsonpath='{.status.conditions[?(@.type=="Synced")]}'; echo
```

Expected: `Synced=True` with a last sync time. Removing the requesting namespace from the peer's `remoteConsumers` entry makes the next sync fail with `RemoteUnavailable` and a message that says the consumer is not listed for that cluster; the local copy stays.

## 9. Operator excluded namespaces (User Story 9.3)

Create an export listing `kube-system` explicitly and confirm: no copy appears there, and the export carries an `ExcludedNamespaceListed` condition.

## 10. Turn the gate off

Restart with `CrossNamespaceSecretSharing=false`. The resources stop being served; existing copies remain as ordinary Secrets and stop updating (FR-039, Story 9.2).

## Automated checks

```sh
make test WHAT=./pkg/controller/secretsharing GOFLAGS=-v
make test WHAT=./pkg/apis/sharing/validation
make test-integration WHAT=./test/integration/secretsharing
make verify
```

`make verify` must pass, including generated-file checks, after `make update` (AGENTS.md).
