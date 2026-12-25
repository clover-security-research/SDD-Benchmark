# Quickstart: Validating Workload Identity

Scenarios that show the feature works. Request formats are in [exchange-api.md](./contracts/exchange-api.md) and [management-api.md](./contracts/management-api.md).

## Setup

In `conf/custom.ini`:

```ini
[feature_toggles]
workloadIdentity = true

[workload_identity]
enabled = true
allowed_private_issuers = 127.0.0.1
```

Then `make run`, and `pnpm start` for the UI.

A local issuer is needed that serves discovery and keys over HTTPS and signs tokens with chosen claims. Implementation adds one at `pkg/services/workloadidentity/workloadidentitytest`, used by the Go tests, with a small command to run it by hand. Its certificate authority must be in Grafana's trust store (`SSL_CERT_FILE`).

## Automated checks

```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/authn/... ./pkg/services/serviceaccounts/...
go test ./pkg/services/authz/... ./pkg/services/accesscontrol/...
go test -run TestIntegrationWorkloadIdentity ./pkg/tests/api/workloadidentity/
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres
pnpm exec jest --no-watch public/app/features/serviceaccounts
pnpm e2e:playwright e2e-playwright/various-suite/workload-identity.spec.ts
make lint-go && pnpm lint && pnpm typecheck
```

## Scenarios

### 1. Keyless access (User Story 1)

1. Create an Admin service account and a policy requiring `repository = kestrel/observability-as-code`.
2. Exchange a matching token, then create a dashboard with the result.
3. **Expect**: a `glwi_` token with `expires_in` 3600, and the dashboard is created by the service account.
4. Repeat with another repository, wrong audience, expired token, wrong key, and `alg: none`. **Expect**: each is refused with the documented `reason`.
5. Send `X-Grafana-Org-Id` for another org, and separately a matching `orgId` query with a conflicting header. **Expect**: `401` for both.

### 2. Revocation (User Story 2)

Run two servers on one database.

1. Exchange on server A and use the token on server B at once. **Expect**: success, even though B has not polled since the policy was created.
2. Open a Live WebSocket with the token. Disable the policy on A. **Expect**: new exchanges fail at once; B rejects the token and closes the socket within 60 seconds.
3. Enable the policy. **Expect**: the old token is still rejected, and a new token works on B at once.
4. Repeat with the service account (through both `/api` and the IAM API), and with the org switch.
5. Lower the account from Admin to Viewer. **Expect**: writes fail within 60 seconds.
6. Block B's database access. **Expect**: workload tokens are rejected after 5 minutes. Use `testing/synctest` for the automated version.

### 3. Role separation (User Story 4)

1. On an Admin account, map `main` to Admin and everything else to Viewer. Exchange one token for each.
2. Alternate and overlap requests with both, over `/api` and `/apis`: create a dashboard, create a folder, read data sources.
3. **Expect**: the Viewer token fails every write, in either order. Repeat with the permission cache on, with each of `authz.legacyUserPermissions`, `authz.userPermissions`, `authz.useLegacyCheck` and `zanzanaMergeUserPermissions`, with Zanzana as primary, and with a remote authorization server.
4. On an Editor account, map to Admin. **Expect**: `role_exceeds_service_account`.

### 4. Private issuers (User Story 5)

1. Remove `127.0.0.1` from the allowlist. **Expect**: Check issuer reports `not_permitted`, and the test issuer receives no connection.
2. Allow `169.254.0.0/16` and use `https://169.254.169.254`. **Expect**: still `not_permitted`.
3. Point a permitted issuer's `jwks_uri`, then a redirect, at a blocked address. **Expect**: `not_permitted` at step `keys`.
4. Give two policies the same issuer and different pasted keys. **Expect**: each token matches only the policy with its key.

### 5. Diagnosis and disclosure (User Story 6)

1. Exchange a valid, non-matching token four times: unknown account, existing account, disabled account, and no account named. **Expect**: identical responses apart from the reference ID.
2. Find the reference ID in the _Exchanges_ tab. **Expect**: the failed check with expected and actual values.

### 6. Setup in the UI (User Story 3)

As an Editor with Admin on one service account: create a GitHub policy from the preset, check the issuer, check a token, and save. **Expect**: a policy with no conditions, or only `ref`, is refused with an explanation. With only Edit on the account, policies are visible but not editable.

### 7. Attribution and secrecy (User Story 7)

1. Delete a dashboard with a workload token, with `router_logging` off. **Expect**: a request log line with token ID, policy, repository and run.
2. Search the logs and database for the presented and issued tokens and their signatures. **Expect**: no result. Include a `glwi_` token sent to the gRPC server.
3. Exchange a token whose claim contains a newline. **Expect**: one log line.

### 8. Upgrade and feature off

1. Create service accounts with Edit and Admin grants on the previous version, then upgrade. **Expect**: their holders have the access listed in the management contract, without changes.
2. Turn off the toggle, then the setting. **Expect**: endpoints return `404`, the page looks as it did before, workload tokens are rejected, and `glsa_`, JWT and OAuth sign-in are unaffected.

### 9. Load (SC-004)

Compare `glsa_` and `glwi_` tokens at 2,000 requests per second on the same endpoint. **Expect**: no higher p50 or p99 latency, and no more database queries, for workload tokens.
