# Contract: Trust Policy, Exchange History and Org Setting APIs

This contract covers FR-001 to FR-012, FR-027, FR-028 and FR-030 to FR-032. Background: research R-08, R-12, R-13.

All routes are authenticated. When the toggle or setting is off, every route returns `404`.

`:serviceAccountId` takes either the numeric ID or the UID. It is resolved by the existing `saUIDResolver`.

Every route uses scope `serviceaccounts:id:<id>` and one of these permission sets:

- **Read**: `serviceaccounts:read`
- **Manage**: `serviceaccounts:write` **and** `serviceaccounts.permissions:write`. Holders are the SA's Admin permission set and org admins.

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `/api/serviceaccounts/:serviceAccountId/trust-policies` | Read | List policies (with `lastUsed`) |
| POST | `/api/serviceaccounts/:serviceAccountId/trust-policies` | Manage | Create |
| GET | `/api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | Read | Get one |
| PUT | `/api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | Manage | Replace, including `enabled` |
| DELETE | `/api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid` | Manage | Delete |
| POST | `/api/serviceaccounts/:serviceAccountId/trust-policies/:policyUid/check` | Manage | Check policy (dry run) |
| POST | `/api/serviceaccounts/:serviceAccountId/trust-policies/check-issuer` | Manage | Check issuer |
| GET | `/api/serviceaccounts/:serviceAccountId/workload-exchanges` | Read | Exchange history |
| GET | `/api/org/workload-identity` | `orgs:read` | Org switch state |
| PUT | `/api/org/workload-identity` | `orgs:write` | Turn the org switch on or off |

Errors use the standard Grafana `errutil` JSON: `{"message", "messageId", "statusCode"}`.

## TrustPolicy DTO

```json
{
  "uid": "p-7d1c2a",
  "name": "deploy-main",
  "enabled": true,
  "issuerKind": "github_actions",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com",
  "conditions": [
    { "claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code" },
    { "claim": "ref", "operator": "in", "values": ["refs/heads/main", "refs/heads/release"] }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600,
  "jwks": null,
  "createdBy": { "id": 5, "login": "lena" },
  "created": "2026-12-12T10:00:00Z",
  "updated": "2026-12-12T10:00:00Z",
  "lastUsed": "2026-12-12T11:02:13Z"
}
```

On write, the server ignores these fields: `uid`, `createdBy`, `created`, `updated`, `lastUsed`.

On read, `jwks` is returned in full, because it holds only public keys.

Validation rules are in [data-model.md](../data-model.md) §1–2.

## Create and update

The request body is the DTO.

**Success**: `POST` returns `201`, `PUT` returns `200`. Both return the DTO and a `warnings` array. The only warning code today is `unconditional_issuer`, returned when the policy has no conditions on a non-shared issuer (US6-1).

**Errors**:

| Status | `messageId` | Cause |
|---|---|---|
| 400 | `workload-identity.validation` | Field-level message, for example an invalid issuer URL or a bad glob |
| 400 | `workload-identity.unpinned-shared-issuer` | FR-006 / SD-1. The message lists the accepted pinning claims |
| 400 | `workload-identity.role-mapping-exceeds-sa-role` | FR-009 / SD-3 |
| 400 | `workload-identity.role-mapping-invalid` | The JMESPath expression does not parse |
| 400 | `workload-identity.lifetime-exceeds-max` | FR-010 |
| 409 | `workload-identity.policy-limit` | 21st policy (FR-001). Message: `a service account can have at most 20 trust policies` |
| 409 | `workload-identity.name-conflict` | Policy name already used on this SA |
| 403 | — | Missing Manage permission |
| 404 | — | Unknown SA or policy, or the SA is in another org |

**Side effects**:

- Calls `snapshot.Invalidate()`.
- Writes an audit event.
- Writes a log line on the `workload-identity.policy` logger.

## Delete

Returns `200 {"message":"Trust policy deleted"}`. Same side effects as create and update.

## Check policy (FR-030)

**Request**:

```json
{ "token": "<freshly pasted identity token>" }
```

**Response `200`**:

```json
{
  "verification": { "passed": true, "step": "signature", "message": "" },
  "issuerMatched": true,
  "audience": { "passed": true, "expected": "https://grafana.example.com", "actual": ["https://grafana.example.com"] },
  "conditions": [
    { "claim": "repository", "operator": "equals", "expected": "kestrel/observability-as-code", "actual": "kestrel/observability-as-code", "passed": true },
    { "claim": "ref", "operator": "in", "expected": ["refs/heads/main"], "actual": "refs/pull/7/merge", "passed": false }
  ],
  "matched": false,
  "mappedRole": "Viewer",
  "effectiveRole": "Viewer",
  "claims": { "iss": "…", "sub": "…", "ref": "refs/pull/7/merge" }
}
```

Behaviour:

- Signature verification uses the same key path as a real exchange.
- No token is issued.
- No success history row is written. No history row is written for checks at all.
- The pasted token is never logged or stored.
- A verification failure still returns `200`, with `verification.passed=false` and the classified step.

## Check issuer (FR-031)

**Request**:

```json
{ "issuer": "https://k8s.internal.halvorsen.no" }
```

**Response `200`, success**:

```json
{ "ok": true, "discoveryUrl": "https://…/.well-known/openid-configuration", "jwksUri": "https://…/openid/v1/jwks",
  "keys": [ { "kid": "abc", "alg": "RS256", "kty": "RSA", "use": "sig" } ] }
```

**Response `200`, failure**:

```json
{ "ok": false, "step": "discovery", "httpStatus": 403, "reason": "http_status" }
```

Behaviour:

- `step` is one of `validate_url`, `discovery`, `jwks`.
- `reason` is one of `invalid_url`, `insecure_scheme`, `blocked_destination`, `dns_failure`, `connection_refused`, `timeout`, `tls_error`, `http_status`, `non_json_response`, `too_large`, `missing_jwks_uri`, `issuer_mismatch`, `invalid_jwks`.
- The response **never** contains a raw response body (SD-5).
- The issuer key cache is not populated. A check only probes.
- Checks are rate-limited per user: 10 per minute.

## Exchange history (FR-028)

**Request**: `GET …/workload-exchanges?limit=100&page=1&outcome=success|no_match|…&policyUid=…`

- `limit` must be 500 or less. The default is 100.

**Response**:

```json
{
  "totalCount": 37,
  "page": 1,
  "perPage": 100,
  "exchanges": [
    {
      "id": 991,
      "created": "2026-12-12T11:02:13Z",
      "policyUid": "p-7d1c2a",
      "policyName": "deploy-main",
      "outcome": "success",
      "reason": "",
      "issuer": "https://token.actions.githubusercontent.com",
      "subject": "repo:kestrel/observability-as-code:ref:refs/heads/main",
      "claims": { "repository": "kestrel/observability-as-code", "ref": "refs/heads/main", "run_id": "9876" },
      "tokenId": "01JF…",
      "role": "Admin",
      "expiresAt": "2026-12-12T12:02:13Z",
      "clientAddr": "203.0.113.7"
    }
  ]
}
```

Entries are sorted newest first. No entry ever contains a raw token (FR-029).

## Org switch (FR-032)

- `GET /api/org/workload-identity` returns `{"enabled": true}`.
- `PUT /api/org/workload-identity` takes `{"enabled": false}` and returns `200`. Side effects: it invalidates the snapshot and writes an audit event.
