# Contract: Token exchange endpoint

Covers FR-031 – FR-037, FR-048. Paths are relative to the controller root URL.

## Request

```http
POST /service-accounts/exchange
Content-Type: application/json

{"account": "team-payments/deployer", "id_token": "<JWS compact ID token>"}
```

- No session, crumb or `Authorization` header is required; if present they are ignored and confer nothing.
- Only `POST`. Other methods → `405`.
- Body ≤ 32 KiB, UTF-8 JSON object with exactly the string members `account` and `id_token` (unknown members are
  ignored). `id_token` ≤ 16 KiB.

## Success — `200`

```json
{
  "token": "jsa_x_5f0c…_Qm9v…",
  "expires_at": "2027-03-02T14:05:11Z",
  "account": "team-payments/deployer",
  "rule": "deploy-main"
}
```

- `expires_at`: RFC 3339 UTC, = issue time + min(rule lifetime, controller maximum in force).
- The token is used as `Authorization: Bearer <token>` (see `token-authentication.md`).
- The same response (same `token`, same `expires_at`) may be returned to another exchange **only** when it comes from
  the same provider and pipeline run (repository, branch, workflow, event, environment, run id, run attempt), matches
  the same unchanged rule, yields the same scope, and the token has ≥ 10 minutes left.
- Headers: `Cache-Control: no-store`, `Content-Type: application/json;charset=UTF-8`.

## Errors

All error bodies are `{"error": "<text>"}`. No error body or header ever depends on whether the named account exists.

| Status | `error` | When |
|---|---|---|
| `400` | `malformed request` | body not JSON / members missing / too large (`413` when over the size limit) |
| `401` | `unknown issuer` | token unparsable, or `iss` is not exactly a registered provider's issuer URL; also every request when no provider is registered |
| `401` | `bad signature` | algorithm not in the public-key allow-list, unknown key after bounded refresh, provider keys unavailable/stale, or signature does not verify |
| `401` | `expired` | outside `nbf`/`exp` allowing 60 s of clock difference, or `exp` missing |
| `401` | `wrong audience` | `aud` is not exactly the configured controller root URL (one trailing `/` ignored), lists more than one audience, or the controller has no root URL configured |
| `403` | `no matching rule` | token verified, and: account unknown, **or** account disabled, **or** no rule matches |
| `429` | `too many failed attempts` | this failure exceeded the failure budget of the source address or of the named account; `Retry-After` set. A request that would succeed is never answered with `429` |

Verification order is fixed (issuer → signature → validity → audience → account/rules), so a caller without a token
signed by a registered provider learns nothing beyond the first failing category.

## Rule evaluation (per verified token)

1. Normalize claims by the provider's type (research R-14).
2. For each rule of the account, in order — the first rule for which all of these hold wins:
   - the rule selects the token's provider;
   - if the run is a pull-request run: the rule's Event condition is a literal equal to the normalized Event;
   - Repository matches; every other *set* condition matches a *present* claim.
3. Scope of the token = rule's *Limit to*, else the account's scope.

## Side effects

- Success: at most one new exchanged-token record persisted before the response; history entry `ISSUED` or `REUSED`;
  counters updated.
- Verified failure for an existing account: history entry (collapsed with an identical preceding one).
- Any other failure: counter + `FINE` log line with category and source address; nothing stored per account.
- Never stored or logged: the ID token, its signature, the issued token.
