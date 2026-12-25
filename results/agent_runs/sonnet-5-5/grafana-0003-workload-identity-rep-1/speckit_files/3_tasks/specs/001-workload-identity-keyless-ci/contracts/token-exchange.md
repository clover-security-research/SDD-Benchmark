# Contract: Token exchange (public)

`POST /api/workload-identity/token` — no Grafana authentication; the identity token is the credential. 404 when the feature is off. `Content-Type: application/x-www-form-urlencoded`.

## Request
| Field | Required | Value |
|---|---|---|
| grant_type | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| subject_token | yes | the OIDC identity token |
| subject_token_type | yes | `urn:ietf:params:oauth:token-type:jwt` |
| service_account | no | service account UID; limits evaluation to its policies (enables detailed errors) |
| expires_in | no | requested lifetime seconds; capped at policy maximum |

## Success 200
```json
{"access_token":"glwi_<jwt>","issued_token_type":"urn:ietf:params:oauth:token-type:access_token","token_type":"Bearer","expires_in":3600,"service_account":"<uid>","role":"Viewer"}
```

## Errors
- 400 `{"error":"invalid_grant","error_description":"..."}` for every verification/matching failure (FR-015, FR-023). Named SA: per-policy detail. Unnamed: category only, no tenant data.
- 400 `invalid_request` / `unsupported_grant_type` for malformed input.
- 429 `{"error":"rate_limited"}` with `Retry-After`.

## Behaviour
Ambiguity across service accounts → `invalid_grant` instructing to pass `service_account`. Issuers without enabled policy are never contacted.
