# Quickstart: validating Workload Identity Federation

A run guide for checking the feature once implemented. Contracts: [contracts/](./contracts/); object shape: [data-model.md](./data-model.md).

## Prerequisites

- The repository's Go toolchain and `etcd` for integration tests (`hack/install-etcd.sh`, then `export PATH="$PWD/third_party/etcd:$PATH"`).
- Generated code is current: `make update` after any change to API types (never hand-edit generated files).

## 1. Automated checks

```bash
# Unit tests
make test WHAT=./pkg/apis/authentication/validation
make test WHAT=./pkg/registry/authentication/workloadidentityfederation/...
make test WHAT=./plugin/pkg/auth/authenticator/token/federation/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./pkg/kubeapiserver/options
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe

# Integration: real kube-apiserver + local TLS issuer
make test-integration WHAT=./test/integration/apiserver/federation
make test-integration WHAT=./test/integration/apiserver/oidc      # unchanged behaviour of operator JWT authenticators
make test-integration WHAT=./test/integration/etcd                # storage fixture for the new resource
make test-integration WHAT=./test/integration/auth

# Latency evidence for SC-009
go test ./plugin/pkg/auth/authenticator/token/federation/ -run '^$' -bench AuthenticateToken -benchmem

make verify
```

Expected: all pass. The benchmark's cold path (full verification, RS256) should be well under 1 ms per token on one core; if it is not, SC-009 is at risk and the result goes back to planning — verification is not skipped to recover it.

Integration scenarios that must exist and pass (names indicative):

| Scenario | Spec reference |
|---|---|
| namespace admin creates a federation; valid token authenticates as the ServiceAccount; other subject, bad signature, expired, not-yet-valid, over-long lifetime → 401 | US1 1–3, FR-014 |
| forged token copying claims of a just-accepted token → 401 | SC-005 |
| `edit`/`view` cannot write, can read; nobody but the API server identity writes `/status` via built-in roles | US1 4, FR-028, FR-031 |
| gate off: resource 404, token 401 | US1 5, FR-033 |
| delete federation / remove subject / delete ServiceAccount / remove consent → same token 401 (asserted within a few seconds; bound is 60 s) | US2, US4 4 |
| cross-namespace: rejected without annotation, accepted with it, `kube-system` target never accepted without it | US4 |
| operator JWT authenticator and federation both match → operator identity | US5 1 |
| 51st federation refused; reserved issuer refused; reload of authentication config makes an existing federation inactive | US5 2–3, FR-003 |
| loopback / link-local / private issuer, private `jwks_uri`, redirect to private address → no connection observed, `DestinationNotPermitted` | US5 4, FR-022 |
| 404, HTML login redirect, untrusted certificate, non-JSON → documented messages; response body marker string absent from the object | US3 1–3, 6 |
| two federations, same issuer URL, different CA/discovery → keys do not cross | FR-024 |
| groups mapping yielding `system:masters` → `federation:<ns>:system:masters` only | US7 |
| TokenReview and SelfSubjectReview match direct authentication; audit event has both extra keys | FR-020, US8 |
| flood of unknown `kid` → issuer sees ≤ 1 JWKS request per 10 s; no status writes | Edge cases |

## 2. Manual walk-through on a local cluster

Start a local control plane with the feature on. A public issuer needs outbound internet from the API server; for an issuer on a private address add the host or CIDR allowance.

```bash
export FEATURE_GATES=WorkloadIdentityFederation=true
export RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true
# pass to kube-apiserver:
#   --workload-identity-federation-audience=https://<api-host>:6443
#   --workload-identity-federation-allowed-issuer-hosts=<internal-issuer-host>   (only if needed)
hack/local-up-cluster.sh
```

Steps and expected results:

1. **Create** (as a user bound only to `admin` in `claims-api`):
   ```bash
   kubectl create namespace claims-api
   kubectl -n claims-api create serviceaccount deployer
   kubectl -n claims-api create workloadidentityfederation github-main \
     --issuer=github --service-account=deployer \
     --subject=repo:<org>/<repo>:ref:refs/heads/main
   ```
   Omitting `--subject` fails client-side naming the flag.
2. **Inspect**: `kubectl -n claims-api describe wif github-main` → `IssuerReady=True`, `ServiceAccountFound=True`, effective audience `https://<api-host>:6443/claims-api`.
3. **Authenticate**: obtain an ID token from the issuer with that audience and run
   `kubectl --token="$ID_TOKEN" auth whoami` → username `system:serviceaccount:claims-api:deployer`, extra `authentication.k8s.io/federation [claims-api/github-main]`.
   A token for another audience, repository or branch → `error: You must be logged in to the server (Unauthorized)`.
4. **Recent subjects**: within about 30 s `describe` lists the subject under Recent Subjects.
5. **Revoke**: `kubectl -n claims-api delete serviceaccount deployer`; repeat step 3 with the same token → Unauthorized; `describe` shows `ServiceAccountFound=False (NotFound)`.
6. **Diagnose**: create a federation with `--issuer=https://example.com` (no discovery document) → `IssuerReady=False`, reason `HTTPStatus`, message with URL, status code, media type and size. Create one with `--issuer=https://169.254.169.254` → reason `DestinationNotPermitted`.
7. **Cross-namespace**: federation in `ci-system` with `--service-account=payments/deployer` → warning on create, tokens Unauthorized, `ServiceAccountFound=False (NotPermitted)`; then
   `kubectl -n payments annotate sa deployer authentication.k8s.io/permitted-federations=ci-system/<name>` → tokens accepted.
8. **Metrics**: `kubectl get --raw /metrics | grep apiserver_authentication_federation_` shows the four families of [contracts/observability.md](./contracts/observability.md).
9. **Gate off**: restart without the gate → `kubectl get wif` reports the resource type is unknown; the token from step 3 is Unauthorized.

## 3. Done means

- Every row of the table in section 1 has a passing test.
- `make verify` passes (generated files, boilerplate, import restrictions, feature-gate list, OpenAPI).
- With the gate off, `make test-integration WHAT=./test/integration/auth` and `./test/integration/apiserver/oidc` behave exactly as before the change.
