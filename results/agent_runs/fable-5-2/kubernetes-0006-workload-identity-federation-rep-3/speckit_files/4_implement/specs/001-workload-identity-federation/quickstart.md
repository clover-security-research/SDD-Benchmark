# Quickstart: validating Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-26

How to prove the feature works once implemented. Contracts:
[api-resource](./contracts/api-resource.md), [authentication](./contracts/authentication.md),
[operator-config](./contracts/operator-config.md), [kubectl](./contracts/kubectl.md). Entities:
[data-model.md](./data-model.md).

## Prerequisites

- This repository checked out, with the Go toolchain it pins and `etcd` on `PATH`
  (`hack/install-etcd.sh`) for integration tests.
- After changing API types: `make update`, then `make verify`. Never hand-edit generated files.

## 1. Unit tests

```bash
make test WHAT=./pkg/apis/authentication/validation
make test WHAT=./pkg/registry/authentication/...
make test WHAT=./plugin/pkg/auth/authenticator/token/federation/...
make test WHAT=./pkg/kubeapiserver/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe
```

Expected: all pass. The existing OIDC tests pass without modification (the claims-mapping extraction
is behaviour-preserving).

## 2. Integration tests (in-process API server + in-process test issuer)

```bash
make test-integration WHAT=./test/integration/auth GOFLAGS=-v KUBE_TEST_ARGS='-run TestWorkloadIdentityFederation'
make test-integration WHAT=./test/integration/etcd
make test-integration WHAT=./test/integration/apiserver/apply
make test-integration WHAT=./test/integration/apiserver/oidc
```

Scenarios the federation suite must cover, with the outcome that proves each:

| Scenario | Expected | Spec |
|---|---|---|
| Gate off | resource returns 404; a token that would match is `401` | US5-1, FR-001 |
| Valid token, listed subject, cluster audience | `SelfSubjectReview` shows `system:serviceaccount:<ns>:<sa>`, the ServiceAccount UID, standard groups, federation extra | US1-1, FR-017 |
| Same token through `TokenReview` | same identity | US8-3, FR-020 |
| Unlisted subject; wrong audience; expired; not yet valid; no `exp`; lifetime over the maximum | `401` | US1-2, US1-4, FR-015 |
| Token with `iss`/`sub`/`aud` of a just-accepted token but unsigned, `alg: none`, or signed by another key | `401` | US1-3, SC-004 |
| Two federations, same issuer URL, different CA or discovery URL | each accepts only tokens signed by its own source's keys | FR-023 |
| Delete federation; delete ServiceAccount; remove a subject; remove acceptance | the same unexpired token is `401` within 60s (expected: within seconds) | US2, SC-003 |
| Recreate ServiceAccount | authentication resumes with the new UID | US2-3 |
| Operator JWT authenticator also matches the token | identity is the operator authenticator's | US5-3, SC-009 |
| Issuer URL equals ServiceAccount issuer or an operator issuer | create is `422`; if the collision appears later, `Accepted=False/IssuerConflict` and `401` | US5-4, FR-006 |
| Namespace at the limit | create is `403` naming the limit | US5-2, FR-004 |
| Token for cluster A's audience presented to cluster B's configuration | `401` | US5-5, SC-010 |
| Cross-namespace reference without, with, then again without the annotation | `401` → authenticated → `401`; status message identical for "missing" and "not accepted" | US6, SC-005 |
| Groups mapping yields `release-eng`, `system:masters` | groups contain `system:federated:<ns>:release-eng` and `system:federated:<ns>:system:masters`; not the bare names; a RoleBinding to the marked group works, to the bare name does not | US7-1, US7-2 |
| Failing claim validation rule; non-compiling expression; reserved extra key | `401`; `422`; `422` | US7-3..5 |
| Issuer unreachable / returns 500 / returns HTML / redirects to `http` / resolves to an unpermitted address / oversized body | `IssuerReady=False` with the matching reason; message contains no byte of the response body, no header value, no resolved address | US3, US4-2, SC-006, SC-007 |
| Loopback, link-local, metadata address as issuer, also via redirect and via `jwks_uri` | never connected to, even when listed in the allowed CIDRs flag (which fails startup) | FR-024 |
| `subjects: ["*"]` on a private issuer / on github | accepted with warning / `422` | US4-3 |
| Prefix `system:serviceaccount:build-prod:*` | `…:build-prod:release` authenticates, `…:build-dev:release` does not | US4-4 |
| Unknown `kid` sent repeatedly | issuer receives at most one key request per minute from this cause | FR-023 |
| Garbage and oversized bearer tokens | rejected, issuer receives no request | FR-022 |
| `edit` / `view` user writes a federation; `admin` writes `/status` | `403` | US1-5, FR-003 |
| Many requests with several subjects, two reporters | status lists ≤ 20 distinct subjects; writes per federation stay ≤ 1/min per reporter | FR-030, SC-012 |
| Audit log of a federated and an in-cluster request for the same ServiceAccount | events differ by the federation extra attribute | US8-1, SC-011 |

Integration tests run the test issuer on loopback and enable the test-only loopback override described
in research R6; a separate test asserts loopback is refused without it.

## 3. Performance check (SC-008)

```bash
make test WHAT=./plugin/pkg/auth/authenticator/token/federation KUBE_TEST_ARGS='-run XXX -bench BenchmarkAuthenticate -benchmem'
```

Expected: uncached authentication of an RS256 and an ES256 token, with 500 federations sharing the
issuer, completes well under 2 ms per operation; the cached path is in the microsecond range.

## 4. Manual walk-through on a local cluster

Needs an OIDC issuer reachable on a non-loopback address, for example the ServiceAccount issuer of a
second cluster on a private network.

```bash
# API server (e.g. via hack/local-up-cluster.sh with extra args)
FEATURE_GATES=WorkloadIdentityFederation=true \
RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
# plus, on kube-apiserver:
#   --workload-identity-federation-audience=https://<this-cluster-api>
#   --workload-identity-federation-allowed-issuer-cidrs=<issuer CIDR>   (private issuers only)

kubectl create namespace claims-api
kubectl -n claims-api create serviceaccount deployer
kubectl -n claims-api create workloadidentityfederation build-cluster \
  --issuer=https://<build-cluster-issuer> \
  --service-account=deployer \
  --subject='system:serviceaccount:build-prod:*'
kubectl -n claims-api describe wif build-cluster
```

Expected: a warning-free create; `Accepted`, `IssuerReady` and `ServiceAccountFound` become `True`;
`Audiences` shows the cluster audience.

```bash
# On the build cluster: mint a token for the runtime cluster's audience
TOKEN=$(kubectl -n build-prod create token release --audience=https://<this-cluster-api>)

# Against the runtime cluster
kubectl --token="$TOKEN" auth whoami
```

Expected: username `system:serviceaccount:claims-api:deployer`, extra
`authentication.k8s.io/federation: [claims-api/build-cluster]`.

```bash
kubectl -n claims-api delete wif build-cluster
sleep 60; kubectl --token="$TOKEN" auth whoami     # expected: Unauthorized
```

## 5. Repository checks before review

```bash
make update
make verify
```

Expected: clean. In particular the feature-gate lists under `test/compatibility_lifecycle/reference`,
generated clients/informers/listers/apply configurations, OpenAPI and protobuf are regenerated, not
edited.
