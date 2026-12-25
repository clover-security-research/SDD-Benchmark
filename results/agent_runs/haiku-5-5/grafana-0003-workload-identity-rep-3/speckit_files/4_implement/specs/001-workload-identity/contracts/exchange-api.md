# Contract: Workload Identity Token Exchange

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Decisions**: [research.md](../research.md) (Decisions 1, 8)

This is the public endpoint that turns a platform identity token into a short-lived Grafana access token. It is unauthenticated: the identity token is the only credential (FR-009).

## Endpoint

```text
POST /api/workload-identity/token
Content-Type: application/x-www-form-urlencoded
```

The endpoint is available only when the `workloadIdentity` feature toggle is on and the instance has `[auth.workload_identity] enabled = true`. Otherwise it returns `404`.

## Request

Form fields follow RFC 8693 token exchange.

| Field | Required | Value |
|---|---|---|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | The platform identity token (JWT). Never logged. |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:jwt` |
| `service_account_uid` | no | Limits consideration to this service account's policies (FR-011) |
| `lifetime` | no | Requested lifetime in seconds. Capped at the policy maximum. Shorter values are honored (edge case). |

Request limits:
- `subject_token` larger than 16 KiB is refused with `invalid_request`.
- Body larger than 32 KiB is refused with `invalid_request`.

## Success response

HTTP `200`, `Content-Type: application/json`.

```json
{
  "access_token": "glwi_<jws>",
  "token_type": "Bearer",
  "expires_in": 3600,
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "service_account_uid": "<uid>",
  "role": "Viewer"
}
```

- `access_token` starts with `glwi_` so secret scanners recognize it (FR-013).
- `expires_in` is the lifetime in seconds (FR-013).
- `service_account_uid` and `role` are the identifier and role the token carries (FR-013).

## Failure responses

Errors use the RFC 6749 shape. The `error` value is `invalid_grant` for every condition described in FR-014, unless noted below.

```json
{
  "error": "invalid_grant",
  "error_description": "<human-readable text for the pipeline author>"
}
```

| Case | HTTP | `error` | `error_description` content |
|---|---|---|---|
| Policy conditions do not hold (FR-020) | 400 | `invalid_grant` | For each enabled policy considered: policy name, service account name, organization ID and name, and each failed check with expected and actual values. Example: `policy "deploy-dashboards" (service account "ci-deployer", org 1 "Main Org."): repository: expected "brightline/dashboards", got "brightline/dashboards-v2"`. |
| Signature or time check failed (FR-021) | 400 | `invalid_grant` | Names the failed check (`signature`, `expired`, `not yet valid`). Does not list condition mismatches. |
| Audience mismatch (edge case) | 400 | `invalid_grant` | Lists `audience` as the failed check. |
| No enabled policy for the issuer (FR-022) | 400 | `invalid_grant` | States that no enabled trust policy for that issuer exists on this instance. Does not name other service accounts or organizations. |
| Issuer unreachable or error (edge case) | 400 | `invalid_grant` | States that the issuer could not be reached and includes the HTTP status. No token is issued. |
| Policy disabled (User Story 4) | 400 | `invalid_grant` | States that the policy is disabled. |
| Service account disabled or deleted (FR-029) | 400 | `invalid_grant` | States that the service account is disabled or not found. |
| Organization switch off (FR-039) | 400 | `invalid_grant` | States that Workload Identity is turned off for the organization. |
| Unknown role from mapping (edge case) | 400 | `invalid_grant` | States the mapping returned an unknown role. |
| Rate limit exceeded (FR-015) | 429 | `rate_limited` | Says when to retry. Also sets `Retry-After` in seconds. |
| Malformed request | 400 | `invalid_request` | Names the missing or invalid field. |
| Internal error | 500 | `server_error` | Generic text. Details are logged on the server only. |

Failure descriptions never contain the identity token, the access token, or any secret (FR-023). They are recorded in the exchange history (FR-031).

## Server-side behavior

- Every exchange, successful or failed, writes one exchange record and one server log line (FR-031, FR-041).
- Successful exchanges and policy changes are written to the audit log on Enterprise (FR-041).
- Metrics: exchange count by `outcome` and `issuer_type`, exchange duration, issuer fetch errors by `issuer_type`, tokens issued by `role` (FR-043).

## Examples

Successful exchange (GitHub Actions, using the workflow's identity token):

```text
POST /api/workload-identity/token
grant_type=urn:ietf:params:oauth:grant-type:token-exchange&subject_token=<jwt>&subject_token_type=urn:ietf:params:oauth:token-type:jwt
```

Exchange limited to one service account, with a 10-minute lifetime:

```text
POST /api/workload-identity/token
grant_type=urn:ietf:params:oauth:grant-type:token-exchange&subject_token=<jwt>&subject_token_type=urn:ietf:params:oauth:token-type:jwt&service_account_uid=<uid>&lifetime=600
```

## Using the access token

```text
Authorization: Bearer glwi_<jws>
```

Accepted on every API route that accepts service-account tokens (FR-024). Requests act as the service account with the role the token carries. A token from organization A used with organization B's `X-Grafana-Org-Id` header is refused (FR-025, edge case). Requests made with the token carry the attribution claims in the request log (FR-042).
