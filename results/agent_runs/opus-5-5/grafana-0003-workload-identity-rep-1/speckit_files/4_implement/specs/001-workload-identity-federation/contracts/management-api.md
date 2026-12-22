# Contract: Management REST API

All routes require a signed-in Grafana identity, operate in the caller's current org, return `404` when the feature is off (toggle or instance setting), and use the standard Grafana error body (`{"message": "...", "messageId": "...", "statusCode": N}`). `:sa` accepts the SA numeric ID or UID (existing `MiddlewareServiceAccountUIDResolver`). Swagger annotations are added so `make swagger-gen` publishes them under tag `workload_identity`.

Permission shorthand (research R-3):

- **READ** = `serviceaccounts:read` on `serviceaccounts:id:<id>`
- **MANAGE** = `serviceaccounts:write` **and** `serviceaccounts.permissions:write` on `serviceaccounts:id:<id>`

## Trust policies

| Method & path | Perm | Body → Response |
|---------------|------|-----------------|
| `GET /api/serviceaccounts/:sa/workload-identity/policies` | READ | → `200 {"policies": [TrustPolicy]}` |
| `POST /api/serviceaccounts/:sa/workload-identity/policies` | MANAGE | `TrustPolicyInput` → `201 {"policy": TrustPolicy, "warnings": [Warning]}`; `400` validation; `409` name taken / 20-policy limit |
| `GET /api/serviceaccounts/:sa/workload-identity/policies/:uid` | READ | → `200 TrustPolicy` |
| `PUT /api/serviceaccounts/:sa/workload-identity/policies/:uid` | MANAGE | `TrustPolicyInput` → `200 {"policy", "warnings"}` |
| `PATCH /api/serviceaccounts/:sa/workload-identity/policies/:uid` | MANAGE | `{"enabled": bool}` → `200 TrustPolicy` |
| `DELETE /api/serviceaccounts/:sa/workload-identity/policies/:uid` | MANAGE | → `200 {"message": "Trust policy deleted"}` |
| `GET /api/workload-identity/presets` | signed in (feature on) | → `200 [{"kind", "issuer", "suggestedConditions": [...], "scopingClaims": [...], "requiresScoping": bool}]` |

`TrustPolicyInput`:

```json
{
  "name": "observability-as-code main",
  "enabled": true,
  "issuerKind": "github_actions",
  "issuer": "https://token.actions.githubusercontent.com",
  "keySet": null,
  "audience": "https://grafana.example.com/",
  "conditions": [
    { "claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code" },
    { "claim": "ref", "operator": "in", "value": ["refs/heads/main", "refs/heads/release"] }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600
}
```

`TrustPolicy` = input fields + `uid`, `serviceAccountId`, `createdBy`, `updatedBy`, `created`, `updated`, `preview` (human-readable string of what the conditions accept, FR-006). `keySet` is returned as key summaries (`[{kid, alg, kty}]`) rather than the raw JWKS.

`Warning`: `{"code": "no_conditions" | "role_exceeds_service_account" | "unscoped_shared_issuer_like", "message": "..."}`

Validation error example (`400`): `{"message": "GitHub Actions policies must pin a repository or owner", "messageId": "workload-identity.policy.scoping-required"}`.

## Exchange history

| Method & path | Perm | Response |
|---------------|------|----------|
| `GET /api/serviceaccounts/:sa/workload-identity/exchanges?outcome=&policy=&exchangeId=&perpage=50&page=1` | READ | `200 {"totalCount", "page", "perPage", "exchanges": [ExchangeRecordSummary]}` newest first |
| `GET /api/serviceaccounts/:sa/workload-identity/exchanges/:exchangeId` | READ | `200 ExchangeRecord` (full details incl. per-policy checks with expected/actual values, token header/claims) |
| `GET /api/workload-identity/exchanges/:exchangeId` | READ on the owning SA(s) | `200 {"records": [ExchangeRecordSummary]}` — lookup by reference across SAs the caller can read in the current org; `404` if none visible |

`ExchangeRecord`:

```json
{
  "exchangeId": "wix_01JF...",
  "created": "2026-12-12T10:00:00Z",
  "outcome": "failure",
  "failureCategory": "no_matching_policy",
  "policyUid": null,
  "candidates": [
    {
      "policyUid": "abc", "policyName": "observability-as-code main",
      "checks": [
        { "check": "audience", "result": "pass" },
        { "check": "condition", "claim": "repository", "operator": "equals",
          "result": "fail", "expected": "kestrel/observability-as-code", "actual": "brightline/dashboards-v2" }
      ]
    }
  ],
  "signature": "valid",
  "mappedRole": null,
  "tokenHeader": { "alg": "RS256", "kid": "..." },
  "tokenClaims": { "iss": "...", "sub": "...", "repository": "brightline/dashboards-v2" },
  "issuedTokenId": null, "issuedRole": null, "issuedExpires": null
}
```

## Checks

| Method & path | Perm | Body → Response |
|---------------|------|-----------------|
| `POST /api/serviceaccounts/:sa/workload-identity/check-issuer` | MANAGE; 10/min/user | `{"issuerKind", "issuer", "keySet"?}` → `200 {"ok": bool, "category": "ok"\|"dns_error"\|"connection_refused"\|"tls_error"\|"timeout"\|"http_status"\|"invalid_document"\|"destination_blocked"\|"insecure_scheme", "httpStatus": 404?, "jwksUri": "...", "keys": [{"kid", "alg", "kty"}], "algorithms": ["RS256"]}` |
| `POST /api/serviceaccounts/:sa/workload-identity/check-policy` | MANAGE | `{"policyUid"? , "policy": TrustPolicyInput?, "token"? , "exchangeId"?}` (exactly one of `token`/`exchangeId`; exactly one of `policyUid`/`policy`) → `200 {"signature": "valid"\|"invalid"\|"unknown_key"\|"not_checked"\|"from_record:<status>", "expiry": "valid"\|"expired"\|"not_yet_valid", "audience": CheckResult, "conditions": [CheckResult], "matches": bool, "mappedRole": "Viewer"?, "roleError": "..."?}` |

Check issuer never returns response bodies or headers of the fetched destination; the fetch uses the same outbound rules as exchanges (FR-022/FR-034). Check policy never issues tokens, never writes history, never consumes the exchange rate limit; pasted tokens are not logged or stored.

## Org switch

| Method & path | Perm | Body → Response |
|---------------|------|-----------------|
| `GET /api/org/workload-identity` | `orgs:read` | `200 {"enabled": bool, "instanceEnabled": true}` |
| `PUT /api/org/workload-identity` | `orgs:write` | `{"enabled": bool}` → `200 {"enabled": bool}` |

## Audit & logging

Policy create/update/delete/enable/disable, org switch changes and successful exchanges are logged under logger `workload-identity` (fields: org, SA, policy UID, actor, exchange ID) and forwarded to the audit log where available (FR-039).
