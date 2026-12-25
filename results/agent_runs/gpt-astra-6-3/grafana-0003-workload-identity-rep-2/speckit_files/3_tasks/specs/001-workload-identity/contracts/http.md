# Proposed HTTP and UI contract

Paths are relative to the configured Grafana root, including any subpath. Require TLS in deployment. Suppress request bodies, authorization headers and credentials in tracing, errors and logs.

## Public exchange

POST /api/workload-identity/token accepts application/x-www-form-urlencoded without a session. Require exactly one each of grant_type=urn:ietf:params:oauth:grant-type:token-exchange, subject_token_type=urn:ietf:params:oauth:token-type:id_token and subject_token containing the compact ID token. Optional requested_token_type accepts urn:ietf:params:oauth:token-type:access_token. Optional service_account_uid limits selection and duration_seconds accepts positive decimal integers only. Reject duplicate fields, ambiguous targets and unsupported delegation. The policy audience is checked against the signed aud claim.

Return 200 JSON with Cache-Control no-store and Pragma no-cache. Example with a placeholder credential follows.

```json
{"access_token":"glwi_<signed-grant>","issued_token_type":"urn:ietf:params:oauth:token-type:access_token","token_type":"Bearer","expires_in":3600,"service_account_uid":"ci123","role":"Viewer"}
```

Return 400 JSON with error set to invalid_grant and a human-readable error_description for denials including throttling. Distinguish no candidates, signature, time, mapping and rate failures. For verified mismatches include every verified candidate's policy and account names, organization ID and name and all failed expected and actual values, marking absent claims explicitly. Escape control characters and redact credential values. Never attribute an unverified source.

Use Authorization Bearer on existing service-account operations. Accept X-Grafana-Org-Id only if absent or equal to the signed org. Reject invalid credentials with 401 and conflicting org with 403. Renew by repeating exchange with fresh evidence before expiry. No refresh token.

## Signed-in management

Under /api/serviceaccounts/:serviceAccountId/workload-identity use Grafana JSON conventions and existing account resolution. Require scoped read for GET and scoped Admin write for all other methods. Return 403 for insufficient rights, 404 for resources outside the owner, 400 for validation and 409 for stale revision or capacity.

| Method and suffix | Contract |
|---|---|
| GET /policies | Array of owner policies with UID, revision, creator and timestamps |
| POST /policies | Create from editor fields, return 201 with saved policy |
| PUT /policies/:uid | Replace with revision including enabled state, return saved policy |
| DELETE /policies/:uid | Remove, return 204 |
| POST /check-issuer | Explicit manager-selected draft issuer, return safe discovery and public keys or sanitized status and body |
| POST /check-policy | Draft policy plus exactly one of identity or exchangeId from this account. Return signature, time, audience, condition results and role or error. No grant or exchange record |
| GET /exchanges | Newest bounded attempt summaries with safe claims and issuance metadata per [model](../data-model.md), excluding evidence |

GET and PUT /api/serviceaccounts/workload-identity/settings read and set optedOut for the current organization admin. Return instance availability separately. Disable public issuance under either global gate. Keep local settings accessible to reverse opt-out.

## Editor

Below Tokens show Trust policies and Exchanges. Readers see lists only. Managers edit name, enabled, kind, issuer, audience (editable full root URL), conditions with live preview, roleExpression, maxSeconds and optional publicKeys. Show inline validation and preserve the saved version on error. Offer recheck from an exchange or transient paste. Render diagnostics as text. Link Settings from the service accounts list.

| Kind | Issuer | Suggested claims |
|---|---|---|
| GitHub Actions | https://token.actions.githubusercontent.com | repository, ref, environment |
| GitLab.com | https://gitlab.com | project_path, ref |
| Self-managed GitLab | entered URL | project_path, ref |
| Kubernetes | cluster URL or same issuer with offline JWKS | sub |
| Generic OIDC | entered URL | none |
