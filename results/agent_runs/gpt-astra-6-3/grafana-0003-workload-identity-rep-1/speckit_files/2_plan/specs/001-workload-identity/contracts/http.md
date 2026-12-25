# Proposed HTTP contract

## Public exchange

POST `/api/workload-identity/token` with form URL encoding over TLS. No session, client secret or organization selection header required. Reject duplicate fields, malformed tokens and unsupported grant parameters. Return JSON with Cache-Control no-store and Pragma no-cache.

| Field | Value |
| --- | --- |
| grant_type | urn:ietf:params:oauth:grant-type:token-exchange |
| subject_token | Platform ID token |
| subject_token_type | urn:ietf:params:oauth:token-type:id_token or urn:ietf:params:oauth:token-type:jwt |
| requested_token_type | Optional urn:ietf:params:oauth:token-type:access_token |
| service_account_uid | Optional unique target, never fall back on missing or ambiguous target |
| expires_in | Optional strictly positive decimal integer seconds |

200 example with illustrative values

```json
{"access_token":"glwi_<signed-grant>","issued_token_type":"urn:ietf:params:oauth:token-type:access_token","token_type":"Bearer","expires_in":3600,"service_account_uid":"sa1","role":"Viewer"}
```

400 invalid grant example

```json
{"error":"invalid_grant","error_description":"repository expected kestrel/observability-as-code, received kestrel/renamed","candidates":[{"policyUid":"p1","policy":"deploy","accountUid":"sa1","account":"ci-dashboards","orgId":1,"orgName":"Kestrel","failures":[{"claim":"repository","operator":"equals","expected":"kestrel/observability-as-code","actual":"kestrel/renamed","missing":false}]}]}
```

Include every failed comparison for each eligible candidate after verification, with missing true and actual null for absence. Include actionable text for clients displaying only error_description. Redact sensitive values throughout. Invalid signature, unknown key or invalid time returns only the corresponding failure without candidates. Use generic invalid_grant for unresolved targets. Return 429 with Retry-After for exhausted quota, 503 for unavailable required infrastructure and 404 for disabled exchange. Never include credentials in errors.

Send Authorization Bearer with the complete prefixed credential on existing service-account routes. Missing or equal X-Grafana-Org-Id succeeds subject to normal permissions. Reject malformed, repeated or conflicting headers. Invalid or expired credentials return 401 and insufficient permissions return 403.

## Authenticated management

Base `/api/serviceaccounts/:serviceAccountId/workload-identity` uses existing account resolution and active org. Apply ordinary session and CSRF protections. Reader includes managers. Manager means effective scoped Admin or org Admin. Return 403 for insufficient privileges, 404 for unavailable or out-of-scope objects, 400 for validation errors and 409 for capacity or revision conflicts.

| Method and suffix | Access | Payload and result |
| --- | --- | --- |
| GET /policies | Reader | 200 policies, canManage, root URL and ceiling |
| POST /policies | Manager | Policy input to 201 persisted policy |
| PUT /policies/:uid | Manager | Full input plus revision to 200 updated policy, including enable or disable |
| DELETE /policies/:uid | Manager | 204 |
| POST /check-issuer | Manager | Kind, issuer and optional manual JWKS to discovery metadata and public keys or sanitized upstream status and bounded body. Manual mode reports local validation only. |
| POST /check-policy | Manager | Draft policy plus exactly one of subjectToken or exchangeUid to signature, time, issuer, audience and individual condition results, expired flag and simulated role. Never issue. |
| GET /exchanges | Reader | 200 newest first, opaque cursor within retention window, sanitized exchange fields from the [model](../data-model.md). Managers use exchangeUid for recheck. |

Policy input example

```json
{"name":"deploy","enabled":true,"kind":"github","issuer":"https://token.actions.githubusercontent.com","audience":"https://grafana.example/","conditions":[{"claim":"repository","operator":"equals","value":"kestrel/observability-as-code"}],"roleExpression":"ref == 'refs/heads/main' && 'Admin' || 'Viewer'","maxSeconds":3600}
```

Other kinds are gitlab, gitlabSelfManaged, kubernetes and oidc. Optional jwks accepts a public JWK Set only for kubernetes. Responses add uid, creator, createdAt, updatedAt and revision.

GET and PUT `/api/org/workload-identity` expose participation to current org admins via a participating boolean. Keep restoration available during opt-out. Instance disablement overrides the setting.
