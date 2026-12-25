# Contract: Token Exchange Endpoint

Covers FR-028 – FR-035, FR-060, FR-062. This is the interface CI pipelines depend on; it must stay stable.

## Request

```text
POST {JENKINS_URL}/service-accounts/exchange
Content-Type: application/json

{"account": "<service-account id>", "id_token": "<identity token>"}
```

- No session, no crumb, no `Authorization` header needed. Any authentication present on the request is ignored and never changes the outcome.
- Only `POST`. Body at most 32 KiB; `id_token` at most 16 KiB; `account` at most 1 024 characters. Unknown JSON members are ignored.
- The identity token's audience must be the controller's configured Jenkins URL (one trailing slash is not significant).

## Success — `200 OK`

```json
{
  "token": "jsat_…",
  "expires_at": "2027-03-02T14:05:09Z",
  "account": "team-payments/deployer",
  "rule": "main deploys"
}
```

- `expires_at`: RFC 3339, UTC. Lifetime = min(rule lifetime, controller maximum at issue).
- `rule`: name of the first matching rule in the account's order.
- The same identity token may be exchanged again while valid. The returned token may be one issued earlier **only** for the same account, rule (unchanged), scope, provider and pipeline run, with at least 10 minutes left.
- Headers: `Content-Type: application/json;charset=UTF-8`, `Cache-Control: no-store`.

## Errors

All error bodies are `{"error": "<code>", "message": "<text>"}`. None of them depends on whether the named account exists, except that `403` is only reachable with a verified token.

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | body is not the expected JSON, a member is missing or not a string, or the token is not a three-part signed token. Generic message; not recorded anywhere |
| 405 | — | method other than POST |
| 413 | `invalid_request` | body or token too large |
| 401 | `unknown_issuer` | issuer is not a registered provider |
| 401 | `invalid_signature` | unsigned token, shared-secret or unlisted algorithm, unknown key, or signature does not verify |
| 401 | `expired` | no expiry, or expiry passed (60 s tolerance) |
| 401 | `not_yet_valid` | not-before / issued-at in the future (60 s tolerance) |
| 401 | `invalid_audience` | audience missing, several audiences, or not this controller's address |
| 403 | `no matching rule` | token verified, but the account does not exist, is disabled, or none of its rules match — byte-identical body in all three cases: `{"error":"no matching rule","message":"no matching rule"}` |
| 429 | `too_many_failed_requests` | a failure from a source whose failure budget is exhausted; `Retry-After` header set. Successful exchanges are never answered 429 |
| 503 | `controller_url_not_configured` | the Jenkins URL is not configured, so the audience cannot be checked |
| 503 | `provider_keys_unavailable` | the issuer is registered but its signing keys have never been retrieved |

Order of checks: size → JSON shape → token structure → issuer → signature → validity period → audience → account and rules. The first failing check determines the response.

## Guarantees

- Neither the identity token nor the issued token is written to any log, history entry or file in usable form.
- Attempts that pass signature verification are recorded in the named account's exchange history if the account exists; attempts that fail issuer or signature checks are only counted.
- p95 latency below 150 ms when the provider's keys are held; 256 exchanges for one account within one minute all succeed.

## Example (GitHub Actions)

```yaml
permissions:
  id-token: write
steps:
  - run: |
      ID_TOKEN=$(curl -sS -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
        "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=https://jenkins.example.com/" | jq -r .value)
      JENKINS_TOKEN=$(curl -sS -X POST https://jenkins.example.com/service-accounts/exchange \
        -H 'Content-Type: application/json' \
        -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$ID_TOKEN\"}" | jq -r .token)
      curl -sS -X POST -H "Authorization: Bearer $JENKINS_TOKEN" \
        https://jenkins.example.com/job/team-payments/job/deploy/build
```
