# Quickstart: Workload Identity Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [exchange-api.md](./contracts/exchange-api.md), [management-api.md](./contracts/management-api.md)

This guide lists the runnable scenarios that show the feature works end to end on a local instance. It uses the contracts for request and response shapes and does not repeat implementation details.

## Prerequisites

- Repository checkout with dependencies installed, as described in `AGENTS.md` (`pnpm install --frozen-lockfile`, Go toolchain from `go.mod`, GCC).
- A local instance started with the feature on:

```bash
GF_FEATURE_TOGGLES_ENABLE=workloadIdentity \
GF_AUTH_WORKLOAD_IDENTITY_ENABLED=true \
make run
```

- `admin` / `admin` login (default).
- `curl` and `jq`.
- For scenarios that need a live platform issuer: a GitHub Actions workflow or a GitLab job. For local runs, use the test issuer fixture described in Scenario 0.

## Scenario 0: Local test issuer

Purpose: a controllable OpenID Connect issuer for all other scenarios, so nothing depends on external platforms.

1. Start the fixture issuer from `pkg/services/workloadidentity/testdata/` (serves `/.well-known/openid-configuration` and a JWKS).
2. Mint an identity token with the fixture's test key. Claims: `iss` (fixture URL), `aud` (the instance root URL), `sub`, `repository`, `ref`, `exp`, `nbf`, `iat`.

Expected: `curl <fixture>/.well-known/openid-configuration` returns a discovery document whose `jwks_uri` resolves.

## Scenario 1: Admin adds a trust policy without an org admin (User Story 1)

Prerequisites: a service account `ci-deployer` and a user who is Editor with Admin on the service account (not org admin).

1. Log in as that user.
2. Create a policy through `POST /api/serviceaccounts/:serviceAccountId/workload-identity/policies` (contract: management-api.md, Create). Use the GitHub preset values:
   - issuer `https://token.actions.githubusercontent.com`
   - condition `repository equals <your repository>`
   - role mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`

Expected: `200` with the policy. The policy is listed on the service account page.

## Scenario 2: Exchange returns the role from the mapping (User Story 1, scenarios 2 and 3)

1. Mint an identity token with `ref` set to `refs/heads/feature`, then with `refs/heads/main`.
2. Exchange each token (contract: exchange-api.md):

```bash
curl -s -X POST http://localhost:3000/api/workload-identity/token \
  --data-urlencode "grant_type=urn:ietf:params:oauth:grant-type:token-exchange" \
  --data-urlencode "subject_token=$TOKEN" \
  --data-urlencode "subject_token_type=urn:ietf:params:oauth:token-type:jwt" | jq .
```

Expected:
- Non-`main` token: `role` is `Viewer`.
- `main` token: `role` is `Admin`.
- Both: `token_type` is `Bearer`, `expires_in` is `3600`, and `access_token` starts with `glwi_`.

## Scenario 3: The issued token authorizes API calls as the service account (User Story 1, scenario 5)

```bash
curl -s http://localhost:3000/api/user \
  -H "Authorization: Bearer $GLWI_TOKEN" | jq .
```

Expected: the response identifies the service account `ci-deployer`, not a human user. Requests with the `Viewer` token are refused for write routes (for example, creating a dashboard).

Also check that the token is refused with a different organization's `X-Grafana-Org-Id` header (FR-025).

## Scenario 4: Failure message is actionable (User Story 2)

1. Mint a token with `repository` set to a repository not named in the policy.
2. Exchange it.

Expected: `400` with `error: invalid_grant`. The `error_description` names the policy, the service account, the organization ID and name, and the failed check with expected and actual values, for example `repository: expected "...", got "..."`. It contains no token text.

3. Add the repository to the policy condition, then exchange again.

Expected: success without any change to the workflow.

## Scenario 5: Signature and time failures (User Story 2, scenario 3)

1. Sign a token with an unknown key. Exchange it.
2. Mint an expired token. Exchange it.

Expected: each failure names the failed check (`signature` or `expired`) and does not list condition mismatches.

## Scenario 6: Unknown issuer reveals nothing (User Story 2, scenario 4)

Exchange a token whose `iss` has no enabled policy.

Expected: the description says no enabled trust policy exists for that issuer on this instance. It names no service account or organization.

## Scenario 7: Check issuer on a private issuer (User Story 3)

```bash
curl -s -X POST http://localhost:3000/api/serviceaccounts/$SA_UID/workload-identity/check-issuer \
  -H "Content-Type: application/json" -u admin:admin \
  -d '{"issuer":"https://kubernetes.default.svc","jwks":null}' | jq .
