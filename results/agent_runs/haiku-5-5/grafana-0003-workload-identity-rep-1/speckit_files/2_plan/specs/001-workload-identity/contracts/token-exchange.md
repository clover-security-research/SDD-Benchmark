# Contract: Token exchange

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

This is the public contract that pipelines call. It is unauthenticated: the identity token is the credential.

## Endpoint

`POST /api/workload-identity/token`

- Request content type: `application/x-www-form-urlencoded`
- Requires the feature toggle `workloadIdentity` and the organization switch (FR-027).
- No session, cookie, or API key is accepted or required.

## Request fields (RFC 8693)

| Field | Required | Value |
|---|---|---|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | The platform identity token (JWT) |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:jwt` |
| `service_account` | no | Service account UID; limits evaluation to that account (FR-009, spec edge case) |
| `expires_in` | no | Requested lifetime in seconds; capped at the policy maximum, never refused for length; shorter values honored |

## Success response: `200 OK`

```json
{
  "access_token": "glwi_<jwt>",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account_uid": "<uid>",
  "role": "Editor"
}
```

- `access_token` always starts with `glwi_` (FR-011).
- `expires_in` is the actual lifetime issued, after capping (spec edge case).

## Failure response: `400 Bad Request` (invalid grant)

```json
{
  "error": "invalid_grant",
  "error_description": "trust policy \"ci-main\" on service account \"ci-dashboards\" (org 2 \"acme\"): repository: expected \"acme/observability\", got \"acme/observability-v2\""
}
```

Required content of `error_description` (FR-012, SC-003):
- Names the policy, service account, organization ID and name.
- Lists each failed condition with expected and actual values.
- Signature failures say the signature check failed; time failures say the time check failed and do not list
  conditions as the reason.
- No enabled policy for the issuer: "no enabled trust policy exists for this issuer on this instance".
- Disabled policy: the description names the policy as disabled.
- Issuer keys not fetchable: says the issuer's keys could not be fetched; includes the HTTP status and response
  body when one was received (FR-017).
- Pasted key set cannot verify: says the token's key ID is not in the pasted key set.
- Role mapping returned a value other than Viewer, Editor, Admin: names the mapping and the value returned.

## Rate limit: `429 Too Many Requests`

Returned when more than 600 exchanges per minute for the same issuer and subject (FR-034). Includes a
`Retry-After` header in seconds. Other subjects are not affected.

## Other failures

- Feature toggle off or organization switch off: `404`-style refusal with `invalid_grant` wording; no token issued.
- Caller names a service account that does not own a matching policy: `invalid_grant` naming that service account.

## Using the issued token

Sent as `Authorization: Bearer glwi_<jwt>` to any route that accepts service-account tokens (FR-018). A request
naming a different organization is refused (FR-019). Requests are logged with the attribution claims (FR-021).
