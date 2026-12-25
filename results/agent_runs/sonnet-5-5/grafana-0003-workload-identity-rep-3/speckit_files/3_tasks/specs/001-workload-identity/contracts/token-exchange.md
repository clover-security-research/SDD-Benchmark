# Contract: Token Exchange Endpoint

`POST /api/workload-identity/token` (unauthenticated; the OIDC token is the credential). Content-Type is `application/x-www-form-urlencoded`. The request body is capped at 16 KiB. It is gated by the toggle, the setting and the org switch.

## Request (RFC 8693)
| Param | Required | Value |
|---|---|---|
| grant_type | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| subject_token | yes | The OIDC JWT |
| subject_token_type | yes | `urn:ietf:params:oauth:token-type:jwt` |
| service_account | no | SA UID; restricts evaluation to that SA's policies (FR-009) |
| lifetime | no | Seconds; capped to the policy maximum (FR-007) |

## Success 200
```json
{ "access_token": "glwi_...", "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer", "expires_in": 3600,
  "service_account": "<uid>", "role": "Viewer" }
```

## Errors
| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | Missing or malformed parameters |
| 400 | `invalid_grant` | No match, failed condition, or ambiguous match. `error_description` follows FR-015 and FR-021, e.g. `policy "X" on service account "Y" (org 3 "Acme"): repository: expected "a/b", got "a/b-v2"`. Unverifiable tokens get only `signature or expiry check failed`. |
| 429 | `rate_limited` | FR-016 |
| 404 | n/a | Feature is off |

## Using the token
`Authorization: Bearer glwi_...` on any route that accepts SA tokens. `X-Grafana-Org-Id` set to a different org returns 401/403 (FR-018).
