# Quickstart: validating Cross-Namespace Secret Sharing

How to prove the feature works once implemented. Object shapes are in
[contracts/api-types.md](./contracts/api-types.md); roles in [contracts/rbac.md](./contracts/rbac.md);
the peer protocol in [contracts/peer-fetch.md](./contracts/peer-fetch.md).

## Prerequisites

- A build of this repository (`make`) and etcd on `PATH` (`hack/install-etcd.sh`).
- After changing API types: `make update`, then `make verify` (generated files are never edited by hand).

## Automated checks

```bash
# API types, validation, entitlement, registry policy checks
make test WHAT=./pkg/apis/sharing/... GOFLAGS=-v
make test WHAT=./pkg/registry/sharing/... GOFLAGS=-v

# Controller: render, target writer, peer client
make test WHAT=./pkg/controller/secretsharing/... GOFLAGS=-v

# Bootstrap RBAC fixtures and feature gate list
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./pkg/features/...

# kubectl create / describe
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create/... 
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe/...

# End to end against a real API server and controller, including two-cluster peer scenarios
make test-integration WHAT=./test/integration/secretsharing GOFLAGS=-v

# New group registered everywhere it must be (storage paths, discovery, OpenAPI)
make test-integration WHAT=./test/integration/etcd
```

Expected: all pass. The integration package is the acceptance suite; its tests map to spec items:

| Test area | Covers |
|-----------|--------|
| Pull: create, key subset, key mapping, rotation, import delete, export delete | US1, FR-001 to FR-020 |
| Entitlement: unlisted namespace, self-labelled namespace against explicit list, forged `exportRef.uid`, re-export of a copy, removal then rotation, re-add | US2, SC-005, SC-006 |
| Authorization: export without Secret read, push without `push`, adopt without `update` | FR-007, FR-022, FR-026 |
| Push: fan-out, late namespaces, excluded and non-accepting namespaces, adopt, conflict, drift repair, retention | US3, SC-007, SC-008 |
| Status as `view`: reasons visible, copy unreadable, no values in status/events/logs | US4, SC-011 |
| ConfigMap form: allowed, refused, binary values, kind mismatch | US5 |
| Peers: happy path, unknown cluster ID, unlisted namespace, non-controller identity from the peer, redirect to unregistered host, wrong CA, peer down, removal | US6, FR-030 to FR-036 |
| Gate off after use: API gone, copies intact | FR-041 |
| Scale: one push export to 4,000 namespaces, rotation time with `--kube-api-qps=50` | SC-002 |

## Manual walkthrough (single cluster)

```bash
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

In another shell (`export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig`):

```bash
kubectl create namespace payments
kubectl create namespace checkout
kubectl create namespace marketing
kubectl -n payments create secret generic signing-key --from-literal=key=v1 --from-literal=other=x

# Owner publishes one key to checkout
kubectl -n payments create secretexport signing-key --secret=signing-key --key=key --to-namespace=checkout

# Consumer imports
kubectl -n checkout create secretimport signing-key --from=payments/signing-key
kubectl -n checkout wait secretimport/signing-key --for=condition=Synced --timeout=60s
kubectl -n checkout get secret signing-key -o jsonpath='{.data}'      # only "key"

# Not listed: refused at creation, same message as for a non-existent export
kubectl -n marketing create secretimport signing-key --from=payments/signing-key
kubectl -n marketing create secretimport nope --from=payments/does-not-exist

# Rotation reaches the copy within 60 seconds
kubectl -n payments create secret generic signing-key --from-literal=key=v2 --dry-run=client -o yaml | kubectl apply -f -
kubectl -n checkout get secret signing-key -o jsonpath='{.data.key}' | base64 -d   # v2

# Owner removes checkout, then rotates: copy stays at v2
kubectl -n payments patch secretexport signing-key --type=merge -p '{"spec":{"consumers":{"namespaces":[]}}}'
kubectl -n payments create secret generic signing-key --from-literal=key=v3 --dry-run=client -o yaml | kubectl apply -f -
kubectl -n checkout describe secretimport signing-key     # Synced=False, NotAConsumer
kubectl -n payments describe secretexport signing-key     # checkout LISTED=false
kubectl -n checkout get secret signing-key -o jsonpath='{.data.key}' | base64 -d   # still v2
```

Push (as cluster admin, who holds every verb):

```bash
kubectl label namespace checkout sharing.k8s.io/accept-push=true
kubectl create namespace platform
kubectl -n platform create secret generic registry-pull --from-literal=.dockerconfigjson='{}' --type=kubernetes.io/dockerconfigjson
kubectl -n platform create secretexport registry-pull --secret=registry-pull --to-all-namespaces --push
kubectl -n checkout get secret registry-pull              # present, same type
kubectl -n marketing get secret registry-pull             # NotFound: no accept-push label
kubectl -n kube-system get secret registry-pull           # NotFound: excluded

# A namespace editor without the push verb is refused
kubectl -n payments create rolebinding dev-edit --clusterrole=edit --serviceaccount=payments:default
kubectl -n payments create secretexport pushy --secret=signing-key --to-all-namespaces --push \
  --as=system:serviceaccount:payments:default             # 403 naming the "push" verb
kubectl -n payments create secretexport pully --secret=signing-key --to-namespace=checkout \
  --as=system:serviceaccount:payments:default             # created: pull needs no extra grant
```

Expected outcomes are stated in the comments. Nothing above should print a Secret value from
`describe`, events, or component logs.

## Two-cluster check

Covered by the integration suite (two API servers in one process). To do it by hand, on each
cluster the operator performs, once per pair: a JWT issuer entry for the other cluster in the API
server's `AuthenticationConfiguration`, a `ClusterPeer` object, and a ClusterRoleBinding of
`system:secret-sharing:peer` to the peer username. Then export with `--to-cluster=ID:NS` in one
cluster, `kubectl create secretimport ... --from-cluster=ID` in the other, rotate, and confirm
convergence within 2 minutes.

## Rollback check

Restart both components with the gate off: `kubectl get secretimports` fails as an unknown
resource, and every materialized Secret and ConfigMap is still present and unchanged.
