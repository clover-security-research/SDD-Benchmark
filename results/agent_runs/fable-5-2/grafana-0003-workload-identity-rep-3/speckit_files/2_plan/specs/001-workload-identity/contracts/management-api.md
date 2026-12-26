# Contract: Management API

Covers FR-001 to FR-010, FR-021, FR-022, FR-026 to FR-028, FR-031 to FR-033. Decisions: [research.md](../research.md) R9 to R11, R13, R14.

All routes need a signed-in caller and exist only when the feature is enabled on the instance and the toggle is on (otherwise 404). When Workload Identity is off for an organization, exchanges for it fail, but these management routes stay available so that policies can be reviewed and prepared.

Any outbound fetch these routes cause (Check issuer, and signature verification in Check policy) goes through the same destination restrictions as the exchange.

`:serviceAccountId` is resolved inside the caller's organization exactly as the existing service-account routes resolve it. The owning service account and organization of a policy are always taken from the URL and the stored row, never from the body. A policy UID that exists under another service account or organization answers 404.

Read = `serviceaccounts.trustpolicies:read`, write = `serviceaccounts.trustpolicies:write`, both with scope `serviceaccounts:id:<id>`.

## Trust policies

| Method and path | Permission | Result |
|-----------------|-----------|--------|
| `GET /api/serviceaccounts/:serviceAccountId/trust-policies` | read | 200, list of policies |
| `POST /api/serviceaccounts/:serviceAccountId/trust-policies` | write | 201, the policy |
| `GET /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | read | 200, the policy |
| `PUT /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | write | 200, the policy |
| `DELETE /api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | write | 204 |

### Policy object

```json
{
  "uid": "ce3k2…",
  "name": "kestrel deploy",
  "enabled": true,
  "issuerKind": "github_actions",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com/",
  "conditions": [
    { "claim": "repository", "operator": "equals", "value": "kestrel/infra" },
    { "claim": "ref", "operator": "in", "values": ["refs/heads/main"] }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxTtlSeconds": 3600,
  "jwks": null,
  "hasJwks": false,
  "createdBy": "lena",
  "created": "2026-12-26T10:00:00Z",
  "updated": "2026-12-26T10:00:00Z"
}
```

`uid`, `createdBy`, `created`, `updated` and `hasJwks` are read-only. Enabling and disabling is a `PUT` with `enabled` changed.

### Errors

| HTTP | When |
|------|------|
| 400 | Validation failed: empty name or audience; issuer not `https` or equal to the instance URL; unknown operator; value or list over its limit; pattern or role mapping does not compile; lifetime outside 1 second to the instance ceiling; pasted key set invalid, over its limits, containing private key material, on a shared public issuer or on a kind other than Kubernetes; shared public issuer without an ownership condition (the message explains why); 21st policy (the message names the limit of 20); externally managed service account |
| 403 | Caller lacks the permission on this service account |
| 404 | Service account not in the caller's organization; policy not under this service account |
| 409 | Name already used on this service account |

## Check issuer

`POST /api/serviceaccounts/:serviceAccountId/trust-policies/check-issuer` — write.

Request: `{ "issuerKind": "...", "issuer": "https://..." }`

Success, 200:

```json
{
  "ok": true,
  "metadata": { "issuer": "https://…", "jwksUri": "https://…", "algorithms": ["RS256"] },
  "keys": [ { "kid": "…", "kty": "RSA", "alg": "RS256", "use": "sig" } ],
  "issuerMatches": true
}
```

Failure, 200:

```json
{ "ok": false, "failure": "http_status", "httpStatus": 404 }
```

`failure` is one of `dns`, `connect`, `tls`, `http_status`, `invalid_metadata`, `invalid_keys`, `issuer_mismatch`, `not_permitted`, `timeout`, `too_large`, `redirect`. No part of any response body is returned for a failure. For `issuer_mismatch` the issuer named by the document is returned, since the document was valid discovery metadata; `issuerMatches` false with `ok` true is used when only spelling such as a trailing slash differs, so the editor can warn. For `not_permitted` no request was sent.

## Check policy

`POST /api/serviceaccounts/:serviceAccountId/trust-policies/check-policy` — write.

Request: a policy (`policyUid` of a saved policy, or `policy` with an unsaved draft) and a source (`token` pasted by the manager, or `exchangeUid` of a history entry of this service account).

```json
{
  "issuer":   { "met": true,  "expected": "https://…", "actual": "https://…" },
  "audience": { "met": true,  "expected": "https://grafana.example.com/", "actual": ["https://grafana.example.com/"] },
  "signature": "verified",
  "conditions": [
    { "claim": "repository", "operator": "equals", "expected": "kestrel/infra", "actual": "kestrel/other", "met": false }
  ],
  "accepted": false,
  "role": null,
  "roleError": null
}
```

- `signature` is `verified`, `not_verified` or `not_checked` (history entries carry claims only).
- When all checks are met, `role` is the role a token would carry (mapping result limited to the service account's role).
- No token is issued, no history row is written, and a pasted token is neither stored nor logged.
- A pasted token is evaluated only against the policy in the request.

## Exchange history

`GET /api/serviceaccounts/:serviceAccountId/exchanges` — read. Optional `outcome=success|failure`, `limit` (at most 500).

```json
{
  "items": [
    {
      "uid": "de8…",
      "time": "2026-12-26T10:05:00Z",
      "policyUid": "ce3k2…",
      "policyName": "kestrel deploy",
      "outcome": "failure",
      "reason": "condition_failed",
      "detail": [ { "policyUid": "ce3k2…", "checks": [ { "claim": "repository", "operator": "equals", "expected": "kestrel/infra", "actual": "kestrel/other", "met": false } ] } ],
      "claims": { "iss": "https://…", "sub": "repo:kestrel/other:ref:refs/heads/main" },
      "tokenId": null,
      "tokenRole": null,
      "tokenExpires": null
    }
  ]
}
```

No field contains the presented token or the issued token.

## Organization setting

| Method and path | Permission | Result |
|-----------------|-----------|--------|
| `GET /api/org/workload-identity` | `serviceaccounts:read` | `{ "enabled": true, "defaultAudience": "https://grafana.example.com/", "maxTtlSecondsCeiling": 43200, "maxPoliciesPerServiceAccount": 20 }` |
| `PUT /api/org/workload-identity` | `serviceaccounts.workloadidentity:write` | Body `{ "enabled": false }`; 200 |

The setting applies to the caller's current organization only.

## Service-account responses

Existing service-account responses include the two new actions in `accessControl` so the UI can show or hide the editor. The *Tokens* list is unchanged.
