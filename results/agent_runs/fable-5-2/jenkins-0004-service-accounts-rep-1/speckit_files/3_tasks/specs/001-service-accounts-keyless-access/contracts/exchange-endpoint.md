# Contract: Token Exchange Endpoint

Covers FR-028 – FR-036. Consumers: GitHub Actions workflows, GitLab CI jobs.

## Request

```text
POST <root URL>/service-accounts/exchange
```

- No session, no crumb, no `Authorization` header required (an `Authorization` header, if sent, is ignored).
- Body at most 16 KiB. Either content type:

`application/json`

```json
{ "account": "team-payments/deployer", "identity_token": "<JWT issued by the CI platform>" }
```

`application/x-www-form-urlencoded`: fields `account`, `identity_token`.

The identity token must have been requested with **audience = the controller's configured root URL**.

## Success — `200 OK`

```json
{
  "token": "jsa_x1_…",
  "expires_at": "2026-12-24T18:30:00Z",
  "account": "team-payments/deployer",
  "rule": "main-deploys"
}
```

Headers: `Content-Type: application/json;charset=UTF-8`, `Cache-Control: no-store`.

`token` may be identical to one returned earlier **only** for the same account, rule, provider,
repository, ref, workflow and pipeline run, with the same effective scope, unaffected by any later
change and with at least 10 minutes left. Otherwise it is new. `expires_at` is at most the rule's
lifetime (clamped to the controller maximum) after issue.

## Refusals

All bodies are `{"error": "<code>", "message": "<text>"}` with `Cache-Control: no-store`.
Messages are fixed strings; they never contain per-rule reasons, claim values or account details.

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | body unreadable, a field missing, or wrong content type |
| 401 | `invalid_identity_token` | malformed; unsigned or shared-secret algorithm; unknown issuer; unknown key; bad signature; expired / not yet valid / no expiry; audience is not the root URL; provider keys stale; **no provider registered** |
| 403 | `no_matching_rule` — message `no matching rule` | identity token verified, but: account does not exist, is disabled or deleted, or no rule matches |
| 405 | — | any method other than POST |
| 413 | `request_too_large` | body over 16 KiB (not parsed) |
| 429 | `rate_limited` (+ `Retry-After`) | per-caller or per-account limit exceeded |
| 503 | `exchange_unavailable` | feature switched off, or root URL not configured |

Guarantees:

- A caller without a verifiable identity token gets the same answer whether or not the account exists.
- The expected audience is taken from the controller configuration only, never from the request.
- The same identity token may be exchanged repeatedly while valid.
- Nothing from the identity token or the issued token is written to logs; verified attempts go to
  the account's exchange history (claims only), unverified ones to the bounded unverified list
  (no content).

## Limits

| Limit | Value |
|---|---|
| Requests per remote address | 600 / minute |
| Failed verifications per remote address | 30 / minute |
| Requests per account | 1 200 / minute |
| Identity token size | 16 KiB (bounded by the body limit) |

256 exchanges for one account within one minute are always inside these limits.

## Identity token acceptance (summary)

`iss` equals a registered provider's issuer exactly · signature valid for a key currently published
by that provider · algorithm in {RS256, RS384, RS512, PS256, ES256, ES384} · `exp` present ·
within validity with ≤ 60 s clock tolerance · `aud` equals the root URL.

## Example (GitHub Actions)

```yaml
permissions:
  id-token: write
steps:
  - run: |
      IDT=$(curl -sS -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
            "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=https://ci.example.com/" | jq -r .value)
      TOKEN=$(curl -sS -X POST https://ci.example.com/service-accounts/exchange \
            -H 'Content-Type: application/json' \
            -d "{\"account\":\"team-payments/deployer\",\"identity_token\":\"$IDT\"}" | jq -r .token)
      curl -sS -X POST -H "Authorization: Bearer $TOKEN" \
            https://ci.example.com/job/team-payments/job/deploy/build
```
