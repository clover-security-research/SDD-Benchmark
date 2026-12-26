# Quickstart: Validate Workload Identity Federation

This is a run guide for proving the feature works. Formats are in [contracts/](./contracts/), rules in [data-model.md](./data-model.md).

## Prerequisites

- The feature is implemented, and the tree is at binary version 1.39 ([R14](./research.md#r14-version-and-enablement)).
- etcd for integration tests: `hack/install-etcd.sh`, then add `third_party/etcd` to `PATH`.
- For the manual scenarios: two local clusters, or one cluster and a CI system with OIDC tokens.

## Automated checks

```bash
make test WHAT="./pkg/serviceaccount/federation ./pkg/registry/authentication/... ./plugin/pkg/auth/authenticator/token/federation/..."
make test WHAT="./pkg/apis/authentication/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy ./staging/src/k8s.io/kubectl/pkg/cmd/create"
make test WHAT="./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc"   # helper move changed nothing
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS="-run TestWorkloadIdentityFederation"
make test-integration WHAT=./test/integration/etcd
go test ./plugin/pkg/auth/authenticator/token/federation -run '^$' -bench . -benchmem
make verify
```

Expected: all pass. The benchmark, together with the load test, supports the 2 ms p99 target of SC-003.

## Cluster setup

Write a policy file as shown in [operator-config.md](./contracts/operator-config.md#file) with at least `clusterAudience`, then:

```bash
FEATURE_GATES=WorkloadIdentityFederation=true \
RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Add `--workload-identity-federation-config` to the kube-apiserver arguments. Then `kubectl api-resources | grep wif` lists the resource.

## Scenarios

`$TOKEN` is an ID token issued for the effective audience. `fk` means `kubectl --kubeconfig=/dev/null --server=$SERVER --certificate-authority=$CA --token=$TOKEN`.

### 1. Trust a CI branch (story 1)

```bash
kubectl create namespace claims-api
kubectl -n claims-api create serviceaccount deployer
kubectl -n claims-api create rolebinding deployer --clusterrole=edit --serviceaccount=claims-api:deployer
kubectl -n claims-api create wif deployer --issuer=github --serviceaccount=deployer \
  --subject=repo:vantor/claims-api:ref:refs/heads/main
kubectl -n claims-api get wif deployer -o jsonpath='{.status.effectiveAudiences}'
fk auth whoami
```

Expected: `system:serviceaccount:claims-api:deployer`, with the federation in the extra values. A token from another branch gets `401`. So does the valid token with one signature character changed, sent straight after a success.

### 2. Revoke (story 2)

Run `fk get pods -n claims-api` in a loop against each API server, then `kubectl -n claims-api delete wif deployer`.

Expected: `401` everywhere within 60 seconds. Repeat by deleting the ServiceAccount instead, then recreate it: access returns without editing the federation, with a new UID.

### 3. Cross-namespace consent (story 3)

In `ci-system`, create a federation targeting `payments:deployer`.

| State | Expected |
|---|---|
| ServiceAccount missing | `401`; `ServiceAccountUnavailable` |
| Exists, no consent | `401`; same reason and message |
| `allowedFederations: [{namespace: ci-system}]` | Authenticates as `payments/deployer` |
| Consent removed | `401` within 60 seconds |

### 4. Diagnose an issuer (story 4)

Point federations at: a page returning HTML, an unknown host, a self-signed server without its CA, a private address, and a discovery document naming another issuer.

Expected: a user with only `view` can name each fault from `kubectl describe wif`. Nothing from a response body appears. The private address receives no connection.

### 5. Build cluster to runtime cluster (story 5)

On the runtime cluster, permit the build cluster's issuer host **and** its `jwks_uri` host, with ports. In the build cluster, project a ServiceAccount token whose `audience` is the runtime federation's effective audience.

Expected: it authenticates. An ordinary build-cluster token does not. Without the permission, `IssuerReady` is `DestinationNotPermitted`.

### 6. One step, two clusters (story 6)

Create the same federation on clusters with different `clusterAudience` values. Request one token per cluster.

Expected: each token works only on its own cluster.

### 7. Group mapping (story 7)

Submit a group mapping without an approval, with a matching approval, and with the same issuer URL but another `discoveryURL` or CA.

Expected: only the matching approval is accepted. Remove the approval from the file: the federation stops authenticating within 60 seconds, and `Accepted` becomes `False`.

### 8. Feature off

Restart without the gate and the config flag.

Expected: the resource is not served, federated tokens get `401`, and all other authentication behaves as before.

## Audit check

For any successful federated request, the audit event contains the ServiceAccount user and the three annotations in [authentication.md](./contracts/authentication.md#audit-annotations).
