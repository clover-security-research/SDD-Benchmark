# Quickstart: validating Workload Identity Federation

Details: [contracts/](contracts/), [data-model.md](data-model.md). Run from the repo root.

## 1. Unit and integration tests

```bash
make update                                                        # generated code, clients, openapi, bootstrap golden files
make test WHAT=./pkg/apis/authentication/... GOFLAGS=-v            # validation, roundtrip
make test WHAT=./pkg/registry/authentication/...
make test WHAT=./pkg/kubeapiserver/authenticator/...               # authenticator, issuer manager, SSRF policy
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/...   # refactor must stay green (SC-007)
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe
make test-integration WHAT=./test/integration/apiserver/federation GOFLAGS=-v
make verify
```

## 2. Benchmark (FR-019 / SC-003)

```bash
go test ./pkg/kubeapiserver/authenticator/federation -run xxx -bench BenchmarkFederatedAuthenticate -benchtime=10s
```
Expected: p99 added latency ≤2 ms with a distinct token per request at 1,000 req/s.

## 3. Manual scenario (local cluster)

```bash
hack/local-up-cluster.sh   # with FEATURE_GATES=WorkloadIdentityFederation=true, RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true,
                           # and the allowed-group-prefixes flag set via API_SERVER extra args if mapping is tested
kubectl create ns claims-api && kubectl -n claims-api create sa deployer
kubectl -n claims-api create rolebinding d --clusterrole=edit --serviceaccount=claims-api:deployer
kubectl -n claims-api create wif gh --issuer=github --service-account=deployer --subject='repo:acme/claims-api:ref:refs/heads/main'
kubectl -n claims-api describe wif gh        # IssuerReady, ServiceAccountFound, ConsentGranted
```

Use a test issuer (integration tests provide one) and expect:

| Action | Expected |
|--------|----------|
| valid token, subject match | `kubectl --token=$T auth whoami` shows the ServiceAccount plus federation and credential-ID extra |
| wrong subject / audience / signature / expired | 401 (SC-004) |
| delete the WIF or the ServiceAccount | 401 within 60 s (SC-002) |
| WIF in `ci-system` → `team-a/deployer` | 401 and `ConsentGranted=False`; after annotating `authentication.k8s.io/allowed-federations=ci-system/gh`, authenticates; after removal, 401 within 60 s |
| issuer returning an HTML 502, an unreachable host, bad TLS, `127.0.0.1` | `IssuerReady=False` with URL+status+≤1 KiB body, the dial/TLS error, or the policy reason (SC-005) |
| gate off | resource absent from discovery; federated token 401; `make test` oidc/authenticator suites unchanged (SC-007) |
| map a group outside the allowed prefixes or `system:*` | create rejected (US6) |
