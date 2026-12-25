# HTTP and management contracts

## Token exchange

POST /api/workload-identity/token accepts application/x-www-form-urlencoded without a Grafana session. Require grant_type equal to urn:ietf:params:oauth:grant-type:token-exchange, subject_token_type equal to urn:ietf:params:oauth:token-type:id_token and one subject_token. Optional service_account is a UID and strictly narrows selection. Optional requested_lifetime is a positive integer in seconds. Reject duplicate scalar parameters. Never select an account outside an explicit target.

Return JSON with Cache-Control: no-store and Pragma: no-cache. A successful response is HTTP 200.

```json
{
  "access_token": "glwi_<opaque>",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 900,
  "service_account": "sa-example",
  "role": "Viewer"
}
```

An invalid envelope returns 400 invalid_request or unsupported_grant_type. A rejected grant returns 400 invalid_grant with error_description. A verified mismatch includes evaluations, each with policy UID/name, account UID/name, org ID/name and failed checks (claim, operator, expected, actual, missing). For signature or time failure give the verification reason. Disclose policy details only for candidates whose own trust source verified the identity. Rate admission failure returns 429 with Retry-After. Treat responses as sensitive. Clients render diagnostic text and never print access_token.

Use Authorization: Bearer glwi_… for subsequent calls. An absent X-Grafana-Org-Id uses the signed org. A matching explicit header succeeds, a conflicting one fails authentication. Scope all request routing and downstream permissions to that org.

## Management API

Account-relative paths below start at /api/serviceaccounts/:serviceAccountId/workload-identity. Resolve numeric IDs and UIDs through the existing org-aware middleware. Resolve all nested resource IDs through their parent account. Use 401 for missing authentication, 403 for insufficient permission, 404 for missing scoped resources, 400 for invalid input and 409 for capacity or version conflicts.

| Method and path | Permission | Input and result |
| --- | --- | --- |
| GET /policies | Trust read | Array of policy records with lastSuccessfulExchange or null. |
| POST /policies | Trust write | Create from policy input, return 201 with UID, version and saved fields. |
| PATCH /policies/:uid | Trust write | Submit changed fields plus version, including enabled to toggle issuance. Return updated policy. |
| DELETE /policies/:uid | Trust write | Remove policy, return 204. |
| POST /check-issuer | Trust write | Draft issuer configuration. Return discovery and public keys or a structured fetch error with status and bounded response body when available. Render as text. Offline mode returns supplied keys and marks the source. |
| POST /check-policy | Trust write | Draft or saved policy plus subjectToken or an account-local exchangeRecordUid. Return verification status, per-condition expected/actual/pass and mapped role or mapping error. Allow explicit claims-only preview, marked unverified. Historical checks distinguish expiry now from the original recorded verdict. Never issue, count admission or update last success during checks. |
| GET /exchanges | Trust read | Newest first, cursor on time and UID, capped to configured history depth. Include diagnostics, claims, outcome and issuance metadata. Exclude bearer strings and encrypted input. |
| GET or PUT /api/org/workload-identity (absolute) | Org Admin | Read or replace the current org's issuance setting using an enabled boolean. |

Policy input contains name, issuerKind, issuer, audience, conditions, optional roleExpression, maxLifetimeSeconds, enabled and optional Kubernetes publicJwks. Conditions use a named claim with operator equal, glob or in. Equal compares a string, glob matches the entire string case-sensitively (* includes slashes, ? matches one character), and in tests exact membership in an array of strings. Missing or wrong-typed claims fail. An empty condition array passes after signature, issuer, audience and time checks. Absent, null or empty-string role results use the account basic role. Only Viewer, Editor and Admin are valid explicit results.

## Editor and settings

Place Trust policies below Tokens on ServiceAccountPage and expose Exchanges to readers. Display last successful exchange or “Never”. Populate editable suggestions for GitHub Actions (repository, ref, environment), GitLab.com and self-managed GitLab (project_path, ref), Kubernetes (sub and optional pasted JWKS), and generic OIDC (empty). Preset GitHub and hosted GitLab issuers to the exact specification URLs. Show live condition results and effective role with verification status. Readers see saved rules and history. Managers can edit, check and recheck. The org setting belongs on the Service accounts settings surface.

Instance configuration uses [workload_identity] with enabled (default false), max_lifetime (12h), issuer_cache_ttl (15m), exchange_rate_per_minute (600) and history_size (500). Require positive settings and the workloadIdentity feature toggle for issuance. Operators can disable issuance without invalidating already issued credentials.
