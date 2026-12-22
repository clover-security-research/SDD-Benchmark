# Exchange and Credential Contract

## Exchange

`POST /service-accounts/exchange` relative to the controller context path accepts `Content-Type: application/json` and two required nonempty string fields.

```json
{"account":"team-payments/deployer","id_token":"<signed provider ID token>"}
```

No Jenkins authentication, session or crumb is required. Limit request size and require HTTPS in production. The issuer and signing keys must come from the administrator-managed provider configuration. The assertion audience must include the exact configured controller root URL. Evaluate ordered rules after verifying the assertion. Return the first eligible match.

HTTP 200 with `Cache-Control: no-store` returns the opaque Jenkins credential and the absolute UTC expiry in RFC 3339 format.

```json
{"token":"<opaque Jenkins credential>","expires_at":"2026-12-09T13:00:00Z","account":"team-payments/deployer","rule":"main-release"}
```

| Status | Meaning |
|---|---|
| 400 | JSON or required fields invalid. |
| 405 / 413 / 415 | Unsupported method, request too large or unsupported media type. |
| 403 | Invalid assertion or unavailable account, with a generic `error` value. For a verified assertion against an enabled account with no eligible rule, the JSON error is `{"error":"no matching rule"}`. |
| 503 | Verified exchange could not commit issuance. Retrying with a still-valid assertion is supported. |

Responses exclude detailed verification and rule diagnostics. Repeated valid assertions may return the identical current credential and expiry. The reuse threshold is ten minutes inclusive and applies only to an equivalent issuance context. Early refresh does not revoke earlier credentials.

## Existing Jenkins clients

Use HTTP Basic with the exact account ID as username and either Jenkins credential as password, or use `Authorization: Bearer <token>`. Send one credential per request. CLI uses `-auth account:token` or the existing `-auth @file` form on `-http` and `-webSocket`. Use the normal remote API and build endpoints. Successful service-account credential authentication is eligible for the Jenkins API-token crumb exemption. Invalid credentials and denied permissions follow existing Jenkins endpoint error behavior.

A token's authorization is limited by the current account and applicable issuance ceiling. Account management and interactive sign-in are unavailable to this identity. Build causes identify the account and include provider, repository, branch, workflow and run ID when available for exchanged credentials. Execution authorization follows controller configuration.
