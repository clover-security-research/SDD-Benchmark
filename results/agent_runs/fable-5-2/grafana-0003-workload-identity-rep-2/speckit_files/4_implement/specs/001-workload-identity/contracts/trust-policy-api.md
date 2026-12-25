# Contract: Trust Policy Management API

Used by the Grafana UI and by automation. All routes need an authenticated Grafana identity and exist only when the `workloadIdentity` toggle is on.

`:serviceAccountId` accepts the numeric ID (as the existing service-account routes do). Every route first confirms the service account is in the caller's org, and every policy is loaded by org, service account and policy UID together; a policy of another service account or org returns `404`.

Actions: **read** = `serviceaccounts.trustpolicies:read`, **write** = `serviceaccounts.trustpolicies:write`, both on scope `serviceaccounts:id:<serviceAccountId>`.

| Method and path | Action | Purpose |
|-----------------|--------|---------|
| `GET /api/serviceaccounts/:serviceAccountId/trust-policies` | read | List policies |
| `POST /api/serviceaccounts/:serviceAccountId/trust-policies` | write | Create |
| `GET /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | read | Get one |
| `PUT /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | write | Replace (also enable / disable) |
| `DELETE /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | write | Delete |
| `POST /api/serviceaccounts/:serviceAccountId/trust-policies/check-issuer` | write | Check issuer |
| `POST /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid/check` | write | Check policy |
| `GET /api/serviceaccounts/:serviceAccountId/exchanges` | read | Exchange history |
| `GET /api/org/workload-identity` | read on `serviceaccounts:*` | Org switch state |
| `PUT /api/org/workload-identity` | write on `serviceaccounts:*` | Turn on / off for the org |

## Trust policy object

```json
{
  "uid": "ce5k2m9x1abcd",
  "name": "deploy-main",
  "enabled": true,
  "issuerKind": "github",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com/",
  "conditions": [
    { "claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code" },
    { "claim": "ref", "operator": "glob", "value": "refs/heads/*" },
    { "claim": "environment", "operator": "in", "values": ["staging", "production"] }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600,
  "jwks": null,
  "createdBy": 12,
  "created": "2026-12-25T10:00:00Z",
  "updated": "2026-12-25T10:00:00Z"
}
```

Create and replace bodies take `name`, `enabled`, `issuerKind`, `issuer`, `audience`, `conditions`, `roleMapping`, `maxLifetimeSeconds`, `jwks`. Defaults on create: `enabled` true, `audience` the instance address, `conditions` empty, `maxLifetimeSeconds` 3600. `issuerKind` is one of `github`, `gitlab`, `gitlab_self_managed`, `kubernetes`, `oidc`. `jwks` is a JWK Set object and is allowed only for `kubernetes`. Validation rules are in [data-model.md](../data-model.md).

| Status | When |
|--------|------|
| 200 / 201 | Success (`201` on create) |
| 400 | Validation failure; the message names the field and the rule. Includes the 20-policy limit ("a service account can have at most 20 trust policies"), a lifetime above the instance ceiling, and a shared-issuer policy with no identifying condition ("this issuer is shared by all of its customers; add a condition on repository, project, owner or namespace") |
| 403 | Missing action |
| 404 | Service account or policy not found in the caller's org |
| 409 | Duplicate policy name on the service account |

## Check issuer

Request:

```json
{ "issuerKind": "kubernetes", "issuer": "https://oidc.cluster.internal" }
```

Response `200` in both outcomes:

```json
{
  "reachable": true,
  "metadata": { "issuer": "https://oidc.cluster.internal", "jwks_uri": "https://oidc.cluster.internal/openid/v1/jwks" },
  "keys": [ { "kty": "RSA", "kid": "abc", "alg": "RS256", "use": "sig", "n": "...", "e": "AQAB" } ]
}
```

```json
{
  "reachable": false,
  "step": "discovery",
  "error": "unexpected status",
  "status": 403,
  "body": "<first 2 KiB of the response, as text>"
}
```

`step` is `discovery`, `issuer_mismatch` or `keys`. The fetch follows the same rules as an exchange (HTTPS only, no redirects, discovery document must name the same issuer) and does not read or fill the key cache. `metadata` is omitted for issuers with built-in key locations.

## Check policy

Request, exactly one of:

```json
{ "token": "<platform JWT>" }
```

```json
{ "exchangeId": 4211 }
```

`exchangeId` must be an entry in this service account's history.

Response:

```json
{
  "verification": { "checked": true, "valid": false, "reason": "token is expired" },
  "audience": { "expected": "https://grafana.example.com/", "actual": ["https://grafana.example.com/"], "holds": true },
  "conditions": [
    { "claim": "repository", "operator": "equals", "expected": "kestrel/observability-as-code", "actual": "kestrel/observability-as-code", "holds": true },
    { "claim": "ref", "operator": "glob", "expected": "refs/heads/*", "actual": "refs/pull/7/merge", "holds": false }
  ],
  "matches": false,
  "role": { "mapped": "Viewer", "effective": "Viewer", "error": "" }
}
```

`verification.checked` is false for history entries (their stored `verified` flag is returned as `valid`). No token is issued, no exchange is recorded, and the pasted token is neither stored nor logged.

## Exchange history

`GET /api/serviceaccounts/:serviceAccountId/exchanges` returns the newest entries, at most the configured history size (default 500), newest first.

```json
[
  {
    "id": 4211,
    "time": "2026-12-25T10:04:11Z",
    "policyUid": "ce5k2m9x1abcd",
    "policyName": "deploy-main",
    "outcome": "failure",
    "reason": "ref: expected glob \"refs/heads/*\", got \"refs/pull/7/merge\"",
    "verified": true,
    "claims": { "iss": "https://token.actions.githubusercontent.com", "sub": "repo:kestrel/observability-as-code:pull_request", "repository": "kestrel/observability-as-code", "ref": "refs/pull/7/merge" },
    "claimsTruncated": false,
    "tokenId": null,
    "role": null,
    "expiresAt": null
  }
]
```

For successes `tokenId`, `role` and `expiresAt` are set. Entries never contain a presented or issued token.

## Org switch

`GET /api/org/workload-identity` → `{ "enabled": true }`

`PUT /api/org/workload-identity` with `{ "enabled": false }` → `{ "enabled": false }`. Applies to the caller's org.

## Existing endpoints

- `GET /api/serviceaccounts/:serviceAccountId/tokens` is unchanged and does not list workload tokens.
- Deleting a service account deletes its trust policies and exchange history.
- Frontend settings gain `workloadIdentity: { enabled, maxTokenLifetimeSeconds, defaultAudience }` for the UI.
