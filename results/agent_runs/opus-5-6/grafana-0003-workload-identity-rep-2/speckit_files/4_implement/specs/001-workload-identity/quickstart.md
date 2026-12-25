# Quickstart: Validating Workload Identity

Contracts: [exchange](./contracts/token-exchange.md), [management API](./contracts/management-api.md), [configuration](./contracts/operations.md).

## Setup

In `conf/custom.ini`:

```ini
[feature_toggles]
workloadIdentity = true

[workload_identity]
enabled = true
allowed_private_destinations = 127.0.0.1/32

[server]
router_logging = true
```

```bash
make run        # backend, localhost:3000, admin/admin
pnpm start      # frontend
```

**Test issuer**: the implementation adds a small issuer at `devenv/workload-identity/issuer/`. It serves discovery and keys over HTTPS on `127.0.0.1:8443`, and signs any claims it is given. It writes its CA to `grafana-test-issuer/ca.pem` in the temporary directory when it first runs, so start it before the backend, and start the backend with `SSL_CERT_FILE` set to that file.

```bash
go run ./devenv/workload-identity/issuer serve &
issue() { go run ./devenv/workload-identity/issuer sign "$@"; }
```

**Exchange helper**:

```bash
exchange() { # token, service account UID (optional)
  curl -s localhost:3000/api/workload-identity/token \
    --data-urlencode grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
    --data-urlencode subject_token_type=urn:ietf:params:oauth:token-type:jwt \
    --data-urlencode "subject_token=$1" ${2:+--data-urlencode "service_account=$2"}
}
```

Create a service account `ci-dashboards` with role Admin and a Generic OIDC policy for `https://127.0.0.1:8443` with `repository equals kestrel/observability-as-code`.

## Scenarios

| # | Do | Expect | Story |
|---|---|---|---|
| 1 | Exchange a matching token; call `GET /api/folders` and `POST /api/dashboards/db` with it | `glwi_` token; both calls succeed as the service account | 1 |
| 2 | Exchange with another `repository` | `invalid_grant` naming your value and a reference ID; no expected value | 1, 4 |
| 3 | Open the reference ID in **Exchanges** | Policy, expected and actual values | 4 |
| 4 | Use the token with `X-Grafana-Org-Id: 2`, then `?orgId=2`, then `/apis/…/namespaces/org-2/…` | `401` each time, also with anonymous access on | 1 |
| 5 | Disable the policy, wait 60 s, use the token; re-enable and try again | `401` both times | 2 |
| 6 | Repeat 5 with the service account, then with the org setting. After re-enabling the service account, wait 5 s before issuing new tokens: Grafana caches it as disabled that long, for `glsa_` tokens too | Same | 2 |
| 7 | Add the mapping `ref == 'refs/heads/main' && 'Admin' \|\| 'Viewer'`; exchange with a PR `ref`; write a dashboard through `/api` **and** `/apis` | Role Viewer; both writes `403` | 3 |
| 8 | Run 7 with Viewer and Admin tokens in parallel, 200 requests each | No Viewer write ever succeeds | 3 |
| 9 | Set the mapping to `` `false` ``, then to `'Admin'` with the service account set to Editor | Both exchanges fail | 3 |
| 10 | Remove `allowed_private_destinations` from `custom.ini` (an empty environment variable does not override it), restart, use **Check issuer** | `private_address`; the test issuer logs no request | 5 |
| 11 | Kubernetes policy with a pasted key set (`issuer keys` prints it), issuer stopped | Exchange succeeds | 5 |
| 12 | Save a policy for GitHub's issuer with `ref` only, under each preset | Rejected each time | 5 |
| 13 | Delete a dashboard with the token; search the log | `Request Completed` line with `wiRepository` and `wiTokenId` | 6 |
| 14 | Matching policies in two orgs: exchange without, then with, a service account | Ambiguous; then a token for that org | 7 |
| 15 | Send an altered signature naming a real, then an unknown, service account | Identical responses; no history rows | 4 |
| 16 | After all of the above, search the database file and logs for the presented and issued tokens | No match | SC-008 |

**Two servers**: run a second backend against the same PostgreSQL database and repeat 5 and 6, disabling on one and using the token on the other. Then block the second server's database connection: it must reject the token within 60 s.

## Automated tests

```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/authn/...
go test ./pkg/services/authz/... ./pkg/services/accesscontrol/... ./pkg/services/serviceaccounts/...
go test -run TestOSSMigrationIDsGolden ./pkg/services/sqlstore/migrations/   # fails until a human adds the new IDs
go test ./pkg/tests/api/workloadidentity/
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres
pnpm exec jest --no-watch public/app/features/serviceaccounts
pnpm e2e:playwright e2e-playwright/various-suite/workload-identity.spec.ts
```

The two-server check is `TestIntegrationTwoServers`. It and the database load check need `GRAFANA_TEST_DB=postgres` or `mysql`, and are skipped on SQLite.

**Database load (SC-006)**: `TestIntegrationDatabaseCallsPerRequest` sends the same requests with a `glsa_` and a `glwi_` token and compares database calls per request. The `glwi_` count must not be higher.
