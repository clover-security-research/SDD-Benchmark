# Quickstart: Validate Workload Identity Federation

This guide validates a feature-enabled Kubernetes API server against an HTTPS test or CI OIDC issuer. It assumes the implementation has added the API resources, CLI command, and integration coverage described by the [API contract](contracts/workload-identity-federation-api.md). Do not use a production ServiceAccount or token for this validation.

## Prerequisites

- A Kubernetes source checkout with the feature implemented and a test API server configured with `--feature-gates=WorkloadIdentityFederation=true`.
- A reachable HTTPS OIDC issuer whose discovery document and JWKS are valid and whose signing key is available to the test issuer.
- API-server egress must allow issuer discovery and JWKS traffic. Private routable issuer addresses require an operator-configured control-plane egress policy; loopback, link-local, and cluster service destinations are rejected.
- A short-lived signed test token with the test issuer, `exp`, `nbf`, `iat`, `aud`, and `sub` claims.
- `kubectl` built from this checkout and credentials that can create namespaces, ServiceAccounts, RoleBindings, federation resources, and TokenReviews.
- The federation API gate is alpha and off by default; without enabling it, discovery must not advertise `workloadidentityfederations` and WIF authentication must not occur.
- The API server enforces a default limit of 50 federations per namespace. Operators can set `--workload-identity-federation-max-per-namespace` to another positive value.

Set local shell values for the test environment:

```sh
export WIF_NAMESPACE=wif-quickstart
export WIF_ISSUER=https://issuer.example.test
export WIF_SUBJECT=repo:example/app:ref:refs/heads/main
export WIF_TOKEN='<short-lived signed test token>'
```

Replace the test issuer, subject, and token with values from the test issuer. The token audience must be `kubernetes.io/workload-identity` unless the federation explicitly configures another audience.

## Configure a same-namespace federation

```sh
kubectl create namespace "$WIF_NAMESPACE"
kubectl -n "$WIF_NAMESPACE" create serviceaccount deployer
kubectl -n "$WIF_NAMESPACE" create rolebinding deployer-view \
  --clusterrole=view --serviceaccount="$WIF_NAMESPACE":deployer
kubectl -n "$WIF_NAMESPACE" create workloadidentityfederation ci-deployer \
  --issuer="$WIF_ISSUER" \
  --service-account=deployer \
  --subject="$WIF_SUBJECT" \
  --audience=kubernetes.io/workload-identity
```

Expected result: the command creates `ci-deployer`; the object targets the existing `deployer` ServiceAccount. Issuer status becomes ready after discovery and signing-key retrieval succeed.

Inspect configuration and status:

```sh
kubectl -n "$WIF_NAMESPACE" describe wif ci-deployer
```

Expected result: the output shows issuer and target ServiceAccount readiness, configuration, and recent accepted subjects after successful authentication. A failed issuer fetch shows an actionable attempted URL/status or connection/TLS error with no more than a 1 KiB response excerpt.

## Authenticate and inspect the identity

```sh
kubectl --token="$WIF_TOKEN" auth whoami -o json
```

Expected result: the authenticated user is `system:serviceaccount:<namespace>:deployer`, has the target ServiceAccount UID and standard ServiceAccount groups, and includes the federation identifier `<namespace>/ci-deployer` in `user.extra`. If `jti` is present, the credential identifier is also exposed in an extra attribute.

Repeat the request with a token whose issuer, signature, time claim, audience, subject, or claim-validation result is invalid.

Expected result: the token does not authenticate through this federation. A token accepted by an operator-configured authenticator still resolves to that configured identity.

## Validate TokenReview behavior

Submit a `authentication.k8s.io/v1` TokenReview using the same valid external token and a caller authorized to create TokenReviews. The expected result is `status.authenticated: true`, the same ServiceAccount identity/extras as `kubectl auth whoami`, and an audience intersection when audiences are requested. The same TokenReview with an invalid token must be unauthenticated. Federated results must not be reported as Kubernetes-issued ServiceAccount tokens.

## Validate cross-namespace consent

Create a second namespace and a ServiceAccount there. Point a federation in the first namespace at that account.

1. Before creating a target-namespace grant, authenticate with the matching token: authentication must fail.
2. Create a `WorkloadIdentityFederationGrant` in the target namespace naming the source federation and local ServiceAccount, using the manifest in the [API contract](contracts/workload-identity-federation-api.md).
3. Authenticate again: it must succeed as the target ServiceAccount.
4. Delete the grant and retry during the 60-second revocation window: authentication must stop within 60 seconds.

The federation creator must not be able to create or modify that grant unless it has independent authorization in the target namespace.

## Validate revocation and limits

- Authenticate successfully, delete the federation, and retry the same token. It must stop authenticating through that federation within 60 seconds.
- Repeat after deleting the target ServiceAccount. The request must fail; recreate the account and confirm the new UID is used.
- Create federations until the configured namespace maximum is reached. The next create and any update that would exceed the cap must be rejected. Run concurrent create requests against multiple API-server replicas and confirm the cap is never exceeded.
- The API server provisions a protected ResourceQuota reservation for the configured federation count. Do not delete or edit the `workload-identity-federation-limit` quota.
- Disable the feature gate and confirm federation objects do not authenticate tokens while operator-configured authentication remains available.

Authentication results, issuer fetch duration, and verifier cache size are exposed through the bounded-cardinality metrics `apiserver_authentication_workload_identity_federation_authentications_total`, `apiserver_authentication_workload_identity_federation_issuer_fetch_duration_seconds`, and `apiserver_authentication_workload_identity_federation_verifier_cache_entries`. Their labels do not contain token, subject, issuer, or namespace values.

## Focused repository validation

After implementation, run the relevant unit and integration targets:

```sh
make test WHAT=./pkg/kubeapiserver/authenticator
make test WHAT=./pkg/registry/authentication/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test-integration WHAT=./test/integration/auth
```

Expected result: tests cover signature/time/audience/subject/CEL rejection, duplicate issuer candidate order, authenticator precedence, grant checks, status bounds, limit concurrency, feature-off behavior, TokenReview, and the 60-second revocation paths. For the performance criterion, run the federation authentication benchmark at 1,000 requests/second per API server and verify added p99 latency is at most 2 ms.
