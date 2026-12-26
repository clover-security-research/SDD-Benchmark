# Contract: Token exchange endpoint

Covers FR-011 to FR-017, FR-026. Decisions: [research.md](../research.md) R8, R12, R13.

## Request

```text
POST /api/workload-identity/token
Content-Type: application/x-www-form-urlencoded
```

No cookie, session or Grafana credential is needed, and none is read. The route exists only when the feature is enabled on the instance and the `workloadIdentity` toggle is on; otherwise it answers 404 like any unknown route.

| Parameter | Required | Value |
|-----------|----------|-------|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | The platform identity token (a signed JWT). At most 16 KiB. |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:jwt` or `urn:ietf:params:oauth:token-type:id_token` |
| `service_account` | no | UID of the service account to act as. Client integrations should always send it. |
| `lifetime` | no | Requested lifetime in whole seconds, greater than zero. A value above the policy's maximum yields the policy's maximum. |

The body is limited to 64 KiB. Unknown parameters are ignored.

## Success — 200

```json
{
  "access_token": "glwi_eyJ...",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account_uid": "fe1xejlha91xce",
  "role": "Viewer"
}
```

Headers: `Cache-Control: no-store`, `Pragma: no-cache`.

## Errors

All errors are JSON with `error`, `error_description` and, when an attempt was recorded or logged, `exchange_ref`.

| HTTP | `error` | When |
|------|---------|------|
| 400 | `invalid_request` | Missing or malformed parameter, wrong grant or token type, oversized token, `lifetime` zero, negative or not a number. |
| 400 | `invalid_grant` | The token was rejected. Description follows the disclosure rules below. |
| 429 | `temporarily_unavailable` | Rate limited. `Retry-After` is set. |
| 500 | `server_error` | Unexpected failure. No detail. |

### Disclosure rules for `invalid_grant`

| Situation | Description contains | Never contains |
|-----------|---------------------|----------------|
| Not a signed JWT, unsigned, shared-secret algorithm, a Grafana-issued token, issuer that no enabled policy names, signature not verified | A generic statement that the token could not be verified | Anything about policies, service accounts or organizations; whether the issuer is known |
| Verified, but expired or not yet valid | Which of the two | The same |
| Verified, `service_account` named, and that service account has enabled policies for the token's issuer for which the token is verified | Per policy: policy name, service account name, organization ID and name, each failing check with the claim name and the value the token carried | Expected values of conditions; other policies; other service accounts |
| Verified, `service_account` named, but it does not exist, its organization has the feature off, it is disabled, or it has no enabled policy for the issuer | The same text as the next row | Whether the service account exists |
| Verified, no `service_account`, no policy accepts | That no policy accepted the token; the token's own `iss`, `aud` and `sub`; advice to send `service_account` | Policies, service accounts, organizations |
| Verified, no `service_account`, policies on more than one service account accept | That the request must name the service account | Which service accounts |

Values copied from the token into a description are cut to 256 characters and stripped of control characters.

## Behaviour

- Only enabled policies whose issuer equals the token's `iss` exactly are considered; with `service_account`, only that service account's.
- The token is verified for a policy only with that policy's key source (issuer keys, or its own pasted key set).
- Selection among accepting policies of one service account: most conditions, then most recently updated.
- Role: result of the policy's role mapping, limited to the service account's current role; without a mapping or result, the service account's role. An invalid result or evaluation error is `invalid_grant` and is recorded.
- Lifetime: the lowest of the requested lifetime, the policy's maximum and the instance ceiling.
- The same presented token can be exchanged again while it is valid.
- No issuer is contacted unless an enabled policy names it.

## Recording

| Attempt | History row | Server log | Metric |
|---------|-------------|-----------|--------|
| Success | yes | yes | yes |
| Verified token rejected by policies of a named service account | yes (within the write budget) | yes | yes |
| Verified token, no service account named, rejected or ambiguous | no | yes | yes |
| Unverified token, malformed request, rate limited | no | yes | yes |

Neither the presented token nor the issued token is written to the history or the log.

## Rate limits

- Before verification: per client address, plus a process-wide ceiling.
- After verification: per issuer and subject, default 600 per minute.
