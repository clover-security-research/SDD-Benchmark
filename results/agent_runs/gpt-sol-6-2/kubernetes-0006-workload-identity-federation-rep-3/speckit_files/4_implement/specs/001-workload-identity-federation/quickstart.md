# Validation quickstart

Use the checkout's Go toolchain and Kubernetes integration test prerequisites, including local etcd. Use the existing TLS issuer fixtures in `test/utils/oidc` and `test/integration/apiserver/oidc` to mint short-lived credentials. Run these commands to validate the federated authenticator, kubectl command, and API server integration.

```sh
make test WHAT=./pkg/kubeapiserver/authenticator
make test WHAT=k8s.io/kubectl/pkg/cmd/create
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run TestWorkloadIdentityFederation'
```

Have the integration suite start two enabled API servers against shared etcd, a second independent enabled cluster and a gate-disabled server against a copy of persisted grant data. Configure each enabled server with the same approved test issuer and mapping policy. Create `ci-system` and three product namespaces with a deployer ServiceAccount and equivalent read-only RoleBindings. Use both a CI administrator restricted to `ci-system` and product administrators restricted to their namespaces.

| Scenario | Expected result |
|---|---|
| Local GitHub-style main-branch token with default audience, same grant in the independent cluster | The identical credential reads an authorized resource on both endpoints. Writes receive Forbidden. Wrong branch, audience, invalid signature or expired token outside skew fails authentication. CLI create dry-run resolves both public aliases and outputs the requested selectors. |
| Central CI with two distinct destination audiences and consent on two targets | Each token maps only to the intended deployer. A third deployer with an equivalent RoleBinding and no consent receives no access. |
| Build-cluster ServiceAccount token and approved internal TLS issuer | Destination TokenReview returns the runtime deployer's username and UID. Approved group binding grants the requested permission. Unapproved or reserved output fails the candidate. |
| Revocation and replacement, using warmed caches and fresh and reused credentials | Delete the grant, delete the ServiceAccount, edit trust, and remove consent in separate cases. Poll both servers using direct endpoints and assert denial within 60 seconds of the successful write, including with stalled watches. Recreate the target and verify prior consent fails. Exercise alternate candidate and operator precedence independently. |
| TLS and discovery failure, approved redirects, key rotation and unknown-key load | Conditions distinguish HTTP and TLS failures. Verify destination authorization on redirects and JWKS and verify bounded, coalesced refresh. Valid tokens recover after approved issuer repair. |
| Observe identity, status and audit | Send 21 distinct subjects with increasing timestamps across both servers, repeat one, and wait for status publication. Describe shows 20 ordered distinct entries and the updated timestamp. Whoami, TokenReview and audits expose the expected identity and federation. Check metric labels for absence of identifiers and token data. |
| Concurrent CRUD and runtime gate | On both servers race creates at the limit and conflicting destination audiences. Assert committed objects satisfy both invariants. Check dry run, deletion and retry, and confirm disabled discovery and authentication with stored objects. |

For performance, run the federation benchmark from the authenticator package after implementation.

```sh
go test ./pkg/kubeapiserver/authenticator -run '^$' -bench WorkloadIdentityFederation -benchmem
```

Use the integration load case to drive 1,000 authorized requests per second per API server against equivalent federation and operator-authenticated paths after warmup. Record p99 request latency for reused credentials and a stream of distinct freshly signed tokens with equal claims. The delta must be at most 2 ms for each workload. See the [contracts](contracts/interfaces.md) for observable behavior.

## Build and runtime clusters

Configure the build cluster to issue ServiceAccount tokens using its HTTPS issuer URL. Publish its discovery document and JWKS at destinations reachable from the runtime API servers. In the runtime API server's authentication configuration, approve that exact issuer URL, each HTTPS origin used by discovery or JWKS (including redirect targets), and the destination ports and CIDRs. Set `egressSelectorType` to `cluster` or `controlplane` when using the corresponding configured route. The default route uses the control-plane egress selector.

For an internal CA, supply its PEM bundle in the operator policy under `certificateAuthorities` and in the grant under `spec.issuer.certificateAuthority`. For a publicly trusted issuer, set `allowSystemRoots: true` and omit the CA from the grant. Enable the WorkloadIdentityFederation feature gate on the runtime API servers.

In the runtime cluster, create a target ServiceAccount and grant it the required permissions. Configure a federation in the target namespace with the build issuer URL, the exact subject `system:serviceaccount:build:builder`, audience `runtime-deploy`, and a reference to the runtime ServiceAccount. Mint a credential on the build cluster with a TokenRequest.

```sh
kubectl --context=build -n build create token builder --audience=runtime-deploy --duration=10m
```

Use that credential against the runtime cluster. A runtime TokenReview with `spec.audiences: [runtime-deploy]` should report the username and UID of the runtime ServiceAccount.

The integration load case is opt-in.

```sh
KUBE_WORKLOAD_IDENTITY_FEDERATION_LOAD=1 make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run ^TestWorkloadIdentityFederationLoad$ -v'
```

## Validation results

The targeted unit and shared-etcd integration tests passed, including build-cluster credentials, issuer rotation, concurrent creates, consent withdrawal, stalled watches, RBAC, audit attribution, and kubectl create and describe.

A 600 ms Go benchmark run with `GOMAXPROCS=2` measured:

| Credential workload | Operator | Federation |
|---|---:|---:|
| Reused | 1.947 µs/op | 3.430 µs/op |
| Fresh equal-claim JWT | 154.567 µs/op | 177.425 µs/op |

The load check measures authorized ConfigMap reads on two directly addressed API servers, with the same user, groups, and RBAC for both authentication paths. The driver schedules 1,000 requests/s per server. The servers exchange authentication paths between counterbalanced windows. Both use the same in-flight request limit and run with API Priority and Fairness disabled.

| Credential workload | Server | Operator p99 | Federation p99 | Difference |
|---|---:|---:|---:|---:|
| Reused | 0 | 52.440 ms | 72.123 ms | +19.682 ms |
| Reused | 1 | 63.062 ms | 52.049 ms | −11.014 ms |
| Fresh equal-claim JWT | 0 | 137.366 ms | 81.057 ms | −56.309 ms |
| Fresh equal-claim JWT | 1 | 60.545 ms | 101.904 ms | +41.359 ms |

This run used `GOMAXPROCS=4` and disabled fsync on the disposable test etcd instance. All measured requests succeeded. The 2 ms p99 requirement was unmet.

API and client code generation, API compatibility fixtures, and OpenAPI regeneration passed. The OpenAPI script used a temporary TCP-listener check and service-account key because this environment lacks `ss`, `netstat`, and `openssl`.
