# Quickstart: Validating Namespaced Workload Identity Federation

Validation guide for [plan.md](./plan.md). Behavior being checked is defined in [contracts/](./contracts/) and [data-model.md](./data-model.md); this file only says how to exercise it.

## Prerequisites

- Linux build host with Go per `go.mod`, `etcd` installed via `hack/install-etcd.sh` (integration tests).
- Generated code current: `make update` passes, then `make verify` passes (codegen, API compatibility fixtures, OpenAPI, feature lists, bootstrap-policy fixtures).
- For the manual walk-through: a local cluster from `hack/local-up-cluster.sh` started with
  `FEATURE_GATES=WorkloadIdentityFederation=true RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true`, and a test OIDC issuer reachable over `https` (for local runs, serve one on a private address and allow it with `--workload-identity-federation-allowed-private-cidrs`).

## 1. Unit tests

```bash
make test WHAT=./pkg/apis/authentication/validation
make test WHAT=./pkg/registry/authentication/...
make test WHAT=./pkg/kubeapiserver/authenticator/...
make test WHAT=./pkg/kubeapiserver/options
make test WHAT=./staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./pkg/printers/internalversion
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
```

Expected: all pass. Must include table tests for every row in contracts/api-v1alpha1.md "Validation errors", every outcome in contracts/authentication.md "Outcome", and every reason in contracts/issuer-fetch-policy.md (using `httptest` TLS servers and a fake resolver to simulate loopback/link-local/private destinations and redirects).

Performance gate (SC-004):

```bash
go test ./pkg/kubeapiserver/authenticator/federation -run '^$' -bench BenchmarkFederatedAuthenticate -benchmem
```

Expected: per-op time well under 1 ms for one candidate federation with a group mapping and a validation rule, fresh token per iteration.

## 2. Integration tests

```bash
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run TestWorkloadIdentityFederation'
make test-integration WHAT=./test/integration/etcd
make test-integration WHAT=./test/integration/apiserver/oidc
```

Scenarios `TestWorkloadIdentityFederation` must cover (each maps to a spec story/criterion):

| Scenario | Expected |
|----------|----------|
| Story 1: allowed subject + cluster audience | request succeeds as `system:serviceaccount:claims-api:deployer` with SA UID; `SelfSubjectReview` shows the federation extra |
| Story 1 / SC-005: other branch, wrong audience, bad signature, `alg: none`, expired > 60 s, replay of a just-accepted token's claims with a forged signature | 401 every time |
| Story 1 sc.5: `edit` user creates a federation | 403; `get` allowed |
| Story 1 sc.6 / FR-042: gate off | resource absent from discovery; previously valid token gets 401; re-enable restores |
| Story 2 / SC-003: delete federation, SA, consent; remove subject | first 401 within 60 s (poll loop) |
| Story 2 sc.3: SA recreated | new UID in identity |
| Story 4: cross-namespace without/with consent; consent removed | 401 + `TargetUnavailable`; success; 401 |
| Story 4 sc.4 / SC-006: `ci-system` admin targets `kube-system` SA | never authenticates; admin cannot create consent in `kube-system` (403) |
| Story 5 sc.2 / D9: issuer = cluster SA issuer | 422 with the own-issuer message |
| Story 6 / SC-006: groups mapping incl. `system:masters`; reserved extra key | groups prefixed `system:federation:<ns>:`; reserved key 422 |
| Story 7: shared audience listed | accepted; `CrossClusterReplayable=True` |
| D8: two federations, different SAs, same token | 401; both get `Ambiguous=True` without naming each other |
| Precedence: token valid for structured-authn JWT config | identity from structured authn, federation untouched |
| No match: unknown `iss` | 401, issuer fetch counter unchanged |
| Unknown-`kid` flood (1,000 tokens) | JWKS fetches ≤ limiter bound |
| Limits: 51st federation in a namespace; new issuer beyond limit | 422/403 with limit message; reuse of existing issuer allowed |

## 3. SSRF checks (SC-007)

Covered by the issuer package unit tests and the integration test with a test issuer that redirects. Expected for each of: `https://127.0.0.1/`, `https://169.254.169.254/`, a host resolving to `10.0.0.5`, a redirect to `http://…`, a redirect to a disallowed host, a `.svc` host — `IssuerReady=False` with the matching reason, no connection attempted to the refused address (asserted with a recording dialer), and the status message contains none of: response body bytes, IP addresses, allowlist contents.

## 4. Debuggability walk-through (Story 3, SC-008)

On the local cluster:

```bash
kubectl create namespace claims-api
kubectl -n claims-api create serviceaccount deployer
kubectl -n claims-api create rolebinding deployer --clusterrole=edit --serviceaccount=claims-api:deployer
kubectl -n claims-api create wif bad-url --issuer=https://issuer.example.invalid --service-account=deployer --subject='repo:org/app:*'
kubectl -n claims-api describe wif bad-url
```

Expected: `IssuerReady=False`, reason `DNSError`, message naming the fetched URL and the hint. Repeat with a 404 path, a self-signed issuer without `certificateAuthority`, and a host not in `--workload-identity-federation-allowed-issuers`; each shows its reason from contracts/issuer-fetch-policy.md.

Then point a federation at the working test issuer, mint a token for an allowed subject with audience `https://<external-host>`, and:

```bash
kubectl --token="$TOKEN" auth whoami
kubectl -n claims-api get wif
kubectl -n claims-api describe wif <name>
```

Expected: whoami shows `system:serviceaccount:claims-api:deployer` and `Extra: authentication.k8s.io/federation  [claims-api/<name>]`; `get` shows `READY True`; `describe` lists the subject under Recent Subjects within ~1 minute.

## 5. kubectl create checks (Story 8)

```bash
kubectl -n claims-api create wif gh --issuer=github --service-account=deployer --subject=x --dry-run=client -o yaml
kubectl -n claims-api create wif gl --issuer=gitlab --service-account=deployer --subject=x --dry-run=client -o yaml
kubectl -n claims-api create wif none --issuer=github --service-account=deployer
```

Expected: issuer URLs per contracts/kubectl.md; the last fails locally with the "at least one --subject" error.

## 6. e2e (alpha job)

```bash
make WHAT=test/e2e/e2e.test
_output/bin/e2e.test --ginkgo.focus='WorkloadIdentityFederation' --feature-gates=WorkloadIdentityFederation=true
```

Expected: Story 1 and Story 2 happy-path/revocation pass against a cluster with the gate and runtime-config enabled, using an in-test issuer served from an operator-allowed address.
