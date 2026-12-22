# Contract: Trust Policy Management HTTP API

**Consumers**: Grafana UI (`public/app/features/serviceaccounts/workloadIdentity/`), Terraform provider, API users.
**Requirements**: FR-001 – FR-009, FR-026 – FR-030, FR-032, FR-033.

All routes are registered by `pkg/services/workloadidentity/api` only when the feature toggle and `[workload_identity] enabled` are on (otherwise they return `404`). `:serviceAccountId` accepts the numeric ID or the UID, resolved by the existing `serviceaccounts.MiddlewareServiceAccountUIDResolver`. Every route is limited to the caller's current org. Errors use Grafana's `errutil` JSON shape: `{"message": "...", "messageId": "workloadidentity.<id>", "statusCode": n}`.

## Permissions

| Action | Scope | Default holders |
|---|---|---|
| `serviceaccounts.trustpolicies:read` | `serviceaccounts:id:<id>` | managed **Edit** and **Admin** on the service account; `fixed:serviceaccounts:reader` / `:writer` (org Admin) |
| `serviceaccounts.trustpolicies:write` | `serviceaccounts:id:<id>` | managed **Admin** on the service account; `fixed:serviceaccounts:writer` (org Admin) |
| `serviceaccounts.workloadidentity.settings:read` | — | org Admin (`fixed:serviceaccounts.workloadidentity:writer`), also included in `fixed:serviceaccounts:reader` |
| `serviceaccounts.workloadidentity.settings:write` | — | org Admin (`fixed:serviceaccounts.workloadidentity:writer`) |

## Routes

| Method & path | Permission | Purpose |
|---|---|---|
| `GET /api/serviceaccounts/:serviceAccountId/trust-policies` | `trustpolicies:read` | list (≤ 20) |
| `POST /api/serviceaccounts/:serviceAccountId/trust-policies` | `trustpolicies:write` | create |
| `GET /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | `trustpolicies:read` | get |
| `PUT /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | `trustpolicies:write` | replace |
| `PATCH /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | `trustpolicies:write` | `{"enabled": bool}` only |
| `DELETE /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | `trustpolicies:write` | delete |
| `POST /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid/check` | `trustpolicies:write` | Check policy |
| `POST /api/serviceaccounts/:serviceAccountId/trust-policies/check-issuer` | `trustpolicies:write` | Check issuer |
| `GET /api/serviceaccounts/:serviceAccountId/exchanges?limit=&before=` | `trustpolicies:read` | exchange history (newest first) |
| `GET /api/serviceaccounts/:serviceAccountId/exchanges/:refId` | `trustpolicies:read` | one record |
| `GET /api/serviceaccounts/workload-identity/settings` | `workloadidentity.settings:read` | org switch |
| `PUT /api/serviceaccounts/workload-identity/settings` | `workloadidentity.settings:write` | `{"enabled": bool}` |

Static segments (`workload-identity`) are registered before the `:serviceAccountId` routes, in the same way as the existing `/api/serviceaccounts/search`.

## TrustPolicy resource

```json
{
  "uid": "p_kx81ma",
  "name": "observability-as-code main+PR",
  "enabled": true,
  "issuerKind": "github_actions",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.kestrel.example",
  "conditions": [
    { "claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code" }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600,
  "jwks": null,
  "createdBy": { "id": 7, "login": "lena" },
  "created": "2026-12-12T09:00:00Z",
  "updated": "2026-12-12T09:00:00Z"
}
```

**Create/replace body**: the same fields, without `uid`/`created*`/`updated`, plus `"acknowledgeUnrestricted": bool` (required to be `true` when `conditions` is empty). `issuer` is ignored for `github_actions`/`gitlab_com` (it is fixed). `audience` defaults to the instance root URL.

