# Contract: Token exchange

`POST /api/workload-identity/token` follows OAuth 2.0 Token Exchange (RFC 8693). It needs no Grafana credential and ignores any that is sent.

> Field names marked † are proposed here because PRD §8.2 is not in the repository. Confirm them before publishing clients.

## Request

`Content-Type: application/x-www-form-urlencoded`, at most 64 KiB. Parameters are read from the body only, never the URL. Repeated parameters are refused.

| Field | Required | Value |
|---|---|---|
| `grant_type` | Yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | Yes | The OIDC token, at most 16 KiB |
| `subject_token_type` | Yes | `urn:ietf:params:oauth:token-type:jwt` or `urn:ietf:params:oauth:token-type:id_token` |
| `service_account` † | No, recommended | Service account UID |
| `expires_in` † | No | Requested lifetime: positive whole seconds |
| `requested_token_type` | No | Only `urn:ietf:params:oauth:token-type:access_token` |

`actor_token`, `actor_token_type`, `scope`, `resource` and `audience` are refused as `invalid_request`, so a caller never believes a restriction was applied when it was not. Other unknown fields are ignored.

## Success: `200`

```json
{
  "access_token": "glwi_…",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account": "ci-dashboards-uid",
  "role": "Editor",
  "role_capped": true,
  "reference": "wix_…"
}
```

- `expires_in` is the lowest of the requested, policy and instance limits.
- `role_capped` is true when the mapping returned a role above the service account's own.

Every response, including errors, has `Cache-Control: no-store` and `Pragma: no-cache`.

## Errors

```json
{
  "error": "invalid_grant",
  "error_description": "The claim \"repository\" was not accepted (token value: \"kestrel/new-repo\"). Reference: wix_…",
  "reference": "wix_…",
  "failed_checks": [{ "check": "repository", "actual": "kestrel/new-repo" }]
}
```

| Case | Status and code | What the description says |
|---|---|---|
| Missing, repeated, malformed or unsupported field; token is not a JWT; invalid `expires_in` | 400 `invalid_request` | Which field and why |
| Signature or key failure; symmetric or unsigned algorithm | 400 `invalid_grant` | Signature could not be verified; nothing about policies |
| Expired, not yet valid, or no expiry | 400 `invalid_grant` | The time problem; nothing about policies |
| Issuer's keys cannot be obtained | 400 `invalid_grant` | Keys are unavailable, retry later; no network detail |
| Issuer not used by any enabled policy on the instance | 400 `invalid_grant` | Same generic text as the "unknown" row below; no outbound request made |
| Service account named; audience, condition or mapping check failed | 400 `invalid_grant` | Names of failed checks and the token's own values |
| Service account named; unknown, no policy for the issuer, or account, policy or org disabled | 400 `invalid_grant` | One identical generic text for all |
| Not named; no match | 400 `invalid_grant` | The token's issuer, audience and identifying claims; suggests naming the service account |
| Not named; matches on several accounts | 400 `invalid_grant` | Asks to name one; does not list or count candidates |
| Rate limit reached | 429 `temporarily_unavailable`, `Retry-After` header | When to retry |
| Token could not be recorded or signed | 500 `server_error` | Generic, with reference |
| Feature off for the instance | 404 | As for any unknown route |

**Never disclosed**: expected values, policy names, service account names, org IDs or names. When several policies on the named account fail, `failed_checks` is the combined list without duplicates and does not show how many policies exist. For failed role mapping the check is `role_mapping`, without the expression or its result.

Values shown are at most 256 characters, JSON-encoded, with control characters escaped. Identifying claims shown are `sub`, `repository`, `ref`, `project_path` and `environment`, if present.

## Order of checks

1. Source address limit
2. Request shape
3. Issuer in use by an enabled policy
4. Signature
5. Time
6. Issuer and subject limit
7. Service account, org, audience, conditions
8. Role mapping and lifetime
9. Record, then issue

No outbound request occurs before step 4. Presenting the same token twice is allowed and recorded twice.
