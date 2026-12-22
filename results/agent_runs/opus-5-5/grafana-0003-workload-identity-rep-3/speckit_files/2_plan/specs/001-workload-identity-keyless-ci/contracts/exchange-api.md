# Contract: Token Exchange Endpoint

Covers FR-013 to FR-019, SD-2 and SD-7. Background is in research R-03, R-04, R-10 and R-11.

## Request

```http
POST /api/workload-identity/token
Content-Type: application/x-www-form-urlencoded
```

- **Authentication**: none. The route is registered without `reqSignedIn`.
- **CSRF**: not applicable. The endpoint never reads cookies and never sets them.

| Parameter | Required | Value |
|---|---|---|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | the workload's OIDC ID token / JWT. Max 16 KiB |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:id_token` or `urn:ietf:params:oauth:token-type:jwt` |
| `service_account` | no | service account UID. Enables detailed errors and resolves ambiguity |
| `requested_lifetime` | no | integer seconds, > 0. Capped at the policy maximum |

`Content-Type: application/json` with the same keys is also accepted (`requested_lifetime` as a number). Any other
content type returns `400 invalid_request`. The whole request body is limited to 32 KiB.

The RFC 8693 parameters `resource`, `audience`, `scope`, `requested_token_type`, `actor_token` and
`actor_token_type` are not supported. If any of them is present, the response is `400 invalid_request` with the text
`unsupported parameter: <name>`.

## Success response: `200 OK`

```json
{
  "access_token": "glwi_eyJhbGciOiJFUzI1NiIsImtpZCI6IndpLTIwMjYtMTItRVMyNTYiLCJ0eXAiOiJnbHdpK2p3dCJ9…",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account": "ae3f9c1b-…",
  "role": "Editor"
}
```

Headers: `Cache-Control: no-store` and `Pragma: no-cache` (RFC 6749 §5.1).

## Error responses

Errors use the shape `{"error": "<code>", "error_description": "<text>"}` and carry `Cache-Control: no-store`.

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | a parameter is missing or malformed, the grant type is wrong, an unsupported parameter is present, or the lifetime is ≤ 0 or not an integer |
| 400 | `unsupported_grant_type` | `grant_type` is not token-exchange |
| 400 | `invalid_grant` | verification failed, no policy matched, or the match is ambiguous (see the disclosure rules) |
| 429 | `slow_down` | a rate limit was exceeded. A `Retry-After` header (seconds) is set |
| 404 | (plain Grafana 404) | the feature toggle or `[workload_identity] enabled` is off |
| 500 | `server_error` | an internal error. The description is generic. Details go to the server log only |

### Disclosure rules for `invalid_grant` (FR-018, SD-2)

These rules are evaluated in order. The first rule that applies decides the response text.

1. **Format or verification failure.** This covers a JWS that cannot be parsed, a disallowed `alg`, a missing `iss`,
   a key that is unavailable or an unknown `kid`, a bad signature, a missing
   `exp`, an expired token and a token that is not yet valid. The description names one check and nothing else, for
   example:
   - `token verification failed: signature`
   - `token verification failed: expired`
   - `token verification failed: algorithm "HS256" not allowed`
   - An **unknown issuer** (no enabled policy anywhere names it) is *not* reported as a verification failure. It gets
     exactly the case-3 generic text, built from the unverified `iss`/`aud`/`sub`. Otherwise an outsider could learn
     which issuers the instance trusts.
2. **`service_account` is given, the token verified, and that SA has at least one enabled policy whose issuer equals
   the token's `iss`.** The response gives full details for those policies only:

   ```text
   no trust policy on service account "ci-dashboards" (org 3 "Platform") matched:
   policy "deploy-main": repository: expected "brightline/dashboards", got "brightline/dashboards-v2"
   policy "deploy-tags": ref: expected glob "refs/tags/*", got "refs/heads/main"; audience: expected "https://grafana.example.com", got "sts.amazonaws.com"
   ```

3. **`service_account` is not given**, or it names an SA that does not exist, is disabled, is in a disabled org, or has
   no policy with this issuer. The response is generic:

   ```text
   no trust policy matched the presented token (iss="https://token.actions.githubusercontent.com", aud="https://grafana.example.com", sub="repo:brightline/dashboards-v2:ref:refs/heads/main"). Pass the service_account parameter to see which conditions failed.
   ```

   When `service_account` was given, the response uses the same text without the final sentence. It never confirms or
   denies that the SA exists.
4. **Ambiguous.** The policies that matched belong to more than one SA, and `service_account` is not given (SD-7):

   ```text
   the presented token matches trust policies on more than one service account; pass the service_account parameter to choose one
   ```

**Invariant (SC-006)**: in case 3, two instances with different policy sets must return byte-identical responses for
the same token. This also holds for a token from an unknown issuer: its response must not differ from a verified no-match.

## Processing order

1. Check the toggle and setting. If either is off, return 404.
2. Apply the per-client-IP rate limit. If it is exceeded, return 429.
3. Parse and validate the request parameters.
4. Parse the JWS with the allowed algorithms and read `iss` without verification.
5. Look up candidates in the snapshot by the normalised `iss`, filtered by `service_account` if one is given. If there
   are none, return 400 with the rule-3 generic text. **No network I/O happens before this point.**
6. Get the keys from the pasted JWKS or the issuer cache. The issuer cache uses the SSRF-guarded client.
7. Verify the signature, `exp`, `nbf` and `iat` (60 s leeway). On failure, return 400 (rule 1).
8. Apply the per-`(iss, sub)` rate limit. If it is exceeded, return 429 and write a history row with outcome
   `rate_limited`.
9. Evaluate each candidate's audience and conditions. Select a policy by the most-specific rule and check for
   ambiguity.
10. Compute the role: apply the mapping, then cap it at the SA's role. Compute the lifetime as
    `min(requested, policy max)`.
11. Mint the `glwi_` token. Write the history row and the exchange log line, increment the metrics, and call the
    auditor.
12. Return 200.

## Rate limits (configurable, per instance)

| Key | Default | Applied at step |
|---|---|---|
| client IP | 60/min, burst 20 | 2 |
| `sha256(iss + "\x00" + sub)` | 600/min | 8 (after verification) |
