# Contract: Management API

All routes are under `/api/serviceaccounts/:serviceAccountId/trustpolicies`. They require the toggle and are authenticated normally.

| Method & path | Permission | Purpose |
|---|---|---|
| GET `/` | `serviceaccounts.trustpolicies:read` | List policies |
| POST `/` | `serviceaccounts.trustpolicies:write` | Create (FR-001, FR-010 validation) |
| GET `/:uid` | read | Get one |
| PUT `/:uid` | write | Update |
| DELETE `/:uid` | write | Delete |
| POST `/:uid/check` | write | Check policy: body `{token}`, returns per-condition results and the resulting role. No token is issued. |
| POST `/check-issuer` | write | Check issuer: body `{issuer}`, returns metadata and JWKS summary, or a sanitized failure (FR-025) |
| GET `/exchanges` | read | History, paginated. `presented_token` is included only for write holders (FR-022) |

Both permissions are scoped to `serviceaccounts:id:<id>`. Default grants follow FR-026.

## Policy JSON
```json
{ "uid": "…", "name": "main-deploy", "issuerKind": "github",
  "issuer": "https://token.actions.githubusercontent.com", "audience": "https://grafana.example.com",
  "conditions": [{"claim": "repository", "operator": "equals", "values": ["kestrel/observability-as-code"]}],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600, "enabled": true }
```
Errors: 400 on validation (message names the field), 403 on permission, 409 when the SA already has 20 policies or the name is duplicated.

## Org switch
GET/PUT `/api/serviceaccounts/workload-identity/settings` (org admin) with `{ "enabled": bool }`.
