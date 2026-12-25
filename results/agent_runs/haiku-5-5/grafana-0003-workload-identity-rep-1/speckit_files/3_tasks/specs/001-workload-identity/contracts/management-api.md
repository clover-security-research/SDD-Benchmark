# Contract: Trust policy management API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Management routes follow the existing service-account routes in `pkg/services/serviceaccounts/api/api.go`.
Service accounts are addressed by UID, resolved with the existing `saUIDResolver`. Every route requires a
signed-in user. All routes are behind the `workloadIdentity` toggle.

## Permissions

| Action | Required |
|---|---|
| List policies, list exchanges, view a record | `serviceaccounts:read` on the service account (FR-031) |
| Create, edit, enable/disable, delete, policy check, issuer check | `serviceaccounts:write` on the service account (FR-032); org admins pass |
| Read or change the organization switch | Org admin |

## Routes

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/serviceaccounts/:serviceAccountId/workload-identity/policies` | List policies (max 20) |
| `POST` | `/api/serviceaccounts/:serviceAccountId/workload-identity/policies` | Create a policy |
| `GET` | `/api/serviceaccounts/:serviceAccountId/workload-identity/policies/:policyUid` | Get one policy |
| `PATCH` | `/api/serviceaccounts/:serviceAccountId/workload-identity/policies/:policyUid` | Edit fields, including `enabled` |
| `DELETE` | `/api/serviceaccounts/:serviceAccountId/workload-identity/policies/:policyUid` | Delete a policy |
| `POST` | `/api/serviceaccounts/:serviceAccountId/workload-identity/policies/check` | Policy check: evaluate a presented token against one policy; no token issued (FR-026) |
| `POST` | `/api/serviceaccounts/:serviceAccountId/workload-identity/issuers/check` | Issuer check: fetch metadata and keys as an exchange would; report HTTP status and body on failure (FR-017) |
| `GET` | `/api/serviceaccounts/:serviceAccountId/workload-identity/exchanges` | Newest-first history, up to 500 (FR-025) |
| `GET` | `/api/serviceaccounts/:serviceAccountId/workload-identity/exchanges/:exchangeId` | One record, including issued token ID, role and expiry for successes |
| `GET` | `/api/org/workload-identity` | Read the organization switch |
| `PUT` | `/api/org/workload-identity` | Turn the feature on or off for the org (FR-027) |

## Policy body (create and edit)

```json
{
  "name": "ci-main",
  "issuerPreset": "github",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com",
  "conditions": [
    { "claim": "repository", "operator": "equals", "value": "acme/observability" },
    { "claim": "ref", "operator": "glob", "value": "refs/heads/*" }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600,
  "enabled": true,
  "staticKeySet": null
}
```

Validation errors return `400` with the field and, for `roleMapping`, the parse location (spec edge case).
Creating the 21st policy returns `409` with a clear message (spec edge case "Policy limit").

## Policy check request and response

Request: `{ "subjectToken": "<jwt>" }` or `{ "exchangeId": <id> }` (FR-026).

Response:

```json
{
  "passed": false,
  "conditions": [
    { "claim": "repository", "operator": "equals", "expected": "acme/observability", "actual": "acme/observability-v2", "passed": false }
  ],
  "signature": "passed",
  "time": "passed",
  "mappedRole": "Viewer",
  "tokenIssued": false
}
```

`tokenIssued` is always `false`. The response reports the same failing condition the exchange reports.

## Organization switch

`PUT /api/org/workload-identity` with `{ "enabled": true }`. Turning it off refuses exchanges for the org's
service accounts and keeps the policies (FR-027).

## Compatibility

Existing service-account token routes are unchanged. Workload tokens never appear in the token list (FR-024).
