# HTTP Contract: Workload Identity

All management routes live under `/api/serviceaccounts/:saUid/…` or `/api/workload-identity/…`, require the `workloadIdentity` toggle and the instance setting, and return 404 when disabled.

## Exchange (unauthenticated)
`POST /api/workload-identity/token`, `Content-Type: application/x-www-form-urlencoded`

| Field | Required | Value |
|---|---|---|
| grant_type | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| subject_token | yes | OIDC JWT |
| subject_token_type | yes | `urn:ietf:params:oauth:token-type:jwt` |
| service_account | no | service account UID |
| requested_lifetime | no | seconds, positive integer |

200: `{"access_token":"glwi_…","token_type":"Bearer","expires_in":3600,"service_account":"<uid>","role":"Admin","role_capped":false}`

400: `{"error":"invalid_grant","error_description":"policy \"deploy-main\" (service account ci-dashboards, org 3 \"Platform\"): repository: expected \"brightline/dashboards\", got \"brightline/dashboards-v2\""}`
(`invalid_request` for malformed/non-positive lifetime; ambiguity is `invalid_grant` instructing to pass `service_account`.)
429: `{"error":"rate_limited"}` with `Retry-After`. Responses carry `Cache-Control: no-store`.

## Using the token
`Authorization: Bearer glwi_…` on any route that accepts service-account tokens. `X-Grafana-Org-Id` naming a different org → 401/403 `org mismatch`.

## Policies (read: `workloadidentity.policies:read`; write: `:write`)
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/serviceaccounts/:uid/workload-identity/policies` | list |
| POST | same | create (201; 409 at limit 20; 400 validation) |
| GET/PUT/DELETE | `…/policies/:policyUid` | read/update/delete (`?revokeTokens=true` on delete/disable) |
| POST | `…/policies/check-issuer` | body `{issuer, jwks?}` → discovery, keys or `{reason, httpStatus, body(truncated)}` |
| POST | `…/policies/check-policy` | body `{policy (or policyUid), token | exchangeId}` → per-condition `{claim, operator, expected, actual, pass}`, `mappedRole`, `effectiveRole`, `capped`; issues nothing, records nothing |
| GET | `…/workload-identity/exchanges?limit&continue` | history (write permission required for claims/tokens) |

Policy JSON: `{uid, name, enabled, issuerKind, issuer, audience, conditions[], roleMapping, maxLifetimeSeconds, jwks?}`.

## Org setting
`GET/PUT /api/org/workload-identity` `{enabled: bool}` — org admin only.
