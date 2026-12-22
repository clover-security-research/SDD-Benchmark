# Validation quickstart

Use the checkout's Go toolchain and Kubernetes integration test prerequisites, including local etcd. Use the existing TLS issuer fixtures in `test/utils/oidc` and `test/integration/apiserver/oidc` to mint short-lived credentials. The federation tests and CLI command are planned deliverables. The following commands target the suite once implemented.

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
