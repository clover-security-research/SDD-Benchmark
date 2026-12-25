# Quickstart: validating Workload Identity Federation

Prereqs: Go toolchain per `go.mod`, a local checkout. Details: [data-model.md](data-model.md),
[contracts/](contracts/).

## 1. Generated code and unit tests

```bash
make update                                   # codegen, openapi, feature-gate/doc files, fixtures
make test WHAT=./pkg/apis/authentication/... GOFLAGS=-v
make test WHAT=./pkg/registry/authentication/... 
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/...
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/...   # no regression (FR-028)
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create/...
```
Expect: all pass; `git status` clean after `make update` except intended files.

## 2. Integration (maps to user stories)

```bash
make test-integration WHAT=./test/integration/apiserver/oidc GOFLAGS=-v -run 'WorkloadIdentityFederation'
make test-integration WHAT=./test/integration/auth GOFLAGS=-v -run 'WorkloadIdentityFederation'
```
Expected scenarios: US1 accept/deny matrix; US2 revocation (federation delete, SA delete, update)
≤ 60 s; US3 `IssuerReady` messages for captive-portal 200, 502, bad cert; US4 consent matrix (reject →
grant `federate` → accept → revoke → reject ≤ 60 s); US5 mappings/reserved values; US6 custom CA, redirect,
unknown kid; US7 audience rules; US8 cap; gate off ⇒ 404 on resource and tokens rejected; SSRF
(metadata IP, loopback, rebind, redirect-to-internal) refused.

## 3. Manual run against a local cluster

```bash
hack/local-up-cluster.sh   # with FEATURE_GATES=WorkloadIdentityFederation=true and
                           # RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true
kubectl create namespace demo
kubectl -n demo create serviceaccount deployer
kubectl -n demo create rolebinding deployer-view --clusterrole=view --serviceaccount=demo:deployer
kubectl -n demo create wif ci --issuer=https://issuer.example --service-account=deployer \
  --subject=repo:org/app:ref:refs/heads/main
kubectl -n demo describe wif ci               # IssuerReady / ServiceAccountFound
kubectl --token="$ID_TOKEN" auth whoami      # system:serviceaccount:demo:deployer + federation extra
kubectl -n demo delete wif ci; sleep 60; kubectl --token="$ID_TOKEN" auth whoami   # Unauthorized
```

## 4. Performance gate

```bash
go test ./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation -run xxx \
  -bench BenchmarkFederatedAuthenticate -benchtime 5s
```
Pass: p99 added latency ≤ 2 ms at 1 000 req/s with 90% repeated subjects (FR-025/SC-003).

## 5. Repo verification

```bash
make verify
```
