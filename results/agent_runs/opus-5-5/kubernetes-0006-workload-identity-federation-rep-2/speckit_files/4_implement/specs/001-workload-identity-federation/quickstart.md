# Quickstart: Validating Namespaced Workload Identity Federation

Runnable scenarios that show the feature works end to end. The API shape is in [contracts/workloadidentityfederation-api.md](./contracts/workloadidentityfederation-api.md), authentication semantics in [contracts/authentication-behavior.md](./contracts/authentication-behavior.md), operator settings in [contracts/operator-configuration.md](./contracts/operator-configuration.md).

## Prerequisites

- A Go toolchain matching `go.mod` (`go 1.27`), `etcd` from `hack/install-etcd.sh`, Docker for `kind`/`local-up-cluster.sh` scenarios.
- `make update` has been run after the API types were added (generated code, OpenAPI, featuregate list).

## 1. Unit and package checks

```bash
make test WHAT="./pkg/apis/authentication/... ./pkg/registry/authentication/... ./pkg/serviceaccount/federation/..."
make test WHAT="./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/... ./staging/src/k8s.io/apiserver/pkg/apis/apiserver/..."
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/create/... ./staging/src/k8s.io/kubectl/pkg/describe/..."
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
```

Expected: all pass. The `oidc` package's existing tests pass **unchanged**, which shows the `ClaimsEvaluator` extraction didn't change structured authentication behaviour.

## 2. Latency budget (SC-003)

```bash
go test ./pkg/serviceaccount/federation/ -run '^$' -bench BenchmarkAuthenticate -benchtime 20000x -count 5
```

Expected, on CI-class hardware: `BenchmarkAuthenticate/RS256-fresh-token` and `/ES256-fresh-token` p99-equivalent (reported through `b.ReportMetric` as `p99-ns/op`) ≤ 1 ms, leaving headroom under the 2 ms budget. `/no-match-issuer` ≤ 20 µs.

## 3. Integration scenarios

```bash
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS="-run TestWorkloadIdentityFederation"
make test-integration WHAT=./test/integration/etcd KUBE_TEST_ARGS="-run TestEtcdStoragePath"
```

The integration test starts kube-apiserver with `WorkloadIdentityFederation=true`, `--runtime-config=authentication.k8s.io/v1alpha1=true` and a configuration file that allows `127.0.0.1/32` (the `httptest` TLS issuer). Sub-tests and expected outcomes:

| Sub-test | Expected |
|---|---|
| `Story1/MatchingToken` | 200; `SelfSubjectReview` shows `system:serviceaccount:claims-api:deployer`, SA UID, SA groups, `authentication.k8s.io/federation=claims-api/github-main`, `credential-id=JTI=...` |
| `Story1/WrongBranch`, `WrongIssuer`, `Expired`, `BadSignature`, `WrongAudience`, `NoExp`, `LifetimeTooLong` | 401 |
| `Story1/OperatorAuthenticatorWins` | identity from the structured JWT authenticator, no federation extra |
| `Story1/GateOff` | resource 404, token 401, bound SA tokens unaffected |
| `Story2/DeleteFederation`, `DeleteServiceAccount`, `NarrowSubjects`, `ChangeAudience` | 401 within 60 s; measured duration logged |
| `Story2/RecreateServiceAccount` | 200 with new UID within 60 s |
| `Story3/IssuerHTML`, `Issuer404`, `UntrustedCA`, `RefusedConnection`, `DisallowedDestination`, `IssuerMismatch` | `IssuerReady=False` with URL, status, content type, size, reason; message contains no body bytes (asserted with a sentinel string in the fake response) |
| `Story3/RecentSubjects` | ≤ 20 subjects, newest first; ≤ 1 status write per 30 s per federation per API server (counted via audit) |
| `Story4/CrossNamespaceNoConsent` → `WithConsent` → `WithdrawConsent` | 403 with annotation hint → created and 200 → 401 within 60 s, `ServiceAccountFound=False/ConsentWithdrawn` |
| `Story4/SameNamespaceNoTokenRights` | 403 for a user with federation `create` but without `serviceaccounts/token` |
| `Story5/PrefixSubject`, `OwnSAIssuerReserved` | build:* matches, other:* 401; own issuer → 403 at create |
| `Story6/GroupMapping*` | prefix allowed → groups present; no prefixes configured → 422 naming `allowedGroupPrefixes`; expression yielding `system:masters` → 401 and `MappingValid=False` |
| `Story7/DefaultAudience` | default-audience token accepted; explicit-audience federation rejects it |
| `Security/ForgedRecentSubject` | after a successful login, an `alg=none` token and a re-signed-with-attacker-key token with identical `iss/sub/aud` → 401 |
| `Security/Ambiguous` | two federations → different SAs → 401, both report `Ambiguous=True` with a count and no foreign names |
| `Security/RedirectToLoopback`, `DNSRebind` | fetch refused, `DestinationNotAllowed` |
| `TokenReview` | same identity as direct request; with `spec.audiences` outside `--api-audiences` → unauthenticated |
| `RateLimitedRefresh` | burst of unknown-`kid` tokens → ≤ 3 JWKS fetches, rest rejected immediately (not queued) |

## 4. Manual end-to-end on a local cluster

```bash
FEATURE_GATES=WorkloadIdentityFederation=true \
RUNTIME_CONFIG="authentication.k8s.io/v1alpha1=true" \
hack/local-up-cluster.sh
```

In another shell, with an issuer reachable on a public address (or an allowed internal one via `--workload-identity-federation-config-file`):

```bash
kubectl create ns claims-api
kubectl -n claims-api create sa deployer
kubectl -n claims-api create rolebinding deployer-edit --clusterrole=edit --serviceaccount=claims-api:deployer
kubectl create wif github-main -n claims-api --issuer=<issuer-url> --service-account=deployer --subject=<sub>
kubectl -n claims-api describe wif github-main      # expect IssuerReady=True within ~10 s
kubectl --token="$(mint-token --aud kubernetes.io/workload-identity --sub <sub>)" auth whoami
# expect: system:serviceaccount:claims-api:deployer and authentication.k8s.io/federation=claims-api/github-main
kubectl -n claims-api delete wif github-main
# repeat whoami: expect 401 within 60 s
```

`mint-token` stands for any issuer-side tool. The e2e test uses an agnhost-served issuer that signs with a known key.

## 5. e2e

```bash
make WHAT=test/e2e/e2e.test
_output/bin/e2e.test --ginkgo.focus='\[Feature:WorkloadIdentityFederation\]' --feature-gates=WorkloadIdentityFederation=true
```

Expected: Stories 1, 2 and 5 pass on a cluster with the gate and runtime config enabled.

## 6. Repository verification

```bash
make verify WHAT="gofmt golangci-lint codegen openapi-spec featuregates boilerplate"
hack/verify-featuregates.sh
```

Expected: clean. The generated files are up to date and the boilerplate headers are present on every new `.go` file.
