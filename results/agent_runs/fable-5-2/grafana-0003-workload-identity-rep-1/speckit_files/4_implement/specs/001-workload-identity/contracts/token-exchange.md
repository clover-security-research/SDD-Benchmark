# Contract: Token Exchange Endpoint

**Feature**: `001-workload-identity` | Requirements: FR-023 – FR-033 | Research: [R6–R9](../research.md)

This is the contract the client integrations in other repositories build on (GitHub Action, GitLab component, Terraform provider, `grafanactl`, Operator, Alloy).

## Request

```
POST /api/workload-identity/token
Content-Type: application/x-www-form-urlencoded
```

No Grafana session, cookie or `Authorization` header is required or used. The route is registered without sign-in middleware. It exists only when the feature is on for the instance; otherwise `404`.

| Parameter | Required | Value |
|---|---|---|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | the platform identity token (compact JWS) |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:id_token` |
| `service_account` | no | UID of the service account the workload expects to act as |
| `requested_lifetime` | no | positive integer, seconds |

Rules:

- Parameters are read from the body only. A request carrying any of these parameters in the query string is `invalid_request`, so tokens do not end up in access logs.
- Body limit 64 KiB. A parameter given more than once is `invalid_request`.
- Other `Content-Type` values are `invalid_request`.

## Success — `200 OK`

```
Cache-Control: no-store
Pragma: no-cache
Content-Type: application/json
```

```json
{
  "access_token": "glwi_eyJhbGciOiJFUzI1NiIs...",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account": "ce8k2m9xq1b0ga",
  "role": "Viewer"
}
```

- `expires_in` = `min(policy maximum, requested_lifetime, instance maximum)`.
- `role` is the role the token carries: the service account's role, or the role mapping's result capped at the service account's role.
- The same platform token may be exchanged again while it is valid.

## Errors

All error bodies use the standard token-exchange shape and are also `no-store`:

```json
{ "error": "invalid_grant", "error_description": "…" }
```

| Status | `error` | When |
|---|---|---|
| `400` | `invalid_request` | missing/duplicate/malformed parameter; parameters in query; `requested_lifetime` ≤ 0 or not an integer; wrong `subject_token_type`; wrong content type; body too large |
| `400` | `unsupported_grant_type` | `grant_type` is anything else |
| `400` | `invalid_grant` | every failure to turn the presented token into a workload token (below) |
| `429` | `rate_limited` | rate limit reached; `Retry-After: <seconds>` header set |
| `404` | — | feature off for the instance |
| `500` | `server_error` | internal failure; description is generic and carries a reference identifier only |

Feature off for the service account's **org** is an `invalid_grant` (the org is only known after policy evaluation, and a distinct status would reveal the org's setting).

### `invalid_grant` descriptions

Written for a pipeline author reading a job log. What may appear depends on what the caller has proved.

**Level 1 — token not verified.** One fixed sentence. Nothing about any policy, service account or org.

| Case | Description |
|---|---|
| Unknown issuer, no enabled policy for the issuer, signature mismatch, unknown key, unsupported algorithm, not a JWT | `The identity token's signature could not be verified.` (identical body in every one of these cases) |
| Expired | `The identity token has expired.` |
| Not yet valid | `The identity token is not yet valid.` |
| No `exp` | `The identity token has no expiry.` |
| Issuer keys unavailable (only when an enabled policy names the issuer) | `The identity token's issuer could not be reached to verify the signature. Try again later.` |

**Level 2 — verified, and either no `service_account` was sent or the named one did not pass the gate.** Echoes only what the token itself says:

```
No trust policy matched this identity token.
  issuer:   "https://token.actions.githubusercontent.com"
  audience: "https://grafana.example.com"
  subject:  "repo:brightline/dashboards-v2:ref:refs/heads/main"
  repository: "brightline/dashboards-v2"
  ref: "refs/heads/main"
Send the service_account parameter for more detail, or give reference 9f2c1e7a4b to the service account's manager.
```

Variants: `Several service accounts trust this identity token. Send the service_account parameter to choose one.` When a service account was named but the gate was not passed, the first line is `No trust policy of the requested service account matched this identity token.`; the wording is the same whether the service account does not exist, is disabled, has the feature turned off for its org, or has no policy with this issuer and audience.

**Level 3 — verified, `service_account` named, and the gate passed.** The gate: the service account exists, is enabled, and the token's issuer and audience equal those of at least one of its enabled policies.

```
policy "deploy-main" (service account ci-dashboards, org 3 "Platform"):
  repository: expected "brightline/dashboards", got "brightline/dashboards-v2"
Reference 9f2c1e7a4b.
```

- Listed: enabled policies of the named service account with the token's issuer.
- For a policy whose audience matched: every failed condition (`expected`/`got`), and for role mapping `role mapping produced no role` (FR-012).
- For a same-issuer policy whose audience did not match: `audience: expected "…", got "…"` only; its conditions and role mapping are not shown.
- An absent claim is shown as `got nothing`; a non-text claim as `got a non-text value`.

All token-derived values are quoted, have control characters escaped, and are truncated to 128 characters.

## Processing order

1. Feature gate (instance) → `404`.
2. Parse and validate parameters → `invalid_request` / `unsupported_grant_type`.
3. Unverified-request limiter for the client address: if exhausted → `429`.
4. Read `iss`, `kid`, `alg` from the unverified token. No other unverified value is used, now or later.
5. If no enabled policy names the issuer → level 1 (no outbound request is made). Charge the unverified limiter.
6. Verify the signature against the issuer's cached keys (refreshing under the 30 s rule) and against pasted key sets of enabled policies with that issuer; check `exp`/`nbf`/`iat` with 60 s leeway. Failure → level 1; charge the unverified limiter.
7. Verified limiter for `(iss, sub)`: if exhausted → `429` (logged; no history row).
8. Load candidate policies from the database: the named service account's enabled policies, or all enabled policies for the issuer. Drop policies that fail the shared-issuer pinning rule, belong to an external service account, or whose org has the feature off. A token verified only by a pasted key set is a candidate for that policy alone.
9. Evaluate audience and conditions; choose the service account (one → use it, several → fail) and the policy (most conditions, then most recently updated).
10. Check the service account is enabled; evaluate role mapping; cap the role; compute the lifetime.
11. Sign the workload token, write the history row, count metrics, log.
12. On any failure after step 6: build the description at the right level, write history rows as allowed (research R10), log with the reference identifier.

## Rate limits

| Limit | Key | Default | Counted when |
|---|---|---|---|
| Verified exchanges | issuer + subject | `exchange_rate_limit` (600/min) | signature verified |
| Unverifiable requests | client address | 60/min | verification failed |

A flood of forged tokens naming a real pipeline's subject consumes only the sender's own unverified budget.
