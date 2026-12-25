# Quickstart: validating Namespaced Workload Identity Federation

A run guide for proving the feature works. Contracts: [contracts/](./contracts/). Model:
[data-model.md](./data-model.md).

## Prerequisites

- A base whose binary version is 1.39. On the current 1.38 tree the gate cannot be enabled
  ([research.md R1](./research.md)); only step 1 runs there.
- Go as pinned by the repository, `etcd` on `PATH` (`hack/install-etcd.sh`).
- After changing API types: `make update`. Do not edit generated files by hand.

## 1. Unit tests

```bash
make test WHAT=./pkg/apis/authentication/validation
make test WHAT=./pkg/registry/authentication/...
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/...
make test WHAT=./pkg/kubeapiserver/...
make test WHAT=./pkg/controlplane/controller/workloadidentityfederation
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe
```

Expected: all pass. The `token/oidc` tests pass unchanged, which shows the helper move altered no
behaviour.

## 2. Integration tests

```bash
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run WorkloadIdentityFederation'
make test-integration WHAT=./test/integration/etcd
make test-integration WHAT=./test/integration/apiserver/apply
```

Expected outcomes by scenario:

| Scenario | Proves | Expected |
|---|---|---|
| Valid token, same-namespace ServiceAccount | US1, FR-017 | 200; `SelfSubjectReview` shows the ServiceAccount, its UID, the federation extra and `JTI=` |
| Unsigned, wrongly signed and expired copies of an accepted token | SC-002 | 401 each, immediately after the genuine token succeeded |
| Wrong subject, wrong audience, missing `exp`, future `iat` | FR-013 | 401 |
| Delete federation / narrow subjects / delete ServiceAccount / remove opt-in, two API servers | US2, SC-003 | same token 401 on both servers within 60 s |
| ServiceAccount recreated | US2 scenario 4 | 200 again, new UID |
| Issuer returning 404, HTML, wrong `issuer`, untrusted certificate | US3, SC-005 | `IssuerReady=False` with the matching reason; no body text in status |
| Issuer URL, `jwks_uri` or redirect resolving to loopback, link-local, RFC 1918 | US4, SC-007 | no connection reaches the listener; `DestinationNotPermitted` |
| Internal issuer with CIDR or host allow-listed, private CA | US5 | 200 |
| Federation naming the ServiceAccount issuer or a configured JWT issuer | FR-011, SC-009 | never authenticates; `IssuerReserved`; operator authenticator outcome unchanged |
| No cluster audience configured | US4 scenario 6 | `ClusterAudienceNotConfigured`; 401 |
| Cross-namespace reference without, with, and after removal of the opt-in; reference to `kube-system` | US6, SC-006 | 401 / 200 / 401 / 401 |
| Group and extra mappings, including `system:masters` | US7 | only `system:federated:<ns>:...` groups and scoped extra keys |
| Another namespace copies issuer and subjects, and tries the victim's default audience | SC-006, R8 | victim unaffected; copy rejected by validation |
| 51st federation in a namespace | FR-009 | 403 naming the limit |
| `edit` and `view` users | FR-035 | can read; cannot write; cannot write `/status` |
| Gate off | FR-038 | resource 404; token 401 |
| Sustained traffic on one federation | SC-010 | at most one status write per minute |

## 3. Manual check on a local cluster

```bash
FEATURE_GATES=WorkloadIdentityFederation=true \
RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

`hack/local-up-cluster.sh` has no pass-through for extra kube-apiserver flags. For the manual check,
add `--workload-identity-federation-audience=https://localhost:6443` to the kube-apiserver command
line it builds (next to `--feature-gates`), locally and uncommitted. Without it, step two below shows
`ClusterAudienceNotConfigured`, which is itself US4 scenario 6.

```bash
kubectl create namespace claims-api
kubectl -n claims-api create serviceaccount deployer
kubectl -n claims-api create rolebinding deployer --clusterrole=edit --serviceaccount=claims-api:deployer
kubectl -n claims-api create workloadidentityfederation github-main \
    --issuer=github --service-account=deployer \
    --subject='repo:<org>/<repo>:ref:refs/heads/main'
kubectl -n claims-api describe wif github-main
```

Expected: `IssuerReady` and `ServiceAccountFound` are `True`; accepted audiences shows
`https://localhost:6443/namespaces/claims-api/workloadidentityfederations/github-main`.

From a workflow in that repository, request an ID token with that audience, then:

```bash
kubectl --server=https://<api-server> --token="$ID_TOKEN" auth whoami
```

Expected: `system:serviceaccount:claims-api:deployer` with `authentication.k8s.io/federation` =
`claims-api/github-main`. Then `kubectl -n claims-api delete wif github-main`; the same command fails
with 401 within a minute.

## 4. Repository checks

```bash
make verify WHAT="boilerplate gofmt golangci-lint typecheck codegen openapi-spec api-groups \
    featuregates prerelease-lifecycle-tags import-boss cli-conventions metrics-naming"
```

Run `make verify` in full before sending for review.

## 5. Performance (SC-004)

```bash
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation \
    KUBE_TEST_ARGS='-run xxx -bench Authenticate -benchmem'
```

Expected: uncached verification of an RS256 and an ES256 token well under 1 ms per operation, and
rejection cost flat as the number of federations sharing the issuer grows from 1 to 10 000.
