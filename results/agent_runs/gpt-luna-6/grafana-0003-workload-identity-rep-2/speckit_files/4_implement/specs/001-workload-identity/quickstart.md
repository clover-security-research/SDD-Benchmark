# Quickstart: Workload Identity validation

Use this guide after implementation to validate a complete keyless exchange against a Grafana instance. It covers a generic OIDC issuer; the repository documentation will add provider-specific setup guidance for GitHub Actions, GitLab CI and Kubernetes.

## Prerequisites

- A Grafana instance running this feature with the instance feature flag enabled. The flag is disabled by default.
- A reachable test OIDC issuer with discovery metadata and a JWKS endpoint, or a Kubernetes test issuer whose signing keys can be supplied to a policy.
- A Grafana user with Admin access to a test service account and an organization admin for the org-level setting.
- `curl`, `jq`, and the Grafana API URL.

Use a disposable service account and test issuer. The exchange record retains the presented external identity token in encrypted form for authorized review.

## Configure

Set the instance-level feature flag on in the test Grafana configuration and restart Grafana if required by the flag definition. Leave the instance maximum lifetime and exchange rate at their defaults for this scenario: 12 hours and 600 exchanges per minute per issuer and subject. Enable Workload Identity for the test organization using the organization setting endpoint; the org setting cannot override an instance feature flag that is off.

Create or select a service account with the intended base role. As an authenticated manager, create a trust policy through the service-account page or the policy API. Set:

- `issuer` to the exact issuer claim and discovery URL used by the test issuer.
- `audience` to the Grafana public URL (or the explicit audience configured in the workload token).
- A condition such as claim `repository`, operator `exact`, value `<OWNER>/<REPOSITORY>`.
- A policy maximum lifetime of 3,600 seconds or less.
- An optional role mapping to Viewer, Editor or Admin.

The policy create request uses this payload shape. `audience` can be omitted to use the configured Grafana public URL:

```json
{
  "name": "test issuer policy",
  "issuer": "https://issuer.example.test",
  "audience": "https://grafana.example.test/",
  "conditions": [{ "claim": "repository", "operator": "exact", "values": ["OWNER/REPOSITORY"] }],
  "roleMappings": [],
  "maxLifetimeSeconds": 3600,
  "enabled": true
}
```

An organization admin reads or updates the organization control with `GET` or `PUT /api/org/workload-identity`. The `PUT` body is `{ "enabled": true }`. A disabled instance feature flag always blocks exchanges regardless of the organization setting.

Use the issuer check operation to confirm discovery and signing-key retrieval. Use policy check with a sample identity token before running the exchange. It must report signature, issuer, audience, time and condition results without returning a Grafana credential.

The management endpoints are:

- `POST /api/serviceaccounts/{serviceAccountId}/workload-identity/issuers/check` with `{ "issuer": "https://issuer.example.test" }`.
- `POST /api/serviceaccounts/{serviceAccountId}/workload-identity/policies/check` with `{ "policyId": 1, "identityToken": "<OIDC_ID_TOKEN>" }`.
- `GET /api/serviceaccounts/{serviceAccountId}/workload-identity/policies` to list policies. `POST` on the same path creates one; `GET` or `PATCH` on the path with `/{policyId}` reads or updates it; `DELETE` removes it.
- `GET /api/serviceaccounts/{serviceAccountId}/workload-identity/exchanges` to list authorized history. A retained token can be re-checked with `{ "policyId": 1, "exchangeRecordId": 42 }`.

## Exchange and use the credential

Set `GRAFANA_URL`, `OIDC_ID_TOKEN`, and `SERVICE_ACCOUNT_ID` in the shell using values from the test setup. Exchange the identity without sending a Grafana credential:

```sh
curl --fail-with-body --silent --show-error \
  -H 'Content-Type: application/json' \
  -d "$(jq -n --arg token "$OIDC_ID_TOKEN" --arg sa "$SERVICE_ACCOUNT_ID" \
    '{identityToken: $token, serviceAccountId: $sa, requestedLifetimeSeconds: 900}')" \
  "$GRAFANA_URL/api/workload-identity/exchange" > exchange.json
```

Confirm that `accessToken` is returned with `tokenType` `Bearer`, `expiresIn` no greater than 900, the selected service account and expected role. Use the returned bearer credential for an API action allowed to that service account; the action must remain inside its organization:

```sh
WORKLOAD_TOKEN="$(jq -r '.accessToken' exchange.json)"
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $WORKLOAD_TOKEN" \
  "$GRAFANA_URL/api/user"
```

The workload configuration contains no Grafana static secret. Keep `WORKLOAD_TOKEN` in memory for this validation and remove the temporary response file after review.

## Validate rejection, history and controls

- Change the repository claim or use a token with an invalid signature. Exchange must fail and identify the applicable account, organization, policy and failed claim or signature/time check. It must not return a credential.
- Set a requested lifetime above the policy or instance maximum. The exchange must not extend the maximum.
- Disable the policy and retry. No new credential is issued. Repeat after disabling the service account or organization feature.
- As a service-account reader, list history and confirm successful and failed attempts show time, policy, outcome, reason and claims. Successful rows include credential ID, role and expiry. The presented token is available for authorized re-check and is not present in application logs.
- Create more than 500 attempts for the disposable account and confirm only its newest 500 records remain. Verify a different account’s records are unaffected.
- Send more than the configured exchange allowance for the same issuer and subject in one minute. Excess requests return the rate-limit response.

## Automated validation commands

Run targeted Go package tests after implementation:

```sh
go test ./pkg/services/serviceaccounts/... ./pkg/services/authn/clients/...
```

The API exchange test starts a disposable OIDC issuer with discovery and JWKS endpoints, inserts a trust policy into the SQL test store, submits a signed identity without Grafana authentication, and checks the issued response and a failed claim diagnostic:

```sh
go test ./pkg/services/serviceaccounts/api -run TestWorkloadIdentityExchangeEndpointDoesNotRequireGrafanaLogin -count=1
```

Run the service-account detail page test without Jest watch mode:

```sh
pnpm exec jest --runInBand --watchAll=false public/app/features/serviceaccounts/ServiceAccountPage.test.tsx
```

The implementation includes SQL-backed migration, policy-limit, encryption, rate-state, and history-retention tests; authn tests for credential signature, organization and role mapping; an unauthenticated exchange API test; and frontend tests for policy and history permission states.
