# Contract: Token Exchange Endpoint

`POST {rootUrl}/service-account-exchange/` (UnprotectedRootAction; crumb-exempt via `CrumbExclusion`; no session created).

Request (`application/json` or form):
```json
{ "account": "team-payments/deployer", "token": "<platform identity token>" }
```
(also accepted: `Authorization: Bearer <identity token>` with `account` in body/query.)

Success `200`:
```json
{ "token": "jsa_x_…", "expires": "2026-12-24T18:00:00Z", "account": "team-payments/deployer", "rule": "main-deploy" }
```
Errors (bodies are generic where noted):
| Status | When |
|---|---|
| 400 | malformed request/token |
| 401 | invalid signature, expired / not-yet-valid, wrong audience (≠ root URL), unknown issuer, symmetric/`none` alg |
| 403 | `{"error":"no matching rule"}` when account valid and no rule matches; **generic** `{"error":"denied"}` for disabled or unknown accounts (no existence disclosure) |
| 429 | rate limit per source + account |
Behaviour: same identity token may be exchanged repeatedly; reuse per FR-022; unverified attempts are logged only, never in history.
