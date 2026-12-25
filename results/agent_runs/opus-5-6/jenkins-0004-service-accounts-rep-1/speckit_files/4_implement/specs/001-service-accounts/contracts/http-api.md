# Contract: HTTP Interfaces

## Token exchange

`POST <root URL>/service-accounts/exchange`: no session, crumb or Jenkins credential. Available to anonymous callers even without Overall/Read.

Request: `Content-Type: application/json`, body at most 16 KB:

```json
{"account": "team-payments/deployer", "id_token": "<JWT>"}
```

Success, `200` with `Cache-Control: no-store`:

```json
{
  "token": "jsa_…",
  "expires_at": "2027-03-02T10:15:00Z",
  "account": "team-payments/deployer",
  "rule": "main-deploy"
}
```

Errors, also JSON and not cacheable: `{"error": "<code>", "message": "<text>"}`. Messages never repeat submitted values.

| Status | `error` | When |
|---|---|---|
| 400 | `malformed_request` | Wrong content type, bad JSON, missing or non-string fields, credentials in the query string |
| 401 | `malformed_token`, `unsupported_algorithm`, `unknown_issuer`, `unknown_key`, `bad_signature`, `expired`, `not_yet_valid`, `wrong_audience`, `claims_too_large` | ID token fails verification |
| 403 | `no_matching_rule` | Verified, but the account is unknown, disabled, conflicted or has no matching rule. The body is identical in all cases |
| 404 | none | Feature flag off |
| 405 | none | Not `POST` |
| 413 | `request_too_large` | Body over 16 KB |
| 429 | `too_many_failures` | See [research R14](../research.md#r14-history-usage-and-flood-control); includes `Retry-After` |
| 503 | `root_url_not_configured`, `provider_keys_unavailable` | Controller-side problem; also shown to administrators |

413, 429 and 503 extend FR-041, which does not cover these conditions. `unknown_issuer` also applies when no provider is registered.

Rules are evaluated in order; the first match wins. An ID token can be exchanged repeatedly while valid, giving a different token each time. `expires_at` is issue time plus the smaller of the rule's lifetime and the controller maximum.

## Using a token

```text
Authorization: Bearer <token>
Authorization: Basic base64(<account id>:<token>)
```

| Presented | Result |
|---|---|
| Valid service-account token | Request runs as the account: no session, no crumb needed |
| Bearer in either service-account form, but expired, revoked, unknown or tampered | `401`, `WWW-Authenticate: Bearer error="invalid_token"` |
| Basic with an account id and anything but one of its valid tokens | `401`; the security realm is not asked |
| Basic with another user name and a password that *is* a service-account token (its hash is on record, or its signature is valid) | `401` |
| Basic with an unknown user name that contains `/` and a password in either service-account form (for example, of a deleted account) | `401`; the security realm is not asked |
| Any other Bearer value | Untouched, left for plugins |
| Any other Basic value | Existing behaviour |

Forms: static `12` + 32 lower-case hex; exchanged `jsa_<base64url payload>.<base64url HMAC>`. Clients must treat both as opaque.

Exchanged payload (version 1, signed, not secret): version, token id, account UUID, epoch, rule UUID, provider UUID, issued access, normalized claims, run id, issued-at, expiry.

## Management endpoints

All change endpoints are `@RequirePOST`, need a crumb for browser users, and call `ServiceAccountManager`. They are for the UI and are not a supported public API.

Under `<folder URL>/service-accounts/`:

| Path | Who | Purpose |
|---|---|---|
| `/` , `account/<name>/` , `…/history` , `…/tester` | Folder member | View |
| `…/tester/evaluate` (POST) | Folder member | Test a recorded attempt or pasted ID token against saved or draft rules. Changes nothing |
| `create` , `account/<name>/configure` , `enable` , `disable` , `delete` | Folder owner | Change |
| `account/<name>/tokens/create` , `tokens/revoke` | Folder owner | The `create` response is the only place a static token's value appears; `no-store` |

Under `/manage/service-accounts/` (Overall/Administer): all accounts, providers, maximum lifetime, import from user, and `api/json` with the counters of FR-060.

A refused delegation check returns 403 with the missing permissions listed by folder.
