# Contract: Token Exchange Endpoint

**Requirements**: FR-031, FR-032, FR-033, FR-041, FR-045, D1, D9 | **Implementation**: `ServiceAccountsRootAction#doExchange`

## Request

```http
POST {rootUrl}service-accounts/exchange
Content-Type: application/json

{"account": "team-payments/deployer", "id_token": "<compact JWS issued by a registered provider>"}
```

| Property | Rule |
|---|---|
| Authentication | None. Any `Authorization` header is ignored for this path. |
| CSRF | Exempt; no crumb needed (`ServiceAccountExchangeCrumbExclusion`). |
| Session | No session is created or read. |
| Method | `POST` only; any other method returns `405`. |
| Body | ≤ 64 KB, UTF-8 JSON object with exactly the string members `account` and `id_token`. Unknown members are ignored. |
| `id_token` | A compact JWS (`header.payload.signature`), ≤ 16 KB. |

## Success response

`200 OK`, `Content-Type: application/json`, `Cache-Control: no-store`

```json
{
  "token": "jsa_eyJ2IjoxLC4uLn0.q1w2e3...",
  "expires_at": "2026-12-13T14:05:00Z",
  "account": "team-payments/deployer",
  "rule": "deploy-main"
}
```

- `expires_at` is ISO-8601 UTC. It equals `issued + min(rule lifetime, controller maximum)`.
- If a token with the same reuse key has ≥ 10 minutes left, the **same** token is returned (data model §6).

## Error responses

The body is always `{"error": "<code>", "message": "<short human text>"}` with `Cache-Control: no-store`. The response carries **no** per-rule detail, claim values, or reason beyond the category (FR-045).

| HTTP | `error` code | When | Recorded in history? |
|---|---|---|---|
| 400 | `invalid_request` | Not JSON, missing or non-string fields, body > 64 KB, `id_token` not a 3-part JWS | No |
| 503 | `root_url_not_configured` | `JenkinsLocationConfiguration` URL unset. The message tells the administrator to configure it (US3-6). | No |
| 401 | `invalid_token` | Unregistered `iss`, bad alg, bad signature, unknown key after the rate-limited refresh, expired or not yet valid (60 s skew), type-check failure | No (FINE log) |
| 401 | `audience_mismatch` | `aud` doesn't equal or contain the root URL | No (FINE log) |
| 503 | `provider_keys_unavailable` | The provider has never had keys fetched successfully | No |
| 404 | `account_not_found_or_not_exchangeable` | The account doesn't exist **or** is disabled (same body for both) | Only for an existing disabled account (`ACCOUNT_DISABLED`) |
| 403 | `no_matching_rule` | Verified token, enabled account, no rule matched (includes PR events without a PR rule) | Yes, with per-rule reasons |
| 405 | `method_not_allowed` | Not `POST` | No |

Ordering is defined in research R13. Validation of the ID token is fully complete before the account is looked up, so `404` responses for unknown and disabled accounts can't be told apart.

## Side effects

- On success, an `IssuedToken` is put in the account's in-memory reuse cache and the "Active tokens" panel. History gets an `ISSUED` or `REUSED` entry.
- `ServiceAccountMetrics.exchanges{provider,result}` is incremented for every request that got past body parsing.
- History persistence is asynchronous; no disk write happens on the request thread (FR-041).
- An unknown `kid` may trigger **at most one** key refresh per provider per minute (FR-022).

## Example (GitHub Actions)

```yaml
permissions:
  id-token: write
steps:
  - run: |
      ID_TOKEN=$(curl -sS -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
        "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=https://ci.example.com/" | jq -r .value)
      JENKINS_TOKEN=$(curl -sS -X POST https://ci.example.com/service-accounts/exchange \
        -H 'Content-Type: application/json' \
        -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$ID_TOKEN\"}" | jq -r .token)
      curl -sS -X POST -H "Authorization: Bearer $JENKINS_TOKEN" \
        https://ci.example.com/job/team-payments/job/deploy-api/build
```
