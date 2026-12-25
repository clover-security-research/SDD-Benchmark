# Quickstart: validating Workload Identity Federation

Details: [data-model.md](data-model.md), [contracts/](contracts/).

## Prerequisites
- Built tree (`make`), `hack/local-up-cluster.sh` or an integration-test API server.
- API server flags: `--feature-gates=WorkloadIdentityFederation=true --runtime-config=authentication.k8s.io/v1alpha1=true`.
- A test issuer. The integration tests start an in-process OIDC issuer; manual runs can use any reachable OIDC issuer you can mint tokens from.

## 1. Unit and API tests
```
make test WHAT=./pkg/apis/authentication/...
make test WHAT=./pkg/registry/authentication/...
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
```
Expected: pass, including forged-token (`alg: none`, wrong signature, expired) cases rejected (SC-005).

## 2. Integration
```
make test-integration WHAT=./test/integration/apiserver/oidc GOFLAGS=-v
make test-integration WHAT=./test/integration/auth GOFLAGS=-v
```
Scenarios: US1 happy path and RBAC limit; operator authenticator precedence; consent required cross-namespace and revoked within 60 s; SA delete/recreate; federation delete within 60 s; issuer HTTP error page shows URL, status and 1 KiB body in `IssuerReady`; redirect to loopback refused; group `system:masters` refused; gate off serves no resource and authenticates nothing.

## 3. Manual end-to-end
```
kubectl create namespace demo
kubectl -n demo create serviceaccount deployer
kubectl -n demo create rolebinding deployer --clusterrole=view --serviceaccount=demo:deployer
kubectl -n demo create wif ci --issuer=github --service-account=deployer --subject='repo:acme/app:ref:refs/heads/main'
kubectl -n demo describe wif ci          # IssuerReady, ServiceAccountFound, recentSubjects
kubectl --token="$ID_TOKEN" auth whoami  # system:serviceaccount:demo:deployer, extra federation=demo/ci
kubectl -n demo delete wif ci            # token rejected within 60 s
```
Expected outcomes: 401 for wrong subject, wrong audience, forged or expired tokens; no API server restart at any step.

## 4. Performance gate
Run the authenticator benchmark (`go test -bench` in the `workloadidentity` package) at 1,000 req/s equivalents. Expected p99 overhead ≤ 2 ms with per-request signature verification (SC-004).

## 5. Repo checks
```
make update && make verify
```
