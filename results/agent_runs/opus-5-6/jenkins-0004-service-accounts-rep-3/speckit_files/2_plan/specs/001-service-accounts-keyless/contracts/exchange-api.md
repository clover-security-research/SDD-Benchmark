# Contract: Token Exchange

Requirements: FR-037 to FR-042.

## Request

```http
POST <root URL>/service-accounts/exchange
Content-Type: application/json

{"account": "team-payments/deployer", "id_token": "<compact JWT>"}
```

- No session, crumb or other credential is needed. Only `POST` is accepted (`405` otherwise).
- Body at most 32 KB, `id_token` at most 16 KB. Values in the query string are ignored.
- The ID token's audience must include the Jenkins root URL exactly as configured, including the trailing slash.

## Responses

All responses are JSON with `Cache-Control: no-store`.

**200**

```json
{
  "token": "jksa_x_…",
  "expires_at": "2027-03-02T13:00:00Z",
  "account": "team-payments/deployer",
  "rule": "deploy from main"
}
```

**Errors**: `{"error": "<code>", "message": "<text>"}`

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | Not JSON, missing or non-text field, too large, or not in JWT form |
| 401 | `invalid_id_token` | Unregistered issuer, bad signature or algorithm, unknown key, expired, not yet valid, no expiry, wrong audience |
| 403 | `no_matching_rule` | Message is always `no matching rule`: unknown, disabled or suspended account, no rule, empty scope, or token too large |
| 429 | `too_many_failures` | A failed attempt from a source over its failure budget; has `Retry-After`. Valid exchanges are never refused with 429 |
| 503 | `unavailable` | Still starting, or no root URL configured |

The `401` message is the same for every cause. Details go to the controller log and, where allowed, the account's history. No response or log line contains any part of either token.

## Processing order

1. Size and shape; registry ready; root URL set.
2. Read issuer and key id (untrusted) and find the provider.
3. Algorithm and key check; at most one key refresh per provider per minute.
4. Signature.
5. `exp` (required), `nbf` and `iat` with 60 seconds' tolerance; audience.
6. Find the account. Unknown: `403`, nothing recorded.
7. Normalize claims; evaluate rules in order; first match wins.
8. Compute the effective scope; mint; record; respond.

The same ID token may be exchanged any number of times while valid. Each success returns a new token.
