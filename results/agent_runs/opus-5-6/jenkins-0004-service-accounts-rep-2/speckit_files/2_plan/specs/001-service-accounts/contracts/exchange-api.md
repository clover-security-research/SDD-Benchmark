# Contract: Token Exchange

Implements FR-031 to FR-038. Token format and history are defined in the [data model](../data-model.md).

## Request

```http
POST /service-accounts/exchange
Content-Type: application/json

{"account": "team-payments/deployer", "id_token": "<JWT>"}
```

- No authentication, session or crumb. `Content-Type` must be `application/json`.
- The body is at most 64 KiB. Both fields are required strings; unknown fields are ignored.
- Other methods get 405.

## Success: 200

```json
{
  "token": "jsax_…",
  "expires_at": "2027-03-02T10:15:00Z",
  "account": "team-payments/deployer",
  "rule": "main-deploy"
}
```

`expires_at` is ISO 8601 in UTC. Every response, including errors, carries `Cache-Control: no-store`. Each call issues a new token. No response sets a cookie.

## Errors

Body: `{"error": "<text>"}`. The text is fixed; it never contains the token or a claim value.

| Status | `error` | When |
|---|---|---|
| 400 | `malformed request` | Not JSON, missing or non-string field, wrong content type |
| 400 | `claim too long` | A normalized claim exceeds 512 bytes |
| 400 | `missing claim` | Repository or run id is absent |
| 401 | `malformed token` | Not a three-part JWT with JSON header and claims, or `crit` present |
| 401 | `unknown issuer` | `iss` is not a registered provider |
| 401 | `unsupported algorithm` | Not RS256/384/512 or ES256/384 |
| 401 | `unknown signing key` | No such key after any permitted refresh |
| 401 | `invalid signature` | |
| 401 | `token expired`, `token not yet valid` | More than 60 seconds out |
| 401 | `missing exp`, `missing aud`, `wrong audience` | |
| 403 | `no matching rule` | No rule matches; **or the account is unknown, disabled or quarantined; or the token would be too large** |
| 413 | `request too large` | |
| 503 | `Jenkins URL is not configured` | No root URL is saved |
| 503 | `provider keys unavailable` | No keys newer than 24 hours |
| 404 | (standard page) | The feature is off |

**Guarantees**

- For a given identity token, everything except 200 and 403 is independent of the `account` value.
- The 403 response is byte-identical in all its cases.
- An unverified token never causes its claims to be stored or shown.

## Client examples

GitHub Actions needs `permissions: id-token: write` and requests a token whose audience is the Jenkins root URL. GitLab CI declares `id_tokens: JENKINS_ID_TOKEN: aud: <root URL>`.

```sh
curl -sSf -H 'Content-Type: application/json' \
  -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$ID_TOKEN\"}" \
  "$JENKINS_URL/service-accounts/exchange"
```
