# Quickstart: Validate Workload Identity

This guide describes the validation flow for the implementation. See [the API contract](contracts/workload-identity.openapi.yaml) for request and response shapes and [the data model](data-model.md) for persistence and state rules.

## Prerequisites

- A local Grafana checkout with Go and frontend dependencies installed.
- A test OIDC issuer reachable from the Grafana process, or a test Kubernetes issuer with a manually supplied public JWKS.
- An organization admin and a user with Admin permission on a test service account.
- A signed identity token whose issuer, audience, time bounds, and claims can be varied for negative scenarios.

For a local server and frontend, use the repository's `make run` and `pnpm start` commands. Enable workload identity in the instance configuration only for this local validation, then enable it for the test organization through the org setting API.

## Automated validation

Run the focused backend packages and database migration checks:

```bash
go test ./pkg/services/serviceaccounts/workloadidentity ./pkg/services/serviceaccounts/database ./pkg/services/serviceaccounts/api ./pkg/services/authn/clients ./pkg/services/serviceaccounts/manager ./pkg/services/serviceaccounts/proxy ./pkg/services/sqlstore/migrations ./pkg/setting ./pkg/services/secrets/migrator ./docs/sources/administration/service-accounts
```

Run the SQL integration check for the new grant and history paths. The integration test follows Grafana's `TestIntegration*` classification and runs against the configured SQL test matrix:

```bash
go test -run TestIntegrationWorkloadIdentityPersistence ./pkg/tests/apis/iam/serviceaccount
```

Run the service-account page tests and type check:

```bash
pnpm exec jest --no-watch public/app/features/serviceaccounts/components/WorkloadIdentityPolicy.test.tsx public/app/features/serviceaccounts/components/WorkloadIdentityHistory.test.tsx public/app/features/serviceaccounts/components/WorkloadIdentityOrgSettings.test.tsx
pnpm exec eslint public/app/features/serviceaccounts/components/WorkloadIdentityPolicy.tsx public/app/features/serviceaccounts/components/WorkloadIdentityHistory.tsx public/app/features/serviceaccounts/components/WorkloadIdentityOrgSettings.tsx public/app/features/serviceaccounts/state/workloadIdentity.ts public/app/features/serviceaccounts/ServiceAccountPage.tsx
```

The focused tests cover token verification, issuer-key cache reuse and refresh throttling, manual JWKS encryption, condition evaluation, shared issuer/subject rate limiting, credential authentication, organization scoping, SQL persistence and history retention, request validation, and UI permission states. Run the integration check in the repository's configured SQL matrix before release.

## Validation recorded

On 2026-12-22, the focused Go package suite, the workload identity SQL integration test on the configured SQLite test database, the migration ID golden test, the backend build, the three service-account React test suites, ESLint, and the frontend type check passed. The integration test covers a signed-token exchange using manual JWKS, authentication with the returned `glwi_` credential in the service account's organization, organization and policy authorization, exchange gating, history re-check authorization, credential revocation, and retention. A live public issuer exchange across a production-like deployment remains part of environment-specific release validation.

## End-to-end scenarios

1. With instance workload identity disabled, submit an exchange request and confirm no credential is issued. Enable the instance setting and organization setting.
2. As a service-account Admin, create a GitHub, GitLab, Kubernetes, or generic OIDC policy. Confirm provider defaults are editable and new policies remain disabled until explicitly enabled.
3. Check issuer discovery. Verify the result shows issuer metadata and signing-key identifiers, or a bounded failure status. For an unreachable Kubernetes issuer, add a valid public JWKS and check again.
4. Check a sample token against the policy. Confirm each equality, glob, and set-membership condition reports its result and the role mapping, with no credential returned.
5. Enable the policy and exchange a valid matching token. Confirm the response includes a one-time `glwi_` bearer credential, expiry, service-account identity, and effective role. Use that credential against an API route which accepts service-account credentials; confirm the request remains in the correct organization and uses the mapped role.
6. Try an expired, not-yet-valid, invalid-signature, wrong-audience, wrong-issuer, unsupported-claim-shape, and non-matching token. Confirm each response is `invalid_grant`, contains actionable validation or failed-condition details, and issues no credential.
7. Create two matching policies. Confirm the policy with more configured conditions wins, with most recently updated policy breaking a tie.
8. Request a shorter lifetime and confirm the returned expiry does not exceed it, the policy maximum, or the instance maximum. Check absent/unmapped role claims fall back to the service-account role and unsupported roles fail closed.
9. Rotate an issuer key. Confirm cached keys are used for normal exchanges and an unknown key triggers a limited refresh. Exceed the configured issuer/subject exchange rate and confirm the next request is rejected.
10. As a service-account reader, inspect success and failure history and re-check a prior token. Confirm only the newest 500 records are available and the presented token and claims are readable only through authorized history/check APIs.
11. Disable a policy and confirm it is excluded from new exchanges. Disable or delete the service account and confirm new exchanges and authentication using its credentials fail. Confirm ordinary service-account token listing does not include workload credentials.
12. Review emitted logs, Enterprise audit events, and metrics. Confirm every exchange has an outcome record, successful exchanges and policy changes are audited where supported, secrets and raw claims are absent from logs, and metric labels use only bounded issuer type, outcome, and role values.

## Performance validation

The 2,000-exchange/second comparison requires a production-like SQL deployment, a reachable OIDC issuer, and a baseline run using existing service-account credentials. Unit and SQLite tests do not establish the p95 comparison target. Record the database topology, Grafana instance count, workload duration, baseline p95, workload-identity p95, and achieved exchange rate when running that load test.

## Client refresh validation

For each supported client (GitHub Actions, GitLab CI, Terraform, grafanactl, Grafana Operator, and Alloy), configure a native short-lived platform token and the exchange endpoint. Confirm the client renews before the Grafana credential expires and does not require a Grafana secret. Products maintained outside this repository require validation in their own repositories against the shared contract.
