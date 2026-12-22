# Contract: Token Exchange Endpoint (RFC 8693)

**Consumers**: GitHub Action, GitLab CI component, Terraform provider, grafanactl, Grafana Operator, Alloy, curl.
**Requirements**: FR-013 – FR-020, FR-031, FR-036.

## Request

```http
POST /api/workload-identity/token
Content-Type: application/x-www-form-urlencoded
```

No `Authorization` header is needed. If one is sent, it is ignored. The OIDC token is the credential. `application/json` with the same field names is also accepted.

| Parameter | Required | Value |
|---|---|---|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | the OIDC JWT presented by the workload (≤ 16 KiB) |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:id_token` or `urn:ietf:params:oauth:token-type:jwt` |
| `service_account` | no | service account UID; required when matches span several service accounts |
| `requested_lifetime` | no | integer seconds > 0; capped at policy `maxLifetime` and the instance limit |

Other RFC 8693 parameters (`resource`, `audience`, `scope`, `requested_token_type`, `actor_token`) are ignored. If `actor_token` is present, the result is `invalid_request` (delegation is not supported).

## Success — `200 OK`

```json
{
  "access_token": "glwi_eyJhbGciOiJFUzI1NiIsImtpZCI6IndpLTIwMjYtMTIi...",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account_uid": "ci-dashboards-uid",
  "role": "Admin"
}
```

Headers: `Cache-Control: no-store`, `Pragma: no-cache`.

## Errors

The body follows RFC 6749 §5.2. `error_description` is written for the pipeline author.

| HTTP | `error` | Category (start of `error_description`) | When |
|---|---|---|---|
| 400 | `invalid_request` | `invalid request:` | missing or invalid parameter, wrong `grant_type` or `subject_token_type`, token not a JWS, bad `requested_lifetime`, `actor_token` present |
| 400 | `invalid_grant` | `signature/expiry check failed:` | bad or unknown signature, `alg` not allowed (`none`, `HS*`), `exp`/`nbf` outside the 60 s leeway, missing `exp` |
| 400 | `invalid_grant` | `issuer keys unavailable:` | discovery/JWKS cannot be fetched and the cache has expired |
| 400 | `invalid_grant` | `no trust policy matched:` | no candidate passed the audience and condition checks, the issuer is unknown, the named service account does not exist or its org is off |
| 400 | `invalid_grant` | `ambiguous match:` | matches span more than one service account and `service_account` was not given |
| 429 | `slow_down` | `rate limited:` | per-IP or per-`(iss,sub)` limit exceeded; includes a `Retry-After` header |
| 404 | — | — | feature toggle or `[workload_identity] enabled` off (route not registered) |
| 500 | `server_error` | `internal error:` | unexpected failure; the reference ID is included |

### `error_description` format

```text
<category>: <detail>. Reference: wix_7J3K2M9Q4ZB6XW1T
```

For `no trust policy matched`, the detail lists each failing check **by claim name with the token's own actual value**. Repeated claim names are removed across all candidates, and the list is sorted:

```text
no trust policy matched: aud: got ["https://grafana.example.com"]; repository: got "brightline/dashboards-v2". Ask your service account manager to look up this reference in the service account's Exchanges tab. Reference: wix_7J3K2M9Q4ZB6XW1T
```

**Never included** (FR-019, SC-007): policy names or UIDs, service account names or UIDs (other than echoing the caller's own `service_account` input), org IDs or names, the number of candidate policies, or expected values. Responses for "service account not found", "org disabled" and "no conditions passed" have the same shape, so they cannot be told apart. The unverified `iss` is echoed only when no policy has that issuer (`iss: got "https://…"`).

### Example

```json
{
  "error": "invalid_grant",
  "error_description": "signature/expiry check failed: token expired at 2026-12-12T10:01:07Z. Reference: wix_4B9X0P2C7RQ1MN8D"
}
```

## Processing order (normative)

1. Per-IP rate limit, then parameter validation.
2. Parse the JWS without verifying it, and read `iss` only.
3. Load the enabled candidate policies by `iss` (and `service_account`).
4. Verify the signature and `exp`/`nbf` (60 s leeway) per key source. On failure → `signature/expiry check failed`. Nothing about the claims is recorded.
5. Per-`(iss, sub)` rate limit.
6. Evaluate audience, conditions, selection and role mapping (see [data-model.md §9](../data-model.md#9-policy-selection-fr-015-fr-016-fr-018)).
7. Sign the workload token, write the `ExchangeRecord` (according to the FR-031 rule), the log line and the metrics, and return the response.
