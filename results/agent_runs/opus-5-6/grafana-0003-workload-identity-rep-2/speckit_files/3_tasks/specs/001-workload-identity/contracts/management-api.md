# Contract: Management API

Paths are to be compared with the PRD (research R0). When the feature is off, every route except `GET /api/org/workload-identity` returns 404. `:serviceAccountId` is an ID or UID.

**Permissions**, scoped to `serviceaccounts:id:<id>`: **R** = `serviceaccounts.trustpolicies:read`, **W** = `serviceaccounts.trustpolicies:write`.

| Method and path | Needs | Purpose |
|---|---|---|
| `GET /api/serviceaccounts/:serviceAccountId/trust-policies` | R | List |
| `POST …/trust-policies` | W | Create → `201` |
| `GET …/trust-policies/:policyUid` | R | Get |
| `PUT …/trust-policies/:policyUid` | W | Replace, including `enabled` |
| `DELETE …/trust-policies/:policyUid` | W | Delete → `200` |
| `POST …/trust-policies/:policyUid/check` | W | Check policy |
| `POST …/trust-policies/check-issuer` | W | Check issuer |
| `GET …/exchanges` | R | History |
| `GET /api/org/workload-identity` | signed in | Availability and org setting |
| `PUT /api/org/workload-identity` | org Admin role | Set the org setting |

A policy UID belonging to another service account or org returns `404`. Errors use Grafana's `errutil` format with message IDs `workload-identity.*`.

## Trust policy

```json
{
  "uid": "dekq1x0abc",
  "name": "main branch",
  "enabled": true,
  "issuerKind": "github_actions",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com",
  "conditions": [
    { "claim": "repository", "operator": "equals", "values": ["kestrel/observability-as-code"] }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxTTLSeconds": 3600,
  "jwks": null,
  "matchesAllWorkloads": false,
  "createdBy": "lena",
  "created": "2026-12-25T10:00:00Z",
  "updated": "2026-12-25T10:00:00Z"
}
```

- Read-only: `uid`, `matchesAllWorkloads`, `createdBy`, `created`, `updated`.
- Create and replace also accept `allowAllWorkloads: true`, required whenever `conditions` is empty and allowed only for `gitlab_self_managed` and `kubernetes`.
- Invalid input returns `400` with the field and reason. Reaching 20 policies returns `400`, as does an external service account.
- Disabling cuts off issued tokens. Other edits do not.

## Check policy

Request: exactly one of `{ "token": "…" }` or `{ "exchangeId": 123 }`. The entry must belong to the same service account.

```json
{
  "matched": false,
  "signature": "valid",
  "expiry": "valid",
  "checks": [
    { "name": "issuer", "expected": ["https://…"], "actual": "https://…", "passed": true },
    { "name": "repository", "operator": "equals", "expected": ["a/b"], "actual": "a/c", "passed": false }
  ],
  "role": null,
  "roleError": null
}
```

`signature` and `expiry` are `valid`, `invalid` or `not_checked` (always the last for a history entry). If a pasted token's signature is invalid, no conditions are evaluated. No token is issued and nothing is stored. A disabled policy can be checked.

## Check issuer

Request: `{ "issuer": "https://…" }`. Always `200` when the check ran; `429` above 10 per minute per user.

```json
{ "ok": true, "issuer": "https://…", "jwksUri": "https://…/keys", "keys": [{ "kid": "abc", "type": "RSA", "alg": "RS256" }] }
```

```json
{ "ok": false, "category": "http_error", "httpStatus": 503 }
```

`category`: `private_address`, `blocked_address`, `dns`, `connection`, `tls`, `timeout`, `too_many_redirects`, `http_error`, `too_large`, `invalid_document`, `issuer_mismatch`, `no_usable_keys`. Response content is never returned. `private_address` tells the user that the instance operator must permit the destination.

## Exchange history

Query: `outcome`, `referenceId`, `limit` (default 50, at most 100), `before` (entry ID).

```json
{
  "items": [{
    "id": 123, "referenceId": "7fKq2mX9aLd0", "time": "2026-12-25T10:00:00Z",
    "policyUid": "dekq1x0abc", "policyName": "main branch",
    "outcome": "failure", "reason": "claims_rejected",
    "checks": [{ "name": "repository", "operator": "equals", "expected": ["a/b"], "actual": "a/c", "passed": false }],
    "claims": { "iss": "https://…", "sub": "repo:a/c:ref:refs/heads/main" },
    "tokenId": null, "role": null, "tokenExpires": null
  }],
  "nextBefore": 122
}
```

## Org setting

`GET` → `{ "available": true, "enabled": true, "roleMappingSupported": true, "maxTokenLifetimeSeconds": 43200, "defaultAudience": "https://…" }`. When the feature is off, only `available: false` is returned.

`PUT` body: `{ "enabled": false }`. Turning it off cuts off every workload token in the org.
