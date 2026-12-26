# Proposed HTTP and UI contracts

All paths are relative to the Grafana installation. Use TLS, no-store responses and exclude headers, form bodies and sensitive response fields from logs and traces.

## Public exchange

POST /api/workload-identity/token accepts application/x-www-form-urlencoded without session authentication.

| Field | Value |
|---|---|
| grant_type | urn:ietf:params:oauth:grant-type:token-exchange |
| subject_token_type | urn:ietf:params:oauth:token-type:id_token |
| subject_token | Signed OIDC ID token |
| requested_token_type | Optional urn:ietf:params:oauth:token-type:access_token |
| service_account_uid | Optional unique account selector |
| duration_seconds | Optional positive decimal integer |

Return 200 JSON with access_token, issued_token_type (access token URN above), token_type (Bearer), expires_in (integer seconds), service_account_uid and role. Reject malformed forms with 400 invalid_request and unsupported grants with unsupported_grant_type. Rejected exchanges including throttling return 400 invalid_grant with error_description. Distinguish verification, no match, ambiguity, limit and mapping errors. For each verified mismatch include policy and account names, org ID and name, and every failed claim or audience with expected and actual values or missing marker. Escape control characters and redact credential values. Never compare unverified claims.

Use Authorization Bearer with glwi_ followed by a compact signed JWT. Require dedicated type, key ID, algorithm, instance issuer and resource audience, jti, org ID, account ID and UID, account name, policy UID, role, iat, exp and nested workload claims (iss, sub and available repository, ref, run_id, project_path, pipeline_id). Reject invalid credentials with 401 and conflicting X-Grafana-Org-Id with 403 before dispatch. Reject malformed or repeated selectors.

## Authenticated administration

Base /api/serviceaccounts/:serviceAccountId/workload-identity uses existing account resolution. Require scoped read for GET and direct or inherited account Admin or org Admin for mutations and checks. Return 403 for insufficient permission, 404 for unavailable scoped resources, 400 for validation errors and 409 for capacity or stale revision.

| Method and suffix | Input and result |
|---|---|
| GET /policies | Array of [policies](../data-model.md) with public configuration and revision |
| POST /policies | Editable policy fields, returns 201 saved policy |
| PUT /policies/:uid | Full editable fields including enabled and revision, returns updated policy |
| DELETE /policies/:uid | Returns 204 |
| POST /check-issuer | Draft issuer, preset and optional JWKS. Return metadata and public keys or HTTP status and body or connection error as inert text. Mark truncated bodies. |
| POST /check-policy | Draft policy plus exactly one of subjectToken or scoped attemptUID. Return verified, reason, audience result, ordered condition results with expected and actual, and mapped role when verified. No issuance, allowance or history effects. |
| GET /exchanges | Newest scoped attempt summaries including outcome and issuance fields |
| GET /exchanges/:uid | Scoped detail with claims, reasons and presented token on explicit retrieval |

Conditions use claim, operator (equals, glob, in) and value (string or string array for in). Use camelCase JSON. Organization admins GET or PUT /api/serviceaccounts/workload-identity/settings with enabled boolean even when opted out. Register static path before dynamic routes. Instance gates off hide routes and controls.

Below Tokens show Policies and Exchanges. Render all five presets and suggestions from FR-004, optional restrictions initially empty, live preview and inline validation. Warn about unrestricted issuers and Admin mapping. Render historical token only on demand, clear on close and avoid Redux persistence. Show Settings on the service account list. Opt-out blocks grants while preserving administration.
