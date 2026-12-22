# Contract: Token Exchange Endpoint

Implements FR-025–FR-030. Implementation: `jenkins.security.serviceaccounts.exchange.TokenExchangeAction`
(`UnprotectedRootAction`, URL name `serviceAccountExchange`) + `TokenExchangeCrumbExclusion`.

## Request

```http
POST {rootURL}serviceAccountExchange/
Content-Type: application/json

{"account": "team-payments/deployer", "idToken": "<OIDC ID token, compact JWS>"}
```

Also accepted: `Content-Type: application/x-www-form-urlencoded` with fields `account` and `id_token`.

| Rule | Value |
|------|-------|
| Method | `POST` only (others → 405) |
| Authentication | none; cookies, sessions and `Authorization` headers are ignored by the endpoint (an invalid `Authorization` header is still rejected earlier by the security chain, so callers should not send one) |
| CSRF crumb | not required |
| Max body size | 32 KiB (→ 413) |
| Max ID token size | 16 KiB |
| Session | never created; no `Set-Cookie` |

## Processing order

1. Feature enabled and Jenkins root URL configured, else `503 root_url_not_configured` (or 404 when the
   feature flag is off).
2. Parse token; issuer must be a registered provider (exact `iss` match).
3. Header `alg` allowed (RS/PS/ES 256/384/512); `kid` known (else single rate-limited JWKS refresh);
   signature verifies with that key.
4. `exp` > now − 60 s, `nbf`/`iat` ≤ now + 60 s; `aud` equals root URL (string or single-element
   array; one trailing `/` ignored).
5. Account lookup by id; must exist and be enabled.
6. Normalize claims per provider type; evaluate rules in order; first match wins.
7. Effective scope = rule *Limit to* or account scope. Reuse a cached token for the identical context if
   ≥ 10 min remain, else mint (lifetime = min(rule lifetime, controller max)).
8. Record history entry (account exists) and counters.

## Responses

Success — `200 OK`, `Content-Type: application/json`, `Cache-Control: no-store`:

```json
{
  "token": "jsax_eyJ2IjoxLC…​.Q2hNbW…",
  "expiresAt": "2027-03-02T14:05:00Z",
  "account": "team-payments/deployer",
  "rule": "main-deploy"
}
```

Errors — `Content-Type: application/json`, `Cache-Control: no-store`,
body `{"error": "<code>", "message": "<human text>"}`:

| HTTP | `error` | `message` (example) | When |
|------|---------|---------------------|------|
| 400 | `invalid_request` | `missing account` / `malformed ID token` | bad body |
| 401 | `issuer_not_registered` | `issuer is not registered` | step 2 |
| 401 | `invalid_signature` | `signature verification failed` | step 3 (incl. disallowed alg) |
| 401 | `provider_keys_unavailable` | `provider keys unavailable` | no keys ever fetched |
| 401 | `token_expired` | `token expired` | step 4 |
| 401 | `token_not_yet_valid` | `token not yet valid` | step 4 |
| 401 | `audience_mismatch` | `audience mismatch` | step 4 |
| 403 | `no_matching_rule` | `no matching rule` | step 5 (unknown/disabled account) **and** step 6 — identical bodies |
| 405 | `method_not_allowed` | | not POST |
| 413 | `request_too_large` | | body too large |
| 503 | `root_url_not_configured` | `Jenkins root URL is not configured` | step 1 |

Error responses never include rule names, conditions, account existence or claim values.

## Example (GitHub Actions)

```yaml
permissions:
  id-token: write
steps:
  - run: |
      ID_TOKEN=$(curl -sH "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
        "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=https://jenkins.example.com/" | jq -r .value)
      JENKINS_TOKEN=$(curl -sf -X POST https://jenkins.example.com/serviceAccountExchange/ \
        -H 'Content-Type: application/json' \
        -d "{\"account\":\"team-payments/deployer\",\"idToken\":\"$ID_TOKEN\"}" | jq -r .token)
      curl -sf -X POST -H "Authorization: Bearer $JENKINS_TOKEN" \
        https://jenkins.example.com/job/team-payments/job/deploy/build
```

## Example (GitLab CI)

```yaml
deploy:
  id_tokens:
    JENKINS_ID_TOKEN:
      aud: https://jenkins.example.com/
  script:
    - >
      JENKINS_TOKEN=$(curl -sf -X POST https://jenkins.example.com/serviceAccountExchange/
      --data-urlencode account=kestrel/ledger-bot --data-urlencode id_token="$JENKINS_ID_TOKEN" | jq -r .token)
```
