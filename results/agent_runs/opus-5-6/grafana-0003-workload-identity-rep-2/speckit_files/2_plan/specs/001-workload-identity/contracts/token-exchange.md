# Contract: Token exchange

`POST /api/workload-identity/token` — RFC 8693. No Grafana authentication; any supplied is ignored. Returns 404 when the feature is off.

Names marked † are not defined by RFC 8693 and must be compared with PRD §8.2 (research R0).

## Request

`Content-Type: application/x-www-form-urlencoded`, at most 64 KB. Parameters are read from the body only; a parameter in the query string or given twice is an `invalid_request`.

| Parameter | Required | Value |
|---|---|---|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | The workload's OIDC token, at most 16 KB |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:jwt` or `urn:ietf:params:oauth:token-type:id_token` |
| `requested_token_type` | no | `urn:ietf:params:oauth:token-type:access_token` |
| `service_account` † | no, recommended | Service account UID |
| `expires_in` † | no | Requested lifetime in seconds, a positive integer |

`audience`, `resource`, `scope` and `actor_token` are not supported and are rejected with `invalid_request`.

## Success: `200`

`Cache-Control: no-store`

```json
{
  "access_token": "glwi_…",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "org_id": 3,
  "org_name": "Brightline",
  "service_account": "fe1xejlha91xce",
  "role": "Viewer"
}
```

`expires_in` is the smallest of the requested lifetime, policy maximum and instance maximum. `role` is `None` for a service account with no basic role.

## Failure

```json
{
  "error": "invalid_grant",
  "error_description": "Not accepted: repository = brightline/dashboards-v2. Reference: 7fKq2mX9aLd0",
  "reference_id": "7fKq2mX9aLd0",
  "rejected": [{ "claim": "repository", "value": "brightline/dashboards-v2" }]
}
```

| Status | `error` | When | Description | Reference |
|---|---|---|---|---|
| 400 | `invalid_request` | Missing, repeated, unsupported or malformed parameter | Names the parameter | no |
| 400 | `unsupported_grant_type` | Other `grant_type` | Fixed text | no |
| 400 | `invalid_grant` | Signature invalid, algorithm not allowed, or no keys for this issuer | `The token signature could not be verified.` | no |
| 400 | `invalid_grant` | Expired, not yet valid or without expiry | States only that | no |
| 400 | `invalid_grant` | Genuine token; service account unknown, disabled, or without a policy for this issuer | `No service account accepts this token.` Identical in all these cases | no |
| 400 | `invalid_grant` | No policy matched | Lists rejected claims and the caller's own values | yes |
| 400 | `invalid_request` | Matches in more than one org, or too many candidates | `Set service_account to name the service account.` | if recorded |
| 400 | `invalid_grant` | Mapped role above the service account's role | `The mapped role exceeds the service account's role.` | yes |
| 400 | `invalid_grant` | Mapping failed or returned another value | `The role mapping did not produce a valid role.` | yes |
| 400 | `invalid_grant` | Lowered role not supported by this deployment (R5) | States that | yes |
| 413 | `invalid_request` | Body too large | Fixed text | no |
| 429 | `slow_down` | Either rate limit; includes `Retry-After` | Fixed text | no |
| 503 | `temporarily_unavailable` | Issuer keys cannot be fetched, or the server is busy; includes `Retry-After` | Fixed text | no |
| 500 | `server_error` | Internal error, including failure to record a success | Fixed text | no |

**Never returned**: expected values; names or IDs of policies, service accounts or orgs; the number of policies; any part of the presented token.

A missing claim has `"value": null` and is described as `(missing)`. Audience is reported as claim `aud`. Values are cut to 256 bytes; characters outside the RFC 6749 set are escaped.

## Choosing the policy

1. With `service_account`: that account's enabled policies for the issuer. Without: all enabled policies for the issuer.
2. Exclude disabled service accounts and orgs where the feature is off.
3. Keep policies whose audience and every condition match.
4. Matches in more than one org → fail as ambiguous. This also covers a UID that exists in several orgs.
5. Otherwise most conditions wins, then latest `updated`, then lowest `id`.
