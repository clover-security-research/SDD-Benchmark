# Contract: Token Exchange Endpoint

`POST {rootUrl}/service-accounts/exchange` — no session, no crumb, non-browser clients.

**Request** (`Content-Type: application/json`, body ≤ 16 KB):
```json
{ "account": "team-payments/deployer", "id_token": "<OIDC JWT>" }
```
The JWT `aud` MUST equal the controller root URL.

**Success `200`**:
```json
{ "token": "sa1....", "expires_at": "2027-01-01T12:00:00Z", "account": "team-payments/deployer", "rule": "main deploys" }
```
Use as `Authorization: Bearer <token>`.

**Errors** (body `{"error": "..."}`):
| Status | When |
|---|---|
| 400 | Malformed JSON / missing fields |
| 403 `no matching rule` | Verified token, no rule matches (also for PR runs lacking an explicit PR rule) |
| 403 `forbidden` | Any unverified token (bad signature, wrong aud, expired/not-yet-valid, unknown issuer) **and** unknown/disabled account for unverified callers — identical body |
| 503 | Root URL not configured, or no providers registered (admin-facing message in log) |
| 429 | Rate limit on unverified failures |

Semantics: repeated exchange of the same valid ID token succeeds; a token is reused only per FR-021 rules; lifetime = min(rule lifetime, controller maximum).