```

Expected when reachable: `ok: true`, discovery metadata and key IDs. Expected when unreachable: `ok: false`, `failedStep`, `httpStatus`, and `responseBody`.

## Scenario 8: Pasted key set needs no network (User Story 3, scenario 3)

1. Create a Kubernetes-preset policy with `jwks` set to the fixture's public key set and an issuer that is not reachable.
2. Exchange a token signed with that key.

Expected: success. The issuer is never contacted (check the server log: no outbound request to the issuer).

## Scenario 9: Key rotation without admin action (User Story 3, scenario 4; SC-007)

1. Exchange a token signed with the fixture's key A (succeeds).
2. Rotate the fixture to key B and publish it in the JWKS.
3. Exchange a token signed with key B.

Expected: success. The keys refresh once for the unknown key ID. A second unknown key ID within 30 seconds does not trigger another fetch.

## Scenario 10: Disable takes effect at once (User Story 5; SC-004)

1. Exchange a token (succeeds). Keep the returned `glwi_` token.
2. Disable the policy: `POST .../policies/:policyUid/disable`.
3. Immediately call an API route with the `glwi_` token, and exchange a new token.

Expected: the API call is refused within 1 second. The exchange fails with the policy-disabled message.

Repeat with disabling the service account and turning off the organization switch (`PUT /api/workload-identity/settings`, `enabled: false`).

## Scenario 11: Exchange history (User Story 5)

1. Perform several successful and failed exchanges.
2. `GET .../exchanges`.

Expected: newest first, each with time, policy, outcome, reason, claims, and for successes the token ID, role and expiry. The workload tokens do not appear on `GET .../tokens`.

Retention: with 510 exchanges, the list returns the newest 500 after pruning. Pruning may lag up to 10 minutes.

## Scenario 12: Check policy issues nothing (User Story 6; FR-036)

1. Note the exchange history count and the Tokens list.
2. `POST .../policies/:policyUid/check` with a `subjectToken`, then with an `exchangeId`.

Expected: per-condition results and the mapped role. No access token is issued, and the history count and Tokens list are unchanged.

## Scenario 13: Policy limits and the self-managed default

1. Create 20 policies on one service account, then a 21st.

Expected: the 21st returns `409` with the limit message.

2. Start a second instance with `GF_AUTH_WORKLOAD_IDENTITY_ENABLED` unset.

Expected: routes return `404`, and the feature is off by default (FR-040).

## Scenario 14: Rate limit (FR-015)

Send 601 exchanges within one minute for the same issuer and subject.

Expected: the 601st returns `429` with `error: rate_limited` and a `Retry-After` header.

## Automated checks

```bash
go test -run TestWorkloadIdentity ./pkg/services/workloadidentity/...
go test -run TestWorkloadIdentity ./pkg/services/authn/clients/...
make test-go-integration-postgres   # after make devenv sources=postgres_tests
make test-go-integration-mysql      # after make devenv sources=mysql_tests
pnpm exec jest --no-watch public/app/features/serviceaccounts
pnpm e2e:playwright e2e/ --grep "workload identity"   # frontend PR series
```

Expected: all pass. Timing-dependent tests (key cache, refresh throttle, snapshot refresh, rate limit) use `testing/synctest` and do not sleep.

## Out of scope for this guide

- GitHub Action, GitLab CI component, Terraform provider and Grafana CLI support. These are separate deliverables (spec, Assumptions).
- GitHub Enterprise Server issuers (spec, Out of scope).
