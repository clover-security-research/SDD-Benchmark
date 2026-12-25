# Contract: Token exchange endpoint

`POST {rootUrl}/service-account-exchange` — unauthenticated, no session, no crumb, `Content-Type: application/json`, body ≤ 64 KiB.

Request:
```json
{ "account": "team-payments/deployer", "idToken": "<platform OIDC JWT>" }
```
Audience of `idToken` MUST equal (or include) the controller root URL.

Success `200`:
```json
{ "token": "jsax_…", "expires": "2026-12-24T18:00:00Z", "account": "team-payments/deployer", "rule": "main-deploys" }
```

Failures (all JSON `{"error": "<generic text>"}`):
| Status | When |
|---|---|
| 400 | malformed JSON / missing fields |
| 401 | token invalid: bad signature, expired, not yet valid, wrong audience, unknown issuer (same text for all) |
| 403 | verified token but no matching rule, account disabled, or account unknown (indistinguishable; body `no matching rule`) |
| 429 | per-source rate limit hit |

Guarantees: same ID token may be exchanged repeatedly while valid; a live token is reused only for identical (rule, effective scope, provider, repository, branch, run) with ≥10 min left; token and ID token never logged. Only signature-verified attempts are written to history.

Usage of the result: `Authorization: Bearer jsax_…` or HTTP Basic `account:token`.
