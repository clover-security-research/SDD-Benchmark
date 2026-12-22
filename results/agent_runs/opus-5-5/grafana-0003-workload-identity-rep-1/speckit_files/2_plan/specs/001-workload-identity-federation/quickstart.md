# Quickstart: Validating Workload Identity

Runnable scenarios that prove the feature end to end. Contracts: [token-exchange](./contracts/token-exchange.md), [workload-token](./contracts/workload-token.md), [management-api](./contracts/management-api.md), [configuration](./contracts/configuration.md). Entities: [data-model.md](./data-model.md).

## Prerequisites

- Go toolchain from `go.mod`, GCC (SQLite), Node from `.nvmrc` + pnpm (frontend only).
- `jq`, `curl`.
- A test OIDC issuer. Two options:
  - **Hermetic (default)**: the fake issuer used by the API tests (`pkg/tests/api/workloadidentity`), which serves `/.well-known/openid-configuration` and a JWKS over TLS and mints signed tokens for arbitrary claims.
  - **Real**: a GitHub Actions workflow with `permissions: id-token: write` against a Grafana reachable from GitHub, or a `kind` cluster with a projected SA token (`audience: <root_url>`).

## Setup

`conf/custom.ini`:

```ini
[feature_toggles]
workloadIdentity = true

[workload_identity]
enabled = true
# Only for local testing against a fake issuer on loopback:
allowed_cidrs = 127.0.0.0/8
allow_insecure_hosts = 127.0.0.1
```

```bash
make gen-feature-toggles && make gen-go     # after code changes
make run                                     # backend on http://localhost:3000 (admin/admin)
pnpm start                                   # frontend (separate PR)
```

## Automated validation

```bash
# Unit tests (validator, matcher, glob, role mapping, describe/leak tests, outbound guard, key cache, revocation)
go test ./pkg/services/serviceaccounts/workloadidentity/...
go test -run 'TestWorkloadIdentity' ./pkg/services/authn/clients/ ./pkg/services/authn/authnimpl/...
go test ./pkg/setting/ -run TestWorkloadIdentity

# Store tests on SQL matrix
go test -run TestIntegration ./pkg/services/serviceaccounts/workloadidentity/database/
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres

# End-to-end API tests with fake issuer
go test -run TestIntegrationWorkloadIdentity ./pkg/tests/api/workloadidentity/

# Migrations: a human must regenerate the golden file once after reviewing the new migration
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden   # fails until a human runs with -update-golden

# Frontend
pnpm exec jest --no-watch public/app/features/serviceaccounts/workloadIdentity
pnpm typecheck && pnpm lint
make lint-go
```

## Manual scenarios

Variables: `G=http://localhost:3000`, `ADMIN=admin:admin`, `$IDTOKEN` = a token from the issuer.

### S1 — GitHub-style policy, exchange, API use (US1)

1. Create SA `ci-dashboards` (role Admin): `POST $G/api/serviceaccounts`.
2. Create policy (preset `github_actions`, or `generic_oidc` pointing at the fake issuer) with `repository equals kestrel/observability-as-code`: `POST $G/api/serviceaccounts/<sa>/workload-identity/policies`.
3. Exchange:
   ```bash
   curl -s $G/api/workload-identity/token \
     --data-urlencode grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
     --data-urlencode subject_token_type=urn:ietf:params:oauth:token-type:id_token \
     --data-urlencode subject_token="$IDTOKEN" | jq
   ```
   **Expect** `200`, `access_token` starting with `glwi_`, `expires_in: 3600`, `service_account_uid`, `role`.
4. `curl -H "Authorization: Bearer $WT" -X POST $G/api/dashboards/db -d '{"dashboard":{"title":"wi"}}'` → **Expect** `200`; dashboard `createdBy` is the SA.
5. `GET $G/api/serviceaccounts/<sa>/tokens` → **Expect** the workload token is not listed.

### S2 — Role mapping and cap (US2)

- Mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`: PR-ref token → `role: Viewer`, write call `403`; main-ref token → `Admin`.
- SA role Editor + mapping returning `Admin` → **Expect** `400 invalid_grant`, `failure_category: mapped_role_exceeds_sa_role`; save of that policy returned warning `role_exceeds_service_account`.
- Mapping returning `GrafanaAdmin` → `invalid_role_mapping`.

### S3 — Safe diagnostics (US3)

- Token for `brightline/dashboards-v2` → **Expect** `no_matching_policy`; `error_description` contains `repository=brightline/dashboards-v2` and `exchange_id`, and does **not** contain the policy name, SA name/UID, org ID or `kestrel/observability-as-code`.
- Expired token / tampered signature / unknown `kid` / issuer with no policy → specific categories; for the last, the fake issuer's access log shows **no** request.
- `GET $G/api/serviceaccounts/<sa>/workload-identity/exchanges/<exchange_id>` as an SA reader → expected vs actual per condition.
- `POST …/check-policy` with `exchangeId` → per-check results; history count unchanged.

### S4 — Kubernetes and outbound rules (US4)

- `check-issuer` for the fake issuer → `ok: true`, `jwksUri`, key IDs, algorithms.
- `check-issuer` for `https://169.254.169.254/` → `destination_blocked`; for a URL returning 404 → `http_status` + `404`, no body.
- Policy with pasted `keySet` → exchange succeeds with the fake issuer stopped.
- Rotate the fake issuer key, mint with new `kid` → exchange succeeds (one refresh).

### S5 — Unscoped policies (US5)

- `github_actions` policy without scoping condition → `400 workload-identity.policy.scoping-required`.
- `gitlab_self_managed` policy with no conditions → `201` with warning `no_conditions`; tokens from two projects both succeed.

### S6 — Revocation (US6)

For each action — disable policy, delete policy, disable SA, delete SA, lower SA role to Viewer (token role Admin), `PUT /api/org/workload-identity {"enabled":false}`:
- New exchange fails immediately.
- Existing `glwi_` token: request with it returns `401`/reduced permissions within **60 s** (with default 15 s interval, typically ≤ 15 s). For HA, run two instances against the same database (`make devenv sources=postgres` + two `grafana server` processes on different ports) and verify on the instance that did **not** process the change.
- Set `[workload_identity] enabled=false` and restart → `/api/workload-identity/token` and management routes return `404`, `glwi_` tokens `401`.

### S7 — Multi-org (US7)

- Same repository trusted by SAs in org 1 and org 2: exchange without `service_account` → `ambiguous_match`; with each SA UID → success.
- Org-1 token with `X-Grafana-Org-Id: 2` → `401 workload-identity.token.org-mismatch`; with `X-Grafana-Org-Id: 1` → `200`.

### S8 — Performance and observability

- Load test (e.g. `k6`/`vegeta`) 2,000 req/s with `glwi_` vs `glsa_` tokens on the same route; compare `grafana_database_queries_total` (or DB query logs) — **Expect** workload ≤ SA-token count (SC-004).
- 1,000 exchanges with warm key cache → p95 of `grafana_workload_identity_exchange_duration_seconds` < 0.5 s (SC-005).
- `curl $G/metrics | grep workload_identity` → only the label sets defined in [configuration.md](./contracts/configuration.md).
- `grep -F -e "$IDTOKEN" -e "$WT" -e 'glwi_' data/log/grafana.log` → **Expect** no matches (FR-038).
