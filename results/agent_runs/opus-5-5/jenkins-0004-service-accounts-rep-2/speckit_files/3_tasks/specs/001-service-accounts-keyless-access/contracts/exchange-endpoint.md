# Contract: Token exchange endpoint

**Requirements**: FR-022 – FR-027, FR-034, FR-038 | **Stories**: 3, 4, 6, 8, 9, 10

## Request

```http
POST /service-accounts/exchange HTTP/1.1
Host: jenkins.example.com
Content-Type: application/json

{"account": "team-payments/deployer", "id_token": "<compact JWS from the CI platform>"}
```

| Aspect | Contract |
|---|---|
| Path | `<root URL>/service-accounts/exchange` (relative to the Jenkins context path). |
| Method | `POST` only; other methods → `405`. |
| Authentication | None. Any session cookie and any `Authorization` header are **ignored** (not evaluated, not rejected). |
| CSRF | No crumb required (registered `CrumbExclusion` for exactly this path). |
| Body | JSON object, `Content-Type` `application/json` (charset UTF-8), ≤ 16 KiB. Both fields required strings. Unknown fields ignored. |
| Audience the CI job must request | The controller root URL exactly as configured (`JenkinsLocationConfiguration`), trailing `/` optional. |

## Success response — `200 OK`

```json
{
  "token": "jenkins_xt_eyJ2IjoxLC....q5Yt0Q",
  "expires_at": "2026-12-13T15:04:05Z",
  "account": "team-payments/deployer",
  "rule": "main-push"
}
```

| Field | Contract |
|---|---|
| `token` | Exchanged token ([token-formats.md](./token-formats.md)); usable as `Authorization: Bearer <token>` or as Basic password with `account` as user name. |
| `expires_at` | RFC 3339 UTC, second precision. `= issue time + min(rule lifetime, controller max)`. |
| `account` | Canonical account id. |
| `rule` | Name of the matched trust rule. |

Headers on every response: `Content-Type: application/json;charset=UTF-8`, `Cache-Control: no-store`,
`X-Content-Type-Options: nosniff`.

## Error responses

Body for every error: `{"error": "<category>", "message": "<short human text>"}`. Messages never echo claim
values and never reveal whether the account exists.

| Status | `error` | When |
|---|---|---|
| `400` | `invalid_request` | Body not JSON, too large, missing/non-string `account` or `id_token`. |
| `401` | `invalid_token` | Malformed JWS, unsupported/`none`/symmetric `alg`, missing `kid`, bad signature, key type mismatch. |
| `401` | `issuer_not_registered` | `iss` is not a registered provider issuer (the issuer is never contacted). |
| `401` | `provider_keys_unavailable` | Registered provider has never had good keys. |
| `401` | `token_expired` | `exp` ≤ now − 60 s. |
| `401` | `token_not_yet_valid` | `nbf` (or `iat`) > now + 60 s. |
| `401` | `audience_mismatch` | `aud` (string or array) does not contain the root URL. |
| `401` | `root_url_not_configured` | No root URL configured; message: "Ask a Jenkins administrator to set the Jenkins URL". |
| `403` | `no_matching_rule` | Account unknown, account disabled, or no rule matched (identical response in all three cases). |
| `404` | — | Feature disabled by system property (endpoint not exposed). |
| `429` | `rate_limited` | Not used in this release (reserved). |

## Processing order (normative)

1. Parse body (`400`). 2. Root URL configured (`401 root_url_not_configured`). 3. Decode JWS header/payload without
trusting them; read `iss`; look up registered provider by exact issuer (`401 issuer_not_registered`; counted, not
stored). 4. Resolve `kid` in cached keys; if unknown, trigger at most one refresh per minute per provider and wait
for it (≤ 10 s). 5. Verify signature with the key's algorithm only (`401 invalid_token`; counted, not stored).
6. Check `exp`/`nbf`/`aud` (recorded in history if the account exists). 7. Normalize claims by provider type.
8. Account lookup; unknown → `403` (not recorded); disabled → `403` (recorded `ACCOUNT_DISABLED`). 9. Evaluate rules
in order with the PR guard; none → `403` (recorded with per-rule reasons). 10. Issue token bound to rule revision and
run; record `ISSUED` (async); increment metrics; `200`.

## Properties

- **Idempotence (FR-025)**: the same valid ID token may be exchanged any number of times until it expires; each call
  issues a new, independent token.
- **Isolation (FR-026)**: each response's token embeds the matched rule/revision and that request's run attribution;
  no token is cached or shared across requests.
- **No persistent writes on the request thread (FR-026, FR-038)**: history and usage are written asynchronously.
- **Performance (SC-006)**: p95 < 150 ms with cached keys; target verify+issue < 5 ms CPU.

## Example: GitHub Actions

```yaml
permissions:
  id-token: write
steps:
  - run: |
      ID_TOKEN=$(curl -sSf -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
        "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=https://jenkins.example.com/" | jq -r .value)
      JENKINS_TOKEN=$(curl -sSf -X POST https://jenkins.example.com/service-accounts/exchange \
        -H 'Content-Type: application/json' \
        -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$ID_TOKEN\"}" | jq -r .token)
      curl -sSf -X POST -H "Authorization: Bearer $JENKINS_TOKEN" \
        https://jenkins.example.com/job/team-payments/job/deploy-prod/build
```

## Example: GitLab CI

```yaml
deploy:
  id_tokens:
    JENKINS_ID_TOKEN:
      aud: https://jenkins.example.com/
  script:
    - >
      JENKINS_TOKEN=$(curl -sSf -X POST https://jenkins.example.com/service-accounts/exchange
      -H 'Content-Type: application/json'
      -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$JENKINS_ID_TOKEN\"}" | jq -r .token)
```
