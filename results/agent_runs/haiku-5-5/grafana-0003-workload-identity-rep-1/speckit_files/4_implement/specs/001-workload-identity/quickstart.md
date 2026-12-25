# Quickstart: Workload Identity validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [token-exchange](./contracts/token-exchange.md), [management-api](./contracts/management-api.md)

This guide proves the feature works end to end on a local instance. It is a validation guide, not an
implementation guide.

## Prerequisites

- A local build from this branch (`make run`, see AGENTS.md). Default login is `admin`/`admin`.
- Feature toggle `workloadIdentity` enabled for the instance (`conf/custom.ini` or environment override).
- Organization switch turned on for the test org (`PUT /api/org/workload-identity`).
- A service account, for example `ci-dashboards`, with a View and Admin user available for the scenarios.
- An identity token to present. For a local run without GitHub, use a test issuer you control that serves a
  JWKS (or a pasted static key set for a Kubernetes policy).

## Scenario 1: GitHub Actions style exchange (User Story 1)

1. Create a trust policy on `ci-dashboards` with `issuerPreset: github`, the repository condition
   `acme/observability`, and `enabled: true`. Contract: management-api.md.
2. Present a token from `acme/observability` to the exchange endpoint. Contract: token-exchange.md.
3. **Expected**: `200`, `access_token` starts with `glwi_`, `expires_in` is `3600`, `role` is the service
   account's role.
4. Call an API route with `Authorization: Bearer glwi_...`. **Expected**: the call runs as the service account.
5. Present a token from `acme/observability-v2`. **Expected**: `400 invalid_grant`, the description names the
   policy, service account, organization, and `repository: expected ..., got ...`.

## Scenario 2: Disable and delete stop exchanges immediately (FR-023, SC-006)

1. `PATCH` the policy with `enabled: false`. Present a matching token. **Expected**: refused, description names
   the policy as disabled.
2. Re-enable it, delete the service account or policy, and present again. **Expected**: refused; no success
   after the change is confirmed.

## Scenario 3: Role mapping (User Story 4)

1. Set `roleMapping` to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`. Exchange a main-branch token and a
   pull-request token. **Expected**: Admin and Viewer respectively.
2. Set the mapping to return `"Owner"`. Exchange. **Expected**: refused; description names the mapping and
   `Owner`.

## Scenario 4: Policy check and history (User Stories 6)

1. Open the Exchanges tab (or call `GET .../exchanges`). **Expected**: the successes and failures from
   Scenarios 1 and 2, newest first.
2. Run the policy check on the failed token. **Expected**: the same failing condition is listed,
   `tokenIssued: false`, and no new token appears in the service account's token list.

## Scenario 5: Limits and org boundary

- Create a 21st policy on one service account. **Expected**: `409`.
- Send a workload token with a different organization header. **Expected**: refused (FR-019).
- Exceed 600 exchanges per minute for one issuer and subject. **Expected**: `429` with `Retry-After`.
- Turn the org switch off. **Expected**: exchanges refused; policies still listed; turning back on restores them.

## Scenario 6: Key rotation and fetch failures

- Rotate the test issuer's key and present a token signed by the new key. **Expected**: success after one
  refresh.
- Make the issuer unreachable and clear the cache. **Expected**: refused with "keys could not be fetched"; the
  exchange is not retried in a loop.

## Automated checks

- Go unit tests for the workload identity package, the authn client, and the migration:
  `go test ./pkg/services/serviceaccounts/workloadidentity/... ./pkg/services/authn/clients/ -run WorkloadIdentity`
- Integration tests against the SQL matrix are named `TestIntegration*` (AGENTS.md).
- Frontend unit tests: `pnpm exec jest --no-watch public/app/features/serviceaccounts/`
- E2E: `pnpm e2e:playwright` on the service account trust policy specs (added with the frontend PR).

## Expected outcomes summary

| Check | Expected |
|---|---|
| Exchange success | `glwi_` token, `Bearer`, lifetime ≤ policy and instance maximum |
| Exchange failure | Invalid-grant description names policy, service account, org, and each failed check |
| No stored credential | No Grafana token is needed in the pipeline (SC-001) |
| No per-request lookup | Token use does not query policy or service-account tables (FR-020) |