**Validation errors** (`400`): `workloadidentity.invalid-issuer`, `.reserved-issuer` (FR-009), `.owner-pin-required` (FR-008; the message names the accepted claims), `.unrestricted-not-acknowledged`, `.unrestricted-not-allowed`, `.invalid-condition`, `.invalid-role-mapping` (includes the JMESPath parse error), `.invalid-lifetime` (includes the instance maximum), `.invalid-jwks`, `.jwks-not-allowed`, `.name-taken`. **Limit** (`409`): `workloadidentity.policy-limit` (20). **Not found** (`404`): `workloadidentity.policy-not-found`.

## Check policy — `POST …/trust-policies/:policyUid/check`

Request, with exactly one of these:

```json
{ "token": "<pasted OIDC JWT>" }
{ "exchangeRefId": "wix_7J3K2M9Q4ZB6XW1T" }
```

Response `200`:

```json
{
  "signature": { "checked": true, "passed": true, "detail": "ES256 key kid=…" },
  "time":      { "checked": true, "passed": false, "detail": "expired 2026-12-12T10:01:07Z" },
  "issuer":    { "passed": true, "expected": "https://token.actions.githubusercontent.com", "actual": "https://token.actions.githubusercontent.com" },
  "audience":  { "passed": true, "expected": "https://grafana.kestrel.example", "actual": ["https://grafana.kestrel.example"] },
  "conditions": [
    { "claim": "repository", "operator": "equals", "expected": "kestrel/observability-as-code", "actual": "brightline/dashboards-v2", "passed": false, "reason": "mismatch" }
  ],
  "role": { "mapped": "Admin", "serviceAccountRole": "Editor", "granted": "Editor" },
  "wouldMatch": false
}
```

- For `exchangeRefId`, `signature` and `time` are `{"checked": false}`. The recorded verified claims are evaluated against the policy's **current** configuration (US6-6).
- The pasted token is never stored or logged, and no token is issued (FR-029). Signature verification uses the same key sources as the exchange (it may trigger a cached JWKS fetch).
- Rate limit: 60 per minute per user → `429`.

## Check issuer — `POST …/trust-policies/check-issuer`

Request: `{ "issuer": "https://oidc.eks.eu-north-1.amazonaws.com/id/ABC" }`, or `{ "policyUid": "p_…" }` to check a saved policy's issuer.

Response `200` (also returned when the check fails; the result is in the body):

```json
{
  "discovery": { "ok": true, "url": "https://…/.well-known/openid-configuration", "httpStatus": 200, "issuer": "https://…/id/ABC", "jwksUri": "https://…/keys" },
  "jwks":      { "ok": false, "httpStatus": 0, "error": "tls_error", "message": "TLS handshake failed" },
  "keys": []
}
```

On success, `keys` is `[{ "kid": "…", "alg": "RS256", "kty": "RSA" }]`. `error` is one of the classified values in [research.md R5](../research.md#r5-outbound-http-restrictions-fr-011a-fr-028). The response **never** contains remote bodies or headers (FR-028). Rate limit: 10 per minute per user.

## Exchange history — `GET …/exchanges`

Query: `limit` (1–100, default 50) and `before` (RFC 3339 cursor).

```json
{
  "items": [
    {
      "refId": "wix_7J3K2M9Q4ZB6XW1T",
      "created": "2026-12-12T10:02:11Z",
      "outcome": "no_match",
      "reason": "condition failed",
      "policy": { "uid": "p_kx81ma", "name": "observability-as-code main+PR" },
      "issuer": "https://token.actions.githubusercontent.com",
      "subject": "repo:brightline/dashboards-v2:ref:refs/heads/main",
      "checks": [ { "policyUid": "p_kx81ma", "audience": { "...": "..." }, "conditions": [ { "...": "..." } ] } ],
      "claims": { "repository": "brightline/dashboards-v2", "ref": "refs/heads/main", "...": "..." },
      "token": null
    }
  ],
  "next": "2026-12-12T10:02:10Z"
}
```

Successful items include `"token": { "id": "wit_…", "role": "Viewer", "expiresAt": "…" }`. The raw OIDC token is never present (FR-030).

## Unchanged

`GET /api/serviceaccounts/:id/tokens` keeps returning only `glsa_` tokens from `api_key`. Workload tokens are never listed there (FR-032).
