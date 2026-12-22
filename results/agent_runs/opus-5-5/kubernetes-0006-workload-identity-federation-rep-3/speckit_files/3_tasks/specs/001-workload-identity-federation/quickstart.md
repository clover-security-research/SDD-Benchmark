# Quickstart: Validating Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Plan**: [plan.md](./plan.md)

This is a run guide that proves the feature works end to end. Schemas and behaviour are in [data-model.md](./data-model.md) and [contracts/](./contracts/). Code isn't duplicated here.

## Prerequisites

- Go toolchain from `.go-version`, etcd installed via `hack/install-etcd.sh` (needed by integration tests).
- Generated code is up to date: `make update` (never hand-edit `zz_generated.*` / `generated.pb.go`).
- For the manual scenario: a dev cluster whose kube-apiserver you can start with extra flags (for example `hack/local-up-cluster.sh` with a patched `start_apiserver`, or a kind cluster with `kubeadmConfigPatches`).

## 1. Fast checks (unit + validation)

```bash
make test WHAT=./pkg/kubeapiserver/authenticator/federation/...          # matcher, cache, conflict, identity, metrics
make test WHAT=./pkg/kubeapiserver/authenticator/federation/issuer/...   # SSRF policy, redirects, size/timeouts, classification, keyset limiter
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc   # WorkloadIdentityFederation mode: time claims, no distributed claims
make test WHAT=./staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation         # workloadIdentityFederation stanza
make test WHAT=./pkg/apis/authentication/validation
make test WHAT="./pkg/registry/authentication/workloadidentityfederation/... ./pkg/registry/authentication/workloadidentityfederationgrant/..."
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy                   # golden roles
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe"
```

Expected: all pass. Highlights to look for in `-v` output:
- Issuer tests whose response bodies contain a sentinel string assert the sentinel never appears in any observation or condition message (SC-005).
- `TestForgedTokenAfterValidToken` (S1 regression): a valid token is accepted, then a token with the same `iss`/`sub`/`aud` and a bad signature is rejected (SC-002).
- Benchmark: `make test WHAT=./pkg/kubeapiserver/authenticator/federation GOFLAGS="-run=^$ -bench=Authenticate -benchmem"`. p99-equivalent cost per uncached request should be well under 2 ms (SC-006). The benchmark reports ns/op for cold (no cache) and warm paths.

## 2. Integration scenarios

```bash
make test-integration WHAT=./test/integration/apiserver/workloadidentityfederation GOFLAGS=-v
make test-integration WHAT=./test/integration/etcd KUBE_TEST_ARGS="-run TestEtcdStoragePath"
```

The suite starts a test kube-apiserver with `--feature-gates=WorkloadIdentityFederation=true`, `--runtime-config=authentication.k8s.io/v1alpha1=true`, an `--authentication-config` containing a `workloadIdentityFederation` stanza ([contract](./contracts/authentication-configuration.md)), and in-process TLS OIDC issuers (helpers shared with `test/integration/apiserver/oidc`). Each User Story maps to tests:

| Scenario | Expected outcome |
|----------|------------------|
| US1: create SA + RoleBinding + federation; present matching token | `SelfSubjectReview` returns the SA identity with `authentication.k8s.io/federation` extra; RBAC allows exactly the binding |
| US1: wrong branch / bad signature / expired beyond 60 s / missing `exp` / `nbf` in future | 401 each |
| US1: `edit` user creates federation | 403; `edit` can get/list |
| Gate off (separate server) | resource 404; same token 401 |
| US2: delete federation / delete SA / remove subject while polling | 401 within 60 s (test asserts on measured duration); SA recreate → success with new UID; `ServiceAccountFound` toggles |
| US3: issuers returning 404, HTML 200, untrusted cert, unreachable, blocked by policy | `IssuerReady=False` with the reasons listed in [authentication-behavior.md](./contracts/authentication-behavior.md); no body bytes in status |
| US4: cross-ns ref without grant → 401 + `ServiceAccountAllowed=False`; add grant → success; remove → 401 ≤ 60 s; grant creation by user lacking `serviceaccounts/token` → 403; ref to `kube-system/*` never authenticates | as stated |
| US5: second issuer on a loopback address, blocked by default, allowed via `allowedCIDRs` | no connection is attempted while blocked (test server counts requests = 0); after allow, `IssuerReady=True` and auth works |
| US6: `oidc:` prefix without grant → 422 for static, auth fail for expression; with grant → groups present; `system:masters` never granted; reserved extra keys → 422 | as stated (SC-004) |
| US7: empty `audiences` accepts default-aud token; `audiences: [k8s-prod-eu]` rejects it | as stated |
| Conflict: two federations accept the same token | 401; both show `Conflicting=True` naming each other; `conflict` metric increments |
| SSRF: discovery redirects to `http://`, `127.0.0.1`, `169.254.169.254`, `10.x`, 11 hops | each fails with the classified reason; no request reaches the internal targets |
| TokenReview with a federated token | `authenticated: true`, same user info |
| Audit (policy level `Metadata`) | event `user.extra` contains `authentication.k8s.io/federation` |

## 3. Manual end-to-end (dev cluster)

1. Start kube-apiserver with:

   ```text
   --feature-gates=WorkloadIdentityFederation=true
   --runtime-config=authentication.k8s.io/v1alpha1=true
   --authentication-config=/etc/kubernetes/authn.yaml   # contains workloadIdentityFederation: {} (defaults)
   ```

2. As namespace admin of `claims-api`:

   ```bash
   kubectl -n claims-api create serviceaccount deployer
   kubectl -n claims-api create rolebinding deployer-edit --clusterrole=edit --serviceaccount=claims-api:deployer
   kubectl -n claims-api create wif github-main --issuer=github --service-account=deployer \
     --subject=repo:<org>/<repo>:ref:refs/heads/main
   kubectl -n claims-api describe wif github-main      # expect IssuerReady=True, ServiceAccountFound=True
   ```

3. In a GitHub Actions workflow on `main` with `permissions: id-token: write`, request an ID token with `audience=kubernetes.io/workload-identity` and run `kubectl --token="$TOKEN" auth whoami`.
   **Expected**: `system:serviceaccount:claims-api:deployer` with `Extra: authentication.k8s.io/federation [claims-api/github-main]`. `describe wif` lists the repo subject under Recent Subjects within about a minute.

4. Revocation: `kubectl -n claims-api delete wif github-main` and rerun the workflow step. **Expected**: 401 within 60 s.

5. Negative checks: `kubectl create wif x --issuer=github --service-account=deployer` (no subject) → error with example. `kubectl -n claims-api apply` a federation with `subjects: ["*"]` → 422.

## 4. Verification gates before review

```bash
make verify WHAT="codegen openapi-spec api-groups featuregates prerelease-lifecycle-tags import-boss gofmt boilerplate golangci-lint"
make verify   # full run before submitting
```

Expected: clean. Generated files changed only through `make update`.
